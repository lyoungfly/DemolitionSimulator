"""Reparent existing MI packages in place. All original slot and fracture references survive."""
from landmark_common import *
import landmark_common
landmark_common.OUT=ROOT/'Saved/UpgradeB'
edit=ue.MaterialEditingLibrary
out=landmark_common.OUT
models=read(EX/'UpgradeB/sites.json')['models']
matdir=BASE+'/Materials/'
Tex=lambda name:load(texture_path(name))
cache={}
for filename in ['T_Bough_BC','T_London_BC','T_London_N']:
    f=EX/'UpgradeB'/(filename+'.png')
    store(check(lib.import_texture(str(f),BASE+'/Textures',filename.split('_')[-1]),filename))
masters={}
for key in ['Opaque','Coat','Landmark_Glass','Water','Leaf']:
    path=matdir+'M_'+key
    ue.log('DSB_GRAPH '+key)
    masters[key]=store(check(lib.create_master_material(path,key in ('Landmark_Glass','Water')),path))
    check(get(masters[key],'blend_mode')==getattr(ue.BlendMode,'BLEND_'+('MASKED' if key=='Leaf' else 'TRANSLUCENT' if key in ('Landmark_Glass','Water') else 'OPAQUE')),key)
    ue.log('DSB_MASTER '+key)
extra={
 'SPRAY':('LEAVES',(.83,.95,.98)),'PINE':('LEAVES',(.41,.64,.66)),'LIME':('LEAVES',(1.11,1.05,.93)),
 'BARK':('OAK',(.32,.45,.48)),'GRASS':('LAWN',(1.19,1.18,.79)),'HEDGE':('LEAVES',(1.6,1.68,1.04)),
 'HILLS':('LAWN',(.56,.73,.9)),'SLATE':('GR',(.25,.28,.32)),
 'PANE':('INK',(1.48,2.13,2.54)),'DRAPE':('PL',(.24,.18,.11)),'LINER':('PL',(.081,.076,.057)),
 'BUTTER':('PL',(1.14,.73,.085)),'CORAL':('PL',(.89,.124,.047)),'ROSE':('PL',(.54,.018,.037)),
 'LONDON':('LS',(1.,1.,1.)),'SOOT':('LS',(.61,.66,.71)),'COURT':('PLAZA',(.53,.61,.68)),
 'JET':('WATER',(1.69,1.54,1.44)),'MIST':('CR',(.87,1.,1.))}
sets=read(EX/'Textures/materials.json')
for key in list(sets)+list(extra):
    src,tint=extra.get(key,(key,(1.,1.,1.)))
    group='Opaque'
    if key in ('TILE','RED','LAC','MA','PARQUET','BRICK','INK','PANE'):group='Coat'
    if key in ('GL','GLAZE','CR','MIST'):group='Landmark_Glass'
    if key in ('WATER','JET'):group='Water'
    if key in ('SPRAY','PINE','LIME'):group='Leaf'
    tex=[Tex('T_'+src+'_'+s) for s in ('BC','N','ORM')]
    if group=='Leaf':tex[0]=Tex('T_Bough_BC')
    if key in ('LONDON','SOOT'):tex[:2]=[Tex('T_London_BC'),Tex('T_London_N')]
    opacity={'GL':.071,'GLAZE':.22,'MIST':.16,'CR':.26,'WATER':.51,'JET':.34}.get(key,.16)
    mi=check(lib.create_pbr_instance(material_path(key),masters[group],*tex,opacity),key)
    def number(p,x):check(edit.set_material_instance_scalar_parameter_value(mi,p,float(x)),key+' '+p)
    def texture(p,x):check(edit.set_material_instance_texture_parameter_value(mi,p,x),key+' '+p)
    if key in ('WS','PA'):tint=(.82,.86,.93)
    if key=='HM':tint=(.92,.966,1.08)
    if key=='GD':tint=(.66,.73,.83)
    if key=='LAWN':tint=(.72,.81,.73)
    if key=='LS':tint=(.84,.86,.91)
    if key=='TILE':tint=(1.1,.96,.8)
    if key=='RED':tint=(.81,.77,.68)
    if key=='GLOW':tint=(1.,.86,.56)
    check(edit.set_material_instance_vector_parameter_value(mi,'Color',ue.LinearColor(*tint,1)),key+' tint')
    mask=EX/'Textures'/f'T_{src}_Mask.png'
    if mask.exists():texture('DetailMask',Tex(mask.stem))
    number('Relief',(.065 if src!='GD' else .018) if mask.exists() else 0)
    number('Glow',{'GLOW':4.2,'SKYLIT':.69,'CR':.31,'MIST':.68,'GL':.006,'SPRAY':.11,'LIME':.12,'PINE':.089,'PANE':.11}.get(key,0))
    number('Weather',.15 if key in ('GD','FLAG','SIGN','GL','CR','GLAZE','MIST','WATER') else 1.34 if key in ('HM','PLAZA','LS','COURT','LAWN') else .78)
    number('TileVariation',float(key=='TILE'))
    if key=='JET':number('Glow',.57)
    number('Mown',1.62 if key=='LAWN' else 0)
    if group not in ('Landmark_Glass','Water'):
        family='Metal' if src in ('STEEL','IR','BR','GOLD','PAT','EDGE','COPPER') else 'Wood' if src in ('OAK','RED','LAC','PARQUET','ASH') else 'CeramicPlaster' if src in ('TILE','PL','CE','WS','POLY','PA','HEXI','INK') else 'Stone'
        texture('MicroNormal',Tex(f'T_Detail_{family}_N'))
        texture('MicroRoughness',Tex(f'T_Detail_{family}_R'))
        number('MicroStrength',.32 if group=='Coat' else .72 if src in ('HM','LS','GD','GR','PLAZA') else .46)
        number('MicroTiling',38 if src in ('PLAZA','LS','PL') else 14 if src in ('MA','TILE','BRICK','GR') else 8)
        number('RoughOffset',{'HM':-.079,'LS':-.043,'PLAZA':-.08,'BRICK':-.13,'PARQUET':-.06,'PANE':-.21,'TILE':.02}.get(key,0))
        if group=='Coat':number('ClearCoat',{'MA':.32,'BRICK':.36,'TILE':.56,'RED':.34,'LAC':.8,'PANE':.81}.get(key,.44))
    else:number('Specular',.64 if group=='Landmark_Glass' else .52)
    edit.update_material_instance(mi)
    store(mi)
    check(get(mi,'parent')==masters[group] and all(edit.get_material_instance_texture_parameter_value(mi,p)==t for p,t in zip(['BaseColor','Normal','ORM'],tex)),key)
    cache[key]=group
    ue.log('DSB_INSTANCE '+key)
write('surfaces.json',cache)
ue.log(f'DSB_SURFACES_PASS {len(cache)}')
