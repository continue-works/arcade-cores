import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ENUMS = {
    'save_states': {'probe', 'none', 'session', 'persistent'},
    'game_save': {'probe', 'sram', 'core_files', 'none'},
    'screens': {'single', 'video_views', 'stacked', 'centered3ds'},
    'renderer': {'probe', 'software', 'vulkan'},
}
FLAGS = {'bottom_touch', 'seamless_relay', 'rewind', 'fast_forward', 'cheats', 'disc_swap',
         'achievements', 'netplay', 'microphone', 'gyroscope', 'camera', 'deterministic_replay'}
LISTS = {'bios_required', 'bios_optional'}
COMPAT_ENUMS = {'state_scope': {'cross_platform', 'same_endian', 'same_arch', 'same_platform', 'same_build'},
                'state_options_policy': {'exact', 'declared_only'}}
COMPAT_LISTS = {'state_options', 'compatible_core_versions', 'compatible_battery_cores'}


def validate(value):
    if not isinstance(value, dict):
        raise ValueError('核心能力声明必须为对象')
    for key, item in value.items():
        if key in ENUMS:
            valid = isinstance(item, str) and item in ENUMS[key]
        elif key in FLAGS:
            valid = type(item) is bool
        elif key in LISTS:
            valid = isinstance(item, list) and all(isinstance(x, str) for x in item)
        elif key == 'save_compatibility':
            valid = isinstance(item, dict)
            if valid:
                for name, field in item.items():
                    if name in COMPAT_ENUMS:
                        valid = isinstance(field, str) and field in COMPAT_ENUMS[name]
                    elif name in COMPAT_LISTS:
                        valid = isinstance(field, list) and all(isinstance(x, str) for x in field)
                    else:
                        valid = False
                    if not valid:
                        break
        else:
            valid = False
        if not valid:
            raise ValueError(f'核心能力声明字段无效：{key}')
    return value


def recipe_path(core):
    if not re.fullmatch(r'[a-z][a-z0-9-]*', core):
        raise ValueError('Core 名称无效')
    registry = ROOT/'registry'/f'{core}.json'
    return registry if registry.is_file() else ROOT/'capabilities'/f'{core}.json'


def load(core, target=None):
    path = recipe_path(core)
    value = json.loads(path.read_text())
    result = dict(value['capabilities'])
    if target is not None:
        result.update(value.get('capability_targets', {}).get(target, {}))
    return validate(result)


def apply(raw, value):
    validate(value)
    raw = re.sub(r'(?ms)^\[core\.capabilities(?:\.[^\]]+)?\]\s*\n.*?(?=^\[|\Z)', '', raw)
    raw = raw.rstrip() + '\n\n[core.capabilities]\n'
    for key, item in sorted(value.items()):
        if not isinstance(item, dict):
            raw += f'{key} = {json.dumps(item, ensure_ascii=False)}\n'
    for key, item in sorted(value.items()):
        if isinstance(item, dict):
            raw += f'\n[core.capabilities.{key}]\n'
            raw += ''.join(f'{name} = {json.dumps(field, ensure_ascii=False)}\n' for name, field in sorted(item.items()))
    return raw


def artifact(path):
    path = Path(path)
    bundle_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    records = []
    with zipfile.ZipFile(path) as archive:
        cart = tomllib.loads(archive.read('cartfile.toml').decode())
        for name in archive.namelist():
            if not name.endswith('/continue.toml'):
                continue
            resource = tomllib.loads(archive.read(name).decode())
            if resource.get('type') != 'core':
                continue
            core = resource['id'].removeprefix('org.continue.resource.core.')
            recipe = recipe_path(core)
            declared = resource.get('core', {}).get('capabilities')
            value = validate(declared) if declared is not None else load(core, cart['artifact']['target']['os']+'-'+cart['artifact']['target']['arch'])
            target = cart['artifact']['target']
            entry = resource['entrypoints'][target['os']+'_'+target['arch']]
            binary = archive.read(str(PurePosixPath(name).parent/entry))
            record = dict(cart_id=cart['id'], cart_version=cart['version'], bundle_sha256=bundle_sha256,
                resource_id=resource['id'], resource_version=resource['version'], target=target,
                binary_sha256=hashlib.sha256(binary).hexdigest(), capabilities=value,
                declaration_source='cart' if declared is not None else 'recipe')
            if declared is None:
                record.update(recipe=recipe.relative_to(ROOT).as_posix(), recipe_sha256=hashlib.sha256(recipe.read_bytes()).hexdigest())
            records.append(record)
    if not records:
        raise ValueError('Cart 不含核心资源')
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cart', action='append', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    records = [record for path in args.cart for record in artifact(path)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'schema':'continue.core-capability-artifacts.v1', 'artifacts':records}, indent=2, ensure_ascii=False)+'\n')
