"""Run in a dedicated -ExecutePythonScript session. Reopens only the sample map."""
import json
from pathlib import Path
import unreal as ue

lib = ue.DemolitionEditorLibrary
root = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
assets = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
worlds = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
path = "/Game/Demolition/Phase3/Check/L_BridgeCheck"
catalog = assets.load_asset("/Game/Demolition/Data/DA_DemolitionCatalog")
assert catalog and len(catalog.get_editor_property("modules")) == 70
assert len(catalog.get_editor_property("vehicle_meshes")) == 5


def pose(x, y, z, scale=(1, 1, 1)):
    t = ue.Transform()
    t.translation = ue.Vector(x, y, z)
    t.scale3d = ue.Vector(*scale)
    return t


def read_mesh(folder):
    items = [p for p in assets.list_assets("/Game/Demolition/Phase3/" + folder)
             if str(assets.find_asset_data(p).asset_class_path.asset_name) == "StaticMesh"]
    assert len(items) == 1, items
    return assets.load_asset(items[0])


existing = assets.does_asset_exist(path)
assert levels.load_level(path) if existing else levels.new_level(path)
world = worlds.get_editor_world()
assert world and world.get_path_name().startswith(path)
case = read_mesh("Case/SM_TestCase")
parts = [read_mesh(f"Case/SM_TestCase_Z{i:02d}") for i in range(1, 5)]
cube = read_mesh("Gauge")
weights = [2500] * 4
ids = ["BM.Calibration.BM_16.0001", "BM.Calibration.BM_16.0002"]


def roots():
    return [a for a in actors.get_all_level_actors() if isinstance(a, ue.DestructibleAssetActor)]


if existing:
    restored = roots()
    assert len(restored) == 2
    assert sorted(str(a.get_editor_property("stable_id")) for a in restored) == ids
    assert sum(len(a.get_editor_property("supported_dependents")) for a in restored) == 1
    assert all(len(a.get_editor_property("spec").get_editor_property("parts")) == 4 for a in restored)
    ue.log("DS_RELOAD_PASS root_count=2 parts=8 edges=1")
for repeat in range(2):
    pair = [lib.spawn_asset(world, catalog, name, "BM_16", pose(230, 0, z), case, parts, weights, [])
            for name, z in zip(ids, (0, 170))]
    assert all(pair) and lib.set_supports(pair[0], pair[1:], 850)
    assert lib.spawn_background(world, "SafetyDeck", cube, pose(0, 0, -50, (20, 20, .5)), True)
    assert lib.spawn_player_start(world, pose(0, 0, 94))
    assert lib.spawn_work_pad(world, 0, pose(0, 0, 0), False)
    assert lib.spawn_excavator_start(world, 0, pose(0, -450, 0))
    assert len(roots()) == 2
    assert len([a for a in actors.get_all_level_actors() if isinstance(a, ue.DemolitionWorkPad)]) == 2
assert lib.save_level(world, path)
report = {"map": path, "reopened": existing, "repetitions": 2, "roots": 2, "parts": 8, "pads": 2, "passed": True}
(root / "Saved/Phase3/level.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
ue.log(f"DS_LEVEL_PASS reopened={existing} two assemblies, no duplicate actors")
