"""Run with UnrealEditor-Cmd -run=pythonscript. No asset writes."""
import json
import sys
from pathlib import Path
import unreal as ue

root = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
out = root / "Saved/Phase3"
out.mkdir(exist_ok=True, parents=True)
symbols = (
    "DemolitionEditorLibrary DestructibleAssetActor DemolitionExcavatorPawn "
    "DemolitionGameMode DemolitionCharacter DemolitionPlayerController DemolitionPlayerState "
    "DemolitionTrackMovement DemolitionWorkPad DemolitionCatalog DemolitionSaveGame "
    "DemolitionSaveSubsystem DemolitionWorldSubsystem DemolitionEconomyComponent "
    "AssetSpec EquipmentSpec RootProgress AssetToolsHelpers EditorAssetSubsystem "
    "EditorActorSubsystem UnrealEditorSubsystem LevelEditorSubsystem AssetImportTask"
).split()
functions = (
    "import_static_mesh import_texture ensure_collision create_master_material create_pbr_instance "
    "bind_material build_catalog bake_data_table set_equipment_mesh spawn_asset set_supports "
    "spawn_background spawn_work_pad spawn_player_start spawn_excavator_start save_asset save_level"
).split()
lib = getattr(ue, "DemolitionEditorLibrary", None)
data = {
    "engine": ue.SystemLibrary.get_engine_version(), "python": sys.version,
    "classes": {name: hasattr(ue, name) for name in symbols},
    "methods": {name: callable(getattr(lib, name, None)) for name in functions},
}
for symbol, present in data["classes"].items():
    ue.log(f"DS_CLASS {symbol} = {present}")
for method, present in data["methods"].items():
    ue.log(f"DS_API {method} = {present}")
data["passed"] = all(data["classes"].values()) and all(data["methods"].values())
(out / "reflection.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
if not data["passed"]:
    raise RuntimeError(f"Missing reflected APIs, found {dir(lib)}")
ue.log(f"DS_REFLECTION_PASS classes={len(symbols)} methods={len(functions)} engine={data['engine']}")
