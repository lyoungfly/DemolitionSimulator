"""Original parametric ornament, landscape, fabric and construction maps for the two sets."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np,cv2 as cv
from math import *
library=dict(PLAQUE=('123389',0,.44),HEXI=('174D51',0,.48),TABLET=('E5AE30',0,.4),
    DRAGON=('0E3746',0,.42),BROCADE=('C29240',0,.64),BLUE=('143966',0,.46),JADE=('237564',0,.45),
    LAWN=('547539',0,.91),LEAVES=('244526',0,.7),RUG=('8B2524',0,.88),BRICK=('464441',0,.37),
    PARQUET=('A57447',0,.42),LAND=('424A3F',0,.61),DUSK=('704125',0,.58),
    VERDIGRIS=('32514A',0,.46),COPPER=('DF9954',1,.28),TERRA=('A66C46',0,.84),
    QUARRY=('B8A083',0,.86),CHALK=('F3EADA',0,.82),GLOW=('FFF1CC',0,.25),USA=('A01D2C',0,.73),
    CLOTH=('E0B050',0,.7),SKYLIT=('B1D1E5',0,.29),INK=('151A21',0,.32),WATER=('427D85',0,.13))
def illustration(k,n):
    sx=4 if k=='HEXI' else (2 if k=='TABLET' else 1)
    w,h=n*sx,n
    im=Image.new('RGB',(w,h),'#'+library[k][0])
    d=ImageDraw.Draw(im)
    gold='#FAD273'
    amber='#C98F39'
    blue='#122E5A'
    jade='#187365'
    def ellipse(x,y,rx,ry,c=None,l=gold,b=6):
        d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=c,outline=l,width=b)
    def line(p,c=gold,t=8):
        d.line(p,fill=c,width=t,joint='curve')
    def dragon(x,y,size,mirror=1):
        def pt(a,b):return (x+mirror*a*size,y+b*size)
        def stroke(points,c=gold,t=10):line([pt(*a) for a in points],c,max(2,int(t*size)))
        path=[(370*cos(t)-70*t,320*sin(t)*(.35+t/7)) for t in np.linspace(-1.38,8,180)]
        for c,r in [(amber,123),(gold,110),(blue,85),(amber,66)]:stroke(path,c,r)
        for i,(u,v) in enumerate(path[::2]):
            ellipse(*pt(u,v),size*32,size*32,gold if i%3 else amber,blue,4)
        for side in [-1,1]:
            stroke([(10,45*side),(147,248*side),(281,202*side),(389,266*side)],gold,41)
            for j in range(5):
                stroke([(389,266*side),(416+35*j,(181+34*j)*side),(396+40*j,(140+34*j)*side)],gold,16)
        for i in range(21):
            a=i*2*pi/21
            stroke([(100+117*cos(a),-73+104*sin(a)),(100+184*cos(a+.36),-73+162*sin(a+.36)),(100+245*cos(a),-73+196*sin(a))],amber,22)
        ellipse(*pt(110,-70),140*size,133*size,gold,amber,8)
        for j in [-1,1]:
            stroke([(190,-34+j*57),(65,j*172-45),(-97,j*226-43),(-179,j*296-70)],gold,23)
            stroke([(70,j*164-45),(4,j*251-45)],gold,19)
            ellipse(*pt(168,-72+j*53),31*size,28*size,blue,amber,8)
            ellipse(*pt(183,-72+j*53),10*size,10*size,gold)
            stroke([(220,-75+j*25),(406,-73+j*95),(461,-50+j*175),(574,-110+j*185)],gold,11)
        ellipse(*pt(224,-69),80*size,41*size,amber,blue,7)
        for i in range(6):stroke([(229+15*i,-91),(242+15*i,-69),(240+15*i,-42)],gold,9)
        ellipse(*pt(565,-32),72*size,72*size,gold,amber,12)
    def cloud(cx,cy,r):
        for t in range(3):
            arc=np.linspace(-.4*pi,2.92*pi,45)
            line([(cx+r*((1-a/10)*cos(a)+1.3*t),cy+r*((1-a/10)*sin(a)+.4*(t%2))) for a in arc],gold,9)
        line([(cx-r,cy),(cx-2.4*r,cy+r*.7),(cx-3.6*r,cy+r*.4),(cx-2*r,cy+r),(cx+3.5*r,cy+r*.65)],amber,8)
    if k=='HEXI':
        for j,c in [(0,blue),(64,gold),(88,jade),(132,gold),(149,blue),(181,jade)]:
            d.rectangle((0,j,w,h-j),fill=c)
        for i in range(32):
            for y in [31,h-31]:ellipse(i*256+128,y,16,16,amber)
        for s in [-1,1]:
            def plate(a,b,c):d.polygon([(w/2+s*x,y) for x,y in [(a,1024),(a+385,216),(b-347,216),(b,1024),(b-347,1832),(a+385,1832)]],c,gold,width=24)
            plate(-510,2330,blue)
            plate(2320,3965,'#17494F')
            for j in range(4):
                x=w/2+s*(2092+j*88)
                line([(x-s*350,257),(x,1024),(x-s*350,1791)],gold,21)
            dragon(w*.5+s*1068,1024,1.19,-s)
            for x in [715,1168,1567]:
                for y in (387,1530):cloud(w/2+s*x,y,65)
            x=w/2+s*3140
            for r,c in [(621,blue),(520,jade),(477,blue)]:ellipse(x,1024,r,r,c,gold,19)
            dragon(x,1055,.7,s)
            for xoff in (3990,4041,4080):line([(w/2+s*xoff,0),(w/2+s*xoff,2048)],gold,16)
        ellipse(w/2,1024,218,218,jade,gold,23)
        ellipse(w/2,1024,130,130,gold,amber,18)
    elif k in ('PLAQUE','TABLET'):
        title='太和殿' if k=='PLAQUE' else '建極綏猷'[::-1]
        for j,c in [(16,gold),(35,amber),(58,gold)]:d.rectangle((j,j,w-j,h-j),outline=c,width=7)
        for i,s in enumerate(title):
            font=ImageFont.truetype('C:/Windows/Fonts/simkai.ttf',875 if k=='PLAQUE' else 894)
            canvas=Image.new('L',(1130,1130))
            ImageDraw.Draw(canvas).text((565,544),s,anchor='mm',fill=255,font=font,stroke_width=10)
            a=canvas.crop(canvas.getbbox())
            size=(801,541) if k=='PLAQUE' else (824,1278)
            a=a.resize(size,Image.Resampling.LANCZOS)
            pos=(624,136+611*i) if k=='PLAQUE' else (170+971*i,385)
            im.paste('#964418',(pos[0]+10,pos[1]+10),a)
            im.paste('#FFD06A' if k=='PLAQUE' else '#1D1A1C',pos,a)
        if k=='PLAQUE':
            for x in [219,1829]:
                for y in range(180,1970,222):cloud(x,y,36)
    elif k in ('DRAGON','BROCADE'):
        for row in range(-1,4):
            for j in range(-1,3):
                x,y=j*1024+512*(row%2),row*1024
                if k=='DRAGON':
                    for r,c in [(496,blue),(440,jade),(412,blue)]:ellipse(x,y,r,r,c,gold,12)
                    dragon(x,y,.61)
                    cloud(x,y+260,29)
                else:
                    for i in range(16):
                        a=i*pi/8
                        d.polygon([(x+r*cos(a+t),y+r*sin(a+t)) for t,r in [(0,55),(.22,266),(0,478),(-.22,266)]],'#B17C36',gold,width=9)
                    for r in [152,114,65]:ellipse(x,y,r,r,amber,gold,12)
    elif k=='USA':
        d.rectangle((0,0,w,h),'#FAF6EC')
        for j in range(7):d.rectangle((0,h*2*j/13,w,h*(2*j+1)/13),'#AB2038')
        d.rectangle((0,0,w*.407,h*7/13),'#14254D')
        for j in range(9):
            for i in range(6-j%2):
                x,y=(i+.5+(j%2)/2)*w*.407/6,(j+1)*h*7/130
                d.polygon([(x+sin(a*pi/5)*r,y-cos(a*pi/5)*1.9*r) for a,r in enumerate([27,11]*5)],'#FFF9EE')
    return np.array(im.resize((n,n),Image.Resampling.LANCZOS),np.float32)
def landscape(k,n):
    # Layered paint strokes with river reflections, mountain ridges and old oaks.
    rng=np.random.default_rng(791 if k=='LAND' else 981)
    a=k=='LAND'
    im=Image.new('RGB',(n,n))
    d=ImageDraw.Draw(im)
    def shade(c,t):return tuple(np.clip(np.array(c)+t,0,255).astype(int))
    def fade(y1,y2,c1,c2):
        for i in range(y1,y2):d.line((0,i,n,i),tuple((np.array(c1)+(np.array(c2)-c1)*(i-y1)/(y2-y1)).astype(int)))
    fade(0,1340,(67,100,128) if a else (74,63,80),(252,213,145) if a else (247,159,83))
    fade(1340,n,(201,185,143),(68,84,92))
    for i in range(430):
        x=rng.uniform(-40,2100)
        y=420+sin(x/370)*106+rng.normal()*102
        d.ellipse((x-140,y,x+149,y+rng.integers(70,186)),shade((224,210,177) if a else (199,135,109),rng.normal()*12))
    for j,c in enumerate([(137,135,137),(88,109,117),(62,85,80),(50,66,51)]):
        path=[(x,min(1340,745+j*143+122*sin(x/345+j*.87)+54*sin(x/88)+rng.normal()*12)) for x in range(0,n+6,6)]
        d.polygon(path+[(n,1340),(0,1340)],c)
        for x,y in path:line=min(1340,y+rng.integers(12,112));d.line((x,y,x-33,line),shade(c,rng.integers(5,36)),11)
    for i in range(1700):
        x,y=rng.integers(0,n),rng.integers(1340,n)
        d.line((x,y,x+int(rng.integers(8,156)),y),shade((221,183,125) if 728<x<1240 else (88,107,110),rng.normal()*30),rng.integers(1,8).item())
    for x,y,r in [(0,1630,635),(1945,1464,541),(240,1968,729)]:
        d.ellipse((x-r,y-r*.13,x+r,y+r*.26),(66,58,37))
        for j in range(12):
            xx=x+rng.uniform(-r*.8,r*.8)
            yy=y-rng.uniform(.15,.83)*r*(1.55 if x==0 else 1)
            d.line((xx,y,xx-34,yy),(56,38,19),19)
            for t in range(363):
                px,py=xx+rng.normal()*r*.11,yy+rng.normal()*r*.144
                d.ellipse((px,py,px+24,py+14),shade((88,88,41) if a else (128,78,37),rng.normal()*23+(yy-py)*.18))
    for x,y in [(1150,1461),(936,1390)]:
        d.polygon([(x-51,y),(x+64,y),(x+33,y+21),(x-31,y+21)],'#402C1E')
        d.polygon([(x,y-133),(x-59,y-7),(x,y-15)],'#FCDEC1')
    return np.array(im,np.float32)
def paint(k,n,col,val,mm,r,height,cloud,f,X,Y,noise):
    if k in ('HEXI','PLAQUE','DRAGON','BROCADE','TABLET','USA'):
        col=illustration(k,n)
        mask=((col[...,0]>158) & (col[...,1]>112)).astype('float32')
        if k!='USA':
            mm=mask*(.5 if k=='BROCADE' else .91)
            r-=mask*.18
        val*=.47
        height=.03*f+cv.GaussianBlur(mask,(0,0),1.45)*3.7
    if k in ('LAND','DUSK'):
        col=landscape(k,n)
        height=.11*f+.25*noise(166,338)
        val=val*.89+4.8*noise(264,744)
    if k=='VERDIGRIS':
        pat=np.clip((cloud+noise(31)*.23+noise(177)*.08+.41)*1.55,0,1)
        col=np.array([147,90,46])+(np.array([47,100,94])-[147,90,46])*pat[...,None]
        mm=1-pat
        r=.28+.41*pat+.014*f
        height=.064*f+.29*noise(211)+cloud
    if k in ('BRICK','PARQUET'):
        x,y=(X*8,Y*8) if k=='BRICK' else ((X+Y)*6,(Y-X)*6)
        grain=noise(46,780) if k=='PARQUET' else noise(52)
        edge=np.minimum(abs((x+.5)%1-.5),abs((y+.5)%1-.5))
        seam=np.exp(-(edge/.009)**2)
        val=val*.68+6*np.sin(np.floor(x)*16+np.floor(y)*19)+grain*4-38*seam
        height=height*.25-seam*1.22
    if k in ('CLOTH','RUG'):
        height=.16*np.sin(4032*X)*np.cos(4000*Y)+.02*f
        val+=3*noise(840,8)
    if k in ('LAWN','LEAVES'):
        val+=noise(760)*14+cloud*12+noise(377)*8
        height+=noise(713)*.41
    if k in ('GLOW','INK','WATER','SKYLIT'):
        val=cloud*(10 if k=='SKYLIT' else 2)
        height=noise(40,220)*.21 if k=='WATER' else .008*f
    return col,val,mm,r,height
