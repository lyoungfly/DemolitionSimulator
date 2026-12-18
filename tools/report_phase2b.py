"""Create the project-local review record after a successful full disk validation."""
from pathlib import Path
from collections import Counter
from datetime import date
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'Exchange'
DOC=ROOT/'docs'
def read(p):return json.loads(p.read_text('utf8'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
v=read(EX/'validation.json')
assert v['status']=='PASS' and len(v['renders'])==12 and v['blender_import']['samples']>=11
catalog=read(DOC/'MODULE_CATALOG.json')
levels={k:read(EX/k/'level.json') for k in ('BM','WH','FC')}
wh,fc=levels['WH'],levels['FC']
e=v['economy']
a=v['assembly']
inv=read(EX/'file_inventory.json')
out=[]
add=out.append
add(f"""# Phase 2B　白宫与太和殿

{date.today().isoformat()}　｜　[进入审图页](../renders/phase2/review.html)　｜　[校验结果](../Exchange/validation.json)　｜　[逐文件几何和 SHA-256](../Exchange/file_inventory.json)　｜　[原生回读](../Exchange/Calibration/blender_import.json)

**自动校验通过，七张新图待导演审看。** Blender {v['blender_import']['blender']} 后台构建，EEVEE 每机位 36 次采样，AgX，交付尺寸 1600 × 900。审图页默认从 B1 开始，A1 至 A5 保留上一阶段的图。方向键翻页，空格开关实景对照，点击查看原图。

## 七张验收图

|画面|参考和取景说明|
|---|---|""")
shots=[
 ('白宫南廊','WH01。弧形六柱、退入柱后的杜鲁门阳台、双曲梯、栏杆、屋顶旗杆和草坪喷泉。'),
 ('白宫北廊','WH02。前排四柱与侧返四柱，素面山花、扇形亮窗及交替实心窗冠。'),
 ('白宫室内','WH03、WH06、WH04、WH07。四个独立机位分别看三高窗、桌面与双柜、对墙壁炉和东厅三灯。WH05 对应的大厅与横厅在 Hall 展景。'),
 ('太和殿正面','FC01。广场中轴看三台、云龙御路、十一开间、重檐与两端大吻。'),
 ('翘角、斗拱与殿名','FC03、FC04。右起骑凤仙人，依次十兽，左端垂兽另计。下排为多挑斗拱与和玺彩画，以及竖匾正面。'),
 ('宝座与铜器','FC02、FC05、FC06。左侧为升座台中轴，右上仰视藻井。右下按同一米制比例临时并列铜鹤、铜龟和铜鼎，未增加关卡实例。'),
 ('完整态与爆炸态','水晶吊灯、坚毅桌、下檐瓦区 F03、栏板、铜鹤、宝座。每对左完整、右分区，两态同倍率，六组各自取景。')]
for i,((label,text),r) in enumerate(zip(shots,v['renders'][5:],strict=True),1):
    name=r['name']
    assert digest(ROOT/'renders/phase2'/name)==r['sha256']
    add(f'|[B{i}　{label}](../renders/phase2/{name})|{text}|')
add("""
所有验收机位均读取已导出的 GLB。复合图由各机位的原始像素直接拼版。实景照片只在审图页作为对照。完整关卡使用 level.json 装配，预切模型保留父件坐标，爆炸距离仅用于审图。

## 实例、文件和估值

|关卡|类别|唯一计价根|满额美元|金币|完整原型含变体|预切 GLB|静态文件含工作台|GLB 合计|
|---|---:|---:|---:|---:|---:|---:|---:|---:|""")
for code in levels:
    s=e['levels'][code]
    m=a['levels'][code]
    count=sum(key.startswith(code+'/') for key in inv)
    assert count==m['prototypes']+m['zones']+m['static_files']
    add(f"|[{code}](../Exchange/{code}/level.json)|{s['types']}|{s['instances']}|${s['usd']:,}|{s['gold']:,} G|{m['prototypes']}|{m['zones']}|{m['static_files']}|{count}|")
static=sum(q['static_files'] for q in a['levels'].values())
add(f"""|**合计**|**{e['types']}**|**{e['instances']:,}**|**${e['usd']:,}**|**{e['gold']:,} G**|**{a['prototypes']}**|**{a['zones']:,}**|**{static}**|**{a['prototypes']+a['zones']+static:,}**|

加上装备 9 份和校准 8 份，磁盘实查 **{v['glb_passed']:,} / {v['glb_total']:,}** 份 GLB，错误 {len(v['errors'])} 项。校准小柜的 4 份分区单独统计。校准清单补录了原有的 1.8 米人形。

两关新增 49 类，合计 {len(wh['instances'])+len(fc['instances'])} 个计价根。WH 和 FC 目录各自包含独立原型、变体、分区、静态布景及清单。GLB 按相对路径引用 [共享贴图](../Exchange/Textures/materials.json)，移动资产时请保留 Exchange 的目录结构。共 {v['textures']['materials']} 套材质、{v['textures']['png']} 张共享 PNG，其中本阶段新增 25 套和 80 张 PNG。BC 使用 sRGB，法线采用切线空间 +Y，ORM 对应遮蔽、粗糙度、金属度。

## 场景与接口

- 白宫分四个局部坐标展景。Residence 有 129 件，Oval 有 14 件，East 有 17 件，Hall 有 24 件。屋面带 WH_22 的 B 变体包含旗杆和旗帜。书写用品和座钟通过 support_id 关联桌子与壁炉，支承件移除时的隐藏行为留给引擎实现。
- 太和殿在 Taihe 单一展景中按实尺布置。三台标高 2.71、5.42、8.13 米，柱轴 60.11 × 33.33 米。72 根柱分为 32 根外柱、34 根普通内柱、6 根贴金云龙柱。八处檐角各有一个仙人、十兽和内端垂兽。大吻顶点标高 35.05 米。
- 宝座按规格保留九龙金漆宝座的名称，椅圈按背部七组、两侧各三组雕龙。脚踏和宝座共用计价根。七扇围屏为一套，藻井单独计价。匾额正面朝 −v，已核对实际网格的 UV 横向与竖向，及正面近景。
- 本地坐标为右、内、上，GLB 采用米制 (u,h,−v)，UE 放置采用厘米制 100 × (v,u,h)。每个部件的 asset.json 记录尺寸、材质、哈希和分区引用，parts.json 记录权重、体积、包围盒和凸包代理。每根权重总和为 10,000。计价只查 [目录](MODULE_CATALOG.json)。
- WH 有 {len(wh['backgrounds'])} 个静态布置、{len(wh['workpads'])} 个起点和工作位记录，FC 分别为 {len(fc['backgrounds'])} 和 {len(fc['workpads'])}。全图 {e['tier4_targets']} 个四级目标均有候选工作位，已做名义工作半径检测。

## 检测范围

逐 GLB 校验非空、有限顶点、非退化三角形、法线、闭壳边方向和正体积。检查断面面积、内外材质槽、分区体积、回装包围盒、文件登记、清单计数和估值。全部分区回装的最大包围盒误差为 **{a['max_bounds_error_m']:g} 米**，上限 0.01 米。Blender 原生 glTF 导入抽检 {v['blender_import']['samples']} 份模型和 {read(EX/'Calibration/blender_import.json')['images_loaded']} 张图像，挖掘机验证三组姿态。

造型按照片和规格进行程序化构筑，装饰纹样及风景画为原创近似。宝座、围屏完整件分别为 {next(p['triangles'] for p in fc['prototypes'] if p['type_id']=='FC_21'):,} 和 {next(p['triangles'] for p in fc['prototypes'] if p['type_id']=='FC_22'):,} 个三角形。小龙首减少了曲面细分，保留了须角、五官及透雕。尚未制作简化 LOD 和次级物理碎片。自动检测未覆盖跨壳相交、车辆净空、UE 实际碰撞、行走、破碎物理、计价行为或运行性能。

## 逐类明细

三角形数按单个完整原型统计，分区数按该类全部变体汇总。""")
for c,l in [('WH',wh),('FC',fc)]:
    add(f'\n### {c}\n\n|类型|构件|件数|原型|三角形范围|分区文件|\n|---|---|---:|---:|---:|---:|')
    for m in catalog['modules']:
        k=m['id']
        if not k.startswith(c+'_'):continue
        p=[r for r in l['prototypes'] if r['type_id']==k]
        nums=[r['triangles'] for r in p]
        tris=f'{min(nums):,}'+(f'–{max(nums):,}' if max(nums)>min(nums) else '')
        add(f"|[{k}](../Exchange/{c}/{k}/asset.json)|{m['label']}|{m['count']}|{len(p)}|{tris}|{sum(len(r['zone_weight_bp']) for r in p)}|")
add("""
## 本机复建

在项目根目录用 PowerShell 运行。脚本会临时将 TEMP 和 TMP 指向项目 .tmp，结束后恢复原值。依赖既有 Phase 2A 的共享资产与工具环境。

~~~powershell
# 仅读取现有文件并复核
py -3.11 tools/validate_exchange.py
# 加做 Blender 原生导入并刷新报告
.\\tools\\run_phase2b.ps1 -VerifyOnly
# 使用现有 GLB 重渲染七张图
.\\tools\\run_phase2b.ps1 -RenderOnly
# 复用共享贴图，重新制作 WH、FC、渲染图和检查报告
.\\tools\\run_phase2b.ps1 -ReuseTextures
# 从本阶段的新增贴图开始完整复建
.\\tools\\run_phase2b.ps1
~~~

[白宫生成入口](../tools/build_white_house.py) · [太和殿生成入口](../tools/build_forbidden_city.py) · [贴图](../tools/gen_textures.py) · [渲染](../tools/render_phase2b.py) · [校验](../tools/validate_exchange.py)
""")
(DOC/'PHASE2B_REPORT.md').write_text('\n'.join(out),encoding='utf8')
print('REPORT_OK',v['glb_passed'])
