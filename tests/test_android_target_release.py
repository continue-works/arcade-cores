import copy
import io
import json
import shutil
import struct
import zipfile
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import core_release as p

DESKTOP = '7a12d6d4b9acb14c0ae62c9166b6a2f3d08007f6'
ANDROID = '0756cfb071bf1031b60777cfa02efa360a015c32'
TARGET = 'android-aarch64'


class MultiSourceTests(unittest.TestCase):
    def setUp(self):
        p.select_core('mgba')

    def lock(self, android=True):
        return p.make_lock('commit:'+DESKTOP, DESKTOP, '0.3.6', 'a'*40, 'source', include_android=android)

    def test_explicit_four_target_lock_does_not_change_desktop_only_schema(self):
        desktop = self.lock(False)
        self.assertEqual(desktop['targets'], ['macos-aarch64','windows-x86_64','linux-x86_64'])
        self.assertNotIn('target_sources',desktop)
        self.assertEqual(self.lock()['targets'], desktop['targets']+[TARGET])
        self.assertEqual(p.target_source(self.lock(),TARGET),
                         {'repo':'libretro/mgba','tag':'commit:'+ANDROID,'version':'0.11.0','sha':ANDROID})
        self.assertEqual(p.target_source(self.lock(),'macos-aarch64'),desktop['source'])

    def test_refuses_substituted_target_repo_or_source_or_legacy_pipeline(self):
        lock = self.lock()
        for key, forbidden in [('repo','mgba-emu/mgba'), ('sha',DESKTOP), ('version','0.10.5')]:
            other = copy.deepcopy(lock)
            other['target_sources'][TARGET][key] = forbidden
            with self.assertRaises(p.ReleaseError):
                p.validate_lock(other)
        for key, value in [('targets',p.TARGETS), ('supply_policy','auto')]:
            other = copy.deepcopy(lock)
            other[key] = value
            with self.assertRaises(p.ReleaseError):
                p.validate_lock(other)

    def test_android_does_not_apply_windows_patch_or_share_source(self):
        lock=self.lock()
        with patch.object(p,'run') as git:
            self.assertIsNone(p.apply_source_patch(lock,TARGET,Path('/absent')))
        git.assert_not_called()
        self.assertIsNone(p.required_source_patch(lock,TARGET))
        self.assertEqual(p.required_source_patch(lock,'windows-x86_64')['upstream_sha'],DESKTOP)
        self.assertEqual(p.source_license_files(p.target_source(lock,TARGET)),
                         ['LICENSE','src/third-party/inih/LICENSE.txt'])

    def test_four_target_verifier_preserves_patch_fork_and_notices(self):
        lock=self.lock()
        desktop_dma=b'upstream DMA before Windows correction'
        android_dma=b'Android upstream DMA; never apply desktop change'
        with (tempfile.TemporaryDirectory() as temporary,
              patch.dict(p.REGISTRY['windows_source_patch'],before_sha256=p.digest(desktop_dma))):
            root=Path(temporary)
            directory=root/'release'
            directory.mkdir()
            archives={}
            for src,dma in ((lock['source'],desktop_dma),(lock['target_sources'][TARGET],android_dma)):
                filename=f"mgba-source-{src['sha']}.tar.gz"
                out=directory/filename
                notices={'LICENSE':b'Mozilla Public License: '+src['repo'].encode(),
                         'src/third-party/inih/LICENSE.txt':b'inih: '+src['repo'].encode()}
                files={'version.cmake':b'set(LIB_VERSION_MAJOR 0)\nset(LIB_VERSION_MINOR 11)\nset(LIB_VERSION_PATCH 0)\n',
                       'CMakeLists.txt':b'cmake', '.gitlab-ci.yml':b'ci',
                       'src/platform/libretro/libretro.c':b'core','src/gba/dma.c':dma,**notices}
                with tarfile.open(out,'w:gz',format=tarfile.PAX_FORMAT,pax_headers={'comment':src['sha']}) as a:
                    for name,content in files.items():
                        info=tarfile.TarInfo('mgba/'+name);info.size=len(content)
                        a.addfile(info,io.BytesIO(content))
                archives[src['sha']]=({'file':filename,'sha256':p.sha256(out),'size_bytes':out.stat().st_size},notices)
            spec=p.required_source_patch(lock,'windows-x86_64')
            asset=directory/spec['asset']
            shutil.copyfile(p.ROOT/spec['path'],asset)
            reports={}
            for target in lock['targets']:
                binary=root/(target+'.fixture')
                binary.write_bytes(binary_header(target))
                source=p.target_source(lock,target)
                archive,notices=archives[source['sha']]
                license_file=root/(target+'.license')
                license_file.write_bytes(b'\n'.join(notices.values()))
                data={'supply_kind':'source','source_archive':archive,
                      'source_notices':{name:p.digest(value) for name,value in notices.items()}}
                if target==TARGET:
                    data['android_runtime']={'abi':'arm64-v8a','sdk':36,'page_size':16384,
                                             'payload_sha256':p.sha256(binary)}
                if target=='windows-x86_64':
                    data['source_patch']=spec
                reports[target]=p.package(lock,target,binary,license_file,data,directory)
            summary=p.verify_release(directory)
            required={spec['asset'],*(r[0]['file'] for r in archives.values())}
            self.assertEqual({x['file'] for x in summary['source_patches']+summary['source_archives']},required)
            for name in required:
                self.assertIn(name,(directory/'SHA256SUMS').read_text())
            with zipfile.ZipFile(directory/reports[TARGET]['file']) as cart:
                text=cart.read('SOURCE.md').decode()
                self.assertIn('https://github.com/libretro/mgba/tree/'+ANDROID,text)
                self.assertNotIn(DESKTOP,text)
                self.assertNotIn(spec['asset'],text)
                self.assertNotIn(spec['sha256'],text)
                self.assertIn(b'libretro/mgba',cart.read('LICENSE'))
                self.assertNotIn(b'mgba-emu/mgba',cart.read('LICENSE'))
            with zipfile.ZipFile(directory/reports['windows-x86_64']['file']) as cart:
                text=cart.read('SOURCE.md').decode()
                self.assertIn(DESKTOP,text)
                self.assertIn(spec['asset'],text)
                self.assertIn(spec['sha256'],text)
                self.assertNotIn(ANDROID,text)
            # An Android builder cannot smuggle in the audited Windows-only patch record.
            android_data=dict(reports[TARGET]['evidence'],source_patch=spec)
            with self.assertRaisesRegex(p.ReleaseError,'Windows 源码补丁构建报告不符'):
                p.package(lock,TARGET,root/(TARGET+'.fixture'),root/(TARGET+'.license'),android_data,root/'bad')
            # Verify checks the published patch independently of both archives and package checks.
            (directory/'release-report.json').unlink()
            asset.unlink()
            with self.assertRaisesRegex(p.ReleaseError,'Windows 对应源码补丁'):
                p.verify_release(directory)
            shutil.copyfile(p.ROOT/spec['path'],asset)
            with patch.dict(p.REGISTRY['windows_source_patch'],before_sha256=p.digest(android_dma)):
                with self.assertRaises(p.ReleaseError):
                    p.verify_release(directory)


def binary_header(target):
    data=bytearray(128)
    if target=='macos-aarch64':
        data[:8]=b'\xcf\xfa\xed\xfe\x0c\x00\x00\x01'
    elif target=='windows-x86_64':
        data[:2]=b'MZ'
        struct.pack_into('<I',data,60,64)
        data[64:68]=b'PE\0\0'
        struct.pack_into('<H',data,68,0x8664)
    else:
        data[:6]=b'\x7fELF\x02\x01'
        struct.pack_into('<H',data,18,62 if target=='linux-x86_64' else 183)
        if target==TARGET:
            data.extend(b'\0'*64)
            struct.pack_into('<Q',data,32,64)
            struct.pack_into('<HH',data,54,56,1)
            struct.pack_into('<IIQQQQ',data,64,4,0,128,0,0,24)
            struct.pack_into('<III',data,128,8,4,1)
            data[140:148]=b'Android\0'
    return data
