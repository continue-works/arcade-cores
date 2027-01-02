## v1.2.25-prebuilt.1

- 首次封装官方 Libretro Buildbot 预编译 **TIC-80** 核心，覆盖 4 个目标平台（上游提交均为 `ae1195a` / `ae1195a9d0fbda243bf0ebd861d6876d072a979e`）：
  - `macos-aarch64`：`tic80_libretro.dylib`，自报版本 `1.2.25-dev (ae1195a)`（Mach-O arm64，macOS 11.0+，仅依赖 `libc++` 与 `libSystem`）
  - `linux-x86_64`：`tic80_libretro.so`，自报版本 `1.2.50-dev (ae1195a)`（ELF64 x86-64，非可执行栈，仅依赖标准系统库）
  - `windows-x86_64`：`tic80_libretro.dll`，自报版本 `1.2.50-dev (ae1195a)`（PE32+ x86-64，仅导入 `KERNEL32.dll` 与 `msvcrt.dll`，无额外 MSVC 运行库依赖）
  - `android-aarch64`：`tic80_libretro_android.so`，自报版本 `1.2.50-dev (ae1195a)`（ELF64 AArch64，全部 `PT_LOAD` 段满足 16 KB / `0x4000` 页对齐，仅依赖 `libm`、`libdl`、`libc`）
  - 注：四端源码提交一致，macOS 与其余三端修订号差异（`1.2.25-dev` vs `1.2.50-dev`）源于 Buildbot 浅克隆 `git rev-list --count` 深度不同。
- **未提供 `ios-arm64` 目标**：上游 Libretro Buildbot 当前未发布 TIC-80 的 iOS 预编译包（`tic80_libretro_ios.dylib.zip` 与 `tic80_libretro.dylib.zip` 均返回 HTTP 404），本版不伪造或强行拼装 iOS 包。
- 从实机 `macos-aarch64` 动态库提取并整理 2 组 7 项核心设置（屏幕边框裁切、指针设备、指针速度、软件光标、光标色号、自动隐藏延迟、摇杆死区），补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、说明与选项标签，并修正上游 `tic80_analog_deadzone` 值 `"27"` 显示为 `"37%"` 的标签笔误（底层仍原样传递 `"27"`）。
- 在 `macos-aarch64` 上通过 Continue Dash 实机验收：使用原创 Lua 测试卡带及上游官方 MIT 示例（`bunny.tic`、`cart.tic`）完成 90 帧 `256×144` / `240×136` 渲染、44.1 kHz PSG 音频输出、核心选项 `tic80_crop_border=enabled` 与跨会话 1 KB `pmem` SRAM 持久化验证；实测上游 `retro_serialize` 仅保存 1 KB `pmem` 而非虚拟机状态，因此能力清单如实声明 `save_states = "none"` 与 `rewind = false`。

> 当前为预发布卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。Linux、Windows 与 Android 目标已完成二进制卫生审计与 `continue-cart verify-core` 校验，目标原生实机游戏回归测试待后续按需补测。
