"""1920x1080 edit. No stills, warps, generated in-betweens or pans on gameplay."""
from graphics import *
from edit import *
import subprocess as sp
from time import perf_counter
@lru_cache(None)
def intro(k):
    im=Image.new('RGBA',(1380,170))
    t=('人类文明的璀璨瑰宝','而你，是一名拆迁工。')[k]
    m=lettering(t,64,'serif',850,9)
    x=(im.width-m.width)//2
    for c,y in [((6,9,12,220),57),((255,249,232,255),54)]:
        im.paste(c,(x,y,x+m.width,y+m.height),m)
    d=ImageDraw.Draw(im)
    for s in (1,-1):
        e=690+s*(m.width/2+45)
        d.line([(e,86),(e+s*133,86)],(253,204,95,220),2)
        d.polygon([(e,79),(e+7,86),(e,93),(e-7,86)],fill=YELLOW)
    return tocv(im)
@lru_cache(None)
def badge(which):
    number,label,price=[('01','赤手空拳','免费'),('02','重木槌','$600'),('03','破城铁锤','$6,000'),('04','液压挖掘机','$60,000')][which]
    im=Image.new('RGBA',(560,122));d=ImageDraw.Draw(im)
    width=[428,409,484,550][which]
    d.polygon([(28,16),(width,16),(width-24,108),(4,108)],(0,0,0,110))
    d.polygon([(26,8),(width,8),(width-25,100),(1,100)],(10,16,21,241))
    d.line([(26,8),(width-1,8)],(238,182,39),3)
    d.polygon([(26,8),(117,8),(92,100),(1,100)],YELLOW)
    put(im,(59,54),number,62,DARK,'cond',900,1)
    d.line([(108,85),(126,22)],(250,197,55),3)
    end=put(im,(140,54),label,38,WHITE,'zh',900,1,'l')
    end=put(im,(end+16,54),'·',28,YELLOW,'zh',850,0,'l')
    put(im,(end+14,54),price,33 if which==0 else 38,YELLOW,'zh' if which==0 else 'cond',850,1,'l')
    bars(d,width-72,79,4,11,6,5,(251,191,41))
    return tocv(im)
@lru_cache(None)
def sales(which):
    a,b=[('三大世界地标','全面开放拆迁'),('1,052 件可拆建筑','真实连锁坍塌'),('总赏金','$1,938,140')][which]
    im=Image.new('RGBA',(840,118));d=ImageDraw.Draw(im)
    w=[709,778,568][which];x=(840-w)//2
    d.polygon([(x+24,13),(x+w,13),(x+w-24,103),(x,103)],(10,16,21,235))
    d.line([(x+24,13),(x+w,13)],(255,191,32,255),3)
    bars(d,x+19,34,3,49,9,6)
    if which!=2:
        t=lettering(a,39,'zh',900,0);u=lettering(b,39,'zh',850,0)
        left=437-(t.width+u.width+44)//2
        end=put(im,(left,58),a,39,YELLOW,'zh',900,0,'l')
        d.ellipse((end+17,54,end+24,61),fill=WHITE)
        put(im,(end+43,58),b,39,WHITE,'zh',850,0,'l')
    else:
        put(im,(298,57),a,44,WHITE,'zh',900,0)
        put(im,(527,57),b,57,YELLOW,'cond',900,2)
    return tocv(im)
def grade(k):
    v=np.arange(256,dtype=np.float32)/255
    curve=v+(.025 if k==0 else .015)*np.sin(np.pi*(v-.5)*2)*np.sin(np.pi*v)
    rgb=[curve-w*np.sin(np.pi*v) for w in ((.012,.000,-.009) if k==0 else (.003,0,-.003))]
    return np.round(np.clip(np.array(rgb).T*255,0,255)).astype('uint8').reshape((1,256,3))
lut=[grade(i) for i in (0,1)]
shade=(np.clip((np.arange(1080)-656)/337,0,1)*.65).astype('f')
shade=(np.sin(shade*1.57)**2*.9)[:,None,None]
flash={395:.22,396:.066,450:.095,641:.065,708:.13,753:.105,789:.09,812:.09,835:.08,858:.1,900:.19,901:.06,1067:.1,1200:.085,1366:.17,1367:.055,1424:.11,1469:.3}
def decorate(raw,f):
    im=cv2.LUT(cv2.cvtColor(raw,cv2.COLOR_BGRA2BGR),lut[int(f>=390)])
    if f<390:
        if f<105 or f>=285:
            which=int(f>=285)
            start,stop=((9,101),(294,388))[which]
            g=fad(f,start,stop,13)
            if g>0:
                im[656:]=(im[656:]*(1-shade[656:]*g)).astype(np.uint8)
                over(im,intro(which),960,898+13*(1-ss((f-start)/18)),g)
        if f<11:im=cv2.convertScaleAbs(im,alpha=.12+.88*ss((f+1)/11))
    for i,(a,b) in enumerate([(450,554),(576,659),(660,778),(900,1004)]):
        if a<=f<b:
            q=f-a;offset=(1-ss(q/6))*135
            over(im,badge(i),319-offset,825 if i!=3 else 925,fad(f,a,b,5),1+.042*math.exp(-.19*q)*math.sin(q))
    if 555<=f<571:
        # The native panel and actual purchase remain visible. Animated focus frame guides the eye to the button.
        t=f-555;u=ss(t/6);q=round(16*(1-u));x0,y0,x1,y1=438-q,302-q,726+q,382+q
        if t<15:
            for x,s in [(x0,1),(x1,-1)]:
                for y,p in [(y0,1),(y1,-1)]:
                    cv2.line(im,(x,y),(x+s*34,y),(31,196,255),4,cv2.LINE_AA)
                    cv2.line(im,(x,y),(x,y+p*20),(31,196,255),4,cv2.LINE_AA)
        x,y=int(779-u*92),int(439-u*80)
        cursor=np.array([[x,y],[x+4,y+36],[x+13,y+27],[x+23,y+43],[x+31,y+38],[x+21,y+22],[x+35,y+21]],dtype=np.int32)
        cv2.polylines(im,[cursor],True,(13,15,16),5,cv2.LINE_AA);cv2.fillPoly(im,[cursor],(238,246,255),cv2.LINE_AA)
        if t>=11:cv2.circle(im,(x,y),12+(t-11)*6,(26,200,255),2,cv2.LINE_AA)
    for i,(a,b) in enumerate([(1010,1108),(1144,1247),(1368,1468)]):
        if a<=f<b:
            q=f-a;over(im,sales(i),971,86-(1-ss(q/6))*50,fad(f,a,b,6),1+.045*math.exp(-.17*q)*math.sin(q))
    if f in flash:
        p=flash[f];im=cv2.convertScaleAbs(im,alpha=1-p,beta=255*p)
    return im
def read_raw(k):
    p=W/(k+'.bgra')
    if not p.exists():raise FileNotFoundError(f'Rerun record.ps1 to obtain {k}')
    return np.memmap(p,dtype='u1',mode='r',shape=(p.stat().st_size//8294400,1080,1920,4))
def frames(only=None):
    for a,b,k,j,step in CUTS:
        if only is not None and not any(a<=f<b for f in only):continue
        raw=read_raw(k) if k[0]!='!' else None
        for f in range(a,b):
            if only is not None and f not in only:continue
            if k=='!black':im=np.zeros((1080,1920,3),'uint8')
            elif k[0]=='!':im=titles(k[1:],f-a)
            else:im=decorate(raw[j+(f-a)*step],f)
            yield f,im
def preview():
    arr=[]
    for f,im in frames([59,357,398,441,480,565,610,715,890,964,1095,1224,1420,1483,1580,1781]):
        cv2.imwrite(str(W/f'p{f}.jpg'),im,[cv2.IMWRITE_JPEG_QUALITY,97])
        arr.append(cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA))
    cv2.imwrite(str(W/'layout.jpg'),np.vstack([np.hstack(arr[i:i+4]) for i in range(0,len(arr),4)]),[cv2.IMWRITE_JPEG_QUALITY,95])
COLOR=['-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709']
def encode():
    t=perf_counter()
    cmd=[FF,'-y','-nostdin','-loglevel','warning','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','30','-i','pipe:0','-an',
         '-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',*COLOR,
         '-c:v','libx264','-profile:v','high','-level:v','4.1','-preset','medium','-crf','16','-maxrate','25M','-bufsize','36M','-threads','10',
         '-g','60','-keyint_min','10','-force_key_frames','0,3.5,6.5,9.5,13,14.5,15,18.5,19.2,22,24.5,26,29.2,30,33.5,38,42,49,57,57.8',
         '-movflags','+faststart',W/'picture.mp4']
    save(L/'video_command.json',list(map(str,cmd)))
    with (L/'picture.log').open('w') as log,sp.Popen(cmd,stdin=sp.PIPE,stderr=log) as process:
        for f,im in frames():
            if f%90==0:print(f,'/',1815,round(perf_counter()-t,1),flush=True)
            process.stdin.write(memoryview(np.ascontiguousarray(im)))
        process.stdin.close()
        if process.wait():raise RuntimeError((L/'picture.log').read_text())
    print('video Mbps (container)',(W/'picture.mp4').stat().st_size*8/60.5e6)
if __name__=='__main__': preview() if '--preview' in sys.argv else encode()
