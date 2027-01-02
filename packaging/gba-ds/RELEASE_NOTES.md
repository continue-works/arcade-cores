# 此版调整

## 2.0.0-native.1

- 升级上游核心至 GBA DS v2.0（`e64c0f38`），新增 macOS ARM64 与 iOS 18+ ARM64 原生桥接版本。
- 启用实时双屏（`tallLive`）、副屏页面切换（`toggle`，手柄 X 键）、单屏上下/左右排版以及 OLED 纯黑待机背景选项。
- 补齐 715 份官方 GBA ROM 校验索引，并与 Continue Arcade 原生双屏管线和电池存档格式打通。
- iOS 18+ ARM64 构建已完成静态二进制审计（零 JIT、零 RWX 段、零私有 API），真机签名嵌入回归待补；Android ARM64 暂保留既有 `1.9.2-pocket.3` 版本。
