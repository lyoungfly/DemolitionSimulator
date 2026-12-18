"""Additional site models for build_upgrade_b.py, evaluated inside the Blender scene builder."""
def washington():
    def grade(y):
        f=min(1.,max(0.,(y+.9)/13.91))
        return 2.948*f*f*(3-2*f)
    for s in both:
        for x,y,z in [(32,-16,0),(35,-26,0),(32,-6,0),(35,20,2.95),(32,25,2.95),(36,33,2.95),(38,10,0),(44,15,2.95),(51,-18,0)]:
            put('WH',seed.choice(('Magnolia','Oak','Elm')),(s*x,y,grade(y)),U(0,tau),U(.98,1.38))
        for i in range(16):
            for x,y,z in [(10+i*1.38,-15.9,0),(10+i*1.38,17.1,2.95),(5.8+i*1.37,-27+.009*i*i,0)]:
                put('WH','Yew',(s*x,y,z),0,(1,1,U(.97,1.1)))
                for _ in range(13):put('WH','Tuft',(s*x+U(-.72,.72),y+U(-.76,.76),z),U(0,tau),U(.55,1.16))
        for j in range(3):
            for i in range(32):
                x=U(45,53)+j*12;y=-60+4.27*i+U(-2,2)
                put('WH',seed.choice(('Magnolia','Oak','Elm')) if j==0 else 'Copse',(s*x,y,grade(y)-.095),U(0,tau),U(.88,1.67))
        for j in range(52):
            x=U(-88,88); y=s*U(71,97)
            put('WH','Copse',(x,y,2.89 if s>0 else -.06),U(0,tau),U(.91,1.53))
    m=Model()
    for y,z,sz in [(-35.9,0,1),(38.,2.95,.71)]:
        for j in range(115):
            a=j*tau/115
            for k in range(2):
                r=sz*(4.12+.45*k)
                pos=(r*cos(a),y+r*sin(a),z+.061)
                put('WH',('Roses','Tulips','Jonquils')[(k+j//14)%3],pos,a,U(.75,1.14)*sz)
                for _ in range(3):put('WH','Tuft',(pos[0]+U(-.5,.5),pos[1]+U(-.51,.51),z),a,U(.62,1.23))
        # Low droplets and an open crown of mist. The translucent shader changes with view angle.
        for j in range(97):
            a=U(0,tau);r=U(.19,1.73)*sz
            m.ball((r*cos(a),y+r*sin(a),z+(.48+.62*U(0,1)**3)*sz),U(.017,.068)*sz,'MIST',6)
        for j in range(173):
            a=tau*j/173
            x=35*cos(a); yy=y+17*sin(a)
            t=atan2(17*cos(a),-35*sin(a))
            w=hypot(35*sin(a),17*cos(a))*tau/173
            m.box((x,yy,z+.015),(w*1.32,4.29,.034),'QUARRY',0,rot(t))
            for s in both:m.box((x-2.17*s*sin(t),yy+2.17*s*cos(t),z+.049),(w*1.28,.144,.131),'GR',0,rot(t))
    save('GardenWalk',m);put('WH','GardenWalk')
    m=Model()
    for s in both:
        for j in range(18):
            x=s*(3.2+2.03*j)
            for y,z in [(-61,0),(65,2.95)]:
                m.cyl((x,y,z),(x,y,z+1.84),.074,'IR',7)
                for k in range(11):
                    xx=x+k*.184*s
                    m.cyl((xx,y,z),(xx,y,z+1.63),.02,'IR',5)
                for h in (.33,1.51):m.box((x+s,y,z+h),(2.04,.06,.062),'PA')
    save('ParkFence',m);put('WH','ParkFence')
    # Shadow boxes measured from each sash. False windows above the first floor
    # have a solid old backing, so their reveal is recessed from the outer trim.
    m=Model()
    def reveal(p,a,h,depth,width=1.39):
        b=Model()
        b.box((0,depth,h/2),(width,.014,h),'PANE')
        for s in both:
            for k in range(6):
                x=s*(width*.48-k*.048)
                b.box((x,depth-.019-.009*cos(k*2.81),h*.505),(.052,.012,h*.981),('DRAPE' if k%2 else 'LINER'))
        b.box((0,depth-.022,h-.092),(width,.047,.18),'DRAPE')
        m.extend(b.move(p,rot(a)))
    for x,y,a in [(j*3.414,13.03,pi) for j in range(-7,8)]+[(s*(9.079+(j+.5)*4.1315),-13.03,0) for j in range(4) for s in both]+[(5.77*sin(j*pi/5),-14.235-5.77*cos(j*pi/5),j*pi/5) for j in range(-2,3)]:
        reveal((x,y,4.568),a,2.55,.38,1.34)
        reveal((x,y,10.564),a,2.55,-.014)
        if y==-13.03:reveal((x,y,.396),a,2.08,-.027)
    for s in both:
        for j in range(7):
            for z in [4.54,10.54]:reveal((s*25.605,(j-3)*3.523,z),s*pi/2,2.55,-.012)
    for j in [-1,0,1]:
        a=j*.687
        reveal((9.003*sin(a),-14.235-9.003*cos(a),.191),a,2.02,-.018,1.93)
    save('Curtains',m);put('WH','Curtains')
def palace():
    def roof(b,w,d,h,rise,peak=False):
        # Swept eaves: several nested rings give the slopes a shallow concave profile.
        n=22;nx=24
        def course(t):
            pts=[]
            for j in range(4):
                for i in range(nx):
                    f=i/nx*2-1
                    a,b=((f,-1),(1,f),(-f,1),(-1,-f))[j]
                    x=a*(w*(1-t)+(.12 if peak else max(.52,w-d)*t))
                    y=b*(d*(1-t)+.14*t)
                    z=h+rise*t**1.58+min(.14*d,1.3)*abs(f)**5*(1-t)**2
                    pts.append([x,y,z])
            return np.array(pts)
        ring0=course(0)
        b.rings([ring0-[0,0,.26],ring0]+[course(t) for t in [.22,.49,.74,.97,1]],'TILE')
        for t in range(0,len(ring0),nx):
            corner=[course(u)[t] for u in (0,.19,.41,.68,.94,1)]
            b.tube([corner[0]*[1.021,1.021,1]+[0,0,.72]]+corner,.135,'TILE',8)
            for j in (0,1):b.tube([p-[0,0,.15+j*.17] for p in ring0[np.arange(t,t+nx+1)%len(ring0)]],.085,('GOLD','RED')[j],7)
        if peak:
            b.turn((0,0,h+rise),[(0,.48),(.43,.42),(.9,.239),(1.14,.46),(1.66,.09),(2.08,.015)],'GOLD',12)
        else:
            for s in both:b.cyl((s*(w-d),0,h+rise),(s*(w-d+.29),0,h+rise+.94),.242,'TILE',8,.09)
            b.cyl((d-w,0,h+rise),(w-d,0,h+rise),.239,'TILE',10)
    m=Model()
    m.box((0,0,3.41),(10.02,1.81,6.94),'RED')
    m.box((0,0,.57),(10.06,2.02,1.19),'GR')
    m.box((0,0,6.84),(10.12,2.16,.34),'RED')
    m.rings([[(-5,-a,z),(5,-a,z),(5,a,z),(-5,a,z)] for z,a in [(6.96,1.54),(7.33,1.16),(8.12,.22)]],'TILE')
    m.box((0,0,8.22),(10.02,.36,.21),'TILE')
    for j in range(34):
        x=-4.93+.297*j
        for s in both:m.cyl((x,s*1.57,6.99),(x,s*.07,8.17),.079,'TILE',6)
    save('VermilionWall',m)
    for s in both:
        for i in range(22):
            put('FC','VermilionWall',((i-10.5)*10,-138 if s<0 else 64,0))
            put('FC','VermilionWall',(s*106,-137+10*i,0),pi/2)
        for i in range(46):
            put('FC','Cypress',(s*U(109,138),U(-146,98),0),U(0,tau),U(.74,1.67))
        for j in range(46):
            put('FC','Cypress',(U(-128,128),U(69,103) if s>0 else U(-166,-141),0),U(0,tau),U(.82,1.55))
    for label,w,d,h,k in [('Gallery',13.4,5.34,7.1,0),('Gate',27,10.31,12.3,1),('Zhonghe',14.9,14.9,13.65,2),('Tower',10.83,8.43,16.67,3)]:
        m=Model()
        m.box((0,0,.818),(w*2.08,d*2.19,1.64),'HM',.12)
        m.box((0,0,h/2+.42),(w*1.63,d*1.28,h-.85),'RED')
        for s in both:
            for x in np.linspace(-w*.86,w*.86,int(w/1.5)+1):
                m.cyl((x,s*d*.77,1.53),(x,s*d*.77,h),.268,'RED',9)
                m.box((x,s*d*.649,h*.55),(2.21,.24,h*.44),'INK')
                m.box((x,s*d*.738,h-.77),(2.76,.34,.64),'HEXI')
                m.box((x,s*d*.81,h-.24),(1.09,.88,.51),'JADE')
                for a in [-.81,-.27,.27,.81]:m.box((x+a,s*d*.689,h*.55),(.09,.12,h*.45),'RED')
        roof(m,w,d,h,d*.49,k==2)
        if k in [1,3]:
            m.box((0,0,h+2.26),(1.42*w,1.23*d,4.715),'RED')
            roof(m,w*.852,d*.77,h+4.5,d*.64)
        if k==3:
            m.box((0,0,h+7.54),(.76*w,.81*d,3.8),'RED')
            roof(m,w*.66,d*.65,h+9.1,4.72,True)
        save(label,m)
    for s in both:
        for j in range(7):put('FC','Gallery',(s*89.6,-112+27*j,0),s*pi/2)
        for y in [-137,65]:put('FC','Tower',(s*104,y,0),pi/4*s)
    put('FC','Gate',(0,-124,0))
    put('FC','Zhonghe',(0,54.,0))
    for s in both:
        for j in range(3):put('FC','Gallery',(s*(31+j*27),53,0))
    m=Model()
    for s in both:
        for j in range(13):
            y=-64-5.59*j
            m.box((s*4.72,y,.007),(.21,5.58,.012),'HM')
            m.box((s*5.19,y,.008),(.62,5.58,.014),'GR')
    save('ImperialWalk',m);put('FC','ImperialWalk')
def build_site():
    vegetation();industrial();terrain();london();washington();palace()
    for c,groups in scene.items():
        for key,placements in groups.items():
            for x,y,z,a,sx,sy,sz in placements:
                obj=bpy.data.objects.new(key,bpy.data.meshes[key])
                obj.location=(x,y,z);obj.rotation_euler.z=radians(a);obj.scale=(sx,sy,sz)
                coll[c].objects.link(obj)
    for name in ('LiftTower','LiftBed'):
        obj=bpy.data.objects.new(name,bpy.data.meshes[name]);coll['Equipment'].objects.link(obj)
    write(B/'sites.json',dict(models=models,sites=scene,version=bpy.app.version_string))
    bpy.ops.wm.save_as_mainfile(filepath=str(B/'Surroundings.blend'),compress=True)
    print('DSB_BLENDER_PASS',len(models),sum(len(group) for sites in scene.values() for group in sites.values()),flush=True)
build_site()
