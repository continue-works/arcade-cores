# 来源与署名

## 核心与上游项目

- **作者**：Michael Pavone 及 BlastEm / Libretro 贡献者
- **封装方**：Continue
- **项目主页**：https://www.retrodev.com/blastem/
- **上游仓库**：https://github.com/libretro/blastem
- **固定源码参考**：https://github.com/libretro/blastem/tree/efdf9c9018ad8cba7700cd19b9b706da12aa9f0a
- **许可证**：GPL-3.0-or-later（完整许可文本见随包 `LICENSE.txt` / `LICENSE`，取自上游 `COPYING`）

## 官方预编译二进制来源（Libretro Buildbot）

各平台直接采用 Libretro Buildbot 官方发布的预编译快照，未重新编译或修改上游二进制：

- **macos-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/blastem_libretro.dylib.zip
  - Archive SHA-256：`34e59f67947ccca7b7a7e863e1921d2ee78e3905f920288a893d9b5ab868e966`
  - Binary SHA-256：`116642a82363b652ae9228744dd13d036b5984a8efe5c2aa54498995aa4d48d9`
- **linux-x86_64**
  - URL：https://buildbot.libretro.com/nightly/linux/x86_64/latest/blastem_libretro.so.zip
  - Archive SHA-256：`80d91517bee7591f2d549839eec613b7fcc51a6790dbe2b67accd31a7543451a`
  - Binary SHA-256：`a6a75e521d021cbd68e4abcfef49afeafe44dcceb0b848f5695a9f890e88eb8d`
- **windows-x86_64**
  - URL：https://buildbot.libretro.com/nightly/windows/x86_64/latest/blastem_libretro.dll.zip
  - Archive SHA-256：`dced2e95581e8d1e41f171189d26bbc9c277b58f004019bcb927ac6bb0ad5a17`
  - Binary SHA-256：`6385b1e4c5d3f6c1d52abae1cf95c3853075fe94fc1e2e537ef053b8c06f1ee9`
- **android-aarch64**
  - URL：https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/blastem_libretro_android.so.zip
  - Archive SHA-256：`8aac8f543fe4dd554839289ac6be8b018d436419bcb9b526a3a5cffbe64066fd`
  - Binary SHA-256：`777a53db87fc5c6fa634e45edb95ad8473fcc692cdb7f89757f3208a564ecea1`
- **ios-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/blastem_libretro_ios.dylib.zip
  - Archive SHA-256：`e7beb303b2b1ba4cb06cc162a1afef1208528654d604fdd620f52ff94aed4880`
  - Binary SHA-256：`69aefd06fbb3776e455a7cf0da3141120653f080f62d5884d54f7e35e29e7498`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
