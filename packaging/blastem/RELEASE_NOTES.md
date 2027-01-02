## v1.0.1-prebuilt.1

- 首次封装 BlastEm 官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`blastem_libretro.dylib`（自报版本 `1.0.1-pre`，2026-12-31 官包）
  - `linux-x86_64`：`blastem_libretro.so`（自报版本 `1.0.1-pre`，2026-12-31 官包）
  - `windows-x86_64`：`blastem_libretro.dll`（自报版本 `1.0.1-pre`，2026-12-31 官包）
  - `android-aarch64`：`blastem_libretro_android.so`（自报版本 `1.0.1-pre`，2026-12-31 官包）
  - `ios-aarch64`：`blastem_libretro_ios.dylib`（自报版本 `1.0.1-pre`，2026-12-30 官包）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 4 组 19 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、说明与候选标签；上游 `libblastem.c` 存在重复候选值的 5 项音频增益选项已按规范显式排除。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-3.0-or-later 许可全文。

> 当前为预发布预编译卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 探测与 Mega Drive 自制 ROM 实跑验证，其余目标仅通过静态架构与卡带完整性校验。
