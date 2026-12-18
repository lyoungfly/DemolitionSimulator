"""Blender 5.1. Parametric, metre-scale surroundings. No priced geometry is exported here."""
import sys, json, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import bpy
from mathutils import Euler
B=EX/'UpgradeB'
B.mkdir(exist_ok=True)
seed=random.Random(650137)
U=seed.uniform
both=(-1,1)
scene={k:{} for k in ['BM','WH','FC']}
models={}
bpy.ops.wm.read_factory_settings(use_empty=True)
coll={}
for c in ['BM','WH','FC','Equipment']:
    coll[c]=bpy.data.collections.new(c)
    bpy.context.scene.collection.children.link(coll[c])
    coll[c].hide_viewport=c!='FC'
    coll[c].hide_render=c!='FC'
def save(name,m):
    assert name not in models
    path=B/('SM_'+name+'.glb')
    rec=asset(path,m)
    mesh=bpy.data.meshes.new(name)
    groups=project(m)
    # Keep the same hard shading boundaries, slot ordering and UV0 in the .blend.
    vv=np.concatenate([a[0].reshape(-1,3) for a in groups.values()]).astype('f')
    mesh.vertices.add(len(vv));mesh.vertices.foreach_set('co',vv.ravel())
    mesh.loops.add(len(vv));mesh.loops.foreach_set('vertex_index',np.arange(len(vv),dtype='i'))
    mesh.polygons.add(len(vv)//3);mesh.polygons.foreach_set('loop_start',np.arange(0,len(vv),3,dtype='i'))
    mi=[]
    for i,(k,g) in enumerate(groups.items()):
        mat=bpy.data.materials.get(k) or bpy.data.materials.new(k)
        mesh.materials.append(mat)
        mi.extend([i]*len(g[0]))
    mesh.polygons.foreach_set('material_index',np.asarray(mi,dtype='i'))
    mesh.update(calc_edges=True)
    mesh.uv_layers.new(name='UVMap').data.foreach_set('uv',np.concatenate([g[2].reshape(-1,2) for g in groups.values()]).astype('f').ravel())
    models[name]=rec
    print(name,rec['triangles'],flush=True)
def put(code,name,pos=O,a=0,s=1):
    if np.isscalar(s):s=(s,s,s)
    scene[code].setdefault(name,[]).append([*map(float,pos),degrees(a),*map(float,s)])
def ring(m,x,y,z,r,width,height,k,count=66):
    for j in range(count):
        t=tau*(j+.5)/count
        m.box((x+r*sin(t),y-r*cos(t),z),(2*r*tan(pi/count)+.012,width,height),k,0,rot(t))
def vegetation():
    for number,name in enumerate(('Plane','Oak','Magnolia','Elm','Cypress','Copse')):
        pine=number==4
        far=number==5
        m=Model()
        h=(14,13,9,16,14,13)[number]
        radius=(5.8,6.3,4,5.6,2.4,5.8)[number]
        trunk=vec([[.18*sin(i*.83),.14*cos(i*.8),h*(i/7)*(.89 if pine else .69)-.27] for i in range(8)])
        m.tube(trunk,[.54,.38,.33,.27,.225,.17,.12,.061],'BARK',9)
        if not far:
            for j in range(7):
                a=tau*j/7
                m.cyl((0,0,.71),(.92*cos(a),.92*sin(a),-.042),.21,'BARK',6,.073)
        verts=[];faces=[]
        def leaf(p,w,t,tilt):
            axis=vec([cos(t),sin(t),0])
            normal=vec([-sin(t)*sin(tilt),cos(t)*sin(tilt),cos(tilt)])
            i=len(verts)
            verts.extend([p+w*(axis*x+normal*y) for x,y in ((-.53,-.51),(.53,-.51),(.53,.51),(-.53,.51))])
            faces.extend([[i,i+1,i+2],[i,i+2,i+3]])
        branches=9 if far else 29 if pine else 17
        for j in range(branches):
            f=j/(branches-1)
            a=j*2.39996+U(-.3,.3)
            d=radius*(1-.62*f if pine else sqrt(1-f*.81))*U(.64,.97)
            base=trunk[min(7,int(1.45+f*5.9))]
            top=vec([d*cos(a),d*sin(a),h*((.29+.66*f) if pine else (.54+.42*f))+U(-.75,.49)])
            q=base+(top-base)*.48+vec([U(-.57,.57),U(-.57,.57),.52 if not pine else -.31])
            m.tube([base,q,top],[.133,.092,.034],'BARK',6)
            for l in range(3 if far or pine else 5):
                b=a+U(-1.79,1.79)
                end=q+(top-q)*U(.37,1.08)+vec([cos(b),sin(b),U(.3,1.13)])*(.59 if pine else 1.4)
                m.cyl(q,end,.052,'BARK',5,.014)
                if not far:m.cyl((q+end)*.5,end+vec([sin(b),-cos(b),-.67])*.54,.027,'BARK',4,.009)
                for _ in range(6 if far else 11 if pine else 17):
                    w=U(2.3,4.22) if far else U(.87,1.69) if pine else U(.90,2.18)
                    leaf(end+vec([U(-.49,.49),U(-.5,.5),U(-.42,.49)])*w,w,U(0,tau),U(-1.53,1.56))
        m.append(Solid(verts,faces,'PINE' if pine else 'LIME' if number in (0,2) else 'SPRAY',False,False))
        save(name,m)
    for name,flower in [('Tuft',None),('Tulips','CORAL'),('Roses','ROSE'),('Jonquils','BUTTER')]:
        m=Model()
        for j in range(28 if not flower else 13):
            a=U(0,tau);x,y=U(-.23,.23),U(-.23,.23);h=U(.05,.19) if not flower else U(.21,.41)
            m.cyl((x,y,-.03),(x+.07*cos(a),y+.07*sin(a),h),.016 if not flower else .009,'GRASS',3,.002)
            if flower:
                end=vec([x+.07*cos(a),y+.07*sin(a),h])
                for i in range(4):
                    t=i*pi/2+a
                    m.cyl(end,end+vec([.038*cos(t),.038*sin(t),.076]),.014,flower,5,.043)
                m.cyl(end,end+[0,0,.071],.016,'BUTTER',5,.024)
        save(name,m)
    m=Model()
    m.box((0,0,.37),(1.515,.778,.798),'LEAVES',.143)
    verts=[];faces=[]
    # Tufts crossing the rounded core break up the silhouette and hide segment seams.
    for i in range(180):
        t=U(0,tau)
        if i%3:
            p=(U(-.77,.77),(-1 if i%2 else 1)*U(.353,.413),U(.08,.715))
        else:p=(U(-.745,.745),U(-.331,.331),U(.702,.79))
        leaf(vec(p),U(.18,.43),t,U(-1.33,1.33))
    m.append(Solid(verts,faces,'SPRAY',False,False))
    save('Yew',m)
def industrial():
    m=Model()
    m.box((0,0,-.174),(5.12,5.2,.309),'STEEL',.032)
    for j in range(9):
        m.box(((j-4)*.523,0,-.026),(.515,4.79,.052),'EDGE',.008)
    for j in range(23):
        for k in range(19):
            m.box(((j-11)*.199,(k-9)*.243,.003),(.142,.026,.007),'STEEL',0,rot((1 if (j+k)%2 else -1)*.76))
    for j in range(4):
        a=j*pi/2
        b=Model()
        b.box((0,-2.51,-.15),(5.16,.17,.29),'YEL',.016)
        for i in range(-9,10):
            b.box((.26*i,-2.514,-.019),(.122,.176,.043),'INK',0,rot(-.39))
            b.box((.26*i,-2.602,-.162),(.131,.013,.24),'INK',0,rot(.49,'Y'))
        if j!=2:
            for x in [-2.39,-1.17,0,1.17,2.39]:
                b.cyl((x,-2.44,0),(x,-2.44,1.04),.046,'YEL',8)
                b.box((x,-2.44,.068),(.143,.134,.124),'STEEL',.01)
            for z in [.51,1.04]:b.cyl((-2.43,-2.44,z),(2.43,-2.44,z),.043,'YEL',10)
        m.extend(b.move(R=rot(a)))
    save('LiftBed',m)
    m=Model()
    for s in both:
        for t in both:
            x,y=s*2.024,t*2.03
            m.box((x,y,-1.25),(.197,.208,2.5),'STEEL',.012)
            m.box((x,y,-2.412),(.414,.414,.176),'YEL',.021)
        for t in both:
            y=s*(2.01+.083*t)
            m.bar((-1.97*t,y,-.11),(1.97*t,y,-2.37),.165,.217,'YEL',.021)
            m.bar((s*2.003,t*1.97,-.16),(s*2.003,-1.97*t,-2.37),.134,.111,'STEEL',.014)
            m.cyl((-.05,y-.135,-1.24),(-.05,y+.135,-1.24),.171,'STEEL',12)
        m.cyl((-1.83,1.86*s,-2.37),(-.67,1.86*s,-.91),.116,'STEEL',10)
        m.cyl((-.67,1.86*s,-.91),(-.07,1.86*s,-.155),.069,'EDGE',10)
        m.box((0,2*s,-2.4),(4.08,.189,.156),'STEEL')
    save('LiftTower',m)
def terrain():
    for code in scene:
        m=Model()
        # A continuous terrain skirt starts under the playable slabs. The outer ring
        # descends through exponential fog well beyond the geometric horizon.
        # Shared vertices keep the foothills smooth. Each ridge has its own azimuth
        # profile so that the mountain strata never line up like radial pleats.
        verts=[];faces=[];n=640
        for k,(r,h) in enumerate(((.8,0),(115,0),(310,0),(390,3),(486,8),(623,3),(762,12),
                                    (910,19),(1070,8),(1360,24),(1730,44),(2090,33),(3900,-30),(12000,-35))):
            for j in range(n):
                t=tau*j/n
                z=h*(1+.42*cos(4*t+k*.67)+.32*sin(9*t-k*.84)+.13*sin(21*t+k)+.048*cos(72*t-k*.25)+.026*sin(139*t+k*.7))-.47
                verts.append((r*cos(t),r*sin(t),z))
                if k:
                    a,b=(k-1)*n+j,(k-1)*n+(j+1)%n
                    faces.extend(((a,a+n,b+n),(a,b+n,b)))
        m.append(Solid(verts,faces,'HILLS',True,False))
        save(code+'Horizon',m);put(code,code+'Horizon')
        m=Model()
        m.box((0,-16,-.224 if code!='FC' else -.226),(335,228 if code!='FC' else 316,.4),dict(BM='PLAZA',FC='COURT',WH='LAWN')[code])
        if code=='WH':
            m.box((0,69,1.252),(238,112,3.34),'LAWN')
            for s in both:
                # Join the two historic lawn slabs along a continuous eased grade.
                def bank(x,y):
                    f=min(1.,max(0.,(y+.9)/13.91))
                    return (s*x,y,.003+f*f*(3-2*f)*2.948+sin(x*.46)*sin(pi*f)*.135)
                for x in range(26,119,3):
                    for j in range(-1,14):
                        pts=[bank(x,j),bank(x+3,j),bank(x+3,j+1),bank(x,j+1)]
                        m.append(Solid(pts,[[0,1,2],[0,2,3]] if s>0 else [[0,2,1],[0,3,2]],'LAWN',False,True))
        save(code+'Apron',m);put(code,code+'Apron')
def london():
    for j,key in enumerate(('LONDON','SOOT','SAND','LS')):
        m=Model()
        w=10.4;h=14.24+j*.61
        m.box((0,4,h/2),(w,7.87,h),key)
        for f in range(4):
            z=1.74+f*3.34
            for i in (-1,0,1):
                x=3.17*i
                m.box((x,-.08,z+.132),(1.79,.35,2.58),'QUARRY')
                m.box((x,-.269,z+.132),(1.59,.052,2.35),'PANE')
                for s in both:
                    m.box((x+s*.85,-.33,z+.132),(.113,.255,2.39),'MA')
                for s in (0,-.26,.26):m.box((x+s*2,-.317,z+.132),(.042,.059,2.24),'PA')
                for r in (-.55,0,.55):m.box((x,-.315,z+.132+r),(1.51,.051,.054),'PA')
                m.box((x,-.31,z-1.052),(1.94,.44,.133),'MA')
                m.box((x,-.265,z+1.374),(1.993,.38,.159),'LS')
        for z in [.236,3.43,h-.62,h-.16,h+.075]:m.box((0,3.98,z),(w+.09,8.75,.149),'LS')
        m.rings([[(-5.18,-.29,h+.11),(5.18,-.29,h+.11),(5.18,8.22,h+.11),(-5.18,8.22,h+.11)],
                 [(-4.4,3.42,h+2.37),(4.4,3.42,h+2.37),(4.4,4.4,h+2.37),(-4.4,4.4,h+2.37)]],'SLATE')
        for s in both:
            m.box((s*4.62,3,h+1.39),(.83,1.62,3.71),key)
            for a in (-1,0,1):m.cyl((s*4.62,3+.53*a,h+3.16),(s*4.62,3+.53*a,h+3.76),.152,'TERRA',9)
        save('Bloomsbury'+str(j),m)
    for angle,y,n in [(0,61,8),(pi,79,8),(pi/2,87,7),(-pi/2,87,7)]:
        for j in range(-n,n+1):
            put('BM','Bloomsbury'+str(seed.randrange(4)),rot(angle)@vec([j*10.46,y,0]),angle,(1,1,U(.83,1.34)))
    m=Model()
    m.box((0,0,.21),(4.8,.5,.44),'GR',.052)
    for i in range(25):
        x=(i-12)*.19
        m.cyl((x,0,.29),(x,0,2.15),.023,'IR',7)
        m.turn((x,0,2.04),[(0,.031),(.092,.061),(.165,.073),(.34,.003)],'BR',6)
    for z in (.51,1.81,2.023):m.box((0,0,z),(4.8,.068,.057),'IR')
    m.box((-2.4,0,1.245),(.48,.48,2.49),'LS',.034)
    m.box((-2.4,0,2.433),(.65,.65,.179),'MA',.027)
    m.ball((-2.4,0,2.65),.17,'LS',12)
    save('Rail',m)
    m=Model()
    m.turn(O,[(0,.26),(.21,.22),(.29,.17),(.81,.155),(.93,.113),(1.2,.08),(3.99,.059),(4.17,.132),(4.33,.139)],'IR',12)
    m.turn(O,[(4.33,.14),(5.06,.315)],'GLOW',6)
    m.turn(O,[(5.054,.362),(5.16,.36),(5.43,.074),(5.58,.024)],'IR',6)
    for a in np.arange(6)*tau/6:m.cyl((.14*sin(a),.14*cos(a),4.31),(.33*sin(a),.33*cos(a),5.08),.024,'IR',6)
    save('GasLamp',m)
    m=Model()
    for s in both:
        m.cyl((s*.72,0,0),(s*.72,0,.48),.061,'IR',8)
        m.bar((.72*s,.2,.27),(.72*s,.42,.96),.053,.07,'IR')
    for j in range(5):
        m.box((0,-.225+j*.107,.474),(1.95,.095,.049),'OAK',.01)
        m.box((0,.26+.036*j,.565+j*.095),(1.95,.042,.083),'OAK',.01,rot(-.27,'X'))
    save('Bench',m)
    m=Model();m.turn(O,[(0,.186),(.082,.188),(.67,.116),(.813,.153),(.884,.113),(.94,.04)],'GR',12)
    save('Bollard',m)
    m=Model()
    for s in both:
        m.box((s*73,0,.01),(9.7,148,.074),'SLATE')
        for j in range(114):m.box((s*68,(j-56)*1.23,.069),(.33,1.216,.211),'GR',.013)
        for i in range(13):
            put('BM','Rail',(s*(8.3+i*4.8),-54,0))
            put('BM','Plane',(s*U(58.4,64.72),-51+8.94*i,0),U(0,tau),U(.76,1.29))
            put('BM','Rail',(s*65.64,-51.6+4.8*i,0),pi/2)
        for j in range(5):
            put('BM','Plane',(s*(16+j*10),-48+U(-2,2),0),U(0,tau),U(.8,1.17))
            put('BM','Bench',(s*(12+j*9),-39,0),pi+.12*s)
            put('BM','GasLamp',(s*12.6,-9-j*10.6,0))
            put('BM','Bollard',(s*(3.2+1.55*j),-32,0))
        for j in range(8):put('BM','Plane',(s*(31+j*4.12),-24-U(0,6),0),U(0,tau),U(.71,1.15))
    m.box((0,-67,.008),(142,10.1,.044),'SLATE')
    for i in range(111):m.box(((i-55)*1.24,-61.86,.068),(1.224,.32,.172),'GR',.012)
    for j in range(68):
        t=tau*j/68;w=U(10.4,19.8);z=U(14.5,28.1)
        # Leave all three independent gallery/court sets clear.
        r=342 if sin(t)>.55 else 142
        # Set back roof plant, chimney pots and repeated upper-storey openings.
        block=Model()
        skin=('SOOT','LS','SAND','LONDON')[j%4]
        block.box((0,0,z/2),(w,11.1,z),skin)
        for at in (z-.43,z+.08):
            block.box((0,0,at),(w+.48,11.62,.19),'LS')
        block.box((.08*w,.16,z+1.06),(.67*w,7.1,2.02),'SLATE')
        for s in both:
            block.box((s*.32*w,1.71,z+1.23),(1.01,1.87,3.97),skin)
            block.box((s*.32*w,1.71,z+3.28),(1.21,2.16,.23),'SOOT')
            for u in (-.54,.54):block.cyl((s*.32*w,1.71+u,z+3.32),(s*.32*w,1.71+u,z+4.06),.185,'TERRA',6)
        for floor in range(4):
            height=z-2.24-3.12*floor
            for x in np.linspace(-w*.39,w*.39,int(w/2.32)):
                block.box((x,-5.58,height),(1.23,.127,1.84),'PANE')
                block.box((x,-5.69,height-.97),(1.49,.232,.106),'LS')
            for side in both:
                for py in (-3.62,-1.21,1.21,3.62):block.box((side*w*.5,py,height),(.18,1.36,1.91),'PANE')
        m.extend(block.move((r*cos(t),r*sin(t),0),rot(t-pi/2)))
    save('LondonRoad',m);put('BM','LondonRoad')
    # Recessed flutes, base torus and brass rail-mounted exhibit lights.
    m=Model()
    angles=np.arange(216)*tau/216
    profile=.391-.021*np.power(.5+.5*np.cos(angles*24),.65)
    m.rings([np.column_stack([np.cos(angles)*profile*sc,np.sin(angles)*profile*sc,np.full(216,z)])
             for z,sc in ((.26,1.07),(.49,1.),(6.83,.91),(7.06,.98))],'LS',True)
    m.turn(O,[(0,.52),(.17,.52),(.2,.44),(.26,.47),(.33,.41)],'MA',42)
    m.turn(O,[(6.83,.36),(6.91,.41),(7.16,.54),(7.33,.56)],'LS',42)
    m.torus((0,0,.29),.427,.037,'LS')
    save('GalleryFlute',m)
    for x in [-3.08,3.39]:put('BM','GalleryFlute',(x,272.19,0))
    m=Model()
    for y in [-1.66,3.82]:
        m.box((0,y,7.18),(23.7,.097,.111),'STEEL')
        for x in [-9.4,-6.84,-4.21,-1.64,.63,3.16,5.66,8.2]:
            m.cyl((x,y,7.14),(x,y,6.95),.027,'IR',8)
            m.cyl((x,y,7.),(x,y+.14,6.72),.106,'STEEL',14)
            m.cyl((x,y+.14,6.72),(x,y+.15,6.695),.093,'GLOW',14)
    save('GalleryLighting',m);put('BM','GalleryLighting',(0,270,0))

if __name__=='__main__':
    exec(compile(Path(__file__).with_name('park_palace.py').read_text('utf8'),'park_palace.py','exec'))
