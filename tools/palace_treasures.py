"""Terrace vessels, crane, tortoise, gilt seat, seven-leaf screen and coffer."""
from palace_carving import *
P,B,V,G='PAT','BR','VERDIGRIS','GOLD'
def crane():
    m=Model()
    # Long shanks, slightly raised hocks and splayed toes. Bird faces -X.
    for s in pair:
        x,y=.084+.064*s,.081*s
        m.tube([(x,y,.043),(x-.022,y,.288),(x+.012,y,.464),(x+.024,y,.49),(.074,.067*s,.747),(-.04,.051*s,.871)],[.027,.018,.02,.026,.046,.078],V,14)
        for z in [.094,.112,.42,.444,.483,.512]:m.torus((x+.009*(1 if z>.3 else -1),y,z),.022,.004,B,13,6)
        for j in [-1,0,1,2]:
            p=vec((x,y,.053))
            q=vec((-.179 if j!=2 else .095,j*.063 if j!=2 else 0,-.038))
            m.tube([p,p+q*.446-[0,0,.017],p+q,p+q*1.15-[0,0,.009]],[.019,.016,.011,.003],V,8)
    m.turn((0,0,0),[(.684,.085,.068,.066,0),(.724,.178,.101,.036,0),(.786,.291,.139,.036,0),(.832,.367,.156,.045,0),(.913,.362,.182,.006,0),(1.01,.268,.152,-.101,0),(1.078,.186,.113,-.196,0),(1.12,.074,.063,-.278,0)],V,40)
    path=spline([(-.286,0,1.019),(-.345,0,1.132),(-.319,0,1.343),(-.313,0,1.56),(-.355,0,1.678),(-.452,0,1.742)],8)
    m.tube(path,np.interp(np.linspace(0,1,len(path)),[0,.22,.52,.813,1],[.082,.051,.041,.047,.06]),V,18)
    m.ball((-.467,0,1.749),(.106,.061,.063),V,24,rot(.141,'Y'))
    m.ball((-.469,0,1.804),(.056,.036,.014),B,14)
    for s in pair:
        m.ball((-.49,.052*s,1.751),(.019,.014,.019),B,12)
        m.ball((-.494,.062*s,1.751),.009,'INK',10)
        for j in range(4):
            for i in range(11-j):
                x=-.24+.049*i+.049*j
                z=1.018-.037*j-.258*(x+.157)-.663*(x+.048)**2
                y=s*(.178-.343*(x+.015)**2-.012*abs(j-1))
                m.ball((x,y,z),(.105+.017*j,.027,.043),V if (i+j)%4 else P,12,rot(.347+.048*j,'Y'))
                m.tube([(x+t,y+s*.025,z-.42*t) for t in [-.065,-.01,.061]],.004,B if i%3==0 else V,6)
        for j in range(10):
            y=s*(.144-.011*j)
            m.tube(spline([(.013,y,.956-j*.011),(.217,y,.861-j*.012),(.392,y*.727,.746-j*.006),(.487+j*.006,y*.684,.571-.021*j)],4),np.linspace(.038,.005,13),V,8)
    for j in pair:m.cyl((-.53,0,1.761+.013*j),(-.862,0,1.856+.002*j),.024,B if j>0 else V,12,.003)
    return m.fit((1.12,.46,1.85))
def tortoise():
    m=Model()
    # Tessellate the carapace as offset hexagonal scutes on an ellipsoidal dome.
    m.turn(O,[(.161,.371,.287),(.202,.544,.424),(.25,.583,.467),(.325,.56,.456),(.455,.472,.396),(.584,.311,.258),(.639,.122,.085)],V,56)
    def cap(x,y):return .264+.411*sqrt(max(.002,1-(x/.603)**2-(y/.483)**2))
    for j in range(-3,4):
        for i in range(-3,4):
            x=.177*(i+.5*(j%2))
            y=j*.142
            if (x/.581)**2+(y/.464)**2>1:continue
            rings=[]
            for r,z in [(1,-.069),(1,0),(.909,.015),(.602,.026),(.263,.032)]:
                ring=[]
                for a in np.arange(6)*tau/6+pi/6:
                    X=x+.099*r*cos(a)
                    Y=y+.091*r*sin(a)
                    l=max(1,hypot(X/.591,Y/.475))
                    X/=l
                    Y/=l
                    ring.append((X,Y,cap(X,Y)+z))
                rings.append(ring)
            m.rings(rings,V)
            for u in [1,2]:
                m.tube(rings[u]+[rings[u][0]],.0055,B if u==1 else P,6)
    for j in range(36):
        a=j*tau/36
        m.ball((.543*cos(a),.437*sin(a),.264),(.066,.064,.073),V,10,rot(a))
    for s in pair:
        for t in pair:
            x,y=s*.371,t*.319
            m.tube([(x*.741,y*.869,.283),(x,y,.198),(x+s*.043,y,.093),(x+s*.108,y,.073)],[.144,.13,.093,.082],V,16)
            for j in range(5):
                m.ball((x+s*.151,y+.036*(j-2),.061),(.085,.027,.039),V,12,rot((j-2)*.249*s))
                m.ball((x+s*.221,y+.043*(j-2),.044),(.037,.012,.016),B,10)
            for a in range(7):m.ball((x+s*.09,y+.085*sin(a),.146+.054*cos(a)),(.039,.039,.041),P,9)
    m.tube(spline([(-.378,0,.244),(-.561,0,.269),(-.634,0,.492),(-.643,0,.681)],5),np.linspace(.161,.087,16),V,18)
    m.extend(face(V).move((-.658,0,.699),rot(-pi/2),.138))
    m.tube(spline([(.419,0,.199),(.649,0,.151),(.734,.08,.136),(.687,.153,.179),(.606,.137,.183)],5),np.linspace(.066,.014,21),V,10)
    return m.fit((1.55,.98,.83))
def censer():
    m=Model()
    m.turn(O,[(.413,.211),(.468,.328),(.571,.437),(.739,.502),(.841,.499),(.929,.423),(.979,.461),(1.014,.545),(1.065,.546),(1.09,.456)],V,52)
    m.turn(O,[(1.092,.468),(1.139,.481),(1.193,.397),(1.211,.346),(1.335,.253),(1.437,.111),(1.457,.058),(1.487,.105),(1.516,.109),(1.554,.071)],V,44)
    for z,r in [(.481,.331),(.589,.446),(.88,.487),(.938,.443),(1.037,.542),(1.124,.474),(1.221,.343),(1.421,.132)]:
        m.torus((0,0,z),r,.017,B,36,7)
    for j in range(18):
        a=tau*j/18
        m.tube([polar(r,a,z) for r,z in [(.344,1.208),(.302,1.29),(.213,1.382),(.103,1.429)]],.017,B,7)
        p=polar(.488,a,.729)
        g=Model()
        fret(g,O,.142,.203,V)
        m.extend(g.move(p,rot(a)))
    for j in range(3):
        a=tau*j/3
        m.tube([polar(r,a,z) for r,z in [(.304,.564),(.353,.42),(.349,.311),(.376,.089),(.448,.045)]],[.126,.095,.07,.066,.051],V,12)
        m.extend(face(V,False).move(polar(.382,a,.455),rot(a),.114))
    for s in pair:
        m.tube(spline([(s*.414,0,.894),(s*.523,0,1.034),(s*.553,0,1.348),(s*.447,0,1.325),(s*.433,0,1.136)],4),.041,V,10)
    m.ball((0,0,1.619),.114,B,16)
    m.turn((0,0,1.66),[(0,.082),(.048,.071),(.09,.022)],V,14)
    return m.fit((1.18,1.18,1.75))
def throne():
    m=Model()
    for z,w,d,h,k in [(0,1.62,.995,.067,G),(.067,1.536,.91,.071,'RED'),(.138,1.62,.995,.072,G),(.21,1.486,.746,.143,'OAK'),(.352,1.554,.77,.063,G),(.415,1.585,.79,.075,G),(.491,1.257,.653,.045,'BROCADE')]:
        m.box((0,0,z+h*.5),(w,d,h),k,.013)
    for j in range(11):rosette(m,((j-5)*.131,-.382,.286),.061,G,8)
    for s in pair:
        for x in [.537,.726]:
            for y in [-.307,.307]:
                m.turn((x*s,y,0),[(.16,.052),(.24,.062),(.29,.043),(.347,.056),(.43,.049)],G,14)
    # Seven carved segments across the back and three on each recurved arm.
    dragon=lung(G,False)
    for j in range(7):
        x=(j-3)*.216
        h=1.092-.076*abs(j-3)
        m.box((x,.354,.488+h/2),(.216,.076,h),'RED',.012)
        m.box((x,.302,.488+h/2),(.179,.033,h-.062),'DRAGON')
        border(m,x,.281,.488+h/2,.213,h,.019,.044,G)
        m.extend(dragon.fit((.19,.094,h-.034),True).move((x,.279,.51)))
        m.extend(face(G,False).move((x,.292,.449+h),rot(.098*(j-3)),.106))
        m.ball((x,.351,.56+h),(.096,.059,.054),G,10)
    for s in pair:
        for j in range(3):
            y=-.251+.242*j
            h=.345+j*.126
            m.extend(dragon.fit((.21,.084,h),True).move((s*.673,y,.485),rot(-s*pi/2)))
            m.turn((s*.683,y,.484),[(0,.038),(h*.21,.032),(h*.8,.025),(h,.055)],G,14)
        path=spline([(s*.672,.353,1.168),(s*.714,.162,1.04),(s*.704,-.193,.919),(s*.711,-.332,.861)],6)
        m.tube(path,.061,G,12)
        m.extend(face(G).move((s*.702,-.333,.874),rot(.191*s),.138))
    m.extend(face(G).move((0,.28,1.577),I,.166))
    # The footrest is a separate closed assembly with one accounting root.
    for z,w,d,h,k in [(0,.699,.419,.065,G),(.065,.62,.38,.151,'RED'),(.216,.705,.42,.084,G)]:
        m.box((0,-.763,z+h*.5),(w,d,h),k,.013)
    for j in range(5):rosette(m,((j-2)*.118,-.956,.141),.052,G,8)
    m=m.fit((1.62,1.4705,1.725))
    return m.move((0,-.23775,0))
def screen():
    m=Model()
    dragon=lung(G,True)
    for i in range(-3,4):
        g=Model()
        h=3.251-.262*abs(i)
        g.box((0,0,h*.5),(.767,.128,h),'RED',.016)
        g.box((0,-.079,h*.5),(.674,.049,h-.163),'DRAGON',.008)
        for j in range(3):border(g,0,-.109-j*.018,h*.5,.769-.064*j,h-.078-.08*j,.032,.059,G,.008)
        g.extend(dragon.fit((.526,.18,h-1.021),True).move((0,-.094,.613),s=[(-1)**i,1,1]))
        rosette(g,(0,-.135,.371),.191,G,13)
        for s in pair:
            cloud(g,(s*.151,-.141,h-.298),.047,G,s)
            g.turn((.375*s,0,0),[(0,.054),(.107,.054),(.169,.036),(h-.15,.037),(h,.057),(h+.142,.033)],G,12)
            g.ball((s*.375,0,h+.151),.054,G,10)
        g.extend(face(G,False).move((0,-.105,h+.027),I,.204))
        for j in range(3):g.box((0,0,.054+.089*j),(.795,.283-.034*j,.093),G,.01)
        m.extend(g.move((i*.793,-.024*i*i,0),rot(-i*.066)))
    return m.fit((5.6,.55,3.55))
def coffer():
    m=Model()
    for j in range(7):
        r=2.896-j*.241
        z=j*.247+.54
        def octagon(t,d,h,k):
            # A ring has a through aperture. Connect the last radial section back
            # to the first instead of spanning the opening with a pair of caps.
            vertices=[polar(radius,a,z+t+dz) for a in np.arange(8)*pi/4+pi/8
                      for radius,dz in [(r,0),(r,h),(r-d,h),(r-d,0)]]
            m.add(vertices,chain(4,9,False)%32,k)
        octagon(0,.316,.245,'POLY' if j%2==0 else 'DRAGON')
        octagon(-.021,.047,.069,G)
        for i in range(8):
            a=i*pi/4
            p=polar(r*.925-.193,a,z-.027)
            m.box(p,(r*.686,.094,.064),'JADE' if j%2 else 'BLUE',.006,rot(a))
            for t in range(-3,4):
                q=p+rot(a)@vec((r*.093*t,0,-.041))
                m.box(q,(.062,.062,.043),G,.006,rot(a+pi/4))
        for i in range(8):
            a=i*pi/4
            for q in [-.26,0,.26]:
                p=polar(r*.909-.101,a,z-.069)+rot(a)@vec([r*q,0,0])
                m.box(p,(.117,.221,.094),'RED',.009,rot(a))
                m.ball(p-[0,0,.095],(.061,.061,.054),G,9)
    m.turn(O,[(2.115,1.536),(2.281,1.496)],'DRAGON',48)
    t=np.linspace(0,5.12*pi,128)
    path=np.array([polar(1.269-.067*a,a,1.569-.025*a) for a in t])
    m.tube(path,np.linspace(.057,.156,len(t)),G,14)
    for i,a in enumerate(t[::2]):
        p=path[i*2]
        m.tube([p+rot(a)@vec((0,r,z)) for r,z in [(-.127,0),(-.072,-.11),(0,-.136),(.087,-.111),(.122,-.018)]],.017,'BR',7)
    m.extend(face(G).move((0,.18,1.371),rot(pi/2,'X'),.467))
    m.cyl((0,0,.294),(0,0,1.033),.035,G,12)
    for z in [.43,.55,.726]:m.ball((0,0,z),.074,G,12)
    m.ball((0,0,.241),.239,'MA',32)
    return m.fit((5.8,5.8,2.4)).move((0,0,-2.4))
def sundial(scale=False):
    m=Model()
    m.turn(O,[(0,.594),(.118,.598),(.167,.466),(.289,.388),(.353,.282),(.739,.261),(.776,.386),(.887,.443)],'HM',8,phase=pi/8,smooth=False)
    if not scale:
        g=Model()
        g.turn(O,[(-.057,.59),(.062,.59),(.088,.562)],'HM',52)
        g.torus((0,0,.093),.436,.009,B,56,6)
        for j in range(48):
            a=tau*j/48
            g.cyl(polar(.423 if j%4==0 else .49,a,.088),polar(.548,a,.088),.009,V,6)
        g.cyl((0,0,-.28),(0,0,.572),.017,V,12)
        m.extend(g.move((0,0,1.235),rot(.753,'X')))
    else:
        for x,y,r,h in [(0,0,.353,.61),(.411,0,.117,.446),(-.403,0,.111,.211),(0,-.385,.092,.163),(0,.395,.125,.383)]:
            m.turn((x,y,.888),[(0,r),(.071,r*1.073),(.096,r),(h-.042,r),(h,r*1.066),(h+.011,r*.889),(.064,r*.889)],V,32)
            m.torus((x,y,.885+h),r,.017,B,32,7)
    return m.fit((1.2,1.2,1.6))
def votive(j):
    m=Model()
    if not j:
        m.turn(O,[(0,.192),(.044,.201),(.084,.143),(.152,.086),(.171,.073),(.265,.046),(.292,.173),(.342,.18)],'OAK',16)
        m.turn(O,[(.34,.171),(.721,.186)],'GLOW',8,phase=pi/8,smooth=False)
        for a in np.arange(8)*pi/4+pi/8:m.cyl(polar(.172,a,.339),polar(.187,a,.73),.012,'OAK',8)
        m.turn(O,[(.721,.208),(.759,.192),(.814,.086),(.833,.04),(.88,.014)],B,8,phase=pi/8,smooth=False)
        return m
    p=[(0,.135),(.046,.148),(.073,.108),(.145,.119),(.211,.182),(.311,.222),(.449,.214),(.513,.138),(.542,.083),(.689,.083),(.721,.134),(.75,.149)]
    if j==2:p=[(z,r*(.761+.261*sin(z*12))) for z,r in p]
    m.turn(O,p+[(z,r-.018) for z,r in reversed(p[2:])],'CE',44)
    for z,r in p[3::2]:m.torus((0,0,z),r,.008,B,36,6)
    return m.fit((.48,.48,.75))
def treasures(L):
    for i,func,n,axis,kw in [(18,crane,5,2,dict(fractions=[.232,.419,.559,.812])),(19,tortoise,5,0,{}),(20,censer,3,2,dict(fractions=[.272,.61])),
        (21,throne,6,0,dict(armrest_dragons=13,footrest_m=[.705,.42,.30])),(22,screen,7,0,dict(leaves=7)),(23,coffer,6,0,dict(pivot='suspension',sides=8)),
        (24,sundial,6,2,dict(object_name='日晷')),(25,lambda:votive(0),4,2,{}),(26,lambda:votive(1),4,2,{})]:
        if L.want(i):L.export(i,func(),n=n,axis=axis,**kw)
    if L.want(24):L.export(24,sundial(True),'B',6,0,object_name='嘉量')
    if L.want(26):L.export(26,votive(2),'B',4,2)
