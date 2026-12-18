"""Run in a dedicated full UE editor. A separate process must execute verify_formal_maps.py."""
from landmark_common import *
from formal_layout import *
import traceback
import time

levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
worlds = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
report = {'passed': False, 'process': os.getpid(), 'maps': {}}
start = time.monotonic()


def vec(scene, p):
    u,v,h = p
    return ue.Vector(100*(v+OFFSETS[scene]),100*u,100*h)


def pose(scene, p, yaw=0, scale=(1,1,1)):
    t = ue.Transform()
    t.translation = vec(scene,p)
    t.rotation = ue.Rotator(yaw=yaw).quaternion()
    t.scale3d = ue.Vector(*scale)
    return t


def placed(row):
    rot = row['rotation_ue_deg']
    check(not rot['pitch'] and not rot['roll'], row)
    return pose(row['scene'],row['pos_uvh_m'],90+rot['yaw'],row['scale'])


def build(code,d,variants,catalog):
    path = map_package(code)
    existing = assets.does_asset_exist(path)
    check(levels.load_level(path) if existing else levels.new_level(path), path)
    world = worlds.get_editor_world()
    check(world and world.get_path_name().startswith(path+'.'), path)
    if existing:
        ours = [a for a in actors.get_all_level_actors() if any(str(t)=='DS_Formal' or
                str(t).startswith('Demolition.') for t in get(a,'tags'))]
        if ours:
            check(actors.destroy_actors(ours), 'remove previous generated actors')
    out = report['maps'][code] = {'package':path, 'placements':len(d['instances']), 'backgrounds':len(d['backgrounds'])}
    roots, meshes = {}, {}
    def mesh(name):
        if name not in meshes:
            meshes[name] = load(package(name))
        return meshes[name]

    ue.log(f'DS_STAGE {code} start')
    for row in d['instances']:
        name = row['stable_id']
        p,parts = variants[row['type_id'] + '_' + row['variant']]
        check(name not in roots,name)
        roots[name] = check(lib.spawn_asset(world,catalog,name,row['type_id'],placed(row),mesh(p['source']),
                              [mesh(x) for x in parts],p['zone_weight_bp'],[]),name)
    for i, row in enumerate(d['backgrounds']):
        name = f"{code}_Static_{i:04d}_{row['name']}"
        a = check(lib.spawn_background(world,name,mesh(row['source']),placed(row),True),name)
        if row.get('support_id'):
            support = roots[row['support_id']]
            support.set_editor_property('supported_scenery',list(get(support,'supported_scenery'))+[a])
    edges = supports(code,d['instances'])
    for name,ids in edges.items():
        children = [roots[k] for k in ids]
        # A single failure can take out a local span. Multiple supports share
        # the load of the large pediments, roof and balcony.
        damage = max(get(get(x,'spec'),'max_hp') for x in children)
        if name.split('.')[2] in ('BM_04','WH_05','WH_06','WH_01','WH_09'):
            damage = (damage+1)//2
        check(lib.set_supports(roots[name],children,damage),name)
    out.update(cascade_edges=sum(map(len,edges.values())),support_types=support_counts(d['instances'],edges))
    deck = mesh(d['platform']['source'])
    scene,foot,vehicle,yaw = PADS[code][2]
    center = (0,vehicle[1],vehicle[2]-.0065)
    raised = check(lib.spawn_background(world,code+'_HighDeck',deck,pose(scene,center,90,(2.16,1.62,1)),True),'deck')
    raised.set_editor_property('tags',list(get(raised,'tags'))+['DS_ElevatedDeck'])
    raised.set_actor_hidden_in_game(True)
    primary = next(p for p in d['workpads'] if p['kind']=='PlayerStart' and p['scene']==PADS[code][0][0])
    u,v,h = primary['pos_uvh_m']
    # The central FC stone paving is 2.7 cm above courtyard grade.
    check(lib.spawn_player_start(world,pose(primary['scene'],(u,v,h+.97))), 'PlayerStart')
    for n,(scene,foot,vehicle,yaw) in enumerate(PADS[code]):
        check(lib.spawn_work_pad(world,n,pose(scene,foot,yaw),False),f'worker pad {n}')
        check(lib.spawn_excavator_start(world,n,pose(scene,vehicle,yaw)),f'machine pad {n}')
    for i,(s,p,to,dst,angle,label,pad) in enumerate(PASSAGES[code]):
        gate = check(actors.spawn_actor_from_class(ue.DemolitionPassage,vec(s,p)),label)
        gate.set_actor_label(f'{code}_Threshold_{i:02} {label}')
        for key,value in [('tags',['DS_Formal']),('destination',pose(to,dst,angle)),('place_name',label),('area_index',pad)]:
            gate.set_editor_property(key,value)
    check(lib.add_daylight(world,[vec(s,(u,v,z)) for s,u,v,z in FILLS[code]]),'daylight')
    out.update(interior_lights=len(FILLS[code]),passages=len(PASSAGES[code]))
    ue.log(f'DS_STAGE {code} actors={len(roots)} edges={out["cascade_edges"]} validating landings')
    bad = []
    check(lib.ready_collision(world),f'{code} deferred physics')
    for n,(scene,foot,vehicle,yaw) in enumerate(PADS[code]):
        for driver,point in [(False,foot),(True,vehicle)]:
            if not lib.validate_landing(world,pose(scene,point,yaw),driver):
                bad.append(f'pad {n} vehicle={driver}')
    for i,(s,p,to,dst,angle,label,pad) in enumerate(PASSAGES[code]):
        if not lib.validate_landing(world,pose(to,dst,angle),False):
            bad.append(f'passage {i} {label}')
    out['invalid_landings'] = bad
    ue.log(f'DS_LANDING {code} invalid={bad}')
    nominated = {p['target_id']:p for p in d['workpads'] if p.get('target_id')}
    out['vehicle_candidates'] = len(nominated)
    pending = list(d['instances'])
    resolved = []
    for round_id in range(3):
        blocked, ready = [], []
        for row in pending:
            name,scene = row['stable_id'],row['scene']
            aim = vec(scene,row['aim_uvh_m'])
            candidate = vec(scene,nominated[name]['pos_uvh_m']) if name in nominated else aim - ue.Vector(120,0,0)
            root = roots[name]
            removable = resolved
            if round_id and row['type_id'] in ('BM_13','BM_17'):
                # Only the matching case has to go. No gates on nearby columns or walls.
                case = name.replace('BM_17','BM_16').replace('BM_13','BM_12')
                removable = [roots[case]] if roots[case] in resolved else []
            if lib.find_work_position(root,deck,aim,candidate,removable) and lib.verify_work_position(root):
                ready.append(root)
            else:
                blocked.append(row)
        ue.log(f'DS_ACCESS {code} pass={round_id+1} ready={len(ready)} blocked={len(blocked)}')
        resolved.extend(ready)
        pending = blocked
        if not pending or not ready:
            break
    out['unreachable'] = [x['stable_id'] for x in pending]
    out['safe_access'] = len(resolved)
    if pending:
        ue.log(f'DS_UNREACHABLE {code} {out["unreachable"][:20]}')
    write('assembly.json',report)
    check(lib.save_level(world,path),f'save {path}')
    file = ROOT/'Content/Demolition/Maps'/(MAPS[code]+'.umap')
    out.update(map_sha256=digest(file),bytes=file.stat().st_size)
    write('assembly.json',report)
    ue.log(f'DS_STAGE_SAVED {code} {out["bytes"]}')


try:
    check(read(OUT/'import_report.json')['passed'],'completed asset import')
    docs, variants, _, _ = manifests()
    data = load(DATA)
    check(len(get(data,'prototypes')) == 230,'typed prototype catalog')
    for code in MAPS:
        build(code,docs[code],variants,data)
    check(not any(x['invalid_landings'] or x['unreachable'] for x in report['maps'].values()),'landings or work positions')
    report['passed']=True
except Exception:
    report['exception']=traceback.format_exc()
    raise
finally:
    report['seconds']=round(time.monotonic()-start,3)
    write('assembly.json',report)
ue.log('DS_ASSEMBLY_PASS')

