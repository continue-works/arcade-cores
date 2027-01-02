# 来源与署名

## 核心与上游项目

- **作者**：Mednafen Team 及 Beetle Saturn / Libretro 贡献者
- **封装方**：Continue
- **项目主页**：https://docs.libretro.com/library/beetle_saturn/
- **上游仓库**：https://github.com/libretro/beetle-saturn-libretro
- **固定源码参考**：https://github.com/libretro/beetle-saturn-libretro/tree/863e8760cc0a5017419b693821b18b1279f52272
- **许可证**：GPL-2.0-or-later（完整许可文本见随包 `LICENSE.txt` / `LICENSE`，取自上游 `COPYING`）

## 官方预编译二进制来源（Libretro Buildbot）

各平台直接采用 Libretro Buildbot 官方发布的预编译快照，未重新编译或修改上游二进制：

- **macos-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/mednafen_saturn_libretro.dylib.zip
  - Archive SHA-256：`95f3f3af9e65744ae96e8030cb9b9d449b3d52c9b171d44e5aae74c64c3b1a0d`
  - Binary SHA-256：`d5832395d29a007f2bba6f978eacfd819cf9a16cbce88bbad72d41edd79d5ef7`
- **linux-x86_64**
  - URL：https://buildbot.libretro.com/nightly/linux/x86_64/latest/mednafen_saturn_libretro.so.zip
  - Archive SHA-256：`99b3e777c978e05949238c89b1a3f27c6635c3ccbcd003498b04d04b5e013bcb`
  - Binary SHA-256：`3b2dfd1544e1d02ac30c65e923081cdb38f9fc249aca9f1f698054ca3d1a69ef`
- **windows-x86_64**
  - URL：https://buildbot.libretro.com/nightly/windows/x86_64/latest/mednafen_saturn_libretro.dll.zip
  - Archive SHA-256：`ac9823e7e7d11e554e0b8cf0fe0531e9079573e00c281d60653467104000bc49`
  - Binary SHA-256：`bb879472a3dd88ea6fe1dd097c51cdf99b0ae0343bb284196b69485f62a4d308`
- **android-aarch64**
  - URL：https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/mednafen_saturn_libretro_android.so.zip
  - Archive SHA-256：`3bf81a6ff59abe27e959eea3812092d2e442bbf13f21ef0daea54f100b26c2ae`
  - Binary SHA-256：`53f6d6b17295bf70ca6b5e3d2c2b6260f62108fc6388f828463f8439e7203b2c`
- **ios-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/mednafen_saturn_libretro_ios.dylib.zip
  - Archive SHA-256：`90a3ace70f5ae4b505253f0c76ee90b4786cfe6d7b7ac79002cffc8e358b6b12`
  - Binary SHA-256：`62c4293d823e9112ba83954055265c6e8b8cc4bba44ef5ab1de9ee7ca0271e56`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
