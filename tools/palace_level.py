"""Full Hall of Supreme Harmony set. Local ground h=0, upper terrace h=8.13."""
from palace_arch import *
from palace_roof import roof,profiles,lift
from palace_treasures import votive
def terraces(L):
    L.slab('Courtyard',(0,-41,0),210,181,'PLAZA',.26)
    m=Model()
    for s in pair:
        for dx,d in [(1.928,.144),(6.06,.171),(20.76,.162)]:
            m.box((s*dx,-89.066,.009),(d,63.732,.018),'HM',.004)
    for j in range(56):
        m.box((0,-57.92-1.052*j,.014),(3.693,1.039,.027),'GR',.005)
    L.back('ProcessionalWay',m,collision='walkable')
    panel=railing(False)
    pillar=post(False)
    sideSteps=steps()
    def fence(p,a,n,live=False,pitch=1.89):
        u=rot(a)@vec((pitch,0,0))
        for i in range(n+1):
            q=vec(p)+i*u
            if live:L.put(3,q,a)
            else:L.back('ContinuingPost',pillar,q,a)
            if i<n:
                if live:L.put(2,q+.5*u,a)
                else:L.back('ContinuingPanel',panel,q+.5*u,a,((pitch-.24)/1.65,1,1))
    for floor in range(3):
        w,d=110-floor*7,76-floor*7
        front=-7-d*.5
        lip=-51.6+floor*6.8
        z=floor*2.71
        h=z+2.71
        base=Model()
        base.box((0,.425,-1.355),(w-.12,d-.85,2.71),'HM',.021)
        for s in pair:
            for dz,depth,height in [(-2.672,.264,.309),(-2.218,.179,.121),(-1.88,.137,.083),(-.916,.134,.082),(-.516,.231,.16),(-.303,.358,.214)]:
                base.box((s*(w*.5-.046),.166,dz),(depth,d-.334,height),HM,.01)
        L.back('Terrace'+str(floor+1),base,(0,-7,h),collision='walkable')
        m=Model()
        for xc,half in [(0,6.338),(-21.3,2.46),(21.3,2.46)]:
            depth=front+.87-lip
            m.box((xc,lip+depth/2,h-1.36),(2*half,depth,2.701),HM,.012)
            if xc:
                L.back('ProcessionalSteps',sideSteps,(xc,lip-2.8,z),collision='walkable')
            for s in pair:
                b=xc+s*half
                m.bar((b,lip-5.6,z+.091),(b,lip,h+.091),.311,.22,HM,.018,(1,0,0))
                m.cyl((b,lip-5.6,z+.79),(b,lip,h+.79),.081,HM,12)
                for j in range(5):
                    r=j/4
                    m.extend(pillar.move((b,lip-5.6+5.6*r,z+2.71*r),s=[1,1,.852]))
                if floor<2:m.box((b,lip+.598,h+.077),(.3,1.18,.154),HM,.016)
        L.put(5,(0,lip-2.8,z))
        for s in pair:
            L.put(6,(s*3.9,lip-2.8,z))
            for j in range(6):
                pitch=(w/2-6.331)/6
                L.put(1,(s*(6.331+(j+.5)*pitch),front+.846,z),0,s=(pitch/7,1,1))
            # Two full interactive runs on the front, the third along a side return.
            start=24.19
            fence((s*start,front+.162,h),0 if s==1 else pi,8,True)
            remaining=w/2-.23-start-8*1.89
            n=max(2,round(remaining/1.91))
            fence((s*(start+8*1.89+.327),front+.162,h),0 if s==1 else pi,n,False,(remaining-.327)/n)
            fence((s*6.72,front+.162,h),0 if s==1 else pi,6,False,1.954)
            p=(s*(w/2-.177),front+.528,h)
            fence(p,pi/2,8,s==1)
            length=d-16.06
            n=round(length/1.92)
            fence((p[0],front+16.003,h),pi/2,n,False,length/n)
            for j in range(4):
                L.put(4,(s*(8.56+j*10.358),front-.002,h-.478))
            for j in range(10):
                x=s*(w/2-.096)
                m.extend(drain().move((x,front+2.751+j*5.727,h-.395),rot(s*pi/2)))
        L.back('AxialLandings'+str(floor+1),m,collision='walkable')
    wall=Model()
    wall.box((0,40,5.916),(194,2.317,11.832),'RED',.05)
    for j in range(4):wall.box((0,40,11.841+j*.186),(194,3.288-.384*j,.212),'TILE',.017)
    L.back('VermilionEnclosure',wall)
    L.slab('HallGoldBricks',(0,0,8.149),60.98,33.991,'BRICK',.044)
def timbers(L):
    # Count the six gilded shafts once, inside the 10 by 4 interior.
    for i,x in enumerate(X):
        for j,y in enumerate(Y):
            outer=i in (0,11) or j in (0,5)
            kind=7 if outer else (9 if i in (5,6) and j in (2,3,4) else 8)
            L.put(kind,(x,y,8.13),axis_index=[i,j])
    trim=Model()
    for h in range(2):
        xs,ys=(X[1:-1],Y[1:-1]) if h else (X,Y)
        ring=[(x,ys[0]) for x in xs[:-1]]+[(xs[-1],y) for y in ys[:-1]]+[(x,ys[-1]) for x in xs[:0:-1]]+[(xs[0],y) for y in ys[:0:-1]]
        z=8.13+(10.738 if h else 5.981)
        for idx,(p,q) in enumerate(zip(ring,ring[1:]+ring[:1])):
            x,y=p
            dx,dy=np.subtract(q,p)
            angle=atan2(dy,dx)
            width=round(hypot(dx,dy),3)
            corner=x in (xs[0],xs[-1]) and y in (ys[0],ys[-1])
            L.put(10,(x,y,z+.768),angle,'B' if corner else 'A',tier=h+1)
            mid=(x+dx/2,y+dy/2,z)
            L.put(11,mid,angle,chr(65+spans.index(width)),tier=h+1)
            b=Model()
            b.box((0,.067,-.111),(width,.54,.19),'RED',.006)
            b.box((0,-.182,-.06),(width,.108,.064),'GOLD',.006)
            b.box((0,.128,1.292),(width,.243,1.107),'BLUE')
            b.box((0,-.675,1.981),(width,.64,.183),'HEXI')
            b.box((0,-1.327,1.982),(width,.887,.221),'RED')
            for j in range(max(2,round(width/.357))):
                n=round(width/.357)
                b.bar(((j+.5)*width/n-width*.5,-.73,2.123),((j+.5)*width/n-width*.5,-3.891,1.779),.18,.172,'JADE',0,(1,0,0))
            trim.extend(b.move(mid,rot(angle)))
        # The upper drum closes behind the second painted register.
        if h:
            for s in pair:
                trim.box((0,s*12.777,18.409),(52.665,.33,2.73),'RED')
                trim.box((s*26.164,0,18.409),(.361,25.451,2.73),'RED')
    L.back('PaintedRafterBeds',trim)
    gate0=gate(True)
    enclosure=Model()
    for s in pair:
        for j in range(4):
            xc=s*(7.01+5.55*j)
            for offset in pair:
                x=xc+offset*1.281
                L.put(12,(x,-13.122,8.32))
                L.back('RearLattice',gate0,(x,13.122,8.32),pi)
        L.put(12,(s*3.016,-13.122,8.32))
        for j in range(10):L.back('RearLattice',gate0,(s*26.446,(j-4.5)*2.574,8.32),s*pi/2)
        if s>0:
            for j in range(3):L.back('RearLattice',gate0,((j-1)*2.587,13.122,8.32),pi)
        for z,h,k in [(8.236,.185,'HM'),(13.128,.319,'RED'),(13.568,.558,'POLY'),(14.15,.685,'HEXI'),(15.754,2.564,'RED')]:
            enclosure.box((0,s*13.03,z),(52.858,.357,h),k)
            enclosure.box((s*26.46,0,z),(.347,26.161,h),k)
        for j in range(121):
            x=(j-60)*.432
            enclosure.box((x,s*13.247,13.62),(.052,.084,.565),'RED')
    L.back('Clerestory',enclosure)
    upper=Model()
    for s in pair:
        upper.box((0,s*12.81,18.333),(52.67,.238,3.12),'RED')
        for j in range(-9,10):
            x=2.731*j
            upper.box((x,s*12.649,18.701),(2.466,.122,1.559),'POLY',.014)
    L.back('UpperRegister',upper)
    L.put(27,(0,-17.226,18.163))
    board=Model()
    for s in pair:
        board.box((s*.578,-15.109,19.328),(.095,4.28,.127),'RED',.009)
        board.cyl((s*.617,-17.092,20.054),(s*.617,-16.905,20.803),.066,'RED')
    L.back('PlaqueBraces',board)
def court(L):
    m=Model()
    for s in pair:
        for i,y in [(18,-26.12),(19,-29.92)]:
            x=s*6.871
            m.box((x,y,8.356),(1.942,1.428,.447),HM,.028)
            for z in [8.199,8.562]:m.box((x,y,z),(2.01,1.518,.135),HM,.023)
            L.put(i,(x,y,8.63),0 if s==1 else pi)
        for j in range(9):
            x=s*(10.612+3.966*j)
            y=-32.64 if j!=3 else -30.109
            m.turn((x,y,8.13),[(0,.816),(.104,.832),(.172,.687),(.229,.702)],HM,16)
            L.put(20,(x,y,8.359),pi/3*j)
        L.put(24,(s*16.831,-23.078,8.13),0,'A' if s<0 else 'B')
    L.back('BronzePlinths',m)
def chamber(L):
    m=Model()
    for z,w,d,h,k in [(0,8.4,5.6,.144,'OAK'),(.144,8.268,5.44,.244,'RED'),(.388,8.4,5.6,.117,'GOLD'),(.505,8.063,5.34,.923,'RED'),(1.428,8.4,5.6,.155,'GOLD'),(1.583,8.4,5.6,.067,'OAK')]:
        m.box((0,2.431,8.15+z+h/2),(w,d,h),k,.017)
    for j in range(14):
        x=(j-6.5)*.56
        border(m,x,-.277,9.125,.532,.712,.048,.056,'GOLD')
        rosette(m,(x,-.316,9.121),.171,'GOLD',10)
    for j in range(9):
        h=1.65*(j+1)/9
        y=-3.269+(j+.5)*.323
        m.box((0,y,8.15+h/2),(3.491,.325,h),'RED',.009)
        m.box((0,y,8.15+h+.011),(3.387,.326,.022),'RUG',.003)
        for s in pair:m.box((s*1.542,y,8.15+h+.027),(.042,.326,.015),'BROCADE')
    for s in pair:
        for j in range(5):
            x=s*1.845
            y=-3.231+.719*j
            z=8.155+.411*j
            m.turn((x,y,z),[(0,.108),(.114,.117),(.177,.082),(.811,.068),(.874,.096),(.917,.072)],'RED',14)
            m.ball((x,y,z+.956),.081,'GOLD',12)
        for z in [.351,.777]:m.bar((s*1.845,-3.22,8.15+z),(s*1.845,-.356,9.8+z),.124,.105,'GOLD',.009,(1,0,0))
        for j in range(7):
            y=-.382+j*.863
            m.turn((s*3.775,y,9.794),[(0,.113),(.101,.124),(.171,.086),(.851,.071),(.907,.136),(.957,.082)],'RED',14)
            m.ball((s*3.775,y,10.788),.097,'GOLD',14)
        for z in [10.114,10.625]:m.box((s*3.775,2.186,z),(.13,5.45,.119),'GOLD',.014)
    m.box((0,1.77,9.813),(4.524,4.17,.026),'RUG')
    rim(m,(0,1.77,9.832),4.349,4.018,.055,.012,'BROCADE')
    L.back('Dais',m,collision='walkable')
    L.put(21,(0,1.994,9.83))
    L.put(22,(0,3.059,9.83))
    L.put(23,(0,1.994,20.493))
    # The rear inscription is right-to-left. The exterior name tablet is vertical.
    sign=Model()
    sign.box((0,0,.56),(4.1,.092,1.12),'TABLET')
    border(sign,0,-.036,.56,4.336,1.346,.124,.181,'GOLD')
    border(sign,0,.049,.56,4.661,1.668,.183,.238,'DRAGON')
    L.back('JianJiSuiYou',sign,(0,4.922,14.043))
    canopy=Model()
    canopy.box((0,5.246,14.672),(8.456,.43,3.565),'POLY')
    for s in pair:
        for y in [-5.605,5.605]:
            canopy.box((s*15.322,y,18.111),(21.818,.636,.996),'HEXI')
        for j in range(2):
            canopy.box((s*4.193,1.04,18.64+j*.525),(.623,10.28,.501),'HEXI')
            canopy.box((0,s*3.91+1.883,18.64+j*.525),(8.422,.623,.501),'HEXI')
    canopy.box((0,0,20.754),(52.683,25.777,.31),'BLUE')
    for j in range(-13,14):
        canopy.box((j*1.914,0,20.495),(.117,25.612,.252),'POLY')
    for j in range(-6,7):
        canopy.box((0,j*1.918,20.501),(52.31,.134,.257),'POLY')
    for j in range(-4,5):
        for k in range(-4,5):
            x,y=1.914*(j+.5),1.918*(k+.5)
            rim(canopy,(x,y,20.547),1.606,1.607,.046,.076,'GOLD')
            canopy.turn((x,y,20.459),[(0,.451),(.109,.491)],'DRAGON',12)
    for j in [-1,1]:
        for x in [-1,1]:
            for y in (5.259,9.731):canopy.box((x*(1.919+j*.996),y,12.948),(1.911,.226,8.649),'DRAGON')
    L.back('PaintedCoffers',canopy)
    for s in pair:
        for j in range(4):
            if j<2:L.put(25,(s*(2.619+.609*j),.543,9.813))
            else:L.put(25,(s*(2.423+.583*(j-2)),-3.772,8.149))
        for j in range(2):L.put(26,(s*(1.497+.751*j),1.333-.201*j,9.831),0,'A' if j==0 else 'B')
def palace(L):
    L.scene='Taihe'
    terraces(L)
    timbers(L)
    roof(L,True)
    court(L)
    chamber(L)
    L.finish({'Taihe':(0,-64,0)},grid_m=dict(u=X,v=Y),levels_m=[0,2.71,5.42,8.13],roof_m=profiles,
             checkpoints_m={'MoonTerrace':[0,-31,8.13],'Inside':[0,-8.61,8.15],'Dais':[0,.377,9.83]})
