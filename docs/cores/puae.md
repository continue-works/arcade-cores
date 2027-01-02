# PUAE

覆盖 Commodore Amiga 全系（A500 / A500+ / A600 / A1200 / A2000 / A4000）、CDTV 与 Amiga CD32 的模拟核心。

- **全介质与机型适配**：支持自动识别机型、WHDLoad（`.lha`）快速启动、软驱与光驱加速、PAL / NTSC 制式与画面裁切、Paula 立体声滤波、多盘切换与内置虚拟键盘（手柄 Select 呼出）。
- **支持格式**：`.adf`、`.adz`、`.dms`、`.fdi`、`.ipf`、`.hdf`、`.hdz`、`.lha`、`.cue`、`.chd`、`.iso`、`.m3u`、`.zip`、`.7z` 等，存档独立写入不改写原镜像。
- **固件说明**：内置开源 AROS 兼容引导可运行部分早期作品；完整兼容建议在系统目录准备对应 Kickstart ROM（如 `kick34005.A500`、`kick40068.A1200`、`kick40060.CD32`）。
