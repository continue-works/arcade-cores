# 来源与署名

## 核心与上游项目

- **作者**：DOSBox Team、Bernhard Schelling（Psyraven）及 DOSBox-Pure 贡献者
- **封装方**：Continue
- **活跃项目主页（迁移后）**：https://codeberg.org/schelling/dosbox-pure
- **GitHub 归档仓库**：https://github.com/schellingb/dosbox-pure
- **固定 GitHub 参考提交**：https://github.com/schellingb/dosbox-pure/tree/99ddb85158f96c7b769b54ef4230beb2e59a4d67
- **对应上游版本标签**：`1.0-preview8`（Codeberg `519226d15dea`）
- **许可证**：GPL-2.0-or-later（完整许可文本见随包 `LICENSE.txt` / `LICENSE`，取自上游 `LICENSE`）

## 官方预编译二进制来源（Libretro Buildbot）

各平台直接采用 Libretro Buildbot 官方发布的预编译快照，未重新编译或修改上游二进制：

- **macos-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/dosbox_pure_libretro.dylib.zip
  - Last-Modified：Thu, 31 Dec 2026 07:56:36 GMT
  - Archive SHA-256：`c02c30f3b75afa238f89b46009218ff6e274d0337bf6b4c010fee3b37c419c24`
  - Binary SHA-256：`8bbbbd18c6d13dcbff13e82816c6b0eac23058137f5ff7985a09c6af7afacc8a`
- **linux-x86_64**
  - URL：https://buildbot.libretro.com/nightly/linux/x86_64/latest/dosbox_pure_libretro.so.zip
  - Last-Modified：Thu, 31 Dec 2026 08:07:28 GMT
  - Archive SHA-256：`140372f15e2cd62962fbe6fc3a2a8c6b90fddc767f60a74abbaea1825c29a620`
  - Binary SHA-256：`37e7f282e3d99f3a7536fed1ede483dd3538ed90476c9cbe127f01bab3930955`
- **windows-x86_64**
  - URL：https://buildbot.libretro.com/nightly/windows/x86_64/latest/dosbox_pure_libretro.dll.zip
  - Last-Modified：Thu, 31 Dec 2026 08:05:54 GMT
  - Archive SHA-256：`c463240301c318850633e5ce6bb960164dababcd4908467b66369e03d87044f4`
  - Binary SHA-256：`bf52d4a043540e6ffc6aa837f8ff53031ff6cfc425c5e4b8c06c25bc661feabe`
- **android-aarch64**
  - URL：https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/dosbox_pure_libretro_android.so.zip
  - Last-Modified：Thu, 31 Dec 2026 08:09:24 GMT
  - Archive SHA-256：`9dfdc21118139583a43d9d1081d635644209947a8fd9a566afeffc60e267a0bb`
  - Binary SHA-256：`0f34ce6152fce1dc6cf90492a1f20da7371f59d0a51c652e92d9d47d2f297aaf`
- **ios-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/dosbox_pure_libretro_ios.dylib.zip
  - Last-Modified：Thu, 31 Dec 2026 07:57:14 GMT
  - Archive SHA-256：`9ce2ca6ba2d3ee5f1eb2627ab1183148e9e8299f3e45107b9f8cfb488990a162`
  - Binary SHA-256：`ee17e5742a791519d7775ee8add1d0661440797209d6f86546c206f0fb82543c`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
