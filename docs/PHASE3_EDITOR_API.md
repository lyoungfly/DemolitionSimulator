# Phase 3 编辑器桥接与装配约定

本机实测宿主为 UE 5.9.0 CL 61469031，Python 3.13.17。桥接类在 `DemolitionSimulatorEditor`，从 UE 自带 Python 使用 `import unreal as ue` 后取 `ue.DemolitionEditorLibrary`。默认数据资产位于 `/Game/Demolition/Data/DA_DemolitionCatalog`。纯 Runtime 模块不加载编辑器或 Python API。

## 适用范围

- 只在独立的编辑器会话装配。Python 命令行探测用 `-run=pythonscript`。材质重编译要启用渲染，本机已验证 `-AllowCommandletRendering -RenderOffscreen -d3d11 -sm5`。操作关卡用完整的 `-ExecutePythonScript` 会话。
- [反射检查](../Content/Python/phase3_probe.py) 枚举类和方法。[样件烘焙](../Content/Python/phase3_bake.py) 只读装备、校准 GLB 和相应贴图。它读取三座地标的 JSON 分区权重，不导入地标网格。[关卡回读](../Content/Python/phase3_level_check.py) 只处理 `/Game/Demolition/Phase3/Check/L_BridgeCheck`。
- 资产包名使用 `/Game/Demolition/...` 长包名，省略扩展名和点后的对象名。样件脚本拥有对应样件包，会更新其中的生成内容。正式批次应在各自的新目录生成并核对已有对象。函数返回空值或 false 时停止该批次并检查日志。

## 强类型 Python API

|方法|入参和效果|
|---|---|
|`build_catalog`|传入 MODULE_CATALOG.json 的绝对路径、包名。校验 70 类、1,052 件、193,814 G 及分区权重，保存并返回 DemolitionCatalog。保留已有装备网格引用。|
|`bake_data_table`|传入目录、包名、是否为装备表，保存 70 行 AssetSpec 或 4 行 EquipmentSpec。|
|`set_equipment_mesh`|传入目录、节点名、StaticMesh。手持节点为 Fist、WoodenMallet、IronSledgehammer。车体节点为 Chassis、Cab、Boom、Stick、Bucket。完成后 save_asset。|
|`import_static_mesh`|传入 Exchange 内的 GLB 绝对路径、目标文件夹、是否生成简单碰撞。同步返回唯一 StaticMesh。应记录真实返回路径，连同 Interchange 附带材质及纹理一起保存。|
|`ensure_collision`|传入 StaticMesh。复用已有简单碰撞，缺失时执行凸分解并验证形状数量。|
|`import_texture`|传入 Exchange 内的纹理绝对路径、目标目录和 BC、N、ORM 或 Mask。BC 开 sRGB，N 使用法线压缩并按 glTF 约定翻绿，已标记 DirectX 或 NegativeY 的源不重复翻转。|
|`create_master_material`|传入包名和玻璃开关。构建 BaseColor、Normal、ORM、Color、Damage 和 HitFlash，玻璃还使用 Opacity。会重新生成同包的节点图。需调用 save_asset。|
|`create_pbr_instance`|传入包名、父材质、BC、N、ORM 三张 Texture2D 及不透明度，返回 MaterialInstanceConstant。|
|`bind_material`|传入网格、槽名、材质。按 UE 导入后的实际槽名匹配，找不到槽时返回 false。|
|`spawn_asset`|传入编辑器 World、目录、StableId、TypeId、Transform、完整 StaticMesh、分区网格数组、权重数组、局部变换数组。返回 DestructibleAssetActor。权重留空时使用类型默认值，变体须传实际权重。|
|`set_supports`|传入下层 Actor、上层 Actor 数组和正整数冲击伤害。同一上层去重。下层首次归零后触发，残骸追打与读档均不再触发。|
|`spawn_background`|传入 World、唯一 ID、StaticMesh、Transform 和是否阻挡。非实体背景不参与碰撞与计价。|
|`spawn_work_pad`|传入 World、0 到 2 的工作区编号、地面中心 Transform 和是否为车辆工作位。编号依次对应正门广场、室内大厅和高层平台。|
|`spawn_player_start`|传入 World、玩家胶囊中心 Transform。样件平地上使用地表高度加 94 cm。|
|`spawn_excavator_start`|传入 World、工作区编号、地面中心 Transform。车辆实际生成时再校验地面和车体包络。|
|`save_asset`|传入资产对象。调用 EditorAssetSubsystem，返回实际保存结果。|
|`save_level`|传入 World 和关卡包名。只保存编辑器 World，已有的另一张同路径地图会被拒绝。|

## 坐标与物理

Phase 2 的放置记录按 `(u,v,h)` 米。实例位置换成 UE 的 `(100v,100u,100h)` 厘米，再应用场景变换。Interchange 将本批 GLB 的顶点导入为 `(u,-v,h)`，测得 1 米立方体为 100 × 100 × 100 cm，动臂局部包围盒中心 Y 为 −195.87 cm。网格相对项目关节坐标系绕 Z 轴正转 90°。车体可视网格已在运行时修正，铰点不再次旋转。地标装配时把局部旋转合成到实例姿态，避免父子件重复修正。对非等比缩放，先按网格局部轴排列缩放，再换算姿态。

同一构件的预切件使用父坐标系时，传空的局部变换数组即可，不要再次叠加各块质心。每个变体都要按自身 parts.json 的 ZoneId 顺序传入实际网格和合计 10,000 的权重。一个 StableId 只生成一个计价根。桥接按 `Demolition.<ID>` 标签更新，禁止复用手工对象的 StableId。

UE 5.9 拒绝指向 GLB 上级目录的图像 URI。桥接把来源限制到 Exchange/Textures，在 Saved/DemolitionImport 下暂存本次引用，重新写入 JSON 块和长度，直接复制原始 BIN 数据。原 GLB 及贴图不改写。批量导入应先按清单校验来源哈希和唯一文件名。相同输入重复执行时优先读取已保存对象。样件脚本按独立目录复用网格。

## Phase 4 接入点

三张正式地图需分别保存为 `/Game/Demolition/Maps/L_BritishMuseum`、`/Game/Demolition/Maps/L_WhiteHouse`、`/Game/Demolition/Maps/L_HallOfSupremeHarmony`。三者均存在时，启动入口使用正式生涯槽，按记录选择地图。否则入口创建独立练习场，标注练习模式。自动验收总是使用新建的临时练习档。关卡运行数据只引用 Runtime 类及已保存资产。

当前使用预切静态网格刚体。可通过 `prepare_chaos()` 配置隐藏的 GeometryCollectionComponent 和通知开关，准备好烘焙映射后再接入 Chaos 事件。尚未将 Geometry Collection 的物理事件当作发钱依据。正式关卡的全量几何、碰撞、可达性、材质和帧时验证留在后续阶段。
