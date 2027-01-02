## v5.3.1-prebuilt.1

- 首次封装 PUAE 官方 Libretro 预编译核心，覆盖五个原生目标：
  - `macos-aarch64`：`puae_libretro.dylib`（自报版本 `5.3.1 5f08f5b`，Thu, 31 Dec 2026 07:22:04 GMT 官包；仅链接系统 `libSystem.B.dylib`，保留可选 CAPSImg `_dlopen` 接口，无 JIT/RWX）
  - `linux-x86_64`：`puae_libretro.so`（自报版本 `5.3.1 5f08f5b`，Thu, 31 Dec 2026 07:37:26 GMT 官包；仅依赖 `libpthread`/`libc`，`GLIBC_2.14` 上限，`GNU_RELRO` 与非可执行栈，含可选 `dlopen`）
  - `windows-x86_64`：`puae_libretro.dll`（自报版本 `5.3.1 5f08f5b`，Thu, 31 Dec 2026 07:33:14 GMT 官包；仅依赖 `KERNEL32.dll`/`msvcrt.dll`，含可选 `LoadLibraryA` 与 `VirtualProtect`，25 个导出符号）
  - `android-aarch64`：`puae_libretro_android.so`（自报版本 `5.3.1 5f08f5b`，Thu, 31 Dec 2026 07:41:42 GMT 官包；16 KB ELF 页对齐、`BIND_NOW`/`GNU_RELRO`/非可执行栈，依赖系统 `libz`/`libc`/`libm`/`libdl`）
  - `ios-aarch64`：`puae_libretro_ios.dylib`（自报版本 `5.3.1 5f08f5b`，Thu, 31 Dec 2026 07:23:14 GMT 官包；仅链接系统 `libSystem.B.dylib`，零 `mprotect`/`pthread_jit`）
- 在 `retro_set_environment` 阶段从实机 `macos-aarch64` 动态库提取 111 项原始选项，整理为 6 组 74 项玩家向设置并补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语文案；按规范显式排除 37 项（4 项菜单可见性开关、3 项上游默认值不在候选列表中的选项、30 项 RetroArch 专用 `RETROK_*` 键码下拉表）。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游 GPL-2.0-only 许可全文。

> 当前为预发布预编译卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 与选项探测，其余目标仅通过静态架构、依赖审计与卡带完整性校验。
