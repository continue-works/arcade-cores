from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import core_release as p
from build_recipes import build_native


class GambatteWindowsTests(unittest.TestCase):
    def setUp(self):
        p.select_core('gambatte')

    def tearDown(self):
        p.select_core('mgba')

    def test_link_is_static_and_keeps_netlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=root/'Source checkout'
            source.mkdir()
            invocations=[]
            def record(args):
                invocations.append(list(map(str,args)))
                (source/'gambatte_libretro.dll').touch()
                return ''
            build_native('gambatte',p.REGISTRY,{},'windows-x86_64',source,root/'output',record)
            cmd=invocations[-1]
            script=cmd[4]
            self.assertIn('-static -Wl,-Map,continue-native-link.map',script)
            self.assertIn('HAVE_NETWORK=1',script)
            self.assertIn('PATH=/mingw64/bin:/usr/bin:',script)
            self.assertIn(r"lib(win)?pthread\.a\(",script)
            subprocess.run(['bash','-n','-c',script],check=True)

    def test_notice_is_verified_and_rejects_dynamic_thread_library(self):
        notice=b'Synthetic test notice only\n'
        pin={**p.REGISTRY['windows_thread_runtime'],'notice_sha256':p.digest(notice)}
        evidence={'static_thread_runtime':{**pin,'linked_entries':['libpthread.a(thread.o)']},
                  'toolchain_runtime_notices':{'winpthreads/COPYING':pin['notice_sha256']},
                  'dependencies':'    KERNEL32.dll\n    msvcrt.dll\n    WS2_32.dll'}
        source=f'Pinned source {pin["source_url"]} {pin["source_sha256"]} {pin["source_commit"]}'
        with patch.dict(p.REGISTRY,windows_thread_runtime=pin):
            payload=b'Core license'+p.THREAD_NOTICE_MARKER+notice
            p.verify_windows_thread_runtime('windows-x86_64',evidence,source,payload)
            for broken in [{**evidence,'dependencies':evidence['dependencies']+'\n    libwinpthread-1.dll'},
                           {**evidence,'static_thread_runtime':{**pin,'linked_entries':[]}}]:
                with self.assertRaises(p.ReleaseError):
                    p.verify_windows_thread_runtime('windows-x86_64',broken,source,payload)
            with self.assertRaises(p.ReleaseError):
                p.verify_windows_thread_runtime('windows-x86_64',evidence,source,payload+b'changed')
            with self.assertRaises(p.ReleaseError):
                p.verify_windows_thread_runtime('linux-x86_64',evidence,source,payload)
