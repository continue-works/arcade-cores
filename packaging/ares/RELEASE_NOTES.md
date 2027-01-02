## v148.0.0-continue.1

- 首次以统一多机种 Core 卡带形式封装 `ares`（上游 `v148` / 提交 `6925524f48444ff7bb637d6c4ce92a09e349de05`），完整采用宽松开源许可栈（ISC / BSD / MIT / 公有领域，零 GPL、零非商业条款、零厂商原机固件），覆盖 24 个经典 8/16 位主机与掌机平台。
- 提供五个原生目标构建：
  - `macos-aarch64`：`cores/ares/targets/macos-aarch64/ares.dylib`（AppleClang 21 / macOS 11+，精简导出 25 个标准 Libretro C ABI 符号）
  - `linux-x86_64`：`cores/ares/targets/linux-x86_64/ares.so`（Zig 0.16 / Clang 21.1，`x86_64-linux-gnu.2.28`，静态链接 C++ 运行时，最高依赖 `GLIBC_2.25`，仅依赖标准系统 glibc/POSIX 库，精简导出 25 个符号）
  - `windows-x86_64`：`cores/ares/targets/windows-x86_64/ares.dll`（Zig 0.16 / Clang 21.1，`x86_64-windows-gnu`，静态链接 C++/unwind/runtime，仅依赖标准 Windows 系统库与 UCRT，支持 ASLR/DEP，精简导出 25 个符号）
  - `android-aarch64`：`cores/ares/targets/android-aarch64/ares.so`（Android NDK r29 API 26、`c++_static`、16 KB ELF 页对齐、ARMv8.5 BTI/PAC 属性标记）
  - `ios-aarch64`：`cores/ares/targets/ios-aarch64/ares.dylib`（Xcode iOS 15.0+ arm64、`ARES_DISABLE_JIT=ON` 纯解释器无 RWX、`@rpath/ares.dylib`，零 `mprotect`/`pthread_jit`/`sljit`/`dlopen`/`fork`/`exec` 或私有 API，精简导出 25 个符号）
- 生产加固与画质改进：
  - 采用标准 `.S` 汇编实现 ARM64 与 x86_64（System V + Win64 TEB/XMM6-15）`libco` 协程切换（符合 W^X、DEP/NX 与 BTI/PAC 安全要求），内置 iOS / W^X 安全的 SH-2 解释器编译开关（`ARES_DISABLE_JIT`）。
  - 启用同步视频输出模式（`ares::Video::Threaded = false`），消除后台视频线程同步延迟与额外开销；补齐 Android `getpwuid` 空指针保护并消除 64 MiB 静态 RWX BSS 占用。
  - 新增 Mega Drive 整数水平抽取快路径：标准 H40 / H32 帧直接输出清晰原生 `320×224` 或 `256×224`，混用分辨率帧自动保留全宽 `1280` 输出。
  - 内置开源 MIT 许可 SameBoy `v1.0.5` Game Boy / Game Boy Color 引导程序、独立净室 ISC 许可 64 字节 SNES SPC700 音频引导程序，以及 `Database/Super Famicom Boards.bml`（同时内置独立回退表）。
- 从实机 `macos-aarch64` 动态库提取核心选项并整理 3 组 5 项设置，补齐 `en`、`zh-CN`、`zh-TW`、`ja` 四语标题、说明与候选标签；随包附带 Continue 原创 16:10 封面、1:1 图标与卡带贴纸。

> 当前为本地预发布卡带，未附带远端 Ed25519 签名；安装前请核对 SHA-256 摘要。仅 `macos-aarch64` 已完成本机 ABI 探测与 NES / Mega Drive（`320×224`）/ Game Boy Color / SNES 实机 60 帧加载、视频、音频及即时存档确定性验证；`linux-x86_64`、`windows-x86_64`、`android-aarch64` 与 `ios-aarch64` 已通过静态二进制架构、安全属性、依赖、符号导出与卡带完整性校验，真机游戏实跑待对应原生宿主回归。
