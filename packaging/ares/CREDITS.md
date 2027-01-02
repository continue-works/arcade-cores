# 来源与署名

## 核心与上游项目

- **上游项目**：ares（多机种模拟器）
- **上游作者**：ares team、Near 及全体贡献者
- **Libretro 桥接与封装**：Continue
- **项目主页**：https://ares-emu.net/
- **上游仓库**：https://github.com/ares-emulator/ares
- **固定上游提交**：https://github.com/ares-emulator/ares/tree/6925524f48444ff7bb637d6c4ce92a09e349de05 （基于 `v148` 系列）
- **主许可证**：ISC（所有随包组件均为宽松开源许可：ISC / BSD-2-Clause / BSD-3-Clause / MIT / 公有领域；完整许可文本见随包 `LICENSE.txt` / `LICENSE`）

## Continue 源码编译与加固说明

本卡带由 Continue 使用仓库内纯 ISC 许可的 Libretro C ABI 桥接层（`external/cores/adapters/ares/`）直接从上述固定上游提交编译构建，仅编译无界面核心（`ares` + `nall` + 无厂商固件版 `mia` + `libco`），不链接 `hiro`、`ruby`、`n64`、`ps1`、`saturn` 或任何 GPL / 非商业模块：

- **ARM64 / x86_64 `libco` 汇编**：`external/cores/adapters/ares/libco_aarch64.S`、`libco_aarch64_wrap.c`、`libco_x86_64.S` 与 `libco_x86_64_wrap.c`（ISC，Copyright 2026 Continue Arcade contributors），采用可执行 `.text` 段、标准 `ret` 返回、非可执行栈与平台安全标记（ARM64 BTI/PAC、System V `endbr64`、Win64 `XMM6-XMM15` 与 TEB 栈界切换）。
- **清洁 `mia` 资源与数据表**：`external/cores/adapters/ares/mia_headless.cpp` 与 `clean_include/mia/resource/resource.hpp`（ISC），移除所有厂商专有固件，仅随包提供上游 ISC 许可的 `Database/Super Famicom Boards.bml`。
- **净室 SNES SPC700 IPL 引导程序**：64 字节独立净室实现（ISC，Copyright 2026 Continue Arcade contributors，SHA-256 `43d9dd2dd4eca5f25745a0c8fcc81b54a064a7b97cfbe21795346180b248b52f`），严格依据公开 SPC700 `$FFC0-$FFFF` 引导协议编写，不含任天堂专有字节。

## 内置开源引导程序（MIT / Expat）

- **SameBoy 开源 Game Boy / Game Boy Color 引导程序**
  - **作者**：Lior Halphon 及 SameBoy 贡献者
  - **上游项目**：https://github.com/LIJI32/SameBoy
  - **固定发行版**：`v1.0.5`（https://github.com/LIJI32/SameBoy/releases/tag/v1.0.5）
  - **许可证**：Expat / MIT License
  - **上游归档 SHA-256**（`sameboy_winsdl_v1.0.5.zip`）：`5aa92fb376b53b57361b15c29a6ff5a4494f7ae6f4ba7cbdfa6ef8375765b655`
  - **源引导文件摘要**：
    - `dmg_boot.bin`（256 B）：`6f64da4cecd7e54e2f928eb3e3ba7810a7a567d0d247cc71737d1771e073a916`
    - `cgb_boot.bin`（2304 B，按 ares 布局压缩保留 `[0x000..0x0FF]` + `[0x200..0x8FF]` 共 2048 B）：`f767b8e7e510a255f81328c89dba6e0c996b370e1bc86aebb8584a7da47a5bba`

## 链接的第三方开源库（全部为宽松许可）

| 组件 | 版权与来源 | 许可证 |
| --- | --- | --- |
| `ares` / `nall` / `mia` / `libco` | Copyright (c) 2004-2026 ares team, Near et al | ISC |
| MAME-derived ROM decryption & arcade database（`ares` 内置片段） | Copyright (c) 1997-2026 MAMEdev and contributors | BSD-3-Clause |
| `libretro.h` | Copyright (C) 2010-2020 The RetroArch team | MIT |
| `sljit` | Copyright Zoltan Herczeg | BSD-2-Clause |
| `ymfm` | Copyright (c) 2021 Aaron Giles | BSD-3-Clause |
| `libchdr` | Copyright Romain Tisserand | BSD-3-Clause |
| `miniz 3.1.1`（随 `libchdr`） | Rich Geldreich | MIT / Unlicense |
| `zstd 1.5.7`（随 `libchdr`，选用 BSD 许可） | Copyright (c) Meta Platforms, Inc. and affiliates | BSD-3-Clause |
| `LZMA SDK 25.01`（`LzmaDec.c`，随 `libchdr`） | Igor Pavlov | Public Domain |
| `xxHash` | Copyright (C) 2012-2021 Yann Collet | BSD-2-Clause |
| `qon` / `qoi2` | Copyright (c) 2025 Roger Sanders | MIT |
| `TZXFile` | Copyright (c) 2020 MrReeMachine | MIT |

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或硬件厂商背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
