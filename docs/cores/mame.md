# MAME

现代版 MAME（Multiple Arcade Machine Emulator）多机种街机模拟核心，覆盖海量经典街机基板及 CPS1 / CPS2 / CPS3、IGS PGM、Neo Geo 等主流系统。各平台跟随各自的 Libretro 官包，因此上游版本可能不同。

- **街机特性**：支持多线程渲染、横竖屏（TATE）旋转、矢量/框体高分辨率替代渲染器、四向摇杆限位模拟、轨迹球鼠标、光枪、主/音频 CPU 超频与机台 OSD / DIP 开关菜单。
- **支持格式**：`.zip`、`.7z`、`.cmd`（街机 ROM 需与当前 MAME 0.289 对应 ROM 集版本匹配；CHD 镜像目录须与同名 ROM 位于同一目录）。
- **固件与目录说明**：部分基板（如 Neo Geo、IGS PGM 等）需将对应 BIOS 压缩包放在 ROM 同目录或系统目录 `mame/bios/` 下；金手指、INI 与采样文件可放入系统目录 `mame/`。
- **体积与性能提示**：MAME 集成数千款硬件驱动，单平台卡带体积约 90–120 MB，解包后约 370–420 MB；较新 3D 街机基板对 CPU 性能要求较高。
