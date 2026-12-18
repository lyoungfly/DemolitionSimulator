"""Reconstruct Phase 5 only from the current UE sessions and the fresh disk ledger."""
from datetime import datetime
from pathlib import Path
import csv
import hashlib
import json
import math
import re
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Saved/Phase5'
CODES = ['BM', 'WH', 'FC']
SHOTS = [
    '01_BM_SouthPortico_Excavator.png', '02_BM_Exhibit_Hammer.png',
    '03_WH_Interior_Demolition.png', '04_WH_SouthPortico_Excavator.png',
    '05_FC_HallOfSupremeHarmony_Excavator.png', '06_FC_ThroneHall_CareerShop.png',
]


def require(value, label):
    if not value:
        raise RuntimeError(label)
    return value


def read(name):
    return (OUT / name).read_text(encoding='utf-8-sig')


def rows(name):
    return list(csv.DictReader(read(name).splitlines()))


def number(s):
    if re.fullmatch(r'-?\d+', s):
        return int(s)
    if re.fullmatch(r'-?\d+\.\d+', s):
        return float(s)
    return s


def statistics(samples):
    values = sorted(float(s['wall_ms']) for s in samples)
    n = len(values)
    require(n and values[0] > 0 and all(math.isfinite(v) for v in values), 'wall-time samples')
    return dict(frames=n, seconds=round(sum(values)/1000, 4),
                average_fps=round(n*1000/sum(values), 2),
                p50_ms=round(values[math.ceil(n*.50)-1], 3),
                p95_ms=round(values[math.ceil(n*.95)-1], 3),
                max_ms=round(values[-1], 3),
                peak_active_rigid_bodies=max(int(s['awake_rigid_bodies']) for s in samples))


def inspect_png(name, start):
    p = OUT / name
    data = p.read_bytes()
    require(p.stat().st_mtime >= start and len(data)>50000, 'stale or empty ' + name)
    require(data[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', data[16:24]) == (1600, 900), name)
    offset = 8
    while offset < len(data):
        size = struct.unpack_from('>I', data, offset)[0]
        end = offset+8+size
        require(zlib.crc32(data[offset+4:end]) == struct.unpack_from('>I', data, end)[0], 'PNG CRC ' + name)
        offset = end+4
    require(offset == len(data) and data[-8:-4] == b'IEND', 'PNG end ' + name)
    return dict(file=name, width=1600, height=900, sha256=hashlib.sha256(data).hexdigest())


def main():
    status = json.loads(read('results.json'))
    start = datetime.fromisoformat(status['started']).timestamp()
    live = datetime.fromisoformat(status['live_started']).timestamp()
    require(status['career_before'] == status['career_after'], 'player career modified')
    for name in ['Build.log', 'Automation/index.json', 'Verify.log', 'verify_formal_maps.json', 'target_access.json']:
        require((OUT / name).stat().st_mtime >= start, 'stale ' + name)
    for name in ['Career.log', 'ledger.csv'] + [code+'_frames.csv' for code in CODES]:
        require((OUT / name).stat().st_mtime >= live, 'stale ' + name)
    for key in ['Build', 'Automation', 'Verify', 'Career']:
        entry = status[key]
        require(not any(entry.get(k, 0) for k in ['exit', 'failures', 'errors', 'warnings']), key)
    auto = json.loads(read('Automation/index.json'))
    require(auto['succeeded'] == 8 and not any(auto[k] for k in ['failed', 'succeededWithWarnings', 'notRun', 'inProcess'])
            and len(auto['tests']) == 8 and all(x['state']=='Success' for x in auto['tests']), 'Automation')
    verify = json.loads(read('verify_formal_maps.json'))
    access = json.loads(read('target_access.json'))
    require(verify['passed'] and verify['process'] != verify['assembly_process'] and len(access)==1052, 'independent readback')
    map_checks = [line.split('MapCheck: ')[-1] for line in read('Verify.log').splitlines() if 'MapCheck: ' in line][-3:]
    require(len(map_checks)==3 and all(re.search(r'(?<!\d)0\s*(?:个错误|errors?).*?(?<!\d)0\s*(?:个警告|warnings?)', line, re.I)
            for line in map_checks), 'Map Check')
    log = read('Career.log')
    require('DS5_PASS' in log and 'DS5_FAIL' not in log and 'Set new viewmode:' not in log and
            'DS_YARD' not in log and all(k in log for k in ['-game', '-RenderOffscreen', 'r.ScreenPercentage = "100"',
            'r.VSync = "0"', 't.MaxFPS = "0"', 'r.Streaming.PoolSize = "3500"']), 'rendered live run')
    device = require(re.search(r'DS5_DEVICE engine=(\S+) gpu=\[(.*?)\] rhi=(\S+) pid=(\d+) slot=(DS_Audit_\w+)', log), 'device')
    engine, gpu, rhi, pid, slot = device.groups()
    require(engine.startswith('5.9.') and rhi=='D3D11' and '4070 SUPER' in gpu, 'reference GPU and engine')
    require(not list((ROOT/'Saved/SaveGames').glob(slot+'*.sav')), 'audit slot was not cleaned')
    events = [{k: number(v) for k, v in re.findall(r'(\w+)=([^\s]+)', line.split('DS5_EVENT ')[1])}
              for line in log.splitlines() if 'DS5_EVENT ' in line]

    def find(kind, code=None):
        return [e for e in events if e['kind']==kind and (not code or e['map']==code)]

    def one(kind, code=None):
        matches = find(kind, code)
        require(len(matches)==1, f'{kind} {code} events')
        return matches[0]

    arrivals = find('arrival')
    require([e['map'] for e in arrivals]==CODES+['BM'] and arrivals[0]['tier']==1 and arrivals[0]['wallet']==0
            and arrivals[0]['entries']==0 and arrivals[0]['mask']==1, 'clean start and travel')
    purchases = find('purchase')
    require([e['price'] for e in purchases]==[60,600,6000] and all(e['wallet']==e['before']-e['price'] for e in purchases),
            'purchases from earned funds')
    require([e['tier'] for e in find('equip')]==[2,3] and one('charged_hit')['lost_hp']==324 and
            one('follow_up')['paid']>4550, 'hand progression')
    require(all(one(kind) for kind in ['charged_finish','pediment','balcony','eaves','return_check','complete']), 'live support events')
    captures = find('capture')
    require(sorted(e['file'] for e in captures)==SHOTS and all((e['menu']==1 if e['file']==SHOTS[5] else
            e['popups']>0 and e['combo']>0) for e in captures), 'six gameplay screenshots')
    screenshots = [inspect_png(name, live) for name in SHOTS]
    ledger = rows('ledger.csv')
    require(len(ledger)==1052 and set(access)=={row['stable_id'] for row in ledger}, 'one ledger entry per physical root')
    for row in ledger:
        target = access[row['stable_id']]
        require(int(row['lost_hp'])==target['hp'] and int(row['paid_gold'])==target['gold'] and
                int(row['zones'])==len(target['parts']) and int(row['damage_bp'])==int(row['fracture_bp'])==10000,
                row['stable_id'])

    maps = {}
    for i, code in enumerate(CODES):
        verified = verify['maps'][code]
        values = [r for r in ledger if r['stable_id'].startswith(code+'.')]
        total = sum(int(r['paid_gold']) for r in values)
        restore = one('disk_check', code)
        require(one('enter', code)['tier']==4 and one('exit', code)['tier']!=4 and one('drive', code)['speed_cm_s']>0
                and one('joints', code)['yaw']>5 and one('summon', code), code+' driving')
        require(verified['Gold']==total==restore['earned'] and len(values)==verified['UniqueStableIds']==restore['rejected']
                and verified['PartReferences']==restore['retired'] and restore['replay_gold']==0
                and arrivals[i+1]['wallet']==restore['wallet'] and arrivals[i+1]['mask']==15, code+' restore and replay')
        frames = rows(code+'_frames.csv')
        end = one('sample_end', code)
        first = one('sample_start', code)['frame']
        require(len(frames)==end['frames'] and len(frames)>100 and int(frames[0]['frame'])>first
                and int(frames[-1]['frame'])==end['frame']<one('bulk_start', code)['frame']
                and all(int(b['frame'])>int(a['frame']) for a,b in zip(frames,frames[1:])), code+' frame boundaries')
        active = [s for s in frames if int(s['awake_rigid_bodies'])>0]
        breaks = [e for e in find('bucket_hit', code) if e['damage_bp']==10000]
        require(breaks and active and end['chain_gold']>0 and end['chain_count']>0, code+' live collapse')
        collapse = [r for r in frames if int(r['frame']) >= breaks[-1]['frame'] and
                    int(r['frame']) < one('exit', code)['frame'] and int(r['tier'])==4]
        maps[code] = {
            'map': verified['package'], 'roots': len(values), 'gold': total, 'usd': total*10,
            'completion_pct': 100*total/verified['Gold'], 'map_check': map_checks[i],
            'live': {'earned_gold':end['earned'], 'affected_roots':end['entries']-arrivals[i]['entries'],
                     'support_breaks':end['chain_count'], 'support_payout_gold':end['chain_gold'],
                     'bucket_breaks': [e['id'] for e in breaks], 'exit_on_ground':True},
            'performance': {**statistics(frames), 'with_awake_debris':statistics(active),
                            'after_last_support_failure_until_exit':statistics(collapse),
                            'raw':code+'_frames.csv'},
            'accelerated_coverage': {'additional_gold':total-end['earned'],
                                     'contacts':one('bulk_end', code)['contacts']},
            'disk_reload':restore,
        }
    final = one('complete')
    require(final['wallet']==187154 and one('return_check')['replay_gold']==0 and
            sum(m['gold'] for m in maps.values())==193814, 'final wallet')
    report = {
        'passed':True, 'started_utc':status['started'], 'engine':engine, 'gpu':gpu, 'rhi':rhi, 'pid':int(pid),
        'standalone':True, 'render_offscreen':True, 'viewport':[1600,900], 'screen_percentage':100,
        'vsync':False, 'frame_limit':0, 'sound':False, 'save_prefix':slot, 'audit_slot_cleaned':True,
        'player_slots_unchanged':True, 'player_slots_on_entry':status['career_before'],
        'build':status['Build'], 'automation':{'succeeded':auto['succeeded'], 'failed':auto['failed'],
            'cases':[t['fullTestPath'] for t in auto['tests']]},
        'readback':{'pid':verify['process'], 'assembly_pid':verify['assembly_process'], **verify['totals']},
        'startup_condition_diagnostics':{k:status[k]['startup_condition_diagnostics'] for k in ['Automation','Verify','Career']},
        'method': {
            'live':'UE -game, real-time scripted Enhanced Input and production menu actions. Targets selected using the production G helper with scripted focus and aim.',
            'coverage':'After live play on each map, accelerated actor Impact calls cover every remaining root and fragment without input or cooldown. Excluded from FPS. F5/F9 and replay follow each full clear.',
            'performance':'One monotonic wall-time delta per game-world tick. Loading, warm-up, two frames after each screenshot, coverage and reload excluded. Includes gameplay hitches. FPS = frames / total seconds. Nearest-rank percentiles.',
            'bodies':'Awake and simulating GLB debris. Excludes cosmetic chips and sleeping/query-only pieces.',
            'support_gold':'Subset of contract payments from SupportedDependents. No additional minting.',
        },
        'route':[e['map'] for e in arrivals], 'purchases':purchases,
        'economy':{'gross_gold':193814,'spent_gold':6660,'wallet_gold':final['wallet'],
                   'wallet_usd':final['wallet']*10,'fully_paid_roots':len(ledger),
                   'retired_zones':sum(int(r['zones']) for r in ledger),
                   'replay_attempts':sum(e['rejected'] for e in find('disk_check')+find('return_check')),
                   'duplicate_gold':0,'ledger':'ledger.csv'},
        'maps':maps,'screenshots':screenshots,'events':events,
    }
    path = OUT/'e2e_report.json'
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
    temp.replace(path)
    for k,m in maps.items():
        print(k, m['performance'])
    print('DS5_REPORT_PASS', path)


if __name__ == '__main__':
    main()
