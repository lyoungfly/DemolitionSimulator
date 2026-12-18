"""Read the delivered GLBs and light the five director views in EEVEE."""
from pathlib import Path
import sys,json,os
import bpy
import numpy as np
from mathutils import Vector,Quaternion,Matrix
from math import *
sys.path.insert(0,str(Path(__file__).parent))
from read_glb import *
ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'Exchange'
LEVEL=json.loads((EX/'BM/level.json').read_text('utf8'))
PROTOS={(p['type_id'],p['variant']):p for p in LEVEL['prototypes']}
TARGETS=['bm_01_south_portico','bm_02_great_court','bm_03_hero_exhibits','bm_04_fracture_exploded','tools_01_lineup']
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
quick='draft' in args
def link(name,data):
    o=bpy.data.objects.new(name,data)
    sc.collection.objects.link(o)
    return o
def pbr(key):
    if key in mats:return mats[key]
    base=key.split('_')[0]
    inside=key.endswith('_Interior')
    from ceremonial_mapping import core
    k=core(base) if inside else base
    m=bpy.data.materials.new(key)
    m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    def put(name,value):bs.inputs[name].default_value=value
    def tex(name):
        node=nt.nodes.new('ShaderNodeTexImage')
        node.image=bpy.data.images.load(str(EX/f'Textures/T_{k}_{name}.png'),check_existing=True)
        if name!='BC':node.image.colorspace_settings.name='Non-Color'
        return node.outputs[0]
    L=nt.links.new
    sep=nt.nodes.new('ShaderNodeSeparateColor')
    L(tex('ORM'),sep.inputs[0])
    color=nt.nodes.new('ShaderNodeMixRGB')
    color.blend_type='MULTIPLY'
    color.inputs[0].default_value=.86
    L(tex('BC'),color.inputs[1])
    L(sep.outputs[0],color.inputs[2])
    L(color.outputs[0],bs.inputs['Base Color'])
    L(sep.outputs[1],bs.inputs['Roughness'])
    L(sep.outputs[2],bs.inputs['Metallic'])
    nm=nt.nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value={'LS':.68,'GD':1.04,'RG':.46,'MA':.58,'GL':.14}.get(base,.53)
    L(tex('N'),nm.inputs['Color'])
    L(nm.outputs[0],bs.inputs['Normal'])
    if inside:
        put('Roughness',.84)
        nt.links.remove(bs.inputs['Roughness'].links[0])
        color.inputs[0].default_value=.88
        nt.links.remove(color.inputs[2].links[0])
        color.inputs[2].default_value=(.53,.42,.33,1) if base!='GL' else (.4,.78,.77,1)
    if k in ['GL','CR']:
        m.surface_render_method='BLENDED'
        m.use_transparency_overlap=False
        m.use_transparent_shadow=True
        m.use_backface_culling=True
        put('IOR',1.52)
        put('Alpha',.044 if not inside else .365)
        if view==2:
            put('Alpha',.48)
            nt.links.remove(color.inputs[2].links[0])
            color.inputs[0].default_value=1
            color.inputs[2].default_value=(.016,.211,.42,1)
        if view==5:put('Alpha',.25)
    if k=='GLAZE':
        put('Coat Weight',.55)
        put('Coat Roughness',.13)
    if k=='CR':
        put('Alpha',.76 if inside else .56)
        put('IOR',1.55)
        put('Coat Weight',.85)
        put('Emission Color',(.72,.847,1,1))
        put('Emission Strength',.125)
    if k in ('GLOW','SKYLIT'):
        put('Emission Color',(1,.666,.291,1) if k=='GLOW' else (.547,.78,1,1))
        put('Emission Strength',6.1 if k=='GLOW' else (1.81 if view==8 else .162))
    if k in ('TILE','LAC','RED','CE','WATER'):
        put('Coat Weight',.41)
        put('Coat Roughness',.14)
    if view>=6 and inside:
        put('Roughness',.28 if k=='COPPER' else .8)
        color.inputs[2].default_value=(.91,.88,.83,1) if k!='CR' else (.54,.74,.95,1)
    mats[key]=m
    return m
def meshdata(entry,get,doc):
    V,N,T,M=[],[],[],[]
    out=bpy.data.meshes.new(entry['name'])
    for i,(mi,attr) in enumerate(primitives(entry,get)):
        out.materials.append(pbr(doc['materials'][mi]['name']))
        V.append(local(attr['POSITION']))
        N.append(local(attr['NORMAL']))
        uv=attr['TEXCOORD_0'].copy()
        uv[:,1]=1-uv[:,1]
        T.append(uv)
        M.append(np.full(len(uv)//3,i,dtype=np.int32))
    v=np.vstack(V)
    out.vertices.add(len(v))
    out.vertices.foreach_set('co',v.ravel())
    out.loops.add(len(v))
    out.loops.foreach_set('vertex_index',np.arange(len(v),dtype=np.int32))
    out.polygons.add(len(v)//3)
    out.polygons.foreach_set('loop_start',np.arange(0,len(v),3,dtype=np.int32))
    out.polygons.foreach_set('material_index',np.concatenate(M))
    out.polygons.foreach_set('use_smooth',np.ones(len(v)//3,dtype=bool))
    out.update()
    out.uv_layers.new(name='UVMap').data.foreach_set('uv',np.vstack(T).ravel())
    out.normals_split_custom_set_from_vertices(np.vstack(N).tolist())
    return out
def load(source,p=(0,0,0),yaw=0,s=1,R=None):
    if source not in geo:
        doc,get=glb(EX/source)
        geo[source]=([meshdata(entry,get,doc) for entry in doc['meshes']],doc)
    meshes,doc=geo[source]
    A=Matrix(((1,0,0),(0,0,-1),(0,1,0)))
    group=link(Path(source).stem,None)
    group.location=p
    group.rotation_euler=R if R is not None else (0,0,radians(-yaw))
    group.scale=(s,s,s) if np.ndim(s)==0 else s
    def create(ix,parent):
        n=doc['nodes'][ix]
        obj=link(n['name'],meshes[n['mesh']] if 'mesh' in n else None)
        obj.parent=parent
        obj.location=A@Vector(n['translation'])
        x,y,z,w=n['rotation']
        obj.rotation_mode='QUATERNION'
        obj.rotation_quaternion=(A@Quaternion((w,x,y,z)).to_matrix()@A.transposed()).to_quaternion()
        for i in n.get('children',[]):create(i,obj)
    for i in doc['scenes'][0]['nodes']:create(i,group)
    return group
def scene(name):
    for a in LEVEL['instances']+LEVEL['backgrounds']:
        if a['scene']!=name:continue
        b=a if 'source' in a else PROTOS[a['type_id'],a['variant']]
        load(b['source'],a['pos_uvh_m'],a['rotation_ue_deg']['yaw'],a['scale'])
def sky(power):
    w=bpy.data.worlds.new('Open daylight')
    sc.world=w
    w.use_nodes=True
    nt=w.node_tree
    def new(t):return nt.nodes.new('ShaderNode'+t)
    L=nt.links.new
    tc=new('TexCoord')
    sep=new('SeparateXYZ')
    L(tc.outputs['Normal'],sep.inputs[0])
    z=new('Math')
    z.operation='MULTIPLY'
    z.inputs[1].default_value=-1.5
    L(sep.outputs[2],z.inputs[0])
    grad=new('ValToRGB')
    grad.color_ramp.elements[0].color=(.66,.794,.97,1)
    grad.color_ramp.elements[1].color=(.067,.219,.54,1)
    L(z.outputs[0],grad.inputs[0])
    noise=new('TexNoise')
    noise.inputs['Scale'].default_value=4.3
    noise.inputs['Detail'].default_value=7
    noise.inputs['Roughness'].default_value=.617
    L(tc.outputs['Normal'],noise.inputs[0])
    clouds=new('ValToRGB')
    clouds.color_ramp.elements[0].position=.501
    clouds.color_ramp.elements[1].position=.668
    L(noise.outputs[0],clouds.inputs[0])
    mix=new('MixRGB')
    L(clouds.outputs[0],mix.inputs[0])
    L(grad.outputs[0],mix.inputs[1])
    mix.inputs[2].default_value=(1.27,1.3,1.28,1)
    bg=nt.nodes.get('Background')
    L(mix.outputs[0],bg.inputs[0])
    ray=new('LightPath')
    mult=new('Math')
    mult.operation='MULTIPLY_ADD'
    mult.inputs[1].default_value=max(0,.71-power)
    mult.inputs[2].default_value=power
    L(ray.outputs['Is Camera Ray'],mult.inputs[0])
    L(mult.outputs[0],bg.inputs[1])
def light(p,at,watts,diam,color=(1,.877,.701),kind='AREA',shadow=True):
    data=bpy.data.lights.new(kind,kind)
    o=link(kind,data)
    o.location=p
    o.rotation_euler=(Vector(at)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    data.energy=watts
    data.color=color
    data.use_shadow=shadow
    if kind=='SUN':data.angle=radians(diam)
    if kind=='AREA':
        data.shape='DISK'
        data.size=diam
    if kind=='SPOT':
        data.spot_size=radians(diam)
        data.spot_blend=.76
        data.shadow_soft_size=.18
    return o
def camera(p,target,lens=44,ortho=0,shift=0):
    cam=bpy.data.cameras.new('Camera')
    obj=link('Camera',cam)
    obj.location=p
    obj.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam.lens=lens
    cam.clip_start=.035
    cam.clip_end=460
    cam.shift_y=shift
    if ortho:
        cam.type='ORTHO'
        cam.ortho_scale=ortho
    sc.camera=obj
    return obj
def south():
    scene('South')
    sky(.16)
    light((-56,-29,39),(0,0,0),5.62,1.28,(1,.857,.695),'SUN')
    light((0,-22,19),(0,9,10),530,31,(.75,.85,1),shadow=False)
    camera((4.3,-45.5,2.79),(0,1,10.1),30.6,shift=.041)
def court():
    scene('Court')
    sky(.276)
    light((-32,-34,86),(0,0,0),3.15,1.34,(1,.861,.686),'SUN')
    light((0,-32,17),(0,-12,6),3145,27,(1,.903,.773),shadow=False)
    for s in [-1,1]:
        light((s*29,-14,11),(s*29,-15,1),2400,15,(1,.801,.575),shadow=False)
    camera((0,-47.4,6.133),(0,-17,9.3),15.7,shift=.012)
def heroes():
    scene('Exhibit')
    sky(.069)
    light((-3.35,-.91,4.813),(-1.59,2,1.11),227,2.4,(1,.881,.732))
    light((-1.91,1.572,6.214),(.616,3.57,2.43),375,1.72,(1,.79,.587))
    light((4.1,4.257,5.35),(.67,3.6,2.741),390,2.06,(.754,.869,1))
    light((2.616,-.971,3.513),(0,3,1.871),107,3.9,(.667,.808,1),shadow=False)
    for x in [-6,-3,0,3,6]:light((x-1.515,6.15,4.58),(x,7.362,2.151),175,78,(1,.827,.646),'SPOT')
    # Bring one of the same ceramic groups into the study, at its authored scale.
    load(PROTOS['BM_17','B']['source'],(2.28,2.25,.822),-14)
    load(PROTOS['BM_19','A']['source'],(2.28,2.25,0),s=(.45,.53,.609))
    camera((-.786,-5.872,2.073),(-.035,3.297,1.921),39.8)
def setup(i):
    global view,sc,geo,mats
    view=i
    bpy.ops.wm.read_factory_settings(use_empty=True)
    geo={}
    mats={}
    sc=bpy.context.scene
    sc.render.engine='BLENDER_EEVEE'
    sc.eevee.taa_render_samples=5 if quick else 36
    sc.eevee.use_fast_gi=True
    sc.eevee.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
    sc.eevee.fast_gi_distance=2.02 if i in (1,2) else .561
    sc.eevee.fast_gi_quality=.7
    sc.eevee.fast_gi_ray_count=4
    sc.render.resolution_x=1600
    sc.render.resolution_y=900
    sc.render.resolution_percentage=60 if quick else 100
    sc.render.image_settings.file_format='PNG'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    if i<=len(TARGETS):sc.render.filepath=str((ROOT/'.tmp' if quick else ROOT/'renders/phase2')/(TARGETS[i-1]+'.png'))
def render(i):
    setup(i)
    print('PREPARE',i,flush=True)
    [south,court,heroes,exploded,lineup][i-1]()
    print('EEVEE',i,sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
def solid(name,rgb,emit=False,rough=.62):
    if name in mats:return mats[name]
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    if emit:
        node=tree.nodes.new('ShaderNodeEmission')
        node.inputs[0].default_value=(*rgb,1)
        tree.links.new(node.outputs[0],tree.nodes.get('Material Output').inputs[0])
    else:
        bs=tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*rgb,1)
        bs.inputs['Roughness'].default_value=rough
    mats[name]=mat
    return mat
def studio_floor():
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.017))
    bpy.context.object.data.materials.append(solid('Graphite',(.049,.068,.089),False,.49))
def screen(x,y,z=0):
    c=sc.camera
    return c.location+c.rotation_euler.to_matrix()@Vector((x,y,-c['distance']+z))
def screen_plane(x,y,z,w,h,mat):
    data=bpy.data.meshes.new('rule')
    data.from_pydata([(a*w/2,b*h/2,0) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]],[],[(0,1,2,3)])
    obj=link('rule',data)
    obj.rotation_euler=sc.camera.rotation_euler
    obj.location=screen(x,y,z)
    obj.visible_shadow=False
    data.materials.append(mat)
    return obj
def label(x,y,text,size,mat,align='LEFT',z=9,font='segoeuib'):
    data=bpy.data.curves.new('Label','FONT')
    data.body=text
    data.align_x=align
    data.align_y='CENTER'
    data.size=size
    data.font=bpy.data.fonts.load('C:/Windows/Fonts/'+font+'.ttf',check_existing=True)
    data.materials.append(mat)
    obj=link(text,data)
    obj.location=screen(x,y,z)
    obj.rotation_euler=sc.camera.rotation_euler
    obj.visible_shadow=False
def legend():
    white=solid('Ivory',(1.58,1.63,1.71),True)
    gold=solid('Ochre',(2.04,.971,.091),True)
    fine=solid('Rule',(.158,.208,.241),True)
    return white,gold,fine
def exploded():
    sky(.224)
    p=(0,-33,13.3)
    aim=(0,0,3.79)
    cam=camera(p,aim,ortho=16)
    cam['distance']=(Vector(p)-Vector(aim)).length
    white,gold,fine=legend()
    studio_floor()
    light((-6,-8,12),(-2,0,3),1840,6.8,(1,.851,.701))
    light((9,-5,9),(3,0,3),1135,5.5,(.699,.804,1))
    light((-1,4,9),(0,0,3),1762,6.2,(.768,.851,1))
    light((7,1,4),(2,0,1),432,3.4,(1,.676,.392))
    # Three independently scaled studies. Both states of each pair use the same scale.
    def study(k,left,right,y,h,zoom,spread,turn):
        rec=PROTOS['BM_%02d'%k,'A']
        pieces=json.loads((EX/rec['parts_manifest']).read_text('utf8'))['zones']
        R=Matrix.Rotation(radians(turn),3,'Z')
        q=Vector((0,0,h*.5))
        if k==15:q.y=-.11
        a=screen(left,y)-R@q*zoom
        b=screen(right,y)-R@q*zoom
        load(rec['source'],a,-turn,zoom)
        for j,z in enumerate(pieces):
            i=j-(len(pieces)-1)*.5
            mid=Vector(z['centroid_m'])
            if k==15:
                off=Vector((spread*i,-.045*abs(i),.115*sin(j*1.89)))
                tilt=Matrix.Rotation(radians(-4.5+i*3),3,'Z')@Matrix.Rotation(.037*sin(j*4),3,'Y')
            else:
                off=Vector((.105*sin(j*2.67),.05*cos(j*2.4),spread*i))
                tilt=Matrix.Rotation(radians(6*sin(j*2)),3,'Y')@Matrix.Rotation(radians(4*cos(j*1.7)),3,'X')
                if k==1:
                    off.x=[-.15,.04,-.195,.136,-.112,.15][j]
                    off.z=[-.822,-.526,-.082,.189,.624,.831][j]
                    tilt=Matrix.Rotation(radians([-3,3,-4,2,-2,4][j]),3,'Y')
            ang=R@tilt
            loc=b+R@mid*zoom-ang@mid*zoom+off
            load(z['source'],loc,s=zoom,R=ang.to_euler())
        if k==12:
            # The unbroken separate tablet remains visible as the cover comes away.
            for pos in [a,b]:load(PROTOS['BM_13','A']['source'],pos+R@Vector((0,.024,.754))*zoom,-turn,zoom)
    study(1,-6.45,-3.876,-.121,13.716,.392,.243,-16)
    study(12,.37,4.741,1.743,2.3,1.014,.16,-15)
    study(15,.031,4.836,-2.106,1,2.07,.212,-12)
    screen_plane(0,3.627,9,15.126,.012,fine)
    screen_plane(-2.295,-.113,9,.012,7.1,fine)
    screen_plane(2.745,-.217,9,9.548,.012,fine)
    label(-7.54,4.036,'BRITISH MUSEUM',.325,white)
    label(7.54,4.031,'FRACTURE STUDIES    /    INTACT  +  SEPARATED',.196,gold,'RIGHT')
    label(-7.469,-3.965,'01     IONIC COLUMN     /     06 ZONES',.216,gold)
    label(-1.796,.083,'12     ROSETTA CASE     /     05 ZONES',.187,gold)
    label(-1.796,-3.965,'15     PARTHENON FRIEZE     /     06 ZONES',.205,gold)
def lineup():
    sky(.305)
    aim=(-1.54,-.865,2.331)
    p=(-20.54,9.835,8.22)
    cam=camera(p,aim,ortho=13.75)
    cam['distance']=(Vector(p)-Vector(aim)).length
    studio_floor()
    white,gold,fine=legend()
    light((-6,2,10),(0,0,1.5),1725,5.5,(1,.882,.712))
    light((4,-5,9),(0,0,2.5),2337,6.48,(.762,.861,1))
    light((-1,9,4),(0,0,2),740,4.2,(1,.788,.611))
    light((-5,-5,6),(0,0,2),916,4.2,(.641,.795,1))
    load('Equipment/SM_Excavator_Preview.glb')
    load('Calibration/SM_Scale_180cm.glb',(-2.265,-1.9,0),-46)
    load('Calibration/SM_Calibration_1m.glb',(-2.24,2.985,0),yaw=105)
    # An orthographic detail of the actual independent scoop, looking into its throat.
    # From the vehicle's left side the teeth otherwise hide behind one another.
    T=cam.rotation_euler.to_matrix()@Matrix.Rotation(.236,3,'Y')@Matrix.Rotation(pi-.488,3,'X')
    load('Equipment/SM_Excavator_Bucket.glb',screen(1.81,3.363,2.7),s=1.08,R=T.to_euler())
    label(1.79,2.047,'FIVE-TOOTH EDGE',.157,white,'CENTER')
    screen_plane(4.938,0,5.61,4,8,solid('Panel',(.016,.029,.046),True))
    screen_plane(2.943,0,5.7,.014,8,fine)
    label(-6.373,3.421,'04    TRACKED EXCAVATOR',.259,gold)
    label(-6.373,3.049,'3.80 m  BOOM      /      2.65 m  STICK      /      1.05 m  BUCKET',.159,white)
    label(-6.373,-3.469,'SITE SCALE    /    1.00 m  CUBE    +    1.80 m  OPERATOR',.177,white)
    for y in [1.231,-1.269]:screen_plane(4.894,y,8,3.407,.01,fine)
    for name,xyz,ang,scale,title in [
        ('FistGlove',(4.94,1.94,6.55),(.077,.07,-.15),7.38,'01    IMPACT GLOVES'),
        ('WoodenMallet',(3.764,-.715,6.55),(-.17,1.079,-.173),3.94,'02    OAK MALLET'),
        ('IronSledgehammer',(3.678,-3.191,6.55),(-.12,1.103,-.089),2.833,'03    STEEL SLEDGE')]:
        # Rotate from the asset front (-Y) into the camera plane.
        A=cam.rotation_euler.to_matrix()@Matrix.Rotation(-pi/2,3,'X')
        from mathutils import Euler
        B=A@Euler(ang).to_matrix()
        load('Equipment/SM_Tool_'+name+'.glb',screen(*xyz),s=scale,R=B.to_euler())
        label(3.29,{'FistGlove':1.534,'WoodenMallet':-.982,'IronSledgehammer':-3.49}[name],title,.206,gold)
    light(screen(4.49,3.438,9.39),screen(4.916,-.28,6.03),553,4.6,(1,.913,.785))
    light(screen(6.322,-2.409,8.169),screen(4.96,-1.35,6.03),185,2.34,(.749,.887,1))
if __name__=='__main__':
    for i in [int(s) for s in args if s.isdigit()] or range(1,6):render(i)
