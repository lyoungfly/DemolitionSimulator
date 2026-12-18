"""Cross-check immutable v1 timings, UE runtime evidence and machine-readable acceptance."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
import numpy as np
from scipy.io import wavfile
from PIL import Image

root=Path(__file__).resolve().parents[1]
out=root/'Saved/UpgradeA'
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def write(name,doc):
    (out/name).write_text(json.dumps(doc,indent=2,ensure_ascii=False),'utf8')
def stats(frames):
    ms=sorted(float(x['wall_ms']) for x in frames)
    assert len(ms)>50 and min(ms)>0
    return dict(frames=len(ms),seconds=round(sum(ms)/1000,4),average_fps=round(1000*len(ms)/sum(ms),2),
                p50_ms=round(ms[math.ceil(.5*len(ms))-1],3),p95_ms=round(ms[math.ceil(.95*len(ms))-1],3),
                max_ms=round(max(ms),3),peak_active_rigid_bodies=max(int(x['awake_rigid_bodies']) for x in frames))
def loadcsv(p):
    return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def log(k):return (out/(k+'.log')).read_text(encoding='utf-8-sig',errors='replace')

def check_events(key):
    data=read(out/(key+'_events.json'))
    txt=log(key)
    assert 'DSA_PASS '+key in txt and not re.search('DS5_FAIL|Fatal error:|Ensure condition failed:|LogTemp: Error:|Failed to compile Material',txt),key
    assert data['loaded']==119 and data['peak_voices']<=20 and data['peak_launches']<=10 and data['peak_roots']<=3
    if key!='BM':
        assert data['chain_count']==56 and data['chain_gold']==9974 and data['wave_ticks']>=19
        assert 'DSA_AIM focus=FC.Taihe.FC_01.0025 short=0.0' in txt and 'lost=1275 shot=1' in txt and 'lost=2800 shot=3' in txt
    if key=='Benchmark':
        assert '-nosound' in txt and data['captures']==0
        return data
    assert data['device'] and data['mix_rate']==48000 and data['mix_channels']>=1
    assert .00001<data['mix_rms']<.6 and .001<data['mix_peak']<.99,(key,data)
    pcm=np.fromfile(out/(key+'_mix.pcm'),dtype='<i2').reshape(-1,data['mix_channels'])
    assert abs(abs(pcm.astype(float)).max()/32767-data['mix_peak'])<.0001
    wavfile.write(out/(key+'_Gameplay.wav'),data['mix_rate'],pcm)
    return data
def compare():
    old=root/'Saved/Phase5'
    before=read(old/'e2e_report.json')['maps']['FC']['performance']['after_last_support_failure_until_exit']
    baseline=[x for x in loadcsv(old/'FC_frames.csv') if 18965<=int(x['frame'])<19160 and x['tier']=='4']
    assert stats(baseline)==before
    events=check_events('Benchmark')
    frames=[x for x in loadcsv(out/'Benchmark_frames.csv') if int(x['frame'])>=events['break_frame']]
    keep=[]
    elapsed=0
    for row in frames:
        keep.append(row)
        elapsed+=float(row['wall_ms'])
        if elapsed>=4338.4:break
    after=stats(keep)
    assert after['seconds']>=4.338 and int(keep[-1]['chain'])==56
    result=dict(gpu=events['gpu'],rhi=events['rhi'],viewport=[1600,900],sound=False,base='FC.Taihe.FC_01.0025',
                v1=before,phase_a=after,fps_ratio=round(after['average_fps']/before['average_fps'],3),
                p95_reduction_percent=round(100*(1-after['p95_ms']/before['p95_ms']),2),
                event=events,first=keep[0]['frame'],last=keep[-1]['frame'])
    write('collapse_compare.json',result)
    return result
def check_landmarks():
    inventory=read(root/'Exchange/file_inventory.json')
    original=out/'Original'
    totals={}
    catalog=digest(root/'docs/MODULE_CATALOG.json')
    for key in ('BM','WH','FC'):
        models=[(name,rec) for name,rec in inventory.items() if name.startswith(key+'/')]
        assert len(models)==len(list((root/'Exchange'/key).rglob('*.glb')))
        for name,rec in models:
            assert digest(root/'Exchange'/name)==rec['sha256'],name
        assert len(list((root/'Content/Demolition/Landmarks'/key).rglob('*.uasset')))==len(models)
        current=read(root/'Exchange'/key/'level.json')
        assert current.pop('catalog_sha256')==catalog
        if (original/(key+'_level.json')).is_file():
            old=read(original/(key+'_level.json'))
            old.pop('catalog_sha256')
            assert old==current
        totals[key]=len(models)
    assert sum(totals.values())==1286
    if (original/'Config/DefaultEngine.ini').is_file():
        assert digest(original/'Config/DefaultEngine.ini')==digest(root/'Config/DefaultEngine.ini')
    return totals

def audition():
    # A/B listening reel. No gain or dynamics applied, samples are copied bit for bit.
    playlist=[]
    duration=5.5
    source=root/'Exchange/Audio'
    sequence=np.zeros(37*48000,dtype=np.int16)
    for idx,mat in enumerate('GCWSHM'):
        for kind,delay in [('Hit',0.),('Break',1.4),('Crush',4.1)]:
            t=idx*duration+delay
            playlist.append((t,f'SFX_{kind}_{mat}_01'))
    playlist.append((33.,'SFX_Collapse_01'))
    end=0
    for t,clip in playlist:
        sr,x=wavfile.read(source/(clip+'.wav'))
        pos=round(sr*t)
        assert sr==48000 and pos>=end
        end=pos+len(x)
        sequence[pos:end]=x
    wavfile.write(out/'Material_Audition.wav',48000,sequence)
    write('audition_cues.json',[{'seconds':round(sec,2),'clip':name} for sec,name in playlist])

def main():
    live=[check_events(k) for k in ('BM','FC')]
    assert len({e['pid'] for e in live})==2
    played=sum((Counter(d['played']) for d in live),Counter())
    requested=sum((Counter(d['requested']) for d in live),Counter())
    assert all(played[k]>0 for k in ['Swing','Hit','Break','Crush','Collapse','Debris','Excavator','Cash','Upgrade','Ambient','Tension'])
    assert 'DSA_LOOK' in log('BM')
    write('live_audio.json',dict(pid=live[0]['pid'],device=True,loaded=119,played=played,requested=requested,
        peak_voices=max(x['peak_voices'] for x in live),maps=dict(zip(('BM','FC'),live))))
    subprocess.run([sys.executable,str(root/'tools/verify_audio.py')],check=True)
    perf=compare()
    landmarks=check_landmarks()
    audition()
    build=log('Build')
    assert 'Result: Succeeded' in build and 'Compile [x64]' in build and not re.search(r'(?i)(warning|error)\s*(:|[A-Z]+[0-9]+)',build)
    automation=read(out/'Automation/index.json')
    assert automation['succeeded']>=14 and automation['failed']==automation['succeededWithWarnings']==automation['notRun']==0
    assert all(t['state']=='Success' for t in automation['tests'])
    gear=read(out/'gear_import.json')
    assert len(gear['meshes'])==10
    for row in read(root/'Exchange/Equipment/UpgradeA/workshop.json'):
        p=root/'Exchange'/row['source']
        assert digest(p)==row['sha256'] and gear['meshes'][p.stem]==row['triangles']
    for key in ['Twill','Hide']:
        for s in ['BC','N','ORM']:
            p=root/f'Exchange/Equipment/UpgradeA/Textures/T_{key}_{s}.png'
            assert Image.open(p).size==(2048,2048)
    shots={}
    for name in ['01_NewArms_Crosshair','02_Settings_Menu','03_Excavator_RollingCollapse']:
        p=out/(name+'.png')
        with Image.open(p) as im:
            assert im.size==(1600,900) and np.asarray(im).std()>16
        assert name+'.png' in log('FC' if name.startswith('03') else 'BM')
        shots[name]=digest(p)
    assert 'CapturePermanently_IncludingInitialMouseDown' in log('BM') and 'LockOnCapture' in log('BM')
    assert 'DSA_LOOK' in log('BM') and 'left=0' in log('BM') and log('BM').count('kind=punch map=BM')==3
    assert 'DSA_SOLVE heavy=0' in log('FC') and 'DSA_SOLVE heavy=1' in log('FC')
    saves=read(out/'career_before.json')
    for row in saves:
        assert digest(Path(row['Path'])).upper()==row['Hash']
    results=dict(passed=True,landmark_sha256_verified=landmarks,build=dict(errors=0,warnings=0,units=build.count('Compile [x64]')),tests=automation['succeeded'],
                 startup_condition_diagnostics=log('Automation').count('LogAutomationTest: Error: Condition failed'),
                 screenshots=shots,career_unchanged=True,gear=gear,waves=119,counts=played,
                 v1=perf['v1'],phase_a=perf['phase_a'])
    write('results.json',results)
    from review_upgrade_a import generate
    generate(out)
    print(json.dumps(results,indent=2))
if __name__=='__main__':main()
