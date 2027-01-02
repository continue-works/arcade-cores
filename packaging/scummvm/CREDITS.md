# 来源与署名

## 核心与上游项目

- **作者**：ScummVM Team、ScummVM 贡献者及 Libretro 移植维护者
- **封装方**：Continue
- **项目主页**：https://www.scummvm.org
- **上游源码仓库**：https://github.com/scummvm/scummvm
- **对应上游提交**：`9ca99835452ed8a1c2ef22d6e30a4795e5417877`（`9ca998354-2026.4.1git`，提交日期 `2026-12-09`）
- **许可证**：`GPL-3.0-or-later`（上游完整 `COPYING` 文本原样收录于随包 `LICENSE.txt` 与 `LICENSE`，SHA-256 `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986`）

> **非官方声明**：本卡带由 Continue 封装官方 Libretro Buildbot 预编译二进制，与 ScummVM 项目团队无官方从属、合作或背书关系。如遇 Libretro 移植或封装问题，请先向 Continue Arcade 或 Libretro 反馈，勿直接向上游 ScummVM 团队提交与官方独立版无关的缺陷报告。

## 预编译二进制来源与摘要

所有五个目标平台均直接使用 Libretro Buildbot 官方预编译快照，未修改或重新编译上游二进制：

- **macos-aarch64** (`scummvm_libretro.dylib`, `9ca998354-2026.4.1git`): SHA-256 `b248ba54f0e79d412fa454fac3ca811fb9d4bb0aced47c7445dcb9c74b54674c` (135,584,435 bytes) — https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/scummvm_libretro.dylib.zip
- **linux-x86_64** (`scummvm_libretro.so`, `9ca9983-2026.4.1git`): SHA-256 `673f605a7a8b7566762b4f0d452a629506fef51b2a6e1400bebcc06055e19577` (155,542,320 bytes) — https://buildbot.libretro.com/nightly/linux/x86_64/latest/scummvm_libretro.so.zip
- **windows-x86_64** (`scummvm_libretro.dll`, `9ca99835-2026.4.1git`): SHA-256 `eef435c528721ac8e931c5a1cec4d9fd84e5e1d71875b644db30773e4469d437` (152,102,400 bytes) — https://buildbot.libretro.com/nightly/windows/x86_64/latest/scummvm_libretro.dll.zip
- **android-aarch64** (`scummvm_libretro_android.so`, `9ca99835-2026.4.1git`): SHA-256 `2e12018a92ce2f1cb2d65c1c674d7543970d07a512dade8e92ec1ba2538c1be8` (112,303,440 bytes) — https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/scummvm_libretro_android.so.zip
- **ios-aarch64** (`scummvm_libretro_ios.dylib`, `9ca99835-2026.4.1git`): SHA-256 `66613ad68932d17f7a8d36bfec5cf59aaca63250df839f720bf4ed84d7d18bb8` (154,615,016 bytes) — https://buildbot.libretro.com/nightly/apple/ios-arm64/latest/scummvm_libretro_ios.dylib.zip

## 封面、图标与卡带贴纸

- 封面（`media/cover.png`，1280×800 RGB）、图标（`media/icon.png`，512×512 RGBA）与卡带贴纸（`media/label.png`，680×317 RGB）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或照片；详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
