## v1.0.0-prebuilt.1

- 首次封装 WASM-4 Libretro 官方预编译核心（五个原生目标），各平台实际快照如下：
  - `macos-aarch64`：`wasm4_libretro.dylib`（Last-Modified `Sat, 02 Jan 2027 07:59:04 GMT`，自报版本 `v1`，Mach-O arm64，macOS 11.0+，仅链接 `libSystem.B.dylib`）
  - `linux-x86_64`：`wasm4_libretro.so`（Last-Modified `Fri, 01 Jan 2027 07:24:32 GMT`，自报版本 `v1`，ELF64 x86-64，不可执行栈，仅链接 `libc.so.6`）
  - `windows-x86_64`：`wasm4_libretro.dll`（Last-Modified `Sat, 02 Jan 2027 07:20:36 GMT`，自报版本 `v1 912008e`，PE32+ x86-64，仅导入 `KERNEL32.dll` 与 `msvcrt.dll`）
  - `android-aarch64`：`wasm4_libretro_android.so`（Last-Modified `Sat, 02 Jan 2027 07:23:14 GMT`，自报版本 `v1 912008e`，ELF64 AArch64，全部 `PT_LOAD` 段 16 KB 页对齐，不可执行栈，仅链接 `libm.so`、`libdl.so`、`libc.so`）
  - `ios-aarch64`：`wasm4_libretro.dylib`（Last-Modified `Fri, 01 Jan 2027 07:59:22 GMT`，自报版本 `v1 912008e`，Mach-O arm64 `LC_VERSION_MIN_IPHONEOS 8.0 / SDK 18.0`，仅链接 `libSystem.B.dylib`）
- 从实机 `macos-aarch64` 动态库提取并整理全部 3 项真实核心设置（像素格式、音频输出模式、触屏按住保持帧数），补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、选项标签与玩家说明。
- 在 `macos-aarch64` Dash 管线上完成原创测试卡带 `continue_demo.wasm` 与开源作品 `2048.wasm` 实测验证：160×160 四色软件渲染、44.1 kHz 立体声音频（`wasm4_audio_type = normal`）、1026 字节磁盘 SRAM 读写、66564 字节即时存档确定性回放与跨会话恢复均通过。
- 已知限制：上游核心默认 `wasm4_audio_type = callback`，但未检查宿主拒绝 `RETRO_ENVIRONMENT_SET_AUDIO_CALLBACK` 的返回值，因此在 Continue Arcade 中需将该选项改为「常规输出（推荐）」并重启游戏才能发声。

> 当前为预发布卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。非 macOS 目标暂未执行目标端实机游戏运行回归测试。
