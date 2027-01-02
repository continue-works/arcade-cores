# 此版调整

## 0.8.2-prebuilt.1

- 首次引入基于 Libretro Buildbot 官方预编译快照封装的 **EasyRPG** 核心卡带，覆盖 macOS ARM64、Linux x86_64、Windows x86_64、Android ARM64 与 iOS ARM64 五个目标平台。
- 各平台随包上游自报版本：
  - `macos-aarch64`：`0.8.2-git+6@53418cc`（2027-01-02）
  - `linux-x86_64`：`0.8.2-git+6@53418cc`（2027-01-01）
  - `windows-x86_64`：`0.8.2`（2026-12-23）
  - `android-aarch64`：`0.8.2-git+6@53418cc-dirty`（2027-01-02，16 KB `PT_LOAD` 页对齐）
  - `ios-aarch64`：`0.8.2-git+6@53418cc`（2027-01-01）
- 提取并整理核心唯一公开选项 `easyrpg_debug_mode`（调试模式与穿墙）的中英双语设置描述。
- 已在 macOS ARM64 上使用 `EasyRPG/TestGame` 完成 Dash 实跑与确定性帧哈希验证；其余非 macOS 目标已完成二进制依赖与格式审计及打包验包，实机运行待对应平台验收。
- 已知限制：核心不支持即时存档与倒带；当前 Dash 尚未启用 `RETRO_ENVIRONMENT_SET_AUDIO_CALLBACK` 音频回调且对内容目录采用只读 VFS，直接启动 `.zip`/`.easyrpg` 压缩包可能因无法在同级创建 `.save` 目录而退出，请优先启动解压目录中的 `RPG_RT.ldb`。
