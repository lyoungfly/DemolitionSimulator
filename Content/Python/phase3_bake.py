"""Bake Phase 3 data, three hand tools and five articulated meshes. No landmark source files."""
import json
from pathlib import Path
import unreal as ue

root = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
lib = ue.DemolitionEditorLibrary
assets = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
data = "/Game/Demolition/Data"
sample = "/Game/Demolition/Phase3"
result = {"imports": {}, "sizes_cm": {}, "saved": [], "new_imports": 0}


def require(value, where):
    if not value:
        raise RuntimeError(f"Phase 3 failed at {where}")
    return value


def stored(asset):
    require(lib.save_asset(asset), f"save {asset}")
    result["saved"].append(asset.get_path_name())
    return asset


def mesh(relative, tag, collision=False):
    base = sample + "/" + tag
    matches = []
    if assets.does_directory_exist(base):
        for path in assets.list_assets(base, recursive=True, include_folder=False):
            if str(assets.find_asset_data(path).asset_class_path.asset_name) == "StaticMesh":
                matches.append(assets.load_asset(path))
    if len(matches) > 1:
        raise RuntimeError(f"Ambiguous mesh directory {base}")
    if matches:
        obj = matches[0]
    else:
        obj = require(lib.import_static_mesh(str(root / "Exchange" / relative), base, collision), relative)
        require(assets.save_directory(base, only_if_is_dirty=True, recursive=True), f"save directory {base}")
        stored(obj)
        result["new_imports"] += 1
    if collision:
        require(lib.ensure_collision(obj), f"collision {relative}")
    result["imports"][relative] = obj.get_path_name()
    ext = obj.get_bounds().box_extent
    result["sizes_cm"][relative] = [round(n * 2, 2) for n in (ext.x, ext.y, ext.z)]
    ue.log(f"DS_SIZE {relative} {result['sizes_cm'][relative]} center={obj.get_bounds().origin} {obj.get_path_name()}")
    return obj


catalog = require(lib.build_catalog(str(root / "docs/MODULE_CATALOG.json"), data + "/DA_DemolitionCatalog"), "catalog")
rows = catalog.get_editor_property("modules")
assert len(rows) == 70
assert sum(row.get_editor_property("count") for row in rows.values()) == 1052
assert sum(row.get_editor_property("count") * row.get_editor_property("value_gold") for row in rows.values()) == 193814
ue.log("DS_CATALOG 70 types / 1052 instances / 193814 G")
cube = mesh("Calibration/SM_Calibration_1m.glb", "Gauge", True)
assert all(abs(v - 100) < .1 for v in result["sizes_cm"]["Calibration/SM_Calibration_1m.glb"])
for node, file_name in {
    "Fist": "Tool_FistGlove", "WoodenMallet": "Tool_WoodenMallet", "IronSledgehammer": "Tool_IronSledgehammer",
    **{n: "Excavator_" + n for n in ["Chassis", "Cab", "Boom", "Stick", "Bucket"]},
}.items():
    asset = mesh(f"Equipment/SM_{file_name}.glb", "Gear/" + node)
    require(lib.set_equipment_mesh(catalog, node, asset), node)
stored(catalog)
for gear in [False, True]:
    table = require(lib.bake_data_table(catalog, data + ("/DT_Equipment" if gear else "/DT_Assets"), gear), "bake table")
    assert len(ue.DataTableFunctionLibrary.get_data_table_row_names(table)) == (4 if gear else 70)
for name in ["SM_TestCase", *[f"SM_TestCase_Z{i:02d}" for i in range(1, 5)]]:
    prefix = "Calibration/Parts/" if "_Z" in name else "Calibration/"
    mesh(prefix + name + ".glb", "Case/" + name, True)
tex = []
for kind in ("BC", "N", "ORM"):
    name = "T_CAL_" + kind
    folder = sample + "/Surface"
    path = folder + "/" + name
    obj = assets.load_asset(path) if assets.does_asset_exist(path) else lib.import_texture(
        str(root / "Exchange/Textures" / (name + ".png")), folder, kind)
    tex.append(stored(require(obj, name)))
masters = {}
for glass in [False, True]:
    suffix = "Glass" if glass else "Opaque"
    master = stored(require(lib.create_master_material(sample + "/Surface/M_" + suffix, glass), "master " + suffix))
    masters[glass] = master
    mi = stored(require(lib.create_pbr_instance(sample + "/Surface/MI_" + suffix, master, *tex, .38), "instance " + suffix))
    if not glass:
        slots = cube.get_editor_property("static_materials")
        require(lib.bind_material(cube, slots[0].get_editor_property("material_slot_name"), mi), "slot binding")
        stored(cube)
# Use the damage-aware masters on the playable calibration case and all its zones.
# The GLB importer may choose different compression for packed maps. Explicitly
# import the three texture roles once, then reuse the same instances across parts.
surfaces = {}
for slot in ("GL", "PA", "IR"):
    maps = []
    for kind in ("BC", "N", "ORM"):
        name = f"T_{slot}_{kind}"
        folder = sample + "/Surface"
        path = folder + "/" + name
        texture = assets.load_asset(path) if assets.does_asset_exist(path) else lib.import_texture(
            str(root / "Exchange/Textures" / (name + ".png")), folder, kind)
        maps.append(stored(require(texture, name)))
    surfaces[slot] = stored(require(lib.create_pbr_instance(
        sample + "/Surface/MI_" + slot, masters[slot == "GL"], *maps, .29), slot))
for relative, asset_path in result["imports"].items():
    if "SM_TestCase" not in relative:
        continue
    obj = assets.load_asset(asset_path)
    for entry in obj.get_editor_property("static_materials"):
        slot = entry.get_editor_property("material_slot_name")
        key = str(slot)
        target = surfaces["IR"] if "Interior" in key else surfaces[key]
        require(lib.bind_material(obj, slot, target), f"bind {slot} on {relative}")
    stored(obj)
result["passed"] = True
(root / "Saved/Phase3/bake.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
ue.log(f"DS_BAKE_PASS meshes={len(result['imports'])} new={result['new_imports']} formal_landmarks=0")
