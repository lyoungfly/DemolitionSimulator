"""Proof views for the executive residence and the Hall of Supreme Harmony.
All geometry is reloaded from delivery GLBs. Multi-camera plates use disjoint
native-resolution EEVEE viewports with a graphite gutter. No photographic inserts.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
import render_phase2 as R
from render_phase2 import bpy,np,ROOT,EX,Vector,Matrix,load,sky,camera,light,scene,screen,screen_plane,label,solid,legend
from math import *
args=R.args
names=['wh_01_south_portico','wh_02_north_portico','wh_03_interiors','fc_01_front_facade','fc_02_roof_dougong_detail','fc_03_throne_and_bronzes','wh_fc_04_fracture_exploded']
def level(code):
    R.LEVEL=json.loads((EX/code/'level.json').read_text('utf8'))
    R.PROTOS={(p['type_id'],p['variant']):p for p in R.LEVEL['prototypes']}
def daylight(north=False):
    sky(.282)
    s=1 if north else -1
    light((s*44,s*57,48),(0,0,0),4.06,1.47,(1,.882,.738),'SUN')
    light((1,34*s,12),(0,14*s,8),2685,22,(.689,.814,1),shadow=False)
    light((-33,-12*s,33),(0,s*6,10),1.135,3.8,(1,.882,.69),'SUN',False)
def south():
    scene('Residence')
    daylight()
    camera((4.89,-70.43,5.34),(0,-11.5,10.16),34.42,shift=.009)
def north():
    scene('Residence')
    daylight(True)
    camera((-2.966,64.551,5.972),(0,14.26,11.713),32.73,shift=.023)
def oval(which):
    scene('Oval')
    sky(.173)
    light((2.788,.621,4.47),(0,2.384,.61),299,3.07,(1,.863,.67))
    light((-2.327,3.656,3.76),(0,.268,.767),342,2.88,(.738,.864,1))
    light((-.387,-1.785,4.858),(0,-.768,.14),236,3.67,(1,.812,.578),shadow=False)
    light((-.862,-.95,2.75),(0,2.803,1.008),159,2.162,(1,.887,.789),shadow=False)
    for s in [-1,1]:light((s*2.4,-3.266,3.014),(0,-4.996,1.289),116,1.867,(1,.827,.627))
    if which==0:camera((.313,-3.278,1.538),(0,2.94,2.113),24.29)
    if which==1:camera((-1.441,-.558,1.102),(0,2.48,.586),46.6)
    if which==2:camera((.76,-1.146,1.497),(0,-5.097,1.601),30.25)
def east():
    scene('East')
    sky(.198)
    for y in (-7.5,0,7.5):
        light((0,y,4.618),(0,y,0),244,2.35,(1,.756,.447),shadow=False)
        light((0,y,5.291),(0,y,6.8),143,2.44,(1,.744,.45),shadow=False)
        for s in [-1,1]:
            light((s*4.811,y,4.172),(0,y-.74,1.087),289,3.376,(1,.806,.546) if s<0 else (.812,.899,1))
    light((-2.88,-9.526,4.74),(-1,-4.818,.79),194,2.686,(1,.874,.714))
    light((2.419,-8.584,4.275),(-2.36,-4.029,1.124),231,2.162,(1,.88,.714))
    camera((3.572,-11.725,2.019),(-1.075,-1.173,3.004),19.36)
def place(code,i,v='A',p=(0,0,0),a=0,s=1):
    load(f'{code}/{code}_{i:02d}/SM_{code}_{i:02d}_{v}.glb',p,-a,s)
def viewport(i,name,w,h,fn):
    R.setup(i+5)
    print('PREPARE',i,name,flush=True)
    sc=R.sc
    sc.eevee.shadow_pool_size='1024'
    sc.eevee.shadow_ray_count=2 if not R.quick else 1
    sc.eevee.shadow_resolution_scale=.75 if i in (3,6) else 1
    scale=.6 if R.quick else 1
    sc.render.resolution_x=round(w*scale)
    sc.render.resolution_y=round(h*scale)
    sc.render.resolution_percentage=100
    sc.render.image_settings.color_mode='RGB'
    sc.eevee.fast_gi_distance=2.5 if i in (1,2,4) else .783
    if i<=3:level('WH')
    elif i<=6:level('FC')
    fn()
    sc.render.filepath=str(name)
    print('RENDER',name,flush=True)
    bpy.ops.render.render(write_still=True)
def sheet(path,panels):
    # Paste each full-resolution camera gate without sampling or changing its tonality.
    s=.6 if R.quick else 1
    w,h=round(1600*s),round(900*s)
    pixels=np.empty((h,w,4),np.float32)
    pixels[:]=[.055,.081,.109,1]
    for png,x,y in panels:
        im=bpy.data.images.load(str(png),check_existing=False)
        im.colorspace_settings.name='Non-Color'
        a,b=im.size
        block=np.empty((b,a,4),np.float32)
        im.pixels.foreach_get(block.ravel())
        left=round(x*s)
        bottom=h-round(y*s)-b
        pixels[bottom:bottom+b,left:left+a]=block
        bpy.data.images.remove(im)
    out=bpy.data.images.new('Camera plate',w,h,alpha=False,is_data=True)
    out.pixels.foreach_set(pixels.ravel())
    out.file_format='PNG'
    out.filepath_raw=str(path)
    out.save()
    bpy.data.images.remove(out)
def main(i):
    path=(ROOT/'.tmp' if R.quick else ROOT/'renders/phase2')/(names[i-1]+'.png')
    if i in [3,5,6]:
        config=[(0,0,902,548,lambda:oval(0)),(0,556,446,344,lambda:oval(1)),(454,556,448,344,lambda:oval(2)),(910,0,690,900,east)] if i==3 else (throne_panels() if i==6 else eave_panels())
        panels=[]
        for j,(x,y,w,h,fn) in enumerate(config):
            f=ROOT/'.tmp'/f'plate{i}_{j}{"d" if R.quick else ""}.png'
            viewport(i,f,w,h,fn)
            panels.append((f,x,y))
        sheet(path,panels)
    else:
        fn={1:south,2:north,4:lambda:front(),5:lambda:eaves(),7:lambda:fracture_plate()}[i]
        viewport(i,path,1600,900,fn)
    print('SAVED',path,flush=True)
def palace_subset(ids,statics,test=lambda r:True):
    for r in R.LEVEL['instances']+R.LEVEL['backgrounds']:
        if 'source' in r:
            if r['name'] not in statics:continue
            src=r
        else:
            if int(r['type_id'][-2:]) not in ids:continue
            src=R.PROTOS[r['type_id'],r['variant']]
        if test(r):load(src['source'],r['pos_uvh_m'],r['rotation_ue_deg']['yaw'],r['scale'])
def golden_hour():
    sky(.204)
    light((-66,-46,51),(0,0,4),4.68,1.06,(1,.847,.678),'SUN')
    light((34,15,43),(0,0,4),.728,1.49,(1,.87,.716),'SUN',False)
    light((16,-57,26),(0,-14,15),3616,23,(.751,.866,1),shadow=False)
def front():
    scene('Taihe')
    golden_hour()
    camera((.49,-109.74,8.973),(0,-5.5,14.912),39.371,shift=.007)
def eaves():
    palace_subset(range(7,18),{'PaintedRafterBeds','Clerestory','PlaqueBraces'},lambda r:r['pos_uvh_m'][0]>=12 or 'source' in r)
    golden_hour()
    light((23.543,-23.513,17.062),(27,-14,20.331),658,6.5,(1,.848,.622),shadow=False)
    camera((19.43,-24.548,19.891),(27.836,-14.534,22.695),51.91)
def register(plaque):
    palace_subset([7,8,10,11,12,13,14,27],{'PaintedRafterBeds','Clerestory','PlaqueBraces'},
                  lambda r:'source' in r or abs(r['pos_uvh_m'][0])<17 and r['pos_uvh_m'][1]<0)
    golden_hour()
    if plaque:
        light((-1.98,-20.716,20.127),(0,-17.337,19.342),189,2.62,(1,.806,.521))
        camera((.472,-21.876,18.479),(0,-17.218,19.314),45.662)
    else:
        light((2.766,-22.351,13.919),(5,-16.714,15.245),397,3.3,(1,.797,.574))
        camera((2.75,-22.64,14.494),(6.221,-16.747,15.087),34.141)
def eave_panels():
    return [(0,0,1600,503,eaves),(0,511,1056,389,lambda:register(False)),(1064,511,536,389,lambda:register(True))]
def throne_hall(detail):
    palace_subset([7,8,9,10,11,12,21,22,23,25,26],{'PaintedCoffers','Dais','JianJiSuiYou','HallGoldBricks','Clerestory','RearLattice','UpperRegister'})
    sky(.111)
    light((3.641,-2.817,15.716),(-.93,2.621,11.534),324,3.723,(1,.718,.387))
    light((-3.54,-2.733,12.961),(.916,2.791,11.425),192,3.171,(1,.882,.674))
    light((-.329,4.162,14.061),(0,1.214,10.619),339,2.274,(1,.719,.293))
    light((0,-4.97,13.035),(0,3.597,13.188),92,3.66,(.839,.9,1),shadow=False)
    for s in [-1,1]:
        light((s*2.766,-6.941,13.04),(s*4.117,-5.1,12.366),249,2.991,(1,.737,.386))
        light((s*2.532,-3.344,15.269),(s*3.769,5.646,14.418),398,3.16,(1,.844,.594))
    light((1.718,-.12,16.054),(0,2,19.47),409,2.114,(1,.794,.496))
    light((-1.113,3.631,16.816),(0,2.326,19.316),226,2.577,(.58,.789,1))
    if detail:camera((1.192,-.226,12.075),(0,1.993,19.588),23.247)
    else:camera((0,-8.627,11.779),(0,1.981,12.069),35.7)
def bronzes():
    # A non-billable comparative study using the delivered geometry at true scale.
    sky(.282)
    light((-4,-5,5),(0,0,.8),541,3.78,(1,.826,.583))
    light((2,2,5),(0,0,.531),826,3.47,(.67,.812,1))
    light((4.151,-1.284,3.74),(0,0,.839),341,2.79,(1,.672,.355))
    light((-.9,-5.835,2.317),(0,0,.813),124,3.76,(.714,.811,1),shadow=False)
    place('FC',18,p=(-1.396,.111,0),a=153)
    place('FC',19,p=(.149,-.145,0),a=43)
    place('FC',20,p=(1.504,.298,0),a=-17)
    load('FC/Static/SM_Terrace3.glb',(0,0,-.002))
    for i in range(-4,5):
        place('FC',3,p=(1.89*i,2.141,0))
        place('FC',2,p=(1.89*i+.945,2.141,0))
    load('FC/Static/SM_VermilionEnclosure.glb',(0,-30,-8.12))
    camera((.111,-6.521,2.171),(0,0,.883),49.45)
def throne_panels():
    return [(0,0,849,900,lambda:throne_hall(False)),(857,0,743,424,lambda:throne_hall(True)),(857,432,743,468,bronzes)]
def fracture_plate():
    sky(.231)
    eye=(0,-34,14.5)
    at=(0,0,4.07)
    cam=camera(eye,at,ortho=16)
    cam['distance']=(Vector(eye)-Vector(at)).length
    bpy.ops.mesh.primitive_plane_add(size=225,location=(0,0,-.081))
    bpy.context.object.data.materials.append(solid('Midnight',(.022,.045,.079),False,.48))
    white,gold,rule=legend()
    light((-6.58,-7.37,11.21),(-2,0,4),1419,5.64,(1,.87,.683))
    light((7.92,-5.14,9.373),(2,0,4),918,5.581,(.677,.838,1))
    light((.594,3.77,11.114),(0,0,4),1938,5.47,(.689,.801,1))
    light((-5.73,-2.39,2.934),(-4,0,1.57),199,3.117,(.669,.793,1))
    light((3,2.417,4.19),(3,0,1.47),115,3.25,(1,.796,.455))
    label(-7.631,4.082,'WHITE HOUSE    /    HALL OF SUPREME HARMONY',.287,white)
    label(7.614,4.067,'FRACTURE STUDIES     /     INTACT   +   SEPARATED',.181,gold,'RIGHT')
    screen_plane(0,3.707,9,15.266,.014,rule)
    for x in [-2.574,2.574]:screen_plane(x,-.245,9,.011,7.429,rule)
    screen_plane(0,-.183,9,15.266,.011,rule)
    def modelpts(p):
        doc,get=R.glb(EX/p)
        return np.vstack([R.local(get(q['attributes']['POSITION'])) for me in doc['meshes'] for q in me['primitives']])
    # Derive plate extents from the projected corners of the actual displaced
    # geometry, not from an approximate bounding sphere.
    def pair(code,i,column,row,turn,pitch,title,v='A',vertical=False):
        level(code)
        rec=R.PROTOS[f'{code}_{i:02d}',v]
        zones=json.loads((EX/rec['parts_manifest']).read_text('utf8'))['zones']
        x=column*5.15
        y=2.135 if not row else -1.766
        label(x-2.269,.104 if not row else -3.923,f'{code}  {i:02d}     /     '+title,.179,gold)
        label(x+2.263,.104 if not row else -3.923,f'{len(zones):02d}  ZONES',.132,white,'RIGHT')
        A=Matrix.Rotation(radians(turn),3,'Z')@Matrix.Rotation(radians(pitch),3,'X')
        plane=np.array(cam.rotation_euler.to_matrix())
        w,d,h=rec['size_wdh_m']
        basis=np.array(A)
        studies=[[(rec['source'],basis,np.zeros(3))],[]]
        for j,z in enumerate(zones):
            q=j-(len(zones)-1)*.5
            mid=np.array(z['centroid_m'])
            twist=Matrix.Rotation(radians(5.51*sin(j*2.682)),3,'Y')@Matrix.Rotation(radians(5.23*cos(j*1.947)),3,'Z')
            delta=np.array([.107*w*sin(j*1.851),.054*d*cos(j*3.413),.149*h*q]) if vertical else np.array([.143*w*q,.085*d*sin(j*2.67),.143*h*sin(j*2.081)])
            B=np.array(A@twist)
            studies[1].append((z['source'],B,(basis-B)@mid+delta))
        dims=[]
        for study in studies:
            poses=np.vstack([(modelpts(f)@ang.T+off)@plane for f,ang,off in study])
            dims.append((np.ptp(poses,axis=0),.5*(poses.min(0)+poses.max(0))))
        zoom=min(4.419/(dims[0][0][0]+dims[1][0][0]),2.795/max(dim[0][1] for dim in dims))
        gap=min(.544,4.72-zoom*(dims[0][0][0]+dims[1][0][0]))
        for side,study in enumerate(studies):
            dx=(-1 if side==0 else 1)*.5*(dims[1-side][0][0]*zoom+gap)
            c=screen(x+dx,y)
            for f,ang,off in study:
                pos=c+Vector((off-plane@dims[side][1])*zoom)
                load(f,pos,s=zoom,R=Matrix(ang).to_euler())
    pair('WH',13,-1,0,11,-9,'EAST ROOM CRYSTAL',vertical=True)
    pair('WH',17,0,0,-24,6,'RESOLUTE DESK')
    pair('FC',13,1,0,-23,21,'GLAZED EAVES','F03')
    pair('FC',2,-1,1,-18,0,'MARBLE PANEL')
    pair('FC',18,0,1,17,-6,'BRONZE CRANE',vertical=True)
    pair('FC',21,1,1,-22,1,'GILT THRONE')
if __name__=='__main__':
    for i in [int(v) for v in args if v.isdecimal()] or range(1,8):main(i)
