"""Original score: Glass / Weight. 128 BPM, C minor. No external music or samples."""
from math import pi
import numpy as np
from scipy import signal as s
R=48000
N=1815*1600
beat=60/128
rng=np.random.default_rng(59128)
tau=np.float32(2*pi)
def time(d):return np.arange(round(d*R),dtype=np.float32)/R
def hz(n):return 440*2**((n-69)/12)
def env(t,a=.005,r=.04):
    return np.minimum(1,t/max(1e-5,a))**.88*np.minimum(1,(t[-1]-t)/max(.0001,r))**1.4
def noise(t):return rng.standard_normal(len(t),dtype='f')
def filt(x,f,mode='lowpass',order=2):
    return s.sosfilt(s.butter(order,f,mode,fs=R,output='sos'),x,axis=0).astype('f')
def band(x,a,b):return filt(x,[a,b],'bandpass')
def level(x,v=1):return x*(v/(np.sqrt(np.mean(x**2))+1e-9))
def mix(bus,at,x,g=1,pan=0):
    i=round(at*R);start=max(-i,0);stop=min(len(x),N-i)
    if start>=stop:return
    sl=bus[i+start:i+stop];w=x[start:stop]
    if x.ndim==2:sl+=w*g
    else:
        sl[:,0]+=w*(g*np.sqrt(1-pan))
        sl[:,1]+=w*(g*np.sqrt(1+pan))
def reverb(x,dur,wet,predelay=.022):
    y=np.zeros_like(x);t=time(dur)
    for ch in range(2):
        ir=band(noise(t),160,6200)*np.exp(-6*t/dur)*np.minimum(t/.048,1)
        for tap,db in [(.033,2.9),(.059,2),(.091,1.8),(.111,1.5)]:
            ir[round(R*(tap+rng.random()*.013))]+=db*6
        ir[:int(predelay*R)]=0
        ir/=np.linalg.norm(ir)
        y[:,ch]=s.oaconvolve(.77*x[:,ch]+.23*x[:,1-ch],ir)[:len(x)]
    return x+wet*y
def bow(n,d,seed,attack=.36):
    t=time(d);f=hz(n);out=np.zeros_like(t)
    for det in (-.0038,.0019,.0042):
        a=rng.uniform(0,6.28);base=tau*f*(1+det)*t
        vib=.0043*f/5.27*np.minimum(t/.42,1)*np.sin(tau*(4.86+seed*.11)*t+a)
        p=base+vib+.11*np.sin(tau*1.22*t+a)
        for k in range(1,13):
            bright=(.54+.46*np.minimum(t/.72,1)) if k>3 else 1
            out+=np.sin(p*k+rng.random()*tau)*(k**-1.24)*bright*(.82+.18*np.sin(.8*t+a+k))
    out=level(out)+level(band(noise(t),1650,5700),.027)
    return out*env(t,attack,min(.84,d*.32))*(.86+.14*np.sin(tau*.39*t+seed))
def bell(n,d,metal=0):
    t=time(d);f=hz(n);y=np.zeros_like(t)
    for i,(ratio,slope) in enumerate(zip((1,2.004,3.03,4.2,6.1),(1,1.9,2.8,3.1,5.6))):
        y+=np.sin(f*tau*t*(ratio+metal*i*.18))*np.exp(-slope*4.6*t/d)/(1+i*.58)
    return y*env(t,.003,.09)
def brass(n,d):
    t=time(d);f=hz(n);x=np.zeros_like(t)
    for h in (1,1.005,.997,1.501,2.001):
        p=tau*h*f*(t+.021*(1-np.exp(-t*4)))+.075*np.sin(9*t+h)
        for k in range(1,13):
            x+=np.sin(k*p)*(1/k**1.12)*(.22+.78*np.exp(-t*(k**.65)*2/d))
    return np.tanh(.4*x)*env(t,.024,d*.62)*(.48+.52*np.exp(-1.2*t))
def thump(d=.56,base=53,punch=1):
    t=time(d)
    p=tau*(base*t+2.32*(1-np.exp(-44*t))+.92*(1-np.exp(-158*t)))
    shot=np.sin(p)*np.exp(-7.8*t)+.18*np.sin(p*2)*np.exp(-25*t)
    shot+=.25*punch*band(noise(t),1200,6800)*np.exp(-205*t)
    return np.tanh(shot*1.65)*env(t,.0007,.052)
def boom(pitch=38,d=2):
    t=time(d);p=tau*(pitch*t+4.25*(1-np.exp(-18*t)))
    return (np.sin(p)+.23*np.sin(2*p)+.16*level(band(noise(t),39,103)))*np.exp(-5.1*t/d)*env(t,.004,.09)
def clang(d=.37,f=580):
    t=time(d);x=np.zeros_like(t)
    for q,p in [(1,1),(1.47,.92),(2.05,.7),(3.63,.51),(5.95,.48),(7.45,.3)]:
        x+=np.sin(tau*t*f*q)*p*np.exp(-t*(4+q)/d)
    x+=band(noise(t),1400,9200)*np.exp(-t*28)
    return x*env(t,.0005,.02)
def snare():
    t=time(.47)
    y=.46*np.sin(tau*(171*t+.7*(1-np.exp(-118*t))))*np.exp(-21*t)
    for d in (0,.009,.017,.026):
        a=np.maximum(t-d,0)
        y+=.24*level(band(noise(t),640,10500))*np.exp(-a*(65 if d<.025 else 17))*(t>d)
    return np.tanh(y*1.52)*env(t,.0006,.055)
def whoosh(d,reverse=False):
    t=time(d)
    x=(level(band(noise(t),145,1270))*.55+level(band(noise(t),2900,11000))*.29)*np.exp(-t*5.9/d)*env(t,.006,.03)
    return x[::-1] if reverse else x
def bass(n,d,hard):
    f=hz(n);t=time(d);p=tau*(f*t+.058*(1-np.exp(-55*t)))
    e=env(t,.0035,.024)
    a=np.sin(p)+.36*np.sin(2*p)*np.exp(-11*t)
    b=np.zeros_like(t)
    for k in range(1,11):
        b+=np.sin(2*p*k)*np.exp(-t*3.2*k)/(k**.79)
    return e*np.tanh(1.35*(a+(.35+.56*hard)*b))*(.6+.4*np.exp(-11*t))
def amp(n,d,det):
    # Double-tracked palm-muted power chords with an octave and a fifth.
    f=hz(n);t=time(d);x=np.zeros_like(t)
    for j in (1,1.497,2.003):
        p=tau*det*j*(t*f+.055*(1-np.exp(-74*t)))+rng.random()*.4
        x+=np.sin(p)+.3*np.sin(2*p+.13)+.19*np.sin(p*3+.9)
    x=np.tanh(1.87*(x+.07*noise(t)*np.exp(-40*t)))
    return band(x,116,3900)*env(t,.002,min(.12,d*.51))*(.51+.49*np.exp(-8*t))
def rising(d):
    t=time(d);u=t/d
    p=tau*97*d/np.log(7)*(7**u-1)
    return (level(band(noise(t),380,7700))*.54+.49*np.sin(p)+.29*np.sin(p*1.007)+.25*np.sin(2*p))*u**1.7*env(t,.1,.047)
def score():
    orch=np.zeros((N,2),'f');beatbus=np.zeros_like(orch);space=np.zeros_like(orch);pulse=np.zeros_like(orch)
    # Four-part moving inner voice. The last G suspension tightens just before the punch.
    chords=[(0,3.5,[36,55,63,67]),(3.24,3.4,[32,51,60,68]),(6.3,3.38,[39,55,62,70]),(9.3,2.3,[34,53,62,72]),(11.21,1.91,[31,50,59,74])]
    for at,d,ns in chords:
        for i,n in enumerate(ns):
            mix(orch,at+i*.018,bow(n,d+.62,i),[.038,.031,.026,.024][i]*(1+at*.034),[.16,.57,-.32,-.56][i])
        mix(orch,at,bell(ns[3]+12,2.84),.021,-.19)
    for i,(at,n) in enumerate([(1.64,74),(2.44,75),(4.85,72),(5.68,70),(7.91,67),(8.61,70),(10.22,72),(11.46,74)]):
        mix(orch,at,bell(n+12,1.93),.023,-.38+.74*(i%2))
    for i in range(13):
        mix(space,6.58+i*.51,clang(.077,1180 if i%2 else 852),.018+i*.002,(-1)**i*.45)
    mix(space,9.76,rising(3.09),.125)
    for at in (3.5,6.5,9.5):
        mix(space,at-.48,whoosh(.48,True),.044,-.24)
        mix(space,at,boom(49,1.35),.088)
    # Motif returns as a distorted low octave, followed by a sixteenth-note motor.
    mix(beatbus,13,boom(37,1.64),.47)
    mix(space,13.0,brass(24,1.63),.175)
    mix(space,14.14,whoosh(.36,True),.16)
    mix(beatbus,14.5,thump(),.39)
    mix(space,14.5,clang(.85,391),.11)
    for i in range(4):
        mix(beatbus,14.5+(i+1)*.09375,thump(.24,98-i*9,.55),.1+i*.042)
    for section,(start,stop,roots) in enumerate([(15,30,[36,36,32,34,36,39,32,31]),(30,41.25,[24,24,32,34,36,31]),(42,45.96,[36,32,31]),(47.4666667,48.91,[36])]):
        for bar,root in enumerate(roots):
            st=start+beat*4*bar
            if st>=stop:continue
            bassroot=root+12 if root<30 else root
            if bar%2==0 or section>=2:
                mix(space,st,brass(root,min(2.43,stop-st+.19)),.105 if section!=1 else .16,.13)
                mix(space,st,whoosh(1.66),.11,-.36)
            for n in range(16):
                stp=st+n*(beat/4)
                if stp>=stop-.015:break
                # Offbeats leave space for the real strike transients.
                p=n%4;beatno=n//4;fill=(bar%4==3 or bar==len(roots)-1)
                if p==0 or (n in [7,14] and (bar%2 or section>=2)):
                    mix(beatbus,stp,thump(.51,51+section),.47 if p==0 else .31)
                if n in (4,12):
                    mix(beatbus,stp,snare(),.33)
                    mix(space,stp,clang(.32,644+90*(bar%2)),.052,-.3 if n==4 else .25)
                if n==10 and bar%2==0:mix(beatbus,stp,snare(),.08,.4)
                if n%2==0 or (bar%2 and n in (3,7,13,15)):
                    d=.21 if n%4==2 else .078
                    t=time(d)
                    cym=level(band(noise(t),5880,15300))*np.exp(-t*5.4/d)*env(t,.0005,.02)
                    mix(beatbus,stp,cym,.049 if p==2 else .026,rng.uniform(-.46,.46))
                if n in [0,3,6,8,11,14] and (section or bar>=2):
                    for sign in (-1,1):
                        mix(pulse,stp+(sign+1)*.003,amp(bassroot+(7 if n==14 else 0),beat*(.68 if n in (0,8) else .42),1+.0037*sign),.064,sign*.73)
                if n not in (4,12) and not (fill and n>=14):
                    mod=[0,0,12,0,0,0,7,0,0,12,0,0,0,0,7,10][n]
                    mix(pulse,stp,bass(bassroot+mod,beat*(.25 if n not in (3,11) else .39),int(p==0)),[.113,.15,.118,.157][p])
                if fill and n>=11:
                    mix(beatbus,stp,thump(.317,[144,122,110,94,80][n-11],.52),.2+.028*(n-11),(n-13)*.3)
            if section==0 and bar in (2,3,4,5,6,7) or section==1 and bar>=2 or section==2:
                for idx,offset in enumerate([12,19,24,15,22,19,15,14]):
                    if st+idx*beat/2>=stop:break
                    note=bassroot+offset+12
                    mix(orch,st+idx*beat/2,bell(note,.45),.037+section*.006,(-1)**idx*.38)
    for at,base in [(15,36),(30,30),(42,33),(47.466667,37),(49,33)]:
        mix(beatbus,at,boom(base,2.56 if at<49 else 5.2),.39 if at<49 else .64)
        if at>=30:mix(space,at,brass(24,3.54 if at!=49 else 6.8),.22 if at!=49 else .41,-.08)
        mix(space,at,clang(.93 if at!=49 else 3.05,308 if at!=49 else 218),.125)
    for at,d in [(18.5,.29),(22,.46),(26,.9),(29.2,.34),(30,.76),(33.5,.34),(38,.41),(42,1.34),(49,.92)]:
        mix(space,at-d,whoosh(d,True),.14,.31)
    for at in [29.2,41.25,45.52]:
        mix(beatbus,at,thump(.76,63),.53)
        mix(space,at,clang(.61,278),.13)
    mix(space,41.20,rising(.8),.119)
    mix(space,47.85,rising(1.08),.083)
    mix(space,49,whoosh(2.26),.252,.3)
    mix(beatbus,49,thump(.71,51),.57)
    for sgn in (-1,1):
        mix(space,49+.021*(sgn+1),clang(2.3,367+36*sgn),.101,sgn*.65)
    for i,n in enumerate([36,55,63,67]):
        mix(orch,49.2+i*.07,bow(n,7.1,i,1.55),[.038,.029,.024,.019][i],(-.47,.51,.23,-.29)[i])
    for at,n in [(49.7,79),(50.41,74),(51.16,75),(52.3,67),(53.76,72)]:
        mix(orch,at,bell(n,3.2),.043,-.2)
    # High-pass just the ambience returns to keep the kick in the centre.
    music=reverb(orch,2.95,.51)+reverb(space,1.67,.26)+beatbus+pulse
    grid=np.arange(N)/R
    music*=np.interp(grid,[0,.52,12.75,12.845,12.99998,13,45.5,45.87,47.38,47.47,48.87,48.973,48.99998,49,51,53,55.4,56.97,60.5],
                         [0,1,1,0,0,1,1,.78,.73,1,1,.025,.025,1,1,.94,.59,0,0]).astype('f')[:,None]
    return music.astype('f')
