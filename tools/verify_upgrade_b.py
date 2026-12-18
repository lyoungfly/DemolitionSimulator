"""Build acceptance data only from UE readbacks, uncropped PNGs and native counters."""
from pathlib import Path
import csv, hashlib, json, math, re, wave
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Saved/UpgradeB'
CODES=('BM','WH','FC')
NAMES={'BM':'大英博物馆','WH':'白宫','FC':'太和殿'}
def check(cond,why):
    if not cond:raise RuntimeError(why)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def txt(p):return Path(p).read_text('utf-8-sig',errors='replace')
def read(name):return json.loads(txt(OUT/name))
def write(name,data):
    temp=(OUT/name).with_suffix('.tmp')
    temp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n','utf8')
    temp.replace(OUT/name)
def rows(p):return list(csv.DictReader(txt(p).splitlines()))
def views(name):return rows(ROOT/'tools'/(name+'.csv'))
def read_log(name,marker):
    text=txt(OUT/(name+'.log'))
    check(marker in text,name+' missing '+marker)
    bad=r'Fatal error:|DS5_FAIL|GPU Crashed|Ensure condition failed:|Traceback \(most recent call last\)|Failed to compile Material|LogShaderCompilers: Error|LogMaterial: Error|LogD3D12RHI: Error|missing usage flag|Default Material will be used in game|LogPhysics: Error'
    bad+=r'|: Error:'
    match=re.search(bad,text,re.I)
    check(not match,f'{name} {str(match)}')
    return text
def build():
    log=txt(OUT/'Build.log')
    units=re.findall(r'Compile \[x64\] (\S+\.cpp)',log)
    check('Result: Succeeded' in log and len(units)>=20 and not re.search(r'(?:warning|error)\s*(:|[A-Z]+[0-9]+)|\b(?:C|LNK)\d{4}\s*:',log,re.I),'forced build')
    suite=read('Automation/index.json')
    alog=read_log('Automation','TEST COMPLETE. EXIT CODE: 0')
    check(suite['succeeded']==len(suite['tests'])==14 and not any(suite[k] for k in ('failed','inProcess','notRun','succeededWithWarnings')),'project tests')
    check(all(t['state']=='Success' and t['fullTestPath'].startswith('Demolition.') for t in suite['tests']),'test selection')
    return dict(target='DemolitionSimulatorEditor Win64 Development',compiled=units,warnings=0,errors=0,
        tests=[t['fullTestPath'] for t in suite['tests']],automation_startup_condition_messages=alog.count('LogAutomationTest: Error: Condition failed'))
def audit():
    ref=read('verify_formal_maps.json')
    asm=read('assembly.json')
    check(asm['passed'] and ref['passed'] and ref['process']!=asm['process'],'separate verification')
    orig=read('originals.json')
    career=read('career_before.json')
    for src in orig+career:
        p=Path(src['Path'])
        check(p.exists() and sha(p).upper()==src['Hash'].upper(),'modified '+str(p))
    check({p.name for p in (ROOT/'Saved/SaveGames').glob('DS_Career_*.sav')}=={Path(x['Path']).name for x in career},'slot inventory')
    check(len(orig)>2500,'baseline')
    totals=ref['totals']
    for k,v in dict(DestructibleAssetActors=1052,UniqueStableIds=1052,DuplicateStableIds=0,MissingMesh=0,MissingParts=0,DefaultMaterialBindings=0,
                    PartReferences=4671,USD=1938140,Gold=193814,AccessSamples=1052).items():check(totals[k]==v,k)
    check(ref['assets']['DefaultMaterialBindings']==0 and ref['catalog']['parts']==1004,'inventory')
    log=read_log('Verify','DS_VERIFY_PASS')
    mm={}
    for code in CODES:
        record=ref['maps'][code]
        path=ROOT/'Content'/(record['package'][6:]+'.umap')
        check(sha(path)==record['sha256']==asm['maps'][code]['map_sha256'],code+' saved map hash')
        check(record['site_groups']==asm['maps'][code]['groups'],code+' placement counts')
        result=re.search(r'MapCheck: ([^\r\n]+)',log.split('DSB_MAP_CHECK '+code,1)[1])
        check(result and re.search(r'(?:0个错误、0个警告|\b0 errors?[^\d]+0 warnings?)',result[1],re.I),code+' map check')
        mm[code]=result[1]
    tex=read('textures.json')
    for key,rec in tex.items():
        n=2048 if key.startswith(('T_Detail','T_Macro')) else 4096
        check(rec['width']==rec['height']==n and rec['bias']==0 and sha(ROOT/'Exchange/Textures'/key)==rec['sha'],key)
        if n==2048:check(rec['pinned'],key)
        if key.endswith('_BC.png'):check('SHARPEN3' in rec['mip'],key)
    check(len(tex)==71 and sum(x.endswith('_BC.png') for x in tex)==20,'texture count')
    sites=read('site_meshes.json')
    for key,item in sites.items():check(sha(ROOT/'Exchange/UpgradeB'/('SM_'+key+'.glb'))==item['sha'],key)
    check(len(sites)==39 and len(read('gear_usage.json'))==8,'site and machine inventory')
    return dict(original_files_identical=len(orig),career_slots_identical=len(career),map_check=mm,totals=totals,
                site_meshes=len(sites),site_placements=sum(x['site_instances'] for x in ref['maps'].values()),
                read_pid=ref['process'],assembly_pid=asm['process'],textures=len(tex),engine=ref['engine'],
                readback_startup_condition_messages=log.count('LogAutomationTest: Error: Condition failed'))
def audio():
    result=dict(source='UE main submix, stereo 48 kHz float, unnormalised PCM16 cross-check',phase_a_peak=0.094,
                inner_radius_cm=1450,falloff_cm=6400,voice_gain=2.0,makeup=4.5,knee=.44,ceiling=.82,
                target_peak=[.50,.85],clip_threshold=.99,recordings={},passed=False)
    for code in ('BM','FC'):
        event=read(code+'_events.json')
        log=read_log('Audio'+code,'DSA_PASS '+code)
        check(event['rhi']=='D3D12' and event['device'] and event['loaded']==119 and event['mix_rate']==48000 and event['mix_channels']==2,code+' device')
        check(event['master_volume']==event['destruction_volume']==1 and event['clip_samples']==0,code+' master')
        if code=='FC':check(event['chain_count']==56 and event['chain_gold']==9974 and 'kind=bucket_hit' in log,'collapse')
        else:check(event['played']['Break']>0 and 'hp_loss=36' in log,'glass')
        raw=(OUT/(code+'_mix.pcm')).read_bytes()
        x=np.abs(np.frombuffer(raw,dtype='<i2').astype(np.float64))/32767
        start=event['action_start']; n=2*48000*2
        check(0<=start<=len(x)-n,code+' event window')
        for val,p in [('mix_peak',x.max()),('action_peak',x[start:start+n].max())]:
            check(abs(event[val]-p)<.000031 and .50<=event[val]<=.85,code+' '+val+' '+str(event[val]))
            event[val+'_dbfs']=round(20*math.log10(event[val]),3)
        check(not np.any(x>=.99),code+' PCM clip')
        with wave.open(str(OUT/(code+'_mix.wav')),'wb') as f:
            f.setparams((2,2,48000,0,'NONE','not compressed'))
            f.writeframes(raw)
        event.update(seconds=round(len(x)/96000,3),action_start_s=round(start/96000,4),action_seconds=2,
                     pcm16_peak=float(x.max()),pcm_sha256=hashlib.sha256(raw).hexdigest(),wav=code+'_mix.wav',
                     vsm_queue_warnings=log.count('Marking Job Queue overflow'),
                     action='BM.Exhibit.BM_12.0001 glass shatter' if code=='BM' else 'FC.Taihe.FC_01.0025 third contact and cascade')
        if code=='FC':
            keep=[];duration=0
            for row in rows(OUT/'FC_frames.csv'):
                if int(row['frame'])<event['break_frame']:continue
                keep.append(float(row['wall_ms']))
                duration+=keep[-1]
                if duration>=4338.4:break
            check(duration>=4338 and int(row['chain'])==56,'full 56-object collapse')
            event['collapse_trace']=dict(frames=len(keep),elapsed_ms=round(duration,2),
                 avg_fps=round(1000*len(keep)/duration,2),p50_ms=round(float(np.percentile(keep,50)),2),
                 p95_ms=round(float(np.percentile(keep,95)),2),file='FC_frames.csv')
        result['recordings'][code]=event
    result['passed']=True
    write('audio_gain_check.json',result)
    return result['recordings']
def perf():
    result=dict(engine=read('verify_formal_maps.json')['engine'],gpu='NVIDIA GeForce RTX 4070 SUPER',driver='621.14',resolution=[1920,1080],
        method='Standalone -game -RenderOffscreen. Lit, native TSR, uncapped. Warm >= 4.2 s and 75 frames. Exterior 240 frame lateral sweep +/- 240 cm. No captures in timing window. FPS = 1000 / mean wall ms. Percentiles linear.',
        vram='Windows GPUProcessMemory per PID during sample. Dedicated and shared separately. nvidia-smi board usage includes other applications. MiB = 2^20 bytes.',maps={})
    required={'r.AntiAliasingMethod':4,'r.Shadow.Virtual.Enable':1,'r.ReflectionMethod':1,'r.DynamicGlobalIlluminationMethod':1,
        'r.GenerateMeshDistanceFields':1,'r.Lumen.HardwareRayTracing':0,'r.ScreenPercentage':100,'r.MaxAnisotropy':16,'r.Tonemapper.Sharpen':.65,
        'r.Streaming.PoolSize':8000,'r.Lumen.DiffuseIndirect.Allow':1,'r.Lumen.Reflections.Allow':1,'r.Lumen.TranslucencyReflections.FrontLayer.Enable':1}
    for code in CODES:
        api=read(code+'_rhi.json')
        log=read_log('Lumen'+code,'DSB_PASS '+code)
        ring=read_log('ring_b-'+code,'DSB_PASS '+code)
        check(api['RHI']=='D3D12' and api['SM6'] and api['adapter']==result['gpu'] and [api['width'],api['height']]==result['resolution'],code+' RHI')
        check(all(abs(api[k]-v)<.0001 for k,v in required.items()),code+' CVar')
        check('Driver Version: '+result['driver'] in log and 'pid='+str(api['pid']) in log and 'DSB_SAMPLE_END' in log,code+' log')
        trace=rows(OUT/(code+'_lumen.csv'))
        frames=np.array([int(t['frame']) for t in trace])
        ms=np.array([float(t['wall_ms']) for t in trace])
        check(len(ms)==240 and (np.diff(frames)==1).all() and (ms>0).all(),code+' 240 consecutive frames')
        mem=[r for r in rows(OUT/(code+'_memory.csv')) if r['measuring'].lower()=='true']
        check(len(mem)>0 and all(int(r['pid'])==api['pid'] for r in mem),code+' VRAM PID')
        def stat(name):
            a=np.array([float(row[name]) for row in mem])
            return dict(mean=round(float(a.mean()),2),peak=float(a.max()))
        pre=OUT/(code+'_gpu_before.csv')
        context={}
        if pre.exists():
            clock,load,used,total,drv=[s.strip() for s in txt(pre).splitlines()[0].split(',')]
            context=dict(timestamp=clock,gpu_utilization_percent=int(load),board_used_MiB=int(used),board_total_MiB=int(total),driver=drv)
        result['maps'][code]=dict(name=NAMES[code],frames=240,pid=api['pid'],avg_fps=round(1000/float(ms.mean()),2),
            mean_ms=round(float(ms.mean()),3),p50_ms=round(float(np.percentile(ms,50)),3),p95_ms=round(float(np.percentile(ms,95)),3),
            max_ms=round(float(ms.max()),3),memory_samples=len(mem),process_dedicated_MiB=stat('dedicated_MiB'),
            process_shared_MiB=stat('shared_MiB'),board_MiB=stat('board_MiB'),rhi=api,before_launch=context,
            vsm_queue_warnings=log.count('Marking Job Queue overflow'),
            separate_ring_vsm_queue_warnings=ring.count('Marking Job Queue overflow'),
            shader_errors=0,material_fallbacks=0)
    write('perf_lumen.json',result)
    return result['maps']
def images():
    data={}
    for batch in ('views_b','ring_b'):
        for row in views(batch):
            code=row['map']
            log=read_log(('Lumen' if batch=='views_b' else 'ring_b-')+code,'DSB_PASS '+code)
            key=row['file']
            p=OUT/(key+'.png')
            check('DSB_SHOT '+key+' ' in log and p.exists(),key+' capture')
            with Image.open(p) as im:
                check(im.format=='PNG' and im.size==(1920,1080),key+' dimensions')
                im.load()
                check(im.getextrema()[0][1]>128 and np.asarray(im)[:,:,:3].std()>10,key+' luminance')
            data[key]=dict(sha256=sha(p),bytes=p.stat().st_size,view=row)
    check(sum(k[0].isdigit() for k in data)==7 and sum(k.startswith('Ring') for k in data)==12
          and len({p['sha256'] for p in data.values()})==len(data)==25,'photo inventory')
    write('capture_index.json',data)
    return data
def windows():
    entries=read('window_check.json')
    check(len(entries)==2,'window smoke tests')
    for e in entries:
        check(e['passed'] and e['windows'] and e['exit_code']==0,str(e))
        game=e['script']=='GameWindow'
        log=read_log(e['script'],'DSB_PASS BM' if game else 'DSB_EDITOR_WINDOW_PASS')
        check('LogD3D12RHI:' in log and 'PCD3D_SM6' in log,e['script']+' rhi')
        if game:
            check(re.findall(r'DSB_QUALITY preset=(\d) legacy=0',log)[-3:]==['1','2','0'],'live presets')
            check(read('window_rhi.json')['pid']==e['pid'],'window PID')
        else:
            locale=re.search(r'DSB_EDITOR_LANGUAGE (\S+) locale=(\S+)',log)
            check(locale,'Missing editor locale check')
            e['ui_language'],e['locale']=locale.groups()
            restore=re.search(r'Cmd: LANGUAGE=([A-Za-z0-9_-]+)',log)
            if restore:
                check(e['ui_language'].lower()==restore[1].lower(),'Editor UI language was not restored')
        e['startup_condition_messages']=log.count('LogAutomationTest: Error: Condition failed')
        e['error_lines']=log.count(': Error:')
    write('window_check.json',entries)
    return entries
def main():
    package=dict(build=build(),integrity=audit(),audio=audio(),performance=perf(),pictures=images(),windows=windows())
    write('acceptance.json',package)
    from review_upgrade_b import publish
    publish(package)
    print('DSB_ACCEPTED 14/14 | 1052 | 193814 G | 7 main views | 12 horizon views')
if __name__=='__main__':main()
