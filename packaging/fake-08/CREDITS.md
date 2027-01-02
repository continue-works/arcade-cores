# 来源与署名

## 核心与上游项目

- **作者**：jtothebell 及 FAKE-08 贡献者
- **构建与封装方**：Continue
- **项目主页与源码仓库**：https://github.com/jtothebell/fake-08
- **固定上游提交**：`814991a2571ad3970e386cef48f3b148aa1c27b9`（`libs/z8lua` 子模块：`e6928578d46b61fd5ea30cfcf547e855a30a0553`）
- **许可证**：MIT（上游完整 `LICENSE.MD` 原样收录于随包 `LICENSE.txt` / `LICENSE`）

> **非官方声明**：FAKE-08 及本卡带与 PICO-8 或 Lexaloffle Software 没有任何关联、合作或背书关系（FAKE-08 is NOT affiliated with, endorsed by, or supported by Lexaloffle Software）。

## 内置第三方组件与许可

以下组件署名及许可信息均来自上游 `LICENSE.MD`：

- **z8lua / Lua**：MIT（https://github.com/samhocevar/z8lua，https://www.lua.org/；jtothebell 分支子模块 `e6928578d46b61fd5ea30cfcf547e855a30a0553`）
- **Zepto-8**：WTFPL 2（https://github.com/samhocevar/zepto8）
- **tac08 & utf8-util**：MIT（https://github.com/0xcafed00d/tac08，https://github.com/0xcafed00d/utf8-util）
- **PicoLove**：zlib（https://github.com/gamax92/picolove）
- **LodePNG**：LodePNG zlib-style 宽松许可（Copyright (c) 2005–2018 Lode Vandevenne，https://lodev.org/lodepng/）
- **miniz**：MIT（https://github.com/richgel999/miniz）
- **simpleini**：MIT（https://github.com/brofield/simpleini）
- **Oval drawing implementation**：CC BY-SA 3.0（https://stackoverflow.com/a/8448181，https://creativecommons.org/licenses/by-sa/3.0/）
- **其他上游参考项目**：LovePotion（MIT）、libctru（zlib）、libnx（ISC）、Miyoo Mini audio（Public Domain）、Ps4-p8（MIT）

## 源码构建记录与二进制摘要

五个目标平台均由 Continue 从上述固定上游提交直接编译；iOS 目标在编译 `libs/z8lua/loslib.c` 时仅通过构建期 `-include` 兼容头将 iOS SDK 不可用的 `system()` 替换为返回无 shell 状态的静态内联函数，未改动上游源文件：

- **macos-aarch64** (`fake-08.dylib`)：SHA-256 `5652c7e4a3cf323757de4d8555622b5126da7bb7a28dde6facea3c930a24668e`
- **linux-x86_64** (`fake-08.so`)：SHA-256 `cfad898871b67bf1bb9d547310c63bede4420b0b821ffe006d5ad299ac6d37b3`
- **windows-x86_64** (`fake-08.dll`)：SHA-256 `0bb1919de59c1afea782b092cf9f91536fb695d234c223caddf0584e71c856a9`
- **android-aarch64** (`fake-08.so`)：SHA-256 `045b7bfb976b828de4ffce9a61e09bfd3a5a47d935c205f55fdf7d89296cf9af`
- **ios-aarch64** (`fake-08.dylib`)：SHA-256 `41e65d373a7a7ac53f9e9465e933846a5bec2001ab96711dd7d6ae75c2bb8258`

## 封面、图标与贴纸

- 封面（`media/cover.png`）、图标（`media/icon.png`）与卡带贴纸（`media/label.png`）均由 Continue 原创几何排版制作，未包含第三方商标、官方徽标、插画或字体文件；不暗示上游项目或 Lexaloffle Software 背书。详见 `media/provenance.json`。
- 卡带 3D 外壳模型引用 `org.continue.content.cart-shells` / `CONTINUE-CART-006`，本包不重复携带 GLB 模型文件。
