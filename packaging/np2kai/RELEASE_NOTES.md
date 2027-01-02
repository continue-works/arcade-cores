## v0.86.0-prebuilt.1

- 封装 Neko Project II Kai 核心，覆盖五个原生目标：
  - `macos-aarch64`：`np2kai_libretro.dylib`（自报版本 `rev.22 1f9d90c`，2026-12-31 官方 Libretro 预编译包）
  - `linux-x86_64`：`np2kai_libretro.so`（自报版本 `rev.22 1f9d90c`，2026-12-31 官方 Libretro 预编译包）
  - `windows-x86_64`：`np2kai_libretro.dll`（自报版本 `rev.22 1f9d90c`，2026-12-31 官方 Libretro 预编译包）
  - `android-aarch64`：`np2kai_libretro_android.so`（内置提交 `1f9d90c`，2026-12-31 官方 Libretro 预编译包）
  - `ios-aarch64`：`np2kai.dylib`（自报版本 `rev.22 1f9d90c`，由 Continue 从上游 `libretro/NP2kai@1f9d90c` 使用 Xcode 27.3 / `iPhoneOS27.3.sdk` 源码构建，`LC_BUILD_VERSION` `platform=IOS(2)` `minos=18.0` `sdk=27.3`，`@rpath/np2kai.dylib`，零 RWX、仅链接 `libSystem.B.dylib`/`libc++.1.dylib`、25 个标准 `_retro_*` 导出、零受限 API，`SUPPORT_ASYNC_CPU=1` 完整保留 46 项核心选项，binary SHA-256 `6833c84a7a34192818ce2a857998277414fb5f33f89c3fb96950552b37a42554`）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 5 组 46 项设置（系统与存储、画面与显示、音频与混音、图形加速卡与 PCI、键盘鼠标与手柄），补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、说明与候选标签。
- `android-aarch64` 官方预编译包因上游构建未启用 `SUPPORT_ASYNC_CPU`，实际提供 45 项设置（不含 `np2kai_async_cpu`），该目标包内的 `settings.json` 已如实对齐至 45 项；`ios-aarch64` 源码构建启用 `SUPPORT_ASYNC_CPU=1`，完整提供全部 46 项设置。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 MIT 许可文本与组件署名。

> 当前为预发布卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 与核心选项探测；`ios-aarch64` 已通过完整 iOS 18 Mach-O / 依赖 / 符号与选项键静态审计，其余目标通过静态架构、依赖与卡带完整性校验。
