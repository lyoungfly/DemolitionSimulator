"""Blender 5.1 metric shop. Local XYZ = right, in, up. Blender -> glTF: x,z,-y."""
from pathlib import Path
import sys, os, json, hashlib, struct
import bpy, bmesh
from math import *
from mathutils import Vector, Matrix, geometry
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'Exchange'
sys.path.insert(0,str(ROOT/'.tmp/bpydeps'))
import manifold3d as md
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.scene.unit_settings.scale_length=1
def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False,default=lambda a:a.tolist()),'utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(EX).as_posix()
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-20)
def rot(a,ax='Z'):return np.array(Matrix.Rotation(a,3,ax))
def frame(z,x=None):
    z=unit(np.array(z,float))
    if x is None:x=[1,0,0] if abs(z[0])<.95 else [0,1,0]
    y=unit(np.cross(z,x))
    return np.column_stack([np.cross(y,z),y,z])
def volume(v,f):
    p,q,r=(v-v.mean(0))[f].transpose(1,0,2)
    return (np.cross(q,r)*p).sum()/6
def vec(a):return np.asarray(a,dtype=float)
I=np.eye(3)
O=(0,0,0)
def chain(n,count,cap=True):
    j=np.arange(n*(count-1))
    k=j+1-(j%n==n-1)*n
    sides=np.concatenate([np.column_stack([j,k,k+n]),np.column_stack([j,k+n,j+n])])
    if not cap:return sides
    a=np.arange(1,n-1)
    end=n*(count-1)
    return np.vstack([sides,np.column_stack([a*0,a+1,a]),np.column_stack([a*0,a,a+1])+end])
class Solid:
    def __init__(self,v,f,key,smooth=False,fix=True):
        self.v=vec(v)
        self.f=np.array(f,np.int32)
        self.key,self.smooth=key,smooth
        if fix and volume(self.v,self.f)<0:self.f=self.f[:,::-1].copy()
    def move(self,c=O,R=I,s=1):
        v=self.v*s@np.array(R).T+c
        return Solid(v,self.f,self.key,self.smooth,True)
    def cut(self,normal,offset):
        d=self.v@normal-offset
        if d.min()>=-1e-8:return self,None
        if d.max()<=1e-8:return None,self
        m=md.Manifold(md.Mesh64(np.ascontiguousarray(self.v),np.ascontiguousarray(self.f,np.uint64)))
        if m.is_empty():raise ValueError((self.key,m.status(),len(self.f)))
        def unpack(obj):
            if obj.is_empty():return None
            mesh=obj.to_mesh64()
            return Solid(mesh.vert_properties[:,:3],mesh.tri_verts,self.key,self.smooth,False)
        return tuple(unpack(t) for t in m.split_by_plane(tuple(normal),float(offset)))
class Model(list):
    def move(self,c=O,R=I,s=1):return Model(t.move(c,R,s) for t in self)
    def bounds(self):
        p=np.vstack([t.v for t in self])
        return np.stack([p.min(0),p.max(0)])
    def fit(self,size,back=False):
        a,b=self.bounds()
        c=(a+b)/2
        c[2]=a[2]
        if back:c[1]=b[1]
        return self.move(-c).move(s=vec(size)/(b-a))
    def add(self,v,f,key,smooth=False):
        self.append(Solid(v,f,key,smooth))
    def rings(self,rings,key,smooth=False):
        q=vec(rings)
        self.add(q.reshape(-1,3),chain(q.shape[1],q.shape[0]),key,smooth)
    def box(self,c,size,key,b=0,R=I):
        # Analytic clipped corners + inset cap rings, with true 3D chamfers.
        x,y,z=vec(size)/2
        b=min(b,.64*min(x,y,z))
        if b:
            def loop(t,h):
                a,d=x-t,y-t
                e=b-t*.72
                return [(a-e,-d,h),(a,-d+e,h),(a,d-e,h),(a-e,d,h),(-a+e,d,h),(-a,d-e,h),(-a,-d+e,h),(-a+e,-d,h)]
            v=vec([loop(b,-z),loop(0,-z+b),loop(0,z-b),loop(b,z)])
        else:v=vec([[(-x,-y,h),(x,-y,h),(x,y,h),(-x,y,h)] for h in [-z,z]])
        self.rings(v@np.array(R).T+c,key)
    def poly(self,points,lo,hi,key,axis=1):
        """Extrude a simple 2D contour, including concave sections."""
        v=vec(points)
        n=len(v)
        ff=np.array(geometry.tessellate_polygon([[Vector((x,y,0)) for x,y in points]]),int)
        assert len(ff)==n-2,(len(ff),n)
        sign=np.sum(v[:,0]*np.roll(v[:,1],-1)-v[:,1]*np.roll(v[:,0],-1))
        for t in ff:
            a,b,c=v[t]
            if ((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))*sign<0:t[0],t[1]=t[1],t[0]
        v=np.vstack([np.insert(v,axis,h,axis=1) for h in [lo,hi]])
        self.add(v,np.vstack([chain(n,2,False),ff[:,::-1],ff+n]),key)
    def turn(self,c,profile,key,n=32,R=I,smooth=True,phase=0):
        a=np.arange(n)*tau/n+phase
        rings=[]
        for row in profile:
            h,r,*args=row
            d=args[0] if args else r
            x,y=args[1:] if len(args)>1 else (0,0)
            rings.append(np.stack([x+r*np.cos(a),y+d*np.sin(a),a*0+h],1))
        self.rings(vec(rings)@np.array(R).T+c,key,smooth)
    def cyl(self,a,b,r,key,n=24,r2=None,flat=False):
        a,b=vec(a),vec(b)
        self.turn(a,[(0,r),(np.linalg.norm(b-a),r2 if r2!=None else r)],key,n,frame(b-a),not flat)
    def bar(self,a,b,width,depth,key,bevel=0,x=None):
        a,b=vec(a),vec(b)
        self.box((a+b)*.5,(width,depth,np.linalg.norm(b-a)),key,bevel,frame(b-a,x))
    def ball(self,c,r,key,n=20,R=I,rough=0):
        rings=[]
        for t in np.linspace(-pi/2+.072,pi/2-.072,max(6,n//2)):
            a=np.arange(n)*tau/n
            p=np.column_stack([np.cos(a)*cos(t),np.sin(a)*cos(t),a*0+sin(t)])
            if rough:p*=(1+rough*(np.sin(7*a+9*t)+np.cos(4*a-16*t)))[:,None]
            rings.append(p*vec(r))
        self.rings(vec(rings)@np.array(R).T+c,key,True)
    def tube(self,path,r,key,n=10):
        path=vec(path)
        tangent=unit(np.gradient(path,axis=0))
        x=None
        pts=[]
        for i,(p,t) in enumerate(zip(path,tangent)):
            R=frame(t,x)
            x=R[:,0]
            a=np.arange(n)*tau/n
            pts.append(p+(r[i] if np.ndim(r) else r)*np.column_stack([np.cos(a),np.sin(a),a*0])@R.T)
        self.rings(pts,key,True)
    def torus(self,c,r,t,key,n=36,m=10,R=I):
        a,b=np.meshgrid(np.arange(n)*tau/n,np.arange(m)*tau/m,indexing='ij')
        v=np.stack([(r+t*np.cos(b))*np.cos(a),(r+t*np.cos(b))*np.sin(a),t*np.sin(b)],-1)
        self.add(v.reshape(-1,3)@np.array(R).T+c,chain(m,n+1,False)%(n*m),key,True)
    def union(self,key,tol=0):
        items=[md.Manifold(md.Mesh64(np.ascontiguousarray(p.v),np.ascontiguousarray(p.f,np.uint64))) for p in self]
        obj=md.Manifold.batch_boolean(items,md.OpType.Add)
        if tol:obj=obj.simplify(tol)
        m=obj.to_mesh64()
        assert len(m.tri_verts)>0
        return Model([Solid(m.vert_properties[:,:3],m.tri_verts,key,True)])
def metric_model(model,name='Inspection'):
    # Blender database checkpoint also catches invalid source indices.
    verts,faces=[],[]
    for t in model:
        faces.extend((t.f+len(verts)).tolist())
        verts.extend(t.v.tolist())
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.update()
    assert not me.validate(verbose=False),name
    out=len(me.polygons)
    bpy.data.meshes.remove(me)
    return out
def normuv(v,f,key,smooth,inside):
    p=v[f]
    # A cut can create sub-micron slivers along a rod. Calculate the shading
    # normals from the exact coordinates stored by glTF, after float32 rounding.
    encoded=p.astype('<f4').astype(float) if inside.any() else p
    cross=np.cross(encoded[:,1]-encoded[:,0],encoded[:,2]-encoded[:,0])
    n=unit(cross)
    N=np.repeat(n[:,None,:],3,axis=1)
    if smooth:
        vn=np.zeros_like(v)
        for i in range(3):np.add.at(vn,f[:,i],n*(~inside)[:,None])
        vn=unit(vn)[f]
        ok=((vn*N).sum(-1)>.61)&(~inside[:,None])
        N[ok]=vn[ok]
    # Consistent planar projections on the uncut source, in metres.
    axis=np.abs(n).argmax(1)
    u=np.where(axis[:,None]==0,p[:,:,1],p[:,:,0])
    w=np.where(axis[:,None]==2,p[:,:,1],p[:,:,2])
    scale={'LS':8,'PL':8,'PLAZA':8,'GR':4,'PA':5,'MA':3,'GL':4,'RG':2.7,'GD':1,'OAK':1.3,'ASH':.72,'RUB':.45,'LEATHER':.28,'CLAY':.6}.get(key,2)
    U=u/scale
    V=1-w/scale
    front=(n[:,1]<-.56)&(~inside)
    if key=='GD':
        U[front]=p[front,:,0]/.757+.5
        V[front]=1-p[front,:,2]/1.123
    if key=='RG':
        U=p[:,:,0]/2.15+.5
        V=1-p[:,:,2]/2.7
    if key in ['SIGN','FLAG','CAL']:
        W,H,Z={'SIGN':(.65,.83,.47),'FLAG':(2,10,2),'CAL':(1,1,0)}[key]
        U[front]=p[front,:,0]/W+.5
        V[front]=1-(p[front,:,2]-Z)/H
        if key=='FLAG':
            c=v.mean(0)
            U[front]=.25+.494*(p[front,:,0]-c[0])/np.ptp(v[:,0])+(.5 if np.ptp(v[:,2])>10 else 0)
            V[front]=1-(p[front,:,2]-v[:,2].min())/np.ptp(v[:,2])
    fixed={'PLAQUE':(1.38,1.99,.18),'TABLET':(4.1,1.12,0),'LAND':(.824,1.2,.09),'DUSK':(.824,1.2,.09),'USA':(2.94,1.55,0)}
    if key in fixed:
        W,H,Z=fixed[key]
        U=p[:,:,0]/W+.5
        V=1-(p[:,:,2]-Z)/H
    if key=='HEXI':
        U=u/2.77+.5
        V=1-w/.68
    if key=='USA_Mast':
        U=(p[:,:,0]+4.142)/2.94+.5
        V=1-(p[:,:,2]-8.637)/1.55
    if key in ['DRAGON','BROCADE','LAWN','BRICK','PARQUET','LEAVES','RUG']:
        L={'DRAGON':.713,'BROCADE':.70,'LAWN':9,'BRICK':5.12,'PARQUET':3,'LEAVES':1.05,'RUG':2.2}[key]
        U=u/L+.5
        V=1-w/L
    if key in ('SPRAY','PINE','LIME'):
        uv=np.array([[0,1],[1,1],[1,0],[0,0]],dtype=float)
        return N,uv[f%4]
    return N,np.stack([U,V],2)
def project(model,planes=()):
    batches={}
    topoid=0
    for s in model:
        v,f=s.v,s.f
        cut=np.zeros(len(f),bool)
        for nr,d in planes:
            cut|=(np.abs(v@nr-d)[f].max(1)<2e-7)
        N,uv=normuv(v,f,s.key,s.smooth,cut)
        for mask,key in [(~cut,s.key),(cut,s.key+'_Interior')]:
            if mask.any():
                batches.setdefault(key,[]).append((v[f[mask]],N[mask],uv[mask],f[mask]+topoid))
        topoid+=len(v)
    return {k:[np.concatenate(b) for b in zip(*lst)] for k,lst in batches.items()}
def axis(a):return a[...,[0,2,1]]*[1,1,-1]
def encode(path,objects,extras=None):
    """GLB with shared relative images. Explicit topology IDs survive UV/normal splits."""
    doc=dict(asset={'version':'2.0','generator':'Demolition / Blender '+bpy.app.version_string},scene=0,scenes=[{'nodes':[]}],
             nodes=[],meshes=[],materials=[],images=[],textures=[],buffers=[],bufferViews=[],accessors=[],extras=extras or {})
    raw=bytearray()
    def array(data,kind,idx=False):
        data=np.ascontiguousarray(data,'<u4' if idx else '<f4')
        flat=data.reshape(-1,data.shape[-1]) if kind!='SCALAR' else data.reshape(-1,1)
        k=len(doc['accessors'])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(raw),byteLength=data.nbytes,target=34963 if idx else 34962))
        doc['accessors'].append(dict(bufferView=k,count=len(flat),componentType=5125 if idx else 5126,type=kind,
                                min=flat.min(0).tolist(),max=flat.max(0).tolist()))
        raw.extend(data.tobytes())
        return k
    mats={}
    def mat(key):
        if key in mats:return mats[key]
        base=key.split('_')[0]
        inner=key.endswith('_Interior')
        matkey=base
        if path.parent.name=='UpgradeB':
            # Site fixtures use the UE slot library directly, without file texture URIs.
            mats[key]=len(doc['materials'])
            doc['materials'].append(dict(name=key,extras=dict(key=key,fracture=False)))
            return mats[key]
        if inner:
            from ceremonial_mapping import core
            matkey=core(base)
        def tex(channel):
            uri=os.path.relpath(EX/f'Textures/T_{matkey}_{channel}.png',path.parent).replace('\\','/')
            rec=dict(uri=uri)
            if rec not in doc['images']:
                doc['textures'].append(dict(source=len(doc['images'])))
                doc['images'].append(rec)
            return dict(index=doc['images'].index(rec))
        gl=base in ('GL','CR')
        tint=([.59,.85,.83] if gl else [.88,.87,.82]) if inner else [1,1,1]
        pbr=dict(baseColorTexture=tex('BC'),metallicRoughnessTexture=tex('ORM'),baseColorFactor=tint+([.18 if inner else .105] if gl else [1]))
        m=dict(name=key,pbrMetallicRoughness=pbr,normalTexture=tex('N'),occlusionTexture=tex('ORM'),extras=dict(key=matkey,fracture=inner))
        if gl:m.update(alphaMode='BLEND',doubleSided=True)
        if inner:m['extras']['roughnessOverride']=.24 if gl else (.9 if base=='LS' else (.28 if matkey=='COPPER' else .78))
        mats[key]=len(doc['materials'])
        doc['materials'].append(m)
        return mats[key]
    nodes={}
    tris=0
    for name,model,parent,pos,R,planes in objects:
        node=dict(name=name,translation=axis(vec(pos)).tolist())
        A=np.array([[1,0,0],[0,0,1],[0,-1,0]])
        q=Matrix(A@R@A.T).to_quaternion()
        node['rotation']=[q.x,q.y,q.z,q.w]
        if parent is not None:doc['nodes'][nodes[parent]].setdefault('children',[]).append(len(nodes))
        else:doc['scenes'][0]['nodes'].append(len(nodes))
        nodes[name]=len(nodes)
        doc['nodes'].append(node)
        if not model:continue
        node['mesh']=len(doc['meshes'])
        groups=project(model,planes)
        count=sum(len(g[0]) for g in groups.values())
        first=0
        side=ceil(sqrt(count))
        mesh=dict(name=name,primitives=[],extras=dict(lightmapResolution=2**ceil(log2(max(128,side*12)))))
        for key,(p,n,uv,ids) in groups.items():
            j=np.arange(first,first+len(p))
            # Disjoint right-triangle lightmap charts with 2*0.20*12 > 4 px margins.
            uv1=(np.stack([j%side,j//side],-1)[:,None,:]+[[.20,.20],[.80,.20],[.20,.80]])/side
            first+=len(p)
            attrs=dict(POSITION=array(axis(p),'VEC3'),NORMAL=array(axis(n),'VEC3'),TEXCOORD_0=array(uv,'VEC2'),TEXCOORD_1=array(uv1,'VEC2'),_TOPOLOGY=array(ids,'SCALAR'))
            mesh['primitives'].append(dict(attributes=attrs,indices=array(np.arange(len(p)*3),'SCALAR',True),material=mat(key),mode=4))
        doc['meshes'].append(mesh)
        tris+=count
    doc['buffers']=[dict(byteLength=len(raw))]
    js=json.dumps(doc,ensure_ascii=True,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(js)+len(raw)+28,len(js),b'JSON')+js+struct.pack('<I4s',len(raw),b'BIN\0')+raw)
    return dict(source=rel(path),sha256=sha(path),triangles=tris,slots=list(mats),source_unit='m',source_axis='glTF RH Y-up (u,h,-v)',exporter=doc['asset']['generator'])
def asset(path,m,planes=(),extra=None):
    rec=encode(path,[(path.stem,m,None,O,I,planes)],extra)
    a,b=m.bounds()
    rec.update(bounds_m=[a,b],size_wdh_m=b-a)
    return rec
