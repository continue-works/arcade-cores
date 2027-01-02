"""基于固定 Android ARM64 核心和实际 ABI 选项生成本地候选。"""
import sys,hashlib,tomllib,zipfile,json,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'scripts'))
from core_settings import curate
from core_release import validate_new_cover
import core_capabilities
media_files = validate_new_cover(here/'media')
archive,out=map(Path,sys.argv[1:])
if hashlib.sha256(archive.read_bytes()).hexdigest()!='15d2fbd0832268f5c5ddb978b4a72394825d938e547837e0b620154936a371f0':
    raise ValueError('Azahar 官方压缩包摘要不符')
binary=zipfile.ZipFile(archive).read('azahar_libretro.so')
manifest=tomllib.loads((here/'continue.toml').read_text())
if hashlib.sha256(binary).hexdigest()!=manifest['core']['settings_binary_sha256']:
    raise ValueError('Android 库和设置声明不匹配')
root=out/'cores/azahar'
entry=root/manifest['entrypoints']['android_aarch64']
entry.parent.mkdir(parents=True,exist_ok=True)
entry.write_bytes(binary)
shutil.copy(here/'continue.toml',root)
for f in ['cartfile.toml','README.md','CREDITS.md','LICENSE.txt','RELEASE_NOTES.md']:
    shutil.copy(here/f,out/f)
for name, data in media_files.items():
    path = out/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
translations={
 'citra_use_cpu_jit':('system','CPU 即时编译','加快游戏运行速度。遇到兼容性问题时可尝试关闭。'),
 'citra_cpu_clock_percentage':('system','模拟 CPU 频率','按原主机频率的百分比调整。提高频率会增加设备负担。'),
 'citra_is_new_3ds':('system','主机型号','部分游戏需要 New 3DS 的额外内存。'),
 'citra_region_value':('system','主机地区','部分游戏要求主机和卡带地区相同。'),
 'citra_resolution_factor':('video','内部分辨率倍率','提高倍率会让 3D 画面更清晰，同时增加显存占用。'),
 'citra_use_hw_shader':('video','硬件着色器','让 GPU 处理着色任务，画面异常时可尝试关闭。'),
 'citra_shaders_accurate_mul':('video','精确乘法','可改善部分游戏中的图形错误，可能降低速度。'),
 'citra_use_disk_shader_cache':('video','着色器缓存','保留已编译的着色器以减少重复加载时的卡顿。'),
 'citra_texture_sampling':('video','纹理采样','最近邻保留锐利像素，线性采样让边缘平滑。'),
 'citra_audio_emulation':('system','音频模拟','高层模拟开销较低。低层模拟更接近原机，可能需要额外系统文件。'),
}
labels=dict(enabled='开启',disabled='关闭',Auto='自动',Japan='日本',USA='美国',Europe='欧洲',Australia='澳大利亚',China='中国大陆',Korea='韩国',Taiwan='中国台湾',hle='高层模拟',lle='低层模拟',lle_multithread='多线程低层模拟',GameControlled='由游戏决定',Linear='线性',NearestNeighbor='最近邻')
raw={'schema':'continue.settings.v1','defaultLocale':'en','groups':[],'settings':[]}
profile={'schema':'continue.core-settings-profile.v1','groups':['system','video'],'options':{}}
locales={k:{'groups':{'system':{'title':a},'video':{'title':b}},'options':{}} for k,a,b in [('en','System','Video'),('zh-CN','系统','画面')]}
for line in (here/'options.tsv').read_text().splitlines():
    key,title,info,default,*values=line.split('\t')
    if key not in translations:continue
    group,cn,desc=translations[key]
    raw['settings'].append(dict(id=key,group=None,type='choice',title={'en':title},description={'en':info},default=default,choices=[dict(value=v,label={'en':v}) for v in values]))
    entry=profile['options'][key]={'group':group}
    if 'enabled' in values:entry['presentation']=dict(control='switch',onValue='enabled',offValue='disabled')
    locales['zh-CN']['options'][key]=dict(title=cn,description=desc,choices={v:labels.get(v,v) for v in values})
settings,report=curate(raw,profile,locales)
if report['absentOptions'] or any(report['missingTranslations'].values()):raise ValueError(report)
for file,obj in [(root/'settings.json',settings),(out/'build-report.json',report)]:
    file.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')

resource_path = root/'continue.toml'
resource_path.write_text(core_capabilities.apply(resource_path.read_text(), core_capabilities.load(here.name, 'android-aarch64')))
