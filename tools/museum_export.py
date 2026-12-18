from fracture import *
BM=EX/'BM'
catalog=json.loads((ROOT/'docs/MODULE_CATALOG.json').read_text('utf8'))
byid={m['id']:m for m in catalog['modules']}
def tid(i):return 'BM_%02d'%i
def export(i,m,v='A',n=4,axis=None,pivot='base_center',fractions=None,**info):
    key=tid(i)
    stem=key if v=='A' else key+'_'+v
    folder=BM/key
    path=folder/f'SM_{key}_{v}.glb'
    print('Mesh',key,v,len(m),flush=True)
    metric_model(m,stem)
    rec=asset(path,m,extra=dict(type_id=key,variant=v,pivot=pivot))
    parts=fracture(folder,stem,m,n,byid[key]['profile'],axis,fractions)
    manifest=folder/('parts.json' if v=='A' else 'parts_'+v+'.json')
    write(manifest,parts)
    rec.update(type_id=key,variant=v,pivot=pivot,zone_weight_bp=parts['zone_weight_bp'],parts_manifest=rel(manifest),parts_sha256=sha(manifest),
               topology_sha256=hashlib.sha256(b''.join(np.asarray(t.f,'<i4').tobytes() for t in m)).hexdigest(),**info)
    write(folder/('asset.json' if v=='A' else 'asset_'+v+'.json'),rec)
    return rec
def arch_assets():
    from museum_arch import column,steps,cornice,pediment,door,reading,stair,wall,guide
    for i in (1,2):
        export(i,column(),n=6,axis=2,fractions=[.049,.227,.461,.723,.934],shaft_diameter_m=1.524,flutes=24)
    export(3,steps(),axis=0)
    export(4,cornice(),axis=0)
    export(5,pediment(),n=6,axis=0,pivot='back_lower')
    export(7,door(),axis=0,pivot='back_lower')
    export(10,reading(),axis=2,pivot='outer_arc')
    export(10,reading(True),'B',axis=2,pivot='outer_arc')
    for s,v in [(1,'A'),(-1,'B')]:
        m=stair(s)
        c=m.bounds().mean(0)*[1,1,0]
        export(11,m.move(-c),v,5,0,offset_m=c)
    export(18,column(True),axis=2)
    export(20,wall(),axis=0,pivot='back_lower')
    export(21,guide(),axis=2,pivot='back_lower')
def roof_assets():
    from museum_arch import lattice
    for k,g,s,owned in lattice():
        for i,m in [(8,g),(9,s)]:
            a,b=m.bounds()
            c=(a+b)*.5
            c[2]=a[2]
            v='A' if k==0 else f'R{k:02d}'
            export(i,m.move(-c),v,4,offset_m=c,zone_index=k,**({'panel_count':69,'thickness_m':.03876} if i==8 else {'edges':owned,'section_m':[.10,.22]}))
