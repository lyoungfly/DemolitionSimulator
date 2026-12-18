"""Import the 5.1 workshop, preserving the existing map and career bakes."""
import unreal as ue
from pathlib import Path
import json
root=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
folder='/Game/Demolition/Equipment'
src=root/'Exchange/Equipment/UpgradeA'
lib=ue.DemolitionEditorLibrary
assets=ue.get_editor_subsystem(ue.EditorAssetSubsystem)
edit=ue.MaterialEditingLibrary
def store(obj):
    assert obj and lib.save_asset(obj),obj
    return obj
def load(path):
    a=assets.load_asset(path)
    assert a,path
    return a
def tex(name,kind):
    a=lib.import_texture(str(src/'Textures'/('T_'+name+'.png')),folder+'/Textures',kind)
    assert a,name
    a.set_editor_property('never_stream', True)
    return store(a)
base='/Game/Demolition/Landmarks/Materials/'
custom={}
if 'GearOnly' in ue.SystemLibrary.get_command_line():
    custom={k:load(folder+'/MI_'+k) for k in ('Twill','Hide')}
    load(folder+'/M_Dust')
else:
    for key in ('Twill','Hide'):
        maps=[tex(key+'_'+k,k) for k in ('BC','N','ORM')]
        custom[key]=store(lib.create_pbr_instance(folder+'/MI_'+key,load(base+'M_Opaque'),*maps,1.0))
    dust=tex('Dust','Mask')
    matpath=folder+'/M_Dust'
    mat=load(matpath) if assets.does_asset_exist(matpath) else ue.AssetToolsHelpers.get_asset_tools().create_asset('M_Dust',folder,ue.Material,ue.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property('blend_mode',ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('shading_model',ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('two_sided',True)
    def node(cls,x,y,**kw):
        obj=edit.create_material_expression(mat,cls,x,y)
        for k,v in kw.items(): obj.set_editor_property(k,v)
        return obj
    sample=node(ue.MaterialExpressionTextureSample,-660,180,texture=dust,sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
    opacity=node(ue.MaterialExpressionScalarParameter,-670,470,parameter_name='Density',default_value=.45)
    mul=node(ue.MaterialExpressionMultiply,-250,250)
    tint=node(ue.MaterialExpressionVectorParameter,-340,-50,parameter_name='Tint',default_value=ue.LinearColor(.57,.49,.39,1))
    assert edit.connect_material_expressions(sample,'R',mul,'A')
    assert edit.connect_material_expressions(opacity,'',mul,'B')
    assert edit.connect_material_property(mul,'',ue.MaterialProperty.MP_OPACITY)
    assert edit.connect_material_property(tint,'',ue.MaterialProperty.MP_EMISSIVE_COLOR)
    edit.recompile_material(mat)
    store(mat)
report={}
for row in json.loads((src/'workshop.json').read_text()):
    p=root/'Exchange'/row['source']
    materials=[custom[k] if k in custom else load(base+'MI_'+k) for k in row['slots']]
    mesh=store(lib.import_landmark(str(p),folder+'/'+p.stem,materials,[]))
    count=lib.inspect_landmark(mesh,False)
    assert count==row['triangles'],(p,count,row['triangles'])
    report[p.stem]=count
    ue.log('EQUIPMENT_MESH '+p.stem+' '+str(count))
cat=load('/Game/Demolition/Data/DA_DemolitionCatalog')
before=cat.get_editor_property('source_hash')
assert lib.set_equipment_mesh(cat,'Fist',load(folder+'/SM_Fist_R'))
assert lib.refresh_equipment(cat)
assert before==cat.get_editor_property('source_hash') and len(cat.get_editor_property('prototypes'))==230
(root/'Saved/UpgradeA/gear_import.json').write_text(json.dumps(dict(meshes=report,career_hash=before),indent=2),'utf8')
ue.log('UPGRADE_GEAR_IMPORTED '+str(len(report)))
