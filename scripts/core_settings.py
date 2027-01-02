#!/usr/bin/env python3
"""在原生构建进程中读取 Libretro 设置声明，转换为 continue.settings.v1。

默认只执行环境注册；按登记阶段可初始化或触发内容加载以收集延迟声明。
不运行帧、不触碰玩家设置；需要真实内容的 Core 必须显式提供已授权输入。
"""
import argparse
import ctypes as c
from copy import deepcopy
import json
import tempfile
import zipfile
import sys
from pathlib import Path

class Variable(c.Structure):
    _fields_ = [('key', c.c_char_p), ('value', c.c_char_p)]

class GameInfo(c.Structure):
    _fields_ = [('path',c.c_char_p),('data',c.c_void_p),('size',c.c_size_t),('meta',c.c_char_p)]

class Value(c.Structure):
    _fields_ = [('value', c.c_char_p), ('label', c.c_char_p)]
class DefinitionV1(c.Structure):
    _fields_ = [('key', c.c_char_p), ('desc', c.c_char_p), ('info', c.c_char_p),
                ('values', Value * 128), ('default_value', c.c_char_p)]
class DefinitionV2(c.Structure):
    _fields_ = [('key', c.c_char_p), ('desc', c.c_char_p), ('desc_categorized', c.c_char_p),
                ('info', c.c_char_p), ('info_categorized', c.c_char_p), ('category_key', c.c_char_p),
                ('values', Value * 128), ('default_value', c.c_char_p)]
class Category(c.Structure):
    _fields_ = [('key', c.c_char_p), ('desc', c.c_char_p), ('info', c.c_char_p)]
class OptionsV2(c.Structure):
    _fields_ = [('categories', c.POINTER(Category)), ('definitions', c.POINTER(DefinitionV2))]
class IntlV1(c.Structure):
    _fields_ = [('us', c.POINTER(DefinitionV1)), ('local', c.POINTER(DefinitionV1))]
class IntlV2(c.Structure):
    _fields_ = [('us', c.POINTER(OptionsV2)), ('local', c.POINTER(OptionsV2))]


def text(value):
    return value.decode('utf-8') if value else ''


def table(pointer):
    if pointer:
        for index in range(4096):
            item = pointer[index]
            if not item.key:
                return
            yield item
        raise ValueError('Core 设置表未终止')


def description_v0(variables):
    result = {'schema':'continue.settings.v1', 'defaultLocale':'en', 'groups':[], 'settings':[]}
    for item in table(variables):
        title, separator, raw = text(item.value).partition(';')
        if not separator:
            raise ValueError(f'Core 旧版选项 {text(item.key)} 缺少候选值分隔符')
        values = raw.lstrip().split('|')
        if any(not value for value in values):
            raise ValueError(f'Core 旧版选项 {text(item.key)} 包含空候选值')
        result['settings'].append({'id':text(item.key), 'group':None, 'type':'choice',
            'title':{'en':title}, 'description':{}, 'default':values[0],
            'choices':[{'value':value, 'label':{'en':value}} for value in values]})
    return result


def description_v1(definitions, local=None):
    result = {'schema': 'continue.settings.v1', 'defaultLocale': 'en', 'groups': [], 'settings': []}
    translations = {text(item.key): item for item in table(local)}
    for item in table(definitions):
        key = text(item.key)
        if isinstance(item, DefinitionV2) and item.default_value is None:
            continue
        choices = []
        for value in item.values:
            if not value.value:
                break
            choices.append({'value': text(value.value), 'label': {'en': text(value.label or value.value)}})
        if not choices:
            raise ValueError(f'Core 选项 {key} 没有候选值')
        setting = {'id': key, 'group': text(getattr(item, 'category_key', None)) or None,
                   'type': 'choice', 'title': {'en': text(item.desc) or key},
                   'description': {'en': text(item.info)} if item.info else {},
                   'default': text(item.default_value) if item.default_value is not None else choices[0]['value'],
                   'choices': choices}
        translated = translations.get(key)
        if translated:
            if translated.desc:
                setting['title']['zh-CN'] = text(translated.desc)
            if translated.info:
                setting['description']['zh-CN'] = text(translated.info)
            labels = {text(v.value): text(v.label) for v in translated.values if v.value and v.label}
            for choice in choices:
                if choice['value'] in labels:
                    choice['label']['zh-CN'] = labels[choice['value']]
        result['settings'].append(setting)
    return result


def description(us, local=None):
    result = description_v1(us.definitions, local.definitions if local else None)
    translations = {text(item.key): item for item in table(local.categories if local else None)}
    for category in table(us.categories):
        key = text(category.key)
        group = {'id': key, 'title': {'en': text(category.desc) or key},
                 'description': {'en': text(category.info)} if category.info else {}}
        translated = translations.get(key)
        if translated:
            if translated.desc:
                group['title']['zh-CN'] = text(translated.desc)
            if translated.info:
                group['description']['zh-CN'] = text(translated.info)
        result['groups'].append(group)
    return result


def apply_presentation(description, hints):
    """只修饰二进制实际声明的选项，不能新增候选值或覆盖默认值。"""
    for setting in description['settings']:
        hint = hints.get(setting['id'])
        if hint is None:
            continue
        if hint['control'] == 'switch':
            values = {choice['value'] for choice in setting['choices']}
            if len(values) != 2 or hint['onValue'] == hint['offValue'] or values != {hint['onValue'], hint['offValue']}:
                raise ValueError(f"选项 {setting['id']} 的开关展示映射与二进制候选值不符")
        setting['presentation'] = dict(hint)
    return description


def curate(raw, profile, locales):
    """在生产边界合并自有资料；Core 决定实际设置、候选值和默认值。"""
    if not {'schema','groups','options'} <= set(profile) or set(profile) - {'schema','groups','options','excludedOptions'} or profile['schema'] != 'continue.core-settings-profile.v1':
        raise ValueError('未知 Core 设置资料格式')
    excluded=profile.get('excludedOptions',{})
    if set(excluded) & set(profile['options']) or any(not isinstance(reason,str) or not reason.strip() for reason in excluded.values()):
        raise ValueError('排除项必须独立记录具体原因')
    group_ids = profile['groups']
    if len(set(group_ids)) != len(group_ids) or 'uncategorized' in group_ids:
        raise ValueError('分组 ID 重复或使用了保留 ID')
    for key, option in profile['options'].items():
        if set(option) - {'group', 'presentation'} or 'group' not in option:
            raise ValueError(f'选项 {key} 包含不支持的资料字段')
        if option['group'] is not None and option['group'] not in group_ids:
            raise ValueError(f'选项 {key} 引用了未知分组')
        hint = option.get('presentation')
        if hint is not None:
            if hint.get('control') not in ('switch', 'select', 'segmented') or set(hint) - {'control','featured','onValue','offValue'}:
                raise ValueError(f'选项 {key} 的显示提示无效')
            if hint['control'] == 'switch' and not {'onValue','offValue'} <= set(hint):
                raise ValueError(f'选项 {key} 缺少开关值映射')
    if 'en' not in locales:
        raise ValueError('Core 设置资料缺少英文文案')
    for locale, content in locales.items():
        if set(content) != {'groups','options'} or set(content['groups']) - set(group_ids) or set(content['options']) - set(profile['options']):
            raise ValueError(f'{locale} 包含未声明的翻译条目')
        for section, allowed in [('groups', {'title','description'}), ('options', {'title','description','choices'})]:
            for entry in content[section].values():
                if set(entry) - allowed:
                    raise ValueError(f'{locale} 包含未知翻译字段')
                for field, value in entry.items():
                    texts = value.values() if field == 'choices' else [value]
                    if any(not isinstance(text, str) or not text.strip() for text in texts):
                        raise ValueError(f'{locale} 包含空翻译')
    for group in group_ids:
        if not locales['en']['groups'].get(group, {}).get('title'):
            raise ValueError(f'分组 {group} 缺少英文名称')

    result = deepcopy(raw)
    settings = {item['id']: item for item in result['settings'] if item['id'] not in excluded}
    report = {'unmappedOptions': [key for key in settings if key not in profile['options']],
              'absentOptions': [key for key in profile['options'] if key not in settings],
              'absentChoices': {}, 'missingTranslations': {locale: [] for locale in locales}}
    if excluded:
        report['excludedOptions'] = {item['id']:excluded[item['id']] for item in result['settings'] if item['id'] in excluded}
    # 资料文件中分组和选项的顺序就是显示顺序；新增设置排在已整理设置后面。
    ordered = [settings[key] for key in profile['options'] if key in settings]
    ordered.extend(settings[key] for key in report['unmappedOptions'])
    upstream_groups = {group['id']: group for group in result['groups']}
    groups = [{'id': key, 'title': {}, 'description': {}} for key in group_ids]
    group_map = {group['id']: group for group in groups}
    for group in groups:
        for locale, content in locales.items():
            for field, text in content['groups'].get(group['id'], {}).items():
                group[field][locale] = text
            if not group['title'].get(locale):
                report['missingTranslations'][locale].append(f"groups.{group['id']}.title")
    for setting in ordered:
        key = setting['id']
        option = profile['options'].get(key)
        if option is not None:
            setting['group'] = option['group']
            if 'presentation' in option:
                apply_presentation({'settings': [setting]}, {key: option['presentation']})
        elif setting['group'] in upstream_groups:
            if setting['group'] not in group_map:
                group = upstream_groups[setting['group']]
                groups.append(group)
                group_map[group['id']] = group
        else:
            setting['group'] = 'uncategorized'
            if 'uncategorized' not in group_map:
                group = {'id':'uncategorized','title':{'en':'Other options','zh-CN':'其他选项'},'description':{}}
                groups.append(group)
                group_map[group['id']] = group
        choices = {choice['value']: choice for choice in setting['choices']}
        for locale, content in locales.items():
            entry = content['options'].get(key, {})
            for field in ('title', 'description'):
                if field in entry:
                    setting[field][locale] = entry[field]
                if setting[field].get('en') and not setting[field].get(locale):
                    report['missingTranslations'][locale].append(f'{key}.{field}')
            for value, label in entry.get('choices', {}).items():
                if value in choices:
                    choices[value]['label'][locale] = label
                else:
                    report['absentChoices'].setdefault(key, {}).setdefault(locale, []).append(value)
            for value, choice in choices.items():
                if not choice['label'].get(locale):
                    report['missingTranslations'][locale].append(f'{key}.choices.{value}')
    result['groups'] = [group for group in groups if any(setting['group'] == group['id'] for setting in ordered)]
    result['settings'] = [setting for group in result['groups'] for setting in ordered if setting['group'] == group['id']]
    result['settings'].extend(setting for setting in ordered if setting['group'] is None)
    for setting in result['settings']:
        values=[choice['value'] for choice in setting['choices']]
        if setting['default'] not in values or len(values)!=len(set(values)):
            raise ValueError(f"选项 {setting['id']} 的上游默认值或候选值无效；需明确记录排除或修复上游")
    return result, report


def generate(binary, core, content=None):
    directory = Path(__file__).resolve().parents[1] / 'settings' / core
    registry = json.loads((directory.parents[1]/'registry'/f'{core}.json').read_text(encoding='utf-8'))
    if content is None and registry.get('settings_probe_driver'):
        # 仅触发已登记驱动的设置声明；空 ZIP 不包含游戏或 BIOS，不执行任何帧。
        with tempfile.TemporaryDirectory(prefix='continue-option-probe-') as temporary:
            content = Path(temporary) / (registry['settings_probe_driver'] + '.zip')
            with zipfile.ZipFile(content, 'w'):
                pass
            return generate(binary, core, content=content)
    if registry.get('settings_probe_content_required') and content is None:
        raise ValueError(f'{core} 的选项随内容延迟注册，需要通过 --content 提供已授权测试内容；不生成假空设置')
    profile = json.loads((directory / 'options.json').read_text(encoding='utf-8'))
    locales = {path.stem: json.loads(path.read_text(encoding='utf-8')) for path in sorted((directory / 'locales').glob('*.json'))}
    raw = probe(binary, stage=registry.get('settings_probe_stage', 'retro_set_environment'),
                content=content, language=0 if core == 'fbneo' else 12)
    return curate(raw, profile, locales)


def probe(binary, stage='retro_set_environment',content=None,language=12):
    library = c.CDLL(str(Path(binary).resolve()))
    library.retro_api_version.restype = c.c_uint
    if library.retro_api_version() != 1:
        raise ValueError('不支持的 Libretro API')
    collected = []
    errors = []
    directory_pointer = None
    callback_type = c.CFUNCTYPE(c.c_bool, c.c_uint, c.c_void_p)
    log_type = c.CFUNCTYPE(None,c.c_int,c.c_char_p)
    @log_type
    def log_callback(level,message):
        if message:
            print(message.decode('utf-8',errors='replace'),file=sys.stderr,end='')

    @callback_type
    def environment(command, data):
        try:
            if command == 27:
                c.cast(data,c.POINTER(c.c_void_p))[0] = c.cast(log_callback,c.c_void_p).value
                return True
            if command in (9,31) and directory_pointer is not None:
                c.cast(data,c.POINTER(c.c_char_p))[0] = directory_pointer
                return True
            if command == 18:
                return True
            if command == 10:
                return c.cast(data,c.POINTER(c.c_uint))[0] in (0,1,2)
            if command == 52:  # GET_CORE_OPTIONS_VERSION
                c.cast(data, c.POINTER(c.c_uint))[0] = 2
                return True
            if command == 39:
                c.cast(data, c.POINTER(c.c_uint))[0] = language
                return True
            if command == 67:  # SET_CORE_OPTIONS_V2
                collected.append(description(c.cast(data, c.POINTER(OptionsV2)).contents))
                return True
            if command == 68:  # SET_CORE_OPTIONS_V2_INTL
                options = c.cast(data, c.POINTER(IntlV2)).contents
                collected.append(description(options.us.contents, options.local.contents if options.local else None))
                return True
            if command == 16:  # SET_VARIABLES，Mesen / bsnes 的正式历史版本仍使用此 ABI
                collected.append(description_v0(c.cast(data, c.POINTER(Variable))))
                return True
            if command == 53:  # SET_CORE_OPTIONS
                collected.append(description_v1(c.cast(data, c.POINTER(DefinitionV1))))
                return True
            if command == 54:  # SET_CORE_OPTIONS_INTL
                options = c.cast(data, c.POINTER(IntlV1)).contents
                collected.append(description_v1(options.us, options.local))
                return True
            return False
        except Exception as error:
            errors.append(str(error))
            return False

    library.retro_set_environment.argtypes = [callback_type]
    if stage != 'retro_set_environment':
        with tempfile.TemporaryDirectory(prefix='continue-core-settings-init-') as directory:
            directory_pointer = directory.encode()
            library.retro_set_environment(environment)
            library.retro_init()
            if stage == 'retro_load_game':
                # 仅触发延迟注册；空归档不含游戏、固件，不运行帧。
                path=Path(content) if content is not None else Path(directory)/'continue-options-probe.zip'
                if content is None:
                    with zipfile.ZipFile(path,'w'):pass
                payload=c.create_string_buffer(path.read_bytes())
                info=GameInfo(str(path).encode(),c.cast(payload,c.c_void_p),len(payload)-1,None)
                library.retro_load_game.argtypes=[c.POINTER(GameInfo)]
                library.retro_load_game.restype=c.c_bool
                if library.retro_load_game(c.byref(info)):
                    library.retro_unload_game()
            library.retro_deinit()
    else:
        library.retro_set_environment(environment)
    if errors:
        raise ValueError('; '.join(errors))
    if not collected or not collected[-1]['settings']:
        raise ValueError(f'Core 未在 {stage} 阶段声明设置；需要单独确认内容或探测方式')
    return collected[-1]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--core', choices=sorted(path.stem for path in (Path(__file__).resolve().parents[1]/'registry').glob('*.json')))
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--stage', choices=['retro_set_environment','retro_init','retro_load_game'],default='retro_set_environment')
    parser.add_argument('--content',type=Path)
    args = parser.parse_args()
    result, report = generate(args.binary, args.core,content=args.content) if args.core else (probe(args.binary, stage=args.stage,content=args.content), None)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
