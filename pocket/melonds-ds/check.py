"""校验本机 NDS 候选包。"""
import hashlib, json, sys, tomllib, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    path='cores/melonds-ds/'
    manifest=tomllib.loads(z.read(path+'continue.toml').decode())
    assert manifest['id']=='org.continue.resource.core.melonds-ds'
    assert manifest['core']['capabilities']['screens']=='stacked'
    assert hashlib.sha256(z.read(path+manifest['entrypoints']['android_aarch64'])).hexdigest()==manifest['core']['settings_binary_sha256']
    settings=json.loads(z.read(path+manifest['core']['settings']))['settings']
    assert settings and all('zh-CN' in item['title'] for item in settings)
    assert not any(item['id'].startswith('melonds_screen_layout') for item in settings)
    print(len(settings),'Nintendo DS core options verified')
