"""Blender 5.1. +Y travel. Pitch is +X locally, yaw about the slew-ring Z."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from geometry import *
out=EX/'Equipment'
Y,S,D,E,R,L='YEL','STEEL','DARK','EDGE','RUB','LEATHER'
def pair():return (-1,1)
def bolt(m,x,y,z,r=.025,mat=E):
    m.cyl((x,y,z),(x+copysign(r*.53,x),y,z),r,mat,6,flat=True)
def axle(m,p,w,r=.11):
    y,z=p
    m.cyl((-w,y,z),(w,y,z),r,S,32)
    for s in pair():
        m.cyl((w*s,y,z),((w+.022)*s,y,z),r*.8,E,32)
        bolt(m,s*(w+.022),y,z,.47*r,S)
def piston(m,x,a,b,width=.077):
    a=vec((x,*a))
    b=vec((x,*b))
    at=lambda t:a+(b-a)*t
    m.cyl(a,b,width*.67,E)
    m.cyl(at(.03),at(.62),width*1.16,Y)
    for i in [.05,.16,.56,.61]:
        m.cyl(at(i-.011),at(i+.011),width*1.28,D)
    for p in (a,b):
        m.cyl(p-[width,0,0],p+[width,0,0],width*1.24,Y)
        bolt(m,x+copysign(width,x),p[1],p[2],width*.69)
    m.tube([a+[0,0,width],at(.08)+[0,-.02,width*1.55],at(.35)+[0,-.02,width*1.49],at(.55)+[0,0,width*1.42]],.012,S)
def tools():
    m=Model()
    for side in pair():
        g=Model()
        g.turn(O,[(0,.049,.035),(.012,.051,.036),(.046,.042,.034),(.078,.055,.041),(.124,.06,.042),(.161,.053,.033),(.172,.035,.022)],R,32)
        for h,r,mat in [(.003,.052,D),(.011,.053,Y),(.016,.053,D),(.038,.05,L),(.045,.05,D)]:
            g.turn(O,[(h,r,.038),(h+.005,r,.038)],mat)
        g.ball((0,-.029,.096),(.054,.02,.055),L,24)
        g.box((0,-.045,.093),(.074,.013,.059),D,.006)
        for z in [.076,.087,.098,.109]:
            g.box((0,-.053,z),(.055,.005,.004),Y,.001,rot(.13,'Y'))
        for i in range(4):
            x=(i-1.5)*.027
            h=.164-.005*(i-1)**2
            g.tube([(x,-.02,h-.035),(x,-.019,h-.009),(x,-.003,h+.006),(x,.026,h+.004),(x,.044,h-.016),(x,.037,h-.04),(x,.024,h-.044)],[.015,.016,.016,.016,.014,.013,.011],L,14)
            g.ball((x,-.02,h-.002),(.013,.018,.019),S,16)
            g.box((x,-.036,h-.002),(.015,.005,.018),E,.002)
            for yy in [.007,.023]:
                g.cyl((x,yy,h+.005),(x,yy+.003,h+.005),.0168,D,16)
        g.tube([(-.036,.005,.082),(-.057,.021,.103),(-.054,.041,.119),(-.029,.055,.13),(-.005,.055,.129)],[.023,.021,.019,.016,.012],L,16)
        g.ball((-.046,.044,.122),(.019,.013,.016),D)
        for i in pair():
            g.tube([(i*.033,-.025,.052),(i*.041,-.036,.076),(i*.039,-.037,.12),(i*.03,-.033,.136)],.0026,Y)
        m.extend(g.move((side*.098,0,0),rot(side*.12),[side,1,1]))
    yield 'FistGlove',m
    for iron in (False,True):
        m=Model()
        h=.87 if iron else .54
        m.turn(O,[(0,.022),(.012,.027),(.026,.026),(.065,.021),(.24,.019),(.28,.021),(h-.18,.016),(h-.07,.023),(h+.078,.024)],'ASH' if not iron else 'OAK',32)
        for i in range(19 if iron else 11):
            a=.034+i*.014
            m.turn((0,0,a),[(0,.0225),(.002,.024),(.011,.024),(.013,.023)],R if iron else L,24,rot(.075,'Y'))
        for z in [.017,.304 if iron else .192,h-.124,h-.11]:
            m.cyl((0,0,z),(0,0,z+.009),.026 if z<h-.13 else .030,S if iron else 'BR')
        if not iron:
            m.turn((0,0,h),[(-.177,.085),(-.169,.094),(-.15,.096),(.15,.096),(.169,.094),(.177,.085)],'ASH',8,rot(pi/2,'Y'),False,pi/8)
            for s in pair():
                for i,ma,r,b in [(.119,S,.101,.032),(.114,E,.102,.003),(.146,E,.102,.003)]:
                    m.turn((0,0,h),[(s*i,r),(s*(i+b),r)],ma,8,rot(pi/2,'Y'),False,pi/8)
                for j in range(8):
                    a=j*tau/8
                    m.ball((.135*s,.094*cos(a),h+.094*sin(a)),.0048,'BR',10)
                m.cyl((.177*s,0,h),(.178*s,0,h),.059,'OAK',8,flat=True)
        else:
            def octag(x,w,d):
                b=w*.40
                return [(x,y,h+z) for y,z in [(-w+b,-d),(w-b,-d),(w,-d+b),(w,d-b),(w-b,d),(-w+b,d),(-w,d-b),(-w,-d+b)]]
            m.rings([octag(x,w,w*1.06) for x,w in [(-.171,.062),(-.154,.068),(-.09,.053),(-.053,.063),(-.04,.07),(.04,.07),(.053,.063),(.09,.053),(.154,.068),(.171,.062)]],S)
            for s in pair():
                m.rings([octag(s*x,w,w*1.06) for x,w in [(.169,.062),(.174,.064),(.183,.056)]],E)
                m.box((0,.071*s,h),(.065,.005,.055),D,.002)
                for i in range(3):m.box((.017*(i-1),.074*s,h),(.008,.003,.028),Y,.001,rot(.36,'Y'))
            m.turn(O,[(h-.21,.022),(h-.195,.027),(h-.072,.031)],D,10)
            for i in range(8):m.cyl((0,0,h-.198+i*.015),(0,0,h-.193+i*.015),.031,S)
            for s in pair():
                for i in range(6):
                    m.cyl((s*(.139+.004*i),-.061-.001*i,h+.008), (s*(.144+.004*i),-.062-.001*i,h+.015+.002*i),.00069,E,6)
        yield ('IronSledgehammer' if iron else 'WoodenMallet'),m
def chassis():
    m=Model()
    m.box((0,0,.526),(2.04,2.9,.43),S,.085)
    for h,r,d,k in [(.706,1.01,.07,D),(.776,.90,.13,S),(.906,.93,.045,E),(.951,.87,.049,S)]:
        m.cyl((0,0,h),(0,0,h+d),r,k,64)
    for j in range(32):
        a=tau*j/32
        m.cyl((.954*cos(a),.954*sin(a),.775),(.954*cos(a),.954*sin(a),.804),.026,E,6,flat=True)
    for s in pair():
        x=1.105*s
        m.box((x,0,.435),(.47,3.19,.35),D,.08)
        for i in range(8):
            y=-1.24+i*.35
            m.cyl((x-.24,y,.245),(x+.24,y,.245),.168,S)
            bolt(m,x+.25*s,y,.245,.089)
        for y in [-1.55,1.55]:
            for w,r,key in [(.212,.376,S),(.23,.311,E),(.245,.279,D),(.26,.206,S),(.271,.113,E)]:
                m.cyl((x-w,y,.467),(x+w,y,.467),r,key,40)
            for j in range(16):
                a=j*pi/8
                if y<0:m.box((x,y+.393*cos(a),.467+.393*sin(a)),(.38,.068,.087),S,.01,rot(a,'X'))
                bolt(m,x+.252*s,y+.171*cos(a),.467+.171*sin(a),.019)
        # Equal arc-length shoes with grouser bars, pins and link plates.
        rr=.417
        length=6.2+tau*rr
        for j in range(56):
            t=j*length/56
            if t<3.1:y,z,a=-1.55+t,.467+rr,0
            elif t<3.1+pi*rr:
                a=-(t-3.1)/rr
                y,z=1.55-rr*sin(a),.467+rr*cos(a)
            elif t<6.2+pi*rr:y,z,a=1.55-(t-3.1-pi*rr),.467-rr,-pi
            else:
                a=-pi-(t-6.2-pi*rr)/rr
                y,z=-1.55-rr*sin(a),.467+rr*cos(a)
            A=rot(a,'X')
            p=vec((x,y,z))
            m.box(p,(.62,.151,.061),R,.012,A)
            m.box(p+A@[0,.01,.039],(.58,.037,.022),S,.005,A)
            for off in [-.25,.25]:
                m.box(p+A@[off,0,-.025],(.064,.146,.063),S,.008,A)
                m.cyl(p+A@[off-.039,.061,-.038],p+A@[off+.039,.061,-.038],.021,E,10)
    return m
def cab():
    m=Model()
    m.box((0,-.15,.155),(2.65,3.75,.31),D,.095)
    m.box((0,-.18,.34),(2.69,3.72,.17),Y,.055)
    m.box((0,-1.40,.85),(2.68,1.34,1.12),Y,.21)
    for z in [.622,.710]:m.box((0,-1.565,z),(2.718,1.018,.058),D,.028)
    for s in pair():
        m.box((s*1.336,-1.29,1.05),(.032,.66,.28),D,.014)
        for i in range(10):m.box((s*1.36,-1.56+i*.06,1.05),(.034,.021,.23),S,.005,rot(.14,'X'))
        m.box((s*.98,-2.07,.845),(.35,.04,.19),S,.018)
        m.box((s*.98,-2.095,.86),(.25,.023,.113),'RED',.01)
    m.box((.87,.244,.838),(.88,1.93,.849),Y,.078)
    m.box((.87,.24,1.273),(.77,1.8,.065),S,.028)
    m.cyl((.98,.86,1.29),(.98,.86,1.362),.111,D)
    for i in range(14):m.box((1.317,-.54+i*.087,.84),(.032,.04,.457),D,.008,rot(-.21,'X'))
    m.box((.36,-1.35,1.46),(1.21,.88,.155),D,.042)
    m.cyl((.677,-1.488,1.45),(.677,-1.488,1.986),.107,S)
    m.tube([(.677,-1.488,1.89),(.677,-1.488,2.116),(.677,-1.51,2.203),(.677,-1.614,2.248)],.068,D,24)
    for i in range(6):m.cyl((.677,-1.488,1.56+i*.055),(.677,-1.488,1.575+i*.055),.113,E)
    # ROPS cage with faceted windscreen, dashboard, controls and suspension seat.
    x=-.823
    m.box((x,.52,.51),(1.06,2.012,.225),Y,.052)
    outline=[(-.462,.59),(1.528,.59),(1.531,1.41),(1.232,2.373),(-.314,2.373),(-.462,2.123)]
    for s in pair():
        u=x+.501*s
        m.poly(outline,u-.01,u+.01,'GL',axis=0)
        for (a,b),(c,d) in zip(outline,outline[1:]+outline[:1]):m.bar((u,a,b),(u,c,d),.093,.096,D,.018)
        for y in [.185,1.03]:m.bar((u,y,.64),(u,y,2.359),.054,.047,D,.007)
        m.box((u,.52,1.193),(.055,1.89,.047),D,.008)
        m.box((u,.52,.814),(.065,1.93,.373),Y,.022)
        m.box((u+s*.04,.382,1.1),(.046,.18,.044),S,.01)
        m.tube([(u,1.1,2.25),(u+s*.256,1.09,2.23),(u+s*.272,1.089,2.05)],.018,D)
        m.box((u+s*.272,1.089,2.04),(.14,.079,.26),D,.031)
    for (a,b),(c,d) in zip(outline,outline[1:]+outline[:1]):
        m.bar((x,a,b),(x,c,d),.991,.017,'GL')
        m.box((x,a,b),(1.077,.093,.09),D,.018)
    m.box((x,.465,2.403),(1.187,1.855,.123),Y,.053)
    m.box((x,.465,2.477),(1.055,1.541,.058),D,.022)
    for xx in [-1.18,-.486]:
        m.box((xx,1.36,2.367),(.22,.159,.129),D,.025)
        m.box((xx,1.445,2.367),(.167,.025,.087),'PA',.01)
    m.cyl((x,.242,.625),(x,.242,.999),.162,S)
    for z,y,d,h in [(1.01,.282,.62,.167),(1.40,.018,.201,.768),(1.84,-.024,.197,.219)]:
        m.box((x,y,z),(.548,d,h),D,.067,rot(.13,'X'))
    for xx in [x-.327,x+.327]:
        m.box((xx,.28,1.145),(.13,.62,.156),R,.04)
        m.cyl((xx,.535,1.18),(xx,.61,1.414),.029,S)
        m.ball((xx,.61,1.42),(.04,.042,.073),D)
    m.box((x,1.318,.97),(.814,.227,.29),D,.035)
    m.box((x+.229,1.207,1.151),(.256,.065,.22),'GLAZE',.02)
    for s in pair():
        m.poly([(.05,.336),(.38,.839),(.718,.923),(1.16,.4)],s*.18-.045,s*.18+.045,Y,0)
    axle(m,(.61,.737),.279,.145)
    for j in range(3):
        m.box((-1.448,.604,.031+.144*j),(.292,.7,.051),S,.016)
    # Access rail, slotted step treads, windshield seals, wipers and vents.
    for z in [.064,.208,.352]:
        for j in range(9):m.box((-1.448,.325+j*.07,z),(.221,.025,.011),E,.003)
    for y in [.163,1.106]:
        m.tube([(-1.326,y,.452),(-1.451,y,.474),(-1.476,y,.571),(-1.476,y,1.162),(-1.464,y,1.242),(-1.336,y,1.266)],.022,S,12)
    for z in [1.008,1.322,2.118]:
        y=1.561-max(0,z-1.41)*.31
        m.box((x,y,z),(1.019,.045,.057),D,.009)
    for u in [x-.281,x+.216]:
        m.bar((u,1.581,1.327),(u+.217,1.411,1.98),.018,.021,S)
        m.bar((u+.138,1.489,1.721),(u+.247,1.337,2.202),.028,.026,R)
    for s in pair():
        m.box((s*1.345,-1.485,.498),(.036,.736,.156),D,.013)
        for i in range(5):m.box((s*1.367,-1.737+i*.129,.498),(.017,.062,.144),Y,.006,rot(-.417,'X'))
        for j in range(4):bolt(m,s*1.336,-1.661+j*.193,.805,.019)
    m.box((0,-2.074,1.019),(1.248,.052,.316),D,.021)
    for i in range(9):m.box((-.515+i*.129,-2.108,1.019),(.058,.033,.252),Y,.005,rot(.323,'Y'))
    for h in [.906,1.092]:
        for y in [-1.574,-1.041]:bolt(m,-1.352,y,h,.018)
    return m
def boom():
    m=Model()
    outline=[(-.142,-.093),(-.126,.122),(.066,.244),(1.281,1.046),(1.566,1.066),(3.842,.142),(3.956,.035),(3.903,-.114),(3.777,-.146),(1.546,.445),(1.31,.415),(.141,-.168)]
    m.poly(outline,-.175,.175,Y,0)
    for s in pair():
        for a,b in [(outline[2],outline[3]),(outline[4],outline[5]),(outline[8],outline[9]),(outline[10],outline[11])]:
            m.bar((s*.174,*a),(s*.174,*b),.04,.044,Y,.009)
        m.poly([(.15,.163),(1.27,.901),(1.49,.938),(1.346,.557)],s*.189-.012,s*.189+.012,Y,0)
        piston(m,s*.288,(-.043,-.384),(1.725,.491),.085)
        for i in range(2):
            x=s*(.156+i*.04)
            m.tube([(x,.195,.365),(x,1.247,1.106),(x,1.513,1.137),(x,2.08,.906),(x,3.603,.268),(x,3.801,.259),(x,3.982,.104),(x,4.02,-.005)],.017,S,10)
        m.box((s*.185,2.635,.393),(.031,.831,.223),D,.012,rot(-.362,'X'))
        for j in range(3):m.box((s*.204,2.4+.116*j,.482-.044*j),(.012,.057,.143),Y,.004,rot(-.02,'X'))
    # Pin endpoint in boom frame, calculated from the stick's bind angle.
    rod=rot(radians(-103),'X')@vec((0,-.471,.033))+[0,3.8,0]
    piston(m,0,(1.345,1.104),rod[1:],.103)
    for y,z in [(0,0),(1.725,.491),(3.8,0),(1.345,1.095)]:axle(m,(y,z),.39 if y==1.725 else .249,.121)
    return m
def stick():
    m=Model()
    # The four-bar follower meets the actual pin on the curled bucket.
    end=(rot(radians(-40),'X')@vec((0,.251,.332))+[0,2.65,0])[1:]
    m.poly([(-.558,.114),(-.418,.257),(.349,.241),(2.674,.132),(2.785,.03),(2.722,-.112),(1.307,-.199),(-.38,-.256),(-.566,-.171)],-.139,.139,Y,0)
    for s in pair():
        m.poly([(-.446,-.148),(.37,-.12),(2.585,-.082),(1.553,.053),(-.385,.167)],s*.145-.012,s*.145+.012,Y,0)
        m.bar((s*.19,2.184,.039),(s*.19,2.438,.491),.079,.126,S,.018)
        m.bar((s*.19,2.438,.491),(s*.19,*end),.084,.145,Y,.015)
        m.tube([(s*.164,-.338,-.201),(s*.164,.232,-.231),(s*.164,1.841,-.176),(s*.164,2.181,-.112)],.017,D)
    piston(m,0,(.189,.348),(2.438,.491),.087)
    for p in [(-.471,.033),(.189,.339),(2.184,.039),(2.438,.491),(2.65,0),end]:axle(m,p,.255,.092)
    return m
def bucket():
    m=Model()
    # Scoop shell section swept across the hinge. Open throat on the cutting side.
    back=[(-.125,.053),(-.106,.271),(-.024,.446),(.103,.554),(.278,.62),(.49,.597),(.634,.519),(.75,.36),(.879,.028),(.848,-.009)]
    inner=[(.788,.038),(.69,.326),(.592,.458),(.469,.528),(.284,.545),(.15,.494),(.044,.404),(-.037,.25),(-.051,.055)]
    m.poly(back+inner,-.572,.572,S,0)
    for s in pair():
        m.poly(back+[(.574,-.002),(.334,.201),(.078,.145)],s*.582-.039,s*.582+.039,Y,0)
        m.poly([(-.118,-.031),(-.039,-.124),(.136,-.048),(.428,.316),(.235,.438),(-.068,.214)],s*.171-.045,s*.171+.045,S,0)
        for a,b in zip(back[:-1],back[1:]):m.bar((s*.627,*a),(s*.627,*b),.021,.048,E,.006)
        for y,z in [(.176,.372),(.359,.462),(.563,.365)]:bolt(m,s*.625,y,z,.041,S)
    m.box((0,.847,.021),(1.273,.113,.091),E,.013)
    for j in range(5):
        x=(j-2)*.255
        m.poly([(.786,.083),(.938,.061),(1.05,.008),(1.05,-.008),(.913,-.057),(.779,-.036)],x-.062,x+.062,E,0)
        m.box((x,.858,.048),(.147,.156,.077),S,.018)
        m.cyl((x,.835,.078),(x,.835,.099),.027,E,6)
    for x in [-.47,-.247,0,.247,.47]:
        for a,b in zip(back[1:7],back[2:8]):m.bar((x,*a),(x,*b),.06,.056,S,.01)
    axle(m,(0,0),.267,.104)
    axle(m,(.251,.332),.277,.083)
    return m
def figure():
    m=Model()
    m.turn(O,[(.812,.136,.106),(.896,.174,.12),(.998,.143,.103),(1.21,.182,.122),(1.37,.213,.126),(1.431,.18,.096),(1.486,.079,.061)],'FAB')
    for h in [1.06,1.114,1.36]:
        m.turn(O,[(h,.17 if h<1.2 else .218,.129),(h+.026,.176 if h<1.2 else .213,.13)],Y)
    for s in pair():
        m.tube([(.113*s,0,.926),(.135*s,-.02,.684),(.15*s,.025,.492),(.162*s,0,.321),(.163*s,-.031,.097)],[.103,.092,.071,.078,.049],D,18)
        m.ball((s*.163,.044,.069),(.079,.153,.069),R)
        m.tube([(.177*s,0,1.392),(.232*s,.01,1.31),(.283*s,-.024,1.115),(.302*s,.021,.932)],[.083,.081,.058,.044],'FAB',16)
        m.ball((.301*s,.034,.87),(.045,.058,.086),L)
    m.cyl((0,0,1.435),(0,0,1.573),.064,'SAND')
    m.ball((0,.023,1.611),(.097,.106,.135),'SAND')
    m.ball((0,.109,1.62),(.024,.036,.026),'SAND')
    m.ball((0,0,1.704),(.115,.135,.096),Y)
    m.turn((0,.031,0),[(1.683,.133,.166),(1.702,.132,.165)],Y)
    return m.fit((.694,.331,1.8))
def main():
    assets=[]
    for name,model in tools():
        metric_model(model)
        assets.append(asset(out/f'SM_Tool_{name}.glb',model))
    nodes=[]
    spec={}
    for name,fn,parent,p,angle,limits,speed in [
        ('Chassis',chassis,None,O,0,None,38),('Cab',cab,'Chassis',(0,0,1),0,'continuous',48),
        ('Boom',boom,'Cab',(0,.61,.737),33,[-10,70],32),('Stick',stick,'Boom',(0,3.8,0),-103,[-135,-10],46),
        ('Bucket',bucket,'Stick',(0,2.65,0),-40,[-100,45],75)]:
        model=fn()
        metric_model(model,name)
        sp=dict(parent=parent,local_pivot_m=p,preview_deg=angle,axis='Z' if name in ['Cab','Chassis'] else 'X',limits_deg=limits,speed_deg_s=speed)
        spec[name]=sp
        nodes.append((name,model,parent,p,rot(radians(angle),'X'),()))
        assets.append(asset(out/f'SM_Excavator_{name}.glb',model,extra=sp))
    for node,parent,p in [('TipL','Bucket',(-.51,1.05,0)),('TipC','Bucket',(0,1.05,0)),('TipR','Bucket',(.51,1.05,0)),('Seat','Cab',(-.823,.282,1.11)),('Entry','Cab',(-1.52,.604,-.7))]:
        spec[node]=dict(parent=parent,local_pivot_m=p)
        nodes.append((node,None,parent,p,I,()))
    assets.append(encode(out/'SM_Excavator_Preview.glb',nodes,spec))
    asset(EX/'Calibration/SM_Scale_180cm.glb',figure())
    write(out/'equipment.json',dict(assets=assets,nodes=spec,front='+v',pitch='+u right-hand; UE Pitch',yaw='about h, UE yaw negates Blender Z',dimensions='m, exported part origins are their local joint frames',hydraulics='Static detail at showcase pose. Add variable piston tracking in engine.',tooth_count=5))
    for x in assets:print(x['source'],x['triangles'])
if __name__=='__main__':main()
