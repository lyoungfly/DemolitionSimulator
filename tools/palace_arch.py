"""Terraces, columns, three-stepped dougong, hexi beams and lattice leaves."""
from palace_carving import *
HM='HM'
RED='RED'
G='GOLD'
spans=[3.62,5.55,8.47,3.59,7.47,11.21]
X=np.round(np.cumsum([-30.055,3.62,5.55,5.55,5.55,5.55,8.47,5.55,5.55,5.55,5.55,3.62]),5)
Y=np.round(np.cumsum([-16.665,3.59,7.47,11.21,7.47,3.59]),5)
def plinth():
    m=Model()
    for a,b,d0,d1 in [(0,.16,.814,.814),(.16,.193,.79,.803),(.193,.256,.802,.711),(.256,.32,.711,.534),(.32,.34,.557,.576),(.34,.66,.516,.516),(.66,.68,.601,.601),(.68,.737,.577,.711),(.737,.803,.711,.803),(.803,.84,.806,.807),(.84,1,.85,.85)]:
        m.rings([[(-3.5,0,z*2.71),(3.5,0,z*2.71),(3.5,-d,z*2.71),(-3.5,-d,z*2.71)] for z,d in [(a,d0),(b,d1)]],HM)
    for j in range(5):
        m.box(((j-2)*1.39,-.525,1.359),(.113,.174,.844),HM,.021)
        for dz in [-.354,.354]:m.box(((j-2)*1.39,-.572,1.359+dz),(.275,.137,.116),HM,.017)
    for j in range(4):
        x=(j-1.5)*1.39
        border(m,x,-.527,1.357,1.011,.532,.047,.052,HM)
        rosette(m,(x,-.551,1.357),.213,HM,10)
    return m
def railing(fine=True):
    m=Model()
    for z,h,d in [(0,.091,.203),(.091,.044,.177),(.135,.433,.115),(.568,.044,.159),(.612,.062,.111),(.674,.106,.187)]:
        m.box((0,0,z+h/2),(1.65,d,h),HM,.012 if fine else .004)
    for s in pair:
        m.box((s*.764,0,.408),(.095,.176,.586),HM,.008)
        if fine:
            border(m,s*.475,-.062,.358,.429,.325,.022,.04,HM)
            cloud(m,(s*.493,-.091,.349),.061,HM,s)
            fret(m,(s*.477,.074,.341),.362,.296,HM)
    if fine:
        circle(m,0,-.077,.351,.186,.023,HM,36)
        rosette(m,(0,-.075,.351),.168,HM,13,11)
        for i in range(14):
            x=(i-6.5)*.106
            m.box((x,-.067,.611),(.071,.048,.075),HM,.005,rot(pi/4,'Y'))
    return m.fit((1.65,.18,.78))
def post(fine=True):
    m=Model()
    for z,h,w in [(0,.092,.28),(.092,.663,.221),(.755,.069,.265),(.824,.063,.236)]:
        m.box((0,0,z+h*.5),(w,w,h),HM,.012)
    m.turn((0,0,.887),[(0,.133),(.033,.136),(.054,.093),(.074,.079),(.101,.109),(.17,.137),(.205,.129),(.242,.093),(.277,.054),(.29,.064),(.313,.021)],HM,20 if fine else 10)
    if fine:
        for i in range(9):
            a=tau*i/9
            m.tube([polar(r,a+t,z) for r,t,z in [(.093,0,.978),(.136,.266,1.038),(.127,.443,1.101),(.071,.754,1.159)]],.012,HM,7)
        for j in range(4):
            g=Model()
            border(g,0,-.113,.423,.167,.549,.015,.017,HM,.003)
            m.extend(g.move(R=rot(j*pi/2)))
    return m.fit((.28,.28,1.2))
def drain():
    m=face(HM)
    m.box((0,.706,.133),(1.198,1.866,1.236),HM,.066)
    return m.fit((.3,.72,.32),True)
def imperial():
    m=Model()
    d=hypot(5.6,2.71)
    m.box((0,.174,d/2),(3.6,.348,d),HM,.026)
    for s in pair:
        for x,t,k in [(1.731,.138,HM),(1.546,.081,HM),(1.476,.025,'MA')]:
            m.box((s*x,-.029,d/2),(t,.105,d-.038),k,.013)
        for j in range(7):fret(m,(s*1.628,-.036,(j+.5)*d/7),.153,.659,HM)
        for j in range(8):cloud(m,(s*(.981+.11*sin(j*2)),-.031,.451+j*.741),.142,HM,s)
    g=lung(HM,True)
    for j in range(3):
        m.extend(g.move((0,-.031,.094+2.007*j),s=[1.526*(-1)**j,1,1.024]))
    for j in range(5):
        m.tube([(x,-.073,.139+j*.104+.088*sin(x*7+j)) for x in np.linspace(-1.438,1.438,52)],.026,HM,8)
    return m.move((0,-2.8,0),rot(-atan2(5.6,2.71),'X'))
def steps():
    m=Model()
    for j in range(16):
        z=2.71*(j+1)/16
        y=-2.8+.35*(j+.5)
        m.box((0,y,(z-.052)/2),(4.199,.349,z-.052),HM,.005)
        m.box((0,y-.008,z-.026),(4.2,.35,.052),'MA',.007)
        for s in pair:m.box((s*2.038,y,z+.026),(.112,.35,.052),HM,.006)
    return m
def block(m,p,w,d,h,k='JADE'):
    x,y,z=p
    m.rings([[(x+s*w*r,y+t*d*r,z+u*h) for s,t in [(-1,-1),(1,-1),(1,1),(-1,1)]] for r,u in [(.336,0),(.5,.47),(.5,1)]],k)
def bracket(corner=False,full=True):
    m=Model()
    block(m,(0,0,0),.523,.472,.191,'RED')
    for j in range(3):
        z=.178+.312*j
        w=.484+.151*j
        y=-.303*j
        b=Model()
        pts=[(-w,.178),(-w,.083),(-w+.108,.082),(-w+.164,.026),(-.178,0),(.178,0),(w-.164,.026),(w-.108,.082),(w,.083),(w,.178)]
        b.poly(pts,y-.108,y+.108,'BLUE' if j%2==0 else 'JADE')
        for s in pair:
            block(b,(s*(w-.112),y,z*.0+.172),.238,.251,.147,'JADE' if j%2==0 else 'BLUE')
            b.box((s*(w-.114),y-.136,.277),(.146,.035,.036),G)
            if full:b.ball((s*(w-.111),y-.138,.229),(.047,.012,.037),G,8)
        b.box((0,y-.118,.133),(2*w-.027,.038,.022),G)
        b.box((0,y-.084,.151),(.217,.754,.168),'RED',.008,rot(.126,'X'))
        b.box((0,y-.482,.113),(.194,.068,.146),'BLUE',.006)
        b.box((0,y-.527,.111),(.103,.038,.094),G,0,rot(pi/4,'Y'))
        block(b,(0,y-.298,.188),.286,.279,.149,'JADE')
        if full:
            for s in pair:
                b.tube([(s*.135,y-.115,.047),(s*(w-.211),y-.115,.053),(s*(w-.141),y-.115,.115)],.009,G,6)
        m.extend(b.move((0,0,z)))
    m.box((0,-.696,1.171),(1.641,.491,.158),'POLY',.008)
    if corner:
        extra=m.move(R=rot(-pi/4))
        m.extend(extra)
        m.extend([a.move(R=rot(-pi/2)) for a in m[:len(extra)]])
    return m
def hexi(width):
    m=Model()
    m.box((0,0,.34),(width,.464,.68),'HEXI',.012)
    for z,h,d,k in [(0,.046,.502,'JADE'),(.055,.024,.491,G),(.621,.026,.482,G),(.651,.054,.511,'JADE'),(.705,.075,.492,RED)]:
        m.box((0,0,z+h/2),(width,d,h),k,.008)
    for s in pair:
        for j in range(3):
            m.box((s*(width/2-.14-.056*j),-.249,.339),(.029,.049,.561),G if j!=1 else 'JADE',.004)
        x=s*(width/2-.566)
        circle(m,x,-.246,.352,.219,.017,G,24)
        rosette(m,(x,-.252,.35),.151,G,8,7)
    count=max(2,round(width/1.446))
    for j in range(1,count):
        m.extend(bracket(False,False).move((width*(j/count-.5),0,.769),s=(.743,.927,.973)))
    return m
def gate(simple=False):
    m=Model()
    for j in [-1,0,1]:
        x=.85*j
        m.box((x,.063,2.319),(.839,.071,4.627),'RED',.008)
        border(m,x,-.008,2.325,.846,4.65,.072,.129,'RED',.009)
        for z,h in [(.238,.271),(.994,1.061),(1.799,.262),(3.227,2.438)]:
            border(m,x,-.058,z,.716,h,.038,.063,'RED',.006)
            border(m,x,-.082,z,.636,h-.093,.017,.026,G,.003)
        m.box((x,.003,3.227),(.642,.067,2.362),'INK')
        # Diagonal muntins terminate cleanly at the rebated inner frame.
        for s in pair:
            for a in np.arange(-1.5,1.56,.208):
                l=max(-.306,-1.157-a)
                r=min(.306,1.157-a)
                if r-l<.034:continue
                m.bar((x+s*l,-.047+s*.009,3.227+l+a),(x+s*r,-.047+s*.009,3.227+r+a),.023,.026,'RED',0,(0,1,0))
        for a in np.arange(-.94,1.04,.416):
            m.box((x,-.074,3.227+a),(.084,.029,.084),G,.004,rot(pi/4,'Y'))
        if simple:continue
        m.extend(lung().fit((.435,.065,.859),True).move((x,-.036,.559)))
        for z in [.246,1.813]:
            for s in pair:cloud(m,(x+s*.119,-.081,z),.038,G,s)
        for s in pair:
            for z in [.329,1.576,2.112,4.351]:
                m.box((x+s*.331,-.101,z),(.164,.036,.096),G,.008)
                m.ball((x+s*.328,-.128,z),.026,'BR',8)
        circle(m,x+.239,-.133,2.239,.062,.012,G,18)
    return m.fit((2.55,.16,4.65))
def plaque():
    m=Model()
    m.box((0,-.066,1.175),(1.559,.129,2.325),'RED',.022)
    m.box((0,-.139,1.175),(1.38,.026,1.99),'PLAQUE')
    border(m,0,-.157,1.175,1.428,2.041,.026,.041,G)
    for s in pair:
        p=[(.727,.051),(.818,.065),(.949,.018),(.964,.185),(.812,.333),(.837,.623),(.924,.871),(.892,1.487),(.787,1.884),(.928,2.093),(.975,2.291),(.782,2.334),(.697,2.171)]
        m.poly([(s*x,z) for x,z in p],-.164,-.036,'RED')
        m.tube([(s*x,-.169,z) for x,z in p],.017,G,8)
        for z in [.202,2.154]:
            for a in [-1,1]:cloud(m,(s*.812,-.183,z),.038,G,a)
    for z in [.092,2.239]:
        m.tube([(x,-.157,z+.033*cos(x*9.6)) for x in np.linspace(-.923,.923,48)],.059,'RED',12)
        m.tube([(x,-.196,z+.033*cos(x*9.6)) for x in np.linspace(-.923,.923,48)],.018,G,8)
    return m
def architecture(L):
    for i,fn,n,axis in [(1,plinth,4,0),(2,railing,4,0),(3,post,4,2),(4,drain,6,1),(5,imperial,6,1),(6,steps,4,1),
        (7,lambda:wood_post(.82,7.36,RED),5,2),(8,lambda:wood_post(.9,12.64,RED),5,2),(9,golden_post,6,2),(10,bracket,4,2),(12,gate,5,0),(27,plaque,4,2)]:
        if L.want(i):
            more={7:dict(diameter_m=.82),8:dict(diameter_m=.9),9:dict(diameter_m=1),10:dict(tiers=3),27:dict(inscription='太和殿',front='-v',uv_direction='+u')}.get(i,{})
            L.export(i,fn(),n=n,axis=axis,pivot='back_lower' if i in (1,4,27) else 'base_center',**more)
    if L.want(10):L.export(10,bracket(True),'B',4,2,tiers=3,diagonal_deg=45)
    if L.want(11):
        for j,w in enumerate(spans):L.export(11,hexi(w),chr(65+j),5,0,span_m=w)
