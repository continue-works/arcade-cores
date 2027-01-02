# 来源与署名

## 核心与上游项目

- **作者**：Rupert Carmichael（Neo Geo CD 支持：Romain Tisserand）及 Geolith / Libretro 贡献者
- **封装方**：Continue
- **项目主页**：https://gitlab.com/jgemu/geolith
- **Libretro 仓库**：https://github.com/libretro/geolith-libretro
- **固定源码参考**：https://github.com/libretro/geolith-libretro/tree/b165a0dfbfcb3b048f6da3f61cbeab2cc57f9a43（上游 GitLab 参考提交：`bb25aaaa355b029c87bc473b763ab6098ad20314`）
- **许可证**：BSD-3-Clause AND MIT（主许可全文见随包 `LICENSE.txt` / `LICENSE`）

## 内置第三方组件与许可

- **Geolith**：BSD-3-Clause（Copyright (c) 2022–2026 Rupert Carmichael；Neo Geo CD Copyright (c) 2026 Romain Tisserand）
- **Jolly Good Z80**：MIT（Copyright (c) 2019 Nicolas Allemand，2020–2022 Rupert Carmichael，2022 rofl0r）
- **Musashi（M68K）**：MIT（Copyright (c) 1998–2019 Karl Stenerud，https://github.com/kstenerud/Musashi）
- **YMFM-C**：BSD-3-Clause（Copyright (c) 2021 Aaron Giles，2022 Rupert Carmichael）
- **Speex Resampler**：BSD-3-Clause（Copyright (c) 2003, 2007, 2008 Xiph.org Foundation，https://github.com/xiph/speexdsp）
- **miniz**：MIT（Copyright 2010–2014 Rich Geldreich / RAD Game Tools / Valve Software，https://github.com/richgel999/miniz）
- **libretro-common / lzma / zstd**：各自遵循上游宽松开源许可（MIT / Public Domain / BSD-3-Clause）

## 官方预编译二进制来源（Libretro Buildbot）

各平台直接采用 Libretro Buildbot 官方发布的预编译快照，未重新编译或修改上游二进制：

- **macos-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/geolith_libretro.dylib.zip
  - Archive SHA-256：`480cb03ede38855b61ee217cf226f76188d6f5827b12ff8e90d30bf3d9a70cc9`
  - Binary SHA-256：`906f2c1411d32f9eafcdc1e63b032849e1fb4ecb304247801d652b4d33d7cc73`
- **linux-x86_64**
  - URL：https://buildbot.libretro.com/nightly/linux/x86_64/latest/geolith_libretro.so.zip
  - Archive SHA-256：`d24e779d80004e7d7537d1fba505fbad7ff5a5b8e6b1c80baa6f322f2a9e05ea`
  - Binary SHA-256：`56332a744b3fe0bea50c6bea2266eb9bb920d637b8d4f27c558b378b051e6f3b`
- **windows-x86_64**
  - URL：https://buildbot.libretro.com/nightly/windows/x86_64/latest/geolith_libretro.dll.zip
  - Archive SHA-256：`3cb6b067180e886d8085a2c1f0b3a144e854843f8d61997d1ec42a3d42252c16`
  - Binary SHA-256：`87a32010a2625f789b0be6953a694d2e2b106b87b38faf382b3d64402b0789d1`
- **android-aarch64**
  - URL：https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/geolith_libretro_android.so.zip
  - Archive SHA-256：`934b9d3993bc16bc84a577a0b70157e14db1611bf6cbfdd5e79e4deb54a5f7d8`
  - Binary SHA-256：`1cbd695173e690eb8dcbc3d342ce25041f898a0e5ae8bc6471d7e0ae687d296d`
- **ios-aarch64**
  - URL：https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/geolith_libretro_ios.dylib.zip
  - Archive SHA-256：`c67f3604da43e10d15b5b31280e41718bfe30d33829694f1e875719d27dec05c`
  - Binary SHA-256：`2d15c015b40a66a6f5ded24e7afa7f26dcac80dadee5ce6847b668d2183ba2df`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
