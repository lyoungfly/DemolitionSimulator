"""Validate PCM, import receipts and independent standalone playback telemetry."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
import json, hashlib, sys, csv
root=Path(__file__).resolve().parents[1]
out=root/'Saved/UpgradeA'
base=root/'Exchange/Audio'
def read(p): return json.loads(p.read_text('utf-8-sig'))
manifest=read(base/'manifest.json')
rows=[]
names={r['name'] for r in manifest}
assert names=={f.stem for f in base.glob('*.wav')} and len(names)==len(manifest)
for key,n in [('Swing_'+k,3) for k in ('Fist','Wood','Iron','Heavy')]+[(a+'_'+k,n) for a,n in [('Hit',4),('Break',4),('Crush',3)] for k in 'GCWSHM']+[('Debris_'+k,4) for k in 'GWM']+[('Collapse',4),('Reject',4),('Excavator',6),('UI',5)]:
    assert sum(s.startswith('SFX_'+key+'_') for s in names)>=n,key
for r in manifest:
    p=base/(r['name']+'.wav')
    sr,pcm=wavfile.read(p)
    assert sr==48000 and pcm.ndim==1 and pcm.dtype==np.int16 and len(pcm)>0,p
    x=pcm.astype(float)/32768
    rms=float(np.sqrt(np.mean(x*x)))
    peak=float(np.abs(x).max())
    sec=len(x)/sr
    assert .005<rms<.50 and .20<peak<.99 and .12<sec<10,p
    if 'Collapse' in p.stem: assert 1.8<=sec<=3.5
    assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
    rows.append(dict(**r,rms=round(rms,6),peak=round(peak,6),dbFS=round(20*np.log10(rms),2)))
assert len({r['sha256'] for r in rows})==len(rows)
result=dict(pcm_pass=True,format='mono PCM16 48000 Hz',waves=len(names),peak=max(r['peak'] for r in rows),
            rms_range=[min(r['rms'] for r in rows),max(r['rms'] for r in rows)],assets=rows)
if '--pcm' not in sys.argv:
    imp=read(out/'audio_import.json')
    assert {a['package'].split('/')[-1] for a in imp['assets'] if a['cls']=='SoundWave'}==names
    for a in imp['assets']:
        assert (root/'Content'/(a['package'][6:]+'.uasset')).stat().st_size>1024
    imported={a['package'].split('/')[-1]:a for a in imp['assets']}
    assert len(imported)==len(imp['assets'])==len(rows)
    with (out/'audio_manifest.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        bank=csv.writer(fp)
        bank.writerow(['name','source','UE_package','class','loop','seconds','sample_rate','bits','rms','peak','dBFS','sha256'])
        for r in rows:
            name=r['name']
            meta=imported[name]
            assert meta['loop']==r['loop'],name
            bank.writerow([name,'Exchange/Audio/'+name+'.wav',meta['package'],meta['cls'],meta['loop'],round(r['seconds'],5),48000,16,r['rms'],r['peak'],r['dbFS'],r['sha256']])
    live=read(out/'live_audio.json')
    assert live['pid']!=imp['pid'] and live['loaded']==len(names) and live['device']
    for k in ('Swing','Hit','Break','Crush','Collapse','Debris','Excavator','Cash','Upgrade'):
        assert live['played'].get(k,0)>0,k
    assert live['peak_voices']<=20
    result.update(imported=len(imp['assets']),import_pid=imp['pid'],live=live,passed=True)
(out/('pcm_verify.json' if '--pcm' in sys.argv else 'audio_verify.json')).write_text(json.dumps(result,indent=2),'utf8')
print({k:v for k,v in result.items() if k!='assets'})
