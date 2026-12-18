"""Blender 5.1 metric workshop. Local modelling coordinates here are UE centimetres."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
import geometry as g
from geometry import *
assert bpy.app.version[:2]==(5,1)
bpy.ops.wm.read_factory_settings(use_empty=True)
out=EX/'Equipment/UpgradeA'
out.mkdir(parents=True,exist_ok=True)
inventory=[]
# Same split topology and lightmap format as the original kit. Scale UV0 to 24 cm.
base_uv=g.normuv
def cloth_uv(v,f,key,smooth,inside):
    n,uv=base_uv(v,f,key,smooth,inside)
    if key in ('Hide','Twill'): uv*=2/.24
    return n,uv
g.normuv=cloth_uv
def emit(name,model):
    m=model.move(s=[.01,-.01,.01])
    assert metric_model(m,name)>0
    path=out/(name+'.glb')
    rec=asset(path,m)
    raw=path.read_bytes()
    j=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+j])
    for im in doc['images']:
        if any(k in im['uri'] for k in ['T_Hide_','T_Twill_']):
            im['uri']='Textures/'+Path(im['uri']).name
        assert (out/im['uri']).exists(),im
    header=json.dumps(doc,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(raw)+len(header)-j,len(header),b'JSON')+header+raw[20+j:])
    rec['sha256']=sha(path)
    inventory.append(rec)
    print('WORKSHOP',name,rec['triangles'])
    # Re-open each exported GLB in Blender and retain the UV-mapped models as editable source.
    bpy.ops.import_scene.gltf(filepath=str(path),import_shading='NORMALS')
    for obj in bpy.context.selected_objects:
        if obj.type=='MESH':
            obj.name=name
            obj.location=(0,(len(inventory)-1)*.25,0)
            obj.select_set(False)

def sleeve():
    m=Model()
    # Elbow is at -34. Bellows, top stitching, high visibility piping and a ratchet cuff.
    profile=[(-42,7.8,-1.8),(-33,7.9,-1.2),(-29,7.45,-.9),(-26.8,7.92,-.57),
             (-24,6.97,-.34),(-21.6,7.22,-.26),(-19.8,7.56,-.08),(-18,6.45,.05),
             (-16.8,6.88,.16),(-15.6,6.39,.18),(-13,6.18,.1),(-11.5,6.28,.06),
             (-9.5,5.97,0),(-8,6.51,-.16),(-6.6,5.72,0),(-5.3,6.13,0),(-4.8,5.36,0),(-3.9,5.03,0)]
    a=np.arange(48)*tau/48
    rings=[]
    for x,r,z in profile:
        rr=r*(1+.036*np.sin(5*a+x*.26)+.023*np.cos(7*a-x*.23))
        rings.append(np.array([x+.54*np.sin(a*2+x*.31),rr*np.cos(a),z+rr*.91*np.sin(a)]).T)
    m.rings(rings,'Twill',True)
    for idx in (11,12,29):
        m.tube([r[idx]*[1,1.006,1.006] for r in rings],.095,'DARK',8)
    for x,w,d,mat in [(-13,1.7,6.95,'YEL'),(-11.14,.65,6.87,'EDGE'),(-10.28,.48,6.76,'YEL'),
                      (-5.1,5.8,5.26,'RUB'),(-4.83,.39,5.44,'Hide'),(-3.92,3.8,5.47,'DARK'),(-.37,.40,5.53,'YEL')]:
        m.turn((x,0,0),[(0,d*.89,d),(.12,d*.9,d+.1),(w-.11,d*.9,d+.1),(w,d*.89,d)],mat,40,rot(pi/2,'Y'))
    m.box((-2.1,-1.2,4.78),(3.85,5.9,.82),'RUB',.30,rot(.23,'X'))
    for x in [-3.1,-2.1,-1.1]:
        m.box((x,-1.1,5.22),(.46,3.3,.15),'YEL',.07,rot(.23,'X')@rot(-.27))
    for y in (-3.4,.5):
        for j in range(5):m.box((-3.44+j*.64,y,5.27+(y+1.2)*.23),(.36,.11,.12),'EDGE',.03)
    return m
def glove(gripping):
    m=Model()
    # Wrist at -6.5. Curved dorsal and thenar volumes, knuckles follow the little-finger taper.
    m.turn((-7,0,0),[(0,3.65,4.4),(1.5,3.9,4.68),(3.3,4.26,5.03),(6.5,4.34,5.16),(8.6,3.86,4.94),(10,2.3,4.35)],'Hide',40,rot(pi/2,'Y'))
    m.ball((-1.8,2.8,-.16),(5.1,2.22,4.61),'RUB',26)
    m.ball((-1.78,1.38,3.18),(5.03,3.33,1.79),'Hide',24)
    # Distinct quadrangular pads, articulated crease channels, edge piping.
    for i in range(4):
        z=(1.5-i)*2.31
        k=4.46-.34*(i-1)**2
        path=[(-.4,3.12,z),(k-1.5,3.01,z+.13),(k+.2,2.1,z+.06),
              (k+.84,.19,z-.04),(k+.34,-1.81,z-.14),(k-1.21,-3.06,z-.19),(k-3.58,-3.31,z-.05)]
        if not gripping:
            path[-1]=(-.41,-2.33,z+.47)
        m.tube(path,[1.46,1.52,1.56,1.26,1.08,1.01,.85],'Hide',18)
        m.tube(path[2:],[1.27,1.49,1.35,1.25,1.09],'RUB',18)
        m.ball((k-.36,3.05,z+.08),(1.97,1.41,1.31),'DARK',20)
        m.box((k-.46,4.29,z+.12),(2.37,.48,1.56),'RUB',.22,rot(-.16))
        for x in (k-.95,k-.22,k+.51):
            m.box((x,4.51-(x-k+.46)*.16,z+.12),(.29,.18,1.23),'YEL',.06,rot(-.16))
        m.tube([(k+.21,-2.34,z+.72),(k-1.2,-3.99,z+.84),(k-2.68,-4.04,z+.79)],.074,'Hide',8)
        m.tube([(-4.,4.02,z*.82),(-1.4,5.05,z*.91),(k-1.4,4.10,z)],.118,'YEL' if i in (0,3) else 'DARK',10)
    m.tube([(-4.7,-1.49,2.76),(-3.38,-3.14,3.26),(-1.69,-4.25,3.03),(.09,-4.97,2.13),(1.7,-4.69,1.17),(2.7,-4.15,.22)],
           [1.84,1.98,1.92,1.75,1.57,1.22],'Hide',22)
    m.tube([(-.36,-5.27,2.63),(1.12,-5.56,1.54),(2.48,-4.97,.45),(2.93,-4.28,.16)],[1.1,1.26,1.22,.96],'RUB',18)
    m.tube([(-4.6,-2.7,3.9),(-3.1,-4.24,4.43),(-1.7,-5.41,4.16),(0,-6.42,2.95)],.11,'YEL',9)
    for i in range(3):
        m.box((-2.53+i*1.41,1.33,4.77),(1.12,4.21,.62),'DARK',.24,rot(.22,'Y'))
    return m
for sign,side in ((1,'R'),(-1,'L')):
    emit('SM_Fist_'+side,glove(False).move(s=[1,sign,1]))
    emit('SM_Forearm_'+side,sleeve().move(s=[1,sign,1]))
# Open a shaft tunnel through the palm. Fingers and thumb curl around the grip.
grip=glove(True)
for obj in grip[:3]:
    obj.v[:,0]=obj.v[:,0]*.53-3.28
emit('SM_Grip_R',grip)
# Distinct low-poly solid splinters. Local radius circa 4 cm.
for idx,(name,key,dims) in enumerate([('Glass','GL',(5.6,.6,2.7)),('Wood','OAK',(6.9,.94,1.38)),('Rock','HM',(3.8,2.68,3.14)),('Tile','GLAZE',(4.4,1.24,3.82)),('Foil','GOLD',(3.3,.24,2.22))]):
    m=Model()
    rings=[]
    a=np.arange(5+idx%3)*tau/(5+idx%3)
    for j,(x,r) in enumerate([(-1,.25),(-.4,1),(.46,.79),(1,.14)]):
        b=a+.21*j
        rings.append(np.array([x+.13*np.cos(2*b),np.cos(b)*r+.08*j,np.sin(b)*r-.06*j]).T*dims)
    m.rings(rings,key)
    if name=='Glass':
        m.bar((-4.8,-.53,.41),(4.75,-.23,-.67),.31,.24,'EDGE',.03)
    emit('SM_Shard_'+name,m)
write(out/'workshop.json',inventory)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Workwear.blend'),compress=True)
print('BLENDER_WORKWEAR_OK')
