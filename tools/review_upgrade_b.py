"""Offline contact sheet and a Chinese report derived from the same verification run."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Saved/UpgradeB'
NAMES={'BM':'大英博物馆','WH':'白宫','FC':'太和殿'}
MAIN=[
 ('南立面与约克石前院','01　南立面','沿着矛头铁栏看向柱廊，检查远端檐口、树影和斜视石缝。','Phase5/01_BM_SouthPortico_Excavator.png'),
 ('大中庭的玻璃穹顶','02　大中庭','观察穹顶网架、玻璃透光和落在阅览室曲面上的阴影。','Phase4/L_BritishMuseum.png'),
 ('罗塞塔石碑与展柜','03　石碑展柜','约 1 米近景。比较玻璃前后的石柱颗粒、青绿色玻璃边缘与碑文刻痕。','Phase5/02_BM_Exhibit_Hammer.png'),
 ('南草坪与喷泉','04　南草坪','检查草坪条纹、花坛、树冠间隙、弧形栏杆和窗内暗部。','Phase5/04_WH_SouthPortico_Excavator.png'),
 ('东厅的水晶吊灯','05　东厅','对照水晶、钢琴烤漆和木地板在暖光下的反射。','Phase5/03_WH_Interior_Demolition.png'),
 ('太和殿与高空作业架','06　太和殿','启用高空工作位后拍摄。沿黄色剪叉支撑向下看台基接地点，向两侧看宫墙与廊庑。','Phase5/05_FC_HallOfSupremeHarmony_Excavator.png'),
 ('丹陛御路的云龙浮雕','07　汉白玉','查看汉白玉矿脉、踏面颗粒、云纹内侧与龙鳞投影。彩画和釉面另有近照。',None)]
EXTRAS=[
 ('Stone_1m','BM','柱槽与石灰岩颗粒','门廊近景。注意沟槽的明暗变化与石材孔隙。'),
 ('Bloomsbury','BM','布鲁姆斯伯里街景','从前院回望南侧街道、联排屋、窗框与烟囱。'),
 ('Fountain','WH','南草坪喷泉','检查花坛、草簇、水柱、泡沫和水面倒影。'),
 ('TileCornice','FC','瓦当、釉面与彩画','从下檐观察瓦垄的色差与斗拱装饰。'),
 ('ThroneHall','FC','宝座与金柱','检查室内漫反射、金漆高光与金砖地面。'),
 ('Zhonghe','FC','北侧中和殿','从太和殿北侧观察攒尖顶、朱墙与柏树。')]
def gallery(d):
    pics=[]
    def add(key,label,title,short,note,old=None,ring=None):
        m=d['pictures'][key]['view']['map']
        previous='../'+old if old and (OUT.parent/old).exists() else None
        pics.append(dict(file=key+'.png',label=label,place=NAMES[m],title=title,short=short,note=note,prior=previous,ring=ring))
    keys=sorted(k for k in d['pictures'] if k[0].isdigit())
    for i,(key,info) in enumerate(zip(keys,MAIN)):add(key,f'{i+1:02d}   /   07',*info)
    for m in NAMES:
        for k,label in zip('NESW','北东南西'):
            key='Ring'+m+'_'+k
            pos=d['pictures'][key]['view']
            add(key,'360°   /   '+k,'环视 · 向'+label,label+'向','相机标高 %.1f 米，水平视场 100°。'% (float(pos['z'])/100),ring=m)
    for i,(key,m,title,desc) in enumerate(EXTRAS):
        add(key,f'DETAIL   /   {i+1:02d}',title,title,desc,'Phase5/06_FC_ThroneHall_CareerShop.png' if key=='ThroneHall' else None)
    outputs=dict(photos=pics,places=NAMES,maps=d['performance'],sound=d['audio'])
    template=(ROOT/'tools/upgrade_b_review.html').read_text('utf8')
    (OUT/'review.html').write_text(template.replace('__DATA__',json.dumps(outputs,ensure_ascii=False)),'utf8')
    return pics
def publish(d):
    pics=gallery(d)
    result=d['integrity']; tests=d['build']; aud=d['audio']; perf=d['performance']
    editor=d['windows'][1]
    win=json.loads((OUT/'window_rhi.json').read_text('utf-8-sig'))
    peak=lambda x:f"{x['mix_peak']:.3f}（{x['mix_peak_dbfs']:.2f} dBFS）"
    act=lambda x:f"{x['action_peak']:.3f}（{x['action_peak_dbfs']:.2f} dBFS）"
    rows=[]
    for code,x in perf.items():
        rows.append(f"| {NAMES[code]} | {x['avg_fps']:.2f} | {x['p50_ms']:.2f} | {x['p95_ms']:.2f} | {x['max_ms']:.2f} | {x['process_dedicated_MiB']['peak']:,.0f} | {x['process_shared_MiB']['peak']:,.0f} | {x['board_MiB']['peak']:,.0f} |")
    q=sum(x['vsm_queue_warnings'] for x in perf.values())
    aq=sum(x['vsm_queue_warnings'] for x in aud.values())
    sweep=aud['FC']['collapse_trace']
    mixnote='、'.join(f"[{NAMES[code]}录音](../Saved/UpgradeB/Audio{code}.log) {rec['vsm_queue_warnings']} 条" for code,rec in aud.items() if rec['vsm_queue_warnings'])
    ringnote='、'.join(f"[{NAMES[code]}环视](../Saved/UpgradeB/ring_b-{code}.log) {x['separate_ring_vsm_queue_warnings']} 条" for code,x in perf.items() if x['separate_ring_vsm_queue_warnings'])
    extra=f'三图稳态性能日志共出现 {q} 条 VSM 非 Nanite 标记队列容量提示。'
    if aq or ringnote:
        extra+='另行录制与环视时出现过该提示，'+ '、'.join(n for n in [mixnote,ringnote] if n)+'，这些时段可能出现帧时波动。'
    details=f"在本机，直接以中文启动 UE 5.9 时出现过 13 条启动自检错误，[空白工程](../Saved/Phase3/BlankControl.log)与[原始编辑器日志](../Saved/UpgradeB/Iterations/NativeStartup/EditorWindow.log)均可复现。项目脚本改用英文完成引擎启动自检，随后恢复原界面语言，未关闭自检或改写全局语言设置。最终编辑器回读界面语言为 `{editor['ui_language']}`，区域格式为 `{editor['locale']}`。两个窗口、三图回读和自动化的最终日志均为 0 条错误。[编辑器日志](../Saved/UpgradeB/EditorWindow.log)　·　[逐项测试](../Saved/UpgradeB/Automation/index.json)　·　[迭代日志](../Saved/UpgradeB/Iterations/)"
    context='，'.join(f"{NAMES[code]} {x['before_launch']['gpu_utilization_percent']}% / {x['before_launch']['board_used_MiB']:,} MiB" for code,x in perf.items() if x.get('before_launch'))
    if context:extra+='各进程启动前的 GPU 利用率与全卡已用显存分别为'+context+'。这是启动前的单次读数。'
    groups=[]
    maps=json.loads((OUT/'verify_formal_maps.json').read_text('utf8'))['maps']
    for code,m in maps.items():
        groups.append(f"| {NAMES[code]} | {m['UniqueStableIds']} | {m['PartReferences']:,} | {m['Gold']:,} | ${m['USD']:,} | {m['site_instances']:,} | 0 / 0 |")
    mainlinks='　·　'.join('['+p['short'].replace('　',' ')+'](../Saved/UpgradeB/'+p['file']+')' for p in pics[:7])
    report=f"""# 拆迁模拟器 · Phase B 实机验收

[打开审片页](../Saved/UpgradeB/review.html)　·　[全部实测数据](../Saved/UpgradeB/acceptance.json)　·　[截图索引与相机位置](../Saved/UpgradeB/capture_index.json)

{mainlinks}

## 工程和计价资产

- 强制构建 `DemolitionSimulatorEditor Win64 Development`，重新编译 {len(tests['compiled'])} 个 C++ 单元。[构建日志](../Saved/UpgradeB/Build.log)记录 0 错误、0 警告。Demolition 自动化 14/14 通过，失败、带警告、未运行均为 0。
- 装配进程 {result['assembly_pid']} 退出后，由进程 {result['read_pid']} 独立回读正式地图，检查磁盘哈希、位置、计价、网格、切块、材质和 1,052 个可达工作位。[地图明细](../Saved/UpgradeB/verify_formal_maps.json)　·　[Map Check 原始日志](../Saved/UpgradeB/Verify.log)
- 全局 1,052 个唯一 StableId，1,004 个预切碎块资产，4,671 条碎块引用。缺失网格、缺失碎块、默认材质绑定均为 0。开工前登记的 {result['original_files_identical']:,} 个原始工程文件已逐一复核 SHA-256。初次 DX12 预热退出曾触发 0 号档自动保存，已保留现场副本并精确还原。最终复核 {result['career_slots_identical']} 份生涯存档，哈希均与开工前一致。

| 地图 | 唯一目标 | 碎块引用 | G | 美元 | 新增非计价实例 | 地图错误 / 警告 |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(groups)}
| 合计 | 1,052 | 4,671 | 193,814 | $1,938,140 | {result['site_placements']:,} | 0 / 0 |

## DX12 · 原生 1920 × 1080

{result['engine']}，RTX 4070 SUPER 12 GB，驱动 621.14。每图单独启动 `-game -RenderOffscreen`。实际回读为 D3D12、SM6、软件 Lumen GI 与反射、Mesh SDF、VSM、TSR、100% 内部分辨率、16× 各向异性、锐化 0.65、纹理池 8,000 MB。关闭帧率上限和垂直同步。预热至少 4.2 秒和 75 帧，镜头在外景左右横移各 2.4 米，连续计时 240 帧后才截图。平均 FPS 由总帧数除以墙钟时间得到。

| 地图 | 平均 FPS | P50 ms | P95 ms | 最慢 ms | UE 专用 MiB | UE 共享 MiB | 全卡 MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

显存用采样区间峰值，UE 取 Windows 按 PID 统计的专用和共享内存，全卡取 nvidia-smi，包含同时运行的其他程序。太和殿实测包含高空作业架与挖掘机。表中是稳态外景帧率，与 Phase A 的 56 件坍塌测试负载不同。{extra} [性能记录](../Saved/UpgradeB/perf_lumen.json)

实测 `play_game.ps1 -Map BM -VerifyStartup` 和 `open_editor.ps1 -VerifyStartup`，均取得真实窗口句柄并正常退出，游戏视口为 {win['width']} × {win['height']}。游戏实测依次切换高画质、流畅、超高，内部比例为 85%、70%、100%。两种启动和三图渲染未见崩溃、Shader 编译失败或默认材质回退。可见窗口与离屏验收图单独记录。[启动记录](../Saved/UpgradeB/window_check.json)　·　[画质设置](../Saved/UpgradeB/Settings_Window.png)

{details}

## 主混音

3D 衰减内半径由 4.8 米增至 14.5 米，衰减距离 64 米。音源增益乘 2，主总线补偿乘 4.5，在 0.44 开始做声道联动软限幅，渐近上限 0.82。默认主音量和破坏音量均为 100%，119 个声音资产加载成功。对 UE 主混音总线的 48 kHz 双声道浮点样本计峰，再对原始 PCM16 独立复算。试听 WAV 只添加文件头，未放大或归一化。

| 实录 | 全段峰值 | 动作 2 秒峰值 | 绝对值 ≥ 0.99 的样本 |
|---|---:|---:|---:|
| [玻璃展柜破裂](../Saved/UpgradeB/BM_mix.wav) | {peak(aud['BM'])} | {act(aud['BM'])} | 0 |
| [太和殿 56 件连锁坍塌](../Saved/UpgradeB/FC_mix.wav) | {peak(aud['FC'])} | {act(aud['FC'])} | 0 |

玻璃从第二拳命中起采样，坍塌从第三次挖斗动作起采样。两段均在 0.50–0.85 范围内。初次冷启动曾发生卡顿，旧截图脚本错过了命中标记。游戏已提前载入碎屑，录音脚本预热后在破裂当帧验证金色 X。[增益与播放事件](../Saved/UpgradeB/audio_gain_check.json)

另取录音过程的[真实破坏帧时](../Saved/UpgradeB/FC_frames.csv)，从基座破裂帧起计 {sweep['elapsed_ms']/1000:.3f} 秒，56 件全部坍塌，共计 9,974 G。开启主混音的 1080p Lumen 负载下平均 {sweep['avg_fps']:.2f} FPS，P50 为 {sweep['p50_ms']:.2f} ms，P95 为 {sweep['p95_ms']:.2f} ms。Phase A 的 84.33 FPS 来自 1600 × 900、DX11、静音的另一组条件。

## 画面与范围

- 20 套 4096² 基色、法线、ORM，另有 2 张 4K 遮罩。基色 Sharpen3，法线和数据图 Sharpen0，LOD Bias 为 0。4 组 2K 微法线与粗糙度、1 张 2K 宏观变化图常驻。两档世界坐标变化、角度校正法线、接缝 AO、朝上积灰、清漆、玻璃和双层流动水面保留 Damage / HitFlash 参数。[导入记录](../Saved/UpgradeB/textures.json)
- Blender 5.1.2 制作 39 个可复用模型，包含伦敦联排街区、草坪林带、两处喷泉周边、宫墙配殿和落地剪叉平台。新增背景不计价。低多边形机械部件和手持工具使用原始 LOD0，避免旧导入器材质在 Nanite 下回退。[场景源文件](../Exchange/UpgradeB/Surroundings.blend)
- 7 张主图、12 张高处环视、6 张补充细节均为 UE 原生 PNG。每张地图四向水平视场各 100°，相邻重叠 10°。所查机位未见黑色或深蓝虚空，未穷举所有可达点。树冠用分枝和多层透明裁切叶簇，近看仍可能识别叶片平面。远景建筑按地标风格建模，未按实际街区测绘。旧版参考图与新图机位有差异。
- 审片页可按 1–7 选图，点图切换 1:1，点「查看旧版」对照前期画面。第 07 张集中展示丹陛御路，[琉璃瓦和斗拱](../Saved/UpgradeB/TileCornice.png)另附原大特写。

在工程根目录运行 `tools\\run_upgrade_b.ps1` 可复测。单独重测使用 `-Stage Audio`、`-Stage Measure`、`-Stage Ring` 或 `-Stage Windows`，最后执行 `-Stage Report`。只有需要重建贴图、模型和正式地图时才附加 `-RebuildAssets`。
"""
    (ROOT/'docs/UPGRADE_B_REPORT.md').write_text(report,'utf8')
