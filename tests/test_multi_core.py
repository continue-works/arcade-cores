"""多 Core 的隔离身份、正式 tag 及运行资源回归。"""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('multi_release', Path(__file__).resolve().parents[1] / 'scripts/core_release.py')
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)


class MultiCoreTests(unittest.TestCase):
    def test_arcade_packages_declare_concrete_platforms_and_version_changes(self):
        import struct, zipfile
        expected = {
            'fbneo': ['platform.cps1', 'platform.cps2', 'platform.cps3', 'platform.igs-pgm', 'platform.neo-geo'],
            'mame-2003-plus': ['platform.cps1', 'platform.cps2', 'platform.cps3', 'platform.igs-pgm', 'platform.neo-geo'],
        }
        for slug, platforms in expected.items():
            with self.subTest(core=slug), tempfile.TemporaryDirectory() as directory:
                core.select_core(slug)
                registry = core.REGISTRY
                lock = core.make_lock(registry['bootstrap']['tag'], registry['bootstrap']['sha'], '0.3.2', 'a' * 40)
                root = Path(directory)
                binary = root / 'core.dylib'
                binary.write_bytes(struct.pack('<IIII', 0xfeedfacf, 0x0100000c, 0, 6) + b'\0' * 48)
                license_file = root / 'LICENSE'
                license_file.write_text(registry['license_marker'])
                report = core.package(lock, 'macos-aarch64', binary, license_file, {}, root / 'out',
                                      settings={'schema': 'continue.settings.v1', 'settings': []})
                with zipfile.ZipFile(root / 'out' / report['file']) as archive:
                    resource = core.tomllib.loads(archive.read(f'cores/{slug}/continue.toml').decode())
                    self.assertEqual(resource['core']['platforms'], platforms)
                    manifest = core.tomllib.loads(archive.read('cartfile.toml').decode())
                    self.assertEqual(manifest["targets"]["include"], platforms)
                    self.assertEqual(manifest['tags'], ['core'] + [p.replace('.', '-') for p in platforms])
                    for tag in manifest['tags']:
                        self.assertRegex(tag, r'^[a-z0-9-]{1,48}$')
                    self.assertNotIn('ARCADE', archive.read('README.md').decode())
                    self.assertIn('CPS1', archive.read('RELEASE_NOTES.md').decode())

    def test_registered_pinned_inputs_make_valid_locks(self):
        for path in (core.ROOT/'registry').glob('*.json'):
            core.select_core(path.stem)
            if core.REGISTRY.get('source_kind')!='pinned-reference':continue
            lock=core.make_lock(core.REGISTRY['bootstrap']['tag'],core.REGISTRY['bootstrap']['sha'],'0.2.0-batch1.1','a'*40)
            core.validate_lock(lock)

    def test_pinned_reference_has_explicit_unknown_version_without_fake_release(self):
        from unittest.mock import patch
        pin='a'*40
        registry={'source_kind':'pinned-reference','bootstrap':{'tag':'commit:'+pin,'sha':pin,'version':'0.0.0'}}
        with patch.object(core,'REGISTRY',registry):
            self.assertEqual(core.source_version('commit:'+pin),'0.0.0')
            self.assertEqual(core.resolve_tag('commit:'+pin),pin)

    def test_prebuilt_member_uses_registered_upstream_binary_name(self):
        from unittest.mock import patch
        with patch.object(core,'REGISTRY',{'prebuilt_binary_name':'genesis_plus_gx'}):
            self.assertEqual(core.prebuilt_location('macos-aarch64')[1],'genesis_plus_gx_libretro.dylib')

    def tearDown(self):
        if hasattr(core, 'select_core'):
            core.select_core('mgba')

    def test_each_core_has_independent_cart_identity_and_release_prefix(self):
        self.assertTrue(hasattr(core, 'select_core'), '流水线仍只支持 mGBA')
        for slug in ['mgba', 'mesen', 'bsnes', 'ppsspp']:
            core.select_core(slug)
            registry = core.REGISTRY
            lock = core.make_lock(registry['bootstrap']['tag'], registry['bootstrap']['sha'], '0.1.0-smoke.1', 'a'*40)
            self.assertEqual(lock['cart_id'], 'org.continue.core.' + slug)
            self.assertEqual(lock['resource_id'], 'org.continue.resource.core.' + slug)
            self.assertEqual(lock['release_tag'], slug + '/v0.1.0-smoke.1')

    def test_native_extraction_passes_core_profile_to_the_cli(self):
        from unittest.mock import patch
        core.select_core('bsnes')
        binary=Path('/tmp/bsnes.dylib')
        def run(arguments, **kwargs):
            self.assertEqual(arguments[2],binary)
            self.assertEqual(arguments[arguments.index('--core')+1],'bsnes')
            output=Path(arguments[arguments.index('--output')+1])
            output.write_text(json.dumps({'schema':'continue.settings.v1','settings':[]}))
            Path(arguments[arguments.index('--report')+1]).write_text(json.dumps({'unmappedOptions':[]}))
        with patch.object(core.subprocess,'run',side_effect=run):
            evidence={}
            result=core.extract_settings(binary,evidence)
        self.assertEqual(result['schema'],'continue.settings.v1')
        self.assertEqual(evidence['settings_curation'],{'unmappedOptions':[]})
        for file in ['settings/bsnes/options.json','settings/bsnes/locales/en.json','settings/bsnes/locales/zh-CN.json']:
            self.assertIn(file,core.RECIPE_FILES)

    def test_official_single_component_and_v_prefixed_versions_are_normalized(self):
        self.assertTrue(hasattr(core, 'select_core'), '缺少每 Core 正式 tag 策略')
        for slug, tag, version in [('bsnes','v115','115.0.0'), ('ppsspp','v1.20.4','1.20.4'), ('mesen','0.9.9','0.9.9')]:
            core.select_core(slug)
            lock = core.make_lock(tag, core.REGISTRY['bootstrap']['sha'], '0.1.0-smoke.1', 'a'*40)
            self.assertEqual(lock['source']['version'], version)
            releases = [{'tag_name':tag,'draft':False,'prerelease':False},
                        {'tag_name':'nightly','draft':False,'prerelease':False},
                        {'tag_name':tag+'-dev','draft':False,'prerelease':True}]
            candidate = core.select_candidate(releases, [], lambda _: core.REGISTRY['bootstrap']['sha'])
            self.assertEqual(candidate['tag'],tag)

    def test_unknown_core_and_path_traversal_are_rejected(self):
        self.assertTrue(hasattr(core, 'select_core'))
        for slug in ['../mgba', 'other', 'mgba/../../secret']:
            with self.assertRaises(core.ReleaseError):
                core.select_core(slug)

    def test_ppsspp_declares_complete_runtime_assets_mapping(self):
        self.assertTrue(hasattr(core, 'select_core'))
        core.select_core('ppsspp')
        self.assertEqual(core.REGISTRY['runtime_assets'], {'source':'assets','destination':'system/PPSSPP'})
        self.assertIn('flash0/font', core.REGISTRY['required_runtime_assets'])
        self.assertIn('compat.ini', core.REGISTRY['required_runtime_assets'])
        self.assertIn('ppge_atlas.zim', core.REGISTRY['required_runtime_assets'])

class RuntimePackageTests(unittest.TestCase):
    def tearDown(self):
        core.select_core('mgba')

    def test_ppsspp_package_binds_runtime_bytes_and_rejects_tampering(self):
        import struct,zipfile,hashlib
        core.select_core('ppsspp')
        lock=core.make_lock('v1.20.4',core.REGISTRY['bootstrap']['sha'],'0.1.0-smoke.1','a'*40)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            binary=root/'core.dylib'; binary.write_bytes(struct.pack('<IIII',0xfeedfacf,0x0100000c,0,6)+b'\0'*48)
            license_file=root/'LICENSE';license_file.write_text('GNU GENERAL PUBLIC LICENSE')
            assets={'cores/ppsspp/system/PPSSPP/'+p:b'fixed '+p.encode() for p in ['compat.ini','flash0/font/font.pgf','ppge_atlas.zim','ppge_atlas.meta']}
            with self.assertRaisesRegex(core.ReleaseError,'运行资源'):
                core.package(lock,'macos-aarch64',binary,license_file,{},root/'missing')
            report=core.package(lock,'macos-aarch64',binary,license_file,{},root/'out',assets)
            path=root/'out'/report['file']
            with zipfile.ZipFile(path) as archive:
                files={name:archive.read(name) for name in archive.namelist()}
                resource=core.tomllib.loads(files['cores/ppsspp/continue.toml'].decode())
                self.assertEqual(resource['core']['system_directory'],'system')
                self.assertEqual(files['cores/ppsspp/system/PPSSPP/compat.ini'],b'fixed compat.ini')
            files['cores/ppsspp/system/PPSSPP/compat.ini']=b'tampered runtime data'
            with zipfile.ZipFile(path,'w') as archive:
                for name,data in files.items(): archive.writestr(name,data)
            report['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();report['size_bytes']=path.stat().st_size
            with self.assertRaisesRegex(core.ReleaseError,'运行资源摘要'):
                core.verify_package(path,report,lock)

    def test_settings_packages_use_selected_core_identity_and_copy(self):
        import struct,zipfile
        settings={'schema':'continue.settings.v1','defaultLocale':'en','groups':[], 'settings':[]}
        for slug in ['mesen','bsnes','ppsspp']:
            core.select_core(slug)
            registry=core.REGISTRY
            lock=core.make_lock(registry['bootstrap']['tag'],registry['bootstrap']['sha'],'0.2.0-settings.1','a'*40)
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                binary=root/'core.dylib';binary.write_bytes(struct.pack('<IIII',0xfeedfacf,0x0100000c,0,6)+b'\0'*48)
                license_file=root/'LICENSE';license_file.write_text('GNU GENERAL PUBLIC LICENSE')
                assets={'cores/ppsspp/system/PPSSPP/'+p:b'asset' for p in ['compat.ini','flash0/font/font.pgf','ppge_atlas.zim','ppge_atlas.meta']} if slug=='ppsspp' else {}
                report=core.package(lock,'macos-aarch64',binary,license_file,{},root/'out',assets,settings=settings)
                with zipfile.ZipFile(root/'out'/report['file']) as z:
                    manifest=core.tomllib.loads(z.read('cartfile.toml').decode())
                    self.assertEqual(manifest['name']['en'], registry['name'])
                    self.assertNotIn('mGBA', z.read('README.md').decode())
                    self.assertEqual(manifest["targets"]["include"], registry['platforms'])
                    self.assertEqual(manifest['tags'], ['core'] + [p.replace('.', '-') for p in registry['platforms']])
                    self.assertIn(registry['name'],z.read('CREDITS.md').decode())
                    self.assertEqual(manifest['presentation']['cover'],'media/cover.png')
                    self.assertEqual(z.read('media/cover.png'),(core.ROOT/'media'/slug/'cover.png').read_bytes())

    def test_corresponding_source_archive_contains_fixed_submodules(self):
        import subprocess,tarfile
        core.select_core('ppsspp')
        def git(root,*args):
            return subprocess.check_output(['git','-C',str(root),'-c','user.name=Test','-c','user.email=test@example.com',*args],text=True).strip()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); source=root/'source';child=root/'child'
            for path in [source,child]:
                path.mkdir();git(path,'init','-q');(path/'README.txt').write_text(path.name+'\n');git(path,'add','.');git(path,'commit','-qm','fixture')
            git(source,'-c','protocol.file.allow=always','submodule','add',str(child),'ext/fixed')
            git(source,'commit','-qam','pin submodule')
            archive=root/'source.tar.gz';core.archive_source(source,archive)
            with tarfile.open(archive) as packed:
                self.assertEqual(packed.extractfile('ppsspp/ext/fixed/README.txt').read(),b'child\n')
                self.assertEqual(packed.pax_headers['comment'],git(source,'rev-parse','HEAD'))

class WorkflowIdentityTests(unittest.TestCase):
    def tearDown(self):
        core.select_core('mgba')

    def test_requested_core_must_match_downloaded_input_lock(self):
        core.select_core('ppsspp')
        lock=core.make_lock('v1.20.4',core.REGISTRY['bootstrap']['sha'],'0.1.0-smoke.1','a'*40)
        with self.assertRaisesRegex(core.ReleaseError,'Core.*不符'):
            core.activate_lock(lock,'mesen')

class RecipeReferenceTests(unittest.TestCase):
    def test_recipe_reference_is_idempotent_and_refuses_moved_commit(self):
        self.assertTrue(hasattr(core,'ensure_recipe_reference'),'长构建尚未锚定配方提交')
        core.select_core('mgba')
        lock=core.make_lock('0.10.5',core.REGISTRY['bootstrap']['sha'],'0.2.0','a'*40)
        refs={}
        def remote(path, method='GET', body=None, missing_ok=False):
            if method=='POST':
                refs[body['ref']]={'ref':body['ref'],'object':{'type':'commit','sha':body['sha']}}
                return refs[body['ref']]
            return refs.get('refs/'+path.split('/git/ref/')[1])
        first=core.ensure_recipe_reference(lock,remote)
        self.assertEqual(first['object']['sha'],'a'*40)
        self.assertEqual(core.ensure_recipe_reference(lock,remote),first)
        self.assertEqual(len(refs),1)
        first['object']['sha']='b'*40
        with self.assertRaisesRegex(core.ReleaseError,'引用.*不符'):
            core.ensure_recipe_reference(lock,remote)
