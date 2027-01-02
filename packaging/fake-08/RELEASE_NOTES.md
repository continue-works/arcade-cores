## v0.0.2-continue.1

- 首次由 Continue 从 `jtothebell/fake-08` 固定源码（提交 `814991a2571ad3970e386cef48f3b148aa1c27b9`，子模块 `libs/z8lua` 提交 `e6928578d46b61fd5ea30cfcf547e855a30a0553`，核心自报版本 `0.0.2.20a`）统一编译五个原生目标：
  - `macos-aarch64`：`fake-08.dylib`（Apple Clang 21.0.0，macOS 13.0+ arm64，仅依赖 `libSystem` / `libc++`）
  - `ios-aarch64`：`fake-08.dylib`（Apple Clang 21.0.0 + iPhoneOS 27.3 SDK，iOS 15.0+ arm64，仅依赖 `libSystem` / `libc++`；编译 `loslib.c` 时以无 shell 兼容桩替代 iOS 不可用的 `system()`）
  - `android-aarch64`：`fake-08.so`（Android NDK r29 Clang 21.0.0，API 24+ arm64-v8a，16 KB 页对齐，静态链接 `libc++`）
  - `linux-x86_64`：`fake-08.so`（Zig 0.16.0 `x86_64-linux-gnu.2.28`）
  - `windows-x86_64`：`fake-08.dll`（Zig 0.16.0 `x86_64-windows-gnu`，静态运行时，零非系统 DLL 依赖）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 1 组 5 项设置（内部画面倍率与四边裁切），补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、说明与候选标签。
- 在 `macos-aarch64` 上通过 60 帧 `.p8` 自制卡带渲染、22050 Hz 音频输出及即时存档往返校验；随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游完整 `LICENSE.MD` 与第三方组件署名。

> 当前为预发布卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。非 macOS 目标暂未执行实机游戏运行回归测试。
