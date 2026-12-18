"""Local scenic sets. The level owns placement; visualisation reads these same transforms."""
from museum_export import *
from museum_arch import arcblock,arched
def level():
    proto=[json.loads(p.read_text('utf8')) for p in sorted(BM.glob('BM_*/asset*.json'))]
    by={(p['type_id'],p['variant']):p for p in proto}
    inst=[]
    bg=[]
    pads=[]
    counters={}
    def put(i,p,v='A',yaw=0,s=(1,1,1)):
        key=tid(i)
        assert (key,v) in by
        counters[key]=counters.get(key,0)+1
        stable='BM.%s.%s.%04d'%(scene,key,counters[key])
        inst.append(dict(stable_id=stable,scene=scene,type_id=key,variant=v,pos_uvh_m=vec(p),rotation_ue_deg=dict(pitch=0,yaw=yaw,roll=0),scale=s))
    def back(name,m,pos=O,**kwargs):
        obj=asset(BM/'Static'/f'SM_{name}.glb',m)
        bg.append(dict(**obj,scene=scene,name=name,pos_uvh_m=pos,rotation_ue_deg=dict(pitch=0,yaw=0,roll=0),scale=(1,1,1),**kwargs))
    def floor(name,w,d,h=0,center=(0,0),key='PLAZA'):
        g=Model()
        g.box((0,0,-.16),(w,d,.32),key,.012)
        back(name,g,(*center,h),collision='walkable')
    scene='South'
    floor('Forecourt',154,112,0,(0,-20))
    floor('PorticoFloor',112.78,21.72,1.676,(0,9.26),'LS')
    base=Model()
    base.box((0,9.26,.689),(112.73,21.72,1.378),'LS')
    for s in (-1,1):
        base.box((s*37.62,-1.916,.841),(37.11,.632,1.682),'LS',.062)
        base.box((s*37.62,-1.923,1.694),(37.14,.702,.133),'MA',.021)
        base.box((s*42.65,-11.61,.838),(27.48,20.03,1.676),'LS',.032)
    back('Stylobate',base,collision='walkable')
    # A series of continuous architraves under the separately destructible frieze.
    trim=Model()
    def bands(x,y,w,turn=False,wing=False):
        def add(z,h,d,mat='LS',b=.013):trim.box((x,y,z+h/2),(d,w,h) if turn else (w,d,h),mat,b)
        for z,h,d in [(15.392,.171,2.02),(15.563,.46,1.852),(16.023,.066,1.978),(16.089,.34,1.868),(16.429,.12,1.971),(16.549,.481,1.926),(17.03,.082,2.02),(17.112,.158,2.163)]:add(z,h,d)
        if wing:
            for z,h,d in [(17.27,1.841,1.94),(19.111,.194,2.11),(19.305,.326,2.359),(19.631,.449,2.22),(20.08,.19,2.394)]:add(z,h,d)
    for i in range(8):
        put(1,((i-3.5)*4.65,0,1.676))
        put(4,((i-3.5)*4.5,0,17.27),s=(1.125,1,1))
    bands(0,0,36)
    for i in range(6):put(3,((i-2.5)*6.35,-3.7,0))
    for s in (-1,1):
        for j in range(2):
            put(2,(s*16.275,(j+1)*4.65,1.676),yaw=90)
            put(4,(s*16.275,1.2+(j+.5)*3.45,17.27),yaw=90,s=(.8625,1,1))
        bands(s*16.275,4.65,6.9,True)
        for j in range(3):
            put(2,(s*(16.275+4.65*(j+1)),9.3,1.676))
            put(4,(s*(15.08+5.45*(j+.5)),9.3,17.27),s=(5.45/4,1,1))
        bands(s*23.255,9.3,16.35)
        for j in range(7):put(2,(s*30.225,9.3-(j+1)*4.25,1.676),yaw=s*90)
        bands(s*30.225,-5.575,27.35,True,True)
        for j in range(6):put(2,(s*(30.225+(j+1)*4.17),-20.45,1.676))
        for j in range(5):put(4,(s*(29.025+(j+.5)*5.473),-20.45,17.27),s=(5.473/4,1,1))
        bands(s*42.708,-20.45,27.366)
        trim.box((s*43.163,-5.27,16.13),(23.462,28.91,.44),'LS')
    trim.box((0,6.76,15.923),(30.691,12.011,.738),'LS')
    trim.box((0,7.42,20.035),(33.438,12.497,.38),'LS')
    trim.cyl((0,.52,24.25),(0,.52,30.781),.048,'PA')
    trim.ball((0,.52,30.812),.086,'BR')
    back('EntablatureReturns',trim)
    put(5,(0,1.07,20.27))
    for j in range(5):put(6,((j-2)*7.2,-.419,20.475),chr(65+j))
    rear=Model()
    rear.box((0,14.49,13.988),(112.5,1.1,9.652),'LS')
    rear.box((0,14.563,5.414),(112.5,1.077,7.488),'DARK')
    for s in (-1,1):
        for j in range(12):put(20,(s*(8.642+j*4),13.98,1.676))
        for j in range(6):
            x=s*(32.78+j*4.1)
            rear.box((x,-3.456,8.796),(4.098,24.6,14.24),'LS')
        for j in range(7):
            y=-14.21+j*3.52
            rear.box((s*30.673,y,7.48),(.101,1.82,4.88),'GLAZE')
            for yy in [-.95,.95]:rear.box((s*30.617,y+yy,7.48),(.24,.141,5.22),'MA')
        for j in range(13):
            x=s*(7.58+j*3.78)
            for z in (5.719,11.822):
                rear.box((x,13.327,z),(1.689,.21,3.781),'GLAZE',.021)
                for xx in [-.912,0,.912]:rear.box((x+xx,13.198,z),(.12,.21,4.007),'MA')
                for zz in (-1.978,-.645,.645,1.978):rear.box((x,13.168,z+zz),(1.934,.22,.114 if abs(zz)>1 else .054),'MA')
                rear.box((x,13.113,z+2.156),(2.319,.378,.171),'LS',.023)
    for x in [-4.65,0,4.65]:
        put(7,(x,13.504,1.676))
        for s in [-1,1]:
            rear.box((x+1.966*s,13.49,5.459),(.694,.801,7.566),'LS',.023)
            rear.box((x+1.702*s,13.024,4.713),(.225,.302,6.079),'MA',.017)
        for j in range(4):rear.box((x,13.193,7.846+j*.144),(3.835+j*.216,.816,.144),'LS',.015)
        rear.box((x,13.517,8.796),(4.63,.73,.731),'LS')
    for z in [9.188,14.39,15.201]:rear.box((0,13.546,z),(112.51,1.01,.266),'LS',.017)
    for s in [-1,1]:
        x=s*9.30
        banner=Model()
        banner.box((0,0,4.931),(2,.084,5.862),'FLAG',.011)
        for h in [2,7.89]:banner.cyl((-1.162,0,h),(1.162,0,h),.059,'BR')
        back('SouthBanner'+str(s),banner,(x,-.32,0))
        for j in range(2):put(21,(s*(7.02+j*6.833),-7.791,0))
        # Cast lamp posts and spherical lanterns.
        for u in [20.339,25.184]:
            x=s*u
            rear.turn((x,-6.781,0),[(0,.34),(.156,.34),(.23,.253),(.483,.231),(.641,.139),(.8,.128),(3.135,.068),(3.283,.181),(3.382,.227)],'STEEL',24)
            for j in [-1,0,1]:
                xx=x+j*.561
                z=4.187 if j==0 else 3.72
                rear.tube([(x,-6.781,3.188),(xx,-6.781,3.226),(xx,-6.781,z-.231)],.044,'STEEL')
                rear.ball((xx,-6.781,z),(.239,.239,.28),'PA',24)
                for a in [-.201,0,.201]:rear.torus((xx,-6.781,z+a),.245 if a==0 else .181,.019,'STEEL')
                rear.ball((xx,-6.781,z+.301),.063,'BR')
    back('SouthGallery',rear)
    scene='Court'
    floor('CourtPaving',73,97,key='LS')
    for i in [8,9]:
        for k in range(48):
            v='A' if not k else f'R{k:02d}'
            put(i,by[tid(i),v]['offset_m'],v)
    for j in range(24):
        a=j*pi/12
        put(10,(22*sin(a),3-22*cos(a),0),'B' if not j else 'A',-j*15)
    for v in ['A','B']:put(11,vec(by[tid(11),v]['offset_m'])+[0,3,0],v)
    drum=Model()
    drum.cyl((0,3,15.83),(0,3,15.995),21.744,'PA',192)
    drum.torus((0,3,15.788),22.14,.083,'BR',192,8)
    for i in [-1,1]:
        x=i*3.283
        a=asin(x/22)
        m=Model()
        m.box((0,0,7.907),(2,.074,14.694),'FLAG',.011)
        drum.extend(m.move((x,3-22.439*cos(a),0),rot(a)))
    back('ReadingRoof',drum)
    gallery=Model()
    for s in [-1,1]:
        for w,d,turn in [(96,36.5,True),(73,48.5,False)]:
            g=Model()
            g.box((0,.351,6.985),(w,.73,13.97),'LS')
            for z,h,y in [(1.011,2.02,.19),(5.812,.212,.412),(6.132,.115,.326),(12.613,.217,.449),(13.211,.771,.629),(13.812,.238,.953)]:
                g.box((0,-y/2,z),(w,y,h),'LS',.018)
            n=round(w/4.391)
            for j in range(n):
                u=(j+.5-n*.5)*w/n
                for z in [3.779,9.022]:
                    g.box((u,-.097,z),(2.051,.195,3.941),'GLAZE',.018)
                    for off in [-1,0,1]:g.box((u+off*1.047,-.231,z),(.132 if off else .054,.154,4.051),'MA',.009)
                    for l in range(5):g.box((u,-.205,z+(l-2)*.941),(2.076,.14,.063),'PA')
                    g.box((u,-.24,z+2.151),(2.584,.533,.253),'LS',.022)
                x=u+w/n/2
                g.box((x,-.322,6.825),(.612,.73,11.673),'LS',.031)
                for z in [1.001,12.378]:g.box((x,-.431,z),(.971,.942,.372),'MA',.035)
            gallery.extend(g.move((s*d,0,0) if turn else (0,s*d,0),rot(-s*pi/2 if turn else (pi if s<0 else 0))))
    back('CourtGallery',gallery)
    scene='Exhibit'
    floor('ExhibitFloor',32,18,key='MA')
    for y in [-8.43,7.95]:
        for j in range(8):put(20,((j-3.5)*4,y,0),yaw=180 if y<0 else 0)
    for j in range(12):put(15,((j-5.5)*1.5,7.414,1.663),chr(65+j%4))
    for s in [-1,1]:
        for y in [-5.59,-1.66,2.53,5.888]:put(18,(s*10.775,y,0))
        for j in range(6):
            p=(s*13.02,-5.94+2.11*j,0)
            put(16,p,yaw=s*90)
            put(17,vec(p)+[0,0,.4565],chr(65+((j+int(s>0))%4)),yaw=s*90)
        for j in range(2):put(21,(s*(5.64+2.58*j),-4.076,0))
    put(12,(-1.638,2.05,0))
    put(13,(-1.638,2.074,.754))
    put(14,(.616,3.574,1.35))
    for p in [(.616,3.574,0),(6.336,3.574,0),(-6.336,3.574,0),(-5.116,-1.606,0)]:put(19,p)
    hall=Model()
    for s in [-1,1]:hall.box((15.947*s,0,3.752),(.232,17,.0+7.504),'PL')
    hall.box((0,0,7.592),(32,17,.193),'PL')
    for i in range(-7,8):
        hall.box((2.137*i,0,7.31),(.237,17,.362),'MA',.033)
        for j in range(7):
            hall.box((i*2.137,(j-3)*2.144,7.45),(1.66,1.623,.171),'SAND',.02)
    for j in range(8):hall.box((0,(j-3.5)*2.144,7.303),(32,.239,.39),'MA',.03)
    for z in [1.573,2.752]:hall.box((0,7.227,z),(18.569,.29,.105),'GR',.009)
    back('Galleries',hall)
    platform=Model()
    platform.box((0,0,-.118),(5.12,5.2,.229),'STEEL',.039)
    for i in range(21):platform.box(((i-10)*.241,0,-.003),(.229,5.052,.006),'RUB')
    for s in (-1,1):
        for j in range(18):platform.box((s*2.423,(j-8.5)*.269,.002),(.208,.149,.009),'YEL',.002,rot(.26))
    padmesh=asset(BM/'Static/SM_Workpad.glb',platform)
    starts={'South':(0,-11,0),'Court':(0,-40,0),'Exhibit':(0,-4.63,0)}
    for scene,p in starts.items():
        pads.append(dict(id=scene+'.Start',scene=scene,kind='PlayerStart',pos_uvh_m=p))
        pads.append(dict(id=scene+'.Safe',scene=scene,kind='on_foot',pos_uvh_m=vec(p)+[1,0,0]))
        pads.append(dict(id=scene+'.Base',scene=scene,kind='vehicle',source=padmesh['source'],pos_uvh_m=vec(p)+[4,0,0],active_on_demand=True))
    # Proposed lift positions. Trace target and collision clearance must be replayed in UE.
    for a in inst:
        def transform(p):
            return rot(radians(-a['rotation_ue_deg']['yaw']))@(vec(p)*a['scale'])+a['pos_uvh_m']
        key=a['type_id']
        b=by[key,a['variant']]
        lo,hi=vec(b['bounds_m'])
        target=transform((lo+hi)/2)
        if key in ('BM_01','BM_02','BM_18','BM_20'):target[2]=a['pos_uvh_m'][2]+1.84
        if key=='BM_10':target=transform((0,-.043,2.19))
        if key in ('BM_08','BM_09'):
            mesh=json.loads((BM/'lattice.json').read_text('utf8'))
            f=mesh['triangles'][69*b['zone_index']+34]
            target=vec([mesh['vertices_uvh_m'][q] for q in f[:2 if key=='BM_09' else 3]]).mean(0)
        a['aim_uvh_m']=target
        if byid[key]['min_tier']!=4:continue
        direct=vec([0,-1,0])
        if a['scene']=='Court':
            direct=unit((target-[0,3,0])*[1,1,0])
            if key=='BM_09' and np.linalg.norm((target-[0,3,0])*[1,1,0])>30:direct=-direct
        elif a['scene']=='Exhibit':direct=vec([0,-1 if target[1]>0 else 1,0])
        elif key=='BM_02' and 29<abs(target[0])<31 and target[1]>-20:direct=vec([-np.sign(target[0]),0,0])
        pad=target+direct*5.291
        pad[2]=max(0,target[2]-2.746)
        if key in ('BM_01','BM_02','BM_20') and a['scene']=='South':pad[2]=1.676 if pad[1]>-1.6 else 0
        pads.append(dict(id=a['stable_id']+'.Lift',scene=a['scene'],source=padmesh['source'],kind='vehicle',active_on_demand=True,pos_uvh_m=pad,aim_uvh_m=target,target_id=a['stable_id'],yaw_ue_deg=degrees(atan2(-direct[0],-direct[1]))))
    assert counters=={k:v['count'] for k,v in byid.items() if k.startswith('BM_')}
    write(BM/'level.json',dict(schema=1,map='BM',catalog_version=catalog['version'],catalog_sha256=sha(ROOT/'docs/MODULE_CATALOG.json'),source_unit='m',
      axes='local u,v,h -> glTF u,h,-v -> UE cm 100*(v,u,h)',scenes=list(starts),prototypes=proto,instances=inst,backgrounds=bg,workpads=pads,platform=padmesh,totals=catalog['by_level']['BM']))
    print(len(proto),'prototypes',len(inst),'instances',len(bg),'static',len(pads),'pads')
