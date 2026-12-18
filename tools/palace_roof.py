"""Four-sided swept roof shells, parallel rolled tile courses and carved ridge processions."""
from palace_carving import *
T='TILE'
# outer half spans, inner half spans, eave and centre heights above the upper terrace
profiles=[(34.5,21,26.435,13.075,8.1,10.543),(30.5,17,14,.002,12.7,23.374)]
animals=['骑凤仙人','龙','凤','狮','天马','海马','狻猊','押鱼','獬豸','斗牛','行什']
def rise(t):return .35*t+.65*t*t
def corner(t):return .75*(1-t)**2
def lift(u,t):
    a=np.clip((np.abs(u)-.8)*5,0,1)
    return a*a*(3-2*a)*corner(t)
def patch(higher,end,j):
    X,Y,x,y,lo,hi=profiles[higher]
    W,w,D=(Y,y,X-x) if end else (X,x,Y-y)
    count=12 if higher and not end else 8
    rows=round(2*W/.22)
    a0,a1=round(rows*j/count),round(rows*(j+1)/count)
    pitch=2*W/rows
    left,right=a0*pitch-W,a1*pitch-W
    centre=(left+right)/2
    m=Model()
    def top(u,t):return (hi-lo)*rise(t)+lift(u,t)
    # Each pan follows its own truncated slope line. The wedge at the hip is
    # clipped against the neighbouring slope. Centre strips run to the ridge.
    def length(x0):return min(1,(W-abs(x0))/(W-w))
    def z(x0,t):return top(x0/(W-(W-w)*t),t)
    # Transverse closed sections tile the trapezoid without overlapping shells.
    xx=np.linspace(left,right,2*(a1-a0)+1)
    xx=np.unique(np.r_[xx,[i for i in [-w,w] if left+.0001<i<right-.0001]])
    tmax=np.maximum(.00045,np.minimum(1,(W-abs(xx))/(W-w)))
    tt=np.linspace(0,1,34 if higher else 19)[:,None]*tmax[None,:]
    surface_pts=np.stack([tt*0+xx-centre,D*tt,z(xx,tt)],2)
    m.extend(surface(surface_pts,surface_pts-[0,0,.129],T))
    # Raised cylindrical pan covers, separate overlap rolls, circular eave
    # medallions, pendant drip tongues and painted rafter tails below the lip.
    for index in range(a0,a1):
        xx=(index+.5)*pitch-W
        u=xx-centre
        stop=length(xx)
        h=float(z(xx,0))
        num=max(2,round(D*stop/.30))
        ts=np.linspace(0,stop,num+1)
        rad=.084
        rings=[]
        ang=np.arange(10)*tau/10
        for b,t in enumerate(ts):
            r=rad if b else .092
            for q,rv in ([(t-.043/D,.078),(t,.093)] if b and num>2 else [(t,r)]):
                rings.append(np.stack([u+rv*np.cos(ang),ang*0+q*D,float(z(xx,q))+.019+rv*np.sin(ang)],1))
        m.rings(rings,T,True)
        m.turn((u,0,h+.012),[(-.044,.081),(.066,.086),(.081,.107),(.127,.107),(.139,.091),(.145,.071)],T,14,rot(pi/2,'X'))
        circle(m,u,-.15,h+.012,.062,.008,T,12)
        m.cyl((u,-.126,h+.012),(u,-.159,h+.012),.026,T,8)
        dx=u+pitch/2
        m.poly([(dx-.097,h-.047),(dx+.097,h-.047),(dx+.076,h-.129),(dx,h-.191),(dx-.074,h-.118)],-.115,-.015,T)
        m.box((u,.37,h-.205),(.138,1.011,.163),'RED',.005)
        m.box((u,-.141,h-.203),(.135,.033,.141),'JADE',.006)
        m.box((u,-.161,h-.203),(.076,.016,.076),'GOLD',0,rot(pi/4,'Y'))
    m.tube([(p-centre,.001,z(p,0)-.112) for p in np.linspace(left,right,21)],.056,'RED',10)
    return m,centre,a1-a0
def diag_params(h):
    X,Y,x,y,lo,hi=profiles[h]
    D=hypot(X-x,Y-y)
    def Z(s):
        t=s/D
        return rise(t)*(hi-lo)+corner(t)
    return D,Z
def diagonal(h):
    D,Z=diag_params(h)
    m=Model()
    for x in [-.206,.206]:
        m.tube([(d,x,Z(d)+.043) for d in np.linspace(0,D,63)],.136,T,12)
    for z,w,th in [(.079,.458,.21),(.279,.367,.184),(.417,.492,.076)]:
        m.rings([[(d,s*w/2,Z(d)+z+k*th) for s,k in [(-1,0),(1,0),(1,1),(-1,1)]] for d in np.linspace(0,D,62)],T)
    m.tube([(d,0,Z(d)+.517) for d in np.linspace(5.608,D,41)],.162,T,14)
    for d in np.arange(5.762,D,.374):
        m.torus((d,0,Z(d)+.517),.159,.023,T,16,6,rot(pi/2-atan2(Z(d+.01)-Z(d),.01),'Y'))
    return m
def crest():
    m=Model()
    w=28/6
    for z,d,h in [(0,.82,.147),(.147,.67,.119),(.266,.55,.391),(.657,.712,.102),(.759,.671,.118)]:
        m.box((0,0,z+h/2),(w,d,h),T,.008)
    for i in range(10):
        x=(i-4.5)*w/10
        for s in pair:
            circle(m,x,s*.289,.451,.164,.024,T,16)
            m.ball((x,s*.296,.451),(.106,.041,.106),T,10)
        m.box((x,0,.847),(.174,.793,.059),T,.006)
    return m
def chiwen():
    m=Model()
    # The open mouth faces inward along +X. The tail scroll and sword rise above the back.
    m.poly([(-.951,.102),(.914,.102),(.927,.674),(.391,.826),(.774,1.087),(.699,1.532),(.051,1.794),(-.498,2.581),(-.883,3.264),(-1.154,3.376),(-1.056,2.537),(-.989,1.955),(-1.315,1.342)],-.149,.149,T)
    m.extend(face(T).move((.443,0,1.133),rot(pi/2),.706))
    for s in pair:
        for j in range(11):
            z=.563+.167*j
            x=-.874+.084*cos(j*.73)
            m.tube(spline([(x-.224,s*.169,z-.236),(x+.257,s*.215,z-.088),(x+.539,s*.169,z+.251),(x+.627,s*.141,z+.516)],4),.044,T,8)
        for j in range(6):
            a=np.linspace(0,2.9*pi,43)
            m.tube([(-.787+j*.186+.112*(1-t/11)*sin(t),s*.264,.666+.189*j+.121*(1-t/11)*cos(t)) for t in a],.034,T,7)
    m.tube([(-1.19,0,1.584),(-1.387,0,2.139),(-1.254,0,2.893),(-1.133,0,3.354),(-.991,0,3.107)],.127,T,16)
    m.cyl((-.281,0,1.774),(-.522,0,2.981),.061,T,12)
    m.cyl((-.824,0,2.489),(-.103,0,2.657),.091,T,12)
    m.ball((-.523,0,2.976),.126,T,12)
    return m.fit((2.68,.32,3.4))
def beast(i):
    m=Model()
    bird=i in (0,2)
    equine=i in (4,5)
    upright=i==10
    m.box((0,0,.032),(.33,.245,.064),T,.013)
    if upright:
        m.turn(O,[(.156,.07),(.244,.085),(.39,.101),(.454,.117),(.514,.059)],T,14)
        m.ball((-.022,0,.54),(.087,.079,.091),T,14)
        m.ball((-.091,0,.528),(.056,.05,.041),T,10)
        for s in pair:
            m.cyl((s*.04,0,.214),(s*.109,0,.058),.034,T,9)
            m.tube([(.02,s*.084,.413),(-.108,s*.113,.376),(-.129,s*.066,.481)],.026,T,8)
            for j in range(4):
                m.tube([(.046,0,.313),(.113,.09*s,.392+j*.016),(.207,s*.129,.427+j*.036)],[.042,.026,.005],T,7)
        m.cyl((-.161,.034,.217),(-.127,.034,.574),.011,T,7)
        return m
    m.ball((.016,0,.241),(.164,.089,.103 if equine else .129),T,16)
    for s in pair:
        m.tube([(.079,s*.051,.249),(.12,s*.06,.14),(.086,s*.069,.073),(.019,s*.068,.068)],[.057,.047,.027,.023],T,8)
        m.tube([(-.064,s*.049,.273),(-.103,s*.063,.186),(-.128,s*.064,.079),(-.159,s*.064,.068)],[.043,.031,.024,.023],T,8)
        if bird or i in (4,7):
            for j in range(4):m.tube([(-.078,s*.064,.268),(.053,s*.093,.222+.028*j),(.177,s*.077,.292+.038*j)],[.035,.032,.006],T,7)
    length=.443 if equine or bird else (.345 if i==7 else .424)
    m.tube([(-.062,0,.26),(-.12,0,.327),(-.147,0,length)],[.096,.081,.044 if bird else .069],T,12)
    m.ball((-.147,0,length),(.067 if bird else .091,.069 if bird else .094,.077 if bird else .092),T,14)
    m.cyl((-.151,0,length),(-.281,0,length-.043),.063,T,12,.007 if bird else .047)
    for s in pair:
        m.ball((-.184,.074*s,length+.016),.021,T,8)
        if i in (1,4,5,8):m.cyl((-.126,s*.044,length+.054),(-.103,s*.067,length+.142),.038,T,9,.006)
    if not equine and not bird:
        for j in range(6):
            m.ball((-.082,.082*cos(j*1.15),.336+.126*sin(j*1.15)),.053,T,9)
    if i in (1,6,8,9):
        for s in ([0] if i==8 else pair):m.tube([(-.191,.046*s,.461),(-.142,.087*s,.54),(-.015,.089*s,.611)],[.028,.018,.005],T,7)
    if i in [3,6]:
        for j in range(14):
            a=j*tau/14
            m.ball((-.096+.122*sin(a),.055*cos(a),.393+.121*cos(a)),(.047,.073,.053),T,10)
        for j in range(5):
            m.tube([(-.04,.058,.333+j*.014),(.069,.095,.344+j*.012),(.13,.07,.425+j*.015)],.011,T,6)
    if i==1:
        m.extend(face(T,False).move((-.152,0,.44),rot(-pi/2),.117))
        for j in range(8):m.cyl((-.091+.034*j,0,.326),(-.033+.034*j,0,.417),.026,T,6,.004)
    if i==2:
        for j in range(4):
            m.tube([(-.186,0,.466),(-.107,0,.528),(.031,0,.548+.052*j)],[.014,.019,.005],T,7)
        for j in range(6):
            m.tube([(.021,.062,.212),(.223,.084,.303),(.335,.051,.481+j*.052),(.249,.026,.514+.05*j)],[.026,.018,.021,.006],T,6)
    if i==7:
        for j in range(9):
            m.cyl((.087,0,.221),(.297,0,.282+j*.031),.034,T,6,.013)
        for j in range(7):m.ball((-.026+.026*j,.087,.288),(.03,.012,.057),T,8)
    if i==9:
        for s in pair:m.tube([(-.123,.043*s,.462),(-.161,.168*s,.497),(-.207,.193*s,.571),(-.233,.137*s,.599)],[.052,.031,.019,.003],T,9)
    if equine:
        for j in range(6):
            m.tube([(-.132,0,.474-j*.026),(-.051,.045,.481-j*.026),(.023,.038,.469-j*.026)],[.032,.027,.009],T,8)
        for s in pair:m.box((-.021,s*.091,.277),(.146,.023,.119),T,.007)
    if i==5:
        for j in range(3):m.tube([(.136,0,.287),(.252,.023*j,.244),(.28,.031*j,.149),(.256,.04*j,.058)],[.035,.027,.021,.008],T,7)
    if i==0:
        m.turn((.045,0,.313),[(0,.103),(.037,.094),(.187,.061),(.235,.049)],T,12)
        m.ball((.034,0,.584),.061,T,12)
        m.cyl((.038,0,.629),(.044,0,.688),.044,T,10,.027)
        m.tube([(.048,0,.506),(-.021,-.086,.458),(-.123,-.039,.439)],.026,T,9)
    for j in range(4 if bird else 1):
        m.tube([(.11,.018*j,.208),(.212,.013*j,.234),(.236,.009*j,.364+.039*j),(.177 if not bird else .302,0,.456+.046*j)],[.042,.026,.024,.004],T,9)
    return m
def procession(h):
    m=Model()
    D,Z=diag_params(h)
    positions=[]
    for j in range(11):
        d=.219+.493*j
        c=(d,0,Z(d)+.492)
        positions.append(c)
        m.extend(beast(j).fit((.419,.32,.713 if j==0 else .532+.067*sin(j*1.31))).move(c))
    m.extend(face(T).move((5.977,0,Z(5.977)+.837),rot(-pi/2),.388))
    m.tube([(6.173,0,Z(6.173)+.672),(6.413,0,Z(6.413)+1.107),(6.297,0,Z(6.297)+1.416)],[.219,.113,.022],T,10)
    return m,positions
def roof(L,placing=False):
    for h in range(2):
        X,Y,x,y,lo,hi=profiles[h]
        i=13+h
        for end in range(2):
            count=12 if h and not end else 8
            for j in range(count):
                v='A' if (not end and not j) else ('E' if end else 'F')+f'{j:02d}'
                if not placing and L.want(i):
                    m,c,rows=patch(h,end,j)
                    L.export(i,m,v,4,0,'eave_midpoint',centre_m=c,rolled_courses=rows,side='end' if end else 'long',sector=j)
                if placing:
                    c=L.reference(i,v)['centre_m']
                    for a in [end*pi/2,end*pi/2+pi]:
                        L.put(i,rot(a)@vec((c,-(X if end else Y),8.13+lo)),a,v)
        if not placing:
            if L.want(15):L.export(15,diagonal(h),'C' if h else 'B',5,0,'hip_foot')
            if L.want(17):
                m,positions=procession(h)
                L.export(17,m,'B' if h else 'A',5,0,'hip_foot',order=animals,stations=positions,terminal='垂兽',fractions=[.162,.328,.486,.814])
        else:
            for s in pair:
                for t in pair:
                    a=atan2(-t*(Y-y),-s*(X-x))
                    p=(s*X,t*Y,8.13+lo)
                    L.put(15,p,a,'C' if h else 'B')
                    L.put(17,p,a,'B' if h else 'A')
    if not placing:
        if L.want(15):L.export(15,crest(),axis=0)
        if L.want(16):L.export(16,chiwen(),n=5,axis=2)
    else:
        for j in range(6):L.put(15,((j-2.5)*28/6,0,8.13+23.373))
        for s in pair:L.put(16,(14*s,0,8.13+23.52),pi if s>0 else 0)
