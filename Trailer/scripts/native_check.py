"""Verify the timed gameplay regions against the original UE frame buffers before cleanup."""
from take_data import *
from edit import CUTS, TAPES
import csv,cv2,subprocess as sp
cv2.setNumThreads(4)
def check():
    uncut=read(L/'takes.json')
    archives=read(L/'archive.json')
    game={v[2] for v in CUTS if v[2][0]!='!'}
    assert game=={e['name'] for e in archives}
    assert sum(x['frames'] for x in archives)==2883
    for f in archives:
        p=D/'clips'/(f['name']+'.mkv')
        assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
    allfiles={p.stem:p.stat().st_size for p in W.glob('*.bgra')}
    assert all(allfiles[k]==8294400*v['frames'] for k,v in uncut.items())
    assert all(n%8294400==0 for n in allfiles.values())
    idx={t:tape for tape in TAPES for t in logs(tape)}
    assert idx=={k:v['log'] for k,v in uncut.items()}
    triples={}
    for a,b,k,start,step in CUTS:
        if k[0]!='!':
            for f in range(a,b):triples[f]=(k,start+(f-a)*step)
    with (L/'frames.csv').open(encoding='utf-8-sig') as file:timeline=list(csv.DictReader(file))
    assert [(int(float(d['frame'])),d['take'],int(d['source'])) for d in timeline]==[(f,*r) for f,r in triples.items()]
    assert all(uncut[t['take']]['first_ue']+int(t['source'])==int(t['ue']) for t in timeline)
    assert all(round(float(t['frame'])*1600)==int(t['sample']) for t in timeline)
    # Compare the action area only. Animated type, HUD framing, fades, grade
    # and white impact flashes need not match original pixel intensities.
    def centered(im):
        y=cv2.cvtColor(im[35:135,26:294],cv2.COLOR_BGR2GRAY).astype('f')
        y-=y.mean()
        return y/(np.sqrt(np.mean(y*y))+1e-7)
    cmd=[FF,'-nostdin','-loglevel','error','-xerror','-i',D/EN,'-an','-vf','scale=320:180:in_color_matrix=bt709:in_range=tv:out_range=pc:flags=area','-pix_fmt','bgr24','-vsync','0','-f','rawvideo','pipe:1']
    results=[];mapping={};refs=set()
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        for f in range(1815):
            dst=np.frombuffer(proc.stdout.read(320*180*3),dtype='u1').reshape(180,320,3)
            if f not in triples:continue
            name,i=triples[f]
            if name not in mapping:
                mapping[name]=np.memmap(W/(name+'.bgra'),mode='r',dtype='u1',shape=(uncut[name]['frames'],1080,1920,4))
            raw=mapping[name][i]
            digest=hashlib.sha256(raw).hexdigest()
            tiny=cv2.resize(np.asarray(raw),(320,180),interpolation=cv2.INTER_AREA)[:,:,:3]
            score=float((centered(tiny)*centered(dst)).mean())
            results.append((f,name,i,uncut[name]['first_ue']+i,digest,round(score,6)))
            refs.add(digest)
        assert not proc.stdout.read() and proc.wait()==0
    with (L/'native_match.csv').open('w',encoding='utf-8',newline='') as out:
        w=csv.writer(out);w.writerow(['frame','take','native_frame','engine_frame','native_bgra_sha256','center_luma_correlation']);w.writerows(results)
    values=np.array([v[-1] for v in results])
    report=dict(master_sha256=sha(D/NAME),mirror_identical=sha(D/NAME)==sha(D/EN),
                before_cleanup_bgra_bytes=sum(allfiles.values()),temporary_bgra_frames=sum(allfiles.values())//8294400,
                files_before_cleanup=allfiles,valid_production_takes=len(uncut),production_frames=sum(v['frames'] for v in uncut.values()),
                kept_clips=len(archives),kept_source_frames=sum(v['frames'] for v in archives),all_clip_hashes_verified=True,
                native_timeline_frames=len(results),unique_raw_frame_hashes=len(refs),
                comparison='Every gameplay frame decoded from the final English MP4 was compared to its original UE BGRA source. Pearson correlation on 320x180 luma, x=[26,294), y=[35,135).',
                median_correlation=round(float(np.median(values)),6),minimum_correlation=float(values.min()),least_similar_frames=[results[i][:3]+(results[i][-1],) for i in np.argsort(values)[:5]])
    print(report,flush=True)
    assert len(results)==1503 and report['mirror_identical'] and np.min(values)>.9 and np.median(values)>.98
    save(L/'native_check.json',report)
if __name__=='__main__':check()
