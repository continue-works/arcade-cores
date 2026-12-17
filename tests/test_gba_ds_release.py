import copy
import struct
import sys
import tempfile
import zipfile
from unittest.mock import patch
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import core_release as p
from gba_ds_recipe import windows_runtime_notices

class GbaDsProducerTests(unittest.TestCase):
    def tearDown(self):
        p.select_core('mgba')

    def test_exact_dependency_order_and_four_target_lock(self):
        p.select_core('gba-ds')
        sha='091e5e2e51e8b5da427c020f911350d98cd2d53e'
        lock=p.make_lock('commit:'+sha,sha,'1.9.2','a'*40,'source',True)
        dependency=lock['gba_ds_dependency']
        self.assertEqual(dependency['sha'],'143adf5aa2a60c6036810b0cd72445e13d74b0e6')
        self.assertEqual(len(dependency['patches']),11)
        self.assertEqual(dependency['patches'][0]['path'],'gba-fast-memory.patch')
        self.assertEqual(dependency['patches'][-1]['path'],'rewind-pending-diff.patch')
        self.assertEqual(len(lock['targets']),4)
        self.assertEqual(p.target_source(lock,'android-aarch64'),lock['source'])
        wrong=copy.deepcopy(lock)
        wrong['gba_ds_dependency']['patches'].reverse()
        with self.assertRaisesRegex(p.ReleaseError,'libmGBA'):
            p.validate_lock(wrong)
        with self.assertRaises(p.ReleaseError):
            p.make_lock('commit:'+sha,sha,'1.9.2','a'*40,'prebuilt',True)
        with self.assertRaisesRegex(p.ReleaseError,'四目标'):
            p.make_lock('commit:'+sha,sha,'1.9.2','a'*40,'source',False)

    def test_legacy_mgba_android_still_has_two_distinct_sources(self):
        p.select_core('mgba')
        sha=p.REGISTRY['bootstrap']['sha']
        lock=p.make_lock('commit:'+sha,sha,'0.3.6','a'*40,'source',True)
        self.assertNotIn('gba_ds_dependency',lock)
        self.assertNotEqual(p.target_source(lock,'android-aarch64'),lock['source'])

    def test_source_preflight_reads_remotes_without_creating_recipe_reference(self):
        p.select_core('gba-ds')
        source = p.REGISTRY['bootstrap']
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(p, 'run', side_effect=['a' * 40, '']),
            patch.object(p, 'require_recipe_checkout'),
            patch.object(p, 'resolve_tag', return_value=source['sha']),
            patch.object(p, 'resolve_target_source', return_value=source['sha']),
            patch.object(p, 'published_sources', return_value=[]),
            patch.object(p, 'ensure_recipe_reference') as register,
            patch.object(p, 'freeze_prebuilt') as freeze,
        ):
            output = Path(directory) / 'input-lock.json'
            lock = p.prepare(source['tag'], '1.9.2', output, 'source', True,
                             preflight=True)
            self.assertEqual(len(lock['targets']), 4)
            self.assertTrue(output.is_file())
            register.assert_not_called()
            freeze.assert_not_called()

    def test_preflight_rejects_prebuilt_without_reading_remotes(self):
        p.select_core('gba-ds')
        with patch.object(p, 'api') as api:
            with self.assertRaisesRegex(p.ReleaseError, 'preflight'):
                p.prepare('v1.9.2', '1.9.2', Path('unused.json'), 'prebuilt', True,
                          preflight=True)
            api.assert_not_called()

    def test_windows_notices_require_exact_msys2_package_paths(self):
        files = ('crt/COPYING', 'crt/COPYING.MinGW-w64-runtime.txt',
                 'crt/COPYING.MinGW-w64.txt', 'gcc/COPYING.RUNTIME',
                 'gcc/COPYING3', 'winpthreads/COPYING')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in files:
                path = root / name
                path.parent.mkdir(exist_ok=True)
                path.write_text('fixture notice', encoding='utf-8')
            with patch.dict('os.environ', {'CONTINUE_GBA_DS_MINGW_NOTICE_DIR': directory}):
                self.assertEqual(set(windows_runtime_notices()), {root / name for name in files})
                (root / 'crt/COPYING.MinGW-w64-runtime.txt').unlink()
                with self.assertRaisesRegex(ValueError, 'crt/COPYING.MinGW-w64-runtime.txt'):
                    windows_runtime_notices()

    def test_windows_cmake_uses_all_three_real_executables(self):
        from gba_ds_recipe import windows_toolchain
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('gcc', 'g++', 'windres'):
                (root / f'x86_64-w64-mingw32-{name}.exe').touch()
            cc, arguments = windows_toolchain(root / 'x86_64-w64-mingw32-gcc.exe')
            self.assertTrue(cc.endswith('x86_64-w64-mingw32-gcc.exe'))
            self.assertIn('-DGBADS_LIBRARY=ON', arguments)
            self.assertIn('-DCMAKE_SYSTEM_NAME=Windows', arguments)
            for cmake, tool in (('C', 'gcc'), ('CXX', 'g++'), ('RC', 'windres')):
                self.assertIn('-DCMAKE_'+cmake+'_COMPILER='+(root/f'x86_64-w64-mingw32-{tool}.exe').as_posix(), arguments)
            (root / 'x86_64-w64-mingw32-windres.exe').unlink()
            with self.assertRaisesRegex(ValueError, 'windres'):
                windows_toolchain(root / 'x86_64-w64-mingw32-gcc.exe')

    def test_actual_cart_describes_crc_not_ppsspp_runtime(self):
        p.select_core('gba-ds')
        sha=p.REGISTRY['bootstrap']['sha']
        lock=p.make_lock('commit:'+sha,sha,'1.9.2','a'*40,'source',True)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            binary=root/'gba_ds_libretro.dylib'
            binary.write_bytes(struct.pack('<IIII',0xfeedfacf,0x0100000c,0,6)+b'\0'*48)
            license_path=root/'LICENSE'
            license_path.write_text('GNU GENERAL PUBLIC LICENSE',encoding='utf-8')
            data={'cores/gba-ds/rom-crc32.txt':b'1234abcd\n'}
            settings={'schema':'continue.settings.v1','defaultLocale':'en','groups':[],'settings':[]}
            report=p.package(lock,'macos-aarch64',binary,license_path,{},root/'out',data,settings=settings)
            with zipfile.ZipFile(root/'out'/report['file']) as cart:
                text=cart.read('SOURCE.md').decode()
                self.assertNotIn('PPSSPP',text)
                self.assertIn('rom-crc32.txt',text)
