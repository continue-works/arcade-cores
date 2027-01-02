"""源码强制目标必须对应已复核的特殊需求。"""
import json
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class SupplyDecisions(unittest.TestCase):
    def test_ppsspp_no_longer_forces_source_for_desktop_targets(self):
        recipe=json.loads((ROOT/'registry/ppsspp.json').read_text())
        self.assertEqual(recipe.get('source_only_targets',[]),[])
    def test_swanstation_windows_retains_documented_static_runtime_build(self):
        recipe=json.loads((ROOT/'registry/swanstation.json').read_text())
        self.assertEqual(recipe['source_only_targets'],['windows-x86_64'])
        self.assertIn('VCRUNTIME',recipe['source_build_reasons']['windows-x86_64'])
    def test_noncommercial_cores_are_blocked_before_official_publish(self):
        import sys
        sys.path.insert(0,str(ROOT/'scripts'))
        import core_release as release
        try:
            for core in ['fbneo','mame-2003-plus','genesis-plus-gx','picodrive','snes9x']:
                release.select_core(core)
                with self.assertRaisesRegex(release.ReleaseError,'非商用'):
                    release.publish(ROOT/'nonexistent-do-not-publish')
        finally:
            release.select_core('mgba')
if __name__=='__main__':unittest.main()
