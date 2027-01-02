## v1.32.1-prebuilt.1

- 首次封装 Beetle Saturn（`mednafen_saturn`）官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`mednafen_saturn_libretro.dylib`（自报版本 `v1.32.1`，2026-12-31 官包，Mach-O arm64 `PLATFORM_MACOS`，仅依赖 `libc++` 与 `libSystem`）
  - `linux-x86_64`：`mednafen_saturn_libretro.so`（自报版本 `v1.32.1`，2026-12-31 官包，ELF64 x86-64，仅依赖 `libpthread` 与 `libc`）
  - `windows-x86_64`：`mednafen_saturn_libretro.dll`（自报版本 `v1.32.1`，2026-12-31 官包，PE32+ x86-64，仅依赖 `KERNEL32.dll` 与 `msvcrt.dll`）
  - `android-aarch64`：`mednafen_saturn_libretro_android.so`（自报版本 `v1.32.1 863e876`，2026-12-31 官包，ELF64 AArch64，16 KB 页对齐，仅依赖 `libc`/`libm`/`libdl`）
  - `ios-aarch64`：`mednafen_saturn_libretro_ios.dylib`（自报版本 `v1.32.1`，2026-12-31 官包，Mach-O arm64 `LC_VERSION_MIN_IPHONEOS` 8.0 / SDK 18.0，仅依赖 `libc++` 与 `libSystem`）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 5 组 35 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、玩家向说明与候选标签。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-2.0-or-later 许可全文。

> 当前为预发布预编译卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。运行游戏需用户自行提供原机 Saturn BIOS（`sega_101.bin` / `mpr-17933.bin`）。仅 `macos-aarch64` 完成本机 ABI 探测与 `retro_init`/`retro_deinit` 校验，其余目标仅通过静态架构与卡带完整性校验。
