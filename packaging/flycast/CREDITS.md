# 来源与署名

## 核心与上游项目

- **作者**：flyinghead 及 Flycast / Reicast 贡献者
- **封装方**：Continue
- **项目主页**：https://flyinghead.github.io/flycast-builds/
- **上游仓库**：https://github.com/flyinghead/flycast
- **固定源码参考**：https://github.com/flyinghead/flycast/tree/fca27f0acddac84e997ecf4bfb2e6e12a8df8ecc
- **许可证**：GPL-2.0-only（完整许可文本见随包 `LICENSE.txt` / `LICENSE`，取自上游 `LICENSE`）

## 官方预编译二进制来源（Libretro Buildbot）

各平台直接采用 Libretro Buildbot 官方发布的预编译快照，未重新编译或修改上游二进制：

- **macos-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/flycast_libretro.dylib.zip
  - Archive SHA-256：`0c38214b1bcf15d28752e7bd10e98cb2be806273c3657389c4fa7399f1b36489`
  - Binary SHA-256：`1ab79ca15bdd93f5810cc9b0b7d578c78e63d2cd608b3775d54dc59c0d4a2cd5`
- **linux-x86_64**
  - URL：https://buildbot.libretro.com/nightly/linux/x86_64/latest/flycast_libretro.so.zip
  - Archive SHA-256：`f1aa68669cf6516a928251337cf8228195583ade3fb7298cf485c3129027a609`
  - Binary SHA-256：`9196bfad3bbd9d8f4e0d47b6117837431ffed2508a974d4be83bf9ff408dba58`
- **windows-x86_64**
  - URL：https://buildbot.libretro.com/nightly/windows/x86_64/latest/flycast_libretro.dll.zip
  - Archive SHA-256：`34e0f58ffccfac7652bd3b999f5ff925a1c76bfb70dc952d8990fb4de2f13dcb`
  - Binary SHA-256：`f80ea32cf8689ebe74efbd98f27e86c8b6e9686c77482963ef0d76b057b6d7c6`
- **android-aarch64**
  - URL：https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/flycast_libretro_android.so.zip
  - Archive SHA-256：`44df223229c8450750f2a56e6d3285bd4d118a2fb68fa5d0f57080130e46190c`
  - Binary SHA-256：`863d00229a521f9f78ea29791845c36ba1c47cbecebbcc6c149904fa81a2e0e8`
- **ios-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/flycast_libretro.dylib.zip
  - Archive SHA-256：`d43e139e45a51d4a9a3bb0d5e1fa9eb583c05d960772fd1b189b628739a5aa00`
  - Binary SHA-256：`e836ec2ef007ce983a4760eaba8258eabbe0421c8d823a37a940431464575e71`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
