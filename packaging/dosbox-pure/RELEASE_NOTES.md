## v1.0.0-prebuilt.1

- 首次封装 DOSBox-Pure 官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`dosbox_pure_libretro.dylib`（自报版本 `1.0-preview8`，Thu, 31 Dec 2026 07:56:36 GMT 官包；纯系统库 `libSystem`/`libc++`，25 个标准 Libretro 导出符号，无 JIT/RWX）
  - `linux-x86_64`：`dosbox_pure_libretro.so`（自报版本 `1.0-preview8`，Thu, 31 Dec 2026 08:07:28 GMT 官包；`GLIBC_2.17` 上限，`GNU_RELRO` 与非可执行栈，含 `mprotect` 动态重编译支持，25 个导出符号）
  - `windows-x86_64`：`dosbox_pure_libretro.dll`（自报版本 `1.0-preview8`，Thu, 31 Dec 2026 08:05:54 GMT 官包；仅依赖 `KERNEL32.dll`/`msvcrt.dll`，含 `VirtualAlloc`/`VirtualProtect` 动态重编译支持，25 个导出符号）
  - `android-aarch64`：`dosbox_pure_libretro_android.so`（自报版本 `1.0-preview8`，Thu, 31 Dec 2026 08:09:24 GMT 官包；16 KB ELF 页对齐、`BIND_NOW`/`GNU_RELRO`/非可执行栈，含 `mprotect` 动态重编译支持，25 个导出符号）
  - `ios-aarch64`：`dosbox_pure_libretro_ios.dylib`（自报版本 `1.0-preview8`，Thu, 31 Dec 2026 07:57:14 GMT 官包；纯系统库 `libSystem`/`libc++`，零 `mprotect`/`pthread_jit` 纯解释器构建，25 个导出符号）
- 在 `retro_init` 阶段从实机 `macos-aarch64` 动态库提取全部 54 项核心选项，整理为 6 组（通用、性能、系统、视频、音频、输入），补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、说明与候选标签，零排除项。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-2.0-or-later 许可全文。

> 当前为预发布预编译卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 与选项探测，其余目标仅通过静态架构、依赖审计与卡带完整性校验。
