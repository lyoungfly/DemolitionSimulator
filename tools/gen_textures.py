"""py -3.11 tools/gen_textures.py [KEY ...]. Linear ORM / OpenGL normals; BC is sRGB."""
from pathlib import Path
import re, json, sys, hashlib
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Exchange/Textures'
OUT.mkdir(exist_ok=True,parents=True)
CAL=OUT.parent/'Calibration'
CAL.mkdir(exist_ok=True)
spec=(ROOT/'docs/LANDMARK_SPECS.md').read_text('utf8').split('## 5. ')[1].split('## 6. ')[0]
swatches={k:(c,int(m),float(r)) for k,c,m,r in re.findall(r'^\|([A-Z]+)\|[^|]+\|#(\w{6})\|([01])\|([\d.]+)\|',spec,re.M)}
assert len(swatches)==22
swatches.update(YEL=('F4AC16',0,.37),STEEL=('33383D',1,.49),RUB=('24272A',0,.79),
    EDGE=('ADB2B1',1,.3),DARK=('252C34',0,.56),GLAZE=('364F5A',0,.16),SAND=('D1B789',0,.62),
    LEATHER=('9B522A',0,.55),CLAY=('B46135',0,.54),CAL=('F5CD52',0,.42),SIGN=('202A34',0,.49),
    FLAG=('192534',0,.66),PLAZA=('ACA899',0,.77),ASH=('C58543',0,.48),CORE=('4A514E',0,.59))
from ceremonial_maps import library,paint
swatches.update(library)
HERO='LS MA HM WS PL OAK RED TILE GR GD RG POLY BR PAT GOLD PLAZA LAWN BRICK PARQUET LAC'.split()
def rgb(s):return np.array(list(bytes.fromhex(s)),np.float32)
def png(path,arr):
    Image.fromarray(np.clip(arr,0,255).astype('uint8')).save(path,compress_level=3)
def label(base,k,n):
    im=Image.new('RGB',(n,n),'#'+base)
    d=ImageDraw.Draw(im)
    def txt(x,y,text,size,color='#F0EDE2',font='arial'):
        d.text((x*n,y*n),text,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',round(size*n)),anchor='mm')
    if k=='CAL':
        for i in range(101):
            h=.13 if i%10==0 else (.072 if i%5==0 else .036)
            x=i*(n-1)/100
            for a,b in [(0,h),(1-h,1)]: d.line((x,a*n,x,b*n),'#152736',6 if i%10==0 else 3)
        txt(.5,.46,'1 m',.34,'#172838','arialbd')
        txt(.5,.71,'FRONT    >    +U',.078,'#172838','arialbd')
        txt(.5,.212,'+H  UP',.047,'#172838')
    if k=='SIGN':
        txt(.49,.124,'The British',.146,font='times')
        txt(.49,.252,'Museum',.161,font='times')
        d.line((n*.1,n*.37,n*.9,n*.37),'#C99C55',7)
        for i,t in enumerate(['01    Great Court','04    Egypt','18    Parthenon']):
            txt(.48,.49+.125*i,t,.081)
        txt(.5,.91,'G A L L E R I E S    >',.055,'#E5B964')
    if k=='FLAG':
        # Two independently typeset textiles in one atlas. Preserve glyph aspect
        # at the portico (2 x 5.862) and at the drum (2 x 14.694).
        for j,ratio in enumerate([2.931,7.347]):
            a=Image.new('RGB',(960,round(960*ratio)),'#192534' if not j else '#151D2A')
            pen=ImageDraw.Draw(a)
            height=a.height
            def letter(y,t,sz,c='#F4EEDD',f='times'):
                pen.text((480,y),t,fill=c,font=ImageFont.truetype('C:/Windows/Fonts/'+f+'.ttf',sz),anchor='mm')
            letter(255,'The British',163)
            letter(405,'Museum',190)
            pen.line((113,559,847,559),'#C69C57',6)
            mid=height-1160
            for r in (312,358,369):pen.ellipse((480-r,mid-r,480+r,mid+r),outline='#DEB477',width=5)
            for i in range(24):
                t=i*np.pi/12
                pts=[(480+r*np.cos(t+b),mid+r*np.sin(t+b)) for r,b in [(36,0),(206,.115),(292,0),(206,-.115)]]
                pen.polygon(pts,fill='#DBB678' if i%2 else '#B78A46')
            if j:
                strip=Image.new('RGB',(3968,492),'#151D2A')
                ImageDraw.Draw(strip).text((1984,246),'Egyptian sculpture',font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',426),anchor='mm',fill='#E5CE9C')
                a.paste(strip.transpose(Image.Transpose.ROTATE_90),(234,829))
            else:letter(894,'R O O M   0 4',71,'#DCB374','arial')
            letter(height-504,'E G Y P T',157,'#EBC884')
            letter(height-281,'G R O U N D    F L O O R',47,'#DDD7C1','arial')
            im.paste(a.resize((n//2,n),Image.Resampling.LANCZOS),(j*n//2,0))
    return np.array(im,dtype=np.float32)
def sample(k,n):
    # Integer lattice wrapped before filtering, including anisotropic rain and wood.
    rng=np.random.default_rng(151613+sum(map(ord,k)))
    def noise(a,b=None):
        b=b or a
        q=rng.standard_normal((b,a),dtype=np.float32)
        if a==b==n:return q
        return cv.remap(q,(X*a).astype('float32'),(Y*b).astype('float32'),cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    base,metal,rough=swatches[k]
    v=np.arange(n,dtype='float32')/n
    X,Y=np.meshgrid(v,v)
    f=noise(n)
    mid=noise(163)
    cloud=noise(5)*.57+noise(14)*.31+noise(37)*.2+noise(78)*.12
    val=cloud*6+mid*2+f*3
    height=.06*f+cloud+.07*mid
    col=rgb(base)
    occl=np.ones_like(f)
    mm=occl*metal
    r=rough+.014*cloud+.009*f
    def tint(c,mask):
        nonlocal col
        col=col+(np.asarray(rgb(c))-col)*np.clip(mask,0,1)[...,None]
    def edge(p):return abs((p+.5)%1-.5)
    if k in ['LS','PLAZA','HM','WS','PL']:
        pore=np.maximum(0,mid*.55+f*.55-1.32)
        val-=pore*33
        height-=.65*pore
        if k in ['LS','PLAZA']:
            rows=10 if k=='LS' else 7
            y=Y*rows
            dist=np.minimum(edge(X*(5 if k=='LS' else 7)+(.5*(np.floor(y)%2) if k=='LS' else 0))*1.3,edge(y))
            seam=np.exp(-(dist/.013)**2)
            rain=np.maximum(0,noise(122,4)+.7*noise(367,7)+.45*cloud-.42)
            val+=noise(25)*3-13*rain-41*seam-12*np.exp(-dist*17)+6*np.sin(np.floor(y)*12)
            height-=1.54*seam+.16*rain
            occl-=.21*seam
            r+=rain*.014
        elif k=='WS':tint('C4BCAD',np.maximum(0,cloud+.21*mid-.81)*.22)
        elif k=='HM':val=val*.57+3*noise(577)
    if k=='MA':
        band=Y*4+X*3+cloud*.44+.05*noise(89)+.014*mid
        vein=np.exp(-edge(band)*40)+.31*np.exp(-edge(Y*3-X*5+.24*cloud)*35)
        val=val*.55-32*vein-10*np.exp(-edge(band)*9)
        height=height*.23-.24*vein
        r+=.05*vein
    if k in ('GR','RG','GD','CORE'):
        chip=noise(506)+.47*noise(924)+.35*f
        val+=12*chip+14*np.tanh(chip*2)+7*mid
        tint('372F31',np.maximum(-chip-1,0)*.49)
        height+=chip*.13
        if k=='RG':
            layer=np.clip((Y-.62+.06*cloud+.083*np.sin(2*np.pi*X))*6,0,1)
            tint('51484A',layer*.71)
            val+=noise(1021)*6
        if k=='GD':
            # BM07, Rosetta Stone.JPG, Hans Hillewaert, CC BY-SA 4.0. Reproject
            # the writing plane only. Recover strokes by local background removal.
            src=np.array(Image.open(ROOT/'references/british_museum/BM07_rosetta_inscription.jpg').convert('L'),np.float32)
            ax=64+X*(1198+Y*370)-Y*12
            ay=12+Y*(1965+X*314)-X*68
            a=cv.remap(src,ax,ay,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            mask=np.clip((a-cv.GaussianBlur(a,(0,0),4)-6)/35,0,1)
            mask*=np.clip((cv.GaussianBlur(a,(0,0),12)-16)*.061,0,1)
            mask*=np.clip(45*np.minimum.reduce([X,1-X,Y,1-Y]),0,1)
            # The cut is concave and catches chalk-coloured dust at the lip.
            val=val*.28-13+mask*139+.13*(cv.GaussianBlur(a,(0,0),16)-68)
            height=.04*f+cloud*.18-2.2*cv.GaussianBlur(mask,(0,0),.75)
            r+=.066*mask
            png(OUT/'T_GD_Mask.png',mask*255)
    if k in ('OAK','ASH','RED','LAC'):
        warp=X+.013*noise(11,4)+.002*noise(48,8)
        wave=np.sin(2*np.pi*(warp*57+.34*noise(18,5)))
        fibre=noise(600,10)+.42*noise(1672,50)
        g=8*fibre+wave*6-np.maximum(0,wave-.62)*45+noise(54,4)*12
        s=1 if k in ('OAK','ASH') else .16
        val+=s*g
        height=s*(.085*fibre+.08*wave)+.02*f
    if k=='POLY':
        im=Image.new('RGB',(n,n),'#174C54')
        d=ImageDraw.Draw(im)
        gold='#F6CE76'
        for i in range(-1,5):
            x=i*512
            for j in range(2):
                y=j*1024+512
                for h,c in [(498,'#183E77'),(421,'#337560'),(325,'#173E53')]:
                    d.polygon([(x-256,y),(x,y-h),(x+256,y),(x,y+h)],fill=c,outline=gold,width=9)
                for s in [-1,1]:
                    for a in range(5):
                        rot=a*.65+.26
                        u=x+np.cos(rot)*129
                        w=y+s*(65+np.sin(rot)*138)
                        d.ellipse((u-46,w-55,u+46,w+55),fill='#347F79',outline=gold,width=8)
                for h in [97,69,29]:
                    d.ellipse((x-h,y-h,x+h,y+h),fill='#1C425B' if h>30 else '#E8AE45',outline=gold,width=7)
        # Repeat the original 2 m register over both halves at 4K.
        if n==4096:
            for a,b in ((2048,0),(0,2048),(2048,2048)):
                im.paste(im.crop((0,0,2048,2048)),(a,b))
        col=np.array(im,np.float32)
        mm=(col[...,0]>159).astype('float32')
        height=mm*.96+.036*f
        r-=mm*.15
        png(OUT/'T_POLY_Mask.png',mm*255)
    if k=='TILE':
        rib=np.cos(X*32*np.pi)
        val+=rib*17-32*edge(Y*8)**8
        height=rib*1.8+.024*f
        r-=rib*.04
    if k in ('BR','IR','GOLD','PAT','YEL','STEEL','EDGE','RUB','LEATHER','DARK'):
        brush=noise(32,1460)
        wear=np.maximum(noise(35,700)*.35+cloud*.66+.27*mid-1.17,0)
        height=.043*f+.031*brush-.32*wear
        val+=brush*3-38*wear
        if k in ('YEL','DARK'):
            mm=np.clip(wear*1.22,0,1)
            tint('686860',mm)
        if k=='PAT':
            tint('69A78F',cloud*.82)
            tint('75472D',-cloud-.22)
            height+=.23*noise(384)
        if k=='RUB':height+=.13*np.cos(2*np.pi*144*(X+Y))*np.cos(2*np.pi*144*(X-Y))
        if k=='LEATHER':height+=.19*abs(noise(450))
    if k in ('GL','CR','GLAZE'):
        val*=.13
        r=rough+.004*cloud
        height=.014*cloud+.0015*f
    if k in ('CE','CLAY'):
        height=.045*noise(38,249)+.021*f
        val+=noise(7,397)*2
    if k=='FAB':height=.25*np.sin(1950*X)*np.cos(1950*Y)
    if k in ('SIGN','FLAG','CAL'):
        col=label(base,k,n)
        height=cv.GaussianBlur((col[...,0]<86).astype('float32'),(0,0),3)*6 if k=='CAL' else height*.13
        val*=.26
    if k in library:
        col,val,mm,r,height=paint(k,n,col,val,mm,r,height,cloud,f,X,Y,noise)
        if k in ('HEXI','PLAQUE','BROCADE','DRAGON','TABLET'):png(OUT/f'T_{k}_Mask.png',mm*255)
    if k in HERO:
        # Wrapped high-band topography. Cavities affect all three maps together.
        grain=noise(1680)+.46*f
        if k in ('LS','PLAZA','HM','WS','PL','MA','GR','RG','GD','BRICK'):
            pits=np.clip(.85*grain+.42*noise(670)+.37*mid-1.33,0,1)
            flow=np.maximum(0,noise(143,5)*.57+noise(541,14)*.21+cloud*.51-.42)
            if k in ('HM','MA'):
                fault=X*3-Y*2+.16*noise(6)+.06*noise(21)+.018*noise(70)+.004*mid
                vein=np.exp(-edge(fault)*76)+.35*np.exp(-edge(fault+.072*cloud)*28)
                val-=vein*29+flow*9
                height-=.36*vein
                r+=.08*vein
                if k=='HM':col=rgb('D1D0CA')
            elif k in ('LS','WS','PL'):val-=flow*19
            if k in ('LS','PLAZA'):
                occl-=seam*.44
                r-=np.clip(.05-.11*cloud,0,.23) if k=='PLAZA' else .015
                height-=seam*1.9
            val-=pits*21
            height+=.05*grain-.38*pits
            occl-=.31*pits+.08*flow
            r+=.062*pits+.025*grain
        if k in ('OAK','LAC','RED','PARQUET'):
            ducts=np.maximum(0,noise(1880,82)+.45*noise(890,21)-1.14)
            amt=1 if k in ('OAK','PARQUET') else .28
            val-=13*ducts*amt
            height-=.26*ducts*amt
            r+=.046*ducts
        if k=='TILE':
            batch=noise(16,8)[(Y*8).astype(int)*(n//8),(X*16).astype(int)*(n//16)]
            glaze=np.exp(-edge(X*21+Y*13+.36*noise(46)+.046*mid)*96)
            val+=batch*8-glaze*17
            r+=.042*batch+.11*glaze
            height-=.28*glaze
            col=rgb('DA8E20')+batch[...,None]*np.array([2,6,4],np.float32)
        if k in ('BR','GOLD','PAT','POLY'):
            r+=.037*grain+.14*np.maximum(0,cloud-.5)
            height+=.036*grain
        if k=='LAWN':
            blades=noise(1964,467)+.62*grain
            col=rgb('63853C')
            val+=7*blades
            height+=.12*blades
        dent=np.maximum(0,cv.blur(height,(9,9))-height)
        occl=np.clip(occl-.28*dent,.16,1)
        r=np.clip(r+.09*dent,.11,.99)
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*.57
    dy=(np.roll(height,-1,0)-np.roll(height,1,0))*.57
    norm=1/np.sqrt(1+dx*dx+dy*dy)
    png(OUT/f'T_{k}_BC.png',col+val[...,None])
    png(OUT/f'T_{k}_N.png',127.5+127.5*np.stack([-dx*norm,dy*norm,norm],-1)+.5)
    png(OUT/f'T_{k}_ORM.png',np.stack([occl,r,mm],-1)*255+.5)
    if k=='CAL':
        png(CAL/'T_CAL_N_DirectX.png',128+127.5*np.stack([-dx*norm,-dy*norm,norm],-1))
def micro():
    n=2048
    rng=np.random.default_rng(732)
    X,Y=np.meshgrid(*[np.arange(n,dtype=np.float32)/n]*2)
    def noise(x,y=None):
        y=y or x
        return cv.remap(rng.standard_normal((y,x),dtype=np.float32),X*x,Y*y,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    def emit(k,h):
        dx=(np.roll(h,1,1)-np.roll(h,-1,1))*.5
        dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5
        v=1/np.sqrt(1+dx*dx+dy*dy)
        png(OUT/f'T_Detail_{k}_N.png',128+127*np.stack([dx*v,dy*v,v],-1))
        png(OUT/f'T_Detail_{k}_R.png',128+np.clip(h*131+noise(899)*16,-125,125))
    emit('Stone',.27*noise(780)+.16*noise(n)+.24*noise(220)-.39*np.maximum(noise(560)-1,0))
    emit('Wood',.32*noise(1314,43)+.23*noise(552,16)+.076*noise(n))
    emit('Metal',.19*noise(7,1511)+.09*noise(135,800)+.046*noise(n))
    emit('CeramicPlaster',.12*noise(420)+.09*noise(1556)+.18*noise(84))
    def octave():return sum(noise(i)*w for i,w in [(4,.55),(9,.31),(23,.22),(62,.14),(144,.09),(511,.06)])
    png(OUT/'T_Macro_Variation.png',128+np.stack([octave(),octave(),octave()],-1)*72)

if __name__=='__main__':
    phase_b=sys.argv[1:]==['--upgrade-b']
    if phase_b or not sys.argv[1:]:micro()
    for k in (HERO if phase_b else library if sys.argv[1:]==['--phase2b'] else sys.argv[1:] or swatches):
        print('PBR',k,flush=True)
        sample(k,4096 if k in HERO else 2048)
    info={k:dict(base=s[0],metal=s[1],rough=s[2],ior={'GL':1.52,'CR':1.55}.get(k,1.5)) for k,s in swatches.items()}
    (OUT/'materials.json').write_text(json.dumps(info,indent=2),'utf8')
    (OUT/'CREDITS.txt').write_text('T_GD_* incorporates the reprojected and height-filtered inscription from Rosetta Stone.JPG\n© Hans Hillewaert | https://commons.wikimedia.org/wiki/File:Rosetta_Stone.JPG\nAdapted texture maps distributed under CC BY-SA 4.0 | https://creativecommons.org/licenses/by-sa/4.0/\nNormal maps use tangent +Y. ORM is linear occlusion, roughness, metallic. BaseColor is sRGB.\n','utf8')
    (OUT/'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.png'))},indent=2),'utf8')
    if not sys.argv[1:] or 'CAL' in sys.argv[1:]:
        import subprocess,os
        temp=ROOT/'.tmp'
        temp.mkdir(exist_ok=True)
        subprocess.run([r'E:\blender\blender.exe','--background','--factory-startup','--python-exit-code','1','--python',str(ROOT/'tools/build_calibration.py')],cwd=ROOT,env=dict(os.environ,TEMP=str(temp),TMP=str(temp)),check=True)
