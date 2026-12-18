"""UE editor Python commandlet. Only update the Phase B textures in place."""
from landmark_common import *
import landmark_common
landmark_common.OUT=ROOT/'Saved/UpgradeB'
out=landmark_common.OUT
hashes=read(EX/'Textures/sha256.json')
hero='LS MA HM WS PL OAK RED TILE GR GD RG POLY BR PAT GOLD PLAZA LAWN BRICK PARQUET LAC'.split()
index=out/'textures.json'
record=read(index) if index.exists() else {}
for name,sha in sorted(hashes.items(),key=lambda item:('Detail' not in item[0] and 'Macro' not in item[0],item[0])):
    key=name.split('_')[1]
    if key not in hero+['Detail','Macro']:continue
    f=EX/'Textures'/name
    kind={'R':'Mask','Variation':'Mask'}.get(f.stem.split('_')[-1],f.stem.split('_')[-1])
    size=4096 if key in hero else 2048
    path=texture_path(name)
    check(digest(f)==sha,name)
    if record.get(name,{}).get('sha')==sha and assets.does_asset_exist(path):
        # Already saved and checked on import. Validate the source size again in the read-only process.
        continue
    else:
        ue.log('DSB_TEXTURE '+name)
        t=check(lib.import_texture(str(f),BASE+'/Textures',kind),name)
        check(t.get_path_name().split('.')[0]==path,path)
        t.set_editor_property('lod_bias',0)
        t.set_editor_property('never_stream',f.stem in SIGNAGE or key in ('Detail','Macro'))
        t.set_editor_property('mip_gen_settings',ue.TextureMipGenSettings.TMGS_SHARPEN3 if kind=='BC' else ue.TextureMipGenSettings.TMGS_SHARPEN0)
        store(t)
    verify_texture(t,kind)
    check((t.blueprint_get_size_x(),t.blueprint_get_size_y())==(size,size),str((name,t.blueprint_get_size_x(),t.blueprint_get_size_y())))
    record[name]=dict(sha=sha,width=size,height=size,mip=str(get(t,'mip_gen_settings')),bias=get(t,'lod_bias'),pinned=get(t,'never_stream'))
    write(index.name,record)
check(len(record)==71,len(record))
ue.log('DSB_TEXTURES_PASS')
