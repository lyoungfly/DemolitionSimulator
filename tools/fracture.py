"""Closed per-shell plane cuts. Parent coordinates retained for exact reassembly."""
from geometry import *
def partition(m,n,axis=None,style='S',fractions=None):
    points=np.vstack([t.v for t in m])
    ext=np.ptp(points,0)
    if axis is None:axis=int(np.argmax(ext))
    center=m.bounds().mean(0)
    j,k=(axis+1)%3,(axis+2)%3
    pieces=[]
    rest=m
    prior=[]
    for i in range(n-1):
        u=I[axis].copy()
        # Nonparallel splitting planes, bounded so that adjacent cuts never cross within the part.
        for ix,phase in [(j,.62),(k,2.47)]:
            u[ix]=sin(i*2.49+phase)*min(.49,ext[axis]/(n*max(.01,ext[ix]))*.31)
        if fractions and n==6 and ext[2]>12 and i in (0,n-2):
            u[j]*=.043
            u[k]*=.043
        u=unit(u)
        f=fractions[i] if fractions else (i+1)/n
        target=center@u+(f-.5)*ext[axis]*u[axis]
        proj=np.sort(points@u)
        # Stay away from exact edges and float32 slivers.
        gap=min(.00015,ext[axis]*.00016)
        for delta in range(700):
            d=target+gap*delta*((-1)**delta)
            idx=np.searchsorted(proj,d)
            if idx and idx<len(proj) and min(d-proj[idx-1],proj[idx]-d)>gap*.65:break
        high,low=Model(),Model()
        for t in rest:
            a,b=t.cut(u,d)
            if a is not None:high.append(a)
            if b is not None:low.append(b)
        assert len(low) and len(high),(axis,i,ext)
        prior=prior+[(u,d)]
        pieces.append((low,prior))
        rest=high
    pieces.append((rest,prior))
    return pieces
def weights(vol):
    raw=vec(vol)*10000/sum(vol)
    w=np.floor(raw).astype(int)
    for i in np.argsort(-(raw-w),kind='stable')[:10000-w.sum()]:w[i]+=1
    return w.tolist()
def proxies(m):
    # Convex proxy from the 26 support directions. A small inward error is preferable
    # to adding a separate rigid body for each dentil, rib or moulding.
    v=np.vstack([p.v for p in m])
    directions=np.array([(x,y,z) for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if (x,y,z)!=O])
    pts=v[np.unique((v@directions.T).argmax(0))]
    return dict(kind='convex_hull',points_m=pts.round(7))
def fracture(path,stem,m,n,style,axis=None,fractions=None):
    zones=partition(m,n,axis,style,fractions)
    records=[]
    volumes=[]
    for i,(z,planes) in enumerate(zones,1):
        tag='Z%02d'%i
        rec=asset(path/'Parts'/f'{stem}_{tag}.glb',z,planes,dict(zone=tag,parent=stem))
        if not any(k.endswith('_Interior') for k in rec['slots']):raise ValueError(('No cut',stem,tag))
        a,b=z.bounds()
        vol=sum(volume(t.v,t.f) for t in z)
        assert vol>1e-10
        volumes.append(vol)
        rec.update(zone_id=tag,local_translation_m=O,centroid_m=(a+b)/2,volume_m3=vol,
                   leaves=[dict(leaf_id=tag+'_L01',collision=proxies(z),frame='parent',shells=len(z))])
        records.append(rec)
    w=weights(volumes)
    for rec,bp in zip(records,w):rec['weight_bp']=bp
    assert min(w)>0
    return dict(profile=style,zone_weight_bp=w,frame='parent_xyz_m',zones=records)
