# 来源与署名

## 核心与上游项目

- **作者**：MAMEdev, Libretro Contributors
- **封装方**：Continue
- **项目主页**：https://docs.libretro.com/library/mame/
- **上游仓库**：https://github.com/libretro/mame
- **固定源码参考**：https://github.com/libretro/mame/tree/cc989eb6a2682f4f49ed968cfe24176714c933bf
- **许可证**：GPL-2.0-or-later（完整许可文本见随包 `LICENSE.txt` / `LICENSE`）

## 官方预编译二进制来源（Libretro Buildbot）

各平台直接采用 Libretro Buildbot 官方发布的预编译快照，未重新编译或修改上游二进制：

- **macos-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/mame_libretro.dylib.zip
  - Last-Modified：Fri, 01 Jan 2027 09:42:08 GMT
  - Archive SHA-256：`fb5de06657dd50ef692338772e3f27e5423567fd24a30a3fbfdb034d415d6f28`
  - Binary SHA-256：`5287d9c11dcec82247bf035bb4f739fa847ee5f898c3733695e9028f3caa26c4`
- **linux-x86_64**
  - URL：https://buildbot.libretro.com/nightly/linux/x86_64/latest/mame_libretro.so.zip
  - Last-Modified：Fri, 01 Jan 2027 08:54:48 GMT
  - Archive SHA-256：`64b34c61734785315baf0e5bb0d57c715096adeaa42ab80bbf8873fe87788f3d`
  - Binary SHA-256：`aae0782f2b3d90b8e17084c685d647529087c22469796276bfa7f61d5c119766`
- **windows-x86_64**
  - URL：https://buildbot.libretro.com/nightly/windows/x86_64/latest/mame_libretro.dll.zip
  - Last-Modified：Fri, 01 Jan 2027 08:37:38 GMT
  - Archive SHA-256：`7004d3d961dc951e4c7fd16a811a757bde04f9bf0525775689b4533d29e7adab`
  - Binary SHA-256：`eb0993748d7f781fd477c7f200f356d76381d1beb5b21ddc28c9740abb8b5cd3`
- **android-aarch64**
  - URL：https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/mame_libretro_android.so.zip
  - Last-Modified：Fri, 01 Jan 2027 09:15:24 GMT
  - Archive SHA-256：`b67bb978281f12cea308728adbdddda4e4f31735a4d7c8892f4a9c40d4fa7ba8`
  - Binary SHA-256：`0c9b53b622618bf6acb934a62098fe5c8e0bb2e476e179f31ef63a4aced429bc`
- **ios-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/mame_libretro_ios.dylib.zip
  - Last-Modified：Fri, 01 Jan 2027 09:44:58 GMT
  - Archive SHA-256：`e9801d5d16ac4653d50276fa063bcd8db162eeb6bcdc34b35a1ce6a8e747bb3c`
  - Binary SHA-256：`db7b6fc982c733d70c8afeaa9f5d14b1dfc51ad73c3679a3f85d61af6b7d98f9`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
