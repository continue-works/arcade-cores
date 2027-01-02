## v0.289.0-prebuilt.1

- 首次作为 Continue 社区核心封装 MAME（`mame`）官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`mame_libretro.dylib`（版本 `0.289 (cc989eb6)`，Fri, 01 Jan 2027 09:42:08 GMT 官包；Mach-O 64-bit arm64, LC_BUILD_VERSION platform=MACOS(1) minos=11.0 sdk=15.0; Apple system frameworks/libs only (AudioUnit, AudioToolbox, CoreAudio, CoreServices, libutil, libc++, libSystem).）
  - `linux-x86_64`：`mame_libretro.so`（版本 `0.289 (cc989eb6)`，Fri, 01 Jan 2027 08:54:48 GMT 官包；ELF64 x86-64 stripped, non-executable GNU_STACK; links only libdl, libpthread, libutil, libm, libc.）
  - `windows-x86_64`：`mame_libretro.dll`（版本 `0.289 (cc989eb6)`，Fri, 01 Jan 2027 08:37:38 GMT 官包；PE32+ x86-64 DLL; imports only KERNEL32, SHELL32, SHLWAPI, WS2_32, WSOCK32, msvcrt.dll.）
  - `android-aarch64`：`mame_libretro_android.so`（版本 `0.289 (cc989eb6)`，Fri, 01 Jan 2027 09:15:24 GMT 官包；ELF64 AArch64 stripped, 16 KB (0x4000) PT_LOAD alignment, non-executable GNU_STACK; Android NDK system libs only (libc, libdl, libm, libandroid, liblog, libEGL, libGLESv1_CM, libGLESv2).）
  - `ios-aarch64`：`mame_libretro_ios.dylib`（版本 `0.289 (cc989eb6)`，Fri, 01 Jan 2027 09:44:58 GMT 官包；Mach-O 64-bit arm64, LC_BUILD_VERSION platform=IOS(2) minos=12.0 sdk=18.0; iOS system frameworks/libs only. GPL-2.0-or-later community/sideload only.）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 4 组 28 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、玩家向说明与候选标签。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-2.0-or-later 许可全文。
- MAME 驱动全集体积较大（压缩包约 92–116 MB，展开约 372–421 MB），请按需从社区源下载安装；运行游戏请使用与 MAME 0.289 匹配的 ROM 集。

> 当前为预编译社区卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 探测与 `retro_init`/`retro_deinit` 校验，其余目标仅通过静态架构与卡带完整性校验。
