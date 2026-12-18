# 拆迁模拟器 2.0 · Demolition Simulator

从大英博物馆正门广场的 **$0 和拳头** 起步。戴着工装手套打碎展柜，攒钱买锤，最后开挖掘机拆掉整排柱廊。三座地标共享钱包、装备和设置，分别记录拆除进度。所有报价均为游戏内合约金额。

[![暴力拆迁模拟器 · 实机宣传片](Trailer/thumbs/key5.jpg)](https://github.com/lyoungfly/DemolitionSimulator/releases/download/v2.0.0/ViolentDemolitionSimulator_Trailer_1080p.mp4)

**[下载 1080p 实机宣传片](https://github.com/lyoungfly/DemolitionSimulator/releases/download/v2.0.0/ViolentDemolitionSimulator_Trailer_1080p.mp4)**　·　[16 镜分镜总览](Trailer/storyboard_contact_sheet.png)　·　[项目资源包](https://github.com/lyoungfly/DemolitionSimulator/releases/tag/v2.0.0)

## 首次安装

需要 Windows、Unreal Engine 5.9 和对应的 Visual Studio C++ 游戏开发工具链。这里提供 UE 工程，首次启动会编译 C++ 模块。先下载工程源码，再从工程根目录运行资源安装脚本。

```powershell
git clone https://github.com/lyoungfly/DemolitionSimulator.git
cd DemolitionSimulator
.\tools\get_assets.ps1
.\tools\play_game.ps1
```

也可以下载源码 ZIP，解压后在包含 `DemolitionSimulator.uproject` 的目录执行最后两行。资源脚本调用 Windows 的 `curl.exe`，从 v2.0.0 下载 19 个 Content 包（共 3.09 GB），按 [SHA-256 清单](tools/asset-packs.json) 校验后解压。首次安装请为资源及缓存预留 7 GB，另需引擎和编译空间。下载中断可重复运行。若检测到已修改的同名资源，脚本会停止并提示路径。

制作模型、重新导入或生成音效时，运行 `.\tools\get_assets.ps1 -IncludeExchange`，额外下载 21 个 Exchange 包（共 2.55 GB）。手动下载的完整 ZIP 包也可放在 `.tmp\asset-packs` 后运行脚本。安装完成后可清理该缓存。运行游戏需要保留仓库内的 `docs/MODULE_CATALOG.json` 和 `Exchange` 中的零件数据。

## 启动游戏

在工程根目录打开 PowerShell，运行 `.\tools\play_game.ps1`。新生涯默认以 **1920 × 1080 窗口、DX12、SM6、超高 Lumen、VSM 阴影、TSR 抗锯齿** 启动。已有生涯会读取最近的有效存档，回到上次地标的工作位。

```powershell
.\tools\play_game.ps1
.\tools\play_game.ps1 -Map BM
.\tools\play_game.ps1 -Map WH
.\tools\play_game.ps1 -Map FC
.\tools\play_game.ps1 -ResX 1920 -ResY 1080 -Borderless
.\tools\play_game.ps1 -Fullscreen
.\tools\play_game.ps1 -LegacyDX11
.\tools\open_editor.ps1
```

这是 Windows 上的 **UE 5.9 工程版**。`play_game.ps1` 启动独立的 `UnrealEditor.exe -game` 窗口，`open_editor.ps1` 打开工程编辑器。默认引擎目录为 `$env:USERPROFILE\Epic Games\UE_5.9\Engine`，也可追加 `-Engine 'D:\Epic Games\UE_5.9\Engine'`。缺少工程 DLL 或源码更新时会调用 UE 的 C++ 构建工具。

如显卡或驱动无法使用 DX12，追加 **`-LegacyDX11`** 可切至 D3D11 / SM5、TAA 与屏幕空间反射，关闭 Lumen 和虚拟阴影贴图。可与 `-Map`、分辨率参数搭配。`-Fullscreen` 和 `-Borderless` 二选一。

## 第一份合约

1. 按 **G** 定位易碎目标。准星没有指向可用目标时，初始拳头会优先定位石碑玻璃展柜。按住左键连打三拳，首次拆碎可得 **$780**。
2. 按 **B** 购买木槌，按 **2** 装备。瞄准中级目标按 **G**，或反复按 G 轮换到玻璃穹顶。攒到 **$6,000** 后购买铁锤。
3. 按 **3**，按住右键蓄力，松开或满 0.75 秒自动重砸。先拆玻璃罩，再砸石碑。目标卡的 **D** 是破坏度，**F** 是碎裂度。HP 归零后还可追打粗块。找不到碎块时，下车打开 **B → 集中可追打残骸**，蹲下追打。
4. 攒够 **$60,000** 后购买挖掘机。用 **B** 回正门工作位，按 **4** 呼叫，在驾驶室入口按 **E** 上车。按 **G** 连车定位重型构件，用鼠标对准柱脚，右键震地。按 **V** 切到全景观察坍塌。连锁收益已计入合约金额。
5. 按 **E** 自动刹停并下车。出口受阻时先按 **R** 复位。按 **B** 切换地标，按 **F5** 保存后可关闭窗口。

## 瞄准与高空作业

- **步行**时，准星旁的“靠近”显示还差多少距离。拳头、木槌、铁锤分别可达 1.9、2.4、2.9 米。红锁标明所需装备，金色 X 表示目标破碎。按未购买的装备键可查看价格。
- **挖掘机默认智能瞄准**。把准星移到可达目标，驾驶室会跟随视线回转，挥击时自动解算动臂和斗杆。左键横扫高处和侧面，右键重击柱脚与台基。想精调每个关节，按 **C** 切换手动液压，再按一次回到智能瞄准。
- **地面开局**时升降架收起。通过作业中心前往高层工作位，或用 **G** 定位需要支撑的目标时，系统会搭起平台。人和车辆都离开后，平台自动收起。

## B 作业中心

按 **B、Tab 或 Esc** 打开作业中心。可以购买装备、切换地标、返回工作位、集中残骸、保存和读档。设置即时生效，关闭面板时保存。

- **视角**支持 0.20–3.00 的鼠标灵敏度和反转 Y 轴。默认 1.00 在 800 DPI 下约 17.5 cm 转一圈。1600 DPI 下可设为 0.50，保持相近的转身距离。
- **音量**分主音量、破坏音效和载具音量，默认分别为 100%、100%、85%。[119 个 48 kHz 拟真音效](tools/gen_audio.py)覆盖挥击、材料撞击与破裂、碎块落地、连锁坍塌、履带、柴油机、液压和结算提示等。

| DX12 画质档位 | 内部渲染比例 | 光照与反射 |
|---|---:|---|
| 超高 Lumen | 100% | Lumen 全局光照及反射、透明表层反射、VSM |
| 高画质 | 85% | 保留 Lumen 和 VSM，降低反射采样开销 |
| 流畅 | 70% | 屏幕空间反射，关闭 Lumen、VSM 和体积雾 |

## 按键速查

| 场景 | 按键 | 动作 |
|---|---|---|
| 通用 | 鼠标移动 · WASD | 环顾、步行或驾驶 |
| 通用 | B / Tab / Esc · G | 开关作业中心 · 定位目标，再按可轮换 |
| 通用 | F5 · F9 | 保存 · 重新载入最近有效存档，放弃未保存的进度 |
| 步行 | Shift · 空格 · 左 Ctrl | 冲刺 · 跳跃 · 蹲下 |
| 步行 | 1 / 2 / 3 · 滚轮 | 切换拳头、木槌、铁锤 · 轮换已购手持工具 |
| 步行 | 左键 · 右键 | 按住连续挥击 · 铁锤松开或蓄满重击 |
| 车辆 | 4 · E · V | 呼叫 · 上下车 · 切换驾驶广角 |
| 车辆 | W/S · A/D · 空格 | 前进后退 · 履带转向 · 制动 |
| 车辆 | C · 滚轮 | 切换智能瞄准与手动液压 · 调整镜距 5–26 米 |
| 手动液压 | J/L · I/K · U/O · N/M | 回转驾驶室 · 动臂 · 斗杆 · 铲斗 |
| 车辆 | 左键 · 右键 | 默认瞄准准星目标横扫 · 高举震地重击 |
| 复位 | R | 步行返回记录的工作位，驾驶时复位车辆 |

## 装备与估值

**1 G = $10**。按等级依次购买，每级只付一次。定位时步行角色会自动选用满足目标要求的最低等级工具，仍可按数字键改用重锤。

| 等级 | 装备 | 价格 | 基础伤害 | 重击 |
|---|---|---:|---:|---:|
| 1 | 拳头 | $0 | 12 | — |
| 2 | 木槌 | $600 | 60 | — |
| 3 | 铁锤 | $6,000 | 180 | 324 |
| 4 | 履带挖掘机 | $60,000 | 850 | 1,275 |

| 地标 | 参数 | 目标 | 满额估值 | 金币 |
|---|---|---:|---:|---:|
| 大英博物馆 | BM | 308 | $692,300 | 69,230 G |
| 白宫 | WH | 184 | $349,010 | 34,901 G |
| 太和殿 | FC | 560 | $896,830 | 89,683 G |
| **合计** | | **1,052** | **$1,938,140** | **193,814 G** |

正式存档在 `Saved/SaveGames/DS_Career_0.sav` 与 `DS_Career_1.sav` 间交替写入。购买、切换地标和正常退出会保存，游玩时约每 12 秒检查一次变更。备份请同时复制两份。指定 `-Map` 会沿用生涯和已拆进度。

## 设计和素材来源

[地标建模与估值](docs/LANDMARK_SPECS.md)　·　[游戏机制](docs/GAME_ARCHITECTURE.md)　·　[编辑器装配](docs/PHASE3_EDITOR_API.md)　·　[参考资料](references/manifest.json)

罗塞塔石碑使用 Hans Hillewaert 的 [Rosetta Stone.JPG](https://commons.wikimedia.org/wiki/File:Rosetta_Stone.JPG)。原图及经重投影、高度过滤生成的 `T_GD_*` 贴图采用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)，详见[署名说明](Exchange/Textures/CREDITS.txt)。

<details>
<summary>本地制作资料（仅原始工作目录可用）</summary>

实机审片和回归数据位于 `Saved/UpgradeC/review.html`、`Saved/UpgradeC/BeforeAfter_Compare.png`、`docs/UPGRADE_C_FINAL_REPORT.md`、`Saved/UpgradeC/final_results.json` 和 `Saved/UpgradeC/ledger.csv`。早期记录见 `Saved/UpgradeA/audio_manifest.csv`、`Saved/UpgradeB/review.html` 和 `Saved/Phase5/review.html`。

宣传片逐镜跳转见 `Trailer/review.html`。仓库保留拍摄和剪辑脚本，原始录制缓冲、工作日志、项目存档和缓存不随源码分发。
</details>
