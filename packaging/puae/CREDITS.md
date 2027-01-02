# 来源与署名

## 核心与上游项目

- **作者**：Bernd Schmidt、Toni Wilen、UAE / E-UAE / PUAE 与 Libretro 贡献者
- **封装方**：Continue
- **项目主页与上游仓库**：https://github.com/libretro/libretro-uae
- **固定源码参考**：https://github.com/libretro/libretro-uae/tree/5f08f5b3f54f30417d88485f37a9bccb2cb2201c
- **许可证**：GPL-2.0-only（完整许可文本见随包 `LICENSE.txt` / `LICENSE`，取自上游 `COPYING`）

## 官方预编译二进制来源（Libretro Buildbot）

各平台直接采用 Libretro Buildbot 官方发布的预编译快照，未重新编译或修改上游二进制：

- **macos-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/puae_libretro.dylib.zip
  - Last-Modified：Thu, 31 Dec 2026 07:22:04 GMT
  - Archive SHA-256：`25f2e7f8eedb1c7f4d3650eecf05043f80e4934fb69b6dd86464cb5eac00753c`
  - Binary SHA-256：`abba2697890eca638d66cc44f2ae7bbf4bf02f61de8cd232969ddb3f174a0a51`
- **linux-x86_64**
  - URL：https://buildbot.libretro.com/nightly/linux/x86_64/latest/puae_libretro.so.zip
  - Last-Modified：Thu, 31 Dec 2026 07:37:26 GMT
  - Archive SHA-256：`69da6bae571c8402cb1556e92ecaae842c4291f897dac4f9811b94c2f7f2c2b1`
  - Binary SHA-256：`54fd01207ac4b4ddc7c8d5e431f42b20d686d064d9d8013c98e8a430b5eef494`
- **windows-x86_64**
  - URL：https://buildbot.libretro.com/nightly/windows/x86_64/latest/puae_libretro.dll.zip
  - Last-Modified：Thu, 31 Dec 2026 07:33:14 GMT
  - Archive SHA-256：`818a88365c8b6c1cd52019e4664854c61b6e97fa8d9afdc03bdfbba8291699f6`
  - Binary SHA-256：`34a078a3be5780869f90a7471ce9a9c5c08e14504e4e52c24c4a82279ea4aec5`
- **android-aarch64**
  - URL：https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/puae_libretro_android.so.zip
  - Last-Modified：Thu, 31 Dec 2026 07:41:42 GMT
  - Archive SHA-256：`2bd6bf4d22e99ece91f1db4b2ffe9a3710d21eec848a2d14fe7f4d890d63e39c`
  - Binary SHA-256：`bde9271b5758e0d0f343365fcef214e38e59bc6770485929c3f732dfa6fca758`
- **ios-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/puae_libretro_ios.dylib.zip
  - Last-Modified：Thu, 31 Dec 2026 07:23:14 GMT
  - Archive SHA-256：`346f7f46e0471b001147d248ab06d6077dbb248bb0e96828e7be53b40b8813a8`
  - Binary SHA-256：`a02e02c0799e69ea858bbc1645bce8c5dead5f751733ec5407a226f66c40e92b`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
