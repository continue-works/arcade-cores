import copy
import sys
import io
import zipfile
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import core_release as release

COMMIT = '7a12d6d4b9acb14c0ae62c9166b6a2f3d08007f6'
SNAPSHOT = 'commit:' + COMMIT
RECIPE = '1' * 40


class MgbaSnapshotTests(unittest.TestCase):
    def setUp(self):
        release.select_core('mgba')

    def snapshot_lock(self):
        return release.make_lock(SNAPSHOT, COMMIT, '0.4.0-preview.1', RECIPE, 'source')

    def test_only_the_explicit_same_repository_snapshot_is_locked(self):
        lock = self.snapshot_lock()
        self.assertEqual(lock['source'], {'repo':'mgba-emu/mgba','tag':SNAPSHOT,
                                          'sha':COMMIT,'version':'0.11.0'})
        for forbidden in ('f' * 40, '0756cfb071bf1031b60777cfa02efa360a015c32'):
            changed=copy.deepcopy(lock)
            changed['source']['sha']=forbidden
            with self.assertRaises(release.ReleaseError):
                release.validate_lock(changed)
        with self.assertRaises(release.ReleaseError):
            release.make_lock('commit:'+'a'*40,'a'*40,'0.4.0-preview.1',RECIPE,'source')
        with self.assertRaises(release.ReleaseError):
            release.make_lock(SNAPSHOT,COMMIT,'0.4.0-preview.1',RECIPE,'auto')

    def test_snapshot_uses_exact_commit_api_not_tag_or_latest(self):
        with patch.object(release,'api',return_value={'sha':COMMIT}) as api:
            self.assertEqual(release.resolve_tag(SNAPSHOT),COMMIT)
            api.assert_called_once_with(f'repos/mgba-emu/mgba/commits/{COMMIT}')
        with patch.object(release,'api',return_value={'sha':'a'*40}):
            with self.assertRaises(release.ReleaseError):
                release.resolve_tag(SNAPSHOT)

    def test_notice_and_binary_identity_follow_locked_source(self):
        source=self.snapshot_lock()['source']
        notices=release.source_license_files(source)
        self.assertEqual(notices,['LICENSE','src/third-party/inih/LICENSE.txt'])
        self.assertIn('src/third-party/blip_buf/license.txt',
                      release.source_license_files({'tag':'0.10.5'}))
        self.assertTrue(release.source_abi_version_matches(source,'0.11-1-7a12d6d'))
        self.assertFalse(release.source_abi_version_matches(source,'0.11-1-0756cfb'))
        self.assertFalse(release.source_abi_version_matches(source,'0.10-1-7a12d6d'))
        self.assertFalse(release.source_abi_version_matches(source,'0.11.0'))

    def test_scheduled_updates_check_snapshot_but_still_select_stable(self):
        known=[{'tag':'0.10.5','sha':'a'*40}, {'tag':SNAPSHOT,'sha':COMMIT}]
        upstream=[{'tag_name':'0.11.0','draft':False,'prerelease':False}]
        revisions={'0.10.5':'a'*40,SNAPSHOT:COMMIT,'0.11.0':'b'*40}
        self.assertEqual(release.select_candidate(upstream,known,revisions.__getitem__),
                         {'tag':'0.11.0','sha':'b'*40})

    def test_old_single_target_cart_still_resolves_original_stable_source(self):
        historical=release.REGISTRY['historical_bootstrap']
        self.assertEqual(release.REGISTRY['bootstrap']['tag'],SNAPSHOT)
        self.assertEqual(historical['tag'],'0.10.5')
        with io.BytesIO() as buffer:
            with zipfile.ZipFile(buffer,'w') as archive:
                archive.writestr('SOURCE.md',f"mgba-emu/mgba {historical['sha']}")
            body=buffer.getvalue()
        report={'cart_id':release.CART_ID,'kind':'core','bundle_sha256':release.digest(body),
                'bundle_byte_size':len(body)}
        self.assertEqual(release.historical_source(report,body)['sha'],historical['sha'])

    def test_snapshot_refuses_before_writable_prepare_if_policy_is_auto(self):
        with patch.object(release,'ensure_recipe_reference') as remote:
            with self.assertRaisesRegex(release.ReleaseError, '源码'):
                release.prepare(SNAPSHOT,'0.4.0-preview.1','not-written.json','auto')
            remote.assert_not_called()
