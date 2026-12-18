"""Relief vocabulary shared by saddle stones, painted wood, bronzes and gilt screens."""
from landmark import *
def cloud(m,c,r,k,side=1):
    for i in range(3):
        p=[]
        for a in np.linspace(-pi*.22,pi*2.79,28):
            q=(1-a/11)*r*(1 if i==1 else .708)
            p.append(vec(c)+[side*((i-1)*r*1.27+q*cos(a)),0,(.417*r if i==1 else 0)+q*sin(a)])
        m.tube(p,r*.104,k,6)
    m.tube([vec(c)+[r*x*side,0,r*z] for x,z in [(-1.71,-.08),(-2.63,-.136),(-3.63,-.927),(-1.8,-.562),(-.642,-.952),(.66,-.787),(1.78,-.426)]],r*.113,k,7)
def face(k,rich=True):
    # Modelled snout, cheek tufts, antlers, recessed eyes and moustache. Faces -Y.
    g=Model()
    # The small subsidiary gilt heads are only centimetres across. Preserve the
    # silhouette and every facial component, with fewer rings on the tiny rounds.
    miniature=k=='GOLD' and not rich
    def segments(n):return max(8,round(n*.54)) if miniature else n
    g.turn(O,[(-.384,.25,.29,0,-.163),(-.304,.539,.469,0,-.161),(-.213,.626,.548,0,-.054),(.063,.697,.536),(.417,.631,.487),(.578,.41,.377),(.661,.156,.239)],k,segments(20))
    g.ball((0,-.531,-.131),(.476,.698,.245),k,segments(22))
    g.ball((0,-1.068,-.057),(.492,.257,.215),k,segments(22))
    g.ball((0,-.69,-.435),(.469,.594,.122),k,segments(20))
    g.ball((0,-1.071,-.308),(.394,.126,.059),'LAC' if k!='HM' else 'GR',segments(16))
    detail='BR' if k=='GOLD' else ('MA' if k=='HM' else k)
    for s in pair:
        g.ball((s*.31,-1.233,-.015),(.114,.069,.068),detail,segments(12))
        g.ball((s*.383,-.435,.217),(.203,.143,.194),detail,segments(14))
        g.ball((s*.351,-.564,.221),(.082,.061,.087),'INK' if k!='HM' else 'GR',segments(12))
        for j in range(3):
            steps=2 if miniature else 3
            g.tube(spline([(s*.113,-.611,.26+.046*j),(s*.313,-.568,.49+.046*j),(s*.564,-.473,.451+.05*j),(s*.774,-.264,.625+.087*j)],steps),np.linspace(.072,.022,steps*3+1),k,6 if miniature else 7)
        g.tube([(s*.386,.051,.46),(s*.48,.217,.817),(s*.741,.46,.923),(s*.961,.681,1.343)],[.147,.115,.079,.016],k,10)
        g.cyl((s*.639,.363,.904),(s*.621,.577,1.344),.071,k,8,.014)
        for j in range(5 if rich else 2):
            z=.21-.145*j
            g.tube([(s*.469,-.239,z),(s*.803,-.194,z-.078),(s*.991,.037,z+.06),(s*1.171,.418,z+.169)],[.155,.127,.084,.009],k,8)
        steps=2 if miniature else 4
        g.tube(spline([(s*.316,-1.169,-.076),(s*.834,-1.171,-.164),(s*1.368,-.905,-.345),(s*1.481,-.647,-.167),(s*1.315,-.669,-.132)],steps),np.linspace(.047,.012,steps*4+1),k,7)
        g.cyl((s*.351,-1.036,-.144),(s*.319,-1.166,-.471),.083,detail,9,.013)
        for j in range(3):
            g.tube([(s*(.036+j*.101),-.987,-.439),(s*(.069+j*.144),-.956,-.72),(s*(.031+j*.092),-.736,-1.04+.079*j)],[.073,.068,.01],k,7)
    return g
def lung(k='GOLD',rich=False):
    # Raised S-shaped dragon, sized to a 1 x 1.9 field, including pierced spaces.
    g=Model()
    t=np.linspace(0,1,67)
    path=np.stack([.273*np.sin(t*3.89*pi-.954),-.066-.036*np.cos(t*7*pi),.117+1.48*t],1)
    radii=.022+.062*np.sqrt(t)
    g.tube(path,radii,k,12)
    for j in range(2,len(t)-2,2 if rich else 4):
        p=path[j]
        r=radii[j]
        tangent=unit(path[j+1]-path[j-1])
        b=unit(np.cross([0,1,0],tangent))
        for f in ([-1,0,1] if rich else [0]):
            a=p-vec((0,r*.84,0))+b*r*f*.562
            g.tube([a-.431*r*b,a+.374*r*tangent-vec((0,r*.143,0)),a+.431*r*b],.012,k,6)
        g.cyl(p+r*b*.721,p+r*b*1.56-.044*tangent,r*.496,k,7,.003)
    for idx,s in [(19,-1),(27,1),(43,-1),(55,1)]:
        p=path[idx]
        q=p+vec((s*.246,-.064,.111))
        g.tube([p,p+[s*.079,-.038,.097],q+[0,.013,-.079],q],[.038,.033,.026,.029],k,8)
        for j in range(5):
            a=j*.628
            g.tube([q,q+[s*.079*cos(a),-.015,.064*sin(a)],q+[s*.111*cos(a+.36),-.02,.106*sin(a+.37)]],[.018,.012,.004],k,6)
    g.extend(face(k,rich).move((.056,-.11,1.611),rot(.335),.168))
    g.ball((-.278,-.103,1.734),.075,k,14)
    return g.fit((1,.216,1.9),True)
def fret(m,p,width,height,k):
    for s in pair:
        for f in pair:
            m.tube([vec(p)+vec([s*width*x,0,f*height*z]) for x,z in [(.028,.468),(.455,.468),(.455,.084),(.185,.084),(.185,.318),(.332,.318),(.332,.219)]],.022*min(width,height),k,6)
def wood_post(d,h,k):
    m=Model()
    r=d/2
    m.turn(O,[(0,r*1.35),(.083,r*1.37),(.116,r*1.26),(.157,r*1.13),(.223,r*1.18),(.259,r*1.126),(.295,r*1.019)],'HM',44)
    m.turn(O,[(.288,r),(.486,r),(.641,r*.999),(h*.48,r*.973),(h-.239,r*.937),(h,r*.942)],k,60)
    for z in [.31,h-.212]:
        m.turn(O,[(z,r+.012),(z+.076,r+.012),(z+.081,r)],'BR' if k=='GOLD' else 'RED',42)
    return m
def golden_post():
    m=wood_post(1,12.64,'GOLD')
    for z in [.393,4.412,8.421,12.47]:
        m.turn(O,[(z,.509),(z+.037,.509),(z+.055,.49)],'RED',44)
    for j in range(3):
        z=.354+j*4.013
        for k in range(6):
            a=k*tau/6
            g=Model()
            cloud(g,(0,0,0),.095,'BR',-1 if k%2 else 1)
            m.extend(g.move(polar(.484,a,z+.728+.32*(k%2)),rot(a)))
        t=np.linspace(0,1,109)
        path=np.array([polar(.524,u*2.172*pi+.48, z+.091+3.359*u) for u in t])
        m.tube(path,.097,'GOLD',12)
        for i,u in enumerate(t[:-1:2]):
            a=u*2.172*pi+.48
            p=path[2*i]
            m.tube([p+rot(a)@vec((-.061,-.051,.037)),p+polar(.102,a,.049),p+rot(a)@vec((.071,-.057,-.031))],.016,'BR',6)
            m.cyl(p+[0,0,.049],p+rot(a)@vec((-.054,-.087,.184)),.039,'GOLD',6,.004)
        m.extend(face('GOLD').move(polar(.58,.387,z+3.382),rot(.27),.283))
        for i in (0,1):
            m.torus((0,0,z+.05*i),.505,.018,'BR',42,7)
    return m
