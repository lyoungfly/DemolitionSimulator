"""Shared Blender 5.1 builder for the second pair of metric scenic sets."""
from fracture import *
from museum_exhibits import surface
from museum_arch import arcblock,arched
from collections import Counter
catalog=json.loads((ROOT/'docs/MODULE_CATALOG.json').read_text('utf8'))
byid={m['id']:m for m in catalog['modules']}
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
pair=(-1,1)
def polar(r,a,z=0,cy=0):return vec((r*sin(a),cy-r*cos(a),z))
def arc(m,r,w,a,b,z,h,k,n=24,cy=0):
    arcblock(m,a,b,r-w/2,r+w/2,z,z+h,k,n,cy)
def spline(pts,n=5):
    p=vec([pts[0],*pts,pts[-1]])
    seg=[]
    for a,b,c,d in zip(p,p[1:],p[2:],p[3:]):
        for t in np.arange(n)/n:seg.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return np.array(seg+[p[-2]])
def border(m,x,y,z,w,h,t,d,key,b=.005):
    for s in pair:
        m.box((x+s*(w-t)/2,y,z),(t,d,h),key,b)
        m.box((x,y,z+s*(h-t)/2),(w-2*t,d,t),key,b)
def rim(m,c,w,h,t,d,k):
    for s in pair:
        m.box(vec(c)+[s*(w-t)/2,0,0],(t,h,d),k,.004)
        m.box(vec(c)+[0,s*(h-t)/2,0],(w-2*t,t,d),k,.004)
def rosette(m,c,r,k,n=10,detail=8):
    for i in range(n):
        a=i*tau/n
        m.ball(vec(c)+[r*.61*sin(a),0,r*.61*cos(a)],vec((.17,.16,.395))*r,k,detail,rot(a,'Y'))
    m.ball(c,vec((.27,.23,.27))*r,k,detail+2)
def circle(m,x,y,z,r,d,k,n=48):
    m.torus((x,y,z),r,d,k,n,8,rot(pi/2,'X'))
class Set:
    def __init__(self,code):
        self.code=code
        self.root=EX/code
        self.bg=[]
        self.items=[]
        self.pads=[]
        self.proto={}
        self.count=Counter()
        self.scene=None
        self.statics={}
        self.selection={int(t) for t in args if t.isdecimal()}
    def key(self,i):return '%s_%02d'%(self.code,i)
    def want(self,i):return not args or 'all' in args or i in self.selection
    def export(self,i,m,v='A',n=4,axis=None,pivot='base_center',fractions=None,**info):
        key=self.key(i)
        stem=key if v=='A' else key+'_'+v
        folder=self.root/key
        path=folder/f'SM_{key}_{v}.glb'
        print('BUILD',stem,len(m),flush=True)
        metric_model(m,stem)
        rec=asset(path,m,extra=dict(type_id=key,variant=v,pivot=pivot))
        style=byid[key]['profile']
        parts=fracture(folder,stem,m,n,style,axis,fractions)
        manifest=folder/('parts.json' if v=='A' else 'parts_'+v+'.json')
        write(manifest,parts)
        rec.update(type_id=key,variant=v,pivot=pivot,zone_weight_bp=parts['zone_weight_bp'],parts_manifest=rel(manifest),parts_sha256=sha(manifest),
                   topology_sha256=hashlib.sha256(b''.join(np.asarray(t.f,'<i4').tobytes() for t in m)).hexdigest(),**info)
        write(folder/('asset.json' if v=='A' else 'asset_'+v+'.json'),rec)
        print('DONE',stem,rec['triangles'],flush=True)
        return rec
    def reference(self,i,v='A'):
        k=self.key(i)
        if (k,v) not in self.proto:
            self.proto[k,v]=json.loads((self.root/k/('asset.json' if v=='A' else f'asset_{v}.json')).read_text('utf8'))
        return self.proto[k,v]
    def pose(self,p,a,s):
        return dict(scene=self.scene,pos_uvh_m=vec(p),rotation_ue_deg=dict(pitch=0,yaw=-degrees(a),roll=0),scale=[s]*3 if np.ndim(s)==0 else s)
    def put(self,i,p,a=0,v='A',s=1,**more):
        key=self.key(i)
        rec=self.reference(i,v)
        self.count[key]+=1
        name=f'{self.code}.{self.scene}.{key}.{self.count[key]:04d}'
        aim=vec(rec.get('aim_local_m',vec(rec['bounds_m']).mean(0)))
        if i in ((1,5,6,12) if self.code=='WH' else (7,8,9)):aim[2]=1.84
        target=rot(a)@(aim*s)+p
        self.items.append(dict(stable_id=name,type_id=key,variant=v,aim_uvh_m=target,**self.pose(p,a,s),**more))
        if byid[key]['min_tier']==4:
            direct=unit(vec([target[0]*.3,target[1],0])) if np.linalg.norm(target[:2])>.01 else vec([0,-1,0])
            if self.code=='WH':direct=vec([0,1 if target[1]>0 else -1,0])
            pad=target+direct*5.29
            pad[2]=max(0,target[2]-2.746)
            self.pads.append(dict(id=name+'.Lift',scene=self.scene,source=self.code+'/Static/SM_Workpad.glb',kind='vehicle',
                active_on_demand=True,pos_uvh_m=pad,aim_uvh_m=target,target_id=name,yaw_ue_deg=degrees(atan2(-direct[0],-direct[1]))))
    def back(self,name,m,p=O,a=0,s=1,collision='scenery',**more):
        if name not in self.statics:
            print('SET',name,flush=True)
            self.statics[name]=asset(self.root/'Static'/f'SM_{name}.glb',m)
        self.bg.append(dict(**self.statics[name],**self.pose(p,a,s),collision=collision,name=name,**more))
    def slab(self,name,p,w,d,k,h=.18):
        m=Model()
        m.box((0,0,-h/2),(w,d,h),k,.015)
        self.back(name,m,p,collision='walkable')
    def finish(self,starts,**more):
        m=Model()
        m.box((0,0,-.119),(5.12,5.2,.23),'STEEL',.03)
        for i in range(21):m.box(((i-10)*.241,0,-.003),(.229,5.052,.006),'RUB')
        for s in pair:
            for j in range(18):m.box((s*2.423,(j-8.5)*.269,.002),(.208,.149,.009),'YEL',.002,rot(.26))
        plat=asset(self.root/'Static/SM_Workpad.glb',m)
        for scene,p in starts.items():
            for kind,delta in [('PlayerStart',0),('on_foot',1),('vehicle',4)]:
                self.pads.append(dict(id=scene+'.'+kind,kind=kind,scene=scene,pos_uvh_m=vec(p)+[delta,0,0],
                                      **(dict(source=plat['source'],active_on_demand=True) if kind=='vehicle' else {})))
        assert self.count=={k:v['count'] for k,v in byid.items() if k.startswith(self.code+'_')},self.count
        write(self.root/'level.json',dict(schema=1,map=self.code,catalog_version=catalog['version'],catalog_sha256=sha(ROOT/'docs/MODULE_CATALOG.json'),
              source_unit='m',axes='local u,v,h -> glTF u,h,-v -> UE cm 100*(v,u,h)',scenes=list(starts),prototypes=list(self.proto.values()),
              instances=self.items,backgrounds=self.bg,workpads=self.pads,platform=plat,totals=catalog['by_level'][self.code],**more))
        print('LEVEL',self.code,len(self.proto),len(self.items),len(self.statics),len(self.pads),flush=True)
