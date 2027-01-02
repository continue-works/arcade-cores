import json,zipfile,tomllib,sys,hashlib
with zipfile.ZipFile(sys.argv[1]) as z:
    root='cores/azahar/'
    m=tomllib.loads(z.read(root+'continue.toml').decode())
    assert m['core']['platforms']==['platform.nintendo-3ds']
    assert m['core']['settings_binary_sha256']==hashlib.sha256(z.read(root+m['entrypoints']['android_aarch64'])).hexdigest()
    settings=json.loads(z.read(root+'settings.json'))['settings']
    assert all(s['default'] in {c['value'] for c in s['choices']} and 'zh-CN' in s['title'] for s in settings)
    assert not {'citra_graphics_api','citra_language_value','citra_swap_screen','citra_layout_option'}.intersection(s['id'] for s in settings)
    print(len(settings),'Azahar settings OK')
