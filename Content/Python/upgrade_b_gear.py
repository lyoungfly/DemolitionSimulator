"""Use the original LOD0 of rigid tools with Interchange's non-Nanite material chain."""
from landmark_common import *
import landmark_common
landmark_common.OUT=ROOT/'Saved/UpgradeB'
paths={}
for src in (ROOT/'Content/Demolition/Phase3/Gear').glob('*/SM_*/StaticMeshes/SM_*.uasset'):
    path='/Game/'+src.relative_to(ROOT/'Content').with_suffix('').as_posix()
    mesh=load(path)
    settings=get(mesh,'nanite_settings')
    was=get(settings,'enabled')
    if was:
        settings.set_editor_property('enabled',False)
        mesh.set_editor_property('nanite_settings',settings)
        store(mesh)
    check(not get(get(mesh,'nanite_settings'),'enabled'),path)
    mi=[get(m,'material_interface').get_path_name() for m in get(mesh,'static_materials')]
    paths[path]=dict(nanite=False,material_slots=mi,changed=was)
    ue.log(f'DSB_GEAR {path} previous={was} slots={len(mi)}')
check(len(paths)==8 and sum(len(v['material_slots']) for k,v in paths.items() if 'Excavator' in k)==24,'gear usages')
write('gear_usage.json',paths)
ue.log(f'DSB_GEAR_PASS {len(paths)}')
