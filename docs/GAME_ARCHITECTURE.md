# 世界地标拆迁模拟器 · UE 5.9 工程与玩法设计

**Phase 2A 装备价格修订**　｜　2026-12-18　｜　[建模与估值](LANDMARK_SPECS.md) · [参数清单](MODULE_CATALOG.json) · [照片来源](../references/manifest.json)

Phase 2A 的外部资产见 Exchange。以下 UE 命令、类名及数据结构供后续实现，尚未生成 UE 工程或执行引擎装配。

## 1. 玩法与工程边界

首版按 **Windows 单机、第一人称步行、第三人称驾驶、三个独立地图、同档共享钱包** 设计。建筑采用展景式复原，玩家只与场景物件互动。照片中的游客与真实人物不生成角色。玩法强调物件材质、由完整到碎裂的反馈以及工具升级。

选择地图 → 在低层布景用拳头赚取第一笔收入 → 商店升级 → 拆开外层和珍贵内件 → 继续细碎残骸获取余款 → 结算、留场或换图。三个关卡均可作为第一关。任意时刻可回选择页，保存已完成进度。100% 按该地图所有计价根的累计实收达到上限判定，不要求清除场景特效。

- BM 的看点是薄玻璃先裂、石碑后露，网壳和石廊分别响应。WH 从高窗、家具到坚毅桌与东厅吊灯，南北立面保留不同轮廓。FC 从轻质礼器过渡到彩画木作、瓦组、匾额和宝座。不同展景通过游戏菜单或场景切换点相连。
- 每个展景提供独立的可步行地面与设备工作台，工作台是游戏设施。高处有可选择的“高层作业”视点和平台，室内设徒步点，狭小区域不强塞车辆。任何 T4 根至少有一个能容纳车辆且铲斗可达的工作位。平台及碰撞安全底板无价值，隐藏后不得遮断扫掠。装配时按实际工具包络检查可达性，避免完不成最后 1%。
- 一次存档内跨场景保留破坏状态，重新进入不刷新收益。提供独立练习模式，可重置物理但不写入正式钱包。新生涯使用新槽。毁坏度、碎裂度与收入各自显示。

### 1.1 建议结构

```text
DemolitionSimulator.uproject                         未来项目入口
Source/DemolitionSimulator/                        Runtime
  Core/  Character/  Equipment/  Vehicle/  Damage/  Economy/  UI/  Save/
Source/DemolitionSimulatorEditor/                  Editor
  Import/  FractureBake/  Validation/  Tests/
Content/Demolition/
  Maps/  Input/  Blueprints/  Materials/  Data/  UI/  FX/  Audio/
  Landmarks/{BM,WH,FC}/{Meshes,Textures,Collections,Segments}/
  Generated/<batch_id>/                            隔离装配区
Content/Python/                                    编辑器工具，排除运行时打包
ArtSource/  Exchange/                              源资产与交换目录
Saved/ImportReports/  Saved/Automation/             日志、差异和验收截图
```

|模块|依赖与职责|约束|
|---|---|---|
|DemolitionSimulator|基础依赖 Core、CoreUObject、Engine、InputCore、EnhancedInput、UMG。按暴露头文件区分公私依赖。物理使用 PhysicsCore、GeometryCollectionEngine、FieldSystemEngine、ChaosSolverEngine。UI 需要时私有依赖 Slate、SlateCore，特效选 Niagara。|运行时不引用 UnrealEd、Python 或导入器。仅当直接接触底层类型时添加 Chaos 依赖。|
|DemolitionSimulatorEditor|依赖 Runtime、UnrealEd、AssetTools、AssetRegistry、LevelEditor。需要自定义切片时在此接入 FractureEngine、GeometryCollectionEditor，另验插件模块导出可见性。|Editor Target 才载入，编辑器宿主调用标有 UFUNCTION 的桥接函数。导入报告及源文件不作为游戏依赖。|
|项目插件|启用 EnhancedInput、GeometryCollectionPlugin、Fracture、PythonScriptPlugin、EditorScriptingUtilities、Interchange、InterchangeEditor。ChaosVehiclesPlugin 可选，ChaosCaching 仅用于固定演出。|首版履带底盘用自定义移动组件，不把轮式车当履带模拟。启用可选车辆原型后再引用 ChaosVehicles。|

## 2. C++ 类、数据与所有权

|类型 / 基类|核心状态与接口|生命周期和责任|
|---|---|---|
|`ADemolitionGameMode : AGameModeBase`|StartContract、SpawnAtWorkPad、FinishContract|选择地图规则、起点和胜利检查，禁止在蓝图里重复发奖。|
|`ADemolitionPlayerController : APlayerController`|TryEnterVehicle、TryExitVehicle、SetControlMode、OpenShop|唯一控制权入口。持有 HUD、步行 Pawn 弱引用及当前车辆，处理输入上下文和焦点。|
|`ADemolitionPlayerState : APlayerState`|Economy、Equipment、ActiveContractId|挂载钱包和解锁状态。换 Pawn 时保留。跨地图由存档子系统转存和回填。|
|`ADemolitionCharacter : ACharacter`|Camera、手部插槽、BeginSwing、SampleToolSweep、FinishSwing|徒步移动、跳跃、注视高亮、动画通知窗口和工具轨迹。只提交命中候选。|
|`UDemolitionEquipmentComponent : UActorComponent`|OwnedMask、SelectedHandTool、Equip、RequestPurchase|约束购买顺序、重复购买和切换冷却。车辆是解锁项，不装到手部插槽。|
|`ADemolitionExcavatorPawn : APawn`|TrackMovement、CabYaw、Boom、Stick、Bucket、Seat、ExitAnchors、SpringArm|维护占座、履带控制、关节姿态、铲斗扫掠和车辆复位。|
|`UDemolitionTrackMovement : UPawnMovementComponent`|TickComponent、SafeMoveUpdatedComponent、地面检测|移动底盘、支持原地转向与坡面约束。使用扫掠和阻挡滑动，骨骼只显示履带。|
|`ADestructibleAssetActor : AActor`|StableId、TypeId、IntactMesh、GC、SegmentProxy、ApplyDamagePacket、ConsumeBreakEvidence|一个计价根。按需激活完整体、Chaos 或预分段体。子碎片不得注册成有价 Actor。|
|`UDemolitionWorldSubsystem : UWorldSubsystem`|RegisterRoot、ResolveSweep、QueueFracture、ReconcileZones、GetContractTotals|按 StableId 索引逻辑状态及实例变换，验证命中去重、材质门槛、物理预算与延迟回调。无常驻 Actor 的实例也能查账。|
|`UDemolitionEconomyComponent : UActorComponent`|ApplyProgress、TrySpend、Ledger、WalletGold、OnPayout|在游戏线程按 §4 计算累计差额，原子记账。只接受进度证据，禁止上游提供任意奖励数。|
|`UDemolitionSaveSubsystem : UGameInstanceSubsystem`|LoadSlot、RequestSnapshot、RestoreContract、Migrate|跨地图传递档案，序列化 `UDemolitionSaveGame : USaveGame`。存储逻辑状态，避免保存裸指针或 Chaos 内部句柄。|
|`UDemolitionHUDWidget : UUserWidget`|BindPlayerState、ShowTarget、ShowTool、ShowVehicle、OnWalletChanged|只订阅事件。目标条、剩余潜在收入、工具与门槛、购买提示和车辆仪表分区显示。|
|`UDemolitionCatalog : UPrimaryDataAsset`|类型行、工具行、材质和破碎配置、软引用|由编辑器把已校验的 JSON 转为强类型数据。运行时按地图异步加载，缺失关键资产时拒绝进入正式关卡。|

### 2.1 数据合同

|结构|必需字段和不变量|
|---|---|
|FAssetSpec|`TypeId, MaxHP, MinTier, ValueGold:int64, Profile, MaterialSlots, ZoneWeights, IntactMesh, Collection, Parts`。ValueGold > 0，MaxHP > 0，权重总和 10,000。原始美元字段只做导入校验。|
|FEquipmentSpec|`ToolId, Tier, PriceGold, BaseDamage, ReachCm, RadiusCm, ImpulseKgCmPerS, CooldownS, SweepMode, Animation`。Tier 对应唯一穿透等级。|
|FDemolitionImpact|`RunId, SwingId:uint64, InstigatorId, StableId, ZoneHint, HitPoint, Direction, ToolId, MinDistanceCm, PhysicsEpoch`。伤害由目录复算。|
|FRootProgress|`StableId, LostHP, ZoneStage[], D_bp, F_bp, PaidGold:int64, LastRevision, Epoch, ContentHash`。D、F 取 0…10,000。ZoneStage 用 0/1/2 表示附着、粗分离、终级分离。|
|FProgressDelta|`RunId, StableId, Revision, D_bp, F_bp, DeltaGold, Cause`。写账后广播，供 HUD、音效、目标与存档使用。|

`StableId = Map.Scene.TypeId.Ordinal`，例如 `BM.Exhibit.BM_13.0001`。Ordinal 在资产清单中固化。编辑器 GUID、数组下标、实例批次索引与 Geometry Collection 骨编号均不得作为跨版本存档键。把 `TypeId + Variant + BakeHash + TransformIndex` 映射到 ZoneId、LeafId 的表与烘焙结果一起发布。GC 重新烘焙后旧表失效。

## 3. 命中、Chaos 与分段回退

### 3.1 命中流水线

1. Enhanced Input 开始挥击，分配单调递增 SwingId。仅在动画有效窗口内，沿上帧到本帧的拳面、槌头或铲尖套接点做连续扫掠。位移大于一半工具半径时插值。首个阻挡面后方的物件不受本次直接命中，玻璃未破前后面的展品受保护。
2. 建项目查询通道 `DemolitionTrace`。完整体和可追打的大块响应，纯装饰、人物自身、驾驶舱及已结算细屑忽略。对 `(RunId,SwingId,StableId)` 去重，在首个有效采样批次取最近候选，同一次挥击跨帧、跨形状、跨 GC 叶子只扣一次 HP。首触立即兑现，后续样本只用于视觉。
3. 每次打击先校验当前模式、所有权、有效窗口、距离、遮挡和穿透。若 `Tier < MinTier`，只播放受阻音、火花或扬尘并显示所需工具，不扣 HP、不给应变或冲量、不发奖。否则主目标取满伤，次目标取 `round(BaseDamage × (1−0.70×clamp(d/R,0,1)))`，d 为到最近表面的厘米距离。范围外为 0，次目标也逐个验遮挡。单次目标上限 1 / 2 / 4 / 10，排序由距离再到 StableId。
4. 在游戏线程提交 LostHP，按 30%、65%、100% 三个阈值分别触发裂纹、粗分离、整体失效。跨越多个阈值时按顺序处理。本体 HP 归零仍保留粗块的追打交互。掉落物二次碰撞只做音效与运动，未经过逻辑门槛的相邻根不能因散落碎屑发钱。
5. 同步更新 D 并发一次累计差额。物理步结束后汇总新分区证据，更新 F 再发差额。所有 HUD 浮字在 100 ms 窗口内合并，统计按账本原始事务计算。软切换关卡前停止接收新挥击。

### 3.2 两种物理实现共用一份进度

**完整 → 裂纹 → 大块 → 小块 → 休眠 / 回收**。区级允许不同进度。休眠和视觉回收与已付金额无关。

- 完整态大量重复件使用 ISM/HISM，保存批次索引到 StableId 的双向表。命中时先取世界变换，按实例移除策略修正换位索引，再原位提升为可破坏 Actor。交接帧只能有一个查询碰撞源。唯一展品可常驻 Actor，禁用空闲 Tick。
- **Chaos 路径。** 对已烘焙的 Rest Collection 建独立组件实例，预设层级 `Root → Zone → Leaf`，禁止运行时改共享资产。按引擎约定初始化 SetRestCollection、SetDamageThreshold、SetNotifyBreaks(true)、SetNotifyCrumblings(true,true)，绑定 OnChaosBreakEvent 和 OnChaosCrumblingEvent。需要时先在关卡设置启用 solver 的对应事件，检查过滤条件。触发碎裂前先订阅，组件归池解绑并增加 Epoch。使用受控应变，关闭未经玩法校验的碰撞自伤传播。
- 只对当前有效 GC 查询返回的 `Hit.Item` 调用 `ApplyExternalStrain(ItemIndex, HitLocation, RadiusCm, Depth, PropagationFactor, Strain)`。完整静态网格首次提升时须重做局部命中。初值 Depth=0、PropagationFactor=0，目标层应变为该层阈值的 1.10 倍，调试时通过逐层样件确定阈值数组与层级索引。无有效 Item 时重查或走分段回退，不把骨序号和 Hit.Item 混用。应变是引擎内的调参量，HP 是游戏逻辑量。
- `FChaosBreakEvent.Index` 经烘焙表解析。`FChaosCrumblingEvent.Children` 是可选的释放子项。无效索引、旧组件 Epoch、过期 RunId 及重复叶子丢弃。父簇释放只证明粗分离，不能直接视为全部子叶细碎。按已释放子项集合存位图，两个事件通道归并后只升不降。逻辑线程结合授权的阶段上限确认进度，超前的模拟结果延后核对。
- **分段路径。** 无 GC、超预算或细长薄片难以稳定模拟时，使用预切网格、局部变换和简化凸包。先隐藏母簇并关闭其碰撞，再原位生成子件。激活成功回传相同的 Zone / Leaf 证据。大块接受带方向冲量，小片使用短寿命粒子，不逐粒计价。若 Chaos 在授权后 0.5 s 未给足证据，先查当前状态，再只补未确认区域的预切结果，停掉旧代理并递增 Epoch。两路径都不可用时保留原阶段并记录错误，不能凭超时付满。
- **残骸可达性。** 65% 时仅让接触区粗分离。100% 时所有未分区块进入粗分离队列，尚未细碎的每个区都有可选粗块。继续以足够等级命中粗块，激活其叶片，只有该区全部必需叶片释放才升至 2。命中后粗块越界、落空或被清理时，用最近回收台的静态残块代理承接同一个 ZoneId。提供“集中残骸”交互聚集未完区域，不改变 D、F 或收入。物理 LOD 和回收不会导致收益永久丢失。
- 低设备基准可直接用分段物理。外观裂纹用材质参数驱动，玻璃先显放射纹，木料有顺纹纤维，石材露新断面，金属掉漆再分件。大块撞击声按冲量分档，同一物件 100 ms 内合并同类声源，轻尘和玻璃亮片均不干预瞄准。

参考 [Epic 破坏系统概览](https://dev.epicgames.com/documentation/en-us/unreal-engine/destruction-overview)、[Geometry Collections](https://dev.epicgames.com/documentation/en-us/unreal-engine/geometry-collections-user-guide)、[层级聚类](https://dev.epicgames.com/documentation/en-us/unreal-engine/cluster-geometry-collections-user-guide-in-unreal-engine) 与 [Chaos Fields](https://dev.epicgames.com/documentation/en-us/unreal-engine/chaos-fields-user-guide-in-unreal-engine)。

<a id="economy"></a>
## 4. 经济、升级与存档

### 4.1 结算算法

使用整数金币 G 和万分位，展示美元按 G × 10。设计权重为本体破坏占 75%，细碎加成最多占 25%。单件总额越大，相同进度下收益越高。公式只对单件累计值取整，每击仅发差额。

```text
H = MaxHP
LostHP = clamp(previousLostHP + validDamage, 0, H)
D_bp = floor(10000 * LostHP / H)
ZoneStage[z] = max(oldStage[z], confirmedStage[z])        # 0 / 1 / 2
F_bp = floor(sum(Weight_bp[z] * ZoneStage[z]) / 2)        # 权重合计 10000
TargetG = (ValueGold * D_bp * (30000 + F_bp)) // 400000000
DeltaG = max(0, TargetG - PaidGold)
PaidGold = max(PaidGold, TargetG)
WalletGold += DeltaG
```

等价设计曲线为 `V × D × (0.75 + 0.25 F)`，实现按上述整数式执行，`//` 表示向下整除。所有乘法先提升到 int64。导入时拒绝 V 大于 `INT64_MAX // 400000000`。权重按封闭体体积、薄片面积预分配，舍入余数用最大余数法补足，余数相同时按 ZoneId 排序。粗分离记该区权重的一半，终级分离记全部。整个区的粒子数、接触次数、掉帧和特效 LOD 均不进入公式。D=0 时 F 单独变化也不发钱。D=100% 而所有区仅粗分离时 F=50%，将支付上限的 87.5% 向下取整。

**验算。** BM_13 满额 5,200 G，最大 1,100 HP，示例采用四个等权区。下表使用精确注入的测试状态，与武器单击伤害解耦。

|事件|D|F|累计 G|新付 G|累计游戏美元|
|---|---:|---:|---:|---:|---:|
|木槌低于门槛|0%|0%|0|0|0|
|累计损失 550 HP，未分离|50%|0%|1,950|1,950|19,500|
|本体归零，四区粗分离|100%|50%|4,550|2,600|45,500|
|其中二区细碎|100%|75%|4,875|325|48,750|
|重复回调或读档重播|100%|75%|4,875|0|48,750|
|最后两区细碎|100%|100%|5,200|325|52,000|

BM_12 柜满额 90 G 另计。即使摔碎时同时收到多条子件事件，整套柜与碑最高仍为 5,290 G。手动改换工具或上下车不改变上限。

### 4.2 防重复与存档

- 正式档案含 `SchemaVersion, RunId, CatalogHash, CommitSeq, WalletGold, OwnedMask, SelectedHandTool, CurrentMap, SpawnPad, VehiclePose, EntriesByStableId`。每项保存 LostHP、ZoneStage、必要叶子位图、PaidGold 和 Revision。整图初始载入不批量写未命中项。玩家、车辆和倒计时在安全工作位恢复，不尝试复现飞行中的每一块。
- 交易仅在游戏线程提交。按 `RunId + StableId + Revision` 校验，先算新余额和新状态，再同一事务写入钱包、账本和 CommitSeq。存档时冻结同一序列的完整快照，采用两个轮换槽、校验和与最高有效序号。后台保存单飞，期间新改动合并到下一份快照。购买、换图与退出必须等待最后一笔确认，失败保留上一有效槽并显示重试。
- 卸载世界时清理委托、关闭旧 Epoch。读档先载账本，再按 ZoneStage 还原粗块或破损代理，最后开放碰撞和输入。恢复阶段的物理回调禁止结算。目录哈希变化时使用显式迁移表，未知 ID 隔离并记报告，不以新满额反向扣款。
- 商店按前置级、余额、已购掩码和请求号校验。一笔事务完成扣款与解锁，失败均不改。余额恒等于累计 PaidGold 之和减已购价款，初始为 0。付费与关卡完成度分离，买工具不会降低完成度。

### 4.3 装备表

|级 / 装备|新增售价 美元 / G|基础伤害 HP|穿透与举例|最大触及 / 作用半径|总冲量 kg·cm/s|挥击周期|
|---|---:|---:|---|---|---:|---:|
|1 拳头 Fist|0 / 0|12|P1 薄玻璃、轻摆件|0.85 / 0.10 m|600|0.40 s|
|2 木槌 Wooden Mallet|600 / 60|60|P2 木饰面、陶瓦、灯组|1.20 / 0.24 m|3,000|0.66 s|
|3 铁锤 Iron Sledgehammer|6,000 / 600|180|P3 石雕、厚木、独立铜器|1.55 / 0.42 m|14,000|1.05 s|
|4 挖掘机 Excavator|60,000 / 6,000|850|P4 大型墙柱、重基座、网壳肋组|铲尖工作半径约 7.5 / 1.60 m|220,000|1.80 s|

按级依次解锁，拳头免费，后三档按十倍递增，全部购买共 6,660 G（$66,600）。每级新增支出读取 MODULE_CATALOG.json 的 equipment。高等级可处理低等级件。具体最低级以资产类型为准，结构大小和包覆关系也影响门槛，例如展柜 P1、屋顶玻璃区 P2、雕像 P3、厚石柱 P4。普通工具的触及从手部起算，车载按关节实际扫过位置。冲量为整次挥击的游戏上限，1 N·s 对应 100 kg·cm/s。将各有效块的距离衰减权重归一后分配总量，按质量换算速度增量，限制碎片初速度为 1,200 cm/s。分段刚体用 AddImpulse，GC 采用有效 Item 的速度或局部场，两者不得对同一碎片叠加。纯扬尘不给冲量。

**从零开局的可行性。** 下列路线均按彻底破坏计算，购买可在中间进行。表内是从新档独立启动各图的示例，没有额外任务奖励。

|关卡|买木槌与铁锤的前 660 G|连同此前余额凑足挖掘机的 6,000 G|全购后余款|
|---|---|---|---:|
|BM|8 块导览板 + 12 柜 + 12 组陶器 = 1,000 G。先拆 3 块导览板买木槌。|先破专柜 90 G，再拆石碑 5,200 G 和 1 板浮雕 480 G。|1,000 + 5,770 − 6,660 = 110 G|
|WH|8 格窗 + 12 轻家具 + 3 高窗 = 750 G。先拆 2 格窗买木槌。|坚毅桌 + 2 灯 + 1 胸像 = 6,580 G。|670 G|
|FC|8 供灯 + 4 小礼器 + 3 组槅扇 = 660 G。先拆 3 供灯购木槌，再拆槅扇。|宝座 = 6,800 G。|800 G|

## 5. 输入、上下车和表现

### 5.1 输入映射

使用 Enhanced Input，`IMC_Common` 始终保留，步行与驾驶互斥。UI 置顶，打开商店时取消攻击、制动并清零轴输入。换控制模式前移除旧上下文，忽略已按住的键直到释放，防止 E 在同一帧触发上下车两次。

|状态|操作|结果|
|---|---|---|
|通用|Esc、B、Tab|暂停与存读档、商店、地图进度与工作位。UI 接管时冻结攻击。|
|步行|WASD、鼠标、空格、Shift|移动、视角、跳跃、冲刺。移动速度初值 450 cm/s，冲刺 680 cm/s。|
|步行|1 / 2 / 3 或滚轮、左键|切已购手持工具，左键挥击。锁定窗口内只缓存一次下一工具，收势后切换。|
|步行|4、E|4 在已解锁且空闲时呼叫或标记最近合适工作位的挖掘机。靠近驾驶位按 E 进入。未解锁显示价格和差额。|
|驾驶|W/S、A/D、空格|前后行驶、差速转向、驻车制动。低速可原地旋转。|
|驾驶|鼠标、滚轮、J/L|环绕镜头、调整镜距、上车体左右回转。E 保留给下车。|
|驾驶|I/K、U/O、N/M|动臂升降、斗杆伸收、铲斗内卷与外翻。抬手后停在当前关节角。|
|驾驶|左键、右键、R|执行一次铲斗挥舞、取消后续挥舞并收臂、受困时复位到空闲工作位。|
|驾驶|E|低速且有安全落脚点才下车，恢复上一次手持工具。|

### 5.2 驾驶状态机

1. `OnFoot → EnterPending` 校验所有权、距离驾驶锚 ≤250 cm、视线、座位空闲、车速低于 30 cm/s、无未收势攻击。先占座并缓存角色引用、相机和装备，停止移动、关闭角色碰撞并附到 Seat，隐藏第一人称手臂。控制器 Possess 车辆成功再切 `IMC_Vehicle`，过渡镜头约 0.25 s。失败解除附着、还原碰撞和控制权。
2. `Driving` 底盘上限 350 cm/s、原地偏航 38°/s，限制斜坡并沿地面扫掠。独立回转台 48°/s，连续 yaw。运动层级 `Chassis → Cab → Boom → Stick → Bucket → TipL/C/R`。动臂长 3.80 m、俯仰 −10°…70°，斗杆长 2.65 m、相对俯仰 −135°…−10°，斗尖距铰点 1.05 m、相对卷角 −100°…45°。角速度分别 32、46、75°/s。网格使用一致的铰点和本地旋转轴，先做姿态预测，穿底盘或地面则限制增量。
3. `Driving → Swinging → Driving` 以当前姿势起步，前 0.30 s 轻抬，0.30–1.05 s 下压并卷斗，1.05–1.80 s 缓回。沿铲刃三点采样，只在有效段送一次 SwingId。手动调臂同样碰撞阻挡，需按挥舞键进入伤害窗口。右键只取消未提交部分。达到关节限位时从实际姿势插值，禁止瞬移重置铲斗或隔墙命中。
4. `Driving → ExitPending` 要求结束挥击、车速低于 30 cm/s、制动。依次查左右及后方出口，向下找可走表面并按角色完整胶囊做重叠和路径扫掠。无落点保持驾驶并提示换位。成功后解除附着、重定位、恢复可见性与碰撞、Possess 角色、切映射、释放座位。任何一步失败原子回滚。车辆异常销毁或越界时使用已验证的步行安全点，禁止把角色留在无控制状态。
5. HUD 在准星旁展示目标名称、材质、最低工具、HP、破坏和碎裂两条进度及未收 G。驾驶另显示车速、动臂与斗杆角度、当前作业半径和下车失败原因。背景提示按“受阻、未解锁、未命中”区分。使用事件更新，瞄准探测可限 10 Hz。支持关闭震屏、减少飞屑和重映射按键。

输入依据见 [Epic Enhanced Input](https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine)。车辆可选扩展参见 [Epic 车辆物理概览](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-in-unreal-engine)。

## 6. 场景组织与性能预算

- 三张正式地图 `L_BritishMuseum`、`L_WhiteHouse`、`L_HallOfSupremeHarmony` 外加 `L_Hub`。每张地图按立面、展厅、高层工作区分组加载。加载切换只替换视觉和碰撞代理，逻辑账本持续存活。简化远景无伤害碰撞，进入工具可达范围前先完成代理提升。
- 场景统一带 PlayerStart、步行安全点、车辆工作位、回收台、中性照明基准和检验相机。室内走廊留角色胶囊余量，车辆仅生成在符合底盘包络的工作位。装配报告对所有 StableId 给出一个可交互场景和至少一个合法工具命中样点，不能以自动加钱代替不可达目标。
- 目标机以本机 RTX 4070 SUPER 为验证起点，先在 1920 × 1080、固定画质、关闭动态分辨率和插帧的条件下测。目标 60 fps，单帧预算 16.67 ms。以下均为待测约束。

|对象|正常预算|超过预算时的处理|
|---|---|---|
|破碎激活|同时最多 24 个高精 GC，每帧最多新建 3 个|先处理准星主目标，其他用分段代理，保留同一逻辑分区。|
|物理刚体|局部最多 600 个活动大块，单次最多放出 48 块|静止 2 s 转休眠，远处转静态残块。仍可计价的残骸保留查询代理。|
|小碎屑|可见特效粒子目标 ≤2,500，生命周期 0.4–2.5 s|按距离降低粒子发射，细屑无伤害、无计价、无永久碰撞。|
|距离|0–18 m 精细，18–45 m 简化，45 m 外休眠|切换带 3 m 滞回。角色瞬移前预热目标区，未就绪时不接收伤害。|
|数据与 UI|仅物理证据队列和活跃工具高频更新，存档按事件与定时触发|不为每块瓦、每片玻璃或每一行 HUD 单独开 Tick。|

压力回放包括中庭多区碎裂、东厅三灯相继落地、太和殿瓦面与铜器同时入镜。每场预热 30 s 后采样 90 s，记录 CPU Game / Render、GPU、Chaos 子步、活动刚体数、显存、帧时 P50/P95/P99 和 GC 提升峰值。先比较分段与 GC 账本，再看画质。若 P95 超出 16.67 ms，依次降低透明层、粒子、碎片物理预算和远景 LOD，保留全部计价机会。调试可参考 [Chaos Visual Debugger](https://dev.epicgames.com/documentation/en-us/unreal-engine/getting-started-with-chaos-visual-debugger)。

## 7. 自动导入与编辑器装配

### 7.1 输入清单

Phase 2 输出几何、纹理、预切分件和场景清单。Phase 3 编译出项目类及编辑器桥接后再开始装配。外部 Python 只做清单与文件检查，所有 `unreal` 调用由编辑器宿主执行。完整地图走 `-ExecutePythonScript`，轻量验证可用 `-run=pythonscript -script=...`，后者不保证已经加载地图。

下面是一件展品的数据片段。省略了其他实例、纹理路径和真实哈希，不能把示例当成已生成的资产或可通过校验的正式清单。

```json
{
  "schema": 1,
  "map": "BM",
  "catalog_version": "phase2a-1",
  "prototypes": [{
    "type_id": "BM_13",
    "variant": "A",
    "source": "BM/BM_13/SM_BM_13_A.glb",
    "source_unit": "m",
    "size_wdh_m": [0.757, 0.284, 1.123],
    "pivot": "base_center",
    "slots": ["GD", "GD_Interior"],
    "zone_weight_bp": [2500, 2500, 2500, 2500],
    "parts_manifest": "BM/BM_13/parts.json"
  }],
  "instances": [{
    "stable_id": "BM.Exhibit.BM_13.0001",
    "type_id": "BM_13",
    "variant": "A",
    "scene": "Exhibit",
    "pos_uvh_m": [0.0, 2.0, 0.8],
    "rotation_ue_deg": {"pitch": 0, "yaw": 0, "roll": 0},
    "scale": [1, 1, 1]
  }],
  "backgrounds": [],
  "workpads": []
}
```

正式批次给每个源文件补相对路径、SHA-256、源轴和导出器版本。路径限定在 Exchange 内。变换先做展景局部的轴向换算，再与 SceneToWorld 合成一次。例中位置在无父变换时应为 UE `(200,0,80)` cm。几何导入器负责网格轴与单位，摆放脚本只换算位置。样件必须包含 1 m 方块、标有正面的不对称件、1 张法线凸字贴图与 1 个可碎小柜，防止方块通过而左右翻转或法线相反。

### 7.2 一次批次的顺序

|步骤|操作和接口|失败处理|
|---|---|---|
|01 外部预检|检查 UTF-8、schema、相对路径、文件哈希、贴图、网格闭合、命名、轴向、单位、权重、实例唯一性。按 [参数表](MODULE_CATALOG.json) 重新汇总每关数量和估值。|缺项输出 ID 和文件，不启动正式批次。样件批次明确标记 Sample，不拿全量门槛误判。|
|02 宿主探测|启用插件后重启编辑器。打印引擎补丁号和 Python 版本。检查 AssetTools、EditorAssetSubsystem、EditorActorSubsystem、LevelEditorSubsystem、项目 Actor 类与桥接反射函数。|缺少接口时中止，导出实际反射名。不要偷偷用旧版 EditorLevelLibrary 替换。|
|03 导入|目标为 `/Game/Demolition/Generated/<batch_id>/<Map>`。优先 GLB + Interchange，按资产导入再用清单摆放。以 `AssetImportTask` 设 filename、destination_path、automated=true、replace_existing=false、save=false，交给 `AssetToolsHelpers.get_asset_tools().import_asset_tasks`。|不依赖 destination_name 覆盖 Interchange 命名。用 get_objects 与实际导入对象路径核验类型和数量，空返回即失败。|
|04 纹理与材质|按 `_BC/_N/_ORM/_Mask` 设置 sRGB、法线压缩和 Masks 压缩。创建材质实例，按槽名绑定表面与断面，GL/CR 用透明母材质。|未匹配槽、默认棋盘格、法线翻向、缺 UV 或错误尺寸列为阻断项，输出比对图。|
|05 物理预制|编辑器 C++ 桥接 `UDemolitionBakeLibrary` 将闭合预切件、局部变换、分区与碰撞转为 GC 或分段数据。生成、保存并回读 TransformIndex → Zone/Leaf 映射。为全部样式保留分段备选。|Python 暴露不足时走桥接或预切路径。高精 GC 可降级，缺两种可用实现则拒绝发布。|
|06 关卡|在专用临时地图新建或显式加载，再取 EditorWorld。按 Scene 分组，静态背景与批量件由 `ADemolitionInstanceHost` 管理，英雄件 spawn_actor_from_class。写入 StableId、TypeId、软引用、装配批次标签和变换。|对同一个 ID 只允许一处拥有者，若手工对象同名则停并报冲突。新建场景禁止接管用户未保存的编辑器会话。|
|07 运行数据|把类型、工具、分区、关卡清单转为 DataAsset。建立 Asset Manager 的烹饪规则或主资产标签，包含软引用的分段备份、蒙皮、材质实例和正式地图。|孤立软引用、运行时依赖 Editor 模块、缺 DataAsset 任一项均阻断。|
|08 保存复查|对新资产调用 save_loaded_asset，对当前关卡调用 save_current_level。用第二次干净宿主会话加载临时图，回读清单、包围盒、材质和实例数。另做一次幂等复跑。|失败保留报告和旧批次。验证通过后才切正式地图清单，保留旧批次便于回退。|

**格式策略。** [Epic Interchange 说明](https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-assets-using-interchange-in-unreal-engine) 将 FBX 的部分 Interchange 能力标为实验性，Import Into Level 的格式支持也有限。GLB、FBX、OBJ 均先通过同一尺寸样件验证。FBX 走已验证的资产导入路径，OBJ 补 MTL 与材质清单。避免依赖任一格式自动恢复完整关卡。相同输入哈希与版本复跑应跳过未改资产。发生变化时用新批次包路径，避免覆盖手工内容。生产图只引用验收批次。

### 7.3 编辑器 Python 伪代码

```python
# Phase 3 接口草图。带 project_ 前缀的函数是待实现项目工具。
import unreal as ue

assets = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
worlds = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
tools = ue.AssetToolsHelpers.get_asset_tools()
batch = project_validate_manifest_and_lock()
project_require_clean_isolated_session(batch)

for src in batch.changed_sources:
    job = ue.AssetImportTask()
    for prop, value in {
        "filename": src.absolute_path,
        "destination_path": src.staging_folder,
        "automated": True, "replace_existing": False, "save": False
    }.items():
        job.set_editor_property(prop, value)
    tools.import_asset_tasks([job])
    objects = job.get_objects()  # 使用同步结果栅栏，禁止只等固定秒数
    project_check_import_and_bind(src, objects, batch)
project_bake_gc_or_segments(batch)
project_save_checked_assets(assets, batch)

project_open_or_create_staging_level(levels, batch)
project_require_expected_world(worlds.get_editor_world(), batch)
existing = project_index_owned_ids(actors.get_all_level_actors(), batch)
for record in batch.hero_instances:
    actor = existing.get(record.stable_id)
    if actor is None:
        actor = actors.spawn_actor_from_class(
            batch.asset_actor_class, record.location_cm, record.rotation_ue)
    project_set_properties_and_transform(actor, record)
project_sync_instance_hosts_and_workpads(actors, batch)
project_validate_counts_bounds_and_values(batch)
if not levels.save_current_level():
    raise RuntimeError("Stage map save failed")
project_write_report_and_unlock(batch)
```

完整实现还要在 try/finally 释放批次锁，失败时写明阶段和异常。以独占锁文件和源哈希防止双进程同时装配。默认走同步任务，若选异步，使用完成委托或跨编辑器帧轮询 `is_async_import_complete()`，所有任务结束后再保存。不能在主线程忙等，也不能在脚本返回后遗留待完成回调。保存成功并在新会话回读，才可以输出 `ASSEMBLY_PASS`。进程退出码、报告和错误日志三项一致才判通过。

**未来运行示例**，需要已编译项目、已启用插件以及未来的脚本。Phase 1 没有运行这些命令。

```powershell
$root = (Get-Location).Path
$editor = Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& $editor "$root\DemolitionSimulator.uproject" "-ExecutePythonScript=$root\Content\Python\assemble.py" -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput
if ($LASTEXITCODE -ne 0) { throw 'Editor assembly process failed' }
```

启动方法见 [Epic 编辑器 Python 文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python)。装配报告至少记录 `EngineCL, PythonVersion, BatchId, SourceHash, Created, Updated, Skipped, Errors, AssetTypes, BrokenRefs, SceneBounds, InstanceTotals, MaxGold, Fallbacks, ValidationStatus`。不要把资产导入任务的退出码当成破碎可玩的证明。

<a id="api"></a>
## 8. UE 5.9 本机接口取证

均相对 UE 5.9 的 Engine 根目录。以下为本机 5.9.0 CL 61469031 头文件静态核对，可用作后续代码检索入口。C++ 声明存在不保证 Python 同名暴露或运行时插件已加载。

|文件|已找到的接口|
|---|---|
|`Source/Runtime/Experimental/GeometryCollectionEngine/Public/GeometryCollection/GeometryCollectionComponent.h`|715 ApplyExternalStrain、774 ApplyBreakingLinearVelocity、868 SetRestCollection、1037 SetDamageThreshold、1229 SetNotifyBreaks、1237 SetNotifyCrumblings、1270/1276 两个事件。|
|`Source/Runtime/Engine/Public/Physics/Experimental/ChaosEventType.h`|84 FChaosBreakEvent 包含 Index 和 bFromCrumble，151 FChaosCrumblingEvent 含 Children。|
|`Source/Editor/UnrealEd/Public/AssetImportTask.h`、`Source/Developer/AssetTools/Public/IAssetTools.h`|GetObjects、IsAsyncImportComplete、ImportedObjectPaths、ImportAssetTasks。避免用已弃用的 Result 成员。|
|`Source/Runtime/Interchange/Engine/Public/InterchangeManager.h`|ImportAsset、ImportAssetAsync、ScriptedImportAssetAsync、CreateSourceData。|
|`Source/Editor/UnrealEd/Public/Subsystems/`|EditorActorSubsystem 的 GetAllLevelActors、SpawnActorFromClass，EditorAssetSubsystem 的 SaveLoadedAsset，UnrealEditorSubsystem 的 GetEditorWorld。|
|`Source/Editor/LevelEditor/Public/LevelEditorSubsystem.h`|202 NewLevel、226 LoadLevel、233 SaveCurrentLevel。LoadLevel 的默认未保存变更处理需要特别注意，批处理只开专用干净会话。|

## 9. 分阶段交付门槛

|阶段|执行项|通过条件|
|---|---|---|
|Phase 1 当前|来源、照片、数据和设计复核|三目录照片可解码，来源、许可和 SHA-256 齐全。70 类、1,052 根，总上限 193,814 G，三图从零购买路径可算通。|
|Phase 2 外部资产|样件 → 三个关键展景 → 全量，按建模规格 §6 验收|轴、单位、材质、碰撞代理、封闭切片、分区映射、相机比对及全量清单合格。此阶段不以 UE 截图代替源资产检验。|
|Phase 3 宿主和导入|建立 UE 工程与编辑器模块，按 §7 运行两次样件、一次全量加一次无变化复跑|第二次相同输入生成 0 个重复实例和 0 个新同名包。所有计价根类型、总价、位置、软引用和工作位验证通过。|
|Phase 3 玩法|自动化测试、PIE、Standalone、最终 Windows 包各分开记录|下列测试通过，记录可操作输入、钱包、存读档、物理和性能证据。编译成功、编辑器可运行、打包可玩分别出报告。|

### 9.1 必测用例

- **T01 门槛和去重。** 拳头击 BM_16 两次使 24 HP 归零。木槌击 BM_13 仍为 1,100 HP。铁锤一次被三个碰撞形状同时命中仅减 180 HP，七次有效主命中才归零。柜未破不得隔柜击碑。
- **T02 金额。** 重放 §4 示例，预期累计 `0,1950,4550,4875,4875,5200` G。打乱重复事件、零质量粒子及延迟旧 Epoch 不能多付。所有模板全损都恰好支付目录单价。
- **T03 分段一致。** 对同样的分区状态流分别注入 Chaos、分段与预算回退路径，在每个稳定阶段核对 D、F、PaidGold。模拟一次缺失回调及粗块越界，仍能继续细碎。最终上限不依赖帧率、粒子数量或实际骨片数。
- **T04 升级。** 三地图各从零走通 §4.3。未解锁越级、余额差 1 G、双击购买和重复请求均不得重复扣款。买齐四级后仍可切回拳头。
- **T05 车辆。** 在上车瞬间松键、长按 E、出口全堵、行驶中下车、车体复位、挥击取消和换图条件下验证始终只有一个受控 Pawn、一个有效输入上下文组合、一个钱包。
- **T06 恢复。** 在细碎前、支付后、购买后和存盘写入中断时分别重启进程。钱包、状态和已付金额一致。损坏最新槽必须回退到上一有效槽，并显式提示玩家。
- **T07 视觉与帧时。** 对比规格指定机位，检查柱数、门廊轮廓、网壳无孔洞、上下檐可分、器物比例、玻璃破面和驾驶视野。全量压力回放提交 P95/P99、显存和碎片峰值，不使用平均帧率替代。
- **T08 缺件与重跑。** 故意提供错误单位、重复 StableId、失效 BakeHash、缺法线贴图、越界路径和不可达工作位。每种应阻断正式切换、生成明确错误、保持已验收旧批次可用。
