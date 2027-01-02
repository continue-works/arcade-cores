"""对实际构建后解出的 Android 资源执行检查。"""
import sys, hashlib, json, zipfile, tomllib
from pathlib import Path
with zipfile.ZipFile(sys.argv[1]) as z:
    root = 'cores/gba-ds/'
    manifest = tomllib.loads(z.read(root+'continue.toml').decode())
    assert manifest['id']=='org.continue.resource.core.gba-ds'
    core = manifest['core']
    assert core['platforms']==['platform.game-boy-advance']
    assert hashlib.sha256(z.read(root+manifest['entrypoints']['android_aarch64'])).hexdigest()==core['settings_binary_sha256']
    assert '6c75479c' in z.read(root+core['rom_crc32']).decode().splitlines()
    settings = json.loads(z.read(root+core['settings']))['settings']
    assert len(settings)==7 and all('zh-CN' in s['title'] for s in settings)
    assert all(s['default'] in {v['value'] for v in s['choices']} for s in settings)
    print('GBA DS Android Cart OK')
