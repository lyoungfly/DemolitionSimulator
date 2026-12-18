"""Frame-accurate EDL. All ranges in Python are half open. No synthetic gameplay frames."""
from take_data import *
TAPES=['BM','WH','FC','lamps','gold','tail']
CUTS=[
# start, exclusive stop, native take, first source frame, source frames per timeline frame
(0,105,'museum',0,1),(105,195,'court',0,1),(195,285,'lawn',0,1),(285,390,'palace',0,1),
(390,435,'glass',53,1),(435,450,'!hook',0,1),
(450,485,'case',3,1),(485,520,'ritual',30,1),(520,555,'flame',3,1),
(555,576,'shop',5,1),(576,620,'lattice',18,1),(620,660,'crystal',30,1),
(660,735,'desk',51,1),(735,780,'marble',58,1),
(780,804,'rosetta',165,1),(804,827,'crane',88,1),(827,849,'relief',85,1),(849,876,'throne',133,1),(876,900,'!bounty',0,1),
(900,1005,'gold',2,1),(1005,1140,'portico',8,1),(1140,1260,'southB',10,1),
(1260,1379,'wave',45,2),(1379,1424,'wave',283,1),(1424,1470,'wave',328,2),
(1470,1710,'!title',0,1),(1710,1734,'!black',0,1),(1734,1806,'joke',103,1),(1806,1815,'!black',0,1)]
SHOTS=[
('01',0,55,'大英博物馆 · 南立面','低空越过铁栏，抬升至爱奥尼柱廊'),
('02',105,161,'大英博物馆 · 大中庭','向阅览室推进，仰摇至玻璃网壳'),
('03',195,241,'白宫 · 南草坪','贴近草坪横移，喷泉掠过门廊中轴'),
('04',285,363,'太和殿 · 御路','顺着云龙石上升，露出匾额与重檐'),
('05A',390,397,'石碑展柜 · 最后一拳','工装手套击穿玻璃，金色 X 与赏金同框'),
('05B',435,444,'一切 · 皆可拆毁','黑钢字卡，切入 128 BPM 主段'),
('06',450,475,'赤手空拳','陈列柜与陶器、座前礼器、供灯连续破碎'),
('07',555,604,'作业中心 · 重木槌','实购木槌，敲碎菱花槅扇与水晶吊灯'),
('08',660,714,'铁锤 · 蓄力重击','椭圆办公室的坚毅桌与东厅大理石半身像'),
('09',780,862,'价值越高 · 赏金越狂','石碑、铜鹤、帕特农浮雕、九龙金漆宝座'),
('10',900,962,'液压挖掘机','低机位环绕，回转驾驶室，抬起铲斗'),
('11',1005,1085,'大英博物馆 · 柱廊','智能瞄准，主柱倒塌牵动山花'),
('12',1140,1220,'白宫 · 南门廊','柱身破碎，阳台和弧形檐口坠落'),
('13',1260,1420,'太和殿 · 56 件连锁坍塌','60 fps 原生物理帧，屋瓦腾空时半速播放'),
('14',1470,1580,'暴力拆迁模拟器','四阶工具、GitHub 项目网址与二维码'),
('15',1710,1781,'彩蛋 · 再来一拳','静场 0.8 秒，最后一只玻璃柜和陶器应声而碎')]
def assemble():
    takes={}
    for name in TAPES:
        assert read(L/(name+'.session.json'))['passed'],name
        takes.update(logs(name))
    events=[]; ledger=[]; cuts=[]; cursor=0
    for a,b,k,origin,step in CUTS:
        assert cursor==a and b>a
        cursor=b
        cut={'in':a,'out':b-1,'frames':b-a,'name':k}
        cuts.append(cut)
        if k.startswith('!'):continue
        reel=takes[k]; f=reel['data']; last=origin+step*(b-a)
        assert reel['cut'] and last<=len(f) and (W/(k+'.bgra')).stat().st_size==len(f)*8294400
        cut.update({'log':reel['log'],'native_in':origin,'native_out':last-1,'source_fps':reel['fps'],'step':step,'speed':30*step/reel['fps'],'hud':reel['hud'],'ue_in':f[origin]['ue'],'ue_out':f[last-1]['ue']})
        for v in f[origin:last]:
            # Map 60 Hz transients to the exact half-frame sample, no rounding to the nearest beat.
            frame=a+(v['i']-origin)/step
            rec=dict(frame=frame,sample=round(1600*frame),take=k,source=v['i'],ue=v['ue'])
            for ev in v['events']:events.append({**rec,**ev})
            if (v['i']-origin)%step==0:
                ledger.append({**rec,**{j:value for j,value in v.items() if j not in ['events','ue','i']}})
    assert cursor==1815
    shots=[dict(id=j,start=a,end=(SHOTS[i+1][1] if i+1<len(SHOTS) else cursor)-1,poster=p,title=n,description=d) for i,(j,a,p,n,d) in enumerate(SHOTS)]
    save(L/'events.json',events);save(L/'timeline.json',cuts);save(L/'storyboard.json',shots)
    import csv
    with open(L/'frames.csv','w',encoding='utf-8-sig',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=ledger[0]);writer.writeheader();writer.writerows(ledger)
    save(L/'takes.json',{k:{j:w for j,w in v.items() if j!='data'} for k,v in takes.items()})
    print('frames',len(ledger),'cues',Counter(q['event'] for q in events))
    print('payouts',[(q['take'],q['frame'],q['cash']) for q in events if q['event']=='payout' and q['take']!='wave'])
    print('wave',max(v['chain'] for v in ledger),max(v['combo'] for v in ledger),max(v['combo_usd'] for v in ledger))
if __name__=='__main__':assemble()
