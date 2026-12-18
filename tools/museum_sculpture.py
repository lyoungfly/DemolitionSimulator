"""Draped and reclining figures in the tympanum. Four carved cavalry metopes."""
from museum_export import *
from museum_exhibits import surface
K='LS'
def statue(pose):
    m=Model()
    def limb(a,b,r,t):
        a,b=vec(a),vec(b)
        m.tube([a+(b-a)*i for i in [0,.12,.38,.72,1]],[r*.78,r,r*.94,t*1.11,t],K,12)
        m.ball(b,t,K,12)
    lean=[.08,-.16,.13,.23,-.09,.16][pose%6]
    seat=pose in [2,3]
    hip=.369 if seat else .513
    m.turn((0,0,hip),[(-.053,.08,.07,0,0),(.029,.113,.078,0,0),(.082,.089,.059,lean*.31,0),(.145,.118,.083,lean*.56,-.003),(.208,.132,.072,lean*.78,0),(.25,.073,.064,lean*.83,.002),(.265,.038,.041,lean*.89,0)],K,26)
    head=vec((lean*.91,-.013,hip+.339))
    m.ball(head,(.061,.064,.083),K,24,rot(-lean,'Y'))
    m.ball(head+[.006,-.041,-.019],(.042,.033,.047),K,18)
    m.ball(head+[.008,-.076,-.008],(.011,.018,.019),K,12)
    m.ball(head+[0,.018,.034],(.07,.061,.061),K,18,rough=.036)
    m.cyl((lean*.77,0,hip+.221),head,.042,K)
    for j in range(11):
        a=j*tau/11
        m.ball(head+[.053*cos(a),.011+.052*sin(a),.04+.015*cos(3*a)],(.017,.019,.023),K,10)
    for s in (-1,1):
        shoulder=vec((lean*.68+s*.115,0,hip+.201))
        m.ball(shoulder,(.056,.059,.053),K,14)
        if pose==0 and s==1:elbow,hand=(.259,0,.811),(.271,-.019,.973)
        elif pose in [2,5] and s==-1:elbow,hand=(-.233,-.011,hip+.067),(-.352,-.057,hip+.139)
        elif pose==3 and s==1:elbow,hand=(.315,-.041,hip+.115),(.232,-.123,hip+.252)
        elif pose==4 and s==-1:elbow,hand=(-.273,-.045,.765),(-.301,-.066,.901)
        else:elbow,hand=(s*.179+lean*.52,-.057,hip+.073),(s*.071+lean*.41,-.124,hip+.013)
        limb(shoulder,elbow,.045,.03)
        limb(elbow,hand,.035,.021)
        m.ball(hand,(.027,.025,.04),K,12)
        knee=(s*.109+lean*.21,-.14 if seat else -.029*s,.293 if seat else .266)
        ankle=(s*.164+lean*.12,-.11 if seat else .03*s,.058)
        limb((s*.061,0,hip),knee,.079,.052)
        limb(knee,ankle,.054,.027)
        m.ball(vec(ankle)+[0,-.038,-.027],(.039,.079,.032),K,12)
    # Pleats follow the pelvis, knees, and spread of the hem.
    a=np.arange(64)*tau/64
    rings=[]
    for t in np.linspace(0,1,22):
        wave=.012*np.sin(13*a+.74*np.sin(4*t+2*a))+.006*np.cos(8*a+t*7)
        r=.108+.068*(1-t)+wave+.038*np.exp(-((t-.44)/.19)**2)
        cy=-.116*sin(pi*t) if seat else .016*cos(t*4)
        h=.059+(hip+.056-.059)*t
        rings.append(np.stack([r*np.sin(a)+lean*.22*t,cy-(r*.577+wave*.69)*np.cos(a),h+.014*np.sin(4*a)*(1-t)],1))
    m.rings(rings,K,True)
    for i in range(5):
        y=-.081-.006*i
        m.tube([(lean*.7-.095,y+.05,hip+.233-i*.018),(lean*.45-.056,y,hip+.17-i*.018),(.045,y,hip+.102-i*.009),(.105,y+.027,hip+.054-i*.009)],.009,K,8)
    if pose==0:
        m.cyl((.272,-.02,.041),(.272,-.02,1.047),.011,K)
        m.ball((.272,-.02,1.05),(.019,.023,.042),'GOLD')
        for j in range(7):
            m.ball((.273+.049*sin(j*.77),-.031,.984+.038*cos(j*.77)),(.012,.015,.021),'GOLD',10)
    return m
def pediment_group(index):
    m=Model()
    center=(index-2)*7.2
    m.box((0,0,.046),(7.2,.696,.092),K,.018)
    if index==2:
        choices=[(-2.87,2),(-1.57,4),(0,0),(1.58,1),(2.818,3)]
    elif index in [1,3]:
        choices=[(-2.841,2),(-1.427,1),(.053,3),(1.462,5),(2.856,2)]
    else:choices=[(-2.562,2),(-1.223,1),(.151,3),(1.613,2),(2.822,1)]
    for i,(x,pose) in enumerate(choices):
        if index>2:x=-x
        if index==4:pose=(pose+1)%6
        g=statue(pose)
        a=abs(center+x)
        h=(3.716-.221*a)
        if a>13.45:
            # Reclining outer figures diminish with the slope.
            g=g.move(R=rot((1 if center<0 else -1)*1.014,'Y'))
            h=max(.134,h)
        w=min(1.512 if a>12 else 1.401,max(.52,h*.65))
        g=g.fit((w,min(.662,.24+h*.21),max(.107,h)))
        m.extend(g.move((x,.028*sin(3*i),.091),s=[1 if index<3 else -1,1,1]))
    return m
def relief(number):
    # Smooth unions of elliptical carved volumes over one continuously closed tablet.
    X,Z=np.meshgrid(np.linspace(0,1.5,319),np.linspace(0,1,213))
    H=np.zeros_like(X)
    def oval(x,z,rx,rz,angle,depth,base=0):
        nonlocal H
        a=(X-x)*cos(angle)+(Z-z)*sin(angle)
        b=(Z-z)*cos(angle)-(X-x)*sin(angle)
        v=1-(a/rx)**2-(b/rz)**2
        data=np.where(v>0,base*np.minimum(1,v*8)+depth*np.sqrt(np.maximum(v,0)),0)
        H=np.maximum(data,H)
    def muscle(p,q,w,d,b=0):
        x,z=p
        a,c=q
        oval((x+a)/2,(z+c)/2,hypot(a-x,c-z)*.55+w*.37,w,atan2(c-z,a-x),d,b)
    def line(p,q,w,d):
        muscle(p,q,w,.004,d)
    def horse(o,variant):
        t=variant
        raise_head=[0,.048,-.037,.018][t]
        up=t in [1,3]
        def P(x,z):return (o+x,z)
        # Torso, quarters, gaskins, hooves and whipping tail.
        pc=P(.093,.44)
        oval(*pc,.29,.135,-.1,.036,.009)
        oval(*P(.264,.428),.131,.139,.38,.035,.008)
        oval(*P(-.083,.491),.117,.155,-.43,.039,.009)
        for side in [-1,1]:
            x=.243+side*.037
            a,b,c=P(x,.443),P(x-.034+side*.061,.251),P(.34+side*.07,.165)
            foot=P(.24+side*.123,.048+.057*(side+1))
            muscle(a,b,.066,.025,.015)
            muscle(b,c,.029,.019,.011)
            muscle(c,foot,.017,.014,.008)
            oval(*foot,.034,.018,.07,.026)
            joint=P(-.249-side*.036,.515 if up else .344+.055*side)
            hoof=P(-.348+.04*side,.311+.113*side if up else .101+.06*side)
            muscle(P(-.058,.502),joint,.043,.031,.016)
            muscle(joint,hoof,.022,.021,.009)
            oval(*hoof,.036,.024,-.25,.026)
        for i in range(6):
            muscle(P(.313,.491),P(.461+.012*i,.298+.025*i),.016,.021,.009)
        muscle(P(-.063,.489),P(-.192,.76+raise_head),.101,.038,.012)
        oval(*P(-.223,.757+raise_head),.09,.076,.4,.034,.013)
        muscle(P(-.223,.749+raise_head),P(-.342,.663+raise_head),.049,.042,.013)
        oval(*P(-.352,.659+raise_head),.044,.038,.34,.031,.013)
        for i in range(2):oval(*P(-.161-.034*i,.835+raise_head),.012,.041,.44-.46*i,.038)
        for i in range(17):
            z=.796+raise_head-i*.014
            x=-.168+i*.007
            muscle(P(x,z),P(x+.081,z-.033),.009,.016,.035)
        oval(*P(-.248,.754+raise_head),.015,.011,.25,.018,.047)
        for i in range(2):line(P(-.308,.672+raise_head-.015*i),P(.058,.621-.021*i),.0045,.042)
        # Seated rider with raised reins, mantle folds, jaw and curls.
        lean=[.042,-.036,.077,.011][t]
        hip=P(.141,.591)
        shoulder=P(.116+lean,.799)
        muscle(hip,shoulder,.073,.032,.019)
        oval(*P(.128+lean,.768),.083,.062,.27,.031,.024)
        neck=P(.112+lean,.868)
        muscle(shoulder,neck,.029,.031,.014)
        oval(*P(.105+lean,.896),.048,.062,-.22,.038,.017)
        oval(*P(.062+lean,.885),.017,.026,.42,.028,.019)
        for i in range(9):
            a=i*.4
            oval(*P(.11+lean+.041*cos(a),.916+.033*sin(a)),.014,.015,a,.022,.032)
        for i in range(6):
            muscle(P(.149+lean,.816-i*.009),P(.329+.017*i,.667+.023*i),.012,.024,.011)
        knee=P(-.015+.019*t,.455)
        foot=P(-.087+.039*t,.254+.03*t)
        muscle(hip,knee,.05,.025,.036)
        muscle(knee,foot,.03,.023,.033)
        muscle(foot,P(foot[0]-o-.066,foot[1]-.009),.02,.028,.023)
        for i in range(4):line(P(.058+i*.028,.575),P(.172+i*.018,.497),.009,.054)
        elbow=P(.034+lean,.68)
        muscle(shoulder,elbow,.03,.023,.027)
        muscle(elbow,P(-.089,.65+raise_head),.022,.025,.03)
        arm=P(.226+lean,.822 if up else .676)
        muscle(shoulder,arm,.03,.026,.026)
        muscle(arm,P(.265+lean,.908 if up else .614),.02,.024,.022)
    horse(.351,number)
    horse(1.079,(number+1)%4)
    for z in [.016,.984]:oval(.75,z,.796,.014,0,.013)
    for _ in range(2):H=(H*4+np.roll(H,1,0)+np.roll(H,-1,0)+np.roll(H,1,1)+np.roll(H,-1,1))/8
    H+=.0016*np.sin(39*X+16*Z)*np.sin(61*Z-11*X)+.00089*np.cos(121*X+74*Z)
    H=.07*(H-H.min())/np.ptp(H)
    return surface(np.stack([X-.75,-.15-H,Z],2),0.,'MA')
def sculptures():
    for i in range(5):export(6,pediment_group(i),chr(65+i),n=5,axis=0)
    for i in range(4):export(15,relief(i),chr(65+i),n=6,axis=0,pivot='back_lower')
