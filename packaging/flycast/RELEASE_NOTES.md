## v2.7.0-prebuilt.1

- 首次封装 Flycast 官方 Libretro 预编译核心（上游基线 `flyinghead/flycast` 提交 `fca27f0`，位于 `v2.7` 之后），覆盖五个原生目标：
  - `macos-aarch64`：`flycast_libretro.dylib`（自报版本 `fca27f0`，2026-12-31 官包，Mach-O arm64 `PLATFORM_MACOS`，仅依赖苹果系统框架）
  - `linux-x86_64`：`flycast_libretro.so`（自报版本 `fca27f0`，2026-12-31 官包，ELF64 x86-64；动态依赖含 `libcurl.so.4` 与 `libgomp.so.1`）
  - `windows-x86_64`：`flycast_libretro.dll`（自报版本 `fca27f0`，2026-12-31 官包，PE32+ x86-64；仅依赖 Windows 系统 DLL，无 MSVC 可再发行运行库依赖）
  - `android-aarch64`：`flycast_libretro_android.so`（自报版本 `fca27f0`，2026-12-31 官包，ELF64 AArch64，16 KB 页对齐，仅依赖 Android NDK 系统库）
  - `ios-aarch64`：`flycast_libretro.dylib`（自报版本 `fca27f0`，2026-12-31 官包，已通过 `otool -l` 实测确认为 Mach-O arm64 `PLATFORM_IOS` / minos 13.0，仅依赖 iOS 系统框架；GPL-2.0 核心仅用于侧载分发，不进入 iOS App Store）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 7 组 87 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、玩家向说明与候选标签；上游 `shell/libretro/libretro.cpp` 中 2 项仅控制旧式 RetroArch 菜单可见性的开关（`reicast_show_lightgun_settings`、`reicast_show_vmu_screen_settings`）已按规范显式排除。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-2.0 许可全文。

> 当前为预发布预编译卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 探测与 `retro_init`/`retro_deinit` 校验，其余目标仅通过静态架构与卡带完整性校验。
