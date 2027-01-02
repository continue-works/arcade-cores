# 来源与署名

## 核心与上游项目

- **作者**：Neko Project II Team（Yui）、Tomohiro Yoshidomi、AZO 及 NP2kai / Libretro 贡献者
- **封装方**：Continue
- **项目主页**：https://github.com/AZO234/NP2kai
- **Libretro 镜像仓库**：https://github.com/libretro/NP2kai
- **固定源码参考**：https://github.com/AZO234/NP2kai/tree/1f9d90c521670ad9dc1df170786f0b854eab8815（与 `libretro/NP2kai` 提交 `1f9d90c521670ad9dc1df170786f0b854eab8815` 一致）
- **许可证**：MIT（仓库根目录 `LICENSE` 全文见随包 `LICENSE.txt` / `LICENSE`；上游 `LICENSES/` 目录同时记录了原 Neko Project II / 21/W 改写代码与部分移植模块的 BSD-3-Clause、MIT、zlib 等组件声明）

## 官方预编译二进制来源（Libretro Buildbot）

各平台直接采用 Libretro Buildbot 官方发布的预编译快照，未重新编译或修改上游二进制：

- **macos-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/np2kai_libretro.dylib.zip
  - Archive SHA-256：`f25fca1f2f4c7646bb32caddd959e0e2b3d74871d504f930f305ff79360f4a23`
  - Binary SHA-256：`a07308a9956e42c08b1a734f58f6fb15e70941cbd46c4162b2410672030479e6`
- **linux-x86_64**
  - URL：https://buildbot.libretro.com/nightly/linux/x86_64/latest/np2kai_libretro.so.zip
  - Archive SHA-256：`72f4689b88267b2118d807c4974782c91d686984d2c5d6c7295eee1369abc458`
  - Binary SHA-256：`cf5d1719fa6f6e6a8dc2e67bb488f7073cd47ba67d9a48b2011614560ca3331f`
- **windows-x86_64**
  - URL：https://buildbot.libretro.com/nightly/windows/x86_64/latest/np2kai_libretro.dll.zip
  - Archive SHA-256：`09d34cfbe76bf79727333afe22da8bd4583763fbc24fa3abd5ad5d9aa4ec5d38`
  - Binary SHA-256：`ea6505b47599c940f19bdbc06a165c4f9c57c9ee2542c9d36a5fbbf44148f54f`
- **android-aarch64**
  - URL：https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/np2kai_libretro_android.so.zip
  - Archive SHA-256：`e1491724f89e6d31173fe12fa5bd0fc03dcd4502333e4694489b791df88c1c14`
  - Binary SHA-256：`bb9b1e65c93b563288c8ca821b59473f71e8e3bdc4dc6812396dda26f3d2f373`
- **ios-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/np2kai_libretro_ios.dylib.zip
  - Archive SHA-256：`f25c52937fc766fdfcd1ca281904e666e1f3c1f04a8e31d5a9a36658b6745256`
  - Binary SHA-256：`9a3790da6e36e8761335da2baccc4eb159f88b6a6cbb89d90661a1f1e0779e46`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
