"""Procedural alpha-tested twig atlas and brick bond for Blender site models."""
from pathlib import Path
import numpy as np,cv2 as cv,math,random
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parents[1]/'Exchange/UpgradeB'
D.mkdir(exist_ok=True)
rng=random.Random(9902)
U=rng.uniform
im=Image.new('RGBA',(1024,1024),(72,111,38,0))
pen=ImageDraw.Draw(im)
def delta(p,t,r):return p[0]+r*math.cos(t),p[1]+r*math.sin(t)
def limb(p,t,r,n):
    q=delta(p,t,r)
    pen.line([p,q],(83,71,41,255),1+n*2)
    if n:
        for j in range(4):
            u=.4+j*.19
            limb(delta(p,t,r*u),t+(-1 if j%2 else 1)*U(.25,1.1),r*U(.43,.68),n-1)
    else:
        for j in range(7):
            a=U(0,6.283);b=delta(q,a,U(0,63));w=U(6,14);length=U(14,32)
            def edge(x,y):return delta(delta(b,a,x*length),a+math.pi/2,y*w)
            c=U(.54,1.32);green=(int(76*c),int(110*c),int(43*c),255)
            pen.polygon([edge(i,k) for i,k in [(-.83,0),(-.52,-.64),(-.17,-1),(.45,-.69),(1.1,0),(.52,.59),(-.08,.97),(-.58,.71)]],green)
            pen.line([edge(-.9,0),edge(.84,0)],(int(104*c),int(128*c),int(55*c),255),1)
for j in range(5):limb((487,548),j*math.pi*.4+.2,U(128,244),3)
im.save(D/'T_Bough_BC.png')
n=2048
y,x=np.mgrid[:n,:n].astype('f')/n
rng=np.random.default_rng(946)
f=rng.standard_normal(x.shape,dtype='f')
v=y*24;u=x*8+.5*(np.floor(v)%2)
e=np.minimum(np.abs((u+.5)%1-.5)*3,np.abs((v+.5)%1-.5))+.0065*f
seam=np.clip(2.7-55*e,0,1)
shade=rng.normal(0,15,(24,8))[np.floor(v).astype(int)%24,np.floor(u).astype(int)%8]
rgb=(np.array([147,79,57])+shade[...,None])*(1-seam[...,None])+np.array([158,143,122])*seam[...,None]+f[...,None]*8
Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(D/'T_London_BC.png')
h=-seam*1.91+f*.072
a=np.roll(h,1,1)-np.roll(h,-1,1);b=np.roll(h,-1,0)-np.roll(h,1,0)
field=np.stack([a,b,np.ones_like(h)],-1)
Image.fromarray((128+126*field/np.linalg.norm(field,axis=-1,keepdims=True)).astype('uint8')).save(D/'T_London_N.png')
