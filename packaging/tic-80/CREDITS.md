# 来源与署名

## 核心与上游项目

- **上游项目**：TIC-80 Fantasy Computer
- **原作者与维护者**：Vadim Grigoruk（Nesbox）及 TIC-80 / Libretro 贡献者
- **项目主页**：https://tic80.com
- **上游源码仓库**：https://github.com/nesbox/TIC-80（Libretro 镜像：https://github.com/libretro/TIC-80）
- **预编译对应提交**：`ae1195a9d0fbda243bf0ebd861d6876d072a979e`（提交时间 `2026-02-21T10:50:35Z`）
- **许可证**：MIT（上游完整 `LICENSE` 文本原样收录于随包 `LICENSE.txt` 与 `LICENSE`）

## 官方预编译快照来源（Libretro Buildbot）

本卡带各平台均直接使用 Libretro Buildbot 官方预编译二进制，未对上游二进制进行修改或重新编译：

- **macos-aarch64** (`tic80_libretro.dylib`)
  - URL：`https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/tic80_libretro.dylib.zip`
  - Last-Modified：`Sat, 02 Jan 2027 07:45:10 GMT`
  - 压缩包 SHA-256：`302317974026206987f24d887086a29b6fdb10d6171645a55e418f08d2203237`
  - 二进制 SHA-256：`852a098b6f7e50bd7e11afc64cb39d502bbab7ab6dc879b0e44a50cfcbc1ba5e`
- **linux-x86_64** (`tic80_libretro.so`)
  - URL：`https://buildbot.libretro.com/nightly/linux/x86_64/latest/tic80_libretro.so.zip`
  - Last-Modified：`Fri, 01 Jan 2027 07:57:04 GMT`
  - 压缩包 SHA-256：`1c49c4448d2e7b9cbef0f94a9a046fd7578bd0e0ef2349e5613e602c0fc52bea`
  - 二进制 SHA-256：`42c4a3b0450f3727a27fa180ec226aa00f05783ce3e2b4d6c40cf8ce44e78366`
- **windows-x86_64** (`tic80_libretro.dll`)
  - URL：`https://buildbot.libretro.com/nightly/windows/x86_64/latest/tic80_libretro.dll.zip`
  - Last-Modified：`Sat, 02 Jan 2027 08:00:58 GMT`
  - 压缩包 SHA-256：`8b793b584744c3d29c2afbe376f699b54219d520baceed016f0f170629ef4471`
  - 二进制 SHA-256：`19cd234719bb0ec0244700a64d4604f1ae9849481c6e968009e122b1e7c3d32b`
- **android-aarch64** (`tic80_libretro_android.so`)
  - URL：`https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/tic80_libretro_android.so.zip`
  - Last-Modified：`Sat, 02 Jan 2027 08:08:22 GMT`
  - 压缩包 SHA-256：`44b164502b6c5babd07014f6a2d8c8d31a945d199c80c3854dca92cdc8ba5a71`
  - 二进制 SHA-256：`0437cd9d05897999804d26f9f0f047f61c2a093ffe8458524c104bea6c0e8edb`

## Continue 封装与展示媒体

- Continue 负责卡带封装、多语言核心设置整理与实机运行验证。
- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标或照片；两张运行截图（`media/screenshots/runtime-lua.png`、`media/screenshots/runtime-cropped.png`）为 Continue 原创验证 `.tic` 卡带在 `tic80_libretro.dylib` 实机渲染的原始像素整数倍放大画面。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
