import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('core_release', Path(__file__).resolve().parents[1]/'scripts/core_release.py')
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

class CoverContractTests(unittest.TestCase):
    def test_new_package_requires_16_by_10_and_authorized_matching_source(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            cover = b'\x89PNG\r\n\x1a\n' + b'\0' * 8 + struct.pack('>II', 1280, 800)
            (folder/'cover.png').write_bytes(cover)
            (folder/'icon.png').write_bytes(cover)
            provenance = {'cover_sha256': hashlib.sha256(cover).hexdigest(), 'icon_sha256': hashlib.sha256(cover).hexdigest(), 'public_distribution': 'authorized'}
            (folder/'provenance.json').write_text(json.dumps(provenance))
            self.assertEqual(core.validate_new_cover(folder)['media/cover.png'], cover)
            for width, height in [(1200, 600), (0, 0)]:
                (folder/'cover.png').write_bytes(cover[:16] + struct.pack('>II', width, height))
                with self.assertRaisesRegex(core.ReleaseError, '16:10.*cover.png'):
                    core.validate_new_cover(folder)
            (folder/'cover.png').write_bytes(cover)
            provenance['public_distribution'] = 'unknown'
            (folder/'provenance.json').write_text(json.dumps(provenance))
            with self.assertRaisesRegex(core.ReleaseError, '授权'):
                core.validate_new_cover(folder)
            provenance['public_distribution'] = 'authorized'
            provenance['cover_sha256'] = '0' * 64
            (folder/'provenance.json').write_text(json.dumps(provenance))
            with self.assertRaisesRegex(core.ReleaseError, '摘要'):
                core.validate_new_cover(folder)
