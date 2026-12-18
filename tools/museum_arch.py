"""Greek Revival colonnade, courtyard and Williams-inspired fitted 13-ring lattice."""
from geometry import *
LS='LS'
def fluted(m,z0,z1,r,factor,key,flutes=24):
    n=flutes*10
    theta=np.arange(n)*tau/n
    g=(np.arange(n)%10-5)/4.43
    # Narrow fillets between true circular recesses. Profile entasis tapers into the neck.
    groove=.057*np.sqrt(np.maximum(0,1-g*g))
    rings=[]
    for t in [0,.002,.006,.011,.022,.07,.17,.29,.4,.54,.69,.85,.96,.984,.992,.997,1]:
        R=r*(1-(1-factor)*t+.015*sin(t*pi))*(1-groove*min(1,t*76,(1-t)*76))
        rings.append(np.stack([R*np.cos(theta),R*np.sin(theta),theta*0+z0+t*(z1-z0)],1))
    m.rings(rings,key,True)
def column(marble=False):
    m=Model()
    key='MA' if marble else LS
    if marble:
        m.box((0,0,.066),(.88,.88,.132),key,.015)
        m.turn(O,[(.131,.43),(.18,.43),(.205,.394),(.215,.341),(.27,.335),(.296,.386),(.33,.387),(.372,.329)],key,72)
        fluted(m,.37,6.772,.322,.91,key,20)
        m.turn(O,[(6.754,.298),(6.793,.32),(6.81,.311),(6.853,.303),(6.922,.347),(6.954,.372),(7.034,.42),(7.082,.43)],key,64)
        m.box((0,0,7.141),(.88,.88,.118),key,.016)
        return m
    m.box((0,0,.092),(1.996,1.996,.184),key,.023)
    profile=[(.183,.963),(.212,.976),(.257,.972),(.29,.953),(.32,.91),(.326,.858),(.365,.846),(.398,.825),(.46,.799),(.498,.818),(.52,.868),(.551,.872),(.56,.91),(.584,.938),(.62,.951),(.66,.924),(.681,.862),(.693,.788),(.72,.794),(.749,.762)]
    m.turn(O,profile,key,112)
    fluted(m,.749,12.85,.762,.84,key)
    m.turn(O,[(12.819,.641),(12.866,.641),(12.88,.696),(12.914,.717),(12.968,.698),(12.995,.661),(13.02,.742),(13.087,.792),(13.18,.819),(13.28,.857),(13.395,.894),(13.529,.91)],key,96)
    for i in range(28):
        a=tau*i/28
        m.ball((.777*sin(a),-.777*cos(a),13.148),(.071,.061,.114),key,12,rot(a))
    m.box((0,0,13.625),(2.149,1.844,.182),key,.027)
    m.box((0,0,13.513),(2.048,1.759,.078),key,.016)
    m.box((0,0,13.426),(1.644,1.699,.101),key,.02)
    for s in (-1,1):
        x=s*.817
        m.turn((x,0,13.222),[(-.918,.291),(-.852,.339),(-.77,.336),(-.681,.295),(-.377,.272),(-.071,.23),(-.044,.281),(.044,.281),(.071,.23),(.377,.272),(.681,.295),(.77,.336),(.852,.339),(.918,.291)],key,48,rot(pi/2,'X'))
        for f in [-1,1]:
            m.cyl((x,f*.911,13.221),(x,f*.947,13.221),.296,key,48)
            path=[]
            for a in np.linspace(0,4.41*pi,85):
                r=.318-.0199*a
                path.append((x+s*r*sin(a),f*.952,13.221+r*cos(a)))
            m.tube(path,.026,key,10)
            m.ball((x,f*.953,13.221),(.051,.034,.051),key,14)
    for s in pair():
        m.cyl((-.837,s*.925,13.541),(.837,s*.925,13.541),.039,key,16)
        m.cyl((-.678,s*.871,13.466),(.678,s*.871,13.466),.026,key,12)
    return m
def pair():return (-1,1)
def steps():
    m=Model()
    for k in range(12):
        z=(k+1)*1.676/12
        y=-2.1+k*.35
        m.box((0,y+.182,z*.5),(6.35,.336,z),LS,.006)
        m.box((0,y+.175,z-.032),(6.35,.35,.064),LS,.008)
    return m
def cornice():
    m=Model()
    for a,b,w in [(0,.12,1.91),(.12,.495,1.78),(.495,.552,1.842),(.552,.872,1.831),(.872,.955,1.981),(.955,1.027,2.036),(1.027,1.947,1.93),(1.947,2.016,2.05),(2.016,2.104,2.164),(2.104,2.298,1.971),(2.298,2.372,2.207),(2.372,2.483,2.32),(2.483,2.598,2.4),(2.598,2.704,2.264),(2.704,2.811,2.316),(2.811,2.938,2.323),(2.938,3,2.4)]:
        m.box((0,0,(a+b)*.5),(4,w,b-a),LS,.009)
    for s in pair():
        for j in range(16):m.box(((j-7.5)*.25,s*1.044,2.199),(.148,.23,.194),LS,.011)
        for j in range(36):m.ball(((j-17.5)/9,s*.984,.969),(.048,.028,.041),LS,8)
    return m
def pediment():
    m=Model()
    m.poly([(-17.973,.082),(17.973,.082),(0,4.462)],-1.12,0,LS)
    m.box((0,-1.1,.103),(36,2.2,.206),LS,.021)
    for s in pair():
        for z,d,w,h in [(-.114,1.34,.634,.16),(-.022,1.22,1.593,.089),(.059,1.23,1.773,.128),(.183,1.13,1.718,.117)]:
            m.bar((0,-d,4.217+z),(17.86*s,-d,.23+z),w,h,LS,.013,(0,1,0))
        for j in range(68):
            x=(j+.5)*.26
            m.box((x*s,-1.557,4.015-.2232*x),(.157,.289,.12),LS,.009,rot(s*.219,'Y'))
    return m.fit((36,2.2,4.5),True)
def door():
    m=Model()
    for s in pair():
        x=s*.8
        m.box((x,-.064,3),(1.595,.128,6),'OAK',.013)
        for i in range(3):
            z=1.05+1.948*i
            m.box((x,-.136,z),(1.276,.076,1.6),'OAK',.034)
            m.box((x,-.17,z),(1.13,.033,1.399),'BR',.014)
            m.box((x,-.175,z),(1.064,.044,1.337),'OAK',.021)
            for j in range(7):m.ball((s*1.52,-.145,z-.84+j*.26),.034,'BR',10)
        m.box((s*.085,-.165,2.1),(.132,.056,.41),'BR',.018)
        m.torus((s*.116,-.202,2.07),.076,.018,'BR',32,10,rot(pi/2,'X'))
        m.box((x,-.156,.129),(1.532,.056,.238),'BR',.011)
    return m.fit((3.2,.24,6),True)
def lattice():
    border=[]
    for a,b,n in [((-36,-48),(36,-48),30),((36,-48),(36,48),39),((36,48),(-36,48),30),((-36,48),(-36,-48),39)]:
        border.extend(np.linspace(a,b,n,endpoint=False))
    outer=vec(border)
    C=vec((0,3))
    inner=C+22*unit(outer-C)
    pts=[]
    for i in range(13):
        t=i/12
        xy=inner*(1-t)+outer*t
        tang=unit(np.roll(xy,-1,axis=0)-np.roll(xy,1,axis=0))
        xy+=.445*sin(pi*t)*(-1)**i*tang
        pts.extend(np.column_stack([xy,np.full(138,16-2*t+20.8*t*(1-t))]))
    p=vec(pts)
    faces=[]
    for ring in range(12):
        for j in range(138):
            a=ring*138+j
            b=ring*138+(j+1)%138
            c,d=b+138,a+138
            if np.linalg.norm(p[a]-p[c])<np.linalg.norm(p[b]-p[d]):faces.extend([(a,d,c),(c,b,a)])
            else:faces.extend([(a,d,b),(b,d,c)])
    ribs=set()
    for k in range(48):
        glass,steel=Model(),Model()
        owned=[]
        for trip in faces[k*69:k*69+69]:
            v=p[list(trip)]
            normal=unit(np.cross(v[1]-v[0],v[2]-v[0]))
            assert normal[2]>.25
            glass.rings([v,v+normal*.03876],'GL')
            for a,b in zip(trip,trip[1:]+trip[:1]):
                edge=tuple(sorted([a,b]))
                if edge in ribs:continue
                ribs.add(edge)
                owned.append(edge)
                start,end=p[a],p[b]
                x=unit(np.cross(end-start,[0,0,1]))
                off=unit(np.cross(end-start,x))*.064
                steel.bar(start+off,end+off,.10,.22,'PA',0,x)
        yield k,glass,steel,owned
    assert len(ribs)==5106
    write(EX/'BM/lattice.json',dict(vertices_uvh_m=p,triangles=faces,panels_per_zone=69,unique_edges=len(ribs),rings=13,columns=138))
def arcblock(m,a,b,inner,outer,low,high,key,n=10,cy=22):
    rings=[]
    for u in np.linspace(a,b,n+1):
        rings.append([(r*sin(u),cy-r*cos(u),z) for r,z in [(inner,low),(outer,low),(outer,high),(inner,high)]])
    m.rings(rings,key)
def arched(m,x,y,w,z0,z1,key,depth):
    r=w/2
    points=[(x-r,z0),(x+r,z0)]+[(x+cos(a)*r,z1-r+r*sin(a)) for a in np.linspace(0,pi,30)]
    m.poly(points,y,y+depth,key)
def reading(entrance=False):
    m=Model()
    # Local origin at the centre of the outer arc, axis at (0,22).
    half=pi/24
    for low,high,r in [(0,.31,22.09),(.31,.593,22.046),(.593,8.02,21.99),(8.02,8.194,22.057),(8.194,14.023,21.97),(14.023,14.21,22.03),(14.21,14.373,22.117),(14.373,15.26,22.023),(15.26,15.393,22.114),(15.393,15.523,22.18),(15.523,15.88,22.072),(15.88,16,22.131)]:
        arcblock(m,-half,half,21.55,r,low,high,'MA' if low>=.593 else LS,12)
    for s in pair():
        x=s*.825
        arched(m,x,-.029,1.553,8.44,13.569,'DARK',.161)
        arched(m,x,-.051,1.377,8.53,13.446,'GLAZE',.034)
        path=[(x+.774*cos(a),-.108,12.783+.774*sin(a)) for a in np.linspace(0,pi,32)]
        m.tube(path,.062,'MA',10)
        for j in range(1,6):m.box((x,-.077,8.5+j*.749),(1.39,.06,.037),'STEEL')
        m.box((x,-.082,10.745),(.043,.048,4.452),'STEEL')
        m.box((s*1.769,-.04,11.08),(.228,.257,5.697),'MA',.018)
        m.box((s*1.943,-.055,11.08),(.082,.162,5.797),'MA',.01)
    for h in [8.343,13.864]:m.box((0,-.073,h),(3.94,.265,.156),'MA',.012)
    m.turn((0,-.114,0),[(8.365,.125),(8.47,.117),(8.608,.076),(12.611,.071),(12.704,.113),(12.765,.124),(12.881,.119)],'LS',24)
    if entrance:
        m.box((0,-.168,3.1),(4.616,.444,6.2),'DARK',.029)
        for s in pair():
            m.box((s*1.012,-.419,2.606),(1.98,.102,5.21),'GLAZE',.018)
            m.box((s*2.333,-.303,3.267),(.222,.401,6.53),'MA',.018)
            m.box((s*.154,-.523,1.367),(.037,.08,.75),'BR')
        m.box((0,-.323,6.407),(5.062,.622,.358),'MA',.022)
    return m
def stair(s):
    m=Model()
    n=42
    for i in range(n):
        a=.268+.022*i+.053*(i//7)
        b=a+.022+(.053 if i%7==6 else 0)
        z=(i+1)*.15
        arcblock(m,a,b,22.5,26.10,0,z,LS,3,0)
        arcblock(m,a,b,22.537,26.061,z-.036,z+.004,'MA',3,0)
        for side in [22.49,25.869]:
            arcblock(m,a,b,side,side+.236,0,z+.832,'MA',3,0)
            A=side+.118
            m.bar((A*sin(a),-A*cos(a),z+.814),(A*sin(b),-A*cos(b),z+.964 if i<n-1 else z+.814),.28,.082,LS,.013,(sin(a),-cos(a),0))
        if i%7==0:
            m.cyl((25.82*sin(a),-25.82*cos(a),z),(25.82*sin(a),-25.82*cos(a),z+.815),.026,'BR')
    return m.move(s=[s,1,1])
def wall():
    m=Model()
    m.box((0,-.185,3.75),(4,.37,7.5),'PL',.009)
    for z,h in [(.188,.376),(.449,.128),(6.917,.076),(7.239,.522)]:m.box((0,-.409,z),(4,.182,h),LS,.012)
    for s in pair():
        m.box((s*1.903,-.397,3.692),(.193,.142,6.369),LS,.014)
    for i in range(9):m.box((0,-.377,.874+i*.671),(3.58,.022,.661),LS,.006)
    return m
def guide():
    m=Model()
    m.box((0,-.05,.032),(.7,.1,.064),'OAK',.005)
    for s in pair():m.box((s*.308,-.042,.677),(.046,.074,1.334),'OAK',.006)
    m.box((0,-.037,.879),(.7,.071,.942),'OAK',.009)
    m.box((0,-.081,.885),(.65,.021,.83),'SIGN',.003)
    return m
