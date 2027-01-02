## v2612.0.158-prebuilt.1

- 首次作为 Continue 社区核心封装 Dolphin（`dolphin`）官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`dolphin_libretro.dylib`（版本 `2612.0.158+5340d34335`，Fri, 01 Jan 2027 13:51:42 GMT 官包；Mach-O 64-bit arm64, LC_BUILD_VERSION platform=MACOS(1) minos=11.0 sdk=15.0; Apple system frameworks/libs only (CoreServices, IOBluetooth, Foundation, AppKit, IOKit, Security, libc++, libSystem).）
  - `linux-x86_64`：`dolphin_libretro.so`（版本 `2612-158 (5340d34335)`，Fri, 01 Jan 2027 13:48:46 GMT 官包；ELF64 x86-64 stripped, non-executable GNU_STACK; dynamically links standard system libraries (libX11, libXi, libEGL, libudev, libusb-1.0, liblzma, libstdc++, libm, libc).）
  - `windows-x86_64`：`dolphin_libretro.dll`（版本 `2612-158 (5340d34335)`，Fri, 01 Jan 2027 13:50:56 GMT 官包；PE32+ x86-64 DLL; imports Windows OS DLLs and msvcrt.dll only, no MSVC redistributable DLLs.）
  - `android-aarch64`：`dolphin_libretro_android.so`（版本 `2612.0.158+5340d34335`，Fri, 01 Jan 2027 13:50:56 GMT 官包；ELF64 AArch64 stripped, 16 KB (0x4000) PT_LOAD alignment, non-executable GNU_STACK; Android NDK system libs only (libOpenSLES, libEGL, libandroid, liblog, libdl, libm, libc).）
  - `ios-aarch64`：`dolphin_libretro.dylib`（版本 `2612.0.158+5340d34335`，Fri, 01 Jan 2027 13:53:32 GMT 官包；Mach-O 64-bit arm64, LC_BUILD_VERSION platform=IOS(2) minos=14.0 sdk=18.0 (verified genuine iOS arm64 despite upstream filename without _ios suffix); iOS system frameworks/libs only. GPL-2.0-or-later community/sideload only.）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 10 组 115 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、玩家向说明与候选标签。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-2.0-or-later 许可全文。
- 运行游戏需在宿主系统目录准备 Dolphin 的 `dolphin-emu/Sys/` 文件夹（不含于本卡带内）。Linux / Windows / Android 构建不含 Apple 平台专用的 `dolphin_no_mipmapping` 选项，其余 114 项选项一致。

> 当前为预编译社区卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 探测与 `retro_init`/`retro_deinit` 校验，其余目标仅通过静态架构与卡带完整性校验。
