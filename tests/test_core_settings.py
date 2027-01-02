"""Core ABI → Continue 设置描述；使用内存 ABI 表，不执行外部二进制。"""
import ctypes as c
import json
import importlib.util
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

class CoreSettingsTests(unittest.TestCase):
    def test_explicit_exclusion_keeps_machine_specific_choices_out_of_cart(self):
        import core_settings as s
        raw={'schema':'continue.settings.v1','defaultLocale':'en','groups':[],'settings':[{'id':'host-interface','group':None,'type':'choice','title':{'en':'Interface'},'description':{},'default':'auto','choices':[{'value':'auto','label':{'en':'Auto'}},{'value':'host-specific','label':{'en':'Private interface'}}]}]}
        profile={'schema':'continue.core-settings-profile.v1','groups':[],'options':{},'excludedOptions':{'host-interface':'Only meaningful on the running machine'}}
        result,report=s.curate(raw,profile,{'en':{'groups':{},'options':{}}})
        self.assertEqual(result['settings'],[])
        self.assertEqual(report['excludedOptions'],profile['excludedOptions'])
        self.assertNotIn('host-specific',json.dumps(result))

    def test_invalid_upstream_default_is_rejected_before_packaging(self):
        import core_settings as s
        raw={'schema':'continue.settings.v1','defaultLocale':'en','groups':[],'settings':[{'id':'clock','group':None,'type':'choice','title':{'en':'Clock'},'description':{},'default':'100%','choices':[{'value':'100','label':{'en':'100%'}}]}]}
        with self.assertRaisesRegex(ValueError,'clock'):
            s.curate(raw,{'schema':'continue.core-settings-profile.v1','groups':[],'options':{}},{'en':{'groups':{},'options':{}}})

    def test_explicit_init_probe_collects_options_without_loading_content(self):
        import core_settings as s
        from unittest.mock import MagicMock, patch
        rows=(s.Variable*2)();rows[0]=s.Variable(b'flag',b'Flag; OFF|ON')
        lib=MagicMock();lib.retro_api_version.return_value=1
        callbacks=[]
        lib.retro_set_environment.side_effect=callbacks.append
        lib.retro_init.side_effect=lambda:callbacks[0](16,c.cast(rows,c.c_void_p))
        with patch.object(s.c,'CDLL',return_value=lib):result=s.probe('/core.dylib',stage='retro_init')
        self.assertEqual(result['settings'][0]['id'],'flag')
        lib.retro_deinit.assert_called_once()
        lib.retro_load_game.assert_not_called()

    def test_bsnes_player_help_covers_every_option_and_group_with_sources(self):
        root=Path(__file__).resolve().parents[1]/'settings/bsnes'
        profile=json.loads((root/'options.json').read_text())
        sources=json.loads((root/'sources.json').read_text())
        for locale in ['en','zh-CN']:
            content=json.loads((root/'locales'/f'{locale}.json').read_text())
            for key in profile['options']:
                self.assertTrue(content['options'][key].get('description'),key)
                self.assertTrue(sources['options'][key],key)
                self.assertTrue(set(sources['options'][key]) <= set(sources['sources']),key)
            for key in profile['groups']:
                self.assertTrue(content['groups'][key].get('description'),key)
                self.assertTrue(set(sources['groups'][key]) <= set(sources['sources']),key)

    def test_registered_profiles_cover_recorded_core_options_and_keep_identity(self):
        import core_settings as s
        root=Path(__file__).resolve().parents[1]
        for core in ['mgba','mesen','bsnes','ppsspp']:
            with self.subTest(core=core):
                raw=json.loads((root/'tests/fixtures/core-options'/f'{core}.json').read_text())
                directory=root/'settings'/core
                profile=json.loads((directory/'options.json').read_text())
                locales={path.stem:json.loads(path.read_text()) for path in (directory/'locales').glob('*.json')}
                result,report=s.curate(raw,profile,locales)
                # 历史 PPSSPP fixture 不含新快照增加的两个选项。
                absent = ['ppsspp_depth_raster', 'ppsspp_vr_mode'] if core == 'ppsspp' else []
                self.assertEqual(report,{'unmappedOptions':[],'absentOptions':absent,'absentChoices':{},'missingTranslations':{'en':[],'zh-CN':[]}})
                before={x['id']:(x['default'],[c['value'] for c in x['choices']]) for x in raw['settings']}
                after={x['id']:(x['default'],[c['value'] for c in x['choices']]) for x in result['settings']}
                self.assertEqual(before,after)
                self.assertGreater(len(result['groups']),1)
                self.assertEqual(set(profile['options']),set(locales['zh-CN']['options']))

    def test_complex_first_batch_chinese_covers_titles_help_and_choices(self):
        import core_settings as s
        root=Path(__file__).resolve().parents[1]
        for core in ['melonds-ds','mupen64plus-next','parallel-n64','pcsx-rearmed','swanstation']:
            with self.subTest(core=core):
                directory=root/'settings'/core
                raw=json.loads((root/'tests/fixtures/core-options'/f'{core}.json').read_text())
                profile=json.loads((directory/'options.json').read_text())
                locales={p.stem:json.loads(p.read_text()) for p in (directory/'locales').glob('*.json')}
                result,report=s.curate(raw,profile,locales)
                self.assertEqual(report['missingTranslations']['zh-CN'],[])
                for row in result['settings']:
                    self.assertTrue(row['title'].get('zh-CN'),row['id'])
                    self.assertTrue(row['description'].get('zh-CN'),row['id'])
                for group in result['groups']:
                    self.assertTrue(group['description'].get('zh-CN'),group['id'])

    def test_first_batch_portable_profiles_preserve_binary_options_and_exclusions(self):
        import core_settings as s
        root=Path(__file__).resolve().parents[1]
        cores=['snes9x','fceumm','nestopia','gambatte','sameboy','mupen64plus-next','parallel-n64','melonds-ds','desmume','genesis-plus-gx','picodrive','beetle-pce','beetle-psx-hw','swanstation','pcsx-rearmed']
        for core in cores:
            with self.subTest(core=core):
                raw=json.loads((root/'tests/fixtures/core-options'/f'{core}.json').read_text())
                directory=root/'settings'/core
                profile=json.loads((directory/'options.json').read_text())
                locales={p.stem:json.loads(p.read_text()) for p in (directory/'locales').glob('*.json')}
                result,report=s.curate(raw,profile,locales)
                excluded=set(profile.get('excludedOptions',{}))
                before={x['id']:(x['default'],[c['value'] for c in x['choices']]) for x in raw['settings'] if x['id'] not in excluded}
                after={x['id']:(x['default'],[c['value'] for c in x['choices']]) for x in result['settings']}
                self.assertEqual(before,after)
                self.assertEqual(report['unmappedOptions'],[])
                for row in result['settings']:
                    self.assertTrue(row['description'].get('en'),row['id'])
                for group in result['groups']:
                    self.assertTrue(group['description'].get('zh-CN'),group['id'])

    def test_arcade_profiles_preserve_global_values_and_exclude_game_specific_switches(self):
        import core_settings as s
        root=Path(__file__).resolve().parents[1]
        for core,expected in [('fbneo',16),('mame-2003-plus',21)]:
            raw=json.loads((root/'tests/fixtures/core-options'/f'{core}.json').read_text())
            profile=json.loads((root/'settings'/core/'options.json').read_text())
            locales={p.stem:json.loads(p.read_text()) for p in (root/'settings'/core/'locales').glob('*.json')}
            result,report=s.curate(raw,profile,locales)
            self.assertEqual(len(result['settings']),expected)
            self.assertTrue(report['excludedOptions'])
            self.assertFalse(any(row['id'].startswith('fbneo-dipswitch-') or '_mslug_' in row['id'] for row in result['settings']))
            before={row['id']:(row['default'],[c['value'] for c in row['choices']]) for row in raw['settings'] if row['id'] not in profile['excludedOptions']}
            after={row['id']:(row['default'],[c['value'] for c in row['choices']]) for row in result['settings']}
            self.assertEqual(before,after)

    def test_curated_groups_order_and_locale_override_preserve_raw_values(self):
        import core_settings as s
        raw={'schema':'continue.settings.v1','defaultLocale':'en','groups':[], 'settings':[
            {'id':'second','group':None,'title':{'en':'Second'},'description':{},'type':'choice','default':'ON','choices':[{'value':'ON','label':{'en':'On','zh-CN':'上游开启'}},{'value':'OFF','label':{'en':'Off'}}]},
            {'id':'first','group':None,'title':{'en':'First'},'description':{},'type':'choice','default':'a','choices':[{'value':'a','label':{'en':'A'}}]}]}
        profile={'schema':'continue.core-settings-profile.v1','groups':['audio','video'],'options':{
            'first':{'group':'video'},'second':{'group':'audio','presentation':{'control':'switch','onValue':'ON','offValue':'OFF'}}}}
        locales={'en':{'groups':{'audio':{'title':'Audio'},'video':{'title':'Video'}},'options':{}},
                 'zh-CN':{'groups':{'audio':{'title':'声音'},'video':{'title':'画面'}},'options':{'second':{'title':'开关','description':'说明','choices':{'ON':'开启','removed':'旧候选'}}}}}
        result,report=s.curate(raw,profile,locales)
        self.assertEqual([x['id'] for x in result['settings']],['second','first'])
        self.assertEqual(result['groups'][0]['title'],{'en':'Audio','zh-CN':'声音'})
        setting=result['settings'][0]
        self.assertEqual(setting['title']['zh-CN'],'开关')
        self.assertEqual(setting['description']['zh-CN'],'说明')
        self.assertEqual(setting['default'],'ON')
        self.assertEqual([x['value'] for x in setting['choices']],['ON','OFF'])
        self.assertEqual(setting['choices'][0]['label']['zh-CN'],'开启')
        self.assertEqual(raw['settings'][0]['choices'][0]['label']['zh-CN'],'上游开启')
        self.assertEqual(report['unmappedOptions'],[])
        self.assertEqual(report['absentChoices'],{'second':{'zh-CN':['removed']}})

    def test_curated_profile_reports_drift_and_keeps_new_options(self):
        import core_settings as s
        raw={'schema':'continue.settings.v1','defaultLocale':'en','groups':[], 'settings':[
            {'id':'new','group':None,'title':{'en':'New'},'description':{},'type':'choice','default':'x','choices':[{'value':'x','label':{'en':'X'}}]}]}
        profile={'schema':'continue.core-settings-profile.v1','groups':[],'options':{'old':{'group':None}}}
        result,report=s.curate(raw,profile,{'en':{'groups':{},'options':{}},'zh-CN':{'groups':{},'options':{}}})
        self.assertEqual(report['unmappedOptions'],['new'])
        self.assertEqual(report['absentOptions'],['old'])
        self.assertEqual(result['settings'][0]['group'],'uncategorized')
        self.assertEqual(result['settings'][0]['default'],'x')
        self.assertIn('new.title',report['missingTranslations']['zh-CN'])

    def test_curated_profile_rejects_bad_group_and_switch(self):
        import core_settings as s
        raw={'schema':'continue.settings.v1','defaultLocale':'en','groups':[], 'settings':[
            {'id':'flag','group':None,'title':{'en':'Flag'},'description':{},'type':'choice','default':'OFF','choices':[{'value':'OFF','label':{'en':'Off'}},{'value':'ON','label':{'en':'On'}}]}]}
        locale={'en':{'groups':{},'options':{}}}
        for option in [{'group':'typo'}, {'group':None,'presentation':{'control':'switch','onValue':'enabled','offValue':'OFF'}}, {'group':None,'default':'ON'}]:
            with self.subTest(option=option), self.assertRaises(ValueError):
                s.curate(raw,{'schema':'continue.core-settings-profile.v1','groups':[],'options':{'flag':option}},locale)

    def test_v2_choices_categories_default_and_translation(self):
        import core_settings as s
        values = (s.Value * 128)()
        values[0] = s.Value(b'auto', b'Automatic')
        values[1] = s.Value(b'gb', b'Game Boy')
        defs = (s.DefinitionV2 * 2)()
        defs[0] = s.DefinitionV2(b'model', b'Model', None, b'Choose model', None, b'video', values, b'gb')
        categories = (s.Category * 2)()
        categories[0] = s.Category(b'video', b'Video', None)
        options = s.OptionsV2(categories, defs)
        local_defs = (s.DefinitionV2 * 2)()
        local_values = (s.Value * 128)()
        local_values[0] = s.Value(b'gb', '掌机'.encode())
        local_defs[0] = s.DefinitionV2(b'model', '机型'.encode(), None, None, None, b'video', local_values, b'auto')
        local_categories = (s.Category * 2)()
        local_categories[0] = s.Category(b'video', '画面'.encode(), None)
        local = s.OptionsV2(local_categories, local_defs)
        result = s.description(options, local)
        setting = result['settings'][0]
        self.assertEqual(result['schema'], 'continue.settings.v1')
        self.assertEqual(result['groups'][0]['title']['zh-CN'], '画面')
        self.assertEqual(setting['default'], 'gb')
        self.assertEqual(setting['title']['zh-CN'], '机型')
        self.assertEqual(setting['choices'][1]['label']['zh-CN'], '掌机')
        self.assertEqual(setting['choices'][0]['value'], 'auto')

    def test_v0_preserves_machine_values_and_first_default(self):
        import core_settings as s
        rows = (s.Variable * 2)()
        rows[0] = s.Variable(b'mesen_region', b'Region; Auto|NTSC|PAL|Dendy')
        result = s.description_v0(rows)
        option = result['settings'][0]
        self.assertEqual(option['default'], 'Auto')
        self.assertEqual(option['title'], {'en':'Region'})
        self.assertEqual([c['value'] for c in option['choices']], ['Auto','NTSC','PAL','Dendy'])
        self.assertEqual(result['groups'], [])

    def test_presentation_keeps_raw_choices_and_checks_switch_values(self):
        import core_settings as s
        description={'schema':'continue.settings.v1','defaultLocale':'en','groups':[], 'settings':[{'id':'flag','type':'choice','default':'OFF','choices':[{'value':'OFF','label':{'en':'Off'}},{'value':'ON','label':{'en':'On'}}]}]}
        hint={'flag':{'control':'switch','onValue':'ON','offValue':'OFF','featured':True},'not-in-binary':{'control':'select','featured':True}}
        s.apply_presentation(description,hint)
        self.assertEqual(description['settings'][0]['default'],'OFF')
        self.assertEqual(description['settings'][0]['presentation'],hint['flag'])
        self.assertEqual(len(description['settings']),1)
        with self.assertRaises(ValueError):
            s.apply_presentation(description,{'flag':{'control':'switch','onValue':'enabled','offValue':'OFF'}})

    def test_probe_copies_v2_declaration_during_environment_registration(self):
        import core_settings as s
        from unittest.mock import MagicMock, patch
        values=(s.Value*128)(); values[0]=s.Value(b'OFF',None); values[1]=s.Value(b'ON',None)
        definitions=(s.DefinitionV2*2)(); definitions[0]=s.DefinitionV2(b'flag',b'Flag',None,None,None,None,values,b'OFF')
        options=s.OptionsV2(None,definitions)
        library=MagicMock(); library.retro_api_version.return_value=1
        library.retro_set_environment.side_effect=lambda callback: callback(67,c.cast(c.byref(options),c.c_void_p))
        with patch.object(s.c,'CDLL',return_value=library):
            result=s.probe('/native/core.dylib')
        self.assertEqual(result['settings'][0]['id'],'flag')

    def test_v1_missing_default_uses_first_value(self):
        import core_settings as s
        values = (s.Value * 128)()
        values[0] = s.Value(b'enabled', None)
        defs = (s.DefinitionV1 * 2)()
        defs[0] = s.DefinitionV1(b'flag', b'Flag', None, values, None)
        result = s.description_v1(defs)
        self.assertEqual(result['settings'][0]['default'], 'enabled')

if __name__ == '__main__':
    unittest.main()
