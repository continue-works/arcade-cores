import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import core_settings as settings

class OptionDefaultTests(unittest.TestCase):
    def test_v2_null_default_is_not_an_override(self):
        rows = (settings.DefinitionV2 * 3)()
        for i in range(2):
            rows[i].key = f'key{i}'.encode()
            rows[i].values[0].value = b'first'
        rows[1].default_value = b'first'
        self.assertEqual([s['id'] for s in settings.description_v1(rows)['settings']], ['key1'])

    def test_fbneo_uses_stable_english_option_values(self):
        with patch.object(settings, 'probe', return_value={}) as probe, patch.object(settings, 'curate'):
            settings.generate('fixture', 'fbneo', content='driver.zip')
        self.assertEqual(probe.call_args.kwargs.get('language'), 0)
