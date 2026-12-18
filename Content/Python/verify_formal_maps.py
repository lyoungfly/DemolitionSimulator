"""Read-only verification. No import, no spawning and no map saves in this process."""
from landmark_common import *
from formal_layout import *
from collections import Counter
import math
import traceback
import time
upgrade_b='-UpgradeBReadback' in ue.SystemLibrary.get_command_line()
if upgrade_b:
    import landmark_common
    landmark_common.OUT=OUT=ROOT/'Saved/UpgradeB'

started = time.monotonic()
report = {'passed': False, 'process': os.getpid(), 'engine':ue.SystemLibrary.get_engine_version(), 'maps':{}}
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
worlds = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
registry = read(EX/'file_inventory.json')
lookup = {m['id']:m for m in read(ROOT/'docs/MODULE_CATALOG.json')['modules']}
seen = set()
all_targets = {}


def coords(p):
    return [round(v,3) for v in (p.x,p.y,p.z)]


def placement(a,row):
    u,v,h = row['pos_uvh_m']
    expected = ((v+OFFSETS[row['scene']])*100,u*100,h*100)
    return (math.dist(coords(a.get_actor_location()),expected)<.05 and
            math.dist(coords(a.get_actor_scale3d()),row['scale'])<.001 and
            abs((a.get_actor_rotation().yaw-row['rotation_ue_deg']['yaw']-90+180)%360-180)<.001)


def verify_graph(edges):
    visited, active = set(), set()
    def visit(k):
        check(k not in active, f'cycle {k}')
        if k in visited:
            return
        active.add(k)
        for dep in edges.get(k,[]):
            visit(dep)
        active.remove(k)
        visited.add(k)
    for key in edges:
        visit(key)


def material_errors(c):
    if not c or not c.static_mesh or c.get_num_materials()==0:
        return 1
    def expected(i):
        mi=c.static_mesh.get_material(i)
        if upgrade_b and c.static_mesh.get_name()=='SM_Fountain' and mi and mi.get_name()=='MI_SKYLIT':
            return load(material_path('JET'))
        return mi
    return sum(1 for i in range(c.get_num_materials()) if not c.get_material(i) or
               not c.get_material(i).get_path_name().startswith(BASE+'/Materials/MI_') or
               c.get_material(i)!=expected(i))


def audit_map(code,d,variants,assembly):
    path = map_package(code)
    file = ROOT/'Content/Demolition/Maps'/(MAPS[code]+'.umap')
    check(digest(file)==assembly['maps'][code]['map_sha256'],file)
    check(levels.load_level(path),path)
    world = worlds.get_editor_world()
    check(world.get_path_name().split('.')[0]==path and lib.ready_collision(world),path)
    aa = actors.get_all_level_actors()
    roots = [a for a in aa if isinstance(a,ue.DestructibleAssetActor)]
    starts = [a for a in aa if isinstance(a,ue.PlayerStart)]
    pads = [a for a in aa if isinstance(a,ue.DemolitionWorkPad)]
    gates = [a for a in aa if isinstance(a,ue.DemolitionPassage)]
    back = [a for a in aa if isinstance(a,ue.StaticMeshActor)]
    by_tag = {str(t)[11:]:a for a in back for t in get(a,'tags') if str(t).startswith('Demolition.')}
    rows = {r['stable_id']:r for r in d['instances']}
    ids = [str(get(a,'stable_id')) for a in roots]
    duplicate = len(ids)-len(set(ids))+len(seen.intersection(ids))
    seen.update(ids)
    stats = report['maps'][code] = dict(package=path,sha256=digest(file),bytes=file.stat().st_size,
        DestructibleAssetActors=len(roots),UniqueStableIds=len(set(ids)),DuplicateStableIds=duplicate,
        MissingMesh=0,MissingParts=0,DefaultMaterialBindings=0,Backgrounds=len(back)-1,PlayerStarts=len(starts),
        WorkerPads=sum(not get(a,'vehicle') for a in pads),VehiclePads=sum(get(a,'vehicle') for a in pads),
        Passages=len(gates),CascadeEdges=0,Gold=0,USD=0,PartReferences=0,AccessSamples=0,
        VehicleSamples=0,OnDemandDecks=0,ConditionalAccess=0,CrouchedSamples=0)
    check(len(roots)==EXPECTED[code][0] and set(ids)==set(rows) and not duplicate,stats)
    check(len(back)==len(d['backgrounds'])+1 and len(by_tag)==len(back),f'{code} scenery {len(back)} {len(by_tag)}')
    if upgrade_b:
        groups=assembly['maps'][code]['groups']
        scenery=[a for a in aa if 'DS_Surround' in map(str,get(a,'tags'))]
        placed={}
        for a in scenery:
            c=a.get_component_by_class(ue.HierarchicalInstancedStaticMeshComponent)
            if not c:continue
            check(c.static_mesh and not material_errors(c),a.get_actor_label())
            key=c.static_mesh.get_name()[3:]
            check(key not in placed and c.static_mesh==load(BASE+'/UpgradeB/SM_'+key),key)
            placed[key]=c.get_instance_count()
        check(placed==groups and len([a for a in scenery if isinstance(a,ue.PostProcessVolume)])==1,code+' site inventory')
        stats['site_groups']=placed
        stats['site_instances']=sum(placed.values())
        ue.log('DSB_MAP_CHECK '+code)
        ue.SystemLibrary.execute_console_command(world,'MAP CHECK')
    check(len(starts)==1 and len(pads)==6 and len(gates)==len(PASSAGES[code]),'markers')
    check(sorted((get(a,'index'),get(a,'vehicle')) for a in pads)==[(i,v) for i in range(3) for v in [False,True]],'pads')
    stats['Landings'] = []
    for a in pads+starts+gates:
        t = get(a,'destination') if a in gates else a.get_actor_transform()
        if a in starts:
            t.translation = t.translation-ue.Vector(0,0,97)
        vehicle = a in pads and get(a,'vehicle')
        valid = lib.validate_landing(world,t,vehicle)
        stats['Landings'].append({'id':a.get_actor_label(),'feet_cm':coords(t.translation),'vehicle':vehicle,'valid':valid})
        check(valid,f'{code} landing {a.get_actor_label()}')
    check(lib.verify_daylight(world,len(FILLS[code])),f'{code} lighting')
    stats['Lighting'] = dict(DirectionalLight=1,SkyLight=1,SkyAtmosphere=1,VolumetricCloud=1,
                             ExponentialHeightFog=1,PointLight=len(FILLS[code]))
    for i,row in enumerate(d['backgrounds']):
        name = f"{code}_Static_{i:04d}_{row['name']}"
        a = by_tag[name]
        c = a.static_mesh_component
        check(placement(a,row) and c.static_mesh==load(package(row['source'])),name)
        inactive=upgrade_b and c.static_mesh.get_name() in ('SM_Elm','SM_Boxwood','SM_FlowerRing')
        check(c.get_collision_enabled()==(ue.CollisionEnabled.NO_COLLISION if inactive else ue.CollisionEnabled.QUERY_AND_PHYSICS),name)
        if inactive:check(not c.is_visible(),name+' replaced')
    for a in back:
        stats['DefaultMaterialBindings']+=material_errors(a.static_mesh_component)
    graph, prereqs, blocked = {}, {}, []
    for a in roots:
        name = str(get(a,'stable_id'))
        r = rows[name]
        spec = get(a,'spec')
        key = str(get(spec,'type_id'))
        m = lookup[key]
        p,parts = variants[key+'_'+r['variant']]
        check(placement(a,r) and key==r['type_id'] and not get(a,'training_proxy'),f'{name} placement')
        check((get(spec,'value_gold'),get(spec,'max_hp'),get(spec,'min_tier'))==(m['gold'],m['hp'],m['min_tier']),name)
        check(list(get(spec,'zone_weights'))==p['zone_weight_bp'] and sum(get(spec,'zone_weights'))==10000,name)
        c = get(a,'intact_mesh')
        obj = load(package(p['source']))
        if not c or c.static_mesh!=obj:
            stats['MissingMesh']+=1
        pieces = [load(package(rel)) for rel in parts]
        if not lib.check_prototype(spec,obj,pieces):
            stats['MissingParts']+=1
        stats['PartReferences']+=len(pieces)
        stats['DefaultMaterialBindings']+=material_errors(c)
        stats['Gold']+=get(spec,'value_gold')
        children = [str(get(b,'stable_id')) for b in get(a,'supported_dependents')]
        if children:
            check(set(children)<=set(rows) and len(set(children))==len(children) and name not in children and
                  get(a,'collapse_damage')>0,name)
            graph[name] = sorted(children)
            stats['CascadeEdges']+=len(children)
        valid = lib.verify_work_position(a)
        if not valid:
            blocked.append(name)
        stats['AccessSamples']+=int(valid)
        stats['VehicleSamples']+=int(valid and m['min_tier']==4)
        stats['CrouchedSamples']+=int(get(a,'crouch_access'))
        stats['OnDemandDecks']+=int(get(a,'needs_deck'))
        prereqs[name]=[str(get(b,'stable_id')) for b in get(a,'access_blockers')]
        stats['ConditionalAccess']+=int(bool(prereqs[name]))
        all_targets[name] = dict(mesh=p['source'],parts=parts,tier=m['min_tier'],hp=m['hp'],gold=m['gold'],
            ground_cm=coords(get(a,'work_position').translation),contact_cm=coords(get(a,'work_contact')),
            needs_deck=get(a,'needs_deck'),crouch=get(a,'crouch_access'),prerequisites=prereqs[name],
            dependents=sorted(children),sweep_hit=valid)
    stats['USD'] = stats['Gold']*10
    stats['SupportTypes']=support_counts(d['instances'],graph)
    stats['InvalidWorkPositions']=blocked
    check(graph==supports(code,d['instances']) and stats['CascadeEdges']>0, 'support mismatch '+code)
    verify_graph(graph)
    verify_graph(prereqs)
    check(stats['Gold']==EXPECTED[code][1] and stats['VehicleSamples']==d['totals'].get('tier4_targets',
          sum(lookup[x['type_id']]['min_tier']==4 for x in rows.values())),f'{code} economy or T4')
    check(not any(stats[k] for k in ('MissingMesh','MissingParts','DefaultMaterialBindings','InvalidWorkPositions')),stats)
    ue.log(f'DS_READBACK {code} roots={len(roots)} gold={stats["Gold"]} edges={stats["CascadeEdges"]} access={stats["AccessSamples"]}')


def run():
    assembly = read(OUT/'assembly.json')
    check(assembly['process']!=os.getpid() and assembly['passed'],'independent session after successful assembly')
    report['assembly_process']=assembly['process']
    docs,variants,hulls,files=manifests()
    textures = {}
    for name,sha in read(EX/'Textures/sha256.json').items():
        check(digest(EX/'Textures'/name)==sha,name)
        tex = load(texture_path(name))
        verify_texture(tex,Path(name).stem.rsplit('_',1)[-1])
        if upgrade_b:
            entry=updated.get(name)
            if entry:
                check(get(tex,'lod_bias')==0 and tex.blueprint_get_size_x()==entry['width'] and tex.blueprint_get_size_y()==entry['height']
                      and str(get(tex,'mip_gen_settings'))==entry['mip'] and entry['sha']==sha,name+' imported detail')
        textures[name]=tex
    for key in read(EX/'Textures/materials.json'):
        verify_surface(load(material_path(key)),key,textures)
    slots=tris=0
    for rel in files:
        check(digest(EX/rel)==registry[rel]['sha256'],rel)
        binding = geometry_info(rel)
        tris+=verify_mesh(load(package(rel)),rel,registry,binding)
        slots+=len(binding)
    report['assets'] = dict(meshes=len(files),landmarks=len(files)-len(SUPPLEMENT),textures=len(textures),
        pbr_instances=62,slots=slots,render_triangles=tris,fragment_hulls=len(hulls),DefaultMaterialBindings=0)
    catalog = load(DATA)
    modules = {str(k):v for k,v in get(catalog,'modules').items()}
    proto = {str(k):v for k,v in get(catalog,'prototypes').items()}
    check(set(modules)==set(lookup) and set(proto)==set(variants) and len(get(catalog,'surfaces'))==62,'catalog keys')
    for name,(p,parts) in variants.items():
        specs = [proto[name]]
        if p['variant']=='A':
            specs.append(modules[p['type_id']])
        for spec in specs:
            m=lookup[p['type_id']]
            check(lib.check_prototype(spec,load(package(p['source'])),[load(package(x)) for x in parts]) and
                  list(get(spec,'zone_weights'))==p['zone_weight_bp'] and
                  (get(spec,'max_hp'),get(spec,'min_tier'),get(spec,'value_gold'))==(m['hp'],m['min_tier'],m['gold']),name)
    report['catalog'] = dict(path=DATA,types=len(modules),prototypes=len(proto),parts=len(hulls))
    for code in MAPS:
        audit_map(code,docs[code],variants,assembly)
    report['totals'] = {k:sum(x[k] for x in report['maps'].values()) for k in ('DestructibleAssetActors','UniqueStableIds',
        'DuplicateStableIds','MissingMesh','MissingParts','DefaultMaterialBindings','CascadeEdges','USD','Gold',
        'PartReferences','AccessSamples','VehicleSamples','ConditionalAccess','OnDemandDecks','CrouchedSamples')}
    t=report['totals']
    check((len(seen),t['Gold'],t['USD'],t['AccessSamples'],t['VehicleSamples'])==(1052,193814,1938140,1052,292),t)
    report['passed']=True


try:
    if upgrade_b:updated=read(OUT/'textures.json')
    run()
except Exception:
    report['exception']=traceback.format_exc()
    raise
finally:
    report['seconds']=round(time.monotonic()-started,3)
    # Keep the signed-off Phase 4 evidence intact during final regression.
    if '-DemolitionReadback5' in ue.SystemLibrary.get_command_line():
        import landmark_common
        landmark_common.OUT = ROOT/'Saved/Phase5'
        landmark_common.OUT.mkdir(exist_ok=True, parents=True)
    if '-UpgradeCReadback' in ue.SystemLibrary.get_command_line():
        import landmark_common
        landmark_common.OUT = ROOT/'Saved/UpgradeC'
        landmark_common.OUT.mkdir(exist_ok=True, parents=True)
    write('target_access.json',all_targets)
    write('verify_formal_maps.json',report)
ue.log('DS_VERIFY_PASS ' + str(report['totals']))

