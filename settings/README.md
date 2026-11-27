# Core 设置资料

这里是 Continue 自己维护的设置资料。Core 导出的声明负责“实际支持什么”，本目录负责“怎样分组、命名、翻译和展示”。客户端消费合并后的文件，不另写 Core 专用分组或翻译表。

## 文件与对应关系

每个 Core 一个目录，包含：

- `options.json`：`continue.core-settings-profile.v1`。`groups` 数组顺序决定分组顺序；`options` 对象以原始 Core key 为键，条目顺序决定组内显示顺序。
- `locales/en.json`、`locales/zh-CN.json`：分组和选项的标题、说明、候选标签。技术名称、调色板品牌、数值和协议缩写可以原样保留。每个候选标签以原始 value 为键，不能用显示文本当存储值。
- `sources.json`（已在 bsnes 启用）：说明文字对应的来源 URL、固定 revision、Core 版本、逐项引用和版本差异。此文件也纳入配方指纹；说明是 Continue 根据来源自行整理和翻译，不冒充上游官方中文。

例如 `bsnes/options.json` 的一项：

```json
{
  "bsnes_dsp_cubic": {
    "group": "audio",
    "presentation": {
      "control": "switch",
      "onValue": "ON",
      "offValue": "OFF",
      "featured": true
    }
  }
}
```

相应的中文资料在 `locales/zh-CN.json` 的 `options` 下：

```json
{
  "bsnes_dsp_cubic": {
    "title": "DSP 三次插值",
    "choices": { "OFF": "关闭", "ON": "开启" }
  }
}
```

允许的显示提示是 `select`、`segmented`、`switch`，以及 `featured`。开关必须明确给出匹配实际两个候选值的开关值。分组、常用项和翻译不修改原始 key、合法 value 或默认值；倍率等多值选项保留真实选择范围。

## 生成与维护

```sh
mise exec -- python3 scripts/core_settings.py /absolute/path/bsnes.dylib \
  --core bsnes --output settings.json --report settings-report.json
mise run test
```

正式源码构建与预编译供应在原生 ABI 校验后都调用同一生成器。每个目标独立探测；缺失选项不从资料表捏造。所有本 Core 的资料 JSON 纳入配方摘要，需重新 prepare 输入锁。打包报告的 `evidence.settings_curation` 保留本次对照结果。

合并顺序：先复制实际声明，按 key 关联资料，再覆盖已维护语言中的标题、说明和候选标签；未覆盖的上游文案保留。组内顺序按本表，实际声明中未整理的选项排在后面；有上游分组时沿用，否则进入「其他选项」。无用的空分组不输出。

报告字段：

| 字段 | 含义与处理 |
| --- | --- |
| `unmappedOptions` | Core 新增、尚未整理的选项；仍输出并集中补资料 |
| `absentOptions` | 资料有记录但本次二进制没有的选项；不输出，可用于不同版本或目标 |
| `absentChoices` | 当前二进制没有的候选翻译；不添加候选值，核对版本变化后维护 |
| `missingTranslations` | 最终合并后缺少的标题、现有说明或候选标签；保留上游英文并补翻译 |

分组引用、资料字段、翻译引用和开关映射在生成入口校验。错误映射会批量误导显示或写值，因此明确失败；选项或翻译的正常增减进入报告，不用复杂兼容分支掩盖。

## 当前基线

2026-11-23：mGBA 0.10.5（13 项 / 5 组）、Mesen 0.9.9（22 项 / 5 组）、bsnes 115（24 项 / 5 组）、PPSSPP 1.20.4（76 项 / 6 组）。135 项都有自有中文标题、分组、英文资料和中英文候选标签，实际存在的上游说明也已补齐中文。没有新增 Core 能力或改变默认值。

`tests/fixtures/core-options/*.json` 是上述实际动态库提取的原始声明快照，只作固定测试证据，不用它代替构建时原生提取。源自前轮 `/Volumes/GM9000/Continue/core-settings-dialog-20261123/` 已核验二进制；实际二进制摘要、来源和运行资源沿用对应构建报告。

新增或更新 Core 时先执行真实提取，按报告更新本目录；测试保证本基线无漏项，并比较生成前后的 key、默认值和候选值。发布继续遵守既有三目标验收，不把本机单目标草稿当作公开发布。

2026-11-24，bsnes 已补齐全部 24 项和 5 个分组的中英文说明。分组描述介绍用途，选项描述说明作用、适用情况与主要取舍；Mode 7 组增加面向玩家的标题。来源使用固定的 Libretro 文档 revision，并对照 v115 源码。发现的 SA1 / SuperFX 超频声明与运行读取键名差异已在资料中标明可能无法生效，没有修改原始 key 或 Core 二进制。其余 Core 的说明覆盖度不因“缺失翻译为 0”而被视为完整，需分别补齐和核对。

## 第一批扩展（2026-11-24）

新增登记 17 个 Core，其中 15 个已从 macOS arm64 实际动态库提取并打包。FBNeo、MAME 2003 Plus 的选项随内容延迟注册，当前缺少匹配的测试内容，保留 `pending.json`，不以空设置冒充完成。melonDS DS 在 `retro_load_game` 阶段声明选项；探测不执行帧，不代表游戏加载成功。使用 `CONTINUE_CORE_PROBE_CONTENT` 或提取命令的 `--content` 提供内容。

`options.json` 可用 `excludedOptions: {原始key: 原因}` 明确排除无法携带的主机网卡、无效默认值或仅用于上游菜单显隐的选项；这些排除会进入生成报告。其余原始 key/value/default 保持不变。不能把本机网卡与 MAC 地址写进可分发描述。

15 个资料目录均包含自有分组、分组说明、英文选项说明、中文语言文件和封面。中文覆盖不齐的高级选项保留英文，并在 `sources.json.localizationReview` 与生成报告中列出；语言文件存在不代表翻译审校完成。封面复用主项目 `media/cores/<core>/cartridge.png`，来源与摘要记录在 `media/<core>/provenance.json`。来源图片的公开分发授权仍需按素材说明核对。

本批使用 Buildbot 冻结快照；`pinned-reference` 只是许可与选项解释的源码参考，不声称就是二进制精确源码。不能从未知/非数字 ABI 版本杜撰正式版本号。仅完成本机 arm64 草稿，不构成 Windows/Linux 验收或公开发布。

### 中文资料续作

2026-11-24 续作补齐 melonDS DS、Mupen64Plus Next、ParaLLEl N64、PCSX ReARMed、SwanStation 共 450 项中文标题、说明及全部候选标签；数值、算法和型号保留通用写法。按实际快照合并后的缺失报告为 0，并有专门完整性测试。N64 插件、VR、Aleck64 与 SwanStation PGXP 有独立分组说明；15 包最终输出共 891 项、81 组。旧段落描述的是初轮状态。

原机 BIOS、固件、NAND 不随 Core Cart 分发；Core 自身的开源替代实现独立说明。后续社区系统资源包另行制作并记录来源、授权、摘要和适用机型，当前没有自动下载或打包原机固件。
