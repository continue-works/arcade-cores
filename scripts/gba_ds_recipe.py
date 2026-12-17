"""GBA DS 的上游 Makefile 和精确 libmGBA 依赖。"""
import hashlib
import os
from pathlib import Path
import re

PATCHES=Path('third_party/mgba-patches')


def verify_patch_series(read,dependency):
    series=read(PATCHES/'series').decode().split()
    expected=[p['path'] for p in dependency['patches']]
    if series!=expected or len(set(series))!=11:
        raise ValueError('GBA DS 的 libmGBA 补丁数量或顺序变化')
    for patch in dependency['patches']:
        data=read(PATCHES/patch['path'])
        if hashlib.sha256(data).hexdigest()!=patch['sha256']:
            raise ValueError('GBA DS 的 libmGBA 补丁摘要不符: '+patch['path'])


def prepare_dependency(source,lock,runner):
    source=Path(source)
    spec=lock['gba_ds_dependency']
    verify_patch_series(lambda name:(source/name).read_bytes(),spec)
    options=(source/'scripts/mgba-options.sh').read_text()
    match=re.search(r'^MGBA_COMMIT=([0-9a-f]+)',options,re.M)
    if not match or not spec['sha'].startswith(match[1]):
        raise ValueError('上游构建脚本内的 libmGBA 引用不符')
    dep=source/'deps/mgba'
    if dep.exists():
        raise ValueError('拒绝复用来源未知的 libmGBA 目录')
    runner(['git','init',dep])
    runner(['git','-C',dep,'remote','add','origin','https://github.com/'+spec['repo']+'.git'])
    runner(['git','-C',dep,'fetch','--depth=1','origin',spec['sha']])
    runner(['git','-C',dep,'config','core.autocrlf','false'])
    runner(['git','-C',dep,'checkout','--detach','FETCH_HEAD'])
    if runner(['git','-C',dep,'rev-parse','HEAD'])!=spec['sha']:
        raise ValueError('libmGBA 实际 checkout 不符')
    return dep


def metadata_files(source):
    dumps=(Path(source)/'src/dumps_data.h').read_text()
    crcs=set(re.findall(r'\{ "[A-Z0-9]{4}", 0x([0-9a-f]{8}),',dumps.split('};',1)[0]))
    crcs.update(re.findall(r'\{ 0x([0-9a-f]{8}),',dumps.split('codelessDumps[] = {',1)[1]))
    if not crcs:
        raise ValueError('拒绝空 GBA DS 兼容 CRC 索引')
    return {'cores/gba-ds/rom-crc32.txt': ('\n'.join(sorted(crcs))+'\n').encode()}


def windows_toolchain(compiler):
    cc=Path(compiler)
    if not cc.name.lower().endswith('-gcc.exe'):
        raise ValueError('GBA DS Windows 必须指定 MinGW -gcc.exe 的完整路径')
    prefix=cc.name.removesuffix('-gcc.exe')
    executables={'C':cc, 'CXX':cc.with_name(prefix+'-g++.exe'),
                 'RC':cc.with_name(prefix+'-windres.exe')}
    for path in executables.values():
        if not path.is_file():
            raise ValueError('GBA DS Windows 工具不存在: '+str(path))
    options=['-DCMAKE_SYSTEM_NAME=Windows','-DGBADS_LIBRARY=ON']
    options.extend(f'-DCMAKE_{kind}_COMPILER={path.as_posix()}' for kind,path in executables.items())
    return cc.as_posix(), options


def compile_core(target,source,lock,runner,android_tools=None,ndk=None):
    source=Path(source)
    dep=prepare_dependency(source,lock,runner)
    make=['make','-j3','-f','Makefile.libretro']
    if target=='macos-aarch64':
        sdk=runner(['xcrun','--sdk','macosx','--show-sdk-path'])
        cc=runner(['xcrun','--find','clang'])
        make+=['platform=osx','arch=arm64','APPLE_MIN=11.0','CC='+cc,'LIBRETRO_APPLE_ISYSROOT='+sdk]
        name='gba_ds_libretro.dylib'
    elif target=='linux-x86_64':
        cc=os.environ.get('CC','gcc')
        make+=['platform=unix','CC='+cc]
        name='gba_ds_libretro.so'
    elif target=='windows-x86_64':
        cc,cmake_args=windows_toolchain(os.environ.get('CONTINUE_GBA_DS_MINGW_CC',
                                                     'C:/msys64/mingw64/bin/x86_64-w64-mingw32-gcc.exe'))
        make+=['platform=win64','CC='+cc,'CMAKE_ARGS='+' '.join(cmake_args)]
        name='gba_ds_libretro.dll'
    elif target=='android-aarch64':
        recipe=lock['gba_ds_ndk']
        cc=str(android_tools/f'aarch64-linux-android{recipe["api"]}-clang')
        cmake_args=(' -DCMAKE_TOOLCHAIN_FILE='+str(ndk/'build/cmake/android.toolchain.cmake')+
                    ' -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-'+str(recipe['api'])+
                    ' -DANDROID_SUPPORT_FLEXIBLE_PAGE_SIZES=ON')
        make+=['platform=android-arm64','API_LEVEL='+str(recipe['api']),'CC='+cc,'CMAKE_ARGS='+cmake_args,
               'CORE_LDFLAGS=-shared -Wl,--version-script=src/libretro.T -Wl,--no-undefined -Wl,--exclude-libs,ALL -Wl,-z,max-page-size=16384']
        name='gba_ds_libretro_android.so'
    else:
        raise ValueError('不支持的 GBA DS 目标')
    log=runner(make,source)
    if runner(['git','-C',dep,'rev-parse','HEAD'])!=lock['gba_ds_dependency']['sha']:
        raise ValueError('构建期间 libmGBA 来源变化')
    verify_patch_series(lambda name:(source/name).read_bytes(),lock['gba_ds_dependency'])
    first=[q for q in dep.glob('build-libretro-*/CMakeCache.txt')]
    if len(first)!=1 or not (source/name).is_file():
        raise ValueError('GBA DS 构建制品或缓存缺失')
    if f'{len(lock["gba_ds_dependency"]["patches"])} patches' not in log:
        raise ValueError('构建日志未确认应用全部 libmGBA 补丁')
    return source/name,{'compiler':runner([cc,'--version']), 'cmake_cache':first[0].read_text(),
                        'build_log':log,'configure_log':' '.join(make)}


def windows_runtime_notices():
    root=Path(os.environ.get('CONTINUE_GBA_DS_MINGW_NOTICE_DIR','C:/msys64/mingw64/share/licenses'))
    paths=('crt/COPYING', 'crt/COPYING.MinGW-w64-runtime.txt', 'crt/COPYING.MinGW-w64.txt',
           'gcc/COPYING.RUNTIME', 'gcc/COPYING3', 'winpthreads/COPYING')
    for path in paths:
        if not (root/path).is_file():
            raise ValueError('Windows 发布缺少 MinGW/运行库 notices: '+path)
    return [root/path for path in paths]
