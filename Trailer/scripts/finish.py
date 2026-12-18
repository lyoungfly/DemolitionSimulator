"""Mux and verify both stream headers, movie/edit durations, decoded frames and the AAC master."""
from take_data import *
from mix_audio import meter
import struct,shutil,subprocess as sp,cv2
from scipy.io import wavfile
cv2.setNumThreads(5)
# Calibrated with this master and Lavc59.51.100. The AAC encoder undershoots
# its setting on the sparse intro and two intentional silences. Measure the
# actual payload in stsz rather than treating the rate-control input as output.
AAC_CONTROL=334200
def mux():
    cmd=[FF,'-y','-nostdin','-hide_banner','-i',W/'picture.mp4','-i',D/'master_audio.wav','-map','0:v:0','-map','1:a:0','-map_metadata','-1',
         '-c:v','copy','-c:a','aac','-b:a',str(AAC_CONTROL),'-ar','48000','-ac','2','-metadata','title=暴力拆迁模拟器','-metadata','comment=Unreal Engine 5.9 | DX12 Lumen | 2.0','-movflags','+faststart','-video_track_timescale','30000','-movie_timescale','48000',D/NAME]
    with (L/'mux.log').open('wb') as log:sp.run(cmd,stdout=log,stderr=sp.STDOUT,check=True)
    save(L/'mux_command.json',list(map(str,cmd)))
def atoms(raw):
    i=0
    while i+8<=len(raw):
        n,typ=struct.unpack_from('>I4s',raw,i);head=8
        if n==1:n=struct.unpack_from('>Q',raw,i+8)[0];head=16
        if not n:n=len(raw)-i
        assert n>=head and i+n<=len(raw)
        yield typ.decode('latin-1'),raw[i+head:i+n];i+=n
def atom(a,k):return next(b for typ,b in atoms(a) if typ==k)
def u32(a,i):return struct.unpack_from('>I',a,i)[0]
def media():
    raw=memoryview((D/NAME).read_bytes());head=atom(raw,'moov')
    mv=atom(head,'mvhd')
    scale=u32(mv,12);dur=u32(mv,16)/scale
    out=dict(seconds=dur,faststart=[t for t,_ in atoms(raw)].index('moov')<[t for t,_ in atoms(raw)].index('mdat'))
    for kind,tr in atoms(head):
        if kind!='trak':continue
        h=atom(tr,'tkhd');md=atom(tr,'mdia');sub=atom(atom(md,'minf'),'stbl')
        code=bytes(atom(md,'hdlr')[8:12]);name='video' if code==b'vide' else 'audio'
        mdhd=atom(md,'mdhd');ts=u32(mdhd,12)
        d=u32(h,20)/scale
        sz=atom(sub,'stsz');count=u32(sz,8)
        total=u32(sz,4)*count if u32(sz,4) else int(np.frombuffer(sz[12:],dtype='>u4').sum())
        stsd=atom(sub,'stsd')
        codec=bytes(stsd[12:16]).decode('ascii')
        e=atom(atom(tr,'edts'),'elst')
        info=out[name]=dict(codec=codec,seconds=d,packets=count,bitrate_bps=round(total*8/d),time_scale=ts,media_length_ticks=u32(mdhd,16),edit_start_ticks=u32(e,12),edit_duration_s=u32(e,8)/scale)
        if name=='video':
            s=atom(sub,'stts');assert u32(s,4)==1 and u32(s,8)==count
            avc=bytes(stsd).index(b'avcC')
            info.update(width=u32(h,len(h)-8)>>16,height=u32(h,len(h)-4)>>16,profile_idc=stsd[avc+5],level=stsd[avc+7]/10,fps=ts/u32(s,12),format='H.264 High',encoder='libx264',crf=16,peak_rate_bps=25000000,pixel_format='yuv420p',color='BT.709 limited')
        else:info.update(channels=struct.unpack_from('>H',stsd,32)[0],sample_rate=u32(stsd,40)>>16,format='AAC-LC',target_bps=320000,encoder_control_bps=AAC_CONTROL)
    assert out['video']['seconds']==out['audio']['seconds']==dur==60.5 and out['faststart']
    assert out['video']['edit_duration_s']==out['audio']['edit_duration_s']==dur
    v=out['video'];a=out['audio']
    assert (v['width'],v['height'],v['fps'],v['packets'],v['codec'],v['profile_idc'])==(1920,1080,30,1815,'avc1',100)
    assert (a['sample_rate'],a['channels'],a['codec'])==(48000,2,'mp4a')
    assert 18e6<=v['bitrate_bps']<=25e6
    assert abs(a['bitrate_bps']-320000)<500
    ff=sp.run([FF,'-hide_banner','-nostdin','-i',D/NAME,'-map','0','-c','copy','-f','null','-'],stderr=sp.PIPE,check=True).stderr.decode('utf8',errors='replace').split('Stream mapping:')[0].rstrip()+'\n'
    (L/'probe.txt').write_text(ff,encoding='utf8')
    assert 'h264 (High)' in ff and 'yuv420p' in ff and 'aac (LC)' in ff and '48000 Hz, stereo' in ff
    return out
def audio_check():
    sr,pcm=wavfile.read(D/'master_audio.wav')
    a=sp.run([FF,'-nostdin','-v','error','-xerror','-i',D/NAME,'-vn','-c:a','pcm_f32le','-f','f32le','pipe:1'],check=True,capture_output=True)
    arr=np.frombuffer(a.stdout,dtype='<f4').reshape(-1,2)
    assert len(pcm)==2904000 and sr==48000 and len(pcm)<=len(arr)<len(pcm)+1024
    padding=len(arr)-len(pcm);arr=arr[:len(pcm)]
    assert np.isfinite(arr).all()
    pk=float(np.abs(arr).max())
    def rmsdb(x):return [float(v) for v in 20*np.log10(np.maximum(1e-10,np.sqrt(np.mean(x*x,axis=0))))]
    ref=pcm.astype('f')/2147483648
    corr=[float(np.corrcoef(ref[:,ch],arr[:,ch])[0,1]) for ch in range(2)]
    actual=meter(D/NAME)
    levels={name:[round(j,2) for j in rmsdb(arr[round(b*sr):round(e*sr)])] for name,b,e in [('intro',0,12.8),('hook',13,14.5),('action',15,30),('vehicle',30,42),('climax',42,49),('title',49,57),('mute',57.1,57.7),('joke',59.1,60.2)]}
    r=dict(ebur128=actual,pcm_peak=pk,clipped_samples=int((abs(arr)>=1).sum()),rms_dbfs=rmsdb(arr),rms_by_act=levels,decoded_samples_per_channel=len(arr),decoder_tail_padding_samples=padding,pcm_to_aac_correlation=corr)
    print('decoded audio',r,flush=True)
    save(L/'aac.json',r)
    assert min(corr)>.97 and -14.6<actual['i']<-13.4 and pk<.90 and actual['tp']<=-1 and r['clipped_samples']==0
    assert max(levels['mute'])<-75 and min(levels['joke'])>-50
    return r
def ranges(xs):
    r=[]
    for i in xs:
        if r and r[-1][-1]==i-1:r[-1][-1]=i
        else:r.append([i,i])
    return r
def decode():
    # Use the BT.709 tag for the PNG exports, including the graphics and the native HUD.
    allshots=read(L/'storyboard.json')
    keys={397:'kf_01_hook_glass.png',712:'kf_02_desk_slam.png',962:'kf_03_excavator_reveal.png',1420:'kf_04_fc_collapse.png',1580:'kf_05_title_card.png',1781:'kf_06_stinger.png'}
    wanted={k['poster'] for k in allshots}
    n=0;dark=[];identical=[];changes=[];prev=None;h=1080;w=1920
    cmd=[FF,'-nostdin','-v','error','-xerror','-i',D/NAME,'-an','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int','-pix_fmt','bgr24','-vsync','0','-f','rawvideo','pipe:1']
    with sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.PIPE) as process:
        while True:
            b=process.stdout.read(h*w*3)
            if not b:break
            im=np.frombuffer(b,'u1').reshape(h,w,3)
            if n in keys:assert cv2.imwrite(str(D/'keyframes'/keys[n]),im)
            if n in wanted:assert cv2.imwrite(str(W/f'board_{n}.png'),im)
            tiny=cv2.cvtColor(cv2.resize(im,(320,180),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
            lum=float(tiny.mean())
            if lum<1.3:dark.append(n)
            delta=0 if prev is None else float(cv2.absdiff(tiny,prev).mean())
            if prev is not None and delta==0:identical.append(n)
            changes.append((n,lum,delta))
            prev=tiny;n+=1
        assert process.wait()==0,process.stderr.read()
    assert n==1815
    np.savetxt(L/'frame_check.csv',changes,fmt=['%d','%.4f','%.6f'],delimiter=',',header='frame,mean_luma,mean_abs_difference',comments='')
    unexpected=[i for i in dark if not(1704<=i<1734 or 1806<=i<1815)]
    doubles=[i for i in identical if not (1704<=i<1734 or 1806<=i<1815)]
    cuts=read(L/'timeline.json');summ=[]
    for k in cuts:
        dif=[r[2] for r in changes[k['in']+1:k['out']+1]]
        summ.append(dict(name=k['name'],start=k['in'],end=k['out'],mean_abs_delta=round(float(np.mean(dif)),4),median_abs_delta=round(float(np.median(dif)),4),zero_change_frames=int(sum(v==0 for v in dif))))
    result=dict(decoded_frames=n,black_or_faded_ranges=ranges(dark),unexpected_black=unexpected,nonblack_identical=ranges(doubles),shots=summ,keys={str(i):k for i,k in keys.items()})
    print('frames',n,'dark',ranges(dark),'unchanged except black',ranges(doubles),'lowest motion',sorted(summ,key=lambda s:s['median_abs_delta'])[2:5],flush=True)
    save(L/'decode.json',result)
    assert not unexpected and not any(e-b>=2 for b,e in ranges(doubles))
    return result
if __name__=='__main__':
    W.mkdir(exist_ok=True)
    if '--verify' not in sys.argv:mux()
    m=media();print(m,flush=True);save(L/'media.json',m)
    if '--audio-only' not in sys.argv:decode()
    audio_check()
    shutil.copyfile(D/NAME,D/EN)
    assert sha(D/NAME)==sha(D/EN)
    print('SHA-256',sha(D/NAME))
