"""发布策略与真实 ZIP 包验证；不依赖网络或产品仓库。"""
import copy
import hashlib
import io
import subprocess
import tarfile
import importlib.util
import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/core_release.py'
if SCRIPT.exists():
    spec = importlib.util.spec_from_file_location('core_release', SCRIPT)
    core = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(core)
else:
    core = None

SHA = '26b7884bc25a5933960f3cdcd98bac1ae14d42e2'
TARGETS = ['macos-aarch64', 'windows-x86_64', 'linux-x86_64']

def release(tag, **kwargs):
    return {'tag_name': tag, 'draft': False, 'prerelease': False, **kwargs}

class ReleasePolicyTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(core, '固定发布脚本尚未实现')

    def test_only_new_stable_release_is_candidate(self):
        releases = [release('0.10.5'), release('0.11.0-beta', prerelease=True),
                    release('nightly'), release('0.10.6', draft=True), release('0.9.9')]
        result = core.select_candidate(releases, [], lambda tag: SHA)
        self.assertEqual(result['tag'], '0.10.5')
        self.assertEqual(result['sha'], SHA)
        self.assertIsNone(core.select_candidate(releases, [result], lambda tag: SHA))

    def test_previously_adopted_version_blocks_downgrade(self):
        self.assertIsNone(core.select_candidate([release('0.9.9')],
                         [{'tag': '0.10.5', 'sha': SHA}], lambda tag: SHA))

    def test_moved_old_tag_fails_even_when_new_version_exists(self):
        with self.assertRaisesRegex(core.ReleaseError, '移动'):
            core.select_candidate([release('0.10.6')], [{'tag': '0.10.5', 'sha': SHA}],
                                  lambda tag: 'a' * 40)

    def test_network_failure_never_means_no_updates(self):
        def failed(_tag):
            raise OSError('network unavailable')
        with self.assertRaises(OSError):
            core.select_candidate([release('0.10.5')], [], failed)

    def test_published_release_is_never_overwritten(self):
        with self.assertRaisesRegex(core.ReleaseError, '覆盖'):
            core.validate_publication({'draft': False, 'assets': []}, {'a.cart': '1' * 64})

    def test_draft_conflicting_assets_are_not_overwritten(self):
        existing = {'draft': True, 'assets': [{'name': 'a.cart', 'digest': 'sha256:' + '2'*64}]}
        with self.assertRaisesRegex(core.ReleaseError, '覆盖'):
            core.validate_publication(existing, {'a.cart': '1'*64})
        existing['assets'][0]['digest'] = 'sha256:' + '1'*64
        self.assertEqual(core.validate_publication(existing, {'a.cart': '1'*64}), [])

class ReviewRegressionTests(unittest.TestCase):
    def test_macos_bundle_has_no_install_name_but_keeps_system_dependency_checks(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            binary=Path(directory)/'core.dylib'
            binary.write_bytes(struct.pack('<IIII',0xfeedfacf,0x0100000c,0,8))
            listing='core:\n\t/usr/lib/libSystem.B.dylib (compatibility version 1.0.0)'
            with patch.object(core,'run',side_effect=[listing,'core:']):
                self.assertEqual(core.native_dependencies(binary,'macos-aarch64'),listing)

    def test_new_source_cart_version_follows_maintenance_release(self):
        self.assertTrue(hasattr(core, 'allocate_cart_version'), '未实现独立 Cart 版本分配')
        self.assertEqual(core.allocate_cart_version([{'cart_version':'0.1.0-smoke.1'}]), '0.1.0')
        self.assertEqual(core.allocate_cart_version([{'cart_version':'1.2.9'}, {'cart_version':'1.2.10'}]), '1.2.11')
        self.assertEqual(core.allocate_cart_version([{'cart_version':'2.0.0-rc.1'}, {'cart_version':'1.99.1'}]), '2.0.0')

    def test_source_archive_uses_git_blob_bytes_even_when_autocrlf_is_enabled(self):
        self.assertTrue(hasattr(core, 'archive_source'), '源码归档仍受平台换行配置影响')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(['git','init','-q',root], check=True)
            subprocess.run(['git','-C',root,'config','core.autocrlf','false'], check=True)
            (root/'README.txt').write_bytes(b'original source\nsecond line\n')
            subprocess.run(['git','-C',root,'add','.'], check=True)
            subprocess.run(['git','-C',root,'-c','user.name=Test','-c','user.email=test@example.com','commit','-qm','fixture'], check=True)
            subprocess.run(['git','-C',root,'config','core.autocrlf','true'], check=True)
            archive = root/'source.tar.gz'
            core.archive_source(root, archive)
            with tarfile.open(archive) as source:
                self.assertEqual(source.extractfile('mgba/README.txt').read(), b'original source\nsecond line\n')

    def test_dirty_recipe_and_changed_recipe_commit_are_rejected(self):
        self.assertTrue(hasattr(core, 'require_recipe_checkout'), '缺少构建与发布前配方核验')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(['git','init','-q',root], check=True)
            file = root/'recipe.py'
            file.write_text('original')
            subprocess.run(['git','-C',root,'add','.'], check=True)
            subprocess.run(['git','-C',root,'-c','user.name=Test','-c','user.email=test@example.com','commit','-qm','fixture'], check=True)
            commit = subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],text=True).strip()
            lock = {'recipe':{'commit':commit, 'files':{'recipe.py':hashlib.sha256(b'original').hexdigest()}}}
            core.require_recipe_checkout(lock, root)
            file.write_text('modified')
            with self.assertRaisesRegex(core.ReleaseError, '配方|工作区'):
                core.require_recipe_checkout(lock, root)
            file.write_text('original')
            lock['recipe']['commit'] = 'a'*40
            with self.assertRaisesRegex(core.ReleaseError, '配方'):
                core.require_recipe_checkout(lock, root)

class DependencyTests(unittest.TestCase):
    def test_macos_install_name_is_not_an_external_dependency(self):
        listing = 'core:\n\tmgba_libretro.dylib (compatibility version 0.0.0)\n\t/usr/lib/libSystem.B.dylib (compatibility version 1.0.0)'
        self.assertIsNotNone(core)
        self.assertTrue(hasattr(core, 'validate_macos_dependencies'), '尚未区分自身 install name')
        core.validate_macos_dependencies(listing, 'mgba_libretro.dylib')

    def test_macos_homebrew_dependency_is_rejected(self):
        self.assertIsNotNone(core)
        self.assertTrue(hasattr(core, 'validate_macos_dependencies'), '尚未区分自身 install name')
        with self.assertRaisesRegex(core.ReleaseError, '非系统'):
            core.validate_macos_dependencies('core:\n\t/opt/homebrew/lib/libz.dylib (compatibility version 1.0.0)', 'mgba_libretro.dylib')

class PackageTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(core, '固定发布脚本尚未实现')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.lock = core.make_lock('0.10.5', SHA, '0.1.0-smoke.1', 'a'*40)
        self.license = self.root / 'LICENSE'
        self.license.write_text('Mozilla Public License Version 2.0\n')
        # 真实容器头供目标核验；原生 ABI 冒烟由 build 执行。
        self.binary = self.root / 'mgba.dylib'
        self.binary.write_bytes(struct.pack('<IIII', 0xfeedfacf, 0x0100000c, 0, 6) + b'\0'*48)
        self.archive = self.root / f'mgba-source-{SHA}.tar.gz'
        with tarfile.open(self.archive, 'w:gz', format=tarfile.PAX_FORMAT, pax_headers={'comment': SHA}) as archive:
            files = {'mgba/version.cmake': 'set(LIB_VERSION_MAJOR 0)\nset(LIB_VERSION_MINOR 10)\nset(LIB_VERSION_PATCH 5)',
                     'mgba/CMakeLists.txt': 'project(mGBA)', 'mgba/LICENSE': 'Mozilla Public License Version 2.0',
                     'mgba/src/third-party/inih/LICENSE.txt': 'BSD license',
                     'mgba/src/third-party/blip_buf/license.txt': 'GNU LESSER GENERAL PUBLIC LICENSE'}
            for name, data in files.items():
                data = data.encode()
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        self.evidence = {'compiler': 'fixture compiler', 'dependencies': 'fixture system only',
                         'abi': {'retro_api_version': 1}, 'cmake_cache': 'fixture',
                         'source_archive': {'file':self.archive.name, 'sha256':hashlib.sha256(self.archive.read_bytes()).hexdigest(),
                                            'size_bytes':self.archive.stat().st_size}}

    def package(self):
        return core.package(self.lock, 'macos-aarch64', self.binary, self.license,
                            self.evidence, self.root / 'out')

    def test_cover_and_provenance_are_declared_packaged_and_verified(self):
        report=self.package()
        path=self.root/'out'/report['file']
        with zipfile.ZipFile(path) as archive:
            manifest=core.tomllib.loads(archive.read('cartfile.toml').decode())
            self.assertEqual(manifest['presentation']['cover'],'media/cover.png')
            self.assertIn('media/',manifest['include']['paths'])
            self.assertEqual(archive.read('media/cover.png'),(core.ROOT/'media/mgba/cover.png').read_bytes())
            provenance=json.loads(archive.read('media/provenance.json'))
            self.assertEqual(provenance['cover_sha256'],hashlib.sha256(archive.read('media/cover.png')).hexdigest())
            files={name:archive.read(name) for name in archive.namelist()}
        self.assertIn('media/mgba/cover.png',core.RECIPE_FILES)
        files['media/cover.png']+=b'tampered'
        with zipfile.ZipFile(path,'w') as archive:
            for name,body in files.items():archive.writestr(name,body)
        report['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        report['size_bytes']=path.stat().st_size
        with self.assertRaisesRegex(core.ReleaseError,'展示素材摘要'):
            core.verify_package(path,report,self.lock)

    def test_configured_cart_tool_inspects_packs_and_verifies(self):
        from unittest.mock import patch
        calls = []
        def execute(args, cwd=None):
            calls.append(args[1])
            if args[1] == 'pack':
                source = Path(args[2])
                output = Path(args[args.index('--out')+1])
                with zipfile.ZipFile(output, 'w') as archive:
                    for file in source.rglob('*'):
                        if file.is_file():
                            archive.write(file, file.relative_to(source).as_posix())
            return ''
        with patch.dict(core.os.environ, {'CONTINUE_CART_BIN':'cart-tool'}), patch.object(core, 'run', side_effect=execute):
            self.package()
        self.assertEqual(calls, ['inspect', 'pack', 'verify', 'verify-core'])

    def test_per_core_capabilities_are_preserved(self):
        from unittest.mock import patch
        caps={'save_states':'none','game_save':'sram','screens':'single','bottom_touch':False,
              'rewind':False,'fast_forward':True,'cheats':True,'disc_swap':False,
              'achievements':True,'netplay':False,'microphone':False,'gyroscope':True,
              'camera':False,'bios_optional':['gba_bios.bin'],'bios_required':[]}
        with patch.dict(core.REGISTRY, {'capabilities':caps}):
            report=self.package()
            path=self.root/'out'/report['file']
            with zipfile.ZipFile(path) as z:
                resource=core.tomllib.loads(z.read('cores/mgba/continue.toml').decode())
                self.assertEqual(resource['core']['capabilities'],caps)
            core.verify_package(path,report,self.lock)

    def test_settings_are_bound_to_binary_and_verified_in_cart(self):
        settings = {'schema':'continue.settings.v1','defaultLocale':'en','groups':[],
                    'settings':[{'id':'model','group':None,'type':'choice','title':{'en':'Model'},
                    'description':{},'default':'auto','choices':[{'value':'auto','label':{'en':'Automatic'}}]}]}
        report = core.package(self.lock, 'macos-aarch64', self.binary, self.license,
                              self.evidence, self.root / 'settings-out', settings=settings)
        path = self.root / 'settings-out' / report['file']
        core.verify_package(path, report, self.lock)
        with zipfile.ZipFile(path) as cart:
            resource = core.tomllib.loads(cart.read('cores/mgba/continue.toml').decode())
            self.assertEqual(resource['core']['settings'], 'settings.json')
            self.assertEqual(resource['core']['settings_binary_sha256'], report['binary_sha256'])
            self.assertEqual(json.loads(cart.read('cores/mgba/settings.json')), settings)

    def test_player_guide_and_credits_are_packaged_separately(self):
        report = self.package()
        with zipfile.ZipFile(self.root / 'out' / report['file']) as archive:
            readme = archive.read('README.md').decode()
            credits = archive.read('CREDITS.md').decode()
            self.assertIn('BIOS', readme)
            self.assertNotIn('https://github.com/', readme)
            self.assertNotIn('LICENSE', readme)
            self.assertIn('由 Continue 封装', credits)
            self.assertIn('SOURCE.md', credits)
            self.assertIn('LICENSE', credits)
            self.assertEqual(archive.read('LICENSE'), self.license.read_bytes())

    def test_package_has_independent_cart_resource_versions_and_full_provenance(self):
        report = self.package()
        path = self.root / 'out' / report['file']
        core.verify_package(path, report, self.lock)
        with zipfile.ZipFile(path) as cart:
            manifest = core.tomllib.loads(cart.read('cartfile.toml').decode())
            resource = core.tomllib.loads(cart.read('cores/mgba/continue.toml').decode())
            self.assertEqual(manifest['id'], 'org.continue.core.mgba')
            self.assertEqual(manifest['version'], '0.1.0-smoke.1')
            self.assertEqual(manifest['artifact']['target'], {'os':'macos', 'arch':'aarch64'})
            self.assertEqual(resource['version'], '0.10.5')
            self.assertEqual(resource['id'], 'org.continue.resource.core.mgba')
            self.assertIn(SHA, cart.read('SOURCE.md').decode())
            self.assertIn('LICENSE', cart.namelist())

    def test_tampered_cart_is_rejected(self):
        report = self.package()
        path = self.root / 'out' / report['file']
        with path.open('ab') as output:
            output.write(b'tampered')
        with self.assertRaisesRegex(core.ReleaseError, '摘要|大小'):
            core.verify_package(path, report, self.lock)

    def test_wrong_target_cannot_be_packaged(self):
        with self.assertRaisesRegex(core.ReleaseError, '目标'):
            core.package(self.lock, 'linux-x86_64', self.binary, self.license,
                         self.evidence, self.root / 'out')

    def test_manifest_identity_tampering_is_rejected_even_with_updated_outer_hash(self):
        report = self.package()
        path = self.root / 'out' / report['file']
        with zipfile.ZipFile(path) as archive:
            files = {n: archive.read(n) for n in archive.namelist()}
        files['cartfile.toml'] = files['cartfile.toml'].replace(b'org.continue.core.mgba', b'org.evil.core.mgba')
        with zipfile.ZipFile(path, 'w') as archive:
            for name, data in files.items():
                archive.writestr(name, data)
        report['sha256'] = core.sha256(path)
        report['size_bytes'] = path.stat().st_size
        with self.assertRaisesRegex(core.ReleaseError, '身份'):
            core.verify_package(path, report, self.lock)

    def test_incomplete_release_cannot_be_published(self):
        self.package()
        core.write_json(self.root/'out/input-lock.json', self.lock)
        with self.assertRaisesRegex(core.ReleaseError, '目标集合'):
            core.verify_release(self.root/'out')

    def test_complete_release_requires_source_and_generates_persistent_audit(self):
        import hashlib
        out = self.root / 'out'
        self.package()
        elf = bytearray(64)
        elf[:6] = b'\x7fELF\x02\x01'
        struct.pack_into('<H', elf, 18, 62)
        pe = bytearray(128)
        pe[:2] = b'MZ'
        struct.pack_into('<I', pe, 60, 64)
        pe[64:68] = b'PE\0\0'
        struct.pack_into('<H', pe, 68, 0x8664)
        for target, data in [('linux-x86_64', elf), ('windows-x86_64', pe)]:
            self.binary.write_bytes(data)
            core.package(self.lock, target, self.binary, self.license, self.evidence, out)
        with self.assertRaisesRegex(core.ReleaseError, '源码归档'):
            core.verify_release(out)
        archive = out / f'mgba-source-{SHA}.tar.gz'
        archive.write_bytes(self.archive.read_bytes())
        result = core.verify_release(out)
        self.assertEqual({r['target'] for r in result['artifacts']}, set(TARGETS))
        self.assertEqual(result['source_archive']['sha256'], hashlib.sha256(self.archive.read_bytes()).hexdigest())
        self.assertEqual(json.loads((out/'release-report.json').read_text())['lock']['source']['sha'], SHA)
        self.assertIn('release-report.json', (out/'SHA256SUMS').read_text())
        archive.write_bytes(b'changed source archive')
        with self.assertRaisesRegex(core.ReleaseError, '归档|全发布报告'):
            core.verify_release(out)

    def test_arbitrary_source_bytes_are_rejected_even_with_matching_report_digest(self):
        out = self.root / 'out'
        out.mkdir()
        archive = out / self.archive.name
        archive.write_bytes(b'not an archive')
        # 构建报告也一致时仍必须核验真实归档结构和源码身份。
        self.evidence['source_archive'] = {'file':archive.name, 'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(), 'size_bytes':archive.stat().st_size}
        for target in TARGETS:
            if target.startswith('linux'):
                data = bytearray(64); data[:6] = b'\x7fELF\x02\x01'; struct.pack_into('<H', data, 18, 62)
                self.binary.write_bytes(data)
            elif target.startswith('windows'):
                data = bytearray(128); data[:2] = b'MZ'; struct.pack_into('<I', data, 60, 64); data[64:68] = b'PE\0\0'; struct.pack_into('<H', data, 68, 0x8664)
                self.binary.write_bytes(data)
            core.package(self.lock, target, self.binary, self.license, self.evidence, out)
        with self.assertRaisesRegex(core.ReleaseError, '归档'):
            core.verify_release(out)

    def test_source_pin_cannot_be_mutated(self):
        lock = copy.deepcopy(self.lock)
        lock['source']['sha'] = 'b'*40
        with self.assertRaisesRegex(core.ReleaseError, '来源'):
            core.validate_lock(lock)

if __name__ == '__main__':
    unittest.main()
