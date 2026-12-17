import hashlib
import json
import os
from pathlib import Path
import platform
import re
import struct
import uuid


def has_android_elf_note(data):
    try:
        offset=struct.unpack_from('<Q',data,32)[0]
        width,count=struct.unpack_from('<HH',data,54)
        if width!=56 or not count or count>256 or offset+width*count>len(data):
            return False
        for i in range(count):
            kind,_,start,_,_,size=struct.unpack_from('<IIQQQQ',data,offset+i*width)
            if kind!=4 or start+size>len(data):
                continue
            end=start+size
            while start+12<=end:
                nlen,dlen,typ=struct.unpack_from('<III',data,start)
                start+=12
                next_note=start+((nlen+3)&~3)+((dlen+3)&~3)
                if next_note>end:
                    break
                if typ==1 and nlen==8 and data[start:start+8]==b'Android\0' and dlen>=4:
                    return True
                start=next_note
    except struct.error:
        return False
    return False


def build_and_probe(recipe, source_ref, source, out, run, probe_source):
    serial=os.environ.get('CONTINUE_ANDROID_SERIAL','')
    if not re.fullmatch(r'[a-zA-Z0-9_.:-]{1,80}',serial):
        raise ValueError('需要明确指定专用 Android 测试设备 CONTINUE_ANDROID_SERIAL')
    ndk=Path(os.environ.get('CONTINUE_ANDROID_NDK',''))
    props=ndk/'source.properties'
    if not props.is_file() or not re.search(r'^Pkg.Revision\s*=\s*'+re.escape(recipe['ndk'])+r'\s*$',
                                             props.read_text(),re.M):
        raise ValueError('缺少登记的 Android NDK '+recipe['ndk'])
    adb=[os.environ.get('ADB','adb'),'-s',serial]
    abi=run([*adb,'shell','getprop','ro.product.cpu.abi'])
    sdk=int(run([*adb,'shell','getprop','ro.build.version.sdk']))
    page_size=int(run([*adb,'shell','getconf','PAGE_SIZE']))
    if abi!='arm64-v8a' or sdk<recipe['api'] or page_size not in (4096,16384):
        raise ValueError('Android 验证器架构、最低 API 或页长不符合登记要求')
    host={'Darwin':'darwin-x86_64','Linux':'linux-x86_64'}.get(platform.system())
    if not host:
        raise ValueError('Android 构建仅支持已登记的 Mac 或 Linux NDK')
    tools=ndk/'toolchains/llvm/prebuilt'/host/'bin'
    clang=tools/f'aarch64-linux-android{recipe["api"]}-clang'
    out.mkdir(parents=True,exist_ok=True)
    use_libretro_make=recipe.get('build_system')=='libretro-make'
    if use_libretro_make:
        configured=run(['make','--version'])
        built=run(['make','-C',source,'-f','Makefile.libretro','-j6',
                   f'CC={clang}',f'CXX={clang.with_name(clang.name+"++")}',
                   f'AR={tools/"llvm-ar"}',f'STRIP={tools/"llvm-strip"}',
                   *(f'{key}={value}' for key,value in recipe['ndk_make_options'].items())])
        binary=out/'libfceumm_libretro.so'
        run([tools/'llvm-strip','--strip-unneeded','-o',binary,source/'fceumm_libretro.so'])
        cache=''
        third_party=set()
    else:
        cmake_args=[f'-D{k}={v}' for k,v in recipe['cmake_options'].items()]
        configured=run(['cmake','-S',source,'-B',out,'-G','Unix Makefiles',*cmake_args,
                        f'-DCMAKE_TOOLCHAIN_FILE={ndk.resolve()}/build/cmake/android.toolchain.cmake',
                        '-DANDROID_ABI=arm64-v8a',f'-DANDROID_PLATFORM=android-{recipe["api"]}',
                        '-DSKIP_GIT=ON',f'-DGIT_COMMIT={source_ref["sha"]}',f'-DGIT_COMMIT_SHORT={source_ref["sha"][:7]}'])
        built=run(['cmake','--build',out,'--target','mgba_libretro','--parallel','3'])
        binary=out/'mgba_libretro.so'
        cache=(out/'CMakeCache.txt').read_text()
        link=(out/'CMakeFiles/mgba_libretro.dir/link.txt').read_text()
        third_party=set(re.findall(r'src/third-party/[^ \r\n"\t]+',link))
        if third_party != {'src/third-party/inih/ini.c.o'}:
            raise ValueError('Android Core 第三方编译对象变化，需审查相应许可')
    expected=hashlib.sha256(binary.read_bytes()).hexdigest()
    if recipe.get('expected_binary_sha256') and expected!=recipe['expected_binary_sha256']:
        raise ValueError('Android Core 构建结果与已保留的正式随附二进制摘要不符')
    dependencies=run([tools/'llvm-readelf','-h','-d','-l','-n',binary])
    libs=set(re.findall(r'Shared library: \[([^\]]+)\]',dependencies))
    alignments=re.findall(r'^\s*LOAD\s+.*\s(0x[0-9a-fA-F]+)$',dependencies,re.M)
    if not libs or not libs <= {'libc.so','libdl.so','libm.so'}:
        raise ValueError('Android Core 含未审计运行依赖')
    if not alignments or not all(int(v,16)>=16384 for v in alignments):
        raise ValueError('Android Core LOAD 段未按 16 KiB 对齐')
    check=out/'android-probe'
    run([clang,'-O2','-Wall','-Wextra','-Werror','-I',source/recipe.get('libretro_header','src/platform/libretro'),probe_source,'-ldl','-o',check])
    scratch_prefix='continue-fceumm-' if use_libretro_make else 'continue-core-probe-'
    remote='/data/local/tmp/'+scratch_prefix+uuid.uuid4().hex
    remote_library=remote+('/fceumm_libretro.so' if use_libretro_make else '/mgba_libretro.so')
    run([*adb,'shell','mkdir',remote])
    try:
        run([*adb,'push',binary,remote_library])
        run([*adb,'push',check,remote+'/probe'])
        run([*adb,'shell','chmod','700',remote+'/probe'])
        observed=run([*adb,'shell','sha256sum',remote_library]).split()[0]
        if observed!=expected:
            raise ValueError('Android 真机探测的二进制摘要与构建结果不符')
        output=json.loads(run([*adb,'shell',remote+'/probe',remote_library]))
    finally:
        run([*adb,'shell','rm','-rf',remote])
        if use_libretro_make: run([*adb,'shell','test','!','-e',remote])
    observed_abi=output['abi']
    if observed_abi.get('retro_api_version')!=1 or len(set(observed_abi.get('exported_symbols',[])))!=25:
        raise ValueError('Android Libretro 原生 ABI 验证失败')
    runtime={'abi':abi,'sdk':sdk,'page_size':page_size,'payload_sha256':expected,
             'ndk':recipe['ndk'],'api':recipe['api'],'provided_libraries':sorted(libs),
             'verified_load_alignments':alignments,'linked_third_party':sorted(third_party),
             'probe':'on-device dlopen + Libretro API + options registration; no game execution'}
    logs={'compiler':run([clang,'--version']),'cmake_cache':cache,
          'build_log':built,'configure_log':configured}
    return binary,logs,dependencies,observed_abi,output['settings'],runtime
