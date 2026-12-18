"""Procedural motion design for the non-game title and typography layers.
All composite imagery is generated here, in output pixels, with a fixed art seed."""
from pathlib import Path
from functools import lru_cache
import math,cv2,numpy as np
from PIL import Image,ImageFont,ImageDraw
from take_data import W
cv2.setNumThreads(5)
WIDTH,HEIGHT=1920,1080
YELLOW=(255,192,34)
WHITE=(244,245,237)
DARK=(14,20,25)
FACES={'zh':'NotoSansSC-VF.ttf','en':'bahnschrift.ttf','serif':'NotoSerifSC-VF.ttf','cond':'impact.ttf','ya':'msyhbd.ttc'}
def clamp(a):return min(1.,max(0.,a))
def ss(a):
    v=clamp(a)
    return v*v*(3-2*v)
def fad(i,a,b,n=8):return min(ss((i-a+1)/n),ss((b-i)/n))
@lru_cache(None)
def font(size,kind='zh',wt=900):
    f=ImageFont.truetype('C:/Windows/Fonts/'+FACES[kind],size)
    if kind in ('zh','serif'):
        ax=f.get_variation_axes()[0]
        f.set_variation_by_axes([min(wt,ax['maximum'])])
    return f
def lettering(txt,size,kind='zh',wt=900,tracking=0,stroke=0):
    f=font(size,kind,wt)
    w=int(sum(f.getlength(x) for x in txt)+(len(txt)-1)*tracking)+size
    im=Image.new('L',(w,int(size*2.1)))
    d=ImageDraw.Draw(im);x=size*.35
    for ch in txt:
        d.text((round(x),round(size*1.37)),ch,fill=255,font=f,anchor='ls',stroke_width=stroke,stroke_fill=255)
        x+=f.getlength(ch)+tracking
    return im.crop(im.getbbox())
def put(im,pt,txt,size,col=WHITE,kind='zh',wt=900,tracking=0,align='c',stroke=0):
    m=lettering(txt,size,kind,wt,tracking,stroke)
    x=round(pt[0]-m.width*({'c':.5,'l':0,'r':1}[align]));y=round(pt[1]-m.height/2)
    im.paste(col+(255,) if im.mode=='RGBA' and len(col)==3 else col,(x,y,x+m.width,y+m.height),m)
    return x+m.width
def bars(d,x,y,n,h,wide=17,gap=10,col=YELLOW,slope=.56):
    for j in range(n):
        a=x+j*(wide+gap)
        d.polygon([(a,y+h),(a+h*slope,y),(a+h*slope+wide,y),(a+wide,y+h)],fill=col)
def tocv(im):
    return cv2.cvtColor(np.asarray(im),cv2.COLOR_RGBA2BGRA if im.mode=='RGBA' else cv2.COLOR_RGB2BGR)
def over(dst,layer,x,y,alpha=1.,scale=1.):
    if alpha<=.001 or scale<=0:return
    if abs(scale-1)>.0001:
        layer=cv2.resize(layer,None,fx=scale,fy=scale,interpolation=cv2.INTER_LINEAR)
    h,w=layer.shape[:2];H,L=dst.shape[:2]
    x0=round(x-w/2);y0=round(y-h/2)
    x1=max(0,x0);y1=max(0,y0);x2=min(L,x0+w);y2=min(H,y0+h)
    if x1>=x2 or y1>=y2:return
    t=layer[y1-y0:y2-y0,x1-x0:x2-x0];area=dst[y1:y2,x1:x2]
    m=cv2.cvtColor(t[:,:,3],cv2.COLOR_GRAY2BGR)
    if alpha<.999:m=cv2.convertScaleAbs(m,alpha=alpha)
    cv2.add(cv2.multiply(cv2.cvtColor(t,cv2.COLOR_BGRA2BGR),m,scale=1/255.),cv2.multiply(area,cv2.bitwise_not(m),scale=1/255.),dst=area)
def zoom(img,z,dx=0,dy=0):
    h,w=img.shape[:2]
    return cv2.warpAffine(img,np.float32([[z,0,(1-z)*w*.5+dx],[0,z,(1-z)*h*.5+dy]]),(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
def field(rng,h,w,period):
    return cv2.resize(rng.normal(size=(max(2,h//period),max(2,w//period))).astype('f'),(w,h),interpolation=cv2.INTER_CUBIC)
@lru_cache(None)
def steel():
    h,w=1080,1920;r=np.random.default_rng(1959)
    y,x=np.mgrid[:h,:w].astype('f')
    light=np.exp(-((x-900)/890)**2-((y-295)/595)**2)
    noise=sum(field(r,h,w,k)*v for k,v in [(310,3.5),(110,3),(36,2),(11,2.4),(4,2.6),(2,3.5),(1,4.2)])
    values=(12+light*39+noise)
    values+=np.exp(-((x-1800)/300)**2-((y-540)/465)**2)*8
    grain=field(r,h,w,1)
    values+=cv2.blur(grain,(31,1))*8
    # Scored and riveted steel face with oxide pits and sheared hazard paint.
    for xx in (117,1803):
        values[:,xx-2:xx+2]*=.35;values[:,xx+2:xx+3]+=9
    for yy in (92,987):
        values[yy-2:yy+2,:]*=.23;values[yy+2:yy+3,:]+=14
    for _ in range(1700):
        xx,yy=r.integers((0,0),(w,h));dx=r.exponential(15);dy=r.normal()*5
        cv2.line(values,(xx,yy),(int(xx+dx),int(yy+dy)),float(r.uniform(10,54)),1)
    bgr=np.stack((values*1.13+3,values*1.047+1,values*.925),axis=2)
    for flip in (0,1):
        a=(h-1-y if flip else y);b=(w-1-x if flip else x)
        region=(a<42)&(b<655)
        fade=np.clip((660-b)/360,0,1)*np.clip(.5+noise/45,0,1)
        warning=region & (((b+a*.76)%85)<42)
        bgr[warning]=np.array([15,154,235])*fade[warning,None]+bgr[warning]*.35
    vign=np.clip(1.17-((x-975)/1280)**2*.69-((y-512)/843)**2*.87,.26,1)
    bgr=np.clip(bgr*vign[:,:,None],0,255).astype('uint8')
    for xx in (61,1858):
        for yy in (148,540,932):
            for radius,color,delta in [(16,(7,9,10),1),(13,(88,83,70),-1),(12,(19,17,15),1),(8,(50,48,45),0)]:
                cv2.circle(bgr,(xx,yy+delta),radius,color,-1,cv2.LINE_AA)
            cv2.line(bgr,(xx-5,yy+3),(xx+5,yy-3),(9,10,11),3,cv2.LINE_AA)
    return bgr
def mask_to_steel(mask,split):
    r=np.random.default_rng(339)
    m=np.asarray(mask);h,w=m.shape
    a=m.astype('f')/255
    y,x=np.mgrid[:h,:w].astype('f')
    t=y/h
    team=x<split
    # Recessed edge, small bevel and scuffed powder coat.
    relief=cv2.GaussianBlur(a,(7,7),1.6)
    edges=(np.roll(relief,-2,axis=0)-np.roll(relief,2,axis=0))*.96+(np.roll(relief,-2,axis=1)-np.roll(relief,2,axis=1))*.43
    texture=field(r,h,w,1)*5.7+field(r,h,w,9)*2.8+field(r,h,w,47)*3
    pit=field(r,h,w,2)+field(r,h,w,7)*.31+field(r,h,w,1)*.35
    scratches=np.zeros_like(m)
    for _ in range(820):
        xx,yy=r.integers((0,0),(w,h));dx=r.exponential(7)
        cv2.line(scratches,(xx,yy),(xx+int(dx),yy+int(r.normal()*2)),int(r.integers(30,195)),1,cv2.LINE_AA)
    worn=np.where(pit>2.54,r.uniform(.28,.91,(h,w)),1.)*(1.-scratches/310)
    face=np.stack((np.where(team,255-14*t,254-45*t),np.where(team,216-64*t,254-43*t),np.where(team,57-45*t,246-37*t)),axis=2)
    face=np.clip((face+(edges*112+texture)[:,:,None])*worn[:,:,None],0,255).astype('uint8')
    mask3=cv2.dilate(m,np.ones((9,9),'uint8'))
    shadow=Image.new('RGBA',(w+100,h+115))
    for j in range(25,1,-1):
        c=int(11+.55*(25-j))
        shadow.paste((c,c+1,c+3,255),(50-j//3,45+j,50-j//3+w,45+j+h),Image.fromarray(mask3))
    for j in range(16,0,-1):
        col=(73-j*2,59-j*2,36-j,255) if j>2 else (123,101,60,255)
        shadow.paste(col,(50-j//4,45+j,50-j//4+w,45+j+h),mask)
    shadow.paste(Image.fromarray(face),(50,45),mask)
    return tocv(shadow)
@lru_cache(None)
def headline(kind):
    word,sz,track,stop,sw={'title':('暴力拆迁模拟器',225,1,4,2),'hook':('一切 · 皆可拆毁',185,2,2,1),'bounty':('价值越高 · 赏金越狂',153,1,4,1)}[kind]
    m=lettering(word,sz,'zh',880,track,0)
    a=np.asarray(m);h,w=a.shape;slant=.095*h
    a=cv2.warpAffine(a,np.float32([[1,-.095,slant+3],[0,1,2]]),(int(w+slant+6),h+4),flags=cv2.INTER_CUBIC)
    return mask_to_steel(Image.fromarray(a),stop*(sz+track)+slant*.6)
@lru_cache(None)
def crest():
    im=Image.new('RGBA',(1080,146));d=ImageDraw.Draw(im)
    for side in (-1,1):
        d.line([(540+side*78,73),(540+side*500,73)],(183,151,77),2)
        for i in range(3):
            x=540+side*(90+19*i)
            d.polygon([(x,84),(x+side*12,84),(x+side*22,62),(x+side*10,62)],fill=YELLOW)
    # Two crossed, short-handled demolition hammers.
    for sign in (-1,1):
        def rot(x,y):
            return (round(540+sign*(x*.74-y*.675)),round(73+x*.675+y*.74))
        def poly(points,c):d.polygon([rot(*p) for p in points],fill=c)
        poly([(-8,-36),(8,-36),(8,56),(-8,56)],(19,24,29))
        poly([(-5,-36),(5,-36),(5,53),(-5,53)],YELLOW)
        poly([(-23,-50),(20,-50),(26,-44),(26,-29),(20,-23),(-23,-23),(-27,-27),(-27,-46)],YELLOW)
    return tocv(im)
@lru_cache(None)
def english():
    im=Image.new('RGBA',(1760,94));d=ImageDraw.Draw(im)
    put(im,(880,47),'VIOLENT DEMOLITION SIMULATOR',54,WHITE,'cond',900,12)
    for x in [109,1453]:bars(d,x,37,8,20,14,9,col=YELLOW)
    return tocv(im)
@lru_cache(None)
def tools():
    im=Image.new('RGBA',(1150,116));d=ImageDraw.Draw(im)
    d.polygon([(47,8),(1140,8),(1101,106),(9,106)],(5,9,13,193))
    d.line([(47,8),(1140,8)],(107,115,119,220),2)
    d.line([(10,105),(1101,105)],(99,104,109,200),2)
    for xx in (49,1038):bars(d,xx,36,3,40,10,7)
    for x,t in [(215,'拳头'),(430,'木槌'),(646,'铁锤'),(895,'挖掘机')]:
        put(im,(x,56),t,45,WHITE,'zh',800,4)
    for x in (323,539,755):
        d.line([(x-27,56),(x+22,56)],YELLOW,width=6)
        d.polygon([(x+5,40),(x+30,56),(x+5,72)],fill=YELLOW)
    return tocv(im)
@lru_cache(None)
def imprint():
    im=Image.new('RGBA',(1250,80));put(im,(625,40),'Unreal Engine 5.9 · DX12 Lumen 实机录制',26,(201,210,213),'zh',550,2)
    return tocv(im)
REPO='https://github.com/lyoungfly/DemolitionSimulator'
@lru_cache(None)
def repository():
    im=Image.new('RGBA',(1500,100))
    put(im,(750,50),REPO.removeprefix('https://'),54,YELLOW,'en',tracking=1,stroke=1)
    return tocv(im)
@lru_cache(None)
def repo_qr():
    qr=cv2.QRCodeEncoder_create().encode(REPO)
    qr=cv2.copyMakeBorder(qr,2,2,2,2,cv2.BORDER_CONSTANT,value=255)
    return cv2.cvtColor(cv2.resize(qr,None,fx=6,fy=6,interpolation=cv2.INTER_NEAREST),cv2.COLOR_GRAY2BGRA)
@lru_cache(None)
def card_accent():
    im=Image.new('RGBA',(1650,80));d=ImageDraw.Draw(im)
    d.line([(94,40),(678,40)],YELLOW,width=3);d.line([(971,40),(1555,40)],YELLOW,width=3)
    bars(d,722,20,6,40,17,15)
    return tocv(im)
@lru_cache(None)
def dust_params():
    r=np.random.default_rng(164)
    return r.random((420,8)),r.random((358,8))
def sparks(im,t,hit=False):
    # Floating embers with depth and a separate ballistic burst from the impact.
    glow=np.zeros((270,480,3),np.uint8)
    back,burst=dust_params()
    def light(x,y,u,v,power,sz,isgold):
        x,y=round(x),round(y)
        if not(0<=x<1920 and 0<=y<1080):return
        if 260<x<1660 and 282<y<679:power*=.28
        c=(52,177,255) if isgold else (223,216,207)
        c=tuple(int(z*power) for z in c)
        cv2.line(im,(x,y),(int(x+u),int(y+v)),c,sz,cv2.LINE_AA)
        if isgold and sz>1: cv2.circle(glow,(x//4,y//4),sz,(10,int(70*power),int(137*power)),-1,cv2.LINE_AA)
    for a,b,c,d,e,f,g,l in back:
        z=.24+1.06*c
        x=(a*2048+t*(d-.3)*52*z+math.sin(l*25+t*1.8)*18)%2048-64
        y=(b*1216-t*(19+e*82)*z)%1216-68
        power=.18+.73*(.5+.5*math.sin(f*80+t*(1+g*2.7)))**2
        light(x,y,-z*(d-.32)*1.9,z*(1.65+e*2),power,1+int(z>1.12),l>.3)
    if 0<t<2.1:
        for a,b,c,d,e,f,g,l in burst:
            s=t-.1*l
            if s<0 or s>1.9*e+.12:continue
            direction=-1 if a<.5 else 1
            vx=direction*(170+970*c);vy=(d-.64)*1330
            u=(1-math.exp(-1.26*s))/1.26
            x=960+(a-.5)*1170+vx*u;y=473+(b-.5)*162+vy*u+475*s*s
            if f<.47:
                length=(2+g*11)*(1-.3*s)
                spin=f*29+s*(17*c-8)
                pts=np.int32([[x+length*math.cos(r+spin),y+length*(.24+.5*g)*math.sin(r+spin)] for r in (0,2.2+b*.4,4.2)])
                cv2.fillConvexPoly(im,pts,(24+int(g*55),27+int(g*78),28+int(g*94)),lineType=cv2.LINE_AA)
            else:light(x,y,-vx*.018*math.exp(-1.26*s),-(vy*math.exp(-1.26*s)+950*s)*.018,min(1,1.4-s*.7),1+int(g*2.3),b>.12)
    glow=cv2.GaussianBlur(glow,(15,15),3.1)
    cv2.add(im,cv2.resize(glow,(1920,1080)),dst=im)
def titles(kind,i):
    hero=kind=='title';t=i/30
    p=i if hero else i*1.6
    rumble=math.exp(-p*.19)
    dx=int(19*math.sin(p*2.08)*rumble);dy=int(23*math.cos(p*2.72)*rumble)
    z=1.009+.0038*t
    im=zoom(steel(),z,dx*.3,dy*.35)
    if not hero:im=cv2.convertScaleAbs(im,alpha=.62)
    # The atmosphere is generated in camera space, independent of the word mark.
    sparks(im,t)
    if hero:
        over(im,crest(),960+dx,191+dy,ss((i+2)/11),.97+t*.0055)
    slam=[1.4,1.19,1.06,.97,.99,1.01,1.005]
    ratio=(slam[i] if i<len(slam) else 1)*(.975+t*.0051 if hero else 1+t*.038)
    over(im,headline(kind),960+dx,(417 if hero else 535)+dy,1,ratio)
    if hero:
        over(im,english(),960+dx,615+dy+24*(1-ss((i-3)/9)),ss((i-3)/8),.983+.004*t)
        over(im,tools(),960,792+15*(1-ss((i-14)/11)),ss((i-14)/11),.96+.004*t)
        reveal=ss((i-21)/12)
        over(im,repository(),960,912,reveal)
        over(im,repo_qr(),1680,852,reveal)
        over(im,imprint(),960,982,ss((i-26)/13))
        if 16<=i<=73:
            xx=int(-220+(i-16)*43)
            a=max(0,xx-248);b=min(1920,xx+249)
            if b>a:
                roi=im[281:555,a:b]
                x=np.arange(a,b,dtype='f')[None,:]+(np.arange(274,dtype='f')[:,None]-137)*.59
                glint=np.exp(-((x-xx)/64)**2)*.24
                roi[:]=np.minimum(255,roi*(1+glint[:,:,None]))
        if i>=214: im=cv2.convertScaleAbs(im,alpha=ss((240-i)/26))
    else:
        for y in (322,760):over(im,card_accent(),960+dx,y+dy,1,.865+.08*t)
    if i<4:
        power=([.93,.43,.125,.045] if hero else [.35,.14,.045,.012])[i]
        im=cv2.convertScaleAbs(im,alpha=1-power,beta=255*power)
    return im
if __name__=='__main__':
    for kind,i in [('title',110),('hook',9),('bounty',14),('title',13)]:
        cv2.imwrite(str(W/f'{kind}{i}.jpg'),titles(kind,i),[cv2.IMWRITE_JPEG_QUALITY,96])
