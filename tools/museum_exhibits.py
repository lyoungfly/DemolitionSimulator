"""Close-up exhibits. Stone front in -Y. Sculptures are procedural interpretations."""
from museum_export import *
def surface(front,back,key):
    rows,cols=front.shape[:2]
    ids=np.arange(cols*rows).reshape(rows,cols)
    a=ids[:-1,:-1].flatten()
    b=a+1
    c=b+cols
    d=a+cols
    f=np.vstack([np.stack([a,b,c],1),np.stack([a,c,d],1)])
    ring=np.r_[ids[0,:-1],ids[:-1,-1],ids[-1,:0:-1],ids[:0:-1,0]]
    e=np.roll(ring,-1)
    v=front.reshape(-1,3)
    N=len(v)
    if np.ndim(back)==0:
        # A plane can share a fan apex, avoiding an unnecessary duplicate dense grid.
        B=ring.copy()
        v2=v[ring].copy()
        v2[:,1]=back
        v=np.vstack([v,v2,v2.mean(0)])
        a=N+np.arange(len(B))
        b=np.roll(a,-1)
        f=np.vstack([f,np.stack([b,a,a*0+len(v)-1],1)])
    else:
        v=np.vstack([v,back.reshape(-1,3)])
        a=ring+N
        b=e+N
        f=np.vstack([f,f[:,::-1]+N])
    f=np.vstack([f,np.stack([e,ring,a],1),np.stack([e,a,b],1)])
    return Model([Solid(v,f,key,True)])
def rosetta():
    # EA24. Heights measured along the photographed, chipped inscription plane.
    U,V=np.meshgrid(np.linspace(0,1,141),np.linspace(0,1,211))
    interp=lambda A:np.interp(U,*zip(*A))
    top=interp([(0,.716),(.056,.766),(.139,.844),(.264,.917),(.36,.949),(.475,.979),(.76,.997),(.854,1),(.907,.972),(1,.775)])
    bottom=interp([(0,.116),(.11,.083),(.33,.035),(.58,.006),(.681,0),(.76,.022),(.884,.085),(1,.152)])
    H=bottom+(top-bottom)*V
    edge=np.minimum.reduce([U,1-U,V,1-V])
    wave=.004*np.sin(86*U+V*15)+.002*np.sin(187*U-124*V)+.004*np.cos(58*V-U*7)
    X=(U-.5)*(1-.085*H-.042*np.sin(H*5))-.05*H+.013*np.sin(9*H)+wave*.7
    Z=H+wave*.43
    worn=np.clip(1-12*edge,0,1)
    flake=np.maximum(0,U-.956+.185*H)+np.maximum(0,.096-U+.292*(H-.74))
    Y=-.131+.009*np.sin(4*U+2*V)+.004*np.cos(11*U-V)+worn**2*.031+flake*.315+(.12+worn)*wave
    front=np.stack([X,Y,Z],-1)
    back=np.stack([X*.921+.037*V,.075+.048*np.sin(U*pi)+wave*1.74-.037*worn,Z*.98+.01],-1)
    return surface(front,back,'GD').fit((.757,.284,1.123))
def case(hero):
    w,d,h=(1.6,1.05,2.3) if hero else (1.2,.72,1.9)
    m=Model()
    z=.654 if hero else .32
    for a,b,k,sh in [(0,.064,'STEEL',.082),(.064,z-.06,'PA',.014),(z-.06,z-.024,'BR',.003),(z-.024,z,'PA',.009),(h-.068,h-.014,'PA',0),(h-.014,h,'STEEL',.008)]:
        m.box((0,0,(a+b)/2),(w-sh,d-sh,b-a),k,.006)
    H=h-.068-z
    for s in (-1,1):
        m.box((0,s*(d/2-.007),z+H/2),(w-.035,.01,H),'GL')
        m.box((s*(w/2-.007),0,z+H/2),(.01,d-.031,H),'GL')
        for ss in (-1,1):
            m.box((s*(w/2-.013),ss*(d/2-.013),z+H/2),(.026,.026,H),'PA',.004)
            m.cyl((s*w*.37,ss*d*.32,z),(s*w*.37,ss*d*.32,z+.007),.045,'GOLD',24)
            m.cyl((s*w*.37,ss*d*.32,z+.007),(s*w*.37,ss*d*.32,z+.01),.036,'PA',24)
        m.box((s*(w/2-.11),0,h-.081),(.05,d*.79,.025),'PA',.007)
    if hero:
        m.box((0,.024,z+.05),(.91,.55,.10),'DARK',.012)
        m.box((0,-.375,z+.021),(.46,.131,.024),'SAND',.005,rot(.12,'X'))
        for x in [-.225,.21]:m.box((x,-.139,z+.141),(.028,.067,.116),'BR',.004)
    else:
        for a in [.449,1.217]:
            m.box((0,0,a),(w-.067,d-.063,.015),'GL',.002)
            for s in [-1,1]:m.box((0,s*(d/2-.044),a-.018),(w-.056,.021,.029),'PA')
    return m
def pedestal():
    m=Model()
    for a,b,w,d,k in [(0,.072,2.182,1.727,'DARK'),(.072,.162,2.3,1.8,'GR'),(.162,.205,2.234,1.746,'GR'),(.205,.982,2.176,1.698,'GR'),(.982,1.123,2.222,1.729,'GR'),(1.123,1.157,2.213,1.717,'BR'),(1.157,1.35,2.30,1.8,'GR')]:
        m.box((0,0,(a+b)/2),(w,d,b-a),k,.012)
    m.box((0,-.86,.742),(.617,.032,.218),'BR',.012)
    for i in range(4):m.box((-.047,-.879,.787-i*.032),(.469-.041*i,.009,.008),'DARK')
    return m
def pots(variant):
    m=Model()
    for i,(x,y,s) in enumerate([(-.086,.051,1),(.143,-.056,.616),(.072,.134,.414)]):
        kind=(variant+i)%4
        p=[[(0,.092),(.034,.11),(.059,.077),(.107,.062),(.193,.104),(.324,.145),(.386,.149),(.421,.142),(.464,.105),(.482,.068),(.586,.055),(.615,.094),(.65,.097)],
           [(0,.081),(.027,.087),(.052,.065),(.136,.091),(.251,.14),(.362,.157),(.414,.145),(.471,.074),(.496,.035),(.601,.032),(.618,.058),(.65,.057)],
           [(0,.072),(.04,.079),(.083,.051),(.176,.074),(.273,.14),(.41,.159),(.555,.134),(.586,.128),(.624,.152),(.65,.156)],
           [(0,.099),(.039,.106),(.081,.065),(.154,.08),(.289,.157),(.37,.147),(.433,.111),(.45,.062),(.614,.073),(.634,.089),(.65,.091)]][kind]
        g=Model()
        key='CLAY' if kind!=1 else 'CE'
        rings=[*p]+[(z,r-.014) for z,r in p[:1:-1]]+[(.041,.032)]
        # One watertight ceramic wall with a rolled rim and inner bowl.
        g.turn(O,rings,key,52)
        for j in [1,4,6,7,9,len(p)-1]:
            z,r=p[j]
            g.torus((0,0,z),r,.006,'DARK' if j%3 else 'BR',40,8)
        if kind!=2:
            for side in ([-1,1] if kind!=1 else [1]):
                g.tube([(side*xx,0,zz) for xx,zz in [(p[-3][1]-.004,p[-3][0]),(.108,.586),(.17,.571),(.188,.521),(.163,.441),(p[7][1]-.005,p[7][0])]],.013,key)
        for j in range(14):
            a=j*tau/14
            z=(p[5][0]+p[6][0])*.5
            r=(p[5][1]+p[6][1])*.5
            g.ball((r*cos(a),r*sin(a),z),(.004,.011,.019),'DARK',8,rot(a))
        m.extend(g.move((x,y,0),s=s))
    return m.fit((.55,.45,.65))
def ramesses():
    m=Model()
    K='RG'
    def profile(rows,n=112,nz=60,shape=None):
        h=np.linspace(rows[0][0],rows[-1][0],nz)
        a,z=np.meshgrid(np.arange(n)*tau/n,h)
        r,d,cy,off=[np.interp(z,*[q for q in (np.array(rows)[:,0],np.array(rows)[:,i])]) for i in range(1,5)]
        x=r*np.sin(a)+off
        y=cy-d*np.cos(a)
        if shape is not None:x,y,z=shape(x,y,z,a)
        m.rings(np.stack([x,y,z],2),K,True)
    def body(x,y,z,a):
        # Fractured truncation on one shoulder, broad carved clavicles and pectorals.
        w=np.maximum(0,np.cos(a))
        rough=np.sin(19*a+8*z)*.011+np.sin(31*z+11*a)*.009
        loss=np.clip((x-.62)*2,0,1)*np.clip((z-.65)*2,0,1)
        y+=.152*loss+w*(.044*np.exp(-((z-.667-.18*x*x)/.045)**2)-.093*np.exp(-((z-.864)/.164)**2))
        y+=rough*(.23+loss+np.exp(-z/.175))
        y+=.038*np.exp(-((x-.69*(z-.4)+.14)/.014)**2)*w
        return x,y,z
    profile([(0,.698,.414,.072,-.125),(.16,.734,.472,.07,-.11),(.38,.816,.497,.057,-.071),(.707,.989,.512,.049,-.022),(.931,1.006,.488,.038,-.011),(1.102,.878,.451,.078,0),(1.214,.539,.361,.064,0),(1.418,.377,.317,.058,0),(1.584,.307,.264,.048,0)],152,93,body)
    # Rear Nemes mass, shoulder lappets and chisel lines.
    profile([(.715,.451,.228,.182,0),(.921,.665,.315,.176,0),(1.29,.804,.396,.139,0),(1.497,.771,.418,.122,0),(1.805,.681,.43,.112,0),(2.044,.564,.433,.116,0),(2.212,.47,.416,.128,0),(2.328,.308,.295,.13,0)],96,33)
    for s in [-1,1]:
        g=Model()
        g.poly([(.28,2.095),(.464,2.095),(.675,1.742),(.797,1.344),(.676,1.231),(.594,.837),(.349,.783),(.343,1.064),(.439,1.398),(.381,1.736)],-.441,.073,K)
        for i in range(18):
            t=i/17
            z=.868+.473*t
            g.tube([(.367+.088*t,-.452,z-.021),(.472+.123*t,-.47,z),(.586+.067*t,-.447,z+.041)],.011,K,8)
        for i in range(12):
            t=i/12
            g.tube([(.451,-.447,1.494+.52*t),(.511+.192*(1-t),-.446,1.415+.512*t),(.712-.137*t,-.431,1.454+.415*t)],.007,K,8)
        m.extend(g.move(s=[s,1,1]))
        m.ball((s*.398,-.331,1.766),(.093,.094,.165),K,28)
        m.tube([(s*(.418+.047*cos(a)),-.409,1.771+.119*sin(a)) for a in np.linspace(-1.56,3.85,29)],.018,K)
        m.ball((s*.429,-.416,1.739),(.03,.018,.049),K)
    def face(x,y,z,a):
        w=np.maximum(0,np.cos(a))**2
        def G(x0,z0,sx,sz):return np.exp(-((abs(x)-x0)/sx)**2-((z-z0)/sz)**2)
        y+=w*(.051*G(.174,1.838,.117,.057)-.059*G(.164,1.916,.159,.055)-.042*G(.188,1.732,.16,.085)-.044*G(0,1.547,.2,.091)-.061*G(0,1.425,.119,.047)-.078*G(0,1.79,.048,.163)-.084*G(0,1.681,.076,.058)-.039*G(.07,1.675,.043,.026))
        return x,y,z
    profile([(1.341,.083,.136,-.38,0),(1.376,.166,.242,-.32,0),(1.432,.226,.317,-.281,0),(1.54,.297,.361,-.235,0),(1.724,.377,.414,-.179,0),(1.837,.388,.422,-.162,0),(1.983,.383,.411,-.16,0),(2.121,.407,.399,-.136,0),(2.22,.351,.381,-.118,0)],176,143,face)
    for s in [-1,1]:
        m.ball((s*.161,-.537,1.836),(.114,.052,.056),K,28,rot(s*.229))
        for sign in [1,-1]:
            p=[]
            for t in np.linspace(-1,1,23):
                x=.162+t*.121
                p.append((s*x,-.584+.054*t+.027*t*t,1.832+sign*(1-t*t)*(.044 if sign==1 else .027)+t*.013))
            m.tube(p,.011 if sign==1 else .008,K,10)
        m.tube([(s*x,y,z) for x,y,z in [(.055,-.631,1.915),(.119,-.624,1.937),(.189,-.584,1.945),(.269,-.512,1.928),(.327,-.437,1.897)]],[.009,.016,.018,.014,.005],K)
        m.ball((s*.061,-.685,1.677),(.046,.04,.03),K,18)
    for sign in [1,-1]:
        t=np.linspace(-1,1,41)
        m.tube([(i*.152,-.655+.082*i*i,1.548+.016*i*i+sign*(.012+.005*cos(i*6))) for i in t],.004+.019*(1-t*t),K,14)
    m.turn((0,-.624,0),[(.895,.147,.123),(.938,.155,.119),(1.201,.114,.107),(1.394,.105,.081)],K,42,rot(.122,'X'))
    for i in range(16):
        z=.907+.0296*i
        r=.148-.045*i/16
        m.turn((0,-.624,0),[(z,r,r*.83),(z+.012,r+.006,r*.83+.006),(z+.02,r,r*.83)],K,36,rot(.122,'X'))
    # Nemes brow band, crown and uraeus.
    profile([(2.007,.451,.489,-.089,0),(2.071,.49,.515,-.057,0),(2.229,.459,.506,-.027,0),(2.282,.39,.464,-.008,0),(2.525,.345,.399,.027,-.011),(2.632,.24,.305,.026,-.015),(2.663,.144,.192,0,-.021)],112,39)
    for z in [2.013,2.067,2.245]:
        m.turn((0,-.067,0),[(z,.465,.504),(z+.018,.478,.514),(z+.027,.469,.508)],K,78)
    for i in range(15):
        a=(i-7)*.17
        m.tube([(.388*sin(a),-.464*cos(a),2.284),(.364*sin(a),-.431*cos(a),2.426),(.328*sin(a),.018-.397*cos(a),2.528)],.011,K,8)
    m.tube([(0,-.585,2.033),(0,-.611,2.124),(0,-.571,2.206),(0,-.541,2.27),(0,-.582,2.292)],[.048,.061,.051,.037,.029],K,18)
    return m.fit((2.033,1.48,2.668))
def exhibits():
    export(12,case(True),n=5,axis=2)
    export(13,rosetta(),n=4,axis=2)
    export(14,ramesses(),n=6,axis=2,fractions=[.232,.424,.547,.738,.857])
    export(16,case(False),n=4,axis=2)
    for i in range(4):export(17,pots(i),chr(65+i),n=4,axis=2)
    export(19,pedestal(),n=4,axis=2)
