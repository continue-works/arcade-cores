"""用上游 v1.9.2 的 Android 发行文件和同一版本源码准备本地候选目录。"""
import sys, hashlib, re, json, zipfile, shutil, io, subprocess
from pathlib import Path
here = Path(__file__).resolve().parent
repo = here.parents[1]
sys.path.insert(0,str(repo / 'scripts'))
from core_settings import curate
from core_release import validate_new_cover
import core_capabilities
media_files = validate_new_cover(here/'media')

archive, source, out = map(Path, sys.argv[1:])
sha = lambda b: hashlib.sha256(b).hexdigest()
rev = '091e5e2e51e8b5da427c020f911350d98cd2d53e'
if subprocess.check_output(['git','-C',source,'rev-parse','HEAD'],text=True).strip()!=rev:
    raise ValueError('需要 v1.9.2 源码')
if sha(archive.read_bytes())!='6bea3360266e838a8f3369b07a6516b3b1493d72a7fda1aead4f52e756fed6d4':
    raise ValueError('Android ARM64 官方发行 ZIP 校验失败')
inner=zipfile.ZipFile(archive).read('gba_ds_libretro-v1.9.2-android-arm64.zip')
binary=zipfile.ZipFile(io.BytesIO(inner)).read('gba_ds_libretro_android.so')
digest=sha(binary)
if digest!='0c94069962205e9d2213e541f1d813423b352ada19cc2eb40756f650bb068fbe':
    raise ValueError('二进制与选项快照不符')
raw={'schema':'continue.settings.v1','defaultLocale':'en','groups':[],'settings':[]}
for line in (here/'options.tsv').read_text().splitlines():
    key,title,info,default,*values=line.split('\t')
    raw['settings'].append(dict(id=key,group=None,type='choice',title={'en':title},description={'en':info},
                                default=default,choices=[dict(value=v,label={'en':v}) for v in values]))
profile=repo/'settings/gba-ds'
settings,report=curate(raw,json.loads((profile/'options.json').read_text()),
    {f.stem:json.loads(f.read_text()) for f in (profile/'locales').glob('*.json')})
if any(report[k] for k in ('absentChoices','absentOptions','unmappedOptions')) or any(report['missingTranslations'].values()):
    raise ValueError(report)
def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def original(name):
    return subprocess.check_output(['git','-C',source,'show',rev+':'+name])
dumps=original('src/dumps_data.h').decode()
crcs=set(re.findall(r'\{ "[A-Z0-9]{4}", 0x([0-9a-f]{8}),',dumps.split('};',1)[0]))
crcs.update(re.findall(r'\{ 0x([0-9a-f]{8}),',dumps.split('codelessDumps[] = {')[1]))
root=out/'cores/gba-ds'
lib=root/'targets/android-aarch64/gba-ds.so'
lib.parent.mkdir(parents=True,exist_ok=True)
lib.write_bytes(binary)
(root/'continue.toml').write_text((here/'continue.toml').read_text().replace('@sha256@',digest))
(root/'rom-crc32.txt').write_text('\n'.join(sorted(crcs))+'\n')
write(root/'settings.json',settings)
write(out/'build-report.json',dict(revision=rev,binary_sha256=digest,settings=report,known_roms=len(crcs)))
for f in ['cartfile.toml','README.md','CREDITS.md','RELEASE_NOTES.md']:
    shutil.copy(here/f,out/f)
for name, data in media_files.items():
    path = out/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
(out/'LICENSE.txt').write_bytes(original('LICENSE'))
(out/'UPSTREAM-LICENSES.md').write_bytes(original('wiki/Licenses.md'))
print(digest,len(crcs),report)

resource_path = root/'continue.toml'
resource_path.write_text(core_capabilities.apply(resource_path.read_text(), core_capabilities.load(here.name, 'android-aarch64')))
