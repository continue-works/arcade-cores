# ScummVM

经典点击式冒险游戏与 RPG 引擎 ScummVM 的 Libretro 核心，可在 Continue Arcade 中运行 LucasArts SCUMM、Sierra AGI/SCI、Revolution、Westwood 等数十种经典冒险与角色扮演游戏引擎。各平台跟随各自的 Libretro 官包，因此上游提交或构建日期可能略有差异。

## 安装与使用

- 安装后，在 ScummVM 作品的「游玩设置」中选择 **ScummVM** 核心即可启动。
- **`.scummvm` 启动文件格式**：ScummVM 核心通过 `.scummvm` 纯文本描述文件定位并直接启动作品。在每个游戏的数据目录下新建一个 `.scummvm` 文件（例如 `sky.scummvm` 或 `soltys.scummvm`），在首行填入对应的 ScummVM 游戏目标 ID（如 `sky`、`soltys`、`monkey`，或带引擎前缀的 `cge:soltys`），再将该 `.scummvm` 文件导入 Continue Arcade 即可。核心会自动读取同目录下的游戏数据文件。
- **游戏存档**：请在游戏内或 ScummVM 菜单（默认键盘 `F5` 或手柄 `Start`）中保存进度。存档以文件形式写入 Continue Arcade 的核心存档目录，不会覆盖其他作品的存档。

## 鼠标、触控与手柄控制

- **桌面端**：默认开启「手柄 + 鼠标」模式，直接使用鼠标移动与左/右键点击，并支持完整键盘快捷键。可在核心设置中调整「鼠标光标速度」。
- **触控设备**：在核心设置中将「指针控制设备」切换为 **手柄 + 触控指针**，即可直接点按屏幕操控游戏。
- **手柄游玩**：默认方向键与左摇杆控制光标移动，`L1` 为鼠标左键、`R1` 为鼠标右键、`R2` 按住进入低速精细瞄准、`Start` 打开 ScummVM 菜单、`Select` 开关虚拟键盘、`A` / `B` / `X` / `Y` 分别对应空格、回车、F5 与 Esc。所有 24 项手柄按键均可在核心设置中重新映射。

## 可选附加数据文件（`scummvm/extra` 与 `scummvm/theme`）

- 核心本身及不依赖外部引擎表的作品（如 SCUMM、CGE 等）无需任何附加文件即可直接启动。
- 部分引擎依赖对应的 ScummVM 引擎数据文件，需手动放入宿主系统目录的 `scummvm/extra/` 子目录中，否则对应作品无法启动。常见文件包括：
  - `scummvm/extra/sky.cpt`（*Beneath a Steel Sky*）
  - `scummvm/extra/lure.dat`（*Lure of the Temptress*）
  - `scummvm/extra/queen.tbl`（*Flight of the Amazon Queen*）
  - `scummvm/extra/kyra.dat`、`drascula.dat`、`teenagent.dat`、`fonts.dat`、`vkeybd_default.zip`（虚拟键盘）及 `Roland_SC-55.sf2`（SoundFont MIDI 音色库）
- 可选界面主题与语言包可放入 `scummvm/theme/`（如 `scummremastered.zip`、`scummmodern.zip`、`gui-icons.dat`、`translations.dat`）；未放置时，内置界面会自动回退至默认主题。

## 兼容性与已知限制

- **不支持即时存档与倒带**：ScummVM Libretro 核心未实现状态序列化，仅支持游戏自身与 ScummVM 菜单内的普通存档。
- **仅软件渲染**：当前 Libretro 官方预编译版仅内置软件渲染器（核心设置中「硬件加速渲染」固定为关闭），依赖 OpenGL 硬件加速的 3D 渲染路径不可用。
- **目录结构要求**：`.scummvm` 文件必须与游戏原始数据文件位于同一目录，不支持将多文件游戏打包为单个未解压归档后直接运行。
