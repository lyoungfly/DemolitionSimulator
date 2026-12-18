"""48 kHz stereo offline dub. Invoke edit.py before this script to refresh the EDL.
Original music is composed and synthesized in score.py. All foley comes from Exchange/Audio."""
import csv,subprocess as sp
from scipy.io import wavfile
from scipy import ndimage as ndi
from score import *
from take_data import *
from functools import lru_cache
SAMPLE=R//30
def meter(path):
    st=sp.run([FF,'-hide_banner','-nostats','-i',path,'-vn','-af','loudnorm=I=-14:TP=-1:LRA=10:print_format=json','-f','null','-'],stderr=sp.PIPE,check=True).stderr.decode('utf8',errors='replace')
    j=json.loads(st[st.rfind('{'):st.rfind('}')+1])
    return {k[6:]:float(v) for k,v in j.items() if k.startswith('input_')}
def loud(x):
    # BS.1770 K weighting at 48 kHz, stereo power, 400 ms gating blocks every 100 ms.
    y=s.lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0)
    y=s.lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y,axis=0)
    m=np.sum(y*y,axis=1)
    blocks=np.convolve(m[:len(m)//4800*4800].reshape(-1,4800).mean(1),np.ones(4)/4,'valid')
    absolute=blocks[blocks>10**((-70+.691)/10)]
    gate=absolute[absolute>np.mean(absolute)*.1]
    return -.691+10*np.log10(np.mean(gate))
def mastering(x,ceiling=.831):
    # Remove rumble below audibility. Stereo-linked lookahead avoids image movement.
    x=filt(x,24,'highpass',2)
    x=1.26*np.tanh(x/1.26)
    target=-14.0
    gain=10**((target-loud(x))/20)
    def limit(v):
        peak=np.max(abs(v),axis=1)
        anticipated=ndi.maximum_filter1d(peak,1161,origin=-240)
        response=np.minimum(1.,ceiling/(1e-7+anticipated))
        recovery=np.exp(-1/(.074*R))
        # Attack in advance of the local peak, hold, then release.
        release=s.lfilter([1-recovery],[1,-recovery],1-response)
        g=np.minimum(response,1-release)
        g=ndi.uniform_filter1d(g,313)
        return (v*g[:,None]).astype('f'),float(20*np.log10(g.min()))
    for k in range(4):
        y,reduction=limit(x*gain)
        diff=target-loud(y)
        if abs(diff)<.013:break
        gain*=10**(diff/20)
    return y,reduction
def dub(music):
    bank=defaultdict(list)
    for p in sorted((D.parent/'Exchange'/'Audio').glob('*.wav')):
        sr,z=wavfile.read(p)
        assert sr==R and z.ndim==1 and z.dtype=='int16'
        key=re.sub('_\\d\\d$','',p.stem[4:])
        bank[key].append((p.name,z.astype('f')/32768))
    assert sum(len(v) for v in bank.values())==119
    timeline=read(L/'events.json');edl=read(L/'timeline.json')
    with (L/'frames.csv').open(encoding='utf-8-sig') as handle:
        frames=list(csv.DictReader(handle))
    log=[];plays=Counter();fx=np.zeros((N,2),'f');atmo=np.zeros_like(fx);duck=np.zeros(N,'f')
    rand=np.random.default_rng(59122)
    def sample(key,at,gain,pan=0,pitch=1.,dur=None,reason='cue',bus=fx):
        choices=bank[key];index=plays[key]%len(choices);plays[key]+=1
        file,z=choices[index]
        end=len(z)/R/pitch if dur is None else dur
        a=np.arange(round(end*R))*pitch
        if dur is not None:a%=len(z)
        y=np.interp(a,np.arange(len(z)),z).astype('f')
        if dur is not None:y*=env(time(end),min(.032,end*.15),min(.084,end*.23))
        mix(bus,at,y,gain,pan)
        log.append(dict(file=file,key=key,sample=round(at*R),frame=round(at*30,4),gain=round(gain,6),pan=round(pan,3),pitch=round(pitch,4),origin=reason))
    def dip(sample_at,db,release=.23):
        a=int(.012*R);b=round(R*release)
        u=np.linspace(0,1,a,dtype='f');v=np.linspace(1,0,b,dtype='f')
        shape=np.r_[u*u*(3-2*u),v*v]*(db)
        q=duck[sample_at-a:sample_at+b]
        if len(q)==len(shape):np.maximum(q,shape,out=q)
    # Coverage from actual map cuts. The location bed changes with the map.
    for i,(a,b,area) in enumerate([(0,6.5,0),(6.5,9.5,1),(9.5,12.845,2),(13,16.16,0),(16.16,18.5,2),(18.5,19.2,0),(19.2,20.66,2),(20.66,26,1),(26,29.2,0),(30,33.5,2),(33.5,38,0),(38,42,1),(42,49,2),(57.8,60.2,0)]):
        sample('Ambient_'+str(area),a,.075 if i<3 else .052 if a>57 else .026,pan=(-.2 if area==0 else .22),dur=b-a,reason='location',bus=atmo)
    # Vehicle loops follow the captured track, slew and boom trace instead of running at full power throughout.
    drive=[p for p in frames if int(p['tier'])==4]
    f0=int(float(drive[0]['frame']));f1=int(float(drive[-1]['frame']))+1
    assert f0==900 and f1==1470 and len(drive)==f1-f0
    tr=np.array([float(p['track']) for p in drive])/500
    motion=sum(abs(np.gradient(np.array([float(p[col]) for p in drive]))) for col in ['boom','cab'])
    hyd=ndi.gaussian_filter1d(np.clip(motion/1.8,0,1),1.6)
    for cue in timeline:
        if cue['event']=='hydraulic':
            i=int(cue['frame']-f0)
            hyd[i:i+39]=np.maximum(hyd[i:i+39],np.sin(np.linspace(0,np.pi,39))*.89)
    hyd[942-f0:959-f0]=.85;hyd[974-f0:988-f0]=.65
    sample('Excavator_Enter',30,.51,.02,reason='reveal downbeat')
    for key,vol,pitch,pan in [('Excavator_Diesel',.108+.103*hyd+.05*tr,.85+.29*hyd+.36*tr,0),
                               ('Excavator_Hydraulic',.125*hyd,.89+.26*hyd,.14),
                               ('Excavator_Track',.28*tr,.78+.7*tr,-.23)]:
        name,z=bank[key][0];pos=np.arange((f1-f0)*SAMPLE)/SAMPLE
        vel=np.interp(pos,np.arange(len(drive)),pitch)
        vel[(f0+pos>=1379)&(f0+pos<1424)]*=.71
        waveform=np.interp(np.cumsum(vel)%len(z),np.arange(len(z)),z)
        waveform*=np.interp(pos,np.arange(len(drive)),vol)*env(time((f1-f0)/30),.04,.14)
        mix(atmo,f0/30,waveform,1,pan)
        log.append(dict(file=name,frame=f0,sample=f0*1600,origin='cab, boom and track telemetry'))
    charging=[int(float(row['frame'])) for row in frames if float(row['charge'])>0]
    for streak in np.split(charging,np.where(np.diff(charging)>1)[0]+1):
        if len(streak):sample('Charge_Tension',streak[0]/30,.205,.05,1.04,len(streak)/30,'charge HUD')
    # Use every logged material break and all 56 individual palace support collapses.
    # Simultaneous voices share headroom; crowded bounces and coins use the game's voice categories.
    def near(kind,span_bins=5):
        q=np.zeros(N//800+2,'f')
        for e in timeline:
            if e['event']==kind:q[e['sample']//800]+=1
        return ndi.uniform_filter1d(q,span_bins)*span_bins
    density={k:near(k,d) for k,d in [('Collapse',60),('Break',24),('Cash',14),('Debris',20)]}
    prev={};times=Counter();skipped=Counter()
    for e in timeline:
        category=e['event']
        if 'key' not in e:continue
        key=e['key'];q=e['sample'];t=q/R
        crowded=max(1.,float(density[category][q//800])) if category in density else 1.
        scale=crowded**(-.56 if category in ('Break','Collapse') else -.48)
        r=rand.uniform
        pan=r(-.36,.36);pitch=e['pitch'];g=0
        wave=e['take']=='wave'
        end=e['take']=='joke'
        if category=='Cash':
            if t-prev.get(category,-1)<(.082 if wave else .058):skipped[category]+=1;continue
            g=(.21 if 'Treasure' in key else .24)*max(.37,scale);pan=r(-.14,.14)
            if end:g=.31
        elif category=='Debris':
            if t-prev.get(category,-1)<.031:skipped[category]+=1;continue
            g=.105*scale;pan=r(-.78,.78);pitch=r(.8,1.19)
        elif category=='Collapse':
            g=(.365 if wave else .40)*scale
            if e['take'] in ('case','joke'):g=.085 if not end else .036
            pitch=r(.64,1.06);pan=r(-.39,.39)
            dip(q,3.55,.31)
        elif category in ('Hit','Break','Crush'):
            g={'Hit':.39,'Break':.58,'Crush':.16}[category]*scale
            if key=='Break_G':g*=1.14
            if e['take']=='glass':g=.96
            if e['take'] in ('desk','marble','throne','rosetta','crane'):g*=1.22
            if end:g*=.71
            pitch=r(.89,1.09)*(.89 if wave else 1.)
            if end:pitch*=1.22
            pan=r(-.22,.22)
            dip(q,3.8 if category=='Break' else 2.5,.26 if wave else .21)
            if category!='Crush' and not end and (t-prev.get('body',-2))>.148:
                mix(fx,t,thump(.34,76 if key.endswith('G') else 60),.125 if category=='Hit' else .232)
                if e['take'] in ('desk','marble','glass','portico','southB','wave','rosetta','throne') and category=='Break':
                    mix(fx,t,boom(40 if not wave else 36,1.44),.365 if not wave else .185)
                prev['body']=t
            if wave and category=='Break' and not times['wave']:
                mix(fx,t,boom(33,3.3),.63)
                times['wave']+=1
        elif category=='Excavator':
            g=.66;pan=.06;pitch=r(.84,1.02);dip(q,3.45,.28)
            mix(fx,t,boom(45,1.25),.29)
        elif category=='Swing':
            g=.235 if key=='Swing_Fist' else .29
            pan=(-.31,.31)[times['Swing']%2];pitch=r(.91,1.08)
        elif category=='Upgrade':g=.42;dip(q,3,.31)
        elif category=='UI':g=.16
        else:raise KeyError(e)
        if 1379<=e['frame']<1424 and category!='Cash':pitch*=.71
        sample(key,t,g,pan,pitch,reason=f"{e['take']} UE {e['ue']}")
        prev[category]=t;times[category]+=1
    for e in timeline:
        if e['event']=='payout' and e['take'] in ('crane','relief','rosetta','throne'):
            # Short pitched metallic accent on the montage's logged impacts.
            mix(fx,e['sample']/R,clang(.26,620+times['rarity']*89),.034,(-1)**times['rarity']*.32)
            times['rarity']+=1
    # The visual cut into the menu begins after its original open event.
    # No delayed open cue is invented. The actual buy/close pair is in events.json.
    fx=reverb(fx,1.04,.125)
    # Increase stereo character of the SFX bed with short early reflections.
    fx=fx+np.roll(fx[:,::-1],639,axis=0)*.051
    slow=np.interp(np.arange(N)/SAMPLE,[0,1377,1381,1421,1424,1815],[0,0,1,1,0,0])[:,None].astype('f')
    music=music*(10**(-duck/20))[:,None]
    score_low=filt(music,920,'lowpass',3)
    music+=slow*(score_low-music)*.93
    fx+=slow*(filt(fx,1900,'lowpass',2)-fx)*.82
    mix(fx,1424/30,boom(34,1.58),.53)
    mix(fx,1424/30,clang(.83,288),.11)
    mix(fx,49,boom(46,2.89),.24)
    # The 49 s title is a graphic, with its own metallic sting independent of gameplay.
    for i,n in enumerate([311,415,587,932]):
        mix(fx,49+i*.004,clang(1.15+i*.29,n),.083 if i!=0 else .15,[-.48,.35,-.22,.45][i])
    sec=np.arange(N)/R
    fx*=np.interp(sec,[0,51.2,52.8,57.79,57.8,60.03,60.19,60.5],[1,1,0,0,1,1,0,0]).astype('f')[:,None]
    atmo*=np.interp(sec,[0,.24,56.89,57,57.8,57.88,60.07,60.195,60.5],[0,1,1,0,0,1,1,0,0]).astype('f')[:,None]
    mixdown=music+fx+atmo
    info=dict(bank_files=sum(len(v) for v in bank.values()),unique_wavs_used=len(set(v['file'] for v in log)),played=len(log),
              events_rendered=dict(times),voice_limited=dict(skipped),max_music_duck_dB=float(duck.max()),tempo_bpm=128,
              slow_window_frames=[1379,1424],score_lufs=round(loud(music),2),effects_lufs=round(loud(fx+atmo),2),raw_mix_lufs=round(loud(mixdown),2))
    save(L/'mix_cues.json',log)
    return mixdown,info
def make():
    W.mkdir(exist_ok=True)
    cache=W/'score.npy'
    if cache.is_file() and cache.stat().st_mtime>Path(__file__).with_name('score.py').stat().st_mtime:music=np.load(cache)
    else:music=score();np.save(cache,music)
    x,info=dub(music)
    ceiling=float(sys.argv[1]) if len(sys.argv)>1 else .823
    y,red=mastering(x,ceiling)
    assert np.isfinite(y).all() and np.max(abs(y))<.89
    # 24-bit precision stored in 32-bit integer PCM. Exact 60.5 s and no dither in the two designed silences.
    wavfile.write(D/'master_audio.wav',R,(np.round(y.astype('d')*(2**23-1)).astype('int32')<<8))
    measured=meter(D/'master_audio.wav')
    info.update(ebur128=measured,sample_rate=R,channels=2,samples_per_channel=len(y),seconds=len(y)/R,pcm_peak=float(np.max(abs(y))),clip_samples=int(np.sum(abs(y)>=1)),limiter_gain_min_db=red,ceiling=ceiling)
    save(L/'mix.json',info)
    print(json.dumps(info,indent=2),flush=True)
if __name__=='__main__':make()
