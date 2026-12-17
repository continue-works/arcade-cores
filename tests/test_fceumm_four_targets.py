from unittest.mock import patch
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import core_release as p


class FceummFourTargetTests(unittest.TestCase):
    def setUp(self):
        p.select_core('fceumm')

    def tearDown(self):
        p.select_core('mgba')

    def lock(self, version='0.3.2'):
        ref=p.REGISTRY['bootstrap']
        return p.make_lock(ref['tag'],ref['sha'],version,'a'*40,'source',include_android=True)

    def test_four_targets_share_exact_source_and_one_archive(self):
        lock=self.lock()
        self.assertEqual(lock['targets'][-1],p.ANDROID)
        self.assertEqual(p.target_source(lock,p.ANDROID),lock['source'])
        self.assertEqual(len({p.target_source(lock,target)['sha'] for target in lock['targets']}),1)
        self.assertTrue(p.source_abi_version_matches(lock['source'],'(SVN) fb919fb'))
        self.assertFalse(p.source_abi_version_matches(lock['source'],'(SVN) fb919fc'))
        self.assertEqual(p.android_recipe()['build_system'],'libretro-make')
        self.assertEqual(p.android_recipe()['api'],28)
        self.assertEqual(p.android_recipe()['ndk_make_options'],{'platform':'unix','ARCH':'aarch64','use_dynarec':0,'HAVE_HDPACK':1})
        self.assertEqual(p.android_recipe()['expected_binary_sha256'],
                         '68178c83250a3c03475de12ef768c99313487830bd98e7423bbed5170d1a0fff')
        with self.assertRaises(p.ReleaseError):
            self.lock('0.3.1')
        lock['target_sources']={p.ANDROID:{**lock['source'],'sha':'a'*40}}
        with self.assertRaises(p.ReleaseError):
            p.validate_lock(lock)

    def test_mgba_keeps_its_two_distinct_sources(self):
        p.select_core('mgba')
        ref=next(iter(p.REGISTRY['manual_source_snapshots']))
        lock=p.make_lock('commit:'+ref,ref,'0.3.6','a'*40,'source',include_android=True)
        self.assertNotEqual(p.target_source(lock,p.ANDROID),lock['source'])
        self.assertEqual(p.android_recipe().get('build_system','cmake'),'cmake')

    def test_workflow_does_not_publish_and_cli_requires_verified_android(self):
        workflow=(p.ROOT/'.github/workflows/release.yml').read_text()
        self.assertIn("inputs.verify_only != true && inputs.core != 'fceumm'",workflow)
        lock=self.lock()
        old_targets=lock['targets'][:-1]
        with patch.object(p,'verify_release',return_value={'lock':{**lock,'targets':old_targets}}), patch.object(p,'api') as api:
            with self.assertRaisesRegex(p.ReleaseError,'必须包含已验包的 Android 目标'):
                p.publish('unused')
            api.assert_not_called()
        with patch.object(p,'verify_release',return_value={'lock':lock}), patch.object(p,'require_recipe_checkout',side_effect=RuntimeError('Reached exact recipe check')) as gate:
            with self.assertRaisesRegex(RuntimeError,'Reached exact recipe check'):
                p.publish('unused')
            gate.assert_called_once_with(lock)
