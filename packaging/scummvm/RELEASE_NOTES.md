# 此版调整

## 2026.4.1-prebuilt.1

- 首次封装 ScummVM 官方 Libretro Buildbot 预编译核心（上游提交 `9ca99835452ed8a1c2ef22d6e30a4795e5417877`，版本 `2026.4.1git`），覆盖五个原生目标：
  - `macos-aarch64`：`scummvm_libretro.dylib`（核心自报 `9ca998354-2026.4.1git`，Buildbot Last-Modified `Sat, 02 Jan 2027 09:55:36 GMT`，展开 129.3 MiB）
  - `linux-x86_64`：`scummvm_libretro.so`（核心自报 `9ca9983-2026.4.1git`，Buildbot Last-Modified `Fri, 01 Jan 2027 12:43:26 GMT`，展开 148.3 MiB）
  - `windows-x86_64`：`scummvm_libretro.dll`（核心自报 `9ca99835-2026.4.1git`，Buildbot Last-Modified `Fri, 01 Jan 2027 12:09:04 GMT`，展开 145.1 MiB）
  - `android-aarch64`：`scummvm_libretro_android.so`（核心自报 `9ca99835-2026.4.1git`，Buildbot Last-Modified `Fri, 01 Jan 2027 12:59:14 GMT`，展开 107.1 MiB）
  - `ios-aarch64`：`scummvm_libretro_ios.dylib`（核心自报 `9ca99835-2026.4.1git`，Buildbot Last-Modified `Fri, 01 Jan 2027 11:23:08 GMT`，展开 147.5 MiB）
- 从实机 `macos-aarch64` 动态库通过 `SET_CORE_OPTIONS_V2_INTL` 提取全部 5 组 37 项真实核心选项，编写中英双语（`en` + `zh-CN`）`cores/scummvm/settings.json`，涵盖启动器画面、光标/触控/鼠标灵敏度、帧率与音频采样率、文件浏览模式及 24 项手柄按键映射。
- 在 `macos-aarch64` 上通过 Continue Arcade Dash 实机验收：
  - *Sołtys*（CGE 引擎，无 `scummvm/extra` 空系统目录）：成功加载并渲染 320×200 非黑帧与 48 kHz 立体声音频，核心选项覆写与清理均零报错。
  - *Beneath a Steel Sky*（Sky 引擎）：确认缺少 `scummvm/extra/sky.cpt` 时引擎退出，放入 `scummvm/extra/sky.cpt` 后正常加载并连续渲染 180 帧。
- 随包提供 Continue 原创几何封面、图标、680×317 卡带贴纸、完整 GPL-3.0-or-later 许可文本（`LICENSE.txt` / `LICENSE`）、独立署名（`CREDITS.md`）与来源清单（`SOURCE.md`）。

> 已知限制与说明：当前为预发布卡带，未附带远端 Ed25519 签名，安装前请核对 SHA-256 摘要；本核心仅提供软件渲染且不支持 Libretro 即时存档与倒带；非 macOS 目标已完成二进制结构/依赖体检与 Cart 校验，暂未执行目标端实机运行回归；iOS 目标采用 `GPL-3.0-or-later` 许可，仅适用于社区/侧载分发。
