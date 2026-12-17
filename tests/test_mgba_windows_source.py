import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'scripts'))
import core_release as p

REV='7a12d6d4b9acb14c0ae62c9166b6a2f3d08007f6'
WIN='windows-x86_64'


class WindowsSourceTests(unittest.TestCase):
    def setUp(self):
        p.select_core('mgba')
        self.lock=p.make_lock('commit:'+REV,REV,'0.3.5','a'*40,'source')

    def test_windows_matching_source_requires_recipe_bound_patch(self):
        spec=p.required_source_patch(self.lock,WIN)
        self.assertEqual(spec['sha256'],self.lock['recipe']['files'][spec['path']])
        self.assertEqual(spec['sha256'],hashlib.sha256((p.ROOT/spec['path']).read_bytes()).hexdigest())
        self.assertFalse(p.required_source_patch(self.lock,'macos-aarch64'))
        self.assertFalse(p.required_source_patch(self.lock,'linux-x86_64'))
        old=p.make_lock('0.10.5','26b7884bc25a5933960f3cdcd98bac1ae14d42e2','0.3.5','a'*40,'source')
        self.assertFalse(p.required_source_patch(old,WIN))

    def test_wrong_patch_bytes_cannot_be_applied(self):
        candidate=p.required_source_patch(self.lock,WIN)
        with tempfile.TemporaryDirectory() as tmp, patch.object(p,'ROOT',Path(tmp)), patch.object(p,'run') as git:
            path=Path(tmp)/candidate['path']
            path.parent.mkdir(parents=True)
            path.write_bytes(b'bad patch')
            with self.assertRaisesRegex(p.ReleaseError,'补丁摘要'):
                p.apply_source_patch(self.lock,WIN,Path(tmp))
            git.assert_not_called()
