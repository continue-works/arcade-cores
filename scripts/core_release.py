#!/usr/bin/env python3
"""正式版本触发 → 固定预编译输入或源码 → 原生验证 → 不可覆盖的 Cart Release。"""
import argparse
import ctypes
import hashlib
import gzip
import io
import posixpath
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import prebuilt
CORE = 'mgba'
REGISTRY = json.loads((ROOT / 'registry/mgba.json').read_text(encoding='utf-8'))
TARGETS = REGISTRY['targets']
CART_ID = 'org.continue.core.mgba'
RESOURCE_ID = 'org.continue.resource.core.mgba'
STABLE = re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$')
RECIPE_FILES = ('scripts/core_release.py', 'scripts/build_recipes.py', 'scripts/prebuilt.py', 'scripts/core_settings.py', 'registry/mgba.json', 'mise.toml', '.github/workflows/release.yml', 'media/mgba/cover.png', 'media/mgba/icon.png', 'media/mgba/provenance.json') + tuple(path.relative_to(ROOT).as_posix() for path in sorted((ROOT/'settings/mgba').rglob('*.json')))
if REGISTRY.get('owned_packaging'):
    RECIPE_FILES += ('packaging/mgba/README.md', 'packaging/mgba/RELEASE_NOTES.md')
if REGISTRY.get('windows_source_patch'):
    RECIPE_FILES += (REGISTRY['windows_source_patch']['path'],)
if 'android_target' in REGISTRY:
    RECIPE_FILES += ('scripts/android_target.py','scripts/android_probe.c')
SEMVER = re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?$')

class ReleaseError(Exception):
    pass

def require(condition, message):
    if not condition:
        raise ReleaseError(message)

def select_core(name):
    global CORE, REGISTRY, TARGETS, CART_ID, RESOURCE_ID, STABLE, RECIPE_FILES
    require(re.fullmatch(r'[a-z][a-z0-9-]*', name), 'Core 名称无效')
    path = ROOT / 'registry' / (name + '.json')
    require(path.is_file(), 'Core 未登记')
    CORE = name
    REGISTRY = json.loads(path.read_text(encoding='utf-8'))
    TARGETS = REGISTRY['targets']
    CART_ID = 'org.continue.core.' + name
    RESOURCE_ID = 'org.continue.resource.core.' + name
    STABLE = re.compile(REGISTRY.get('tag_pattern', r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$'))
    RECIPE_FILES = ('scripts/core_release.py', 'scripts/build_recipes.py', 'scripts/prebuilt.py', 'scripts/core_settings.py', f'registry/{name}.json', 'mise.toml', '.github/workflows/release.yml', f'media/{name}/cover.png', f'media/{name}/icon.png', f'media/{name}/provenance.json') + tuple(path.relative_to(ROOT).as_posix() for path in sorted((ROOT/'settings'/name).rglob('*.json')))
    if REGISTRY.get('owned_packaging'):
        RECIPE_FILES += (f'packaging/{name}/README.md', f'packaging/{name}/RELEASE_NOTES.md')
    if REGISTRY.get('windows_source_patch'):
        RECIPE_FILES += (REGISTRY['windows_source_patch']['path'],)
    if 'android_target' in REGISTRY:
        RECIPE_FILES += ('scripts/android_target.py','scripts/android_probe.c')
    if 'gba_ds_dependency' in REGISTRY:
        RECIPE_FILES += ('scripts/gba_ds_recipe.py','media/gba-ds/label.png')


ANDROID = 'android-aarch64'


def android_recipe():
    require('android_target' in REGISTRY, 'Core 未登记 Android 发布配方')
    return REGISTRY['android_target']


def target_source(lock, target):
    return lock.get('target_sources', {}).get(target, lock['source'])


def resolve_target_source(source):
    if source == REGISTRY.get('android_target', {}).get('source'):
        path = f'repos/{source["repo"]}/commits/{source["sha"]}'
        require(api(path).get('sha') == source['sha'], 'Android fork 固定源码不符')
        return source['sha']
    return resolve_tag(source['tag'])


def required_source_patch(lock,target):
    spec=REGISTRY.get('windows_source_patch')
    if target!='windows-x86_64' or spec is None or target_source(lock,target)['sha']!=spec['upstream_sha']:
        return None
    require(lock.get('supply_policy')=='source','指定 Windows 补丁只适用于源码编译')
    return {**spec,'sha256':lock['recipe']['files'][spec['path']]}


def apply_source_patch(lock,target,source):
    spec=required_source_patch(lock,target)
    if spec is None:
        return None
    source=Path(source)
    patch_file=ROOT/spec['path']
    require(patch_file.is_file() and sha256(patch_file)==spec['sha256'],'Windows 源码补丁摘要不符')
    require(run(['git','rev-parse','HEAD'],source)==spec['upstream_sha']
            and not run(['git','status','--porcelain','--untracked-files=all'],source),'Windows 补丁要求干净的对应上游源码')
    patched=source/spec['source_file']
    require(sha256(patched)==spec['before_sha256'],'Windows 补丁应用前上游文件摘要不符')
    run(['git','apply','--check','--whitespace=error',patch_file],source)
    run(['git','apply','--whitespace=error',patch_file],source)
    require(sha256(patched)==spec['after_sha256']
            and run(['git','diff','--name-only'],source)==spec['source_file']
            and not run(['git','ls-files','--others','--exclude-standard'],source),'Windows 补丁应用结果不符')
    return spec


def manual_source_snapshot(tag):
    match = re.fullmatch(r'commit:([0-9a-f]{40})', tag)
    if not match:
        return None
    return REGISTRY.get('manual_source_snapshots', {}).get(match[1])


def source_license_files(source):
    if source == REGISTRY.get('android_target', {}).get('source'):
        return android_recipe()['license_files']
    snapshot = manual_source_snapshot(source['tag'])
    if snapshot is not None:
        return snapshot['license_files']
    return REGISTRY.get('license_files',['LICENSE','src/third-party/inih/LICENSE.txt','src/third-party/blip_buf/license.txt'])


def source_abi_version_matches(source, version):
    if source == REGISTRY.get('android_target', {}).get('source'):
        try:
            revision = prebuilt.revision(version)
            return prebuilt.base_version(version) == source['version'] and (revision is None or source['sha'].startswith(revision))
        except ValueError:
            return False
    if manual_source_snapshot(source['tag']) is not None:
        revision = prebuilt.revision(version)
        try:
            return bool(revision and source['sha'].startswith(revision)
                        and prebuilt.base_version(version) == source['version'])
        except ValueError:
            return False
    return (REGISTRY.get('source_kind') == 'pinned-reference'
            or version.removeprefix('v').startswith(source['tag'].removeprefix('v')))


def source_version(tag):
    snapshot = manual_source_snapshot(tag)
    if snapshot is not None:
        return snapshot['version']
    if REGISTRY.get('source_kind') == 'pinned-reference':
        require(tag == REGISTRY['bootstrap']['tag'], '源码参考与登记不符')
        return REGISTRY['bootstrap']['version']
    require(STABLE.fullmatch(tag), '正式版本格式错误')
    parts = tag.removeprefix('v').split('.')
    return '.'.join(parts + ['0'] * (3 - len(parts)))


def core_name():
    return REGISTRY.get('name', 'mGBA')


def activate_lock(lock, expected_core=None):
    name = lock['cart_id'].removeprefix('org.continue.core.')
    require(expected_core is None or name == expected_core, '请求 Core 与输入锁不符')
    select_core(name)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def run(args, cwd=None):
    completed = subprocess.run(list(map(str, args)), cwd=cwd, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if completed.returncode:
        output = completed.stdout
        tail = output[-12000:]
        if Path(str(args[0])).stem.lower() == 'cmake' and len(output) > len(tail):
            # MSBuild can emit hundreds of warnings after its first compiler error.
            earlier_errors = [line for line in output[:-len(tail)].splitlines()
                              if re.search(r'\berror(?:\s+[A-Z]+\d+)?\s*:|fatal error|\bLNK\d+\b',
                                           line, re.IGNORECASE)]
            if earlier_errors:
                tail = '\n'.join(dict.fromkeys(earlier_errors))[-12000:] + '\n…\n' + tail
        raise ReleaseError(f'命令失败 ({completed.returncode}): {args[0]}\n{tail}')
    return completed.stdout.strip()

def api(path, method='GET', body=None, missing_ok=False):
    url = 'https://api.github.com/' + path.lstrip('/')
    headers = {'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28',
               'User-Agent': 'Continue-Core-Release'}
    token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = 'Bearer ' + token
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if missing_ok and error.code == 404:
            return None
        raise ReleaseError(f'GitHub API 失败: HTTP {error.code}: {path}') from error
    except (OSError, ValueError) as error:
        raise ReleaseError(f'GitHub API 网络或解析失败: {path}: {error}') from error

def pages(path):
    result = []
    for page in range(1, 1001):
        batch = api(f'{path}?per_page=100&page={page}')
        require(isinstance(batch, list), 'GitHub 列表响应格式错误')
        result.extend(batch)
        if len(batch) < 100:
            return result
    raise ReleaseError('GitHub 分页超过安全限制')

def resolve_tag(tag):
    if manual_source_snapshot(tag) is not None:
        sha = tag.removeprefix('commit:')
        result = api(f'repos/{REGISTRY["upstream_repo"]}/commits/{sha}')
        require(result.get('sha') == sha, '固定源码 commit 与上游不符')
        return sha
    if REGISTRY.get('source_kind') == 'pinned-reference':
        require(tag == REGISTRY['bootstrap']['tag'], '源码参考与登记不符')
        return REGISTRY['bootstrap']['sha']
    repo = REGISTRY['upstream_repo']
    ref = api(f'repos/{repo}/git/ref/tags/{urllib.parse.quote(tag, safe="")}')['object']
    for _ in range(8):
        if ref['type'] == 'commit':
            require(re.fullmatch('[0-9a-f]{40}', ref['sha']), '来源 SHA 格式错误')
            return ref['sha']
        require(ref['type'] == 'tag', '正式 tag 未指向 commit')
        ref = api(f'repos/{repo}/git/tags/{ref["sha"]}')['object']
    raise ReleaseError('tag 解引用层数超限')

def version_tuple(tag):
    require(STABLE.fullmatch(tag), '正式版本格式错误')
    return tuple(map(int, source_version(tag).split('.')))

def select_candidate(releases, adopted, resolver):
    # 先审计所有已采用 tag，旧 tag 被移动也必须报错。
    for prior in adopted:
        require(resolver(prior['tag']) == prior['sha'], f'已采用 tag 移动: {prior["tag"]}')
    newest = max((version_tuple(p['tag']) for p in adopted if manual_source_snapshot(p['tag']) is None),
                 default=(-1, -1, -1))
    candidates = [r for r in releases if not r['draft'] and not r['prerelease']
                  and STABLE.fullmatch(r['tag_name']) and version_tuple(r['tag_name']) > newest]
    if not candidates:
        return None
    # 每轮只采用最新正式版；长期未运行时不为过时版本制造新 Cart。
    tag = max(candidates, key=lambda r: version_tuple(r['tag_name']))['tag_name']
    return {'tag': tag, 'sha': resolver(tag)}

def historical_source(metadata, body):
    # 仅审计现存 macOS 单目标发布台账；新发行仍只写 release-report.json。
    require(metadata['cart_id']==CART_ID and metadata['kind']=='core','历史台账身份不符')
    require(len(body)==metadata['bundle_byte_size'] and digest(body)==metadata['bundle_sha256'],'历史制品摘要不符')
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        if 'build-report.json' in archive.namelist():
            report=json.loads(archive.read('build-report.json'))
            require(report['binary_sha256']==metadata['binary_sha256'],'历史二进制台账不符')
            source=report['lock']['source']
        else:
            reference=REGISTRY.get('historical_bootstrap',REGISTRY['bootstrap'])
            text=archive.read('SOURCE.md').decode('utf-8')
            require(reference['sha'] in text and REGISTRY['upstream_repo'] in text,'历史来源参考未被制品声明')
            source={'repo':REGISTRY['upstream_repo'],'tag':reference['tag'],'sha':reference['sha'],'version':source_version(reference['tag'])}
    require(source['repo']==REGISTRY['upstream_repo'],'历史上游来源不符')
    return source


def published_sources():
    sources = []
    repo = REGISTRY['release_repo']
    for release in pages(f'repos/{repo}/releases'):
        if release['draft'] or not release['tag_name'].startswith(CORE + '/v'):
            continue
        assets = {a['name']:a for a in release['assets']}
        canonical = 'release-report.json' in assets
        ledger = 'release-report.json' if canonical else 'release.json'
        require(ledger in assets, f'发布缺失持久来源账本: {release["tag_name"]}')
        url = f'https://github.com/{repo}/releases/download/{release["tag_name"]}/'+ledger
        try:
            with urllib.request.urlopen(url,timeout=60) as response:report=json.load(response)
            if canonical:
                source=report['lock']['source'];cart_version=report['lock']['cart_version']
            else:
                cart_version=report['version']
                require(release['tag_name']==CORE+'/v'+cart_version,'历史版本台账不符')
                target=report['target'];require(target in [{'os':'macos','arch':'aarch64'},{'os':'windows','arch':'x86_64'},{'os':'linux','arch':'x86_64'}],'历史目标不符')
                name=f'{CORE}-{cart_version}-{target["os"]}-{target["arch"]}.cart'
                require(name in assets,'历史台账缺少制品')
                with urllib.request.urlopen(f'https://github.com/{repo}/releases/download/{release["tag_name"]}/'+name,timeout=120) as response:body=response.read(256*1024*1024+1)
                source=historical_source(report,body)
        except (OSError,ValueError) as error:
            raise ReleaseError('持久发布账本读取失败') from error
        require(source['repo']==REGISTRY['upstream_repo'],'账本来源不符')
        sources.append({**source,'cart_version':cart_version})
    return sources

def cart_version_key(value):
    require(SEMVER.fullmatch(value), 'Cart 账本 SemVer 无效')
    base, _, pre = value.partition('-')
    identifiers = tuple((0, int(x)) if x.isdigit() else (1, x) for x in pre.split('.')) if pre else ()
    require(not pre or all(x and (not x.isdigit() or x == '0' or not x.startswith('0')) for x in pre.split('.')), 'Cart prerelease 无效')
    return (*map(int, base.split('.')), 0 if pre else 1, identifiers)


def allocate_cart_version(adopted):
    if not adopted:
        return REGISTRY['bootstrap']['cart_version']
    latest = max((p['cart_version'] for p in adopted), key=cart_version_key)
    major, minor, patch, stable, _ = cart_version_key(latest)
    return f'{major}.{minor}.{patch + 1 if stable else patch}'


def require_recipe_checkout(lock, root=ROOT):
    root = Path(root)
    require(run(['git', 'rev-parse', 'HEAD'], root) == lock['recipe']['commit'], '配方 commit 与输入锁不符')
    require(not run(['git', 'status', '--porcelain', '--untracked-files=no'], root), '配方工作区已有未提交改动')
    for name, expected in lock['recipe']['files'].items():
        require(sha256(root/name) == expected, f'配方文件摘要不符: {name}')
        committed = subprocess.run(['git', 'show', f'HEAD:{name}'], cwd=root, stdout=subprocess.PIPE, check=True).stdout
        require(digest(committed) == expected, f'配方文件与提交内容不符: {name}')



def ensure_recipe_reference(lock, remote=api):
    # GitHub 对已离开分支头且更改过 workflow 的 SHA 限制发版；构建开始前保留可校验引用。
    commit=lock['recipe']['commit']
    require(re.fullmatch('[0-9a-f]{40}',commit),'配方 SHA 无效')
    name='heads/codex/core-recipe-'+commit
    repo=REGISTRY['release_repo']
    reference=remote(f'repos/{repo}/git/ref/{name}',missing_ok=True)
    if reference is None:
        reference=remote(f'repos/{repo}/git/refs','POST',{'ref':'refs/'+name,'sha':commit})
    require(reference.get('object',{}).get('type')=='commit' and reference['object']['sha']==commit,'配方引用与锁定提交不符')
    return reference


def make_lock(tag, sha, cart_version, recipe_commit, supply=None, include_android=False):
    lock = {'schema': 'continue.core-release.v1', 'cart_id': CART_ID,
            'resource_id': RESOURCE_ID, 'cart_version': cart_version,
            'release_tag': CORE + '/v' + cart_version,
            'source': {'repo': REGISTRY['upstream_repo'], 'tag': tag, 'version': source_version(tag), 'sha': sha},
            'recipe': {'revision': REGISTRY['recipe_revision'], 'commit': recipe_commit,
                       'cmake_options': REGISTRY['cmake_options'],
                       'files':{name:sha256(ROOT/name) for name in RECIPE_FILES}},
            'targets': TARGETS, 'supply_policy':supply or ('source' if manual_source_snapshot(tag) is not None else REGISTRY.get('supply_policy','source'))}
    if 'gba_ds_dependency' in REGISTRY:
        lock['gba_ds_dependency']=REGISTRY['gba_ds_dependency']
        lock['gba_ds_ndk']={key:android_recipe()[key] for key in ('ndk','api')}
    if include_android:
        lock['targets'] = [*TARGETS, ANDROID]
        lock['target_sources'] = {ANDROID: android_recipe()['source']}
    validate_lock(lock)
    return lock

def validate_lock(lock):
    require(lock['cart_id'] == CART_ID and lock['resource_id'] == RESOURCE_ID, '锁定身份不符')
    source = lock['source']
    snapshot = manual_source_snapshot(source['tag'])
    reference_matches = (snapshot is not None or (source['tag'] == REGISTRY['bootstrap']['tag']
                         if REGISTRY.get('source_kind') == 'pinned-reference' else STABLE.fullmatch(source['tag'])))
    require(source['repo'] == REGISTRY['upstream_repo'] and reference_matches
            and source['version'] == source_version(source['tag']) and re.fullmatch('[0-9a-f]{40}', source['sha']), '来源锁定无效')
    if snapshot is not None:
        require(source['sha'] == source['tag'].removeprefix('commit:'), '固定源码 commit 不符')
        require(lock.get('supply_policy','source') == 'source', '固定源码快照必须采用源码构建')
    for reference in (REGISTRY['bootstrap'],REGISTRY.get('historical_bootstrap')):
        if reference is not None and source['tag'] == reference['tag']:
            require(source['sha'] == reference['sha'], '来源与已审计 bootstrap SHA 不符')
    require(SEMVER.fullmatch(lock['cart_version']), 'Cart 版本必须是 SemVer')
    require(lock['release_tag'] == CORE + '/v' + lock['cart_version'], '发布 tag 不符')
    files = set(RECIPE_FILES)
    target_sources = lock.get('target_sources')
    if target_sources is None:
        require(lock['targets'] == TARGETS and 'target_sources' not in lock, '桌面目标集合不符')
    else:
        require(lock['targets'] == [*TARGETS, ANDROID] and target_sources == {ANDROID:android_recipe()['source']},
                'Android 目标和 fork 必须使用登记值')
        require(lock['supply_policy'] == 'source' and snapshot is not None,
                '四平台必须采用声明的源码快照进行构建')
        if CORE=='mgba':
            require(cart_version_key(lock['cart_version'])[:3] >= (0,3,6), '不得覆盖已有 mGBA 发行版本')
    if 'gba_ds_dependency' in REGISTRY:
        require(lock.get('gba_ds_dependency')==REGISTRY['gba_ds_dependency'], 'libmGBA 来源或补丁顺序不符')
        require(lock.get('gba_ds_ndk')=={key:android_recipe()[key] for key in ('ndk','api')},'GBA DS 的 NDK/API 锁不符')
        require(lock['supply_policy']=='source','GBA DS 仅接受精确源码构建')
        require(ANDROID in lock['targets'],'GBA DS 必须作为四目标版本准备')
    else:
        require('gba_ds_dependency' not in lock and 'gba_ds_ndk' not in lock,'未知 GBA DS 配方属性')
    require(lock.get('supply_policy','source') in ('auto','source','prebuilt'),'供应方式无效')
    require(lock['recipe']['cmake_options'] == REGISTRY['cmake_options']
            and lock['recipe']['revision'] == REGISTRY['recipe_revision']
            and re.fullmatch('[0-9a-f]{40}', lock['recipe']['commit'])
            and set(lock['recipe']['files']) == files
            and all(re.fullmatch('[0-9a-f]{64}', h) for h in lock['recipe']['files'].values()), '构建配方不符')

def prepare(tag, cart_version, output, supply=None, include_android=False, *, preflight=False):
    if preflight:
        require(supply == 'source', '仅源码构建可用无需远程引用的 preflight')
    if manual_source_snapshot(tag) is not None:
        require(supply == 'source', '固定源码快照必须明确选择源码构建')
    elif REGISTRY.get('source_kind') == 'pinned-reference':
        require(tag == REGISTRY['bootstrap']['tag'], '人工发行必须使用登记的固定源码参考')
    else:
        release = api(f'repos/{REGISTRY["upstream_repo"]}/releases/tags/{tag}')
        require(not release['draft'] and not release['prerelease'] and STABLE.fullmatch(tag), '只接受上游正式 Release')
    commit = run(['git', 'rev-parse', 'HEAD'], ROOT)
    require(not run(['git', 'status', '--porcelain', '--untracked-files=no'], ROOT), '准备发布前必须提交配方改动')
    lock = make_lock(tag, resolve_tag(tag), cart_version, commit, supply, include_android)
    require_recipe_checkout(lock)
    if include_android:
        resolve_target_source(target_source(lock, ANDROID))
    prior = published_sources()
    require(not prior or cart_version_key(cart_version) > max(cart_version_key(p['cart_version']) for p in prior), '新 Cart 版本必须大于所有已发布版本')
    if not preflight:
        ensure_recipe_reference(lock)
    if lock['supply_policy']!='source':
        freeze_prebuilt(lock)
    write_json(output, lock)
    return lock

def prebuilt_location(target):
    prefix={'macos-aarch64':'apple/osx/arm64','windows-x86_64':'windows/x86_64','linux-x86_64':'linux/x86_64'}[target]
    member=REGISTRY.get('prebuilt_binary_name',CORE)+'_libretro.'+extension(target)
    return 'https://buildbot.libretro.com/nightly/'+prefix+'/latest/'+member+'.zip',member


def previous_release_descriptions():
    frozen = REGISTRY['verified_release_input']
    version = frozen['version']
    require(SEMVER.fullmatch(version) and set(frozen['targets']) == set(TARGETS), '历史原生目标登记不全')
    descriptions = {}
    for target, evidence in frozen['targets'].items():
        stem = f'{CORE}-{version}-{target}.cart'
        descriptions[target] = {**evidence,
            'kind':'verified-release-cart', 'url':f'https://github.com/{REGISTRY["release_repo"]}/releases/download/{CORE}/v{version}/{stem}',
            'member':f'cores/{CORE}/targets/{target}/{CORE}.{extension(target)}'}
    return descriptions

def previous_release_payload(description, data, target):
    require(digest(data) == description['archive_sha256'], '历史 Cart 摘要不符')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        require(len(archive.namelist()) == len(set(archive.namelist())), '历史 ZIP 成员重复')
        payload = archive.read(description['member'])
        old = json.loads(archive.read('build-report.json'))
    origin = old.get('evidence', {}).get('binary_origin', {})
    require(old.get('target') == target and old.get('lock', {}).get('source', {}).get('sha') == REGISTRY['bootstrap']['sha']
            and digest(payload) == old.get('binary_sha256') == description['payload_sha256']
            and origin.get('archive_sha256') == description['upstream_archive_sha256']
            and origin.get('version') == description['library_version'], '历史二进制与原始原生报告不符')
    return payload

def freeze_prebuilt(lock):
    if REGISTRY.get('verified_release_input'):
        lock['prebuilt'] = previous_release_descriptions()
        return
    descriptions={}
    for target in TARGETS:
        if target in REGISTRY.get('source_only_targets',[]):
            descriptions[target]={'source':'registered-static-runtime-build'}
            continue
        url,member=prebuilt_location(target)
        try: descriptions[target]=prebuilt.describe(url,member)
        except urllib.error.HTTPError as error:
            if error.code!=404: raise
            if lock['supply_policy']=='prebuilt': raise ReleaseError('该目标没有上游预编译包: '+target)
            descriptions[target]={'unavailable':'HTTP 404'}
    if REGISTRY.get('runtime_assets'):
        lock['prebuilt_assets']=prebuilt.file_description('https://buildbot.libretro.com/assets/system/PPSSPP.zip')
    lock['prebuilt']=descriptions


def extract_settings(binary, evidence=None):
    with tempfile.TemporaryDirectory(prefix='continue-core-settings-') as temporary:
        path = Path(temporary) / 'settings.json'
        report = Path(temporary) / 'settings-report.json'
        command=[sys.executable, ROOT/'scripts/core_settings.py', binary, '--core', CORE, '--output', path, '--report', report]
        if os.environ.get('CONTINUE_CORE_PROBE_CONTENT'):
            command+=['--content',os.environ['CONTINUE_CORE_PROBE_CONTENT']]
        subprocess.run(command,
                       check=True, timeout=30)
        if evidence is not None:
            evidence['settings_curation'] = json.loads(report.read_text(encoding='utf-8'))
        return json.loads(path.read_text(encoding='utf-8'))


def build_prebuilt(lock,target,output):
    description=lock.get('prebuilt',{}).get(target)
    if not description or description.get('unavailable'):
        require(lock.get('supply_policy')!='prebuilt','强制预编译模式缺少该目标输入')
        return None
    if REGISTRY.get('verified_release_input'):
        require(description == previous_release_descriptions()[target], '历史发布输入与登记不符')
        data = prebuilt.fetch(description['url'], {'github.com','release-assets.githubusercontent.com'})
        payload = previous_release_payload(description, data, target)
    else:
        url,member=prebuilt_location(target)
        require(description['url']==url and description['member']==member,'预编译来源与登记不符')
        payload = prebuilt.retrieve(description)
    work=ROOT/'work'/'prebuilt'/CORE/target
    require(not work.exists(),'预编译工作目录已存在')
    work.mkdir(parents=True)
    binary=work/(CORE+'.'+extension(target));binary.write_bytes(payload)
    require(binary_target(binary.read_bytes())==target,'预编译目标架构不符')
    dependencies=native_dependencies(binary,target);abi=abi_probe(binary)
    require(abi['library_name'].lower()==REGISTRY.get('abi_name','mGBA').lower(),'预编译 Core 名称不符')
    require(REGISTRY.get('allow_prebuilt_snapshots',False),'当前登记未允许预编译快照')
    if description.get('kind') == 'verified-release-cart':
        require(abi['library_version'] == description['library_version'], '实际核心版本与历史包不符')
    version=prebuilt.resource_version(abi['library_version'])
    if REGISTRY.get('source_kind') != 'pinned-reference':
        baseline=tuple(map(int,lock['source']['version'].split('.')))
        observed=tuple(map(int,prebuilt.base_version(version).split('.')))
        if observed != (0,0,0):
            require(observed>=baseline,'预编译版本低于已选择基线')
    source=lock['source'];hosts={'raw.githubusercontent.com'}
    paths=REGISTRY.get('license_files',['LICENSE','src/third-party/inih/LICENSE.txt','src/third-party/blip_buf/license.txt'])
    license_file=work/'LICENSE'
    notices=[]
    for name in paths:
        location=f'https://raw.githubusercontent.com/{source["repo"]}/{source["sha"]}/{name}'
        notices.append(('=== upstream reference '+name+' ===\n').encode()+prebuilt.fetch(location,hosts,1024*1024))
    license_file.write_bytes(b'\n\n'.join(notices))
    runtime={};assets_origin=None
    if REGISTRY.get('runtime_assets'):
        assets_origin=lock.get('prebuilt_assets');require(assets_origin,'缺少预编译运行资源输入锁')
        require(assets_origin['url']=='https://buildbot.libretro.com/assets/system/PPSSPP.zip','资源来源与登记不符')
        runtime=prebuilt.runtime_assets(prebuilt.retrieve_file(assets_origin),f'cores/{CORE}/system/PPSSPP')
    origin={k:v for k,v in description.items() if k!='payload'}
    origin.update({'kind':description.get('kind','libretro-buildbot-snapshot'),'version':abi['library_version'],
                   'revision':prebuilt.revision(abi['library_version']),
                   'upstream_source_url':REGISTRY.get('prebuilt_source_url','https://github.com/'+source['repo'])})
    evidence={'supply_kind':'prebuilt','binary_origin':origin,'resource_version':version,'abi':abi,
              'dependencies':dependencies,'assets_origin':assets_origin,
              'compiler':'上游预编译；本轮不编译二进制','cmake_cache':'','source_archive':None}
    return package(lock,target,binary,license_file,evidence,output,runtime, settings=extract_settings(binary, evidence))


def native_target():
    machine = platform.machine().lower()
    arch = {'arm64': 'aarch64', 'aarch64': 'aarch64', 'amd64': 'x86_64', 'x86_64': 'x86_64'}.get(machine, machine)
    system = {'Darwin': 'macos', 'Windows': 'windows', 'Linux': 'linux'}.get(platform.system())
    return f'{system}-{arch}'

def binary_target(data):
    if data[:4] == b'\xcf\xfa\xed\xfe' and len(data) >= 16:
        cpu = struct.unpack_from('<I', data, 4)[0]
        return 'macos-aarch64' if cpu == 0x0100000c else 'macos-x86_64'
    if data[:4] == b'\x7fELF' and len(data) >= 20 and data[4:6] == b'\x02\x01':
        machine=struct.unpack_from('<H', data, 18)[0]
        if machine == 62:
            return 'linux-x86_64'
        if machine == 183:
            from android_target import has_android_elf_note
            if has_android_elf_note(data):
                return ANDROID
        return 'linux-unknown'
    if data[:2] == b'MZ' and len(data) > 64:
        offset = struct.unpack_from('<I', data, 60)[0]
        if data[offset:offset+4] == b'PE\0\0' and len(data) >= offset+6:
            return 'windows-x86_64' if struct.unpack_from('<H', data, offset+4)[0] == 0x8664 else 'windows-unknown'
    raise ReleaseError('不能识别二进制目标')

def extension(target):
    return {'macos':'dylib','linux':'so','windows':'dll','android':'so'}[target.split('-')[0]]

def package(lock, target, binary, license_path, evidence, output, runtime_files=None, settings=None):
    validate_lock(lock)
    require(target in lock['targets'], '未知目标')
    source = target_source(lock,target)
    data = Path(binary).read_bytes()
    require(binary_target(data) == target, '二进制目标与 Cart 目标不符')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    system, arch = target.split('-')
    filename = f'{CORE}-{lock["cart_version"]}-{target}.cart'
    entry = f'targets/{target}/{CORE}.{extension(target)}'
    author = REGISTRY.get('author', 'mGBA Contributors')
    license_id = REGISTRY.get('license', 'MPL-2.0')
    platforms = REGISTRY.get('platforms', ['gba','gbc','gb'])
    catalog_tags=REGISTRY.get('catalog_tags',platforms)
    if evidence.get('binary_origin'):
        description = '由 Continue 封装的上游预编译快照 Libretro Core。'
    elif manual_source_snapshot(lock['source']['tag']) is not None:
        description = '由 Continue 从已固定上游源码快照构建的 Libretro Core。'
    else:
        description = '由 Continue 从正式源码构建的 Libretro Core。'
    manifest = f'''schema = "continue.cartfile.v1"
id = "{CART_ID}"
name = "{core_name()} Core"
version = "{lock['cart_version']}"
author = "{author}"
publisher = "Continue"
description = "{description}"
[artifact]
format = "cart.zip.v1"
[artifact.target]
os = "{system}"
arch = "{arch}"
[include]
paths = ["cores/", "media/", "LICENSE", "SOURCE.md", "build-report.json", "README.md", "CREDITS.md"]
'''
    if settings is not None:
        manifest = f'''schema = "continue.cartfile.v2"
id = "{CART_ID}"
version = "{lock['cart_version']}"
author = "{author}"
publisher = "Continue"
default_locale = "en"
tags = {json.dumps(["core"] + catalog_tags)}
description = "{core_name()} 模拟核心，支持 {" / ".join(p.upper() for p in catalog_tags)}，并提供核心设置。"
[name]
en = "{core_name()}"
"zh-CN" = "{core_name()} 模拟核心"
[summary]
en = "Play {" / ".join(p.upper() for p in catalog_tags)} games with configurable {core_name()} core options."
"zh-CN" = "用于游玩 {" / ".join(p.upper() for p in catalog_tags)} 游戏，安装后可在卡带配置中调整核心选项。"
[artifact]
format = "cart.zip.v1"
[artifact.target]
os = "{system}"
arch = "{arch}"
[include]
paths = ["cores/", "media/", "LICENSE", "SOURCE.md", "build-report.json", "README.md", "CREDITS.md", "LICENSE.txt", "RELEASE_NOTES.md"]
'''
    if REGISTRY.get('owned_packaging') and settings is None:
        manifest = manifest.replace('"CREDITS.md"]', '"CREDITS.md", "RELEASE_NOTES.md"]')
    manifest += '\n[presentation]\ncover = "media/cover.png"\nicon = "media/icon.png"\n'
    label_file='media/label.png' if REGISTRY.get('media_label') else 'media/cover.png'
    manifest += 'label = '+json.dumps(label_file)+'\n'
    for key,value in REGISTRY.get('presentation',{}).items():
        manifest += key+' = '+json.dumps(value,ensure_ascii=False)+'\n'
    cover = (ROOT/'media'/CORE/'cover.png').read_bytes()
    require(cover[:8] == b'\x89PNG\r\n\x1a\n' and len(cover) >= 24, '封面必须为 PNG')
    width, height = struct.unpack('>II', cover[16:24])
    if REGISTRY.get('owned_packaging'):
        require(width > 0 and height > 0 and width * 10 == height * 16, '新包封面必须为严格 16:10')
    else:
        require(width > 0 and height > 0 and width == height * 2, '封面必须为 2:1')
    provenance = (ROOT/'media'/CORE/'provenance.json').read_bytes()
    require(json.loads(provenance)['cover_sha256'] == digest(cover), '封面来源摘要不符')
    icon = (ROOT/'media'/CORE/'icon.png').read_bytes()
    if REGISTRY.get('owned_packaging'):
        info = json.loads(provenance)
        require(info.get('public_distribution') == 'authorized' and info.get('icon_sha256') == digest(icon),'展示媒体未授权或摘要不符')
    media_files = {'media/cover.png': cover, 'media/icon.png': icon, 'media/provenance.json': provenance}
    if REGISTRY.get('media_label'):
        label=(ROOT/'media'/CORE/'label.png').read_bytes()
        require(json.loads(provenance).get('label_sha256')==digest(label),'卡带贴纸素材校验失败')
        media_files[label_file]=label
    resource = f'''schema = "continue.resource.v1"
type = "core"
id = "{RESOURCE_ID}"
name = "{core_name()}"
version = "{evidence.get('resource_version',lock['source']['version'])}"
author = "{author}"
license = "{license_id}"
description = "{description}"
[entrypoints]
{system}_{arch} = "{entry}"
[[targets]]
os = "{system}"
arch = "{arch}"
[core]
platforms = {json.dumps(platforms)}
'''
    runtime_files = runtime_files or {}
    prefix = f'cores/{CORE}/'
    for name in runtime_files:
        require(name.startswith(prefix) and '..' not in name.split('/') and '\\' not in name, '运行资源路径不安全')
    evidence = dict(evidence)
    evidence['presentation_files'] = {name:digest(body) for name,body in media_files.items()}
    if runtime_files:
        evidence['runtime_files'] = {name:digest(body) for name, body in sorted(runtime_files.items())}
        if REGISTRY.get('runtime_assets'):
            resource += 'system_directory = "system"\n'
    elif REGISTRY.get('runtime_assets'):
        raise ReleaseError('缺少 Core 必需运行资源')
    rom_crc32=REGISTRY.get('rom_crc32')
    if rom_crc32:
        require(prefix+rom_crc32 in runtime_files,'GBA DS 缺少支持 ROM 的 CRC 索引')
        resource += 'rom_crc32 = '+json.dumps(rom_crc32)+'\n'
    settings_files = {}
    if settings is not None:
        require(settings.get('schema') == 'continue.settings.v1', '设置描述 schema 不受支持')
        settings_body = (json.dumps(settings, ensure_ascii=False, indent=2) + '\n').encode()
        settings_files[prefix+'settings.json'] = settings_body
        platform_names = ' / '.join(p.upper() for p in platforms)
        credit = json.loads(provenance)
        settings_files['LICENSE.txt'] = Path(license_path).read_bytes()
        settings_files['RELEASE_NOTES.md'] = '包含自动提取并合并分组与多语言资料的核心设置，保存后下次启动生效；封面与来源记录随卡带提供。\n'.encode()
        resource += 'settings = "settings.json"\nsettings_binary_sha256 = "' + digest(data) + '"\n'
        evidence['settings'] = {'path': prefix+'settings.json', 'sha256': digest(settings_body),
                                'probe_stage': REGISTRY.get('settings_probe_stage','retro_set_environment')}
    capabilities=REGISTRY.get('capabilities')
    if capabilities:
        resource += '[core.capabilities]\n'
        resource += ''.join(f'{key} = {json.dumps(value,ensure_ascii=False)}\n' for key,value in sorted(capabilities.items()))
    source_text = f'''# {core_name()} 对应源码与许可

上游：https://github.com/{source['repo']}
固定源码参考：{source['tag']}
完整 commit：{source['sha']}
对应源码：https://github.com/{source['repo']}/tree/{source['sha']}
本次 Release 另附 {CORE}-source-{source['sha']}.tar.gz，包含固定子模块的对应源码与原始许可。
构建配方：https://github.com/{REGISTRY['release_repo']}/tree/{lock['recipe']['commit']}
本包未修改上游源文件。完整许可与嵌入第三方声明见 LICENSE 及对应源码。
Core 与 Cart 发布版本分别记录；原生 ABI 检查不代表 ROM、画面、声音或性能验收。
'''
    if 'gba_ds_dependency' in lock:
        lib=lock['gba_ds_dependency']
        source_text=source_text.replace('本包未修改上游源文件。','GBA DS 主源码未修改；内嵌的 libmGBA 已应用上游 GBA DS 的固定补丁。')
        source_text += (f'\nlibmGBA 源码：https://github.com/{lib["repo"]}/tree/{lib["sha"]}\n'
                        '归档含未改动的 libmGBA 源码及 GBA DS 的补丁，按 third_party/mgba-patches/series 顺序构建。'
                        '根 LICENSE 合并 GNU GPL v3、libmGBA MPL 2.0 及适用第三方声明。\n')
        if target.startswith('windows'):
            source_text += ('Windows 构建还由上游 Makefile.libretro 的 MGBA_PREP'
                            '调整 libmGBA CMakeLists.txt 的库专用编译条件（GBADS_LIBRARY=ON）；'
                            '此命令随原始上游 Makefile 一起归档。\n')
    source_patch=required_source_patch(lock,target)
    if source_patch:
        require(evidence.get('source_patch')==source_patch,'Windows 构建报告缺少固定源码补丁')
        source_text=(source_text.replace('本包未修改上游源文件。','Windows 编译对原始上游源码应用下面的限定补丁。')
                     + f'\nWindows 补丁：{source_patch["path"]}\n'
                     + f'补丁 SHA-256：{source_patch["sha256"]}\n'
                     + f'公开对应补丁：https://github.com/{REGISTRY["release_repo"]}/releases/download/{lock["release_tag"]}/{source_patch["asset"]}\n'
                     + f'锁定配方内补丁：https://github.com/{REGISTRY["release_repo"]}/blob/{lock["recipe"]["commit"]}/{source_patch["path"]}\n'
                     + '先解压对应上游源码，在根目录 git apply 此补丁，再按锁定配方构建。源码归档保留未修改的 Git 上游原文。\n')
    if CORE == 'ppsspp' and runtime_files:
        source_text += '\nPPSSPP 运行时必须将本资源的 system/PPSSPP 目录映射到 Libretro system/PPSSPP。随包资源来自同一正式源码，不包含用户游戏、存档或外部固件。\n'
    if rom_crc32:
        source_text += f'\n{rom_crc32} 由锁定源码 src/dumps_data.h 生成，只记录可识别的 ROM CRC，不含 ROM 或 BIOS。\n'
    if evidence.get('binary_origin'):
        origin=evidence['binary_origin']
        source_text=f'''# {core_name()} 预编译快照来源

供应方：Libretro Buildbot
固定下载入口：{origin['url']}
下载包 SHA-256：{origin['archive_sha256']}
二进制 SHA-256：{origin['payload_sha256']}
二进制自报版本：{origin['version']}
源码 revision 提示：{origin.get('revision') or '未报告，不从日期或CRC猜测'}
上游源码入口：{origin['upstream_source_url']}

此包是经过目标、Libretro API、版本、依赖和摘要验证的上游预编译快照。
下列源码引用仅供来源及许可核对，不声称下载二进制恰由此 commit 编译：
https://github.com/{source['repo']}/tree/{source['sha']} （{source['tag']}）
包内许可见 LICENSE；未知编译器与源码 revision 如实保留未知。
'''
        if CORE == 'ppsspp' and runtime_files:
            source_text += '\n运行资源来自另行固定摘要的官方 PPSSPP.zip，目录为 system/PPSSPP。\n'
    if (evidence.get('binary_origin') or {}).get('kind') == 'verified-release-cart':
        origin = evidence['binary_origin']
        source_text = (f'# {core_name()} 来源与许可\n\n'
                       f'原始版本保持 0.3.1 的动态库字节；本次重新验证原生 ABI 与依赖。\n'
                       f'固定原 Cart：{origin["url"]}\n原 Cart SHA-256：{origin["archive_sha256"]}\n'
                       f'原上游 ZIP SHA-256：{origin["upstream_archive_sha256"]}\n'
                       f'二进制 SHA-256：{origin["payload_sha256"]}\n'
                       f'运行库自报版本：{origin["version"]}\n'
                       f'来源参考：https://github.com/{source["repo"]}/tree/{source["sha"]}\n'
                       '沿用已冻结的上游预编译库，不声称完成独立可复现编译。许可见 LICENSE。\n')
    build_report = {'lock': lock, 'target': target, 'binary_sha256': digest(data),
                    'binary_size_bytes': len(data), 'evidence': evidence}
    files = {'cartfile.toml':manifest.encode(), prefix+'continue.toml':resource.encode(), prefix+entry:data,
             'LICENSE':Path(license_path).read_bytes(), 'SOURCE.md':source_text.encode(),
             'build-report.json':(json.dumps(build_report,indent=2,ensure_ascii=False)+'\n').encode(), **runtime_files, **settings_files, **media_files}
    platform_names = ' / '.join(p.upper() for p in platforms)
    usage = '安装后在「我的卡带 → 配置」调整选项并保存，下次启动生效。' if settings is not None else '选择支持的游戏并使用此核心启动。'
    files['README.md'] = (f'# {core_name()}\n\n支持 {platform_names}。{usage}\n\n游戏文件与原机 BIOS 不随包提供；部分玩法需自行配置固件。\n').encode()
    credit = json.loads(provenance)
    if REGISTRY.get('owned_packaging'):
        for name in ('README.md','RELEASE_NOTES.md'):
            files[name] = (ROOT/'packaging'/CORE/name).read_bytes()
    files['CREDITS.md'] = (f'# 来源与署名\n\n{author}。由 Continue 封装。\n\n上游：https://github.com/{source["repo"]} 。精确来源与修改记录见 SOURCE.md，许可全文及第三方声明见 LICENSE。\n\n封面与图标：{credit["author"]}；来源：{credit["upstream_url"]}。{credit["license_status"]}\n').encode()
    path = output / filename
    require(not path.exists(), '拒绝覆盖本地已有 Cart；请使用新的输出目录')
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for name,content in sorted(files.items()):
            info = zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info,content)
    report = {**build_report,'file':filename,'sha256':sha256(path),'size_bytes':path.stat().st_size}
    verify_package(path,report,lock)
    write_json(output/f'{target}.report.json',report)
    write_json(output/'input-lock.json',lock)
    return report


def verify_package(path, report, lock):
    validate_lock(lock)
    require(Path(report['file']).name == report['file'], '包名不安全')
    require(path.stat().st_size == report['size_bytes'], 'Cart 大小不符')
    require(sha256(path) == report['sha256'], 'Cart 摘要不符')
    require(report['lock'] == lock, '逐包锁定来源不符')
    target = report['target']; require(target in lock['targets'],'包目标不符')
    system,arch = target.split('-'); prefix=f'cores/{CORE}/'
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        require(len(names)==len(set(names)), 'ZIP 含重复路径')
        require(all(not n.startswith('/') and '..' not in n.split('/') and '\\' not in n for n in names),'ZIP 路径不安全')
        manifest=tomllib.loads(archive.read('cartfile.toml').decode())
        resource=tomllib.loads(archive.read(prefix+'continue.toml').decode())
        require(manifest['schema']==('continue.cartfile.v2' if 'settings' in report['evidence'] else 'continue.cartfile.v1') and manifest['id']==CART_ID and manifest['version']==lock['cart_version'],'Cart 身份不符')
        require(manifest['artifact']=={'format':'cart.zip.v1','target':{'os':system,'arch':arch}},'Cart 目标不符')
        require(resource['schema']=='continue.resource.v1' and resource['type']=='core' and resource['id']==RESOURCE_ID and resource['version']==report['evidence'].get('resource_version',lock['source']['version']),'资源身份不符')
        entry=f'targets/{target}/{CORE}.{extension(target)}'
        require(resource['entrypoints']=={f'{system}_{arch}':entry} and resource['targets']==[{'os':system,'arch':arch}],'资源目标或入口不符')
        data=archive.read(prefix+entry)
        require(binary_target(data)==target,'二进制目标不符')
        require(digest(data)==report['binary_sha256'] and len(data)==report['binary_size_bytes'],'二进制摘要或大小不符')
        inner=json.loads(archive.read('build-report.json'))
        require(inner=={k:report[k] for k in ('lock','target','binary_sha256','binary_size_bytes','evidence')},'内外构建报告不一致')
        marker=REGISTRY.get('license_marker','Mozilla Public License').encode()
        source_text=archive.read('SOURCE.md').decode()
        require(target_source(lock,target)['sha'] in source_text and marker in archive.read('LICENSE'),'来源或许可缺失')
        source_patch=required_source_patch(lock,target)
        require(report['evidence'].get('source_patch')==source_patch,'Windows 源码补丁构建报告不符')
        if source_patch:
            require(all(source_patch[key] in source_text for key in ('asset','sha256','path')),
                    'Windows 卡带未公开说明对应源码补丁')
        if report['evidence'].get('binary_origin'):
            origin=report['evidence']['binary_origin'];abi=report['evidence']['abi']
            require(origin['version']==abi['library_version'] and origin['payload_sha256']==report['binary_sha256'],'预编译来源与二进制报告不符')
            require(resource['version']==prebuilt.resource_version(abi['library_version']),'预编译资源版本未标记快照')
        runtime=report['evidence'].get('runtime_files',{})
        if 'gba_ds_dependency' in lock:
            require(resource['core'].get('capabilities')==REGISTRY['capabilities']
                    and resource['core'].get('rom_crc32')==REGISTRY['rom_crc32']
                    and prefix+REGISTRY['rom_crc32'] in runtime
                    and 'settings' in report['evidence'],'GBA DS 核心能力、CRC 索引或原生设置不符')
        for name,expected in runtime.items():
            require(name.startswith(prefix) and digest(archive.read(name))==expected,'运行资源摘要不符')
        if REGISTRY.get('runtime_assets'):
            dest=prefix+REGISTRY['runtime_assets']['destination']+'/'
            require(resource['core'].get('system_directory')=='system','运行资源目录未声明')
            for required in REGISTRY['required_runtime_assets']:
                require(dest+required in runtime or any(n.startswith(dest+required+'/') for n in runtime),'缺少 Core 必需运行资源')
        settings_files = set()
        if 'settings' in report['evidence']:
            settings = report['evidence']['settings']
            require(settings['path'] == prefix+'settings.json', '设置文件路径不符')
            body = archive.read(settings['path'])
            require(digest(body) == settings['sha256'], '设置描述摘要不符')
            require(json.loads(body).get('schema') == 'continue.settings.v1', '设置描述 schema 不受支持')
            require(resource['core'].get('settings') == 'settings.json' and
                    resource['core'].get('settings_binary_sha256') == report['binary_sha256'], '设置描述与 Core 二进制不符')
            settings_files.update([settings['path'], 'README.md', 'CREDITS.md', 'LICENSE.txt', 'RELEASE_NOTES.md'])
        if REGISTRY.get('owned_packaging'):
            for name in ('README.md','RELEASE_NOTES.md'):
                require(digest(archive.read(name)) == lock['recipe']['files'][f'packaging/{CORE}/{name}'],
                        '包内文档与锁定版本不符：'+name)
            settings_files.add('RELEASE_NOTES.md')
        media=report['evidence']['presentation_files']
        require(manifest.get('presentation',{}).get('cover') == 'media/cover.png' and 'media/' in manifest['include']['paths'], '封面未声明')
        expected_media={'media/cover.png','media/icon.png','media/provenance.json'}
        if REGISTRY.get('media_label'):
            expected_media.add('media/label.png')
            require(manifest['presentation']['label']=='media/label.png','卡带贴纸路径不符')
        require(set(media) == expected_media, '展示素材清单不符')
        for name,expected_digest in media.items():
            require(digest(archive.read(name)) == expected_digest, '展示素材摘要不符')
        expected={'cartfile.toml',prefix+'continue.toml',prefix+entry,'LICENSE','SOURCE.md','build-report.json','README.md','CREDITS.md'} | set(runtime) | settings_files | set(media)
        require(set(names)==expected,'包内出现未登记文件')
    return report

def verify_source_archive(archive_path, lock, reports):
    expected={'file':archive_path.name,'sha256':sha256(archive_path),'size_bytes':archive_path.stat().st_size}
    require(all(r['evidence'].get('source_archive')==expected for r in reports),'源码归档与逐目标构建报告摘要不符')
    try:
        with tarfile.open(archive_path,'r:gz') as archive:
            members=archive.getmembers(); names=[m.name for m in members]
            require(len(names)==len(set(names)) and len(names)<100000,'源码归档路径重复或过多')
            for member in members:
                require((member.name==CORE or member.name.startswith(CORE+'/')) and '..' not in member.name.split('/') and '\\' not in member.name,'源码归档路径不安全')
                require(member.isfile() or member.isdir() or member.issym(),'源码归档类型不安全')
                if member.issym():
                    resolved=posixpath.normpath(posixpath.join(posixpath.dirname(member.name),member.linkname))
                    require(not member.linkname.startswith('/') and resolved.startswith(CORE+'/'),'源码符号链接越界')
            require(archive.pax_headers.get('comment')==lock['source']['sha'],'源码归档 commit 身份不符')
            if 'gba_ds_dependency' in lock:
                dependency=lock['gba_ds_dependency']
                require(archive.pax_headers.get('continue.libmgba.commit')==dependency['sha'],'对应 libmGBA 归档身份不符')
                from gba_ds_recipe import verify_patch_series
                verify_patch_series(lambda name:archive.extractfile(CORE+'/'+name.as_posix()).read(),dependency)
            source=lock['source']
            snapshot=(android_recipe() if source == REGISTRY.get('android_target', {}).get('source')
                      else manual_source_snapshot(source['tag']))
            required=(snapshot['required_source_files'] + source_license_files(lock['source']) if snapshot is not None
                      else REGISTRY.get('required_source_files',['version.cmake','CMakeLists.txt','LICENSE','src/third-party/inih/LICENSE.txt','src/third-party/blip_buf/license.txt']))
            require(all(CORE+'/'+name in names for name in required),'源码归档缺少正式构建源码或许可')
            require(sum(m.size for m in members)<=2*1024*1024*1024,'源码归档展开大小超限')
            notices=source_license_files(lock['source'])
            if 'target_sources' in lock:
                hashes={name:digest(archive.extractfile(CORE+'/'+name).read()) for name in notices}
                require(all(r['evidence'].get('source_notices')==hashes for r in reports),
                        '逐目标 notice 摘要与对应源码不符')
            license_file=notices[0]
            marker=REGISTRY.get('license_marker','Mozilla Public License').encode()
            require(marker in archive.extractfile(CORE+'/'+license_file).read(),'源码归档许可不符')
            if CORE=='mgba':
                text=archive.extractfile('mgba/version.cmake').read().decode()
                actual='.'.join(re.search(r'set\(LIB_VERSION_'+part+r'\s+(\d+)\)',text)[1] for part in ('MAJOR','MINOR','PATCH'))
                require(actual==lock['source']['version'],'源码归档 Core 版本身份不符')
    except (tarfile.TarError,OSError,KeyError,AttributeError,TypeError) as error:
        raise ReleaseError('源码归档格式或身份无效') from error
    return expected

def verify_release(directory):
    directory = Path(directory)
    lock = json.loads((directory / 'input-lock.json').read_text(encoding='utf-8'))
    validate_lock(lock)
    reports = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(directory.glob('*.report.json'))]
    targets=lock.get('targets',TARGETS)
    require(len(reports) == len(targets) and {r['target'] for r in reports} == set(targets), '发布目标集合不完整或重复')
    for report in reports:
        verify_package(directory / report['file'], report, lock)
    require({p.name for p in directory.glob('*.cart')} == {r['file'] for r in reports}, '存在未登记 Cart')
    archives={}
    for target in targets:
        source=target_source(lock,target)
        source_reports=[r for r in reports if target_source(lock,r['target'])==source
                        and r['evidence'].get('supply_kind')!='prebuilt']
        name=f'{CORE}-source-{source["sha"]}.tar.gz'
        if source_reports and name not in archives:
            archive=directory/name
            require(archive.is_file(), '发布缺失对应源码归档')
            archives[name]=verify_source_archive(archive,{**lock,'source':source},source_reports)
    require({p.name for p in directory.glob(f'{CORE}-source-*.tar.gz')}==set(archives), '存在未登记源码归档')
    if ANDROID in targets:
        require(all(r['evidence'].get('supply_kind')=='source' for r in reports)
                and len(archives)==len({target_source(lock,t)['sha'] for t in targets}),
                '四平台发布必须具备全部源码构建报告及对应源码归档')
        android=next(r for r in reports if r['target']==ANDROID)
        runtime=android['evidence'].get('android_runtime',{})
        require(runtime.get('abi')=='arm64-v8a' and runtime.get('sdk',0)>=android_recipe()['api']
                and runtime.get('page_size') in (4096,16384) and runtime.get('payload_sha256')==android['binary_sha256'],
                '缺少匹配 Android 构建的原生验证报告')
    patches={}
    for target in targets:
        spec=required_source_patch(lock,target)
        if spec:
            asset=directory/spec['asset']
            require(asset.is_file() and sha256(asset)==spec['sha256'],'缺少或篡改 Windows 对应源码补丁')
            upstream=target_source(lock,target)['sha']
            archive_name=f'{CORE}-source-{upstream}.tar.gz'
            require(archive_name in archives,'Windows 补丁缺少对应上游源码归档')
            with tarfile.open(directory/archive_name,'r:gz') as pristine:
                require(digest(pristine.extractfile(CORE+'/'+spec['source_file']).read())==spec['before_sha256'],
                        '上游源码归档应保留原始文件，修改单独发布')
            patches[spec['asset']]={'file':spec['asset'],'sha256':spec['sha256'],'size_bytes':asset.stat().st_size}
    if any(r['evidence'].get('binary_origin') for r in reports):
        versions={prebuilt.base_version(r['evidence'].get('resource_version',lock['source']['version'])) for r in reports}
        require(len(versions)==1,'各平台 Core 基础版本不同；保留候选，选择匹配包或使用源码模式')
    summary = {'schema': 'continue.core-release-report.v1', 'lock': lock, 'artifacts': reports,
               'source_archive': archives.get(f'{CORE}-source-{lock["source"]["sha"]}.tar.gz')}
    if 'target_sources' in lock:
        summary['source_archives'] = [archives[name] for name in sorted(archives)]
    if patches:
        summary['source_patches']=[patches[name] for name in sorted(patches)]
    existing = directory / 'release-report.json'
    if existing.exists():
        require(json.loads(existing.read_text(encoding='utf-8')) == summary, '已有全发布报告与当前输入不符')
    write_json(existing, summary)
    names = sorted([r['file'] for r in reports] + list(archives) + list(patches) + ['input-lock.json', 'release-report.json']
                   + [p.name for p in directory.glob('*.report.json')])
    checksum = ''.join(f'{sha256(directory / name)}  {name}\n' for name in names)
    (directory / 'SHA256SUMS').write_text(checksum, encoding='utf-8')
    return summary

def abi_probe(binary):
    library = ctypes.CDLL(str(Path(binary).resolve()))
    # 全套 libretro 必需入口必须可解析；只调用无宿主回调依赖的查询入口。
    symbols = ('retro_init retro_deinit retro_api_version retro_get_system_info retro_get_system_av_info '
               'retro_set_environment retro_set_video_refresh retro_set_audio_sample retro_set_audio_sample_batch '
               'retro_set_input_poll retro_set_input_state retro_set_controller_port_device retro_reset retro_run '
               'retro_serialize_size retro_serialize retro_unserialize retro_cheat_reset retro_cheat_set '
               'retro_load_game retro_load_game_special retro_unload_game retro_get_region '
               'retro_get_memory_data retro_get_memory_size').split()
    for symbol in symbols:
        getattr(library, symbol)
    require(library.retro_api_version() == 1, 'libretro API 版本不符')
    class SystemInfo(ctypes.Structure):
        _fields_ = [('library_name', ctypes.c_char_p), ('library_version', ctypes.c_char_p),
                    ('valid_extensions', ctypes.c_char_p), ('need_fullpath', ctypes.c_bool),
                    ('block_extract', ctypes.c_bool)]
    info = SystemInfo()
    library.retro_get_system_info(ctypes.byref(info))
    return {'retro_api_version': 1, 'library_name': info.library_name.decode(),
            'library_version': info.library_version.decode(), 'valid_extensions': info.valid_extensions.decode(),
            'exported_symbols': symbols}

def validate_macos_dependencies(listing, install_name):
    dependencies = [line.strip().split(' (')[0] for line in listing.splitlines()[1:]]
    require(all(d == install_name or d.startswith('/usr/lib/') or d.startswith('/System/Library/')
                for d in dependencies), 'macOS 非系统动态依赖')


def native_dependencies(binary, target):
    if target.startswith('macos'):
        listing = run(['otool', '-L', binary])
        install_names = run(['otool', '-D', binary]).splitlines()[1:]
        is_bundle=struct.unpack_from('<I',Path(binary).read_bytes(),12)[0] == 8
        require(len(install_names) == 1 or not install_names and is_bundle, 'macOS install name 不唯一')
        validate_macos_dependencies(listing, install_names[0].strip() if install_names else '')
        return listing
    if target.startswith('linux'):
        listing = run(['ldd', binary])
        require('not found' not in listing, 'Linux 动态依赖缺失: '+listing)
        names = [line.strip().split()[0] for line in listing.splitlines() if line.strip()]
        allowed = re.compile(r'^(linux-vdso|ld-linux|lib(c|m|mvec|z|pthread|dl|rt|gcc_s|gomp|stdc\+\+|GL|GLX|GLdispatch|OpenGL|X11|Xext|xcb|Xau|Xdmcp|bsd|md)\.so|/lib\S*/ld-linux)')
        require(all(allowed.match(n) for n in names), 'Linux 非预期动态依赖: ' + listing)
        return listing
    listing = run(['dumpbin', '/dependents', binary])
    dlls = re.findall(r'^\s+([\w.-]+\.dll)\s*$', listing, re.M | re.I)
    require(all(re.fullmatch(r'(kernel32|user32|advapi32|shell32|ole32|oleaut32|ws2_32|shlwapi|winmm|iphlpapi|netapi32|comdlg32|gdi32|opengl32|d3dcompiler_47|d3d11|dxgi|dinput8|xinput1_4|hid|version|setupapi|dwmapi|imm32|bcrypt|ntdll|msvcrt|ucrtbase|api-ms-win-[\w-]+)\.dll', d, re.I) for d in dlls), 'Windows 非系统动态依赖: ' + listing)
    return listing

def archive_source(source, output):
    repositories=[('',Path(source))]
    extra_pax={}
    if 'gba_ds_dependency' in REGISTRY:
        dep=Path(source)/'deps/mgba'
        actual=run(['git','rev-parse','HEAD'],dep)
        require(actual==REGISTRY['gba_ds_dependency']['sha'],'对应 libmGBA 源码归档身份不符')
        repositories.append(('deps/mgba/',dep))
        extra_pax['continue.libmgba.commit']=actual
    if REGISTRY.get('submodules'):
        for row in run(['git','submodule','status','--recursive'],source).splitlines():
            require(row and row[0] not in '-+U','子模块未固定或未初始化')
            path=row.strip().split()[1]
            require('..' not in path.split('/') and not path.startswith('/'),'子模块路径不安全')
            repositories.append((path+'/',Path(source)/path))
    # 同一 Git blob → 确定性 tar/gzip；递归子模块也保留在对应位置。
    sha=run(['git','rev-parse','HEAD'],source)
    with Path(output).open('wb') as raw:
        with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as compressed:
            with tarfile.open(fileobj=compressed,mode='w',format=tarfile.PAX_FORMAT,pax_headers={'comment':sha,**extra_pax}) as target:
                names=set()
                for subdir,repository in repositories:
                    archived=subprocess.run(['git','-c','core.autocrlf=false','-c','core.eol=lf','-C',str(repository),'archive','--format=tar','HEAD'],stdout=subprocess.PIPE,check=True).stdout
                    with tarfile.open(fileobj=io.BytesIO(archived),mode='r:') as original:
                        for member in original:
                            member.name=CORE+'/'+subdir+member.name
                            # 主归档中的 gitlink 目录由子模块内容填充，重复空目录仅收一次。
                            if member.name in names and member.isdir(): continue
                            require(member.name not in names,'源码归档路径冲突')
                            names.add(member.name); member.pax_headers={}
                            target.addfile(member,original.extractfile(member) if member.isfile() else None)


def build(lock_path,target,output):
    lock=json.loads(Path(lock_path).read_text(encoding='utf-8')); validate_lock(lock)
    require(target in lock['targets'],'未知发布目标')
    if target!=ANDROID:
        require(native_target()==target,f'必须在对应原生目标构建: 本机 {native_target()}, 请求 {target}')
    require_recipe_checkout(lock)
    chosen=target_source(lock,target)
    require(resolve_target_source(chosen)==chosen['sha'],'准备后来源 tag 移动')
    fallback_reason=None
    if lock.get('supply_policy','source')!='source' and target not in REGISTRY.get('source_only_targets',[]):
        try:
            result=build_prebuilt(lock,target,output)
            if result is not None: return result
            fallback_reason='该目标没有可用的预编译输入'
        except prebuilt.PinnedArchiveChanged:
            raise
        except (ValueError,ReleaseError) as error:
            if lock['supply_policy']=='prebuilt': raise
            fallback_reason=type(error).__name__+': '+str(error).split('\n')[0][:180]
            print(f'[core-release] {CORE}/{target}: prebuilt unavailable or incompatible, source fallback',file=sys.stderr,flush=True)
    work=ROOT/'work'/CORE/target
    require(not work.exists(),'构建目录已存在；请使用新的工作目录或显式清理本 Core work')
    work.mkdir(parents=True); source=work/'source'
    print(f'[core-release] {CORE}/{target}: checkout',file=sys.stderr,flush=True)
    run(['git','init',source]);run(['git','-C',source,'remote','add','origin','https://github.com/'+chosen['repo']+'.git'])
    run(['git','-C',source,'fetch','--depth=1','origin',chosen['sha']])
    run(['git','-C',source,'config','core.autocrlf','false']);run(['git','-C',source,'config','core.eol','lf'])
    run(['git','-C',source,'checkout','--detach','FETCH_HEAD'])
    # annotated tag 的对象身份也保留，PPSSPP 用它生成准确版本字符串。
    if target!=ANDROID and REGISTRY.get('source_kind') != 'pinned-reference' and manual_source_snapshot(chosen['tag']) is None:
        run(['git','-C',source,'fetch','--depth=1','origin','refs/tags/'+chosen['tag']+':refs/tags/'+chosen['tag']])
    require(run(['git','-C',source,'rev-parse','HEAD'])==chosen['sha'],'实际源码 SHA 不符')
    submodules=''
    if REGISTRY.get('submodules'):
        run(['git','-C',source,'-c','protocol.file.allow=never','submodule','update','--init','--recursive','--depth=1'])
        submodules=run(['git','submodule','status','--recursive'],source)
        require(all(not row.startswith(('-', '+','U')) for row in submodules.splitlines()),'子模块未固定')
    sys.path.insert(0,str(ROOT/'scripts'))
    from build_recipes import build_native
    source_patch=apply_source_patch(lock,target,source)
    build_dir=work/'build'
    print(f'[core-release] {CORE}/{target}: native build',file=sys.stderr,flush=True)
    android_runtime=None
    if CORE=='gba-ds':
        from gba_ds_recipe import compile_core
        require(run(['git','rev-parse','HEAD'],source/'third_party/armgba')==REGISTRY['armgba_sha'],
                'armGBA 子模块提交不符')
        if target==ANDROID:
            from android_target import device_context, probe_binary
            recipe=android_recipe()
            adb,abi_info,ndk,tools=device_context(recipe,run)
            binary,logs=compile_core(target,source,lock,run,tools,ndk)
            dependencies,abi,raw_settings,android_runtime=probe_binary(
                recipe,source,work,binary,adb,abi_info,tools,run,ROOT/'scripts/android_probe.c',
                source/'third_party/libretro',recipe['libraries'])
        else:
            binary,logs=compile_core(target,source,lock,run)
            dependencies=native_dependencies(binary,target)
            abi=abi_probe(binary)
    elif target==ANDROID:
        from android_target import build_and_probe
        binary,logs,dependencies,abi,raw_settings,android_runtime=build_and_probe(
            android_recipe(),chosen,source,build_dir,run,ROOT/'scripts/android_probe.c')
    else:
        binary,logs=build_native(CORE,REGISTRY,lock,target,source,build_dir,run)
        dependencies=native_dependencies(binary,target)
        abi=abi_probe(binary)
    require(binary_target(binary.read_bytes())==target,'构建输出架构不符')
    expected_name=REGISTRY.get('abi_name','mGBA').lower()
    require(abi['library_name'].lower()==expected_name and source_abi_version_matches(chosen,abi['library_version']),'原生 Core 版本不符')
    evidence={'platform':platform.platform(),'machine':platform.machine(),'runner_image':os.environ.get('ImageVersion','local'),
              'python':sys.version,'cmake':run(['cmake','--version']),'dependencies':dependencies,'abi':abi,
              'compiler':logs.get('compiler',''),'cmake_cache':logs.get('cmake_cache',''),'build_log':logs['build_log'],
              'configure_log':logs.get('configure_log',''),'submodules':submodules,'supply_kind':'source','prebuilt_fallback_reason':fallback_reason}
    if android_runtime is not None:
        evidence['android_runtime']=android_runtime
        evidence['resource_version']=chosen['version']+'-snapshot.'+chosen['sha'][:7]
    elif REGISTRY.get('source_kind')=='pinned-reference' or manual_source_snapshot(chosen['tag']) is not None:
        evidence['resource_version']=prebuilt.resource_version(abi['library_version'])
    if 'gba_ds_dependency' in lock:
        evidence['resource_version']=chosen['version']
    if source_patch:
        evidence['source_patch']=source_patch
    if target.startswith('macos'):
        evidence['sdk']=run(['xcrun','--show-sdk-version']);evidence['binary_load_commands']=run(['otool','-l',binary])
    if target.startswith('linux'): evidence['symbol_versions']=run(['readelf','--version-info',binary])
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    if source_patch:
        shutil.copyfile(ROOT/source_patch['path'],output/source_patch['asset'])
    archive=output/f'{CORE}-source-{chosen["sha"]}.tar.gz'
    print(f'[core-release] {CORE}/{target}: corresponding source archive',file=sys.stderr,flush=True)
    archive_source(source,archive)
    evidence['source_archive']={'file':archive.name,'sha256':sha256(archive),'size_bytes':archive.stat().st_size}
    notice_paths=source_license_files(chosen)
    license_files=[source/name for name in notice_paths]
    if 'target_sources' in lock:
        evidence['source_notices']={name:sha256(source/name) for name in notice_paths}
    if CORE != 'mgba':
        license_files += [p for p in source.rglob('*') if p.is_file() and not p.is_symlink() and '.git' not in p.parts and re.match(r'^(licen[sc]e|copying|notice|copyright)',p.name,re.I)]
    license_files=sorted(set(license_files))
    license_bundle=work/'LICENSE'
    license_bundle.write_text('\n\n'.join(f'=== {p.relative_to(source)} ===\n{p.read_text(encoding="utf-8",errors="replace")}' for p in license_files)+('\nblip-buf Copyright (C) 2003-2009 Shay Green. LGPL-2.1-or-later.\n' if CORE=='mgba' and 'src/third-party/blip_buf/license.txt' in notice_paths else ''),encoding='utf-8')
    if CORE=='bsnes' and target.startswith('windows'):
        runtime_notices={}
        for name in ['COPYING.RUNTIME','COPYING3']:
            notice=Path('C:/msys64/mingw64/share/licenses/libgomp')/name
            require(notice.is_file(),'缺少静态 OpenMP 运行库许可')
            with license_bundle.open('a',encoding='utf-8') as bundled:
                bundled.write('\n=== GCC libgomp '+name+' ===\n'+notice.read_text(encoding='utf-8'))
            runtime_notices[name]=sha256(notice)
        evidence['toolchain_runtime_notices']=runtime_notices
    runtime={}
    if CORE=='gba-ds':
        from gba_ds_recipe import metadata_files,windows_runtime_notices
        runtime=metadata_files(source)
        if target.startswith('windows'):
            runtime_notices={}
            for path in windows_runtime_notices():
                name=path.parent.name+'/'+path.name
                with license_bundle.open('a',encoding='utf-8') as bundled:
                    bundled.write('\n=== MinGW '+name+' ===\n'+path.read_text(encoding='utf-8',errors='replace'))
                runtime_notices[name]=sha256(path)
            evidence['toolchain_runtime_notices']=runtime_notices
    if REGISTRY.get('runtime_assets'):
        assets=source/REGISTRY['runtime_assets']['source']
        for required in REGISTRY['required_runtime_assets']: require((assets/required).exists(),'缺少必需运行资源: '+required)
        for path in sorted(assets.rglob('*')):
            if '.git' in path.relative_to(assets).parts or path.name == '.gitignore': continue
            require(not path.is_symlink(),'运行资源不接受符号链接')
            if path.is_file(): runtime[f'cores/{CORE}/'+REGISTRY['runtime_assets']['destination']+'/'+path.relative_to(assets).as_posix()]=path.read_bytes()
    if android_runtime is not None:
        from core_settings import curate_from_probe
        settings,evidence['settings_curation']=curate_from_probe(CORE,raw_settings)
    else:
        settings=extract_settings(binary,evidence)
    if CORE=='gba-ds':
        curation=evidence['settings_curation']
        require(not any(curation[k] for k in ('absentOptions','absentChoices','unmappedOptions'))
                and not any(curation['missingTranslations'].values()),'GBA DS 真实选项与已审设置不符')
    return package(lock,target,binary,license_bundle,evidence,output,runtime,settings=settings)

def validate_publication(existing, expected):
    if existing is None:
        return sorted(expected)
    require(existing['draft'], '拒绝覆盖已公开 Release（包括试运行 prerelease）')
    assets = existing['assets']
    require(len({a['name'] for a in assets}) == len(assets), 'Draft 资产重复')
    for asset in assets:
        require(asset['name'] in expected and asset.get('digest') == 'sha256:' + expected[asset['name']],
                '拒绝覆盖已有 Draft 资产；摘要不符或不受支持')
    return sorted(set(expected) - {a['name'] for a in assets})

def publish(directory):
    directory = Path(directory)
    summary = verify_release(directory)
    lock = summary['lock']
    require_recipe_checkout(lock)
    repo = REGISTRY['release_repo']
    tag = lock['release_tag']
    # 发布只接受有明确发布保护的平台；每次真正发布前再次审计来源。
    for source in [lock['source'],*lock.get('target_sources',{}).values()]:
        require(resolve_target_source(source)==source['sha'], '发布前来源 tag 移动')
    files = sorted(p for p in directory.iterdir() if p.is_file())
    expected_names = {a['file'] for a in summary['artifacts']} | {a['target']+'.report.json' for a in summary['artifacts']}
    expected_names |= {'input-lock.json', 'release-report.json', 'SHA256SUMS'}
    if summary['source_archive']: expected_names.add(summary['source_archive']['file'])
    expected_names.update(a['file'] for a in summary.get('source_archives',[]))
    expected_names.update(patch['file'] for patch in summary.get('source_patches',[]))
    require({p.name for p in files} == expected_names, '发布目录有未登记文件')
    expected = {p.name: sha256(p) for p in files}
    adopted = published_sources()
    require(not adopted or cart_version_key(lock['cart_version']) > max(cart_version_key(p['cart_version']) for p in adopted), '新 Cart 版本必须大于所有已发布版本，拒绝覆盖或降级')
    existing = api(f'repos/{repo}/releases/tags/{urllib.parse.quote(tag, safe="")}', missing_ok=True)
    missing = validate_publication(existing, expected)
    if existing is None:
        # 拒绝复用游离 tag，防止发布指向错误配方。
        prior_tag = api(f'repos/{repo}/git/ref/tags/{urllib.parse.quote(tag, safe="")}', missing_ok=True)
        require(prior_tag is None, '发布 tag 已存在但没有可恢复 Draft')
        supplies='\n'.join(f'- {a["target"]}: {a["evidence"].get("supply_kind","source")} / {a["evidence"].get("resource_version",lock["source"]["version"])}' for a in summary['artifacts'])
        notes = (f'{core_name()} / 参考版本 {lock["source"]["version"]}（参考源码 {lock["source"]["sha"]}）\n\n'
                 f'Continue Cart {lock["cart_version"]}；原生 ABI 检查通过，未进行 ROM/图像/音频/性能验收。\n'
                 f'{supplies}\n\n全部登记目标和校验材料先收齐，再公开；源码归档仅覆盖本轮源码构建的目标。详见 release-report.json 与各包 SOURCE.md。')
        if REGISTRY.get('owned_packaging'):
            notes = (ROOT/'packaging'/CORE/'RELEASE_NOTES.md').read_text(encoding='utf-8').rstrip() + '\n\n' + notes
        existing = api(f'repos/{repo}/releases', 'POST', {'tag_name':tag, 'target_commitish':lock['recipe']['commit'],
                      'name':f'{core_name()} / Cart {lock["cart_version"]}',
                      'body':notes, 'draft':True, 'prerelease':'-' in lock['cart_version']})
    for name in missing:
        run(['gh', 'release', 'upload', tag, directory/name, '--repo', repo])
    remote = api(f'repos/{repo}/releases/{existing["id"]}')
    require(validate_publication(remote, expected) == [], 'Draft 未收齐全部资产')
    # 不使用 --clobber；GitHub 不可变 Release 发布后由平台锁定。
    result = api(f'repos/{repo}/releases/{existing["id"]}', 'PATCH', {'draft':False, 'make_latest':'false' if '-' in lock['cart_version'] else 'true'})
    require(result.get('immutable') is True, '发布未获得 GitHub immutable 保护；请检查仓库设置')
    return {'release_url':result['html_url'], 'immutable':result['immutable']}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('check')
    check.add_argument('core', choices=sorted(p.stem for p in (ROOT/'registry').glob('*.json')))
    check.add_argument('--output', default='candidate.json')
    prep = sub.add_parser('prepare')
    prep.add_argument('core', choices=sorted(p.stem for p in (ROOT/'registry').glob('*.json')))
    prep.add_argument('version')
    prep.add_argument('--cart-version')
    prep.add_argument('--supply',choices=['auto','source','prebuilt'])
    prep.add_argument('--include-android',action='store_true')
    prep.add_argument('--preflight',action='store_true',help='生成源码输入锁而不创建远程配方引用')
    prep.add_argument('--output', default='input-lock.json')
    builder = sub.add_parser('build')
    builder.add_argument('input_lock')
    builder.add_argument('target', choices=[*TARGETS,ANDROID])
    builder.add_argument('--output', default='dist')
    builder.add_argument('--core', choices=sorted(p.stem for p in (ROOT/'registry').glob('*.json')))
    for command in ('verify', 'publish'):
        p = sub.add_parser(command)
        p.add_argument('directory')
        p.add_argument('--core', choices=sorted(p.stem for p in (ROOT/'registry').glob('*.json')))
    probe=sub.add_parser('inspect-prebuilt')
    probe.add_argument('core',choices=sorted(p.stem for p in (ROOT/'registry').glob('*.json')))
    probe.add_argument('--previous',type=Path)
    probe.add_argument('--output',default='prebuilt-observation.json')
    args = parser.parse_args()
    try:
        if args.command in ('check','prepare','inspect-prebuilt'):
            select_core(args.core)
        else:
            path=Path(args.input_lock) if args.command=='build' else Path(args.directory)/'input-lock.json'
            activate_lock(json.loads(path.read_text(encoding='utf-8')),args.core)
        if args.command == 'inspect-prebuilt':
            target=native_target();url,member=prebuilt_location(target)
            description=prebuilt.describe(url,member)
            with tempfile.TemporaryDirectory(prefix='continue-prebuilt-probe-') as temporary:
                binary=Path(temporary)/member;binary.write_bytes(prebuilt.retrieve(description))
                require(binary_target(binary.read_bytes())==target,'预编译架构不符')
                abi=abi_probe(binary)
            observation={'version':abi['library_version'],'revision':prebuilt.revision(abi['library_version']),'payload_sha256':description['payload_sha256']}
            previous=json.loads(args.previous.read_text(encoding='utf-8')).get('identity') if args.previous else None
            result={'core':CORE,'target':target,'identity':observation,'change':prebuilt.classify(previous,observation),'origin':description,'abi':abi}
            write_json(args.output,result)
        elif args.command == 'check':
            adopted = published_sources()
            candidate = None if REGISTRY.get('source_kind') == 'pinned-reference' else select_candidate(pages(f'repos/{REGISTRY["upstream_repo"]}/releases'), adopted, resolve_tag)
            result = {'update': candidate is not None, 'candidate':candidate}
            if REGISTRY.get('source_kind') == 'pinned-reference':
                result['policy'] = '已固定源码参考；使用 inspect-prebuilt 观察上游二进制变化，不虚构正式 Release 更新'
            if candidate:
                result['cart_version'] = allocate_cart_version(adopted)
            write_json(args.output, result)
            if os.environ.get('GITHUB_OUTPUT'):
                with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
                    output.write(f'update={str(result["update"]).lower()}\n')
                    if candidate:
                        output.write(f'version={candidate["tag"]}\ncart_version={result["cart_version"]}\n')
        elif args.command == 'prepare':
            cart = args.cart_version or allocate_cart_version(published_sources())
            result = prepare(args.version,cart,args.output,args.supply,args.include_android,preflight=args.preflight)
        elif args.command == 'build':
            result = build(args.input_lock, args.target, args.output)
        elif args.command == 'verify':
            result = verify_release(args.directory)
        else:
            result = publish(args.directory)
        printable = {k: result[k] for k in ('file', 'sha256', 'size_bytes', 'target', 'binary_sha256')} if args.command == 'build' else result
        print(json.dumps(printable, indent=2, ensure_ascii=False))
    except (ReleaseError, OSError, KeyError, ValueError, zipfile.BadZipFile) as error:
        print(f'core-release: {error}', file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
