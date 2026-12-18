"""UE 5.9 headless PCM import and package readback."""
import unreal as ue
from pathlib import Path
import json, os
root=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
src=root/'Exchange/Audio'
folder='/Game/Demolition/Audio'
assets=ue.get_editor_subsystem(ue.EditorAssetSubsystem)
manifest=json.loads((src/'manifest.json').read_text())
assets.make_directory(folder)
jobs=[]
for r in manifest:
    task=ue.AssetImportTask()
    for k,v in dict(filename=str(src/(r['name']+'.wav')), destination_path=folder,
                    automated=True, save=False, replace_existing=True, replace_existing_settings=True,
                    factory=ue.SoundFactory()).items():
        task.set_editor_property(k,v)
    jobs.append(task)
ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks(jobs)
rows=[]
for r,job in zip(manifest,jobs):
    path=folder+'/'+r['name']
    obj=assets.load_asset(path)
    assert isinstance(obj,ue.SoundWave) and job.get_objects(),path
    obj.set_editor_property('looping',r['loop'])
    assert assets.save_loaded_asset(obj,False), path
    rows.append(dict(package=path,cls=obj.get_class().get_name(),loop=obj.get_editor_property('looping')))
(root/'Saved/UpgradeA/audio_import.json').write_text(json.dumps(dict(pid=os.getpid(),engine=ue.SystemLibrary.get_engine_version(),assets=rows),indent=2),'utf8')
ue.log('UPGRADE_AUDIO_IMPORTED '+str(len(rows)))
