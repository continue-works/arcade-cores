"""Android 卡带，基于固定版本与Android 模拟器 ABI 声明快照。"""
import sys, subprocess, hashlib, zipfile, json, shutil, tomllib
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[1]
sys.path.insert(0,str(repo/'scripts'))
from core_settings import curate
from core_release import validate_new_cover
import core_capabilities
media_files = validate_new_cover(repo/'media/melonds-ds')
archive,strip,out=map(Path,sys.argv[1:])
if hashlib.sha256(archive.read_bytes()).hexdigest()!='555568396dd5cf230030e4dd0ff0b0c6ca7118231fe562bc50680fefa7ad8594':
    raise ValueError('上游发行文件摘要不符')
root=out/'cores/melonds-ds'
dest=root/'targets/android-aarch64/melonds-ds.so'
dest.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(archive) as z:
    path='melondsds_libretro-android-Release/cores/'
    dest.write_bytes(z.read(path+'melondsds_libretro_android.so'))
    (out/'LICENSE.txt').write_bytes(z.read(path+'melondsds-LICENSE.txt'))
subprocess.run([strip,'--strip-unneeded',dest],check=True)
shutil.copy(here/'continue.toml',root)
core=tomllib.loads((root/'continue.toml').read_text())['core']
if hashlib.sha256(dest.read_bytes()).hexdigest()!=core['settings_binary_sha256']:
    raise ValueError('核心和模拟器提取设置时的二进制不符')
raw={'schema':'continue.settings.v1','defaultLocale':'en','groups':[],'settings':[]}
for line in (here/'options.tsv').read_text().splitlines():
    key,title,info,default,*values=line.split('\t')
    raw['settings'].append(dict(id=key,group=None,type='choice',title={'en':title},description={'en':info} if info else {},
        default=default or values[0],choices=[dict(value=v,label={'en':v}) for v in values]))
profile=repo/'settings/melonds-ds'
definitions=json.loads((profile/'options.json').read_text())
locales={f.stem:json.loads(f.read_text()) for f in (profile/'locales').glob('*.json')}
key='melonds_jit_fast_memory'
definitions['options'][key]={'group':'performance','presentation':{'control':'switch','onValue':'enabled','offValue':'disabled'}}
locales['zh-CN']['options'][key]={'title':'快速内存访问','description':'加速 JIT 的内存访问。遇到游戏崩溃时可关闭，下次启动生效。','choices':{'disabled':'关','enabled':'开'}}
settings,report=curate(raw,definitions,locales)
# 双屏绑定固定几何形状。仅展示适用于 DS 模式且宿主接通的设置。
options=set('audio_bitdepth audio_interpolation jit_enable jit_block_size jit_branch_optimisations jit_literal_optimisations jit_fast_memory show_cursor cursor_timeout firmware_language firmware_favorite_color threaded_renderer show_unsupported_features show_bios_warnings show_current_layout'.split())
settings['settings']=[s for s in settings['settings'] if s['id'].removeprefix('melonds_') in options]
settings['groups']=[g for g in settings['groups'] if any(s['group']==g['id'] for s in settings['settings'])]
report['exposed']=[s['id'] for s in settings['settings']]
for file,content in [(out/'build-report.json',report),(root/'settings.json',settings)]:
    file.write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n')
for f in ['cartfile.toml','README.md','CREDITS.md','RELEASE_NOTES.md']:
    shutil.copy(here/f,out/f)
for name, data in media_files.items():
    path = out/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
print(report['exposed'])

resource_path = root/'continue.toml'
resource_path.write_text(core_capabilities.apply(resource_path.read_text(), core_capabilities.load(here.name, 'android-aarch64')))
