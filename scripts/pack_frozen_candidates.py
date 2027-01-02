import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import core_capabilities

CATALOG_KEYS = ('name', 'summary', 'default_locale', 'tags', 'targets', 'description', 'publisher', 'collection')

def check_catalog(manifests):
    if not manifests:
        return
    for key in CATALOG_KEYS:
        if any(item.get(key) != manifests[0].get(key) for item in manifests[1:]):
            raise ValueError(f'同版各目标的目录字段不一致：{key}')

def apply_catalog(raw, catalog):
    for key in CATALOG_KEYS:
        raw = re.sub(rf'(?ms)^\[{key}\]\s*\n.*?(?=^\[|\Z)', '', raw)
    head, sep, tail = raw.partition('\n[')
    for key in CATALOG_KEYS:
        head = re.sub(rf'(?m)^{key}\s*=.*\n?', '', head)
    fields = {k: catalog[k] for k in CATALOG_KEYS if k in catalog}
    for key, value in fields.items():
        if not isinstance(value, dict):
            head += f'\n{key} = {json.dumps(value, ensure_ascii=False)}'
    raw = head.rstrip() + '\n' + sep + tail
    for key, value in fields.items():
        if isinstance(value, dict):
            raw += f'\n[{key}]\n' + ''.join(f'{json.dumps(k)} = {json.dumps(v, ensure_ascii=False)}\n' for k, v in value.items())
    tomllib.loads(raw)
    return raw

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)

def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode()

def input_zip(row):
    path = Path(row['path'])
    data = path.read_bytes()
    if sha(data) != row['sha256']:
        raise ValueError(f'冻结输入 SHA-256 不符：{path}')
    return zipfile.ZipFile(path)

def media_hashes(folder):
    return {p.relative_to(folder).as_posix(): sha(p.read_bytes()) for p in sorted((folder/'media').rglob('*')) if p.is_file()}

def stage(index):
    old = json.loads(index.read_text())
    groups = {}
    for item in old['candidates']:
        groups.setdefault(item['cart_id'].split('.')[-1], []).append(item)
    if len(groups) != 19 or sum(map(len, groups.values())) != 63:
        raise ValueError('输入应为 19 款、63 个本地候选；禁止混入稳定或实验制品')
    for slug, rows in groups.items():
        folder = ROOT/'packaging'/slug
        folder.mkdir(parents=True, exist_ok=False)
        if len({r['cover']['sha256'] for r in rows}) != 1:
            raise ValueError(f'{slug}: 目标封面不一致')
        base = next((r for r in rows if r['target']['os']=='macos'), rows[0])
        with input_zip(base) as z:
            manifest = tomllib.loads(z.read('cartfile.toml').decode())
            media = {}
            for role, original in manifest['presentation'].items():
                if role not in ('cover', 'icon', 'label', 'screenshots'):
                    continue
                if not isinstance(original,(str,list)):
                    continue
                for path in (original if isinstance(original,list) else [original]):
                    if path not in z.namelist():
                        continue
                    name = f'media/{role}{Path(path).suffix}' if role != 'screenshots' else f'media/screenshots/{Path(path).name}'
                    write(folder/name,z.read(path));media[role] = [*media.get(role,[]),name] if role=='screenshots' else name
            if sha((folder/media['cover']).read_bytes()) != base['cover']['sha256']:
                raise ValueError(f'{slug}: 封面摘要不符')
            if 'README.md' in z.namelist():
                readme = z.read('README.md')
            else:
                readme = f'# {slug}\n\n{manifest["description"]}\n\n请使用合法取得的游戏文件。部分平台或游戏需要另行提供系统文件。\n'.encode()
            write(folder/'README.md',readme)
            if 'CREDITS.md' in z.namelist():
                write(folder/'CREDITS.md', z.read('CREDITS.md'))
            release = z.read('RELEASE_NOTES.md') if 'RELEASE_NOTES.md' in z.namelist() else b''
            write(folder/'RELEASE_NOTES.md', '# 此版调整\n\n- 封面和说明随核心卡带一起打包。适用目标中的核心二进制保持原样。\n\n'.encode() + release)
        digests = media_hashes(folder)
        write(folder/'media-provenance.json',encode(dict(core=slug,source_cart_sha256=base['sha256'],source_cover_path=base['cover']['path'],source_cover_sha256=base['cover']['sha256'],inherited_media_provenance='Prior verified local candidate; original upstream/rights evidence remains in frozen source cart.',media_sha256=digests)))
        write(folder/'frozen-inputs.json',encode(dict(schema='continue.core-frozen-inputs.v1',channel='local-review-only',publish_enabled=False,media=media,targets=rows)))

def pack(tool, out, cores=(), revision=2):
    records=[]
    for lock in sorted((ROOT/'packaging').glob('*/frozen-inputs.json')):
        folder=lock.parent; slug=folder.name; spec=json.loads(lock.read_text()); provenance=json.loads((folder/'media-provenance.json').read_text())
        if cores and slug not in cores:
            continue
        catalog_path=folder/'catalog.json'
        catalog=json.loads(catalog_path.read_text()) if catalog_path.is_file() else None
        registry = ROOT/'registry'/f'{slug}.json'
        platforms = json.loads(registry.read_text())['platforms'] if registry.exists() else spec['targets'][0]['core']['platforms']
        def project(raw):
            fields = dict(catalog if catalog is not None else tomllib.loads(raw))
            fields['targets'] = {'include': platforms}
            fields.setdefault('tags', ['core'])
            return apply_catalog(raw.replace('continue.cartfile.v1', 'continue.cartfile.v2'),fields)
        manifests=[]
        for row in spec['targets']:
            with input_zip(row) as archive:
                text=archive.read('cartfile.toml').decode()
            manifests.append(tomllib.loads(project(text)))
        check_catalog(manifests)
        if not spec['media'].get('cover') or provenance['media_sha256'] != media_hashes(folder):
            raise ValueError(f'{slug}: 包装媒体缺失或未更新摘要')
        for row in spec['targets']:
            target=f'{row["target"]["os"]}-{row["target"]["arch"]}'; version=row['version']+f'.repack.{revision}'; dest=out/slug/target
            dest.mkdir(parents=True,exist_ok=False)
            with tempfile.TemporaryDirectory(dir=dest) as name, input_zip(row) as z:
                stage_dir=Path(name); old=z.read('cartfile.toml').decode(); manifest=tomllib.loads(old)
                old_core=row['core']['entrypoint']
                if sha(z.read(old_core)) != row['core']['binary_sha256'] or z.testzip():
                    raise ValueError(f'{slug}/{target}: 二进制摘要或 ZIP CRC 不符')
                for member in z.namelist():
                    p=PurePosixPath(member)
                    if p.is_absolute() or '..' in p.parts:
                        raise ValueError(member)
                    if not member.endswith('/') and member!='cartfile.toml':
                        write(stage_dir/member,z.read(member))
                resource_paths = [p for p in stage_dir.rglob('continue.toml') if tomllib.loads(p.read_text()).get('type') == 'core']
                if len(resource_paths) != 1:
                    raise ValueError(f'{slug}/{target}: 核心资源数量不符')
                resource_path = resource_paths[0]
                capabilities = core_capabilities.load(slug, target)
                resource_path.write_text(core_capabilities.apply(resource_path.read_text(), capabilities))
                old = project(old)
                media=dict(spec['media'])
                for path in provenance['media_sha256']:
                    write(stage_dir/path,(folder/path).read_bytes())
                for path in ('README.md','RELEASE_NOTES.md','media-provenance.json'):
                    write(stage_dir/path,(folder/path).read_bytes())
                if 'CREDITS.md' not in z.namelist() and (folder/'CREDITS.md').is_file():
                    write(stage_dir/'CREDITS.md',(folder/'CREDITS.md').read_bytes())
                presentation={**manifest.get('presentation',{}),**media}
                for key in ('screenshots',):
                    if key not in media: presentation.pop(key,None)
                if sha((stage_dir/presentation['cover']).read_bytes())!=row['cover']['sha256']:
                    raise ValueError(f'{slug}/{target}: 禁止改动已审核封面字节')
                included=set(manifest['include']['paths']) | set(provenance['media_sha256']) | {'README.md','RELEASE_NOTES.md','media-provenance.json'}
                if (stage_dir/'CREDITS.md').exists(): included.add('CREDITS.md')
                directories = {x for x in included if x.endswith('/')}
                included = {x for x in included if not any(x != d and x.startswith(d) for d in directories)}
                old=re.sub(r'(?m)^version\s*=.*$',f'version = {json.dumps(version)}',old,count=1)
                old=re.sub(r'(?ms)^\[include\]\s*\n.*?(?=^\[|\Z)', '[include]\npaths = '+json.dumps(sorted(included),ensure_ascii=False)+'\n\n', old,count=1)
                block='[presentation]\n'+''.join(f'{k} = {json.dumps(v,ensure_ascii=False)}\n' for k,v in presentation.items())+'\n'
                old=re.sub(r'(?ms)^\[presentation\]\s*\n.*?(?=^\[|\Z)',lambda _:block,old,count=1) if '[presentation]' in old else old+'\n'+block
                write(stage_dir/'cartfile.toml',old.encode())
                cart=dest/f'{slug}-{version}-{target}.cart'
                for command in [('inspect',stage_dir),('pack',stage_dir,'--out',cart),('verify',cart),('verify-core',cart)]:
                    p=subprocess.run([str(tool),*map(str,command)],capture_output=True);write(dest/(command[0]+'.log'),p.stdout+p.stderr);p.check_returncode()
                with zipfile.ZipFile(cart) as final:
                    if final.testzip() or sha(final.read(old_core))!=row['core']['binary_sha256'] or sha(final.read(presentation['cover']))!=row['cover']['sha256']:
                        raise ValueError(f'{slug}/{target}: 成品摘要不符')
                    actual_resource = tomllib.loads(final.read(resource_path.relative_to(stage_dir).as_posix()).decode())
                    if actual_resource['core'].get('capabilities') != capabilities:
                        raise ValueError(f'{slug}/{target}: 核心能力与配方不符')
                    for path in ('README.md','RELEASE_NOTES.md','media-provenance.json'):
                        if final.read(path)!=(folder/path).read_bytes(): raise ValueError(path)
                records.append(dict(core=slug,target=target,version=version,cart=str(cart),sha256=sha(cart.read_bytes()),size_bytes=cart.stat().st_size,binary_sha256=row['core']['binary_sha256'],cover_sha256=row['cover']['sha256'],source_cart_sha256=row['sha256'],screenshots=len(media.get('screenshots',[])),recipe=str(lock.relative_to(ROOT)),published=False,install_enabled=False,pending=row['pending']))
                print(slug,target,flush=True)
    write(out/'index.json',encode(dict(channel='local-review-only',published=False,install_enabled=False,records=records)))
    write(out/'SHA256SUMS',''.join(f'{r["sha256"]}  {Path(r["cart"]).relative_to(out)}\n' for r in records).encode())

if __name__ == '__main__':
    parser=argparse.ArgumentParser(); subs=parser.add_subparsers(required=True,dest='command')
    subs.add_parser('stage').add_argument('index',type=Path)
    p=subs.add_parser('pack'); p.add_argument('--tool',required=True,type=Path); p.add_argument('--out',required=True,type=Path); p.add_argument('--core',action='append',default=[]); p.add_argument('--revision',type=int,default=2)
    args=parser.parse_args()
    stage(args.index) if args.command=='stage' else pack(args.tool,args.out,args.core,args.revision)
