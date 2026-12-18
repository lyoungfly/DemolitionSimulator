"""White painted sandstone. Dimensions in local metres, south looks along +v."""
from landmark import *
from museum_arch import column,pediment
W='WS'
def ionic(d):
    # Retain the proven volute, pulvinus, egg frieze and torus foot. Turn a plain shaft.
    m=column()
    m.pop(2)
    for t in m:t.key=W
    m.turn(O,[(.749+12.101*t,.762*(1-.16*t+.016*sin(t*pi))) for t in np.linspace(0,1,16)],W,96)
    return m.move(s=[d/1.524,d/1.524,10.65/13.716])
def baluster(m,p,s=1):
    m.turn(p,[(z*s,r*s) for z,r in [(.16,.106),(.212,.106),(.24,.077),(.283,.073),(.31,.09),(.37,.101),(.44,.095),(.51,.076),(.6,.049),(.695,.039),(.741,.048),(.78,.072),(.817,.062),(.837,.096),(.884,.1)]],W,12)
def parapet(bend=False):
    m=Model()
    length=3.2
    r=8.92
    angle=pi/9
    def span(z,w,h):
        if bend:arc(m,r,w,-angle/2,angle/2,z,h,W,12,r)
        else:m.box((0,0,z+h/2),(length,w,h),W,.012)
    for c in [(0,.414,.108),(.108,.36,.064),(.876,.324,.077),(.953,.421,.085),(1.038,.39,.042)]:span(*c)
    for i in range(11):
        t=(i-5)/12
        baluster(m,polar(r,t*angle,0,r) if bend else (t*length,0,0))
    for s in pair:
        p=polar(r,s*(angle/2-.009),0,r) if bend else vec((s*1.523,0,0))
        m.box(p+[0,0,.516],(.148,.381,1.01),W,.009,rot(s*angle/2 if bend else 0))
    return m
def curved_band():
    m=Model()
    for z,h,w in [(0,.12,1.18),(.12,.109,1.12),(.229,.33,.99),(.559,.067,1.084),(.626,.24,1.036),(.866,.067,1.124),(.933,.143,1.186),(1.076,.124,1.27)]:
        arc(m,8.56,w,-pi/12,pi/12,z,h,W,24,8.56)
    for a in np.linspace(-pi/12+.014,pi/12-.014,19):
        m.box(polar(9.135,a,.815,8.56),(.122,.159,.183),W,.009,rot(a))
    return m
def iron(m,a,b,r,z0,z1,n,cy=0):
    for dz,t in [(.056,.026),(.81,.018),(.94,.034)]:
        m.tube([polar(r,a+(b-a)*u,z0+(z1-z0)*u+dz,cy) for u in np.linspace(0,1,55)],t,'INK',10)
    for j in range(n+1):
        t=j/n
        p=polar(r,a+(b-a)*t,z0+(z1-z0)*t,cy)
        m.cyl(p,p+[0,0,.935],.026 if j%6==0 else .014,'INK',8)
        if j%6==0:m.ball(p+[0,0,.961],.046,'INK',10)
        if j%2==0:m.ball(p+[0,0,.745],(.024,.024,.053),'INK',8)
def balcony():
    m=Model()
    for z,h,w in [(0,.079,2.76),(.079,.16,2.9),(.239,.055,2.97),(.294,.056,3.0)]:
        arc(m,5.05+w/2,w,-pi/2,pi/2,z,h,W,104,8.05)
    iron(m,-pi/2,pi/2,7.922,.35,.35,174,8.05)
    for a in np.linspace(-1.46,1.46,25):
        p=polar(7.93,a,-.04,8.05)
        m.bar(p+polar(-.52,a,-.315),p,.16,.18,W,.018)
    return m
def stair(s):
    m=Model()
    # Tangential arrivals at the raised south terrace, twenty-four uniform risers.
    lo,hi=.17*s,1.176*s
    for j in range(24):
        a=lo+(hi-lo)*j/24
        b=lo+(hi-lo)*(j+1)/24
        z=3.9*(1-j/24)
        arc(m,10.27,2.17,a,b,max(0,z-.84),min(.84,z-.044),W,4)
        arc(m,10.27,2.20,a,b,z-.044,.044,'MA',4)
    for r in (9.25,11.29):
        iron(m,lo,hi,r,3.97,.087,65)
        m.tube([polar(r,lo+(hi-lo)*t,max(.081,3.5-3.9*t)) for t in np.linspace(0,1,49)],.141,W,12)
    for a in (.25,.53,.82,1.035):
        z=3.62-3.9*(a-.17)/1.006
        if z>.17:arc(m,10.27,1.86,s*(a-.034),s*(a+.034),0,z,W,3)
    return m
def window(w=1.42,h=2.55,inside=False):
    m=Model()
    m.box((0,.018,h/2),(w-.077,.022,h-.07),'GL')
    border(m,0,0,h/2,w,h,.063,.137,'PA',.004)
    for x in [-1,1]:m.box((x*w/6,-.033,h/2),(.034,.046,h-.11),'PA',.004)
    for i in range(1,8 if inside else 6):
        m.box((0,-.041,i*h/(8 if inside else 6)),(w-.091,.059,.068 if i==(4 if inside else 3) else .031),'PA',.004)
    for s in pair:m.box((s*(w/2-.082),-.045,h/2),(.025,.04,h-.091),'PA',.004)
    return m
def fan():
    m=Model()
    for z,r,d in [(.126,.916,.031)]:
        m.poly([(r*cos(a),z+sin(a)*r) for a in np.linspace(0,pi,48)],0,d,'GL')
        for rr,t in [(.922,.056),(.334,.027),(.751,.019)]:
            m.tube([(rr*cos(a),-.04,z+rr*sin(a)) for a in np.linspace(0,pi,48)],t,'PA',10)
        for a in np.linspace(0,pi,13)[1:-1]:m.cyl((0,-.041,z),(.911*cos(a),-.041,z+.911*sin(a)),.018,'PA',8)
        m.box((0,-.023,.066),(1.95,.147,.132),'PA',.009)
    return m.fit((1.95,.18,1.15))
def surround(m,h,w,z,style):
    border(m,0,-.085,z+h/2,w+.226,h+.23,.118,.179,W,.012)
    border(m,0,-.172,z+h/2,w+.34,h+.34,.039,.065,'PA',.006)
    for y,d,dz,t in [(-.14,.285,-.12,.101),(-.191,.372,-.055,.07),(-.111,.302,h+.105,.085),(-.165,.381,h+.189,.077)]:
        m.box((0,y,z+dz),(w+.509,d,t),W,.009)
    if style=='plain':return
    q=z+h+.28
    for s in pair:
        m.box((s*.9,-.12,q-.24),(.128,.29,.393),W,.02)
        m.ball((s*.9,-.264,q-.165),(.087,.076,.121),W,12)
    if style=='bow':
        m.poly([(-1.11,q-.05),(1.11,q-.05)]+[(x,q+.448-.33*x*x) for x in np.linspace(1.11,-1.11,26)],-.156,.055,W)
        for dh,r in [(0,.07),(.099,.038)]:
            m.tube([(x,-.243,q+.458+dh-.331*x*x) for x in np.linspace(-1.135,1.135,32)],r,W,12)
    else:
        m.poly([(-1.095,q-.047),(1.095,q-.047),(0,q+.521)],-.172,.02,W)
        for s in pair:
            for j in range(2):m.bar((0,-.24,q+.481+.088*j),(1.12*s,-.24,q-.016+.088*j),.279+.05*j,.077,W,.011,(0,1,0))
def bay(style):
    m=Model()
    w=3.65
    door=style=='door'
    z,h,d=(.01,4.04,1.966) if door else (.664,2.55,1.42)
    bent=style in ('curve','portal')
    if style=='portal':z,h,d=.01,4.04,1.966
    for s in pair:
        m.box((s*(w+d)/4,.225,3.05),((w-d)/2,.45,6.1),W,.005)
        m.box((s*1.753,-.032,3.05),(.144,.111,6.1),W,.008)
        for zz in [0,.112,5.77,5.93]:m.box((s*1.696,-.045,zz+.068),(.256,.19,.134),W,.009)
    for lo,hi in [(0,z),(z+h,6.1)]:m.box((0,.225,(lo+hi)/2),(d,.45,hi-lo),W)
    if h<4:surround(m,h,d,z,'bow' if style in ['bow','curve'] else 'peak')
    else:
        border(m,0,-.057,2.045,2.328,4.17,.173,.27,W,.017)
        m.box((0,.11,1.492),(1.944,.16,2.984),'OAK',.021)
        for s in pair:
            for j in range(3):
                border(m,s*.482,-.008,.499+.947*j,.871,.862,.078,.108,'LAC',.008)
                m.box((s*.482,-.027,.499+.947*j),(.665,.036,.665),'OAK',.014)
            m.ball((s*.168,-.108,1.325),.064,'BR',16)
        for j in range(4):m.box((0,-.105,4.091+.08*j),(2.41+j*.07,.289+j*.06,.083),W,.011)
        m.box((0,.264,3.482),(1.97,.048,1.113),'GLAZE')
    if bent:
        for t in m:
            x,y,z=t.v.T.copy()
            t.v[:,0]=(5.77-y)*np.sin(x/5.77)
            t.v[:,1]=5.77-(5.77-y)*np.cos(x/5.77)
    return m
def chimney():
    m=Model()
    m.box((0,0,.144),(6.4,4,.288),'STEEL',.015)
    for z,w,d,h in [(.28,1.334,.874,.197),(.477,1.16,.728,1.51),(1.987,1.265,.817,.082),(2.069,1.387,.894,.135),(2.204,1.306,.854,.096)]:
        m.box((0,.54,z+h/2),(w,d,h),W,.014)
    for x in (-.321,.321):
        m.turn((x,.54,2.3),[(0,.195),(.07,.191),(.086,.23),(.1,.23)],'GR',20)
    for x in (-1.92,1.92):
        m.box((x,-1.425,.694),(1.592,.85,.849),'PA',.021)
        m.box((x,-1.87,.677),(1.31,.063,.545),'GLAZE')
        for j in range(5):m.box((x+(j-2)*.265,-1.919,.676),(.044,.04,.55),'PA')
        m.box((x,-1.38,1.161),(1.775,1.12,.112),'STEEL',.015)
    return m
def flag():
    u,v=np.meshgrid(np.linspace(0,1,39),np.linspace(0,1,10))
    P=np.stack([(u-.5)*2.94,.197*np.sin(u*10+v*2)*u,1.55*v],2)
    return surface(P,P+[0,.014,0],'USA')
def flag_stack():
    m=chimney()
    m.cyl((-5.664,6.73,1.364),(-5.664,6.73,10.332),.064,'PA',18,.042)
    m.ball((-5.664,6.73,10.369),.114,'GOLD')
    m.turn((-5.664,6.73,1.353),[(0,.206),(.191,.208),(.242,.146),(.336,.072)],'STEEL',20)
    cloth=flag().move((-4.142,6.73,8.637))
    for t in cloth:t.key='USA_Mast'
    m.extend(cloth)
    return m
def architecture(L):
    for i,d in [(1,1.14),(5,1.08),(6,1.08)]:
        if L.want(i):L.export(i,ionic(d),n=6,axis=2,fractions=[.052,.253,.489,.72,.934],shaft_diameter_m=d)
    if L.want(2):L.export(2,curved_band(),axis=0,pivot='arc_midpoint')
    if L.want(3):L.export(3,balcony(),n=6,axis=0,pivot='arc_front')
    if L.want(4):
        for s,v in [(1,'A'),(-1,'B')]:
            m=stair(s)
            c=m.bounds().mean(0)*[1,1,0]
            L.export(4,m.move(-c),v,5,2,offset_m=c,risers=24)
    if L.want(7):
        m=pediment().fit((18.3,2,3.2),True)
        for t in m:t.key=W
        L.export(7,m,n=6,axis=0,pivot='back_lower')
    if L.want(8):
        L.export(8,parapet(),axis=0)
        L.export(8,parapet(True),'B',axis=0)
    if L.want(9):
        for v,k in zip('ABCDE',['peak','bow','curve','door','portal']):L.export(9,bay(k),v,5,2,pivot='facade_lower',crown=k)
    if L.want(10):L.export(10,window(),n=5,axis=0)
    if L.want(11):L.export(11,fan(),axis=0)
    if L.want(22):
        L.export(22,chimney(),axis=0)
        L.export(22,flag_stack(),'B',5,2,'roof_band',fractions=[.094,.174,.49,.888],flagpole=True,aim_local_m=[0,.54,1.366])
