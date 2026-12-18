"""Extract engine-frame provenance and edit-time sound cues from -DemolitionTrailer."""
from pathlib import Path
from collections import defaultdict,Counter
import json,re,sys,hashlib
import numpy as np
D=Path(__file__).resolve().parents[1]
W=D/'work'
L=D/'logs'
import os,shutil
FF=Path(os.environ.get('FFMPEG') or shutil.which('ffmpeg') or r'E:\soft\oopz\ffmpeg.exe')
NAME='暴力拆迁模拟器_宣传片_1080p.mp4'
EN='ViolentDemolitionSimulator_Trailer_1080p.mp4'
def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def save(path,d): Path(path).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def logs(tape):
    lines=(L/(tape+'.log')).read_text(encoding='utf-8',errors='replace').splitlines()
    results={}; e=defaultdict(list); frames=defaultdict(list)
    for line in lines:
        if 'DST_' not in line:continue
        tag,*args=line[line.index('DST_'):].split()
        if tag=='DST_DEVICE': device=' '.join(args)
        if tag=='DST_SOUND':
            f,kind,key,pitch=args
            e[int(f)].append(dict(event=kind,key=key,pitch=float(pitch)))
        elif tag=='DST_PAY':
            f,obj,material,gold,hp,bp,wallet,_=args
            e[int(f)].append(dict(event='payout',asset=obj,mat=material,cash=int(gold)*10,lost_hp=int(hp),break_bp=int(bp),wallet=int(wallet)*10))
        elif tag=='DST_BUCKET':
            e[int(args[0])].append(dict(event='hydraulic',heavy=int(args[2])))
        elif tag=='DST_ROLL':
            take,n,hud,delta=args
            results[take]=dict(log=tape,device=device,frames=int(n[2:]),hud=bool(int(hud[4:])),fps=round(1/float(delta[3:])))
        elif tag=='DST_FRAME':
            take,i,f,t,dt,tier,menu,cash,combo,cg,chain,sg,awake,charge,x,y,z,pitch,yaw,cab,boom,speed,focus=args
            frames[take].append(dict(i=int(i),ue=int(f),time=float(t),dt=float(dt),tier=int(tier),menu=bool(int(menu)),cash=int(cash)*10,combo=int(combo),combo_usd=int(cg)*10,chain=int(chain),chain_usd=int(sg)*10,awake=int(awake),charge=float(charge),eye=[float(x),float(y),float(z)],look=[float(pitch),float(yaw)],cab=float(cab),boom=float(boom),track=float(speed),focus=focus))
        elif tag=='DST_CUT':
            results[args[0]]['cut']=True
    for name,a in results.items():
        fr=frames[name]
        a['data']=fr
        for v in fr: v['events']=e[v['ue']]
        if not a.get('cut'):continue
        assert len(fr)==a['frames'] and all(v['i']==i and v['ue']==fr[0]['ue']+i and abs(v['dt']-1/a['fps'])<1e-6 for i,v in enumerate(fr)),name
        assert max(abs((v['time']-fr[0]['time'])-i/a['fps']) for i,v in enumerate(fr))<.0001
        a['first_ue']=fr[0]['ue'];a['last_ue']=fr[-1]['ue']
    return results
def report(tape):
    for name,a in logs(tape).items():
        fr=a['data']
        if not fr:continue
        pays=[(v['i'],event['asset'].split('.')[-2],event['cash'],event['break_bp']) for v in fr for event in v['events'] if event['event']=='payout']
        peak=max(fr,key=lambda v:v['combo'])
        print(name,'read',len(fr),'/',a['frames'],'fps',a['fps'],'combo',peak['combo'],peak['combo_usd'],'chain',max(v['chain'] for v in fr),'$end',fr[-1]['cash'],'peakCharge',max(v['charge'] for v in fr),'events',len(pays),pays[:6])
if __name__=='__main__':
    for tape in sys.argv[1:]:
        report(tape)
