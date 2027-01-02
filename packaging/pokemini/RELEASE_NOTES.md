## v0.60.0-prebuilt.1

- 首次作为 Continue 社区核心封装 PokeMini（`pokemini`）官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`pokemini_libretro.dylib`（版本 `v0.60`，Fri, 01 Jan 2027 09:44:04 GMT 官包；Mach-O 64-bit arm64, LC_BUILD_VERSION platform=MACOS(1) minos=11.0 sdk=15.0; links only /usr/lib/libSystem.B.dylib.）
  - `linux-x86_64`：`pokemini_libretro.so`（版本 `v0.60`，Fri, 01 Jan 2027 10:13:58 GMT 官包；ELF64 x86-64 stripped, non-executable GNU_STACK; links only libc.so.6.）
  - `windows-x86_64`：`pokemini_libretro.dll`（版本 `v0.60`，Fri, 01 Jan 2027 10:13:06 GMT 官包；PE32+ x86-64 DLL; imports only KERNEL32.dll, msvcrt.dll.）
  - `android-aarch64`：`pokemini_libretro_android.so`（版本 `v0.60`，Fri, 01 Jan 2027 10:15:02 GMT 官包；ELF64 AArch64 stripped, 16 KB (0x4000) PT_LOAD alignment, non-executable GNU_STACK; links only libc, libm, libdl.）
  - `ios-aarch64`：`pokemini_libretro_ios.dylib`（版本 `v0.60`，Fri, 01 Jan 2027 09:44:10 GMT 官包；Mach-O 64-bit arm64, LC_VERSION_MIN_IPHONEOS 8.0 / sdk 18.0; links only /usr/lib/libSystem.B.dylib. GPL-3.0-or-later community/sideload only.）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 3 组 13 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、玩家向说明与候选标签。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-3.0-or-later 许可全文。
- 核心内置开源 FreeBIOS，默认开箱即玩；如需原机 BIOS 可自行在系统目录放置 `bios.min`。

> 当前为预编译社区卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 探测与 `retro_init`/`retro_deinit` 校验，其余目标仅通过静态架构与卡带完整性校验。
