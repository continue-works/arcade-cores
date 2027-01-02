import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class PlatformIdentityTest(unittest.TestCase):
    def test_every_core_declares_qualified_platforms(self):
        for path in (ROOT / 'registry').glob('*.json'):
            with self.subTest(core=path.stem):
                ids = json.loads(path.read_text())['platforms']
                self.assertTrue(ids)
                self.assertEqual(len(ids), len(set(ids)))
                for key in ids:
                    self.assertRegex(key, r'^platform\.[a-z0-9-]+$')
