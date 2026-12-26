import importlib.util
import json
from pathlib import Path
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))


class CoreCapabilitiesTests(unittest.TestCase):
    def test_every_production_core_has_an_explicit_unknown_policy(self):
        import core_capabilities as capabilities
        names = {p.stem for p in (ROOT/'registry').glob('*.json')}
        names |= {p.parent.name for p in (ROOT/'packaging').glob('*/frozen-inputs.json')}
        names |= {p.parent.name for p in (ROOT/'pocket').glob('*/package.py')}
        for name in sorted(names):
            with self.subTest(core=name):
                value = capabilities.load(name)
                self.assertIn(value['save_states'], ('probe', 'none', 'session', 'persistent'))
                self.assertIn(value['game_save'], ('probe', 'sram', 'core_files', 'none'))
                self.assertNotIn('deterministic_replay', value)

    def test_toml_round_trip_preserves_nested_compatibility(self):
        import core_capabilities as capabilities
        value = {'save_states':'probe', 'game_save':'probe', 'save_compatibility':{
            'state_scope':'same_build', 'state_options':['model'], 'compatible_battery_cores':[]}}
        raw = '[core]\nplatforms = ["platform.nes"]\n[core.capabilities]\nrewind = false\n[other]\nvalue = 1\n'
        result = tomllib.loads(capabilities.apply(raw, value))
        self.assertEqual(result['core']['capabilities'], value)
        self.assertEqual(result['other'], {'value':1})

    def test_invalid_enum_unknown_field_and_non_boolean_are_rejected(self):
        import core_capabilities as capabilities
        for value in ({'save_states':'yes'}, {'rewind':'true'}, {'unrecognized':True},
                      {'save_compatibility':{'state_scope':'anything'}}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                capabilities.validate(value)

    def test_extra_core_recipes_and_android_overrides_are_available(self):
        import core_capabilities as capabilities
        for name in ('azahar', 'gba-ds', 'clownmdemu'):
            self.assertEqual(capabilities.load(name)['save_states'], 'probe')
        self.assertEqual(capabilities.load('azahar', 'macos-aarch64')['renderer'], 'probe')
        self.assertEqual(capabilities.load('azahar', 'android-aarch64')['renderer'], 'vulkan')
        self.assertEqual(capabilities.load('gba-ds', 'android-aarch64')['screens'], 'video_views')

    def test_artifact_export_binds_bundle_binary_target_and_prefers_cart(self):
        import core_capabilities as capabilities
        import hashlib
        import tempfile
        import zipfile
        for declaration in ('', '\n[core.capabilities]\nsave_states = "session"\nrewind = true\n'):
            with self.subTest(declaration=declaration), tempfile.TemporaryDirectory() as directory:
                path = Path(directory)/'test.cart'
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr('cartfile.toml', 'id = "org.continue.core.mgba"\nversion = "1.0.0"\n[artifact.target]\nos = "macos"\narch = "aarch64"\n')
                    archive.writestr('cores/mgba/continue.toml', 'type = "core"\nid = "org.continue.resource.core.mgba"\nversion = "0.10.5"\n[entrypoints]\nmacos_aarch64 = "core.dylib"\n'+declaration)
                    archive.writestr('cores/mgba/core.dylib', b'fixture binary')
                record, = capabilities.artifact(path)
                self.assertEqual(record['bundle_sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
                self.assertEqual(record['binary_sha256'], hashlib.sha256(b'fixture binary').hexdigest())
                self.assertEqual(record['target'], {'os':'macos', 'arch':'aarch64'})
                self.assertEqual(record['capabilities']['save_states'], 'session' if declaration else 'probe')
                self.assertEqual(record['declaration_source'], 'cart' if declaration else 'recipe')

    def test_all_registered_packages_emit_matching_declarations(self):
        import core_capabilities as capabilities
        import core_release as release
        import struct
        import tempfile
        import zipfile
        try:
            for recipe in sorted((ROOT/'registry').glob('*.json')):
                name = recipe.stem
                with self.subTest(core=name), tempfile.TemporaryDirectory() as directory:
                    release.select_core(name)
                    registry = release.REGISTRY
                    lock = release.make_lock(registry['bootstrap']['tag'], registry['bootstrap']['sha'], '0.99.0-capability.1', 'a'*40)
                    folder = Path(directory)
                    binary = folder/'core.dylib'
                    binary.write_bytes(struct.pack('<IIII', 0xfeedfacf, 0x0100000c, 0, 6)+b'\0'*48)
                    license = folder/'LICENSE'
                    license.write_text(registry.get('license_marker', 'Mozilla Public License'))
                    assets = {}
                    if name == 'ppsspp':
                        assets = {'cores/ppsspp/system/PPSSPP/'+path:b'fixture' for path in ('compat.ini','flash0/font/font.pgf','ppge_atlas.zim','ppge_atlas.meta')}
                    report = release.package(lock, 'macos-aarch64', binary, license, {}, folder/'out', assets,
                                             settings={'schema':'continue.settings.v1','settings':[]})
                    with zipfile.ZipFile(folder/'out'/report['file']) as archive:
                        resource = tomllib.loads(archive.read(f'cores/{name}/continue.toml').decode())
                    self.assertEqual(resource['core']['capabilities'], capabilities.load(name, 'macos-aarch64'))
                    self.assertEqual(report['evidence']['capabilities']['binary_sha256'], report['binary_sha256'])
        finally:
            release.select_core('mgba')
