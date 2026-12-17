import copy
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import core_release as p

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
