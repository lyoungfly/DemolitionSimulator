"""py -3.11 tools/validate_exchange.py [--geometry-only]. Reads triangles, transforms and pixels."""
from pathlib import Path
import hashlib,sys,json,collections,traceback
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
from read_glb import glb,local,primitives
ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'Exchange'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(cond,msg):
    if not cond:raise AssertionError(msg)
def near(a,b,eps=.00001):return np.max(np.abs(np.asarray(a)-np.asarray(b)))<=eps
def safe(s):
    p=(EX/s).resolve()
    check(p.is_relative_to(EX) and p.is_file(),s)
    return p
def inspect(path):
    data,get=glb(path)
    for im in data['images']:check((path.parent/im['uri']).resolve().is_relative_to(EX) and (path.parent/im['uri']).is_file(),im)
    mats=[x['name'] for x in data['materials']]
    if path.relative_to(EX).parts[0] in ('WH','FC'):
        from ceremonial_mapping import core
        for mat in data['materials']:
            key=mat['name'].split('_')[0]
            inside=mat['name'].endswith('_Interior')
            expected=core(key) if inside else key
            mr=mat['pbrMetallicRoughness']
            for slot,suffix in [(mr['baseColorTexture'],'BC'),(mat['normalTexture'],'N'),(mr['metallicRoughnessTexture'],'ORM')]:
                uri=data['images'][data['textures'][slot['index']]['source']]['uri']
                check(Path(uri).name==f'T_{expected}_{suffix}.png',('material key',mat['name'],uri))
            check(mat['extras']['fracture']==inside and mat['extras']['key']==expected,'slot annotation')
    total=0
    bounds=[]
    shells=0
    volume=0.
    cutarea=0.
    for mesh in data['meshes']:
        points,ids,ins=[],[],[]
        for mi,a in primitives(mesh,get):
            check(all(x in a and np.isfinite(a[x]).all() for x in ['TEXCOORD_0','TEXCOORD_1','POSITION','NORMAL','_TOPOLOGY']),'attribute')
            check(a['TEXCOORD_1'].min()>0 and a['TEXCOORD_1'].max()<1,'lightmap')
            p=local(a['POSITION']).astype(float)
            N=local(a['NORMAL']).astype(float)
            check(len(p)>0 and len(p)%3==0,'index count')
            check(near(np.linalg.norm(N,axis=1),1,.0001),'non-unit normals')
            v=p.reshape(-1,3,3)
            face=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
            area=np.linalg.norm(face,axis=1)
            check(area.min()>1.e-14,f'zero area {area.min()}')
            dot=(N.reshape(-1,3,3)*face[:,None,:]).sum(-1)/area[:,None]
            check(dot.min()>0,f'flipped normal {dot.min():.6g}')
            interior=mats[mi].endswith('_Interior')
            if interior:cutarea+=float(area.sum())*.5
            ins.append(interior)
            points.append(p)
            ids.append(a['_TOPOLOGY'].astype(int).ravel())
        P=np.vstack(points)
        f=np.concatenate(ids)
        check(0<=f.min() and f.max()<len(P),'invalid split vertex map')
        V=np.empty((f.max()+1,3))
        V[f]=P
        check(near(V[f],P,1e-8),'UV splits are not coincident')
        F=f.reshape(-1,3)
        total+=len(F)
        n=len(V)
        # Every geometric edge has exactly two incidences with opposite winding,
        # including cap-to-surface edges that cross material and UV seams.
        a=F.ravel()
        b=np.roll(F,-1,axis=1).ravel()
        ab=a*n+b
        ba=b*n+a
        keys,count=np.unique(ab,return_counts=True)
        check(count.max()==1 and np.array_equal(np.sort(ba),keys),'non-manifold or boundary edge')
        adj=coo_matrix((np.ones(len(a),np.uint8),(a,b)),shape=(n,n))
        components,C=connected_components(adj,directed=False)
        ci=C[F[:,0]]
        p,q,r=(V-V.mean(0))[F].transpose(1,0,2)
        vol=np.bincount(ci,weights=(p*np.cross(q,r)).sum(1)/6,minlength=components)
        check(np.min(vol)>0,f'zero or negative volume shell {np.min(vol)}')
        volume+=float(vol.sum())
        shells+=components
        bounds.extend([P.min(0),P.max(0)])
    check(total>0,'no triangles')
    if path.parent.name=='Parts':check(cutarea>0 and any(not k.endswith('_Interior') for k in mats),'missing cut or surface')
    for node in data['nodes']:
        check(min(node.get('scale',[1]))>0 and near(np.linalg.norm(node['rotation']),1,.00001),'transform')
    return dict(triangles=total,shells=shells,bounds_m=np.stack([np.min(bounds,0),np.max(bounds,0)]).tolist(),volume_m3=volume,cut_area_m2=cutarea,slots=mats,sha256=sha(path))
def economic(level):
    cat=read(ROOT/'docs/MODULE_CATALOG.json')
    code=level['map']
    types,roots,price={'BM':(21,308,692300),'WH':(22,184,349010),'FC':(27,560,896830)}[code]
    check([x['price_gold'] for x in cat['equipment']]==[0,60,600,6000] and [x['price_usd'] for x in cat['equipment']]==[0,600,6000,60000],'equipment')
    mods={m['id']:m for m in cat['modules'] if m['id'].startswith(code+'_')}
    instances=level['instances']
    ids={a['stable_id'] for a in instances}
    check(len(instances)==len(ids)==roots,'stable IDs')
    check(all(a['stable_id'].startswith(code+'.'+a['scene']+'.'+a['type_id']+'.') and min(a['scale'])>0 for a in instances),'stable naming or scale')
    check(all(a['scene'] in level['scenes'] and len(a['pos_uvh_m'])==3 and np.isfinite(a['pos_uvh_m']).all() for a in instances+level['backgrounds']+level['workpads']),'scene placement')
    check(len(level['workpads'])==len({p['id'] for p in level['workpads']}),'duplicate pad')
    for scene in level['scenes']:
        check({'PlayerStart','on_foot','vehicle'}<={a['kind'] for a in level['workpads'] if a['scene']==scene},'spawn '+scene)
    check(collections.Counter(a['type_id'] for a in instances)=={k:t['count'] for k,t in mods.items()},'instance counts')
    check(set(mods)=={f'{code}_{i:02d}' for i in range(1,types+1)},'catalog types')
    check(level['catalog_version']==cat['version'] and level['catalog_sha256']==sha(ROOT/'docs/MODULE_CATALOG.json'),'catalog hash')
    check(all('stable_id' not in a for a in level['backgrounds']+level['workpads']),'static ownership')
    check(all('support_id' not in a or a['support_id'] in ids for a in level['backgrounds']),'static attachment')
    usd,gold=[sum(mods[a['type_id']][unit] for a in instances) for unit in ['usd','gold']]
    check((usd,gold)==(price,price//10) and all(t['usd']==10*t['gold'] for t in mods.values()),'total value')
    check(level['totals']==dict(types=types,instances=roots,usd=usd,gold=gold),'declared totals')
    check({p['type_id'] for p in level['prototypes'] if p['variant']=='A'}==set(mods),'required A prototype')
    check(len({(p['type_id'],p['variant']) for p in level['prototypes']})==len(level['prototypes']),'duplicate prototype')
    check({(a['type_id'],a['variant']) for a in instances}=={(p['type_id'],p['variant']) for p in level['prototypes']},'missing or unplaced prototype')
    lifts={p['target_id']:p for p in level['workpads'] if 'target_id' in p}
    check(set(lifts)=={a['stable_id'] for a in instances if mods[a['type_id']]['min_tier']==4},'tier 4 workpads')
    check(all(np.linalg.norm(np.subtract(p['aim_uvh_m'],p['pos_uvh_m'])-[0,0,1.737])<=7.51 for p in lifts.values()),'nominal work radius')
    return dict(types=types,instances=len(ids),usd=usd,gold=gold,tier4_targets=len(lifts))
def combined_economy(levels):
    per={code:economic(l) for code,l in levels.items()}
    ids=[a['stable_id'] for l in levels.values() for a in l['instances']]
    check(len(set(ids))==len(ids)==1052,'cross-level stable IDs')
    total={k:sum(v[k] for v in per.values()) for k in ['types','instances','usd','gold','tier4_targets']}
    check([total[k] for k in ('types','instances','usd','gold')]==[70,1052,1938140,193814],'global totals')
    return dict(**total,tools_total_gold=6660,levels=per)
def lattice(level):
    grid=read(EX/'BM/lattice.json')
    V=np.array(grid['vertices_uvh_m'])
    F=np.array(grid['triangles'])
    check(V.shape==(1794,3) and F.shape==(3312,3),'lattice dimensions')
    check(near(np.linalg.norm(V[:138,:2]-[0,3],axis=1),22) and near(np.abs(V[-138:,:2]).max(0),[36,48]),'annulus boundary')
    t=np.arange(13)/12
    check(near(V[:,2],np.repeat(16-2*t+20.8*t*(1-t),138)),'court height')
    a,b,c=V[F].transpose(1,0,2)
    check(np.cross(b-a,c-a)[:,2].min()>0,'roof fold')
    edges=collections.Counter(tuple(sorted((i,j))) for f in F for i,j in zip(f,np.roll(f,1)))
    check(len(edges)==5106 and collections.Counter(edges.values())=={1:276,2:4830},'grid seams')
    ribowners={}
    for i,f in enumerate(F):
        for x,y in zip(f,np.roll(f,1)):ribowners.setdefault(tuple(sorted((x,y))),i//69)
    actual={}
    for p in level['prototypes']:
        key=p['type_id']
        if key not in ('BM_08','BM_09'):continue
        ix=p['zone_index']
        data,get=glb(safe(p['source']))
        attrs=next(primitives(data['meshes'][0],get))[1]
        pts=local(attrs['POSITION'])+p['offset_m']
        if key=='BM_08':
            check(p['panel_count']==69 and p['triangles']==69*8,'panel count')
            cells=pts.reshape(69,24,3)
            patch=V[F[ix*69:ix*69+69]]
            check(near(cells[:,[0,3,6]],patch,.00001),'actual pane positions')
            check(near(np.linalg.norm(cells[:,[8,2,5]]-cells[:,[0,3,6]],axis=2),.03876,.00001),'glass gauge')
        else:
            check(len(p['edges'])*12==p['triangles'],'rib faces')
            for edge in p['edges']:
                check(tuple(edge) not in actual,'duplicate rib')
                actual[tuple(edge)]=ix
            bars=pts.reshape(-1,36,3)
            check(near(np.linalg.norm(bars[:,1]-bars[:,0],axis=1),.10) and near(np.linalg.norm(bars[:,4]-bars[:,3],axis=1),.22),'rib cross section')
    check(actual==ribowners,'edge owner')
    for j in range(12):
        for k in range(138):
            a=j*138+k
            b=j*138+(k+1)%138
            c,d=b+138,a+138
            def edge(x,y):return tuple(sorted((x,y)))
            short=edge(a,c) if np.linalg.norm(V[a]-V[c])<np.linalg.norm(V[b]-V[d]) else edge(b,d)
            check(short in edges,'roof short diagonal')
    return dict(triangles=len(F),ribs=len(actual),glass_sections=48,rib_sections=48)
def dimensions(level):
    sizes={1:(None,None,13.716),2:(None,None,13.716),3:(6.35,4.2,1.676),4:(4,2.4,3),5:(36,2.2,4.5),6:(7.2,.7,None),7:(3.2,.24,6),10:(None,None,16),12:(1.6,1.05,2.3),13:(.757,.284,1.123),14:(2.033,1.48,2.668),15:(1.5,.22,1),16:(1.2,.72,1.9),17:(.55,.45,.65),18:(.88,.88,7.2),19:(2.3,1.8,1.35),20:(4,.5,7.5),21:(.7,.1,1.35)}
    for p in level['prototypes']:
        i=int(p['type_id'][-2:])
        if i in sizes:
            for actual,expected in zip(p['size_wdh_m'],sizes[i]):
                if expected:check(abs(actual-expected)/expected<.01,(i,actual,expected))
        if i in [1,2,3,10,11,15]:
            data,get=glb(safe(p['source']))
            P=local(np.vstack([a['POSITION'] for _,a in primitives(data['meshes'][0],get)]))
            if i in [1,2]:
                ring=np.unique(P[abs(P[:,2]-(.749+(.17)*(12.85-.749)))<1e-4,:2],axis=0)
                r=np.linalg.norm(ring,axis=1)[np.argsort(np.arctan2(ring[:,1],ring[:,0]))]
                check(len(r)==240 and ((r<np.roll(r,1))&(r<np.roll(r,-1))).sum()==24,'flutes')
                for h,d in [(.749,1.524),(12.85,1.524*.84)]:
                    check(near(np.linalg.norm(P[abs(P[:,2]-h)<.00002,:2],axis=1).max()*2,d,.00005),'shaft diameter')
            if i==3:check(all(np.min(abs(P[:,2]-j*1.676/12))<.00001 for j in range(1,13)),'steps')
            if i==10:check(near(np.linalg.norm(P[:4,:2]-[0,22],axis=1).min(),21.55,.001),'wall thickness')
            if i==11:
                A=P+p['offset_m']
                radius=np.linalg.norm(A[:,:2],axis=1)
                for j in range(1,43):
                    t=radius[abs(A[:,2]-.15*j)<.00001]
                    check(np.min(abs(t-22.5))<.00001 and np.min(abs(t-26.10))<.00001,'stair rise/radius')
    for i in [1,10]:
        rows=[x for x in level['instances'] if x['type_id']==f'BM_{i:02d}']
        pts=np.array([x['pos_uvh_m'] for x in rows])
        if i==1:check(near(pts[:,0],(np.arange(8)-3.5)*4.65) and near(pts[:,2],1.676),'front eight')
        else:check(near(np.linalg.norm(pts[:,:2]-[0,3],axis=1),22),'rotunda position')
    return '21 types: profile, metric bounds, grid, treads and placement'
def landmarks(levels):
    wh,fc=levels['WH'],levels['FC']
    def rows(l,i):return [x for x in l['instances'] if x['type_id']==f"{l['map']}_{i:02d}"]
    def points(l,i):return np.array([x['pos_uvh_m'] for x in rows(l,i)])
    def source(l,i,v='A'):
        return next(x for x in l['prototypes'] if x['type_id']==f"{l['map']}_{i:02d}" and x['variant']==v)
    def positions(l,i,v='A'):
        doc,get=glb(safe(source(l,i,v)['source']))
        return local(np.vstack([a['POSITION'] for _,a in primitives(doc['meshes'][0],get)]))
    for l,dims in [(wh,{1:[None,None,10.65],5:[None,None,10.65],6:[None,None,10.65],7:[18.3,2,3.2],8:[3.2,None,1.08],
                        11:[1.95,.18,1.15],13:[2.05,2.05,2.55],14:[.64,.42,.86],15:[2.1,.48,1.46],17:[1.829,1.219,.826],20:[1.55,2.3,1.67]}),
                   (fc,{2:[1.65,.18,.78],3:[.28,.28,1.20],4:[.30,.72,.32],6:[4.2,None,2.71],7:[None,None,7.36],8:[None,None,12.64],9:[None,None,12.64],
                        12:[2.55,.16,4.65],16:[2.68,.32,3.4],18:[1.12,.46,1.85],19:[1.55,.98,.83],20:[1.18,1.18,1.75],
                        21:[1.62,1.4705,1.725],22:[5.6,.55,3.55],23:[5.8,5.8,2.4],27:[1.95,None,2.35]})]:
        for i,d in dims.items():
            for actual,expected in zip(np.ptp(positions(l,i),axis=0),d):
                if expected is not None:check(abs(actual/expected-1)<.02,(l['map'],i,actual,expected))
    angles=np.radians([-67,-37,-12,12,37,67])
    check(near(points(wh,1),np.stack([8.56*np.sin(angles),-14.235-8.56*np.cos(angles),angles*0+3.90],1)),'south portico')
    check(near(np.sort(points(wh,5)[:,0]),[-7.65,-2.55,2.55,7.65]) and near(points(wh,5)[:,2],3.9),'north front')
    check(near(abs(points(wh,6)[:,0]),7.65) and points(wh,6)[:,1].max()<points(wh,5)[:,1].min(),'return columns')
    for i,d in [(1,1.14),(5,1.08),(6,1.08)]:
        xyz=positions(wh,i)
        h=.749*10.65/13.716
        check(near(2*np.linalg.norm(xyz[abs(xyz[:,2]-h)<1e-5,:2],axis=1).max(),d,.00004),'Ionic shaft')
    check({r['variant'] for r in rows(wh,4)}=={'A','B'},'paired curved stairs')
    check(near(points(wh,3)[0,2]+.35,9.15) and near(points(wh,8)[:,2]+1.08,18.29),'balcony or balustrade')
    check(near(np.sort(points(wh,13)[:,1]),[-7.5,0,7.5]) and near(points(wh,13)[:,2],6.71),'East Room lights')
    check(len(rows(wh,16))==3 and all(q['scene']=='Oval' for q in rows(wh,16)+rows(wh,17)),'oval windows or desk')
    check(sum(q['variant']=='B' for q in rows(wh,22))==1 and 'USA_Mast' in source(wh,22,'B')['slots'],'roof flag')
    columns=rows(fc,7)+rows(fc,8)+rows(fc,9)
    x=np.cumsum([-30.055,3.62,5.55,5.55,5.55,5.55,8.47,5.55,5.55,5.55,5.55,3.62])
    y=np.cumsum([-16.665,3.59,7.47,11.21,7.47,3.59])
    check({tuple(c['axis_index']) for c in columns}=={(i,j) for i in range(12) for j in range(6)},'column grid')
    for c in columns:
        u,v=c['axis_index']
        kind=7 if u in (0,11) or v in (0,5) else (9 if u in (5,6) and v in (2,3,4) else 8)
        check(c['type_id']==f'FC_{kind:02d}' and near(c['pos_uvh_m'],[x[u],y[v],8.13]),'column membership or position')
    for i,d in [(7,.82),(8,.90),(9,1)]:
        xyz=positions(fc,i)
        ring=xyz[abs(xyz[:,2]-.288)<1e-5,:2]
        check(near(2*np.linalg.norm(ring,axis=1),d,.0002) and len(ring)>=60,'timber diameter')
    for i in [10,11]:
        check(collections.Counter(a['tier'] for a in rows(fc,i))=={1:32,2:24},'beam register')
    check(sum(a['variant']=='B' for a in rows(fc,10))==8,'corner brackets')
    check(near(points(fc,5)[:,2],[0,2.71,5.42]) and near(points(fc,5)[:,0],0),'imperial way')
    flat=positions(fc,6)
    check(all(np.min(abs(flat[:,2]-2.71*j/16))<.00001 for j in range(1,17)),'terrace steps')
    check(near(points(fc,16)[:,2]+source(fc,16)['bounds_m'][1][2],35.05),'total height')
    for item in rows(fc,16):
        check(np.cos(np.radians(item['rotation_ue_deg']['yaw']))*item['pos_uvh_m'][0]<0,'ridge finial facing')
    for i,expected in [(13,32),(14,40)]:
        check(len(rows(fc,i))==expected and len({round(r['rotation_ue_deg']['yaw'])%360 for r in rows(fc,i)})==4,'hip sectors')
        p=source(fc,i,'F03' if i==13 else 'F05')
        v=positions(fc,i,p['variant'])
        D,H=(7.925,2.443) if i==13 else (16.998,10.674)
        t=np.linspace(0,1,19 if i==13 else 34)
        check(all(np.any((abs(v[:,1]-D*u)<.00003)&(abs(v[:,2]-H*(.35*u+.65*u*u))<.00003)) for u in t),'measured concave roof curve')
    check(collections.Counter(a['variant'] for a in rows(fc,17))=={'A':4,'B':4},'eight roof trains')
    for v in ['A','B']:
        r=source(fc,17,v)
        check(r['order']==['骑凤仙人','龙','凤','狮','天马','海马','狻猊','押鱼','獬豸','斗牛','行什'] and r['terminal']=='垂兽','tile figure order')
        pts=positions(fc,17,v)
        for q in r['stations']:check(np.min(np.linalg.norm(pts-q,axis=1))<.18,'station geometry')
    for i in [21,22,23,27]:check(near(points(fc,i)[:,0],0),'centreline')
    check(source(fc,22)['leaves']==7 and source(fc,21)['armrest_dragons']==13,'seat and screen')
    check(all(80000<=source(fc,k)['triangles']<=150000 for k in (21,22)),'gilt hero mesh budget')
    check({source(fc,24,r['variant'])['object_name'] for r in rows(fc,24)}=={'日晷','嘉量'},'terrace objects')
    doc,get=glb(safe(source(fc,27)['source']))
    plate=next(a for mi,a in primitives(doc['meshes'][0],get) if doc['materials'][mi]['name']=='PLAQUE')
    front=local(plate['NORMAL'])[:,1]<-.99
    pos=local(plate['POSITION'])[front]
    uv=plate['TEXCOORD_0'][front]
    check(len(pos)>=6 and near(uv[:,0],pos[:,0]/1.38+.5) and near(uv[:,1],1-(pos[:,2]-.18)/1.99),'vertical tablet UV direction')
    check(near(rows(fc,27)[0]['rotation_ue_deg']['yaw'],0) and source(fc,27)['inscription']=='太和殿','name tablet facing')
    return dict(WH=dict(south_columns=6,north_front=4,returns=4,tall_windows=3,chandeliers=3),FC=dict(columns=len(columns),gold=6,
                roof_sectors=72,processions=8,beasts_per_train=10,inscription='太和殿',tablet_uv='front, upright',height_m=35.05))
def match(rec,files):
    row=files[rec['source']]
    for k in ['triangles','slots','sha256']:
        check(rec[k]==row[k],(rec['source'],k))
    if 'bounds_m' in rec:
        check(near(row['bounds_m'],rec['bounds_m'],.00001) and near(np.subtract(*row['bounds_m'][::-1]),rec['size_wdh_m'],.00001),'manifest bounds '+rec['source'])
def assembly(level,files):
    count=0
    error=0.
    for proto in level['prototypes']:
        match(proto,files)
        src=files[proto['source']]
        path=safe(proto['parts_manifest'])
        check(sha(path)==proto['parts_sha256'],'parts hash')
        parts=read(path)
        z=parts['zones']
        count+=len(z)
        check(3<=len(z)<=12 and [k['weight_bp'] for k in z]==proto['zone_weight_bp']==parts['zone_weight_bp'] and sum(proto['zone_weight_bp'])==10000 and min(proto['zone_weight_bp'])>0,'weights')
        check(parts['frame']=='parent_xyz_m','part origin')
        if level['map']!='BM':
            check(read(path.parent/path.name.replace('parts','asset',1))==proto,'prototype sidecar '+proto['source'])
        bounds=[]
        vols=0.
        for i,x in enumerate(z,1):
            match(x,files)
            meta=files[x['source']]
            check(near(x['local_translation_m'],0) and meta['cut_area_m2']>0,'fragment frame / caps')
            prefix=proto['type_id']+('_'+proto['variant'] if proto['variant']!='A' else '')
            check(Path(x['source']).name==f'{prefix}_Z{i:02d}.glb','zone name')
            check(x['zone_id']==f'Z{i:02d}' and x['leaves'] and x['leaves'][0]['collision']['kind']=='convex_hull','zone')
            bounds.append(np.array(meta['bounds_m'])+x['local_translation_m'])
            vols+=meta['volume_m3']
        delta=np.max(abs(np.stack([np.min(bounds,axis=(0,1)),np.max(bounds,axis=(0,1))])-src['bounds_m']))
        error=max(error,float(delta))
        check(delta<=.01 and abs(vols-src['volume_m3'])/src['volume_m3']<.00015,('reassembly',proto['source'],delta,vols,src['volume_m3']))
    for a in level['backgrounds']+[level['platform']]:match(a,files)
    return dict(prototypes=len(level['prototypes']),zones=count,max_bounds_error_m=error,backgrounds=len(level['backgrounds']),
                static_files=len({r['source'] for r in level['backgrounds']})+1)
def all_assemblies(levels,files):
    per={k:assembly(l,files) for k,l in levels.items()}
    referenced=set()
    for l in levels.values():
        for p in l['prototypes']:
            referenced.add(p['source'])
            referenced.update(z['source'] for z in read(safe(p['parts_manifest']))['zones'])
        referenced.update(r['source'] for r in l['backgrounds']+[l['platform']])
    for path in ('Equipment/equipment.json','Calibration/calibration.json'):
        for item in read(safe(path))['assets']:
            match(item,files)
            referenced.add(item['source'])
    fragments=read(EX/'Calibration/parts.json')['zones']
    referenced.update(z['source'] for z in fragments)
    case=files['Calibration/SM_TestCase.glb']
    bounds=np.vstack([np.asarray(files[z['source']]['bounds_m'])+z['local_translation_m'] for z in fragments])
    error=float(np.max(abs(np.stack([bounds.min(0),bounds.max(0)])-case['bounds_m'])))
    volume=sum(files[z['source']]['volume_m3'] for z in fragments)
    check(len(fragments)==4 and error<=.01 and abs(volume/case['volume_m3']-1)<.00015,'calibration reassembly')
    check(referenced==set(files),('untracked or missing GLB',referenced.symmetric_difference(files)))
    return dict(levels=per,prototypes=sum(x['prototypes'] for x in per.values()),zones=sum(x['zones'] for x in per.values()),
                calibration_zones=len(fragments),calibration_error_m=error,
                max_bounds_error_m=max(error,max(x['max_bounds_error_m'] for x in per.values())))
def equipment(files):
    rig=read(EX/'Equipment/equipment.json')
    for item in rig['assets']:match(item,files)
    doc,get=glb(EX/'Equipment/SM_Excavator_Preview.glb')
    nodes={n['name']:n for n in doc['nodes']}
    parent={doc['nodes'][k]['name']:n['name'] for n in nodes.values() for k in n.get('children',[])}
    for name,n in nodes.items():
        src=rig['nodes'][name]
        check(parent.get(name)==src['parent'] and near(local(np.array(n['translation'],float)),src['local_pivot_m']),name+' hierarchy')
        if 'mesh' in n:
            own,get2=glb(EX/f'Equipment/SM_Excavator_{name}.glb')
            check(near(own['nodes'][0]['translation'],0),'joint frame')
            for (_,a),(_,b) in zip(primitives(doc['meshes'][n['mesh']],get),primitives(own['meshes'][0],get2),strict=True):
                check(np.array_equal(a['POSITION'],b['POSITION']),'preview geometry')
    for child,l in [('Stick',3.8),('Bucket',2.65),('TipC',1.05)]:check(near(nodes[child]['translation'],[0,0,-l]),'joint length')
    check(all(parent[t]=='Bucket' for t in ['TipL','TipC','TipR']),'teeth')
    teeth,get=glb(EX/'Equipment/SM_Excavator_Bucket.glb')
    p=local(np.vstack([a['POSITION'] for _,a in primitives(teeth['meshes'][0],get)]))
    end=np.unique(p[np.abs(p[:,1]-1.05)<.00001,0])
    check(len(end)==10 and near((end[::2]+end[1::2])/2,np.arange(-2,3)*.255),'five actual cutting teeth')
    for key in ['Calibration/SM_Calibration_1m.glb','Calibration/SM_Scale_180cm.glb']:
        a,b=files[key]['bounds_m']
        check(near(np.subtract(b,a),1) if '1m' in key else near(b[2]-a[2],1.8),key)
    for a in read(EX/'Calibration/parts.json')['zones']:match(a,files)
    b=files['Calibration/SM_Normal_PositiveY_Front.glb']['bounds_m']
    check(b[1][0]>.64 and b[0][1]<-.08,'asymmetric witness')
    return dict(equipment=9,boom_m=3.8,stick_m=2.65,tip_radius_m=1.05,teeth=5,calibration='m, +Z glTF front, +X right')
def native(files):
    smoke=read(EX/'Calibration/blender_import.json')
    check(smoke['status']=='PASS' and len(smoke['poses'])==3 and {p.split('/')[0] for p in smoke['files']}=={'BM','WH','FC','Equipment','Calibration'},'native import')
    check(all(files[k]['sha256']==v for k,v in smoke['files'].items()),'stale Blender test')
    error=max(r['max_tip_error_m'] for r in smoke['poses'])
    check(error<.00001,'pose error')
    return dict(blender=smoke['blender'],samples=len(smoke['files']),poses=3,max_tip_error_m=error)
def textures():
    hashes=read(EX/'Textures/sha256.json')
    info=read(EX/'Textures/materials.json')
    check(set('LS MA HM GR GD RG WS OAK RED POLY TILE BR PAT GOLD GL CR YEL STEEL RUB PLAQUE HEXI DRAGON TERRA COPPER VERDIGRIS LAND DUSK'.split())<=info.keys(),'PBR set')
    check({p.name for p in (EX/'Textures').glob('*.png')}==set(hashes),'texture inventory')
    for name,digest in hashes.items():check(sha(safe('Textures/'+name))==digest,name)
    for k in info:
        for suffix in ['BC','N','ORM']:
            name=f'T_{k}_{suffix}.png'
            file=safe('Textures/'+name)
            check(name in hashes,'texture '+name)
            with Image.open(file) as im:
                check(min(im.size)>=2048 and im.mode=='RGB','format')
                im.verify()
    gl=np.array(Image.open(EX/'Textures/T_CAL_N.png')).astype(int)
    dx=np.array(Image.open(EX/'Calibration/T_CAL_N_DirectX.png')).astype(int)
    check(np.ptp(gl[:,:,1])>50,'normal flip')
    check(near(gl[:,:,[0,2]],dx[:,:,[0,2]],1) and near(gl[:,:,1]+dx[:,:,1],255,1),'DX swizzle')
    mask=np.asarray(Image.open(EX/'Textures/T_GD_Mask.png'))
    check(all(a.std()>21 for a in np.array_split(mask,3)),'GD bands')
    return dict(materials=len(info),png=len(hashes))
def renders():
    paths=[]
    for n in ['bm_01_south_portico','bm_02_great_court','bm_03_hero_exhibits','bm_04_fracture_exploded','tools_01_lineup',
              'wh_01_south_portico','wh_02_north_portico','wh_03_interiors','fc_01_front_facade','fc_02_roof_dougong_detail','fc_03_throne_and_bronzes','wh_fc_04_fracture_exploded']:
        p=ROOT/'renders/phase2'/(n+'.png')
        with Image.open(p) as im:
            check(im.size==(1600,900) and np.asarray(im.convert('RGB')).std()>15,'render '+n)
            paths.append(dict(name=p.name,size=im.size,sha256=sha(p)))
    return paths
def main():
    result={}
    issues=[]
    files={}
    levels={k:read(EX/k/'level.json') for k in ['BM','WH','FC']}
    level=levels['BM']
    paths=sorted(p for p in EX.rglob('*.glb') if 'UpgradeA' not in p.parts)
    for p in paths:
        try:files[p.relative_to(EX).as_posix()]=inspect(p)
        except Exception as e:
            issues.append(f'{p.name}: {e}')
            print(issues[-1],flush=True)
    for k,fn,args in [('economy',combined_economy,[levels]),('grid',lattice,[level]),('metric',dimensions,[level]),
                      ('landmark_checks',landmarks,[levels]),('assembly',all_assemblies,[levels,files]),('equipment',equipment,[files]),
                      ('textures',textures,[]),('blender_import',native,[files]),('renders',renders,[])]:
        if k in ['renders','blender_import'] and '--geometry-only' in sys.argv:continue
        try:
            result[k]=fn(*args)
            print(k,result[k],flush=True)
        except Exception as e:
            traceback.print_exc()
            issues.append(f'{k}: {e}')
    result.update(status='FAIL' if issues else 'PASS',glb_total=len(paths),glb_passed=len(files),errors=issues,
                  scope='GLB topology, per-shell winding and volume, metric control points, assembly, prices, PBR. No UE simulation or cross-shell intersection test.')
    (EX/'file_inventory.json').write_text(json.dumps(files,indent=2),'utf8')
    (EX/'validation.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),'utf8')
    print(result['status'],len(files),'/',len(paths),'issues',len(issues))
    if issues:sys.exit(1)
if __name__=='__main__':main()
