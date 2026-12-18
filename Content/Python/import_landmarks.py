"""UE 5.9 rendered Python commandlet. See tools/run_phase4.ps1 for the exact invocation."""
from landmark_common import *
import time
import traceback
from collections import Counter

start = time.monotonic()
index = OUT / 'import_cache.json'
cache = read(index) if index.exists() else {}
report = {'passed': False, 'process': os.getpid(), 'engine': ue.SystemLibrary.get_engine_version(),
          'created_or_updated': Counter(), 'reused': Counter(), 'assets': {}}
edit = ue.MaterialEditingLibrary


def bake(path, signature, group, make, validate):
    file = ROOT / 'Content' / (path[6:] + '.uasset')
    record = cache.get(path, {})
    reuse = record.get('source') == signature and file.exists() and digest(file) == record.get('package')
    obj = load(path) if reuse else check(make(), path)
    check(obj.get_path_name().split('.')[0] == path, f'Unexpected package {obj} vs {path}')
    if not reuse:
        store(obj)
    validate(obj)
    check(file.stat().st_size > 512, file)
    report['reused' if reuse else 'created_or_updated'][group] += 1
    cache[path] = {'source': signature, 'package': digest(file)}
    return obj


def pbr():
    hashes = read(EX / 'Textures/sha256.json')
    keys = read(EX / 'Textures/materials.json')
    check(len(keys) == 62 and len(hashes) == 193 and
          set(hashes) == {f.name for f in (EX / 'Textures').glob('*.png')}, 'texture inventory')
    textures = {}
    for i, (name, sha) in enumerate(hashes.items()):
        path = EX / 'Textures' / name
        kind = path.stem.rsplit('_', 1)[-1]
        check(digest(path) == sha, name)
        pin = path.stem in SIGNAGE
        dest = texture_path(name)

        def make_texture():
            old = cache.get(dest, {})
            file = ROOT / 'Content' / (dest[6:] + '.uasset')
            if pin and old.get('source') == sha + ':t1' and file.exists() and digest(file) == old.get('package'):
                obj = load(dest)
            else:
                obj = lib.import_texture(str(path), BASE + '/Textures', kind)
            if pin:
                obj.set_editor_property('never_stream', True)
            return obj

        textures[name] = bake(dest, sha + (':label2' if pin else ':t1'), 'textures',
                              make_texture, lambda obj: verify_texture(obj, kind))
        if i % 10 == 0:
            write(index.name, cache)
            ue.log(f'DS_PBR_TEXTURES {i+1}/193')
    masters, instances = {}, {}
    for glass in (False, True):
        path = BASE + '/Materials/M_' + ('Glass' if glass else 'Opaque')
        masters[glass] = bake(path, 'master-v2', 'masters', lambda: lib.create_master_material(path, glass),
                               lambda obj: check(isinstance(obj, ue.Material), path))
    for key in keys:
        path = material_path(key)

        def create():
            maps = [textures[f'T_{key}_{s}.png'] for s in ('BC', 'N', 'ORM')]
            mi = check(lib.create_pbr_instance(path, masters[key in ('GL', 'CR')], *maps,
                                               .155 if key == 'GL' else .32), path)
            mask = textures.get(f'T_{key}_Mask.png')
            if mask:
                check(edit.set_material_instance_texture_parameter_value(mi, 'DetailMask', mask), key)
                check(edit.set_material_instance_scalar_parameter_value(mi, 'Relief', .19 if key != 'GD' else .055), key)
            glow = {'GLOW': 2.2, 'SKYLIT': .44, 'CR': .21, 'GL': .028}.get(key)
            if glow:
                check(edit.set_material_instance_scalar_parameter_value(mi, 'Glow', glow), key)
            edit.update_material_instance(mi)
            return mi

        signature = 'mi-v2:' + ''.join(hashes[s] for s in hashes if s.startswith('T_' + key + '_'))
        instances[key] = bake(path, signature, 'instances', create, lambda obj: verify_surface(obj, key, textures))
    write(index.name, cache)
    report['pbr'] = {'textures': len(textures), 'sets': len(instances), 'masks': 7,
                     'translucent': ['GL', 'CR'], 'verified_parameters': 193}
    ue.log('DS_PBR_PASS 193 textures 62 instances')
    return instances


def run():
    levels, variants, hulls, files = manifests()
    inventory = read(EX / 'file_inventory.json')
    check(len(files) == len(set(map(package, files))) == 1289, 'GLB count')
    check(len(inventory) == 1303 and set(inventory) == {f.relative_to(EX).as_posix() for f in EX.rglob('*.glb') if 'UpgradeA' not in f.parts},
          'Exchange inventory')
    previous = read(ROOT / 'Saved/Phase3/bake.json')['imports']
    check(set(inventory) - set(files) == set(previous) and all(assets.does_asset_exist(p) for p in previous.values()),
          'Phase 3 equipment and calibration references')
    mats = pbr()
    stats = Counter()
    groups = Counter()
    for i, rel in enumerate(files):
        src = EX / rel
        entry = inventory[rel]
        sha = digest(src)
        check(sha == entry['sha256'], rel)
        slots = geometry_info(rel)
        hull = [ue.Vector(100*u, -100*v, 100*h) for u, v, h in hulls.get(rel, ())]
        path = package(rel)
        kind = 'supplement' if rel in SUPPLEMENT else 'parts' if hull else 'static' if '/Static/' in rel else 'intact'
        group = rel[:2] if rel not in SUPPLEMENT else 'other'
        groups[group] += 1
        sig = sha + ':g2:' + hashlib.sha256(str(hulls.get(rel)).encode()).hexdigest()
        mesh = bake(path, sig, 'meshes', lambda: lib.import_landmark(str(src), path, [mats[k] for s, k in slots], hull),
                    lambda obj: verify_mesh(obj, rel, inventory, slots))
        tris = lib.inspect_landmark(mesh, bool(hull))
        report['assets'][rel] = {'package': path, 'sha256': sha, 'role': kind, 'triangles': tris,
                                 'source_triangles': entry['triangles'], 'slots': slots}
        stats[kind] += 1
        stats['render_triangles'] += tris
        stats['source_triangles'] += entry['triangles']
        stats['slots'] += len(slots)
        if i % 20 == 0:
            write(index.name, cache)
            ue.log(f'DS_GLB {i+1}/{len(files)} {rel} {tris} triangles')
        if i % 45 == 44:
            ue.SystemLibrary.collect_garbage()
    check(all(groups[code] == EXPECTED[code][2] for code in MAPS), 'mesh totals per site')
    report.update(mesh_counts=stats, by_directory=groups, landmark_glbs=1286, batch_glbs=1289, phase3_glbs=14,
                  all_exchange_glbs=1303, supplementary_sources=list(SUPPLEMENT))
    write(index.name, cache)
    table = '/Game/Demolition/Data/DT_Assets'
    sources = [digest(ROOT / 'docs/MODULE_CATALOG.json')] + [digest(EX / code / 'level.json') for code in MAPS]
    fingerprint = hashlib.sha256(('v1:' + ''.join(sources) +
        ''.join(cache[package(rel)]['source'] for rel in files)).encode()).hexdigest()
    outputs = {key:ROOT / 'Content' / (key[6:] + '.uasset') for key in (DATA,table)}
    keep = all(path.is_file() and cache.get(key)=={'source':fingerprint,'package':digest(path)}
               for key,path in outputs.items())
    catalog = load(DATA) if keep else check(lib.build_catalog(str(ROOT / 'docs/MODULE_CATALOG.json'), DATA), DATA)
    check(len(get(catalog, 'vehicle_meshes')) == 5, 'excavator nodes')
    if not keep:
        for key, mat in mats.items():
            check(lib.set_surface(catalog, key, mat), key)
        for name, (p, parts) in variants.items():
            check(lib.add_prototype(catalog, p['type_id'], p['variant'], load(package(p['source'])),
                                    [load(package(x)) for x in parts], p['zone_weight_bp']), name)
    check(len(get(catalog, 'modules')) == 70 and len(get(catalog, 'prototypes')) == 230 and
          len(get(catalog, 'surfaces')) == 62, 'typed catalog')
    if not keep:
        store(catalog)
        check(lib.bake_data_table(catalog, table, False), 'asset table')
        for key,path in outputs.items():
            cache[key] = {'source':fingerprint,'package':digest(path)}
    report['reused' if keep else 'created_or_updated']['data_assets'] += 2
    report['catalog'] = {'path': DATA, 'types': 70, 'prototypes': 230, 'parts': 1004, 'surfaces': 62}
    report['passed'] = True


try:
    run()
except Exception:
    report['exception'] = traceback.format_exc()
    raise
finally:
    report['seconds'] = round(time.monotonic() - start, 3)
    write(index.name, cache)
    write('import_report.json', report)
ue.log('DS_IMPORT_PASS ' + str(report['mesh_counts']))

