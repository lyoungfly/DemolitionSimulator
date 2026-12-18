"""Release manifest for the verified master. Run after the capture and cleanup checks."""
import csv,datetime,sys
from html.parser import HTMLParser
from PIL import Image
from take_data import *
from edit import TAPES
from finish import media
ROOT=D.parent
def tc(n):return f'{n//1800:02d}:{n//30%60:02d}:{n%30:02d}'
def meta(path):
    return dict(file=path.relative_to(D).as_posix(),bytes=path.stat().st_size,sha256=sha(path))
def image_info(p):
    with Image.open(p) as im:
        size=im.size;im.verify()
    return dict(**meta(p),width=size[0],height=size[1])
class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.refs=set()
    def handle_starttag(self,tag,attrs):
        for a,v in attrs:
            if a in ('href','src','poster') and not v.startswith(('#','https://')):self.refs.add(v)
def main():
    J=lambda k:read(L/(k+'.json'))
    checked=J('native_check');source=J('takes');cuts=J('timeline');shots=J('storyboard')
    mix=J('mix');aac=J('aac');dec=J('decode');events=J('events');cue=J('mix_cues')
    browser=J('browser_check');arc=J('archive');cleanup=J('cleanup');safety=J('save_safety')
    v=media();assert v==J('media')
    main,copy,wav=[meta(D/n) for n in [NAME,EN,'master_audio.wav']]
    revision=J('github_edit') if (L/'github_edit.json').exists() else None
    assert main['sha256']==copy['sha256']
    if revision:
        assert revision['master_sha256']==main['sha256'] and revision['original_sha256']==checked['master_sha256']
        assert revision['frames_identical_outside_title']==1575 and revision['aac_packets_identical']==v['audio']['packets']
    else:
        assert checked['master_sha256']==main['sha256']
    assert 58<=v['seconds']<=63 and v['video']['packets']==dec['decoded_frames']==1815
    assert not dec['unexpected_black'] and not dec['nonblack_identical']
    assert aac['clipped_samples']==mix['clip_samples']==0 and all(-14.5<a['ebur128']['i']<-13.5 and a['ebur128']['tp']<=-1 and a['pcm_peak']<.9 for a in (aac,mix))
    assert aac['decoded_samples_per_channel']==mix['samples_per_channel']==2904000
    assert all(not x for x in [cleanup['temporary_files_remaining'],cleanup['temporary_saves_remaining'],cleanup['active_saves_remaining']])
    assert not list((ROOT/'Saved').rglob('DS_Trailer_*'))
    # A later title-only edit does not touch career slots created after the shoot.
    career=list((ROOT/'Saved'/'SaveGames').glob('*'))
    if revision:
        cleared=datetime.datetime.fromisoformat(cleanup['cleared']).timestamp()
        assert all(p.name in ('DS_Career_0.sav','DS_Career_1.sav') and p.stat().st_mtime>cleared for p in career)
        revision['post_capture_career_files']=len(career)
    else:
        assert not career
    assert not list(D.rglob('*.bgra')) and not list(D.rglob('*.take')) and not list(W.rglob('*.png'))
    for name,hash0 in safety['preexisting_files_sha256'].items():
        assert sha(ROOT/safety['backup']/name)==sha(ROOT/safety['originals']/name)==hash0.lower()
    baseline=(ROOT/'Saved/UpgradeC/final_results.json').read_text(encoding='utf-8-sig').lower()
    maps={p.stem:sha(p) for p in (ROOT/'Content/Demolition/Maps').glob('L_*.umap')}
    assert len(maps)==3 and all(digest in baseline for digest in maps.values())
    build=(L/'Build.log').read_text(encoding='utf-16',errors='replace')
    assert 'DemolitionSimulatorEditor Win64 Development' in build and 'Result: Succeeded' in build
    bad=re.findall(r'(?i)\b(?:warning|error)\b|错误|警告',build)
    assert not bad,bad
    auto=J('Automation/index')
    assert J('Automation.session')['passed'] and auto['succeeded']==len(auto['tests'])==14 and auto['succeededWithWarnings']==auto['failed']==auto['notRun']==0
    assert all(t['state']=='Success' and t['errors']==t['warnings']==0 for t in auto['tests'])
    changed=['Private/DemolitionEconomy.cpp','Private/DemolitionAudioSubsystem.cpp','Tests/Phase5Career.cpp','Tests/DemolitionTrailer.inl']
    files={k:sha(ROOT/'Source/DemolitionSimulator'/k) for k in changed}
    binary=ROOT/'Binaries/Win64/UnrealEditor-DemolitionSimulator.dll'
    assert all((ROOT/'Source/DemolitionSimulator'/k).stat().st_mtime<=binary.stat().st_mtime for k in files)
    compile_result=dict(target='DemolitionSimulatorEditor Win64 Development',status='Succeeded',warnings=0,errors=0,source_sha256=files,log='logs/Build.log')
    automation=dict(passed=auto['succeeded'],failed=auto['failed'],succeeded_with_warnings=auto['succeededWithWarnings'],tests=[t['fullTestPath'] for t in auto['tests']],file='logs/Automation/index.json')
    takes={}
    for k in TAPES:
        assert J(k+'.session')['passed']
        takes.update(logs(k))
    assert {k:{s:t for s,t in a.items() if s!='data'} for k,a in takes.items()}==source
    assert all('D3D12 SM6 Lumen TSR VSM native=1920x1080' in v['device'] and v['device'].startswith('5.9.0-') and 'slot=DS_Trailer_' in v['device'] for v in source.values())
    assert all(sha(D/'clips'/(c['name']+'.mkv'))==c['sha256'] for c in arc)
    assert sum(v['frames'] for v in cuts)==1815 and len(cuts)==29
    assert all(q['out']+1==z['in'] for q,z in zip(cuts,cuts[1:])) and cuts[0]['in']==0 and cuts[-1]['out']==1814
    actual=[v for v in cuts if 'source_fps' in v]
    for x in actual:
        assert x['hud']==(x['in']>=390 and x['name']!='gold')
        assert x['native_out']-x['native_in']+1==x['frames']*x['step']
    assert all(v['step']==1 or v['source_fps']==60 for v in actual)
    durations=Counter()
    for cut in cuts:durations[cut['name'] if cut['name'].startswith('!') else 'UE']+=cut['frames']
    assert durations=={'UE':1503,'!title':240,'!hook':15,'!bounty':24,'!black':33}
    assert checked['unique_raw_frame_hashes']==checked['native_timeline_frames']==1503
    assert len(shots)==16
    for s in shots:
        s['start_tc']=tc(s['start']);s['end_tc']=tc(s['end']);s['poster_tc']=tc(s['poster'])
        s['frames']=s['end']-s['start']+1
        s['sections']=[x['name'] for x in cuts if s['start']<=x['in']<=s['end']]
        assert sum(x['frames'] for x in cuts if s['start']<=x['in']<=s['end'])==s['frames']
    assert all(e['sample']==round(e['frame']*1600) for e in events)
    assert all(e['sample']==round(e['frame']*1600) for e in cue)
    assert len({e['file'] for e in cue})==mix['unique_wavs_used'] and len(cue)==mix['played']
    assert all((ROOT/'Exchange/Audio'/c['file']).is_file() for c in cue)
    actual_cues=Counter((c['origin'],c.get('key'),c['sample']) for c in cue if ' UE ' in c['origin'])
    keyed=Counter((f"{e['take']} UE {e['ue']}",e['key'],e['sample']) for e in events if 'key' in e)
    required=Counter((f"{e['take']} UE {e['ue']}",e['key'],e['sample']) for e in events if 'key' in e and e['event'] not in ('Cash','Debris'))
    assert not (actual_cues-keyed) and not (required-actual_cues)
    assert sum((keyed-actual_cues).values())==sum(mix['voice_limited'].values())
    checks={};rows=list(csv.DictReader((L/'frames.csv').open(encoding='utf-8-sig')))
    for take in ('glass','shop','desk','throne','portico','southB','wave','joke'):
        selected=[row for row in rows if row['take']==take]
        checks[take]=dict(hud_peak={k:max(int(row[k]) for row in selected) for k in ['chain','chain_usd','combo','combo_usd']},
                          wallet_at_exit=int(selected[-1]['cash']),events_by_type=dict(Counter(e['event'] for e in events if e['take']==take)),
                          impacts=[e['frame'] for e in events if e['take']==take and e['event'] in ('Hit','Break','Upgrade')])
        if take in ('glass','desk','throne','joke'): checks[take]['payouts']=[e for e in events if e['take']==take and e['event']=='payout']
    assert checks['wave']['hud_peak']=={'chain':56,'chain_usd':99740,'combo':59,'combo_usd':101490}
    assert checks['wave']['events_by_type']['Collapse']==56 and checks['portico']['hud_peak']['chain']==9
    assert checks['throne']['wallet_at_exit']==69140 and checks['glass']['payouts'][0]['cash']==330 and checks['desk']['payouts'][0]['cash']==18170
    assert [(e['frame'],e['cash']) for e in checks['joke']['payouts']]==[(1778,150),(1779,350)]
    keys=[dict(frame=int(k),timecode=tc(int(k)),**image_info(D/'keyframes'/n)) for k,n in dec['keys'].items()]
    assert len(keys)==6 and all((k['width'],k['height'])==(1920,1080) for k in keys)
    assert browser['passed'] and browser['end']['frame']==1814 and browser['media']['keys']==6 and browser['media']['shots']==16
    page=(D/'review.html').read_text(encoding='utf-8');parser=Links();parser.feed(page)
    assert '@@' not in page and '暴力拆迁模拟器' in page
    assert all((D/k).is_file() for k in parser.refs if k!='trailer_report.json')
    capture=dict(engine='Unreal Engine 5.9.0-61469031',GPU='NVIDIA GeForce RTX 4070 SUPER',renderer='D3D12 SM6 Lumen GI + reflections, VSM, TSR, Lit, 100% screen percentage',mode='-game -RenderOffscreen -DemolitionTrailer / FScreenshotRequest → BGRA8',resolution=[1920,1080],
                 fixed_steps=[30,60],sessions=TAPES,formal_maps_sha256=maps,formal_maps_match_upgrade_c=True,
                 verified_takes=len(source),recorded_production_frames=sum(t['frames'] for t in source.values()),
                 archived_takes=len(arc),archived_source_frames=sum(t['frames'] for t in arc),archive_bytes=sum(t['bytes'] for t in arc),
                 source_intervals_native_frames=sum(c['frames']*c['step'] for c in actual),
                 game_frames_in_master=durations['UE'],title_frames=durations['!title'],impact_card_frames=39,designed_black_frames=33,
                 slow_motion=dict(take='wave',rate=0.5,native_fps=60,start=1379,end=1423,frames=45,interpolated=0),
                 github_title_revision=revision,native_provenance=checked,archive_manifest='logs/archive.json',source_log_index='logs/takes.json')
    report=dict(title='暴力拆迁模拟器',english_title='VIOLENT DEMOLITION SIMULATOR',version='2.0',created=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
                frame_convention='Zero-based, inclusive in/out and start/end, MM:SS:FF at 30 fps. The mix slow_window_frames stop is exclusive. Native 60 Hz cues can fall between output frames.',
                mp4=main,english_mirror=copy,mirror_byte_identical=True,wav=wav,streams=v,video_command=J('video_command'),mux_command=J('mux_command'),capture=capture,
                shots=shots,timeline=cuts,verified_moments=checks,contact_sheet=image_info(D/'storyboard_contact_sheet.png'),keyframes=keys,
                sound=dict(master=mix,aac_decoded=aac,logged_events=len(events),sample_accurate_engine_cues=sum(actual_cues.values()),sample_accurate_non_coin_non_debris_cues=sum(required.values()),
                           input_bank='Exchange/Audio',score='scripts/score.py',mixer='scripts/mix_audio.py',cue_log='logs/mix_cues.json',timing='48000 × frame / 30, 1600 samples per frame, 800 per half-frame'),
                decode=dec,browser=browser,offline_links_checked=len(parser.refs),build=compile_result,automation=automation,save_safety=safety,cleanup=cleanup,
                editorial_notes=['三处地标分次录制，跨镜钱包随拍摄进度变化。游戏 HUD、连击和赏金保持实机读数。','镜头 05 分为实机展柜与冲击字卡两个审片点。展柜和坚毅桌在入镜前已受击。','木槌通过原生作业中心菜单购买，点击指针和引导线为后期标注。','铁锤在游戏内达到 0.75 秒时自动挥出，最后可见蓄力读数 97.8%，下一帧触发重击，最终结算 +$18,170。','片尾一拳造成 $150 展柜和 $350 陶器相继破碎，合计 +$500。','母带用原始 BGRA 制作。留存的无字版 RGB 压缩片段为 CRF 10，有损。','只测试了本机 Edge 和 FFmpeg。未验证第三方转码、真机和硬件解码。'])
    save(D/'trailer_report.json',report)
    assert all((D/k).is_file() for k in parser.refs)
    table='\n'.join(f"| {s['id']} | {s['title']} | {s['start_tc']} – {s['end_tc']} | {s['start']} – {s['end']} | {s['poster']} |" for s in shots)
    notes=(D/'scripts/notes_template.md').read_text(encoding='utf8')
    for key,val in [('TABLE',table),('VBR',f"{v['video']['bitrate_bps']/1e6:.2f}"),('SHA',main['sha256']),('SIZE',f"{main['bytes']:,}"),('MB',f"{main['bytes']/1e6:.2f}"),('LOGGED',sum(actual_cues.values())),('DATE',report['created'][:10])]:
        notes=notes.replace('@@'+key+'@@',str(val))
    assert '@@' not in notes
    (D/'README_TRAILER.md').write_text(notes,encoding='utf8')
    print('RELEASE PASS',main,'audio cues',sum(actual_cues.values()),'html resources',len(parser.refs),'tests',automation['passed'],'capture',durations,flush=True)
if __name__=='__main__':main()
