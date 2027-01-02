## v1.29.0-prebuilt.1

- 首次作为 Continue 社区核心封装 Beetle NeoPop（`mednafen_ngp`）官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`mednafen_ngp_libretro.dylib`（版本 `v1.29.0.0 a50d5ac`，Fri, 01 Jan 2027 09:56:22 GMT 官包；Mach-O 64-bit arm64, LC_BUILD_VERSION platform=MACOS(1) minos=11.0 sdk=15.0; links only libc++.1.dylib and libSystem.B.dylib.）
  - `linux-x86_64`：`mednafen_ngp_libretro.so`（版本 `v1.29.0.0 a50d5ac`，Fri, 01 Jan 2027 10:57:08 GMT 官包；ELF64 x86-64 stripped, non-executable GNU_STACK; links only libstdc++, libm, libgcc_s, libc.）
  - `windows-x86_64`：`mednafen_ngp_libretro.dll`（版本 `v1.29.0.0 a50d5ac`，Fri, 01 Jan 2027 10:56:26 GMT 官包；PE32+ x86-64 DLL; imports only KERNEL32.dll, msvcrt.dll.）
  - `android-aarch64`：`mednafen_ngp_libretro_android.so`（版本 `v1.29.0.0 a50d5ac`，Fri, 01 Jan 2027 10:58:06 GMT 官包；ELF64 AArch64 stripped, 16 KB (0x4000) PT_LOAD alignment, non-executable GNU_STACK; links only libc, libm, libdl.）
  - `ios-aarch64`：`mednafen_ngp_libretro_ios.dylib`（版本 `v1.29.0.0 a50d5ac`，Fri, 01 Jan 2027 09:56:28 GMT 官包；Mach-O 64-bit arm64, LC_VERSION_MIN_IPHONEOS 8.0 / sdk 18.0; links only libc++.1.dylib and libSystem.B.dylib. GPL-2.0-or-later community/sideload only.）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 1 组 1 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、玩家向说明与候选标签。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-2.0-or-later 许可全文。
- 与内置 ares 相比，Beetle NeoPop 体积轻巧、开销极低，且与 RetroAchievements Neo Geo Pocket / Color 成就内存映射兼容性成熟。

> 当前为预编译社区卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 探测与 `retro_init`/`retro_deinit` 校验，其余目标仅通过静态架构与卡带完整性校验。
