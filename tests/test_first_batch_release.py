"""第一批人工发行入口与无游戏/BIOS的设置探测。"""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import core_release as release
import core_settings as settings

class FirstBatchReleaseTests(unittest.TestCase):
    def test_reference_core_can_prepare_explicit_release_without_upstream_release_tag(self):
        release.select_core('fbneo')
        try:
            with tempfile.TemporaryDirectory() as temporary, patch.object(release,'api',side_effect=AssertionError('not a Release source')), patch.object(release,'run',side_effect=lambda args,*a: 'a'*40 if args[1]=='rev-parse' else ''), patch.object(release,'make_lock',return_value={'supply_policy':'prebuilt'}), patch.object(release,'require_recipe_checkout'), patch.object(release,'published_sources',return_value=[]), patch.object(release,'ensure_recipe_reference'), patch.object(release,'freeze_prebuilt'):
                result=release.prepare(release.REGISTRY['bootstrap']['tag'],'0.3.0',Path(temporary)/'lock.json','prebuilt')
                self.assertEqual(result['supply_policy'],'prebuilt')
        finally:
            release.select_core('mgba')

    def test_arcade_probe_registers_real_options_using_empty_driver_archive(self):
        root=Path(__file__).resolve().parents[1]
        raw=json.loads((root/'tests/fixtures/core-options/fbneo.json').read_text())
        def inspect(binary,stage,content):
            self.assertEqual(stage,'retro_load_game')
            self.assertEqual(content.name,'sf.zip')
            with zipfile.ZipFile(content) as archive:self.assertEqual(archive.namelist(),[])
            return raw
        with patch.object(settings,'probe',side_effect=inspect):
            description,_=settings.generate('unused.dylib','fbneo')
        self.assertEqual(len(description['settings']),16)

    def test_git_only_abi_versions_keep_unknown_snapshot_identity_in_release(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)
            lock={'source':{'sha':'a'*40,'version':'0.0.0'}}
            (directory/'input-lock.json').write_text(json.dumps(lock))
            for target in release.TARGETS:
                report={'target':target,'file':target+'.cart','evidence':{'supply_kind':'prebuilt','binary_origin':{'kind':'snapshot'},'abi':{'library_version':'git abcdef1'},'resource_version':'0.0.0-snapshot.abcdef1'}}
                (directory/(target+'.report.json')).write_text(json.dumps(report))
                (directory/report['file']).write_bytes(b'fixture')
            with patch.object(release,'validate_lock'),patch.object(release,'verify_package'):
                report=release.verify_release(directory)
            self.assertEqual(report['artifacts'][0]['evidence']['abi']['library_version'],'git abcdef1')

    def test_historical_mac_ledger_is_audited_without_mutating_old_release(self):
        import io,hashlib,zipfile
        release.select_core('mgba')
        source={'repo':release.REGISTRY['upstream_repo'],'tag':release.REGISTRY['bootstrap']['tag'],'sha':release.REGISTRY['bootstrap']['sha'],'version':'0.10.5'}
        output=io.BytesIO()
        with zipfile.ZipFile(output,'w') as archive:archive.writestr('build-report.json',json.dumps({'lock':{'source':source},'binary_sha256':'b'*64}))
        body=output.getvalue();metadata={'cart_id':release.CART_ID,'kind':'core','version':'0.3.0','bundle_sha256':hashlib.sha256(body).hexdigest(),'bundle_byte_size':len(body),'binary_sha256':'b'*64}
        self.assertEqual(release.historical_source(metadata,body)['sha'],source['sha'])
        with self.assertRaises(release.ReleaseError):release.historical_source(metadata,body+b'tampered')


    def test_gambatte_old_preview_ledger_cannot_be_used_as_new_source(self):
        import hashlib,io
        old_sha='138bcbbf311300a271896bf93a76370c72cab339'
        new_sha='b14881d382d251c75dcf465ccc9e0f1e1bb39ca9'
        release.select_core('gambatte')
        try:
            def old_ledger(version,notice_sha):
                output=io.BytesIO()
                url=f'https://github.com/libretro/gambatte-libretro/tree/{notice_sha}'
                with zipfile.ZipFile(output,'w') as archive:
                    archive.writestr('SOURCE.md',f'{url} （commit:{notice_sha}）')
                body=output.getvalue()
                return {'cart_id':release.CART_ID,'kind':'core','version':version,'bundle_sha256':hashlib.sha256(body).hexdigest(),'bundle_byte_size':len(body)},body
            self.assertEqual(release.historical_source(*old_ledger('0.3.0',old_sha))['sha'],old_sha)
            for version,sha in [('0.3.0',new_sha),('0.3.1',old_sha)]:
                with self.assertRaises(release.ReleaseError):
                    release.historical_source(*old_ledger(version,sha))
            with self.assertRaises(release.ReleaseError):
                release.make_lock('commit:'+old_sha,old_sha,'0.3.2','a'*40,'source')
            self.assertEqual(release.make_lock('commit:'+new_sha,new_sha,'0.3.2','a'*40,'source')['source']['sha'],new_sha)
        finally:
            release.select_core('mgba')
