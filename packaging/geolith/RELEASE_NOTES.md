## v0.5.1-prebuilt.1

- 封装 Geolith 核心，覆盖五个原生目标：
  - `macos-aarch64`：`geolith_libretro.dylib`（自报版本 `0.5.1`，2026-12-31 官方 Libretro 预编译包）
  - `linux-x86_64`：`geolith_libretro.so`（自报版本 `0.5.1`，2026-12-31 官方 Libretro 预编译包）
  - `windows-x86_64`：`geolith_libretro.dll`（自报版本 `0.5.1`，2026-12-31 官方 Libretro 预编译包）
  - `android-aarch64`：`geolith_libretro_android.so`（自报版本 `0.5.1`，2026-12-31 官方 Libretro 预编译包）
  - `ios-aarch64`：`geolith.dylib`（自报版本 `0.5.1`，由 Continue 从上游 `libretro/geolith-libretro@b165a0d` 使用 Xcode 27.3 / `iPhoneOS27.3.sdk` 源码构建，`LC_BUILD_VERSION` `platform=IOS(2)` `minos=18.0` `sdk=27.3`，`@rpath/geolith.dylib`，零 RWX、仅链接 `libz.1.dylib`/`libSystem.B.dylib`、25 个标准 `_retro_*` 导出、零受限 API，binary SHA-256 `13860c568ca6b21f709dd4e3c56bdc719be31b7ec5c3b7cd72d64936510c7fee`）
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 3 组 21 项设置（覆盖 AES/MVS/CD 机种、地区、记忆卡、画面与 CD 读盘加速），补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、说明与候选标签；全部 5 个目标均核对包含全部 21 个选项键。
- 随包提供 Continue 原创 16:10 封面、1:1 图标与卡带贴纸，以及上游宽松许可文本与完整组件署名。

> 当前为预发布卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 完成本机 ABI 与核心选项探测；`ios-aarch64` 已通过完整 iOS 18 Mach-O / 依赖 / 符号与选项键静态审计，其余目标通过静态架构、依赖与卡带完整性校验。
