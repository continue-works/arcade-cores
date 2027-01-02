# Flycast

面向 Sega Dreamcast 家用机以及 NAOMI / Atomiswave 街机基板的硬件加速 3D 模拟核心。

- **3D 画质与增强**：支持高倍内部分辨率、宽屏补丁、按像素半透明排序（OIT）、多线程渲染、高清自定义纹理、多盘切换以及 VMU 记忆卡与副屏显示。
- **支持格式**：`.chd`、`.cdi`、`.gdi`、`.cue`、`.m3u`、`.elf`、`.bin`、`.dat`、`.zip`、`.7z`，多盘游戏支持 `.m3u` 换盘。
- **固件说明**：Dreamcast 可通过内置 HLE BIOS 直接启动（放入 `dc/dc_boot.bin` 可进一步提升兼容性）；NAOMI 与 Atomiswave 街机游戏需自备 `dc/naomi.zip`、`dc/naomi2.zip` 或 `dc/awbios.zip`。
