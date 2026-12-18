"""Seeded, mono physical Foley. Run with py -3.11 tools/gen_audio.py."""
from pathlib import Path
import hashlib
import json
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'Exchange/Audio'
SR = 48000
rng = np.random.default_rng(730519)
u = rng.uniform
TAU = 2*np.pi
# Fundamental Hz, inharmonic partial ratios, T60 scale, noise band, fracture grains.
profiles = {
    'G': (1380, [1, 1.47, 2.03, 2.7, 3.87, 5.74, 7.13], .48, (2200, 16600), 172),
    'C': (810, [1, 1.22, 1.85, 2.52, 3.25, 4.56, 6.4], .36, (1050, 11900), 79),
    'W': (141, [1, 1.58, 2.42, 3.81, 5.2, 8.7, 14.1], .15, (180, 5700), 44),
    'S': (96, [1, 1.49, 2.55, 3.8, 6.2, 10.9, 18], .26, (95, 4100), 66),
    'H': (61, [1, 1.37, 2.34, 4.58, 7.3, 12.6, 19.2], .48, (42, 2700), 58),
    'M': (286, [1, 1.07, 2.75, 3.89, 5.41, 8.6, 12.12, 16.7], 1.63, (390, 10900), 34),
}
def time(sec):
    return np.arange(round(SR*sec))/SR

def band(t, low, high):
    sos = signal.butter(3, [low, high], 'bandpass', fs=SR, output='sos')
    a = signal.sosfilt(sos, rng.standard_normal(len(t)))
    return a/(a.std()+1e-10)

def puff(sec, low, high, atk=.001, decay=4):
    t = time(sec)
    return band(t, low, high)*np.minimum(t/atk, 1)*np.exp(-decay*t/sec)

def add(dst, at, wave, gain=1):
    i = int(at*SR)
    n = min(len(dst)-i, len(wave))
    if n > 0:
        dst[i:i+n] += gain*wave[:n]

def modes(f, ratios, t60, bend=0):
    t = time(t60)
    wave = np.zeros_like(t)
    for j, r in enumerate(ratios):
        hz = f*r*u(.985, 1.015)
        if hz > 19300:
            continue
        life = t60*u(.70, 1.15)/(1+.115*j)
        phase = hz*(t+bend*(1-np.exp(-40*t))*.025)
        wave += np.sin(TAU*phase+u(-.5, .5))*np.exp(-6.91*t/life)*u(.67, 1.1)/(1+j*.32)
    return wave*np.minimum(1, 4200*t)

def thud(f, duration=.45):
    return modes(f, [1, 1.53, 2.32, 4.17, 7.1], duration, .74) + puff(duration, 38, 228, .004, 7)*.52

def scatter(y, mat, n, span, gain=1, start=.012):
    f, _, life, (lo, hi), _ = profiles[mat]
    for _ in range(n):
        a = u(0, 1)**1.65
        when = start+span*a
        size = u(.72, 2.85)
        tail = np.clip(life*u(.26, .77)/size, .025, .43)
        loud = gain*u(.17, .97)*(1-.76*a)/np.sqrt(size)
        wave = modes(f*size, [1, u(1.38, 2.1), u(2.4, 3.8)], tail, .016)
        add(wave, 0, puff(.018, lo, hi), .79)
        add(y, when, wave, loud)
        if rng.random() < .37:
            gap = u(.022, .154)
            for j in range(2):
                when += gap
                gap *= .59
                add(y, when, wave, loud*.45**(j+1))

def impact(mat, event):
    f, ratios, life, (lo, hi), n = profiles[mat]
    br, crush = event=='Break', event=='Crush'
    sec = (1.95 if br else .60 if crush else .63)+(.67 if mat=='M' else 0)
    y = time(sec)*0
    add(y, 0, thud(u(53, 83) if mat in 'SHM' else u(105, 151)), .82 if not crush else .32)
    add(y, .002, modes(f*u(.84, 1.17)*(1.55 if crush else 1), ratios, life*(.46 if crush else 1), -.12 if mat=='M' else .035), .87)
    add(y, 0, puff(.069, lo, hi), .79)
    add(y, .011, puff(.26, lo*.51, hi*.44, .006), .43)
    if mat=='W':
        # Splitting fibres unzip in clusters, followed by a hollow timber knock.
        for j in range(19 if br else 5):
            at = j*.007+u(0, .006)
            add(y, at, puff(u(.009, .038), 810, 10600, .0003), u(.28, .92))
            add(y, at, modes(u(179, 412), [1, 2.4, 6.1], .06, -.22), .47)
        add(y, .064, thud(123, .235), .72)
    if mat=='M':
        t = time(.74)
        add(y, .025, band(t, 1250, 6600)*np.exp(-7*t)*(.17+.14*np.sin(91*t)))
        add(y, .063, modes(u(368, 431), [1, 1.012, 1.83, 2.96], 1.13, -.36), .34)
    if br:
        add(y, .022, puff(1.4, lo*.56, hi, .028, 6), .51)
        add(y, .03, thud(u(32, 61), 1.18), .98 if mat in 'HS' else .34)
        if mat in 'SH':
            add(y, .021, puff(1.62, 27, 163, .045, 4), .66)
            add(y, .031, puff(.49, 805, 8900, .003, 6), .48)
        scatter(y, mat, n, 1.48, .78)
    else:
        scatter(y, mat, n//4 if crush else (7 if mat in 'GC' else 2), .39 if crush else .12, .51 if crush else .18)
    return y

def swing(idx):
    t=time([.205, .337, .40, .51][idx]*u(.95, 1.04))
    x=t/t[-1]
    env=np.exp(-((x-.59)/.205)**2)
    y = band(t, 57-idx*7, 340+idx*50)*env
    y += .46*band(t, 350, 1920+idx*910)*env**2*np.interp(x, [0,.6,1], [.5,1,.01])
    y += .23*band(t, 1100, 7400)*np.exp(-((x-.42)/.21)**2)
    if idx>1:
        add(y, .016, modes(370+idx*95, [1,1.32,2.68,4.7], .25, -.2), .17)
    return y

def loop(name):
    # Crossfade two sections of one longer continuous source across the wrap.
    sec = 9 if name.startswith('Air') else 4
    t = time(sec+.25)
    if name=='Diesel':
        phase = TAU*(14*t+.031*np.sin(TAU*1.25*t)+.012*np.sin(TAU*4*t))
        y = sum(np.sin(phase*k+u(-3, 3))*(.96 if k in (3,6) else 1/np.sqrt(k)) for k in range(2, 22))
        y += .63*band(t, 30, 350)+.35*band(t, 350, 1410)*(.62+.4*np.sin(phase*3))
        for i in np.arange(0, sec+.22, 1/42):
            add(y, i, puff(.021, 68, 913), u(.6, 1.22))
    elif name=='Track':
        y = band(t, 42, 347)*.3
        for i in np.arange(0, sec+.23, .125):
            add(y, i, modes(u(194, 251), [1,1.78,3.0,7.9,11.3], .21), .73)
            add(y, i+.031, puff(.09, 730, 5090), .56)
            add(y, i, thud(92, .17), .47)
    elif name=='Hydraulic':
        y = band(t, 680, 7200)*(.47+.14*np.sin(t*7)) + .32*band(t, 195, 880)
        y += .27*np.sin(TAU*(291*t+.49*np.sin(t*8)))+.11*np.sin(TAU*581*t)
    elif name=='Tension':
        y = .33*band(t, 50, 260)+.07*band(t, 2900, 6900)
        for i in np.arange(0,sec+.2,.12):
            add(y, i, modes(u(176, 250), [1, 2.75, 4.5, 6.8], .25, -.36), .37)
    else:
        j=int(name[-1])
        gust = .56+.26*np.sin(t*1.397)+.14*np.sin(t*3.14+j)
        y = band(t, 48, 282+j*62)*gust + .19*band(t, 421, 5200)*gust**2
        y += .09*band(t, 1440, 9500)*(.52+.36*np.cos(t*4.9))
        for i in (1.3, 4.6, 6.2):
            add(y, i, puff(1.55, 582+j*112, 1603, .24, 3), .22)
    n = SR//4
    w=np.linspace(0, np.pi/2, n)
    y[:n] = y[:n]*np.sin(w)+y[-n:]*np.cos(w)
    return y[:-n]

def ui(chord):
    y=np.zeros(round(SR*(.42+len(chord)*.095)))
    for j, f in enumerate(chord):
        at=.069*j
        add(y, at, modes(f,[1,2.005,2.56,4.18,6.4],.46,.011),.89)
        add(y, at, puff(.045,1800,9700,.0007),.12)
    return y

def make():
    OUT.mkdir(parents=True,exist_ok=True)
    inventory=[]
    def save(name,y,cyclic=False):
        # Soft tape-like saturation before peak trim. Reflections are deliberately short.
        if not cyclic:
            for d, k in [(.017,.094),(.043,.071),(.071,.039)]:
                add(y,d,y.copy(),k)
            y=signal.sosfilt(signal.butter(2,24,btype='highpass',fs=SR,output='sos'),y)
            y[-780:]*=np.linspace(1,0,780)
        y=np.tanh(y/(np.percentile(abs(y),99.8)*1.55+1e-8))
        y*=.85/np.max(abs(y))
        f=OUT/f'SFX_{name}.wav'
        wavfile.write(f,SR,np.rint(y*32767).astype('<i2'))
        inventory.append(dict(name=f.stem,loop=cyclic,seconds=len(y)/SR,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    for i, key in enumerate(('Fist','Wood','Iron','Heavy')):
        for j in range(3):
            save(f'Swing_{key}_{j+1:02}',swing(i))
    for k in profiles:
        for event,n in [('Hit',4),('Break',4),('Crush',3)]:
            for i in range(n):
                save(f'{event}_{k}_{i+1:02}',impact(k,event))
    for i in range(4):
        sec=u(2.54,3.45)
        y = puff(sec, 24, 144, .119, 2.9)+.41*puff(sec,135,2500,.19,3.7)
        add(y,.014,thud(u(32,51),1.58),1.45)
        for t in sorted(u(.03,sec*.75,17)):
            add(y,t,thud(u(48,128),u(.26,.72)),u(.18,1.02)*(1-t/sec))
        scatter(y,'S',88,sec*.86,.66)
        scatter(y,'C',62,sec*.74,.45)
        save(f'Collapse_{i+1:02}',y)
        for k in 'GWM':
            y=puff(.85,520 if k!='W' else 87,8360,.002,8)*.21
            scatter(y,k,23 if k=='G' else 7,.59,.79,0)
            add(y,0,thud(u(110,195),.22),.33)
            save(f'Debris_{k}_{i+1:02}',y)
        y=thud(u(104,159),.43)
        add(y,.021,modes(u(313,470),[1,1.89,4.63,7.1],.24,-.27),.59)
        add(y,.043,puff(.25,560,4810,.032),.49)
        save(f'Reject_{i+1:02}',y)
        y=thud(u(75,115),.34)
        add(y,.028,puff(.26,495,4820,.014),.46)
        save(f'Step_{i+1:02}',y)
    for k in ('Diesel','Hydraulic','Track'):
        save('Excavator_'+k,loop(k),True)
    for i in range(3):
        save(f'Ambient_{i}',loop(f'Air{i}'),True)
    save('Charge_Tension',loop('Tension'),True)
    for k in ('Bucket','Enter','Exit'):
        y=time(1.65 if k!='Exit' else .64)*0
        add(y,0,thud(54 if k=='Bucket' else 99,.58))
        add(y,.003,modes(138,[1,1.076,2.84,3.8,6.63],.64),.82)
        add(y,.058,puff(.16,280,6390,.001),.74)
        if k=='Bucket':
            add(y,.038,impact('H','Break'),.76)
            add(y,.01,thud(38,1.23),1.48)
        else:
            add(y,.103,thud(128,.33),.77)
            add(y,.156,modes(421,[1,2.76,5],.17),.27)
            if k=='Enter':
                for t in np.arange(.28,1.34,.067):
                    add(y,t,thud(49+t*53,.26),.59)
        save('Excavator_'+k,y)
    for k,notes in dict(Cash=[1175,1760],Treasure=[659,988,1318,1661,1976],Upgrade=[523,659,784,1047,1568],
                        Travel=[494,740,988],Save=[880,1318],Open=[554,831],Close=[831,554]).items():
        save('UI_'+k, ui(notes))
    (OUT/'manifest.json').write_text(json.dumps(inventory,indent=2),'utf8')
    print('PCM WAV',len(inventory))
if __name__=='__main__':
    make()
