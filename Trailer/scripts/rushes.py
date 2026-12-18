"""Read-only montages of actual native viewport readbacks for shot selection."""
from pathlib import Path
import numpy as np,cv2,sys
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
work=root/'work'
def read(name,indices):
    p=work/(name+'.bgra')
    if name.startswith('@'):
        p=root.parent/'Saved'/'UpgradeB'/(name[1:]+'.png')
        yield name,cv2.imread(str(p))
        return
    if not p.exists(): return
    f=np.memmap(p,dtype='u1',mode='r',shape=(p.stat().st_size//8294400,1080,1920,4))
    for i in indices or [0,len(f)//2,len(f)-1]:
        if -len(f)<=i<len(f): yield f'{name}   /   {i}',f[i][:,:,:3]
def montage(args,cols=3,w=544):
    l=[]
    for arg in args:
        a=arg.split(':')
        for name,im in read(a[0],list(map(int,a[1:]))):
            small=cv2.resize(im,(w,round(w*9/16)),interpolation=cv2.INTER_AREA)
            sub=np.full((26,w,3),23,'uint8')
            cv2.putText(sub,name,(9,19),cv2.FONT_HERSHEY_DUPLEX,.52,(220,230,244),1,cv2.LINE_AA)
            l.append(np.vstack((small,sub)))
    while len(l)%cols: l.append(np.zeros_like(l[0]))
    if l: cv2.imwrite(str(work/'rush.jpg'),np.vstack([np.hstack(l[i:i+cols]) for i in range(0,len(l),cols)]),[cv2.IMWRITE_JPEG_QUALITY,92])
if __name__=='__main__': montage(sys.argv[1:])
