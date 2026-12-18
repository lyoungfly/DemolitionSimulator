"""Compact high quality RGB archive of used viewport takes (before titles, UI included).
The original master is encoded from the raw UE buffers, not from these review copies."""
from take_data import *
import subprocess as sp
def archive():
    takes=read(L/'takes.json')
    names=list(dict.fromkeys(v['name'] for v in read(L/'timeline.json') if not v['name'].startswith('!')))
    archive=[]
    for k in names:
        meta=takes[k];src=W/(k+'.bgra');out=D/'clips'/(k+'.mkv')
        assert src.stat().st_size==meta['frames']*8294400
        sp.run([str(FF),'-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-framerate',str(meta['fps']),'-i',src,'-an','-c:v','libx264rgb','-crf','10','-g','30','-threads','6','-preset','veryfast','-pix_fmt','bgr0',out],check=True)
        res=sp.run([str(FF),'-nostdin','-loglevel','error','-progress','pipe:1','-i',out,'-f','null','-'],check=True,capture_output=True).stdout
        count=int(re.findall(rb'(?m)^frame=(\d+)',res)[-1]);assert count==meta['frames']
        archive.append(dict(name=k,frames=count,bytes=out.stat().st_size,sha256=sha(out),fps=meta['fps']))
        print(k,count,out.stat().st_size,flush=True)
    save(L/'archive.json',archive)
if __name__=='__main__':
    if '--restore' in sys.argv:
        for entry in read(L/'archive.json'):
            k=entry['name'];dest=W/(k+'.bgra')
            if dest.exists():continue
            src=D/'clips'/(k+'.mkv');assert sha(src)==entry['sha256']
            W.mkdir(exist_ok=True)
            sp.run([str(FF),'-v','error','-nostdin','-n','-i',src,'-pix_fmt','bgra','-f','rawvideo',dest],check=True)
            assert dest.stat().st_size==entry['frames']*8294400
    else:archive()
