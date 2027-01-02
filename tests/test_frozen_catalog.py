import importlib.util
from pathlib import Path
import tomllib
import unittest

spec = importlib.util.spec_from_file_location('frozen', Path(__file__).resolve().parents[1]/'scripts/pack_frozen_candidates.py')
frozen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frozen)


class FrozenCatalogTests(unittest.TestCase):
    def test_same_release_has_identical_catalog_on_distinct_targets(self):
        base = 'name = "old"\nsummary = "old"\ndescription = "old"\npublisher = "Continue"\n[artifact.target]\nos = "{target}"\narch = "aarch64"\n'
        manifest = dict(name={'en':'Shared'},summary={'en':'Shared summary'},description='Shared description',tags=['core'],targets={'include':['platform.nes']},publisher='Continue',default_locale='en')
        raws = [base.replace('{target}', t) for t in ('android','macos')]
        raws[1] = raws[1].replace('description = "old"','description = "desktop"')
        with self.assertRaisesRegex(ValueError, 'description'):
            frozen.check_catalog([tomllib.loads(raw) for raw in raws])
        result = [tomllib.loads(frozen.apply_catalog(raw, manifest)) for raw in raws]
        frozen.check_catalog(result)
        self.assertEqual([x['artifact']['target']['os'] for x in result], ['android','macos'])
        self.assertEqual(result[0]['targets'], manifest['targets'])
        self.assertEqual(result[0]['name'], manifest['name'])
