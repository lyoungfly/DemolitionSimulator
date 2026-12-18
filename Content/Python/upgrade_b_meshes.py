from landmark_common import *
import landmark_common
landmark_common.OUT=ROOT/'Saved/UpgradeB'
models=read(EX/'UpgradeB/sites.json')['models']
report={}
for key,rec in models.items():
    f=EX/'UpgradeB'/('SM_'+key+'.glb')
    check(digest(f)==rec['sha256'],key)
    mats=[load(material_path(s)) for s in rec['slots']]
    ue.log('DSB_IMPORT '+key)
    obj=check(lib.import_landmark(str(f),BASE+'/UpgradeB/'+f.stem,mats,[]),key)
    check(lib.inspect_landmark(obj,False)==rec['triangles'],key+' triangles')
    store(obj)
    report[key]=dict(triangles=rec['triangles'],sha=rec['sha256'],slots=rec['slots'])
    write('site_meshes.json',report)
ue.log('DSB_MESHES_PASS')
