## v0.9.35-prebuilt.1

- 首次作为 Continue 社区核心封装 Beetle Cygne（`mednafen_wswan`）官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`mednafen_wswan_libretro.dylib`（版本 `v0.9.35.1 77d2650`，Fri, 01 Jan 2027 09:56:06 GMT 官包；Mach-O 64-bit arm64, LC_BUILD_VERSION platform=MACOS(1) minos=11.0 sdk=15.0; links only /usr/lib/libSystem.B.dylib.）
  - `linux-x86_64`：`mednafen_wswan_libretro.so`（版本 `v0.9.35.1 77d2650`，Fri, 01 Jan 2027 10:56:06 GMT 官包；ELF64 x86-64 stripped, non-executable GNU_STACK; links only libc.so.6.）
  - `windows-x86_64`：`mednafen_wswan_libretro.dll`（版本 `v0.9.35.1 77d2650`，Fri, 01 Jan 2027 10:55:18 GMT 官包；PE32+ x86-64 DLL; imports only KERNEL32.dll, msvcrt.dll.）
  - `android-aarch64`：`mednafen_wswan_libretro_android.so`（版本 `v0.9.35.1`，Fri, 01 Jan 2027 10:57:08 GMT 官包；ELF64 AArch64 stripped, 16 KB (0x4000) PT_LOAD alignment, non-executable GNU_STACK; links only libc, libm, libdl.）
  - `ios-aarch64`：`mednafen_wswan_libretro_ios.dylib`（版本 `v0.9.35.1 77d2650`，Fri, 01 Jan 2027 09:56:10 GMT 官包；Mach-O 64-bit arm64, LC_VERSION_MIN_IPHONEOS 8.0 / sdk 18.0; links only /usr/lib/libSystem.B.dylib. GPL-2.0-or-later community/sideload only.）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 4 组 16 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、玩家向说明与候选标签。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-2.0-or-later 许可全文。
- 与内置 ares 相比，Beetle Cygne 体积更轻、性能开销极低，且与 RetroAchievements WonderSwan / Color 成就内存映射兼容性成熟。

> 当前为预编译社区卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 探测与 `retro_init`/`retro_deinit` 校验，其余目标仅通过静态架构与卡带完整性校验。
