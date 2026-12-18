import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from fracture import *
out=EX/'Calibration'
objs=[]
def emit(name,m):
    metric_model(m)
    objs.append(asset(out/(name+'.glb'),m))
m=Model()
m.box((0,0,.5),(1,1,1),'CAL')
emit('SM_Calibration_1m',m)
m=Model()
m.box((0,-.02,.5),(1,.04,1),'CAL',.004)
m.poly([(.50,.36),(.65,.5),(.5,.64)],-.04,0,'YEL')
m.cyl((-.41,-.044,.85),(-.41,-.081,.85),.039,'RED')
emit('SM_Normal_PositiveY_Front',m)
m=Model()
for x in (-.43,.43):
    for y in (-.225,.225):m.box((x,y,.64),(.036,.036,1.20),'PA',.004)
    m.box((x,0,.64),(.01,.413,1.12),'GL')
for y in (-.225,.225):m.box((0,y,.64),(.82,.01,1.12),'GL')
for z in (.04,1.24):m.box((0,0,z),(.92,.51,.08),'PA',.012)
emit('SM_TestCase',m)
from build_equipment import figure
emit('SM_Scale_180cm',figure())
write(out/'parts.json',fracture(out,'SM_TestCase',m,4,'G',2))
write(out/'calibration.json',dict(assets=objs,one_metre='100 cm in UE',source='u,v,h',gltf='u,h,-v',ue_cm='100*(v,u,h)',front='-v / +Z glTF / -X UE',right_marker='+u yellow arrow, upper left red stud',normal='GLB tangent +Y. Separate DirectX map already flipped.',test_position_uvh_m=[1,2,3],expected_ue_cm=[200,100,300]))
print('CALIBRATION_OK')
