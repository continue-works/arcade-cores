# Dolphin

Nintendo GameCube（NGC）与 Wii 的硬件加速模拟核心，覆盖第 6、7 世代任天堂主机。各平台跟随各自的 Libretro 官包，因此上游提交或构建日期可能略有差异。

- **画质与外设特性**：支持最高 12 倍内部高清渲染、MSAA / SSAA 抗锯齿、各向异性过滤、异步 UberShaders 抗卡顿编译、自定义高清材质包，以及右摇杆/鼠标/DSU 陀螺仪的 Wii 遥控器红外指针与挥动映射。
- **支持格式**：`.rvz`、`.iso`、`.gcm`、`.wbfs`、`.gcz`、`.ciso`、`.wia`、`.wad`、`.dol`、`.elf`、`.tgc`、`.m3u`。
- **系统资源说明**：需在宿主系统目录放置 Dolphin 的 `dolphin-emu/Sys/` 资源目录（含 `codehandler.bin` 与游戏配置数据库）以获得完整兼容；原机 GameCube BIOS（`dolphin-emu/Sys/GC/<区域>/IPL.bin`）为可选项，不放置也可直接启动游戏。
- **运行要求与限制**：需要硬件 GPU 图形后端（Vulkan / Metal / Direct3D / OpenGL Core / OpenGL ES 3.0+）；iOS 端受平台权限限制无法启用 JIT，运行大型 3D 作品性能有限。
