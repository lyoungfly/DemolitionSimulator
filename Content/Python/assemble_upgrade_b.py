"""Decorate saved formal maps in place. Re-running only replaces DS_Surround components."""
from landmark_common import *
from formal_layout import *
import landmark_common
landmark_common.OUT=ROOT/'Saved/UpgradeB'
out=landmark_common.OUT
data=read(EX/'UpgradeB/sites.json')
report={'process':os.getpid(),'maps':{},'passed':False}
levels=ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
worlds=ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
def setp(obj,**values):
    for k,v in values.items():obj.set_editor_property(k,v)
def scene_trans(r):
    u,v,h,a,sx,sy,sz=r
    t=ue.Transform()
    t.translation=ue.Vector(100*v,100*u,100*h)
    t.rotation=ue.Rotator(yaw=90-a).quaternion()
    t.scale3d=ue.Vector(sx,sy,sz)
    return t
def decorate(code):
    package_name=map_package(code)
    check(levels.load_level(package_name),package_name)
    world=worlds.get_editor_world()
    items=actors.get_all_level_actors()
    targets={str(get(a,'stable_id')) for a in items if isinstance(a,ue.DestructibleAssetActor)}
    check(targets=={r['stable_id'] for r in read(EX/code/'level.json')['instances']},code+' signed ids')
    old=[a for a in items if 'DS_Surround' in map(str,get(a,'tags'))]
    if old:check(actors.destroy_actors(old),'remove previous non-priced surroundings')
    items=actors.get_all_level_actors()
    def add(cls,pos,label,rot=ue.Rotator()):
        a=actors.spawn_actor_from_class(cls,ue.Vector(*pos),rot)
        a.set_actor_label(label)
        setp(a,tags=['DS_Surround'])
        return a
    def component(cls):
        entries=[a.get_component_by_class(cls) for a in items if a.get_component_by_class(cls)]
        check(len(entries)==1,str(cls))
        return entries[0]
    for a in items:
        if not isinstance(a,ue.StaticMeshActor):continue
        c=a.static_mesh_component
        if c.static_mesh.get_name()=='SM_Fountain':
            jets=[i for i in range(c.get_num_materials()) if c.static_mesh.get_material(i).get_name()=='MI_SKYLIT']
            check(len(jets)==1,'fountain nozzle slot')
            c.set_material(jets[0],load(material_path('JET')))
        if c.static_mesh.get_name() in ('SM_Elm','SM_Boxwood','SM_FlowerRing'):
            a.set_actor_hidden_in_game(True)
            c.set_visibility(False)
            c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        if 'DS_ElevatedDeck' in map(str,get(a,'tags')):
            a.set_actor_hidden_in_game(True)
            c.set_visibility(False)
    sky=component(ue.SkyLightComponent)
    sky.set_intensity(1.08)
    sky.set_real_time_capture(True)
    sun=component(ue.DirectionalLightComponent)
    sun.set_world_rotation(ue.Rotator(pitch={'BM':-36,'WH':-35,'FC':-33}[code],yaw={'BM':32,'WH':-38,'FC':43}[code]),False,True)
    setp(sun,use_temperature=True,temperature=6110.,contact_shadow_length=.066,light_source_angle=1.42,
         light_source_soft_angle=.23,indirect_lighting_intensity=1.14)
    sun.set_light_color(ue.LinearColor(1.,.985,.963,1.))
    sun.set_intensity(8.25)
    fog=component(ue.ExponentialHeightFogComponent)
    fog.set_fog_density(.026)
    fog.set_start_distance(2600.)
    fog.set_fog_max_opacity(.994)
    fog.set_volumetric_fog(True)
    fog.set_fog_height_falloff(.195)
    fog.set_fog_inscattering_color(ue.LinearColor(.45,.58,.72,1.))
    setp(fog,volumetric_fog_distance=10400.)
    air=component(ue.SkyAtmosphereComponent)
    setp(air,rayleigh_scattering_scale=.035,mie_scattering_scale=.0048,mie_anisotropy=.79)
    pp=add(ue.PostProcessVolume,(0,0,0),'B | Film / bounded exposure')
    settings=get(pp,'settings')
    for k,value in dict(auto_exposure_min_brightness=-.27,auto_exposure_max_brightness=2.36,auto_exposure_bias=.31,
         auto_exposure_speed_up=5.,auto_exposure_speed_down=4.,bloom_intensity=.22,vignette_intensity=.195,
         film_slope=.88,film_toe=.52,film_shoulder=.26,film_black_clip=0.,film_white_clip=.04,
         color_contrast=ue.Vector4(1.,1.,1.,1.036),motion_blur_amount=0.).items():
        setp(settings,**{'override_'+k:True,k:value})
    setp(pp,unbound=True,priority=1.,settings=settings)
    lamps=[a for a in items if a.get_actor_label().startswith('Gallery_Fill_')]
    check(len(lamps)==len(FILLS[code]),'fill fixtures')
    for a in lamps:
        pt=a.get_component_by_class(ue.PointLightComponent)
        p=a.get_actor_location()
        exterior=(code in ('BM','WH') and p.x<5000) or (code=='FC' and p.x<-1650)
        setp(pt,use_temperature=True,temperature=4800. if code=='BM' else 3540. if code=='WH' else 3270.)
        pt.set_light_color(ue.LinearColor(1.,.968,.912,1.))
        pt.set_source_radius(40.)
        pt.set_intensity(4. if exterior else 22. if code=='WH' else 38. if code=='BM' else 31.)
    spot=[]
    if code=='BM':
        spot=[((26835,y,698),(27205,y,125),72.,4040.) for y in [-164,67,-684,663]]
        spot+=[((14400,y,1120),(15570,y,415),145.,5150.) for y in (-1150,1150)]
    if code=='WH':
        spot=[((27000+x,0,596),(27000+x,0,38),64.,3280.) for x in (-750,0,750)]
        spot+=[((21956,0,476),(22291,0,76),77.,3350.),((21598,0,317),(21485,0,85),35.,2560.)]
    if code=='FC':
        spot=[((-470,y,1790),(191,0,1090),218.,3240.) for y in (-283,283)]
        spot+=[((65,y,1620),(122,y,1010),93.,3430.) for y in (-505,505)]
    for j,(p,q,power,temp) in enumerate(spot):
        a=add(ue.SpotLight,p,'B | Accent %02d'%j,ue.MathLibrary.find_look_at_rotation(ue.Vector(*p),ue.Vector(*q)))
        s=a.get_component_by_class(ue.SpotLightComponent)
        s.set_mobility(ue.ComponentMobility.MOVABLE)
        setp(s,use_temperature=True,temperature=temp,cast_shadows=False,inner_cone_angle=18.,outer_cone_angle=39.,
             intensity_units=ue.LightUnits.CANDELAS,attenuation_radius=2050.,source_radius=13.,intensity=power)
    added={}
    for name,rows in data['sites'][code].items():
        m=load(BASE+'/UpgradeB/SM_'+name)
        group=check(lib.plant_site(world,'B_'+code+'_'+name,m,[scene_trans(r) for r in rows],name.endswith('Apron')),name)
        added[name]=len(rows)
    check(lib.save_level(world,package_name),code+' save')
    report['maps'][code]={'map_sha256':digest(ROOT/'Content'/ (package_name[6:]+'.umap')),'ids':len(targets),
        'groups':added,'instances':sum(added.values()),'spots':len(spot),'fills':len(lamps)}
    write('assembly.json',report)
    ue.log('DSB_SAVED '+code)
for code in MAPS:decorate(code)
report['passed']=True
write('assembly.json',report)
ue.log('DSB_ASSEMBLY_PASS')
