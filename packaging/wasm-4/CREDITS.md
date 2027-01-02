# 来源与署名

## 核心与上游项目

- **作者**：Bruno Garcia 及 WASM-4 贡献者
- **封装与发行方**：Continue
- **项目主页**：https://wasm4.org
- **上游源码仓库**：https://github.com/aduros/wasm4
- **Libretro 镜像与预编译构建源**：https://git.libretro.com/libretro/wasm4 、https://buildbot.libretro.com/
- **核对参考提交**：`912008e790966f6302c95e352f465b602c5c6fd5`（2026-12-26，基于 `v2.7.1` 之后提交）
- **许可证**：ISC（上游完整 `LICENSE.txt` 原样收录于随包 `LICENSE.txt` 与 `LICENSE`）

> **非官方封装声明**：本卡带由 Continue 封装自 Libretro Buildbot 官方预编译二进制，未修改或重新编译上游二进制；不暗示 Bruno Garcia 或 WASM-4 项目对本卡带提供官方背书。

## 内置第三方组件

根据上游 `aduros/wasm4` 构建配置与二进制审查，Libretro 原生运行时内嵌以下开源组件：

- **wasm3**（WebAssembly 解释器）：MIT 许可（https://github.com/wasm3/wasm3）
- **libretro.h**（Libretro API 头文件）：MIT 许可（https://github.com/libretro/libretro-common）

## 预编译二进制摘要（各平台目标）

五个目标平台均直接使用 Libretro Buildbot 官方预编译快照，各平台二进制 SHA-256 如下：

- **macos-aarch64**（`wasm4_libretro.dylib` → `wasm-4.dylib`，自报版本 `v1`）：`656d15d15932bde973b0bd3d30cc857f24a1bca57e125b6cb5e63abb1363e945`
- **linux-x86_64**（`wasm4_libretro.so` → `wasm-4.so`，自报版本 `v1`）：`ef3cdae5871ce9d4b8cb5b75a1fa73f6945705d8151a9edcec51055c178bdc33`
- **windows-x86_64**（`wasm4_libretro.dll` → `wasm-4.dll`，自报版本 `v1 912008e`）：`7e495f2ce0eb2e78521cf387914b675eb9f511473f643146f2dc9a13b811a9c1`
- **android-aarch64**（`wasm4_libretro_android.so` → `wasm-4.so`，自报版本 `v1 912008e`）：`68c420c22e18c31ea0a939db763a6f898f1f225faa78e50dafe3ab67e8d5c598`
- **ios-aarch64**（`wasm4_libretro.dylib` → `wasm-4.dylib`，自报版本 `v1 912008e`）：`b5591a62da8ea447d29ba43e56d589591c6da21e13fb6da73df2a0bfe5609af3`

## 封面、图标、贴纸与实机截图

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或照片。
- 实机截图（`media/screenshots/dash-demo.png`）由 Continue 原创最小测试卡带 `continue_demo.wasm` 在 macOS ARM64 Dash 管线实机渲染捕获并按 4× 最近邻无损放大生成。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
