"""Executive Residence, ceremonial rooms and a separate oval set."""
from white_rooms import *
def frontage(L):
    L.scene='Residence'
    L.slab('SouthLawn',(0,-23,0),192,84,'LAWN')
    L.slab('NorthLawn',(0,48,2.95),192,70,'LAWN',3.02)
    house=Model()
    def box(p,s,k=W,b=.009):house.box(p,s,k,b)
    box((0,0,1.94),(51.21,26.06,3.88))
    for z,h,t in [(3.63,.193,.159),(3.823,.09,.239),(9.762,.112,.113),(14.36,.182,.134),(14.542,.334,.269),(14.876,.161,.348),(15.037,.62,.165),(15.657,.147,.266),(15.804,.263,.389),(16.067,.207,.554),(16.274,.818,.264),(17.092,.118,.435)]:
        box((0,0,z+h/2),(51.21+2*t,26.06+2*t,h))
    box((0,0,10.61),(49.8,24.68,13.2),'DARK')
    box((0,0,13.495),(51.21,26.06,7.03))
    for s in pair:
        box((s*25.329,0,6.941),(.552,26.06,6.11))
        for j in range(7):
            y=(j-3)*3.523
            b=Model()
            for z in [4.54,10.54]:
                surround(b,2.55,1.42,z,'plain' if z>8 else ('bow' if j%2 else 'peak'))
                b.box((0,-.017,z+1.267),(1.452,.042,2.58),'GLAZE')
                b.extend(window().move((0,-.083,z)))
            house.extend(b.move((s*25.605,y,0),rot(s*pi/2)))
        for j in range(10):
            house.extend(parapet().move((s*25.54,(j-4.5)*2.6,17.21),rot(pi/2),(.8125,1,1)))
    for s in pair:
        for j in range(155):box(((j-77)*.33,s*13.36,15.76),(.167,.266,.207))
        for j in range(36):box((0,s*13.037,.123+j*.095),(51.18,.027,.018),'MA',0)
    # South portico. The jambs at the rear are kept behind the arc and window openings.
    cy=-14.235
    for a in [-67,-37,-12,12,37,67]:
        t=radians(a)
        L.put(1,polar(8.56,t,3.9,cy),t)
    for j in range(6):
        a=(j-2.5)*pi/6
        L.put(2,polar(8.56,a,14.55,cy),a)
    for j in range(9):
        a=(j-4)*pi/9
        L.put(8,polar(8.92,a,17.21,cy),a,'B')
    L.put(3,(0,cy-8.05,8.8))
    for s,v in [(1,'A'),(-1,'B')]:
        L.put(4,vec(L.reference(4,v)['offset_m'])+[0,cy,0],v=v)
    for z,h,r,k in [(0,3.58,8.993,W),(3.58,.19,9.16,'MA'),(3.77,.13,9.295,W),(9.96,4.59,5.77,W),(14.55,1.2,8.448,W),(15.75,.18,9.25,'MA'),(15.93,.159,9.295,W),(16.089,.937,9.026,W),(17.026,.184,9.157,W)]:
        arc(house,r/2+.012,r-.024,-pi/2,pi/2,z,h,k,104,cy)
        box((0,cy+.673,z+h*.5),(2*r,1.354,h),k)
    arc(house,10.295,2.25,-.17,.17,0,3.9,W,16,cy)
    # Rusticated landing and a recessed arched grille below the stair junction.
    g=Model()
    arched(g,0,-.083,2.13,.074,3.129,'INK',.153)
    g.tube([(1.148*cos(a),-.112,2.089+1.148*sin(a)) for a in np.linspace(0,pi,45)],.099,'MA',12)
    for s in pair:
        g.box((s*1.148,-.108,1.046),(.2,.213,2.092),W,.008)
        for j in range(8):g.box((s*1.563,-.042,.219+.435*j),(.543,.115,.416),W,.009)
    for j in range(-6,7):
        x=j*.154
        g.cyl((x,-.117,.081),(x,-.117,2.061+sqrt(1.073**2-x*x)),.019,'IR',8)
    for z in [.221,1.146,2.046]:g.box((0,-.119,z),(2.108,.035,.046),'IR')
    house.extend(g.move((0,cy-11.422,0)))
    arc(house,10.321,2.348,-.171,.171,3.707,.181,'MA',16,cy)
    for a in np.linspace(-1.55,1.55,81):box(polar(9.148,a,15.695,cy),(.159,.179,.202))
    for s in pair:
        box((s*7.442,-13.67,6.949),(3.276,1.55,6.098))
        box((s*7.442,-13.64,12.254),(3.276,1.53,4.59))
        box((s*5.634,-13.576,6.945),(.363,1.382,6.09))
        for j in range(5):L.put(8,(s*(9.1+(j+.5)*3.301),-13.033,17.21),s=(3.301/3.2,1,1))
    for j in range(-1,2):
        a=j*.687
        p=polar(9.003,a,.162,cy)
        b=Model()
        arched(b,0,-.04,1.943,0,3.02,'GLAZE',.14)
        border(b,0,-.083,1.03,1.984,2.091,.08,.091,'PA')
        for x in [-.455,0,.455]:b.box((x,-.063,1.02),(.049,.062,2.04),'PA')
        house.extend(b.move(p,rot(a)))
        L.put(11,p+polar(.092,a,1.957),a)
    # North portico, central fanlight and two return columns per side.
    for x in [-7.65,-2.55,2.55,7.65]:L.put(5,(x,21.82,3.9),pi)
    for s in pair:
        for y in (15.99,18.88):L.put(6,(7.65*s,y,3.9),s*pi/2)
    L.put(7,(0,20.8,15.79),pi)
    for z,h,w,d in [(2.95,.95,18.42,9.59),(14.55,.165,17.12,9.21),(14.715,.274,16.871,9.039),(14.989,.109,17.176,9.423),(15.098,.516,17.505,9.475),(15.614,.19,18.21,9.699)]:
        box((0,13.03+d/2,z+h*.5),(w,d,h))
    for j in range(6):
        h=.95*(6-j)/6
        box((0,22.802+j*.423,2.95+h/2),(17.96,.427,h),'MA')
        box((0,22.802+j*.423,2.95+h+.009),(3.961,.422,.018),'RUG',.004)
        box((0,23.017+j*.423,2.95+h-.071),(3.961,.022,.163),'RUG',.003)
    box((0,17.772,3.918),(3.961,9.49,.025),'RUG')
    for j in range(13):L.put(8,((j-6)*3.94,13.08,17.21),pi,s=(3.94/3.2,1,1))
    for s in pair:
        for j in range(4):
            box((s*(25.64-.079*j),13.048,9.216),(.087,.252,10.669))
    def install(p,a,v,scale,upper=False):
        L.put(9,p,a,v,(scale,1,1))
        b=Model()
        if v in 'DE':
            L.put(11,p+polar(.051,a,2.98),a)
        else:
            b.box((0,.149,1.943),(1.449*scale,.044,2.574),'GLAZE')
            L.put(10,p+polar(-.014,a,.664),a,s=(scale,1,1))
        y=-.13 if v in 'CE' else -.054
        surround(b,2.55,1.42,6.659,'plain')
        b.box((0,-.026,7.941),(1.443,.06,2.561),'GLAZE')
        if upper:L.put(10,p+polar(-y,a,6.659),a)
        else:b.extend(window().move((0,y,6.659)))
        house.extend(b.move(p,rot(a)))
    for j in range(-7,8):
        install(vec((j*3.414,13.03,3.9)),pi,'D' if j==0 else ('A' if j%2==0 else 'B'),3.414/3.65,abs(j) in [2,4])
    for j in range(-2,3):
        a=j*pi/5
        install(polar(5.77,a,3.9,cy),a,'E' if not j else 'C',1,abs(j)==2)
    for s in pair:
        for j in range(4):
            x=s*(9.079+(j+.5)*4.1315)
            install(vec((x,-13.03,3.9)),0,'B' if j%2 else 'A',4.1315/3.65)
            b=Model()
            arched(b,0,-.041,1.479,.32,3.183,'GLAZE',.08)
            for t in [-.47,0,.47]:b.box((t,-.079,1.424),(.048,.084,2.156),'PA')
            b.tube([(.763*cos(a),-.093,2.398+.763*sin(a)) for a in np.linspace(0,pi,28)],.073,'MA')
            for z in [.41,1.113,1.811,2.424]:b.box((0,-.092,z),(1.482,.113,.069),'PA')
            house.extend(b.move((x,-13.038,0)))
    # A shallow hipped slate roof with standing seams, lantern, eight playable dormer stacks.
    house.rings([[(s*x,t*y,z) for s,t in [(-1,-1),(1,-1),(1,1),(-1,1)]] for z,x,y in [(17.18,24.97,12.82),(20.327,19.166,6.809),(20.396,19.164,6.8)]],'STEEL')
    box((0,0,20.848),(21.46,9.671,.984),'STEEL',.036)
    for s in pair:
        for j in range(65):
            x=(j-32)*.598
            house.cyl((x,s*12.82,17.21),(x,s*6.8,20.414),.026,'IR',6)
        for j in range(4):
            x=(j-1.5)*11.328
            L.put(22,(x,s*7.73,19.939),pi if s>0 else 0,'B' if j==2 and s==-1 else 'A')
            box((x,s*8.143,19.246),(6.278,2.93,1.391),'STEEL')
    for s in pair:
        for y in [13.479,19.57]:
            x=s*1.963
            house.cyl((x,y,14.621),(x,y,9.145),.021,'INK',8)
            house.turn((x,y,8.768),[(-.381,.063),(-.272,.268),(.281,.278),(.371,.079)],'INK',8)
            house.turn((x,y,8.768),[(-.225,.281),(.241,.293)],'GLOW',8)
            for a in np.arange(8)*pi/4:house.cyl((x+.28*cos(a),y+.28*sin(a),8.506),(x+.28*cos(a),y+.28*sin(a),9.037),.021,'INK',8)
    L.back('ResidenceShell',house)
    garden(L)
def foliage(m,centers,radii,n,size,rng):
    # A faceted leaf is a thin closed bipyramid. Keep the whole crown instanced.
    centres=np.repeat(centers,n,axis=0)
    directions=unit(rng.normal(size=centres.shape))
    x=centres+directions*radii*rng.uniform(.81,1.167,(len(centres),1))
    u=unit(rng.normal(size=x.shape))*size*rng.uniform(.58,1.39,(len(x),1))
    v=unit(np.cross(u,directions))*size*.588
    h=directions*size*.256
    vertices=np.stack([x+u,x+v,x-u,x-v,x+h,x-h],1)
    indices=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4],[1,0,5],[2,1,5],[3,2,5],[0,3,5]])
    m.add(vertices.reshape(-1,3),(indices[None,:,:]+np.arange(len(x))[:,None,None]*6).reshape(-1,3),'LAWN')
def garden(L):
    rng=np.random.default_rng(2331)
    g=Model()
    g.turn(O,[(0,3.513),(.109,3.542),(.197,3.45),(.377,3.488),(.398,3.56),(.509,3.576),(.551,3.314),(.481,3.202),(.201,3.2)],'MA',112)
    g.cyl((0,0,.205),(0,0,.464),3.17,'WATER',100)
    g.turn(O,[(.45,.664),(.563,.638),(.66,.328),(.897,.171),(1.083,.223),(1.18,.783),(1.236,.808),(1.265,.74)],'MA',56)
    for i in range(29):
        a=tau*i/29
        r=1.338+.497*sin(i*36)
        path=[polar(.124+t*r,a,1.22+4.74*t-5.47*t*t) for t in np.linspace(0,1,22)]
        g.tube(path,.018,'SKYLIT',7)
        for j in range(7):
            t=rng.random()
            g.ball(polar(.116+r*t,a+.019,1.21+4.74*t-5.47*t*t+rng.normal()*.036),.025,'PA',7)
    for j in range(13):
        a=tau*j/13
        g.tube([polar(.016+t*.441,a,1.266+8.681*t-9.477*t*t) for t in np.linspace(0,1,19)],.025,'SKYLIT',7)
    L.back('Fountain',g,(0,-35.9,0))
    L.back('Fountain',None,(0,38,2.95),s=.71)
    tree=Model()
    tree.cyl(O,(0,0,5.6),.397,'OAK',13,.234)
    crowns=[]
    for j in range(46):
        a=j*2.4
        r=rng.uniform(1.235,4.284)
        end=polar(r,a,6.713+.496*(3.2-r)+rng.uniform(-1.166,1.342))
        tree.cyl((0,0,rng.uniform(2.8,4.7)),end,.122,'OAK',8,.038)
        tree.ball(end,(1.989,1.69,1.886),'LEAVES',14,rough=.123)
        crowns.append(end)
    foliage(tree,crowns,[2.171,1.97,2.018],376,.164,rng)
    bush=Model()
    crowns=[]
    for j in range(12):
        c=(rng.uniform(-.689,.689),rng.uniform(-.22,.22),.54+rng.normal()*.066)
        bush.ball(c,(.495,.567,.531),'LEAVES',12,rough=.067)
        crowns.append(c)
    foliage(bush,crowns,[.51,.579,.54],106,.057,rng)
    for s in pair:
        for x,y,h in [(32,-16,0),(35,-26,0),(32,-6,0),(35,20,2.95),(32,25,2.95),(36,33,2.95),(38,10,0),(44,15,2.95),(51,-18,0)]:
            L.back('Elm',tree,(s*x,y,h),rng.uniform(0,tau),rng.uniform(1.19,1.731))
        for j in range(13):
            for y,z in [(-15.55,0),(16.271,2.95)]:
                L.back('Boxwood',bush,((10.232+j*1.296)*s,y,z),rng.random(),rng.uniform(.82,1.41))
        for j in range(13):L.back('Boxwood',bush,(s*(6.42+j*1.411),-27+.008*j*j,0),rng.random(),.763)
    fg=Model()
    for j in range(5):
        for k in range(169):
            a=k*tau/169+.02*j
            p=polar(3.97+.139*j,a,.198+rng.uniform(-.056,.067))
            fg.ball(p,(.109,.09,.092),'RED' if j<4 else 'FAB',7)
    L.back('FlowerRing',fg,(0,-35.9,0))
    L.back('FlowerRing',None,(0,38,2.95),s=.71)
def oval(L):
    L.scene='Oval'
    m=Model()
    def ring(z0,z1,w,k,lo=-pi,hi=pi,n=152):
        m.rings([[(x*sin(t),y*cos(t),z) for x,y,z in [(4.42-w,5.46-w,z0),(4.59,5.63,z0),(4.59,5.63,z1),(4.42-w,5.46-w,z1)]] for t in np.linspace(lo,hi,n+1)],k)
    for a,b in [(-pi,-.638),(-.234,-.19),(.19,.234),(.638,pi)]:ring(0,5.05,0,'PL',a,b,max(3,int((b-a)*27)))
    for z,h,w,k in [(0,.189,.059,'PA'),(.188,.053,.081,'WS'),(1.014,.052,.055,'WS'),(1.066,.069,.074,'PA'),(4.328,.361,.01,'PL'),(4.689,.066,.038,'MA'),(4.755,.131,.063,'PA'),(4.886,.084,.095,'WS'),(4.97,.097,.156,'PA')]:ring(z,z+h,w,k)
    for j in range(135):
        a=tau*j/135
        m.box((4.304*sin(a),5.344*cos(a),4.888),(.105,.148,.155),'PA',.006,rot(-a))
    for j in [-1,0,1]:
        a=j*.425
        p=vec((4.367*sin(a),5.394*cos(a),.241))
        ang=-atan2(5.46*sin(a),4.42*cos(a))
        L.put(16,p,ang)
        m.box(p+rot(ang)@vec((0,.271,1.994)),(2.264,.092,4.179),'SKYLIT',.004,rot(ang))
    for j in range(22):
        a=(j+.5)*tau/22
        if abs(sin(a/2))<.314:continue
        b=Model()
        border(b,0,0,.603,1.098,.626,.036,.044,'PA')
        if 1.118<a<5.16 and abs(a-pi)>.241:border(b,0,0,2.911,1.153,3.085,.039,.052,'WS')
        m.extend(b.move((4.359*sin(a),5.396*cos(a),0),rot(-atan2(5.46*sin(a),4.42*cos(a)))))
    m.rings([[(x*sin(t),y*cos(t),z) for x,y,z in [(4.269-.597*sin(q),5.309-.597*sin(q),5.036+.604*(1-cos(q))) for q in np.linspace(0,pi/2,12)]+[(3.666,4.719,5.72),(4.61,5.65,5.72),(4.61,5.65,5.035)]] for t in np.linspace(0,tau,153)],'PA')
    m.turn(O,[(5.638,3.776,4.79),(5.805,3.8,4.8)],'WS',112)
    m.turn(O,[(-.17,4.57,5.59),(0,4.57,5.59)],'PARQUET',128)
    m.turn(O,[(.001,3.828,4.847),(.016,3.828,4.847)],'FAB',128)
    for r,t,k in [(3.69,.036,'RUG'),(3.59,.014,'OAK'),(3.47,.054,'BROCADE'),(1.13,.072,'RUG'),(1,.035,'OAK')]:
        m.turn(O,[(.016,r,r*1.25),(.021,r,r*1.25),(.022,r-t,(r-t)*1.25),(.016,r-t,(r-t)*1.25)],k,128)
    for j in range(36):
        a=tau*j/36
        m.ball((.839*sin(a),1.025*cos(a),.024),(.033,.088,.007),'BROCADE',10,rot(-a))
    L.put(17,(0,2.471,.017))
    desk_id=L.items[-1]['stable_id']
    L.put(15,(0,-5.29,.012),pi)
    mantel_id=L.items[-1]['stable_id']
    L.put(18,(0,-5.37,1.808),pi)
    for s in pair:
        L.put(19,(s*1.832,1.241,.019),s*.49)
        L.put(19,(s*2.442,-.964,.019),s*pi*.5)
        L.put(19,(s*2.523,.322,.02),v='B')
        a=1.498*s
        L.put(18,(4.332*sin(a),5.39*cos(a),1.831),-a,'B')
        pole=Model()
        pole.turn(O,[(0,.242),(.058,.26),(.114,.076),(.14,.035),(3.43,.026)],'BR',18)
        pole.ball((0,0,3.46),.068,'GOLD')
        u,v=np.meshgrid(np.linspace(0,1,48),np.linspace(0,1,24))
        P=np.stack([.356*u*(1.31-v),.081*np.sin(u*16+v*2),.34+3*v-.216*u],2)
        if s>0:pole.extend(surface(P,P+[0,.016,0],'BLUE'))
        else:L.back('StarsAndStripes',flag(),(-2.764,3.548,.381),-.241,(.148,.518,1.893))
        pole.tube(P[:,-1],.024,'GOLD',9)
        m.extend(pole.move((s*2.557,3.55,.013),rot(.241*s),[s,1,1]))
    seat=chair()
    for t in seat:
        if t.key in ('FAB','BROCADE'):t.key='LEATHER'
    m.extend(seat.move((0,3.524,.02),s=[1.134,1.15,1.261]))
    L.back('OvalRoom',m,collision='walkable_room')
    m=Model()
    for j in range(3):
        m.box((-.594,2.418,.859+.034*j),(.321,.238,.029),['RUG','OAK','BLUE'][j],.005,rot(j*.083))
    m.box((.293,2.462,.854),(.346,.253,.015),'PA',.002,rot(.12))
    m.turn((.616,2.61,.849),[(0,.079),(.047,.058),(.163,.045),(.176,.061)],'BR',24)
    for j in range(4):m.cyl((.615,2.61,.933),(.617+.048*sin(j*2),2.61+.047*cos(j*2),1.155),.009,'INK',8)
    L.back('WritingSet',m,support_id=desk_id,on_support_removed='hide')
    m=Model()
    m.turn((0,-4.995,1.474),[(0,.209,.104),(.041,.218,.103),(.112,.153,.076)],'LAC',20)
    m.cyl((0,-5.03,1.671),(0,-4.952,1.671),.135,'BR',32)
    m.cyl((0,-4.952,1.671),(0,-4.939,1.671),.116,'PA',32)
    for s in pair:m.cyl((0,-4.927,1.671),(.074*s,-4.927,1.725),.006,'INK',9)
    L.back('MantelClock',m,support_id=mantel_id,on_support_removed='hide')
def east(L):
    L.scene='East'
    L.slab('EastParquet',O,12.19,24.38,'PARQUET')
    m=Model()
    m.box((0,0,6.797),(12.5,24.66,.174),'PA')
    for s in pair:
        m.box((s*6.192,0,3.355),(.194,24.381,6.71),'PL')
        m.box((0,s*12.29,3.355),(12.38,.2,6.71),'PL')
    for z,t,h,k in [(.108,.101,.216,'WS'),(1.022,.121,.094,'MA'),(5.738,.14,.112,'PA'),(5.851,.077,.163,'WS'),(6.117,.122,.128,'MA'),(6.286,.217,.119,'PA'),(6.457,.31,.22,'WS'),(6.619,.433,.133,'PA')]:
        rim(m,(0,0,z),12.21,24.405,t,h,k)
    for j in range(-3,4):
        for s in pair:
            b=Model()
            for x in pair:
                b.box((x*1.371,-.113,2.959),(.235,.199,5.526),'WS',.012)
                for z in [.318,5.467,5.625]:b.box((x*1.371,-.149,z),(.328,.267,.136),'MA',.01)
            if j%2==0:
                b.box((0,-.036,2.8),(1.733,.062,4.669),'SKYLIT')
                b.extend(window(1.641,4.54,True).move((0,-.129,.487)))
                curtain(b,1.793,4.913)
            else:
                border(b,0,-.072,3.319,2.106,4.022,.058,.126,'MA')
                border(b,0,-.105,3.319,1.926,3.885,.019,.089,'GOLD')
            m.extend(b.move((s*6.095,j*3.352,0),rot(-s*pi/2)))
    for j in [-1,0,1]:
        y=j*7.5
        L.put(13,(0,y,6.71))
        rim(m,(0,y,6.663),9.476,6.597,.068,.086,'WS')
        rim(m,(0,y,6.62),9.157,6.288,.024,.046,'GOLD')
        for r in [.438,.51,.739,.796,.988]:
            m.torus((0,y,6.674),r,.027,'GOLD' if r==.51 else 'MA',52,8)
        m.turn((0,y,0),[(.002,3.635,3.123),(.019,3.625,3.116)],'FAB',96)
        for r in [2.994,3.279,3.356,3.502]:
            m.turn((0,y,0),[(.019,r,r*.854),(.023,r,r*.854),(.024,r-.044,(r-.044)*.854),(.019,r-.044,(r-.044)*.854)],'BROCADE',80)
    for s in pair:
        L.put(15,(s*6.052,3.352,.009),-s*pi/2)
        L.put(18,(s*6.037,3.352,2.563),-s*pi/2,'A' if s>0 else 'B',1.456)
        for j in [-1,1]:
            x,y=s*(3.959 if j<0 else 4.65),(-6.815 if j<0 else 8.04)
            m.turn((x,y,0),[(0,.453),(.128,.463),(.167,.399),(.22,.348),(.297,.303),(.982,.291),(1.081,.336),(1.128,.368),(1.201,.369)],'MA',32)
            for z in [.202,1.102]:m.torus((x,y,z),.35,.018,'BR',32,7)
            L.put(14,(x,y,1.201),-s*.734)
        L.put(19,(s*4.935,.746,0),s*1.22)
        L.put(19,(s*4.944,1.661,0),s*1.33)
    for s in pair:
        b=Model()
        b.box((0,-.076,2.84),(2.798,.116,5.422),'SKYLIT')
        b.extend(window(2.744,5.294,True).move((0,-.154,.184)))
        curtain(b,2.775,5.241)
        m.extend(b.move((s*3.447,12.131,0)))
    border(m,0,12.064,3.357,2.797,4.81,.105,.17,'WS')
    L.put(18,(0,12.003,1.899),0,'B',2.12)
    L.put(20,(-1.885,-4.856,.019),-.47)
    L.back('EastRoom',m)
def hall(L):
    L.scene='Hall'
    L.slab('HallFloor',O,15,14.5,'MA')
    m=Model()
    for s in pair:
        m.box((s*7.585,0,2.6),(.17,14.5,5.2),'PL')
        m.box((0,s*7.349,2.6),(15,.198,5.2),'PL')
        for j in range(8):L.put(21,(s*7.49,-5.25+j*1.5,0),-s*pi/2)
        L.put(19,(s*5.323,-6.043,0),pi)
    m.box((0,0,5.33),(15.3,14.8,.26),'PA')
    m.box((0,-4.92,.013),(15,2.814,.026),'RUG')
    for s in pair:m.box((0,-4.92+s*1.313,.028),(15,.038,.008),'BROCADE')
    for j in range(6):L.put(12,((j-2.5)*2.452,-2.75,0))
    for z,h,d in [(4.6,.15,.919),(4.75,.296,.732),(5.046,.154,1.001)]:m.box((0,-2.75,z+h/2),(15,d,h),'MA',.021)
    for j in range(-2,3):
        x=j*2.896
        arched(m,x,7.051,2.211,.028,4.44,'OAK',.151)
        m.tube([(x+1.179*cos(a),7.02,3.312+1.179*sin(a)) for a in np.linspace(0,pi,34)],.102,'MA')
        for s in pair:
            m.box((x+s*1.19,7.066,1.679),(.213,.267,3.359),'MA',.018)
            border(m,x+s*.523,7.017,1.912,.935,2.467,.043,.119,'BR')
    L.back('CrossHall',m)
def residence(L):
    frontage(L)
    oval(L)
    east(L)
    hall(L)
    L.finish({'Residence':(0,-30,0),'Oval':(0,-2.72,.024),'East':(0,-9.55,0),'Hall':(0,-5.483,.036)},
             controls_m=dict(main=[51.21,26.06],north_grade=2.95,parapet=18.29,roof=21.34,oval=[8.84,10.92,5.64],east=[12.19,24.38,6.71]))
