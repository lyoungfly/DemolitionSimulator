"""Independent smoke test. Uses Blender 5.1's stock glTF importer, not the render loader."""
from pathlib import Path
import bpy,json,math,hashlib
from mathutils import Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'Exchange'
bpy.ops.wm.read_factory_settings(use_empty=True)
report=dict(blender=bpy.app.version_string,files={},poses=[])
samples=['Calibration/SM_Calibration_1m','Calibration/SM_Normal_PositiveY_Front','BM/BM_13/SM_BM_13_A','BM/BM_01/Parts/BM_01_Z06','Equipment/SM_Excavator_Preview']
new=['WH/WH_17/SM_WH_17_A','WH/WH_13/Parts/WH_13_Z03','FC/FC_27/SM_FC_27_A','FC/FC_13/Parts/FC_13_Z03','FC/FC_18/Parts/FC_18_Z02','FC/FC_21/SM_FC_21_A']
if (EX/'FC/level.json').is_file():samples.extend(new)
for stem in samples:
    path=EX/(stem+'.glb')
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(path))
    report['files'][stem+'.glb']=hashlib.sha256(path.read_bytes()).hexdigest()
objects=bpy.context.scene.objects
for name,sz in [('SM_Calibration_1m',(1,1,1)),('SM_BM_13_A',(.757,.284,1.123))]:
    assert (objects[name].dimensions-Vector(sz)).length<.00001
    report[name]=list(objects[name].dimensions)
case=objects['SM_Normal_PositiveY_Front']
pts=[v.co for v in case.data.vertices]
assert max(v.x for v in pts)>.64 and min(v.y for v in pts)<-.08
assert all(v.x<0 and v.z>.8 for v in pts if v.y<-.08)
assert any(n.type=='NORMAL_MAP' for n in case.data.materials[0].node_tree.nodes)
assert {m.name.split('.')[0] for m in objects['BM_01_Z06'].data.materials}=={'LS','LS_Interior'}
if len(samples)>5:
    for name,size in [('SM_WH_17_A',(1.829,1.219,.826)),('SM_FC_21_A',(1.620,1.4705,1.725))]:
        assert (objects[name].dimensions-Vector(size)).length<.00002
        report[name]=list(objects[name].dimensions)
    for name in ['WH_13_Z03','FC_13_Z03','FC_18_Z02']:
        slots=[m.name.split('.')[0] for m in objects[name].data.materials]
        assert any(k.endswith('_Interior') for k in slots) and any(not k.endswith('_Interior') for k in slots)
    assert 'PLAQUE' in {m.name.split('.')[0] for m in objects['SM_FC_27_A'].data.materials}
for child,parent,dist in [('Cab','Chassis',1),('Boom','Cab',None),('Stick','Boom',3.8),('Bucket','Stick',2.65),('TipC','Bucket',1.05),('TipL','Bucket',None),('TipR','Bucket',None)]:
    assert objects[child].parent==objects[parent]
    if dist:assert abs(objects[child].location.length-dist)<.00001
# Test both pitch and yaw in the imported hierarchy; independently solve each link.
for yaw,boom,stick,bucket in [(0,33,-103,-40),(61,46,-88,-32),(-53,54,-111,20)]:
    for name,axis,a in [('Cab','Z',yaw),('Boom','X',boom),('Stick','X',stick),('Bucket','X',bucket)]:
        o=objects[name]
        wanted=Quaternion((0,0,1) if axis=='Z' else (1,0,0),math.radians(a))
        if yaw==0:assert abs(o.rotation_quaternion.dot(wanted))>.999999
        o.rotation_mode='QUATERNION'
        o.rotation_quaternion=wanted
    bpy.context.view_layer.update()
    y,z=.61,1.737
    for l,a in [(3.8,boom),(2.65,boom+stick),(1.05,boom+stick+bucket)]:
        y+=l*math.cos(math.radians(a))
        z+=l*math.sin(math.radians(a))
    error=0
    for name,x in [('TipL',-.51),('TipC',0),('TipR',.51)]:
        expected=Quaternion((0,0,1),math.radians(yaw))@Vector((x,y,z))
        actual=objects[name].matrix_world.translation
        error=max(error,(actual-expected).length)
    assert error<.00001
    report['poses'].append(dict(local_deg=[yaw,boom,stick,bucket],max_tip_error_m=error))
assert all(im.size[0]>0 and im.size[1]>0 for im in bpy.data.images)
report.update(status='PASS',images_loaded=len(bpy.data.images),scope='Native Blender glTF import, independent rigid kinematics and calibration only. No UE test.')
(EX/'Calibration/blender_import.json').write_text(json.dumps(report,indent=2),'utf8')
print(json.dumps(report,indent=2))
