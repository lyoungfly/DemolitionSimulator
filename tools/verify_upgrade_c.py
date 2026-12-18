"""Verify the actual UE sessions, viewport files, PCM and career ledger. No asset import."""
from collections import Counter
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageStat
import csv
import hashlib
import json
import re
import shutil
import statistics
import wave
import numpy as np

root = Path(__file__).resolve().parents[1]
out = root / 'Saved/UpgradeC'
codes = ('BM', 'WH', 'FC')
shots = [
    '01_BM_Live_Punch_1080p', '02_BM_Live_Excavator_1080p', '03_WH_Live_EastRoom_1080p',
    '04_WH_Live_Excavator_1080p', '05_FC_Live_Facade_Clean_1080p', '06_FC_Live_Collapse_1080p',
    '07_Settings_2_0_1080p',
]
events9 = 'Swing Hit Break Crush Collapse Debris Excavator Cash Upgrade'.split()


def read(name):
    return (out/name).read_text(encoding='utf-8-sig', errors='replace')


def doc(name):
    return json.loads(read(name))


def rows(name):
    return list(csv.DictReader(read(name).splitlines()))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(ok, message):
    if not ok:
        raise RuntimeError(str(message))


def stats(data):
    times = [float(r['wall_ms']) for r in data]
    check(times and min(times) > 0, 'missing frame time')
    return dict(frames=len(times), seconds=round(sum(times)/1000, 4),
                average_fps=round(1000*len(times)/sum(times), 2),
                p50_ms=round(statistics.median(times), 3),
                p95_ms=round(float(np.percentile(times, 95)), 3), max_ms=round(max(times), 3))


def inspect_image(file, size=(1920, 1080)):
    path = out/file
    with Image.open(path) as im:
        check(im.format == 'PNG' and im.size == size, file)
        rgb = np.asarray(im.convert('RGB'))
        check(rgb.std() > 12, 'empty frame '+file)
        # The four outermost pixel lines must contain rendered content.
        edges = [rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]
        check(all(np.mean(np.max(edge, axis=1) > 6) > .25 for edge in edges), 'black edge '+file)
        if file.startswith('01_BM_Live'):
            box = rgb[505:575, 925:995].astype(float)
            gold = (box[:, :, 0] > 210) & (box[:, :, 1] > 130) & (box[:, :, 2] < 145)
            check(all(gold[i:i+35, j:j+35].sum() > 18 for i in (0, 35) for j in (0, 35)), 'gold X not in viewport')
    return dict(file=file, size=list(size), bytes=path.stat().st_size, sha256=sha(path), black_bars=False)


def build_and_tests():
    log = read('Build.log')
    compiled = re.findall(r'Compile \[x64\] (\S+\.cpp)', log)
    diagnostics = re.findall(r'(?i)\b(?:error|warning)\s*(?::|(?:C|LNK|MSB|CS)\d+)', log)
    check('DemolitionSimulatorEditor Win64 Development' in log and 'Result: Succeeded' in log and
          not diagnostics and len(set(compiled)) == 20, ('build', compiled, diagnostics))
    a = doc('Automation/index.json')
    check((a['succeeded'], a['succeededWithWarnings'], a['failed'], a['notRun'], a['inProcess']) == (14, 0, 0, 0, 0), 'automation counts')
    check(len(a['tests']) == 14 and all(t['state'] == 'Success' and not t['errors'] and not t['warnings']
          and t['fullTestPath'].startswith('Demolition.') for t in a['tests']), 'automation items')
    return (dict(target='DemolitionSimulatorEditor Win64 Development', forced=True, compiled=len(compiled),
                 sources=compiled, errors=0, warnings=0, log='Build.log'),
            dict(passed=14, total=14, errors=0, warnings=0, failed=0, skipped=0, report='Automation/index.json',
                 tests=[t['fullTestPath'] for t in a['tests']]))


def sessions():
    names = ['Automation', 'Verify', 'Career', 'Audio_BM', 'Audio_FC'] + ['Ring_'+k for k in codes]
    names += ['Window_'+k for k in (*codes, 'DX11', 'Editor')]
    result = {}
    for name in names:
        item = doc(name+'.session.json')
        log = read(name+'.log')
        check(item['passed'] and item['exit'] == 0 and item['marker'] in log, name)
        errors = re.findall(r'(?:Log\w+|MapCheck): (?:Error|Fatal):[^\n]+|DS5_FAIL|Ensure condition failed|GPU Crashed|Failed to compile Material|Default Material will be used in game', log)
        vsm = [l for l in log.splitlines() if 'Warning:' in l and re.search(r'\[VSM\]|Virtual Shadow Map|Non-Nanite Marking Job Queue', l, re.I)]
        check(not errors and not vsm, (name, errors[:3], vsm[:3]))
        item.update(errors=len(errors), vsm_warnings=len(vsm), log=name+'.log',
                    startup_warning_categories=dict(Counter(re.findall(r'\b(Log\w+): Warning:', log))))
        if name.startswith('Window_'):
            check(item['windows'], name+' missing native window')
            if name == 'Window_Editor':
                check('DSB_EDITOR_READY /Game/Demolition/Maps/L_BritishMuseum.' in log and 'DSB_EDITOR_LANGUAGE' in log, name)
            else:
                check('kind=clean_window' in log and 'tier=1 wallet=0 earned=0 mask=1 entries=0' in log, name)
                check(all('DSB_QUALITY preset='+str(i) in log for i in (0, 1, 2)), name+' presets')
                if name == 'Window_BM':
                    check('location=X=-1100.000 Y=0.000' in log, 'default plaza')
        if name.startswith(('Window_', 'Ring_')) and name != 'Window_Editor':
            legacy = name == 'Window_DX11'
            d = doc((name if name.startswith('Window_') else name[-2:]+'_review')+'_rhi.json')
            check(d['pid'] == item['pid'] and [d['width'], d['height']] == [1920, 1080], name+' RHI pid/size')
            check(d['RHI'] == ('D3D11' if legacy else 'D3D12') and d['SM6'] != legacy, name+' feature level')
            check([d[k] for k in ('r.AntiAliasingMethod', 'r.DynamicGlobalIlluminationMethod', 'r.ReflectionMethod',
                   'r.Shadow.Virtual.Enable', 'r.ScreenPercentage')] == ([2, 0, 2, 0, 100] if legacy else [4, 1, 1, 1, 100]), name+' preset')
            item['renderer'] = d
        result[name] = item
    return result


def parse_events():
    def number(x):
        if re.fullmatch(r'-?\d+', x):
            return int(x)
        if re.fullmatch(r'-?\d+\.\d+', x):
            return float(x)
        return x
    log = read('Career.log')
    device = re.search(r'DS5_DEVICE engine=(\S+) gpu=\[(.*?)\] rhi=(\S+) pid=(\d+) slot=(DS_Audit_\w+)', log)
    check(device and device[1].startswith('5.9.') and device[3] == 'D3D12', 'UE standalone device')
    data = [{k: number(v) for k, v in re.findall(r'(\w+)=([^\s]+)', line)}
            for line in log.splitlines() if 'DS5_EVENT kind=' in line]
    select = lambda kind: [r for r in data if r['kind'] == kind]
    arrivals = select('arrival')
    check([r['map'] for r in arrivals] == ['BM', 'WH', 'FC', 'BM'], 'travel sequence')
    check([r['wallet'] for r in arrivals] == [0, 62570, 97471, 187154], 'wallet continuity')
    check([r['mask'] for r in arrivals] == [1, 15, 15, 15] and arrivals[0]['tier'] == 1, 'equipment masks')
    check([r['price'] for r in select('purchase')] == [60, 600, 6000] and
          all(r['before'] - r['price'] == r['wallet'] for r in select('purchase')), 'shop transactions')
    check([(r['hp_loss'], r['left']) for r in select('punch')] == [(12, 1), (24, 0), (36, 1)], 'glass punches')
    check(any(r['tier'] == 2 and r['lost_hp'] == 60 for r in select('hand_hit')) and
          select('charged_hit')[0]['lost_hp'] == 324 and select('charged_finish') and select('follow_up'), 'hand damage')
    check(len(select('smart')) == len(select('joints')) == len(select('exit')) == 3 and len(select('aim')) == 4 and
          all(r['requested'] == r['actual'] and r['manual'] == r['short'] == 0 for r in select('aim')), 'smart reticle')
    check([r['lost_hp'] for r in select('bucket_hit') if r['map'] == 'FC'] == [1275, 2550, 2800], 'FC bucket')
    persisted = select('persist')
    check(len(persisted) == 9 and all((r['sensitivity'], r['master'], r['destruction'], r['vehicle'], r['preset'],
        r['screen'], r['hand'], r['mask'], r['invert']) == (1.32, .88, .94, .76, 1, 85, 3, 15, 1) for r in persisted), 'settings')
    replay = select('disk_check')+select('return_check')
    check([r['rejected'] for r in replay] == [308, 184, 560, 308] and all(r['replay_gold'] == 0 for r in replay), 'duplicate awards')
    renders = select('render')
    check([r['map'] for r in renders] == list(codes) and all([r[k] for k in ('width','height','sm6','gi','reflections','vsm','aa','screen')]
          == [1920,1080,1,1,1,1,4,100] for r in renders), 'renderer')
    for k in codes:
        deck = [r for r in select('deck') if r['map'] == k]
        check([(r['reason'], r['fixed'], r['high'], r['mobile']) for r in deck[:4]] ==
              [('spawn',1,0,0), ('walk',1,0,0), ('high',1,1,0), ('return',1,0,0)], 'deck '+k)
        check(any(r['mobile'] for r in deck[4:]) and all(r['mobile'] == r['expected_mobile'] and not r['high'] for r in deck[4:]), 'target lift '+k)
    wave_event = select('wave')[0]
    check(wave_event['chain_count'] == 56 and wave_event['chain_gold'] == 9974 and wave_event['ticks'] > 1 and
          wave_event['peak_launches'] <= 10 and wave_event['peak_roots'] <= 3 and wave_event['pending'] == 0, 'collapse')
    played = Counter()
    for r in select('audio'):
        check(r['bank'] == 119 and r['frame'] < next(t['frame'] for t in select('bulk_start') if t['map']==r['map']), 'pre-audit audio')
        played.update({k: v for k, v in r.items() if k[0].isupper()})
    check(len(select('audio')) == 3 and all(played[k] > 0 for k in events9), 'live audio events')
    check(select('complete')[0]['wallet'] == 187154 and select('complete')[0]['entries'] == 1052, 'completed career')
    captures = {r['file']:r for r in select('capture')}
    check(all(s+'.png' in captures for s in shots) and captures[shots[5]+'.png']['chain_count'] == 56, 'live captures')
    for file in captures:
        check('Tracing Screenshot "'+Path(file).stem+'" taken with size: 1920 x 1080' in log, 'screenshot receipt '+file)
    return dict(engine=device[1], gpu=device[2], rhi=device[3], pid=int(device[4]), isolated_slot=device[5],
                arrivals=arrivals, settings_checks=persisted, purchases=select('purchase'), punches=select('punch'),
                hammer_charge=select('charged_hit'), smart_aim=select('aim'), manual_joints=select('joints'),
                bucket_hits=select('bucket_hit'), replay=replay, duplicate_gold=0, peak_chain=wave_event,
                decks=select('deck'), player_start_fc=select('ground_pose')[0], renders=renders, captures=captures,
                audio_played=played, required_audio_events=events9, audio_per_map=select('audio'),
                bulk_contacts=select('bulk_end'), final_wallet_gold=187154)


def check_maps():
    data = doc('verify_formal_maps.json')
    prev = doc('../UpgradeB/verify_formal_maps.json')
    check(data['passed'] and data['process'] == doc('Verify.session.json')['pid'], 'readback process')
    t = data['totals']
    counts = dict(UniqueStableIds=1052, DestructibleAssetActors=1052, USD=1938140, Gold=193814,
                  PartReferences=4671, AccessSamples=1052, MissingMesh=0, MissingParts=0,
                  DuplicateStableIds=0, DefaultMaterialBindings=0)
    check(all(t[k] == v for k, v in counts.items()) and data['assets']['landmarks'] == 1286, 'formal asset counts')
    log = read('Verify.log')
    access = doc('target_access.json')
    ledger = rows('ledger.csv')
    check(len(ledger) == len(access) == 1052 and {row['stable_id'] for row in ledger} == set(access), 'ledger id set')
    for row in ledger:
        target = access[row['stable_id']]
        check([int(row[k]) for k in ('lost_hp', 'damage_bp', 'fracture_bp', 'paid_gold', 'zones')] ==
              [target['hp'], 10000, 10000, target['gold'], len(target['parts'])], row['stable_id'])
    summary = {}
    for key, n, gold in zip(codes, (308, 184, 560), (69230, 34901, 89683)):
        m = data['maps'][key]
        check(m['sha256'] == prev['maps'][key]['sha256'], key+' map changed')
        check(all(x['valid'] for x in m['Landings']) and not m['InvalidWorkPositions'], 'landings '+key)
        match = re.search('DSB_MAP_CHECK '+key+r'.*?MapCheck: ([^\n]+)', log, re.S)
        check(match and ('0个错误、0个警告' in match[1] or '0 Error(s), 0 Warning(s)' in match[1]), key+' map check')
        local = [row for row in ledger if row['stable_id'].startswith(key+'.')]
        check(len(local) == m['DestructibleAssetActors'] == n and
              sum(int(row['paid_gold']) for row in local) == m['Gold'] == gold, key+' ledger')
        summary[key] = dict(targets=n, paid_gold=gold, usd=gold*10, package=m['package'], sha256=m['sha256'],
                            unchanged_from_B=True, map_check_errors=0, map_check_warnings=0)
    return dict(assets=data['assets'], totals=t, maps=summary, ledger='ledger.csv',
                ledger_sha256=sha(out/'ledger.csv'), matched_rows=len(ledger), purchase_gold=6660, net_usd=1871540)


def check_plaster():
    hits = re.findall(r'DS_PLASTER mesh=(\w+) slot=(\d+) source=(\w+) offset=(\S+)', read('Career.log'))
    check(set(hits) == {('SM_EastRoom', '0', 'MI_PA', '0.320'), ('SM_OvalRoom', '1', 'MI_PA', '0.320'),
                        ('SM_CrossHall', '1', 'MI_PA', '0.320')}, 'WH material scope')
    def mean(tag):
        with Image.open(root/f'Exchange/Textures/T_{tag}_ORM.png') as im:
            return round(ImageStat.Stat(im.getchannel(1)).mean[0]/255, 5)
    pa, pl = mean('PA'), mean('PL')
    R = round(pa + float(hits[0][3]), 5)
    check(.62 <= R <= .74, 'paint roughness')
    return dict(room_slots={k:int(v) for k,v,_,_ in hits}, source='MI_PA', shared_material_changed=False,
                PA_orm_green_mean=pa, RoughOffset=.32, approximate_mean_before_detail=R,
                PL_orm_green_mean_unchanged=pl, comparison=['../UpgradeB/05_WH_Interior_1080p.png','EastRoom_Reference.png'])


def check_audio():
    bank = doc('../../Exchange/Audio/manifest.json')
    check(len(bank) == len({a['name'] for a in bank}) == 119, 'bank')
    for sound in bank:
        path = root / 'Exchange/Audio' / (sound['name']+'.wav')
        with wave.open(str(path)) as src:
            check(src.getparams()[:3] == (1, 2, 48000) and src.getnframes() > 0 and
                  sha(path) == sound['sha256'], path)
    mixes = {}
    for k in ('BM','FC'):
        data = doc(f'Audio/{k}_events.json')
        check(data['pid'] == doc('Audio_'+k+'.session.json')['pid'] and data['device'] and
              data['rhi'] == 'D3D12' and data['loaded'] == 119 and data['mix_rate'] == 48000 and
              data['mix_channels'] == 2 and data['captures'] == 0, k+' audio device')
        raw = (out/f'Audio/{k}_mix.pcm').read_bytes()
        samples = np.frombuffer(raw, dtype='<i2')
        peak = int(np.abs(samples.astype('int32')).max())/32767.
        check(abs(peak-data['mix_peak']) < 2/32767 and 0 < peak < 1 and
              data['clip_samples'] == 0 and len(samples)%2 == 0, k+' audio peak')
        if k == 'FC':
            check(data['chain_count']==56 and data['chain_gold']==9974 and data['wave_ticks']>1 and
                  data['peak_roots']<=3 and data['peak_launches']<=10, 'separate audio run collapse')
        data.update(wav=f'Audio/{k}_mix.wav', pcm_peak=round(peak,6), seconds=round(len(samples)/96000,3))
        with wave.open(str(out/data['wav']), 'wb') as dst:
            dst.setparams((2, 2, 48000, 0, 'NONE', 'NONE'))
            dst.writeframes(raw)
        with wave.open(str(out/data['wav'])) as src:
            check(src.readframes(src.getnframes()) == raw, 'lossless PCM wrap')
        mixes[k] = data
    return dict(wav_files=len(bank), bank_rate=48000, bank_sha256_verified=True, mixes=mixes)


def telemetry(career, audio):
    memory = rows('memory.csv')
    check(memory and all(int(r['pid']) == career['pid'] for r in memory), 'memory PID')
    result = dict(steady={}, gameplay={}, memory_pid=career['pid'],
                  process_peak_dedicated_MiB=max(float(r['dedicated_MiB']) for r in memory),
                  process_peak_shared_MiB=max(float(r['shared_MiB']) for r in memory),
                  method='Wall time. Ground view after >=4s and >90 frames. Gameplay excludes bulk replay and capture stalls. GPU process counters, not total card usage.')
    for k in codes:
        stationary = rows(k+'_steady.csv')
        check(len(stationary)==240 and all(int(r['frame'])==int(stationary[0]['frame'])+i
              for i,r in enumerate(stationary)), k+' frame sequence')
        mib = [float(r['dedicated_MiB']) for r in memory if r['phase']==k]
        result['steady'][k] = {**stats(stationary), 'memory_samples':len(mib),
                               'dedicated_MiB_peak':max(mib, default=None)}
        result['gameplay'][k] = stats(rows(k+'_frames.csv'))
    start = audio['mixes']['FC']['break_frame']
    frames = [r for r in rows('Audio/FC_frames.csv') if int(r['frame']) >= start]
    check(int(frames[0]['frame']) == start and all(int(r['frame'])==start+i for i,r in enumerate(frames)) and
          max(int(r['chain']) for r in frames) == 56, 'uninterrupted collapse trace')
    result['collapse'] = {**stats(frames), 'source':'Audio/FC_frames.csv', 'break_frame': start,
                          'peak_awake':max(int(r['awake_rigid_bodies']) for r in frames),
                          'pid':audio['mixes']['FC']['pid'], 'screenshots':0}
    return result


def check_shots():
    primary = [inspect_image(name+'.png') for name in shots]
    bonus = [inspect_image(name+'.png') for name in ('EastRoom_Charge','FC_WaveComplete')]
    views = []
    directions = rows('../../tools/ring_c.csv')
    for item in directions:
        k, name = item['map'], item['file']
        log = read('Ring_'+k+'.log')
        check('Tracing Screenshot "'+name+'" taken with size: 1920 x 1080' in log, name)
        views.append(inspect_image(name+'.png'))
    check(set('Ring'+k+'_'+d for k in codes for d in 'NESW').issubset({i['file'] for i in directions}), 'ring directions')
    board = inspect_image('BeforeAfter_Compare.png', (3960,3776))
    source = ['../Phase5/'+s+'_Excavator.png' for s in ('01_BM_SouthPortico','04_WH_SouthPortico','05_FC_HallOfSupremeHarmony')]
    check(re.search(r'DS5_DEVICE .*?rhi=D3D11', read('../Phase5/Career.log')), 'v1 renderer')
    board['left'] = [inspect_image(s,(1600,900)) for s in source]
    board['right'] = [shots[i]+'.png' for i in (1,3,5)]
    board['layout'] = '2 columns x 3 rows. D3D11 scaled 1.2x at left, DX12 1:1 at right. No crop. Different action timings.'
    with Image.open(out/board['file']) as page:
        for i, name in enumerate(board['right']):
            top = 252+i*1187
            with Image.open(out/name) as curr:
                check(np.array_equal(np.asarray(page.crop((1992,top,3912,top+1080))),np.asarray(curr.convert('RGB'))), 'stale board '+name)
    (out/'Reference').mkdir(exist_ok=True)
    old = out/'../UpgradeB/05_WH_Interior_1080p.png'
    dest = out/'Reference/EastRoom_B.png'
    if not dest.exists() or sha(dest)!=sha(old):
        shutil.copyfile(old,dest)
    return dict(primary=primary, extras=bonus, views=views, comparison=board,
                east_room_before=inspect_image('Reference/EastRoom_B.png'))


def check_saves():
    active = [p.name for p in (root/'Saved/SaveGames').rglob('*.sav')]
    check(not active, ('saves still present',active))
    backups = doc('preexisting_career.json') if (out/'preexisting_career.json').exists() else []
    for item in backups:
        check(sha(root/item['backup']) == item['sha256'].lower(), 'career backup '+item['name'])
    return dict(active_saves=active, audit_slots_remaining=0, clean_start=dict(map='BM', pad=0, usd=0, tier=1, owned_mask=1),
                original_backups=backups, original_hashes_verified=True)


def check_shadows(runs, career):
    ini = (root/'Config/DefaultEngine.ini').read_text(encoding='utf-8-sig')
    cfg = {k:int(v) for k,v in re.findall(r'^(r\.Shadow\.Virtual\.(?:Clipmap\.\w+|MaxPhysicalPages))=(\d+)',ini,re.M)}
    check(cfg.get('r.Shadow.Virtual.MaxPhysicalPages')==5120 and len(cfg)>=3, 'project VSM settings')
    for name, item in runs.items():
        if name in ('Automation','Verify'):
            continue
        log=read(item['log'])
        check(all('[['+k+':'+str(v)+']]' in log for k,v in cfg.items()), 'outdated VSM session '+name)
    check(all(r['first']==cfg['r.Shadow.Virtual.Clipmap.FirstLevel'] and
              r['pages']==cfg['r.Shadow.Virtual.MaxPhysicalPages'] for r in career['renders']), 'VSM runtime values')
    return dict(settings=cfg, warnings=sum(item['vsm_warnings'] for item in runs.values()),
                ring_directions=12, collapse_runs=2, engine_shader_changed=False,
                mechanism='UE 5.9 fixes MARKING_JOB_QUEUE_SIZE in the non-Nanite shader. Limit overlapping clip levels and reserve physical pages. No log filtering.')


def make_review(perf, audio):
    fps = [s['average_fps'] for s in perf['steady'].values()]
    values = dict(files=json.dumps([s+'.png' for s in shots]), count=perf['collapse']['frames'],
                  wave=format(perf['collapse']['average_fps'],'.2f'), range=f'{min(fps):.2f}–{max(fps):.2f}',
                  bmpeak=format(audio['mixes']['BM']['mix_peak'],'.3f'), fcpeak=format(audio['mixes']['FC']['mix_peak'],'.3f'))
    page = Path(__file__).with_name('upgrade_c_review.html').read_text(encoding='utf-8')
    for k,v in values.items():
        page = page.replace('@@'+k+'@@', str(v))
    check('@@' not in page, 'review variable')
    for f in re.findall(r'(?:src|href)="([^"]+)"',page):
        if not f.startswith(('#',"'")) and f!='final_results.json':
            check((out/f).is_file(), 'review link '+f)
    (out/'review.html').write_text(page,encoding='utf-8')


def main():
    build, auto = build_and_tests()
    runs = sessions()
    check(not runs['Automation']['startup_warning_categories'], 'automation log warning')
    career = parse_events()
    check(career['pid']==runs['Career']['pid'], 'career process')
    maps = check_maps()
    vsm = check_shadows(runs,career)
    plaster = check_plaster()
    audio = check_audio()
    perf = telemetry(career, audio)
    images = check_shots()
    saves = check_saves()
    check(not list(out.glob('*.sampling')), 'sampling not finished')
    totals = dict(passed=True, version='2.0.0', verified_at=datetime.now().astimezone().isoformat(timespec='seconds'),
                  build=build, automation=auto, maps=maps, plaster=plaster, vsm=vsm,
                  e2e=career, audio=audio, performance=perf, saves=saves, images=images,
                  windows={key: runs['Window_'+key]['exit'] for key in (*codes,'DX11','Editor')},
                  sessions=runs, review='review.html')
    make_review(perf,audio)
    results = out/'final_results.json'
    results.with_suffix('.tmp').write_text(json.dumps(totals,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    results.with_suffix('.tmp').replace(results)
    print('PHASE_C_PASS', results)
    print(json.dumps(dict(performance=perf, audio_peaks={k: v['mix_peak'] for k,v in audio['mixes'].items()},
                          vsm=vsm, cash=maps['net_usd'], live_audio=career['audio_played']), indent=2))


if __name__=='__main__':
    main()
