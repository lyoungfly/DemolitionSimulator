"""Project-local UE helpers shared by separate import, assembly and audit processes."""
import hashlib
import json
import os
from pathlib import Path
import unreal as ue

ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
EX = ROOT / 'Exchange'
OUT = ROOT / 'Saved/Phase4'
OUT.mkdir(exist_ok=True, parents=True)
BASE = '/Game/Demolition/Landmarks'
DATA = '/Game/Demolition/Data/DA_DemolitionCatalog'
MAPS = {'BM': 'L_BritishMuseum', 'WH': 'L_WhiteHouse', 'FC': 'L_HallOfSupremeHarmony'}
EXPECTED = {'BM': (308, 69230, 672), 'WH': (184, 34901, 199), 'FC': (560, 89683, 415)}
SUPPLEMENT = ('Calibration/SM_Normal_PositiveY_Front.glb', 'Calibration/SM_Scale_180cm.glb',
              'Equipment/SM_Excavator_Preview.glb')
lib = ue.DemolitionEditorLibrary
assets = ue.get_editor_subsystem(ue.EditorAssetSubsystem)


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def write(name, doc):
    p = OUT / name
    temp = p.with_suffix('.tmp')
    temp.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding='utf-8')
    os.replace(temp, p)


def check(x, what):
    if not x:
        raise RuntimeError(f'Phase 4 validation failed: {what}')
    return x


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return check(assets.load_asset(path), path)


def store(obj):
    check(obj and lib.save_asset(obj), f'save {obj}')
    return obj


def package(rel):
    key = Path(rel).with_suffix('').as_posix().replace('-', '_Minus')
    return BASE + '/' + ('' if rel[:2] in MAPS else 'Supplement/') + key


def texture_path(name):
    return BASE + '/Textures/' + Path(name).stem


def material_path(key):
    return BASE + '/Materials/MI_' + key


def map_package(code):
    return '/Game/Demolition/Maps/' + MAPS[code]


def get(obj, name):
    return obj.get_editor_property(name)


def geometry_info(rel):
    with (EX / rel).open('rb') as stream:
        header = stream.read(20)
        doc = json.loads(stream.read(int.from_bytes(header[12:16], 'little')))
    return [(mat['name'], mat['extras']['key']) for mat in doc['materials']]


def verify_mesh(obj, rel, inventory, slots):
    check(isinstance(obj, ue.StaticMesh), rel)
    is_part = '/Parts/' in rel
    count = lib.inspect_landmark(obj, is_part)
    check(count > 0, f'{rel} render data, UVs, materials or collision')
    check(count == inventory[rel]['triangles'], f'{rel} triangle count')
    check([s for s, k in slots] == inventory[rel]['slots'], f'{rel} source slots')
    materials = get(obj, 'static_materials')
    check(len(materials) == len(slots), f'{rel} slot count')
    for i, (name, key) in enumerate(slots):
        mi = get(materials[i], 'material_interface')
        check(str(get(materials[i], 'material_slot_name')) == name and mi and
              mi.get_path_name().split('.')[0] == material_path(key), f'{rel} slot {name} -> {key}')
    low, high = inventory[rel]['bounds_m']
    if rel != SUPPLEMENT[2]:
        b = obj.get_bounds()
        for axis, sign, v, e in [(0, 1, b.origin.x, b.box_extent.x), (1, -1, b.origin.y, b.box_extent.y),
                                 (2, 1, b.origin.z, b.box_extent.z)]:
            check(abs(v - sign * 50 * (low[axis] + high[axis])) < .15 and
                  abs(e - 50 * (high[axis] - low[axis])) < .15, f'{rel} bounds axis {axis}')
    return count


SIGNAGE = {'T_' + k + '_BC' for k in ('PLAQUE', 'TABLET', 'SIGN', 'FLAG', 'GD', 'USA')}


def verify_texture(tex, kind):
    modes = ue.TextureCompressionSettings
    expected = {'BC': modes.TC_DEFAULT, 'N': modes.TC_NORMALMAP, 'Mask': modes.TC_MASKS, 'ORM': modes.TC_MASKS,
                'R': modes.TC_MASKS, 'Variation':modes.TC_MASKS}
    check(isinstance(tex, ue.Texture2D) and tex.blueprint_get_size_x() > 0 and tex.blueprint_get_size_y() > 0
          and get(tex, 'srgb') == (kind == 'BC') and get(tex, 'compression_settings') == expected[kind]
          and (kind != 'N' or get(tex, 'flip_green_channel'))
          and (tex.get_name() not in SIGNAGE or get(tex, 'never_stream')), f'{tex} {kind}')


def verify_surface(mi, key, textures):
    upgraded='T_Macro_Variation.png' in textures
    glass = key in (('GL','CR','GLAZE','WATER') if upgraded else ('GL','CR'))
    mat = get(mi, 'parent')
    model='Glass' if glass else 'Opaque'
    if upgraded:
        if glass:model='Water' if key=='WATER' else 'Landmark_Glass'
        elif key in ('TILE','RED','LAC','MA','PARQUET','BRICK','INK'):model='Coat'
    check(mat.get_path_name().split('.')[0] == BASE + '/Materials/M_' + model, key)
    check(get(mat, 'blend_mode') == (ue.BlendMode.BLEND_TRANSLUCENT if glass else ue.BlendMode.BLEND_OPAQUE), key)
    edit = ue.MaterialEditingLibrary
    if glass:
        check(get(mat, 'two_sided') and 'PER_PIXEL' in str(get(mat, 'translucency_lighting_mode'))
              and 0 < edit.get_material_instance_scalar_parameter_value(mi, 'Opacity') < (.8 if key=='WATER' else .5)
              and edit.get_material_instance_scalar_parameter_value(mi, 'Specular') > .5, key)
    for param, suffix in (('BaseColor', 'BC'), ('Normal', 'N'), ('ORM', 'ORM'), ('DetailMask', 'Mask')):
        name = f'T_{key}_{suffix}.png'
        if suffix == 'Mask' and name not in textures:
            continue
        check(edit.get_material_instance_texture_parameter_value(mi, param) == textures[name], name)


def manifests():
    levels, variants, hulls, statics = {}, {}, {}, set()
    cat = digest(ROOT / 'docs/MODULE_CATALOG.json')
    for code in MAPS:
        d = read(EX / code / 'level.json')
        levels[code] = d
        check(d['catalog_sha256'] == cat and d['source_unit'] == 'm' and d['map'] == code, code)
        statics.update(x['source'] for x in d['backgrounds'] + [d['platform']])
        for p in d['prototypes']:
            path = EX / p['parts_manifest']
            check(digest(path) == p['parts_sha256'], path)
            pieces = read(path)
            weights = p['zone_weight_bp']
            check(pieces['zone_weight_bp'] == weights and sum(weights) == 10000 and
                  len(weights) == len(pieces['zones']), p['source'])
            parts = []
            for i, z in enumerate(pieces['zones']):
                check(z['zone_id'] == f'Z{i+1:02d}' and not any(z['local_translation_m']) and
                      len(z['leaves']) == 1 and z['leaves'][0]['collision']['kind'] == 'convex_hull', z['source'])
                parts.append(z['source'])
                hulls[z['source']] = z['leaves'][0]['collision']['points_m']
            variants[p['type_id'] + '_' + p['variant']] = (p, parts)
    check((len(variants), len(hulls), len(statics)) == (230, 1004, 52), 'inventory')
    files = set(hulls) | statics | {p['source'] for p, parts in variants.values()}
    check(files == {x.relative_to(EX).as_posix() for code in MAPS for x in (EX / code).rglob('*.glb')}, 'GLB coverage')
    return levels, variants, hulls, sorted(files) + list(SUPPLEMENT)

