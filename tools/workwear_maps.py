"""Tileable 2K weave and full-grain leather fields, packed ORM and tangent normals."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, minimum_filter
from PIL import Image
out=Path(__file__).resolve().parents[1]/'Exchange/Equipment/UpgradeA/Textures'
out.mkdir(exist_ok=True,parents=True)
n=2048
rng=np.random.default_rng(31202)
y,x=np.ogrid[:n,:n]
def field(r):
    a=gaussian_filter(rng.standard_normal((n,n),dtype=np.float32),r,mode='wrap')
    return a/a.std()
def save(name,m):
    Image.fromarray(np.clip(m,0,255).astype('uint8')).save(out/('T_'+name+'.png'))
def surface(name,col,h,ro):
    detail=h+field(.47)*.17
    col=np.array(col,dtype=np.float32)
    color=col*(1+(.069*field(12)+.032*field(2)+.12*detail)[:,:,None])
    save(name+'_BC',color)
    dx,dy=[(np.roll(detail,-1,ax)-np.roll(detail,1,ax))*.52 for ax in (1,0)]
    scale=127/np.sqrt(1+dx*dx+dy*dy)
    save(name+'_N',np.dstack([128-dx*scale,128+dy*scale,128+scale]))
    save(name+'_ORM',np.dstack([237+12*detail,ro-detail*16+field(4)*7,np.zeros_like(detail)]))
u=x*np.pi/4
v=y*np.pi/4
twill=np.cos(u+.21*np.sin(v))*.5+np.cos(v)*.4+np.cos((u-v)/2)*.58
surface('Twill',[43,71,88],twill+.14*field(1.2),193)
grain=field(2.5)
pores=np.minimum(grain-minimum_filter(grain,4,mode='wrap'),.65)
surface('Hide',[159,83,38],.4*grain+.36*field(.83)+.42*pores,138)
n=256
y,x=np.ogrid[:n,:n]
r=np.hypot(x-128,y-128)/125
alpha=np.clip(1-r**1.5,0,1)**2*np.clip(.8+.21*field(8)+.065*field(2),0,1)
save('Dust',np.dstack([alpha*255]*3))
