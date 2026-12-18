"""Build a self-contained local viewer of the Phase A runtime evidence."""
from pathlib import Path
import json
import html

def generate(out):
    def get(name):
        return json.loads((out/name).read_text('utf-8-sig'))
    report=get('results.json')
    bank=get('audio_verify.json')
    perf=get('collapse_compare.json')
    live=bank['live']
    assert bank['passed'] and report['passed']
    images=[
        ('01_NewArms_Crosshair','左直拳击碎展柜','玻璃棱片、尘雾与金色击碎标记'),
        ('02_Settings_Menu','作业中心','调整鼠标、反转 Y 轴和三路音量'),
        ('03_Excavator_RollingCollapse','太和殿连锁坍塌','智能瞄准与坍塌过程中的实时结算'),
        ('Review_Mallet','单手木槌','握持手套与工装袖口'),
        ('Review_Iron','双手铁锤','前后握点和双臂姿态'),
        ('Review_Sledge','铁锤蓄力','准星下方的蓄力进度')]
    images=[a for a in images if (out/(a[0]+'.png')).is_file()]
    code=['DemolitionPlayerController','DemolitionCharacter','SDemolitionOverlay','DemolitionExcavatorPawn','DemolitionWorldSubsystem','DestructibleAssetActor','DemolitionAudioSubsystem','DemolitionCatalog']
    entries=''.join('<a href="../../Source/DemolitionSimulator/Private/'+m+'.cpp">'+m+'.cpp</a>' for m in code)
    tabs=''.join('<button onclick="show('+str(i)+')"><small>0'+str(i+1)+'</small>'+html.escape(a[1])+'</button>' for i,a in enumerate(images))
    events=''.join('<tr><th>'+k+'</th><td>'+str(v)+'</td><td>'+str(live['played'].get(k,0))+'</td><td>'+str(live['maps']['BM']['played'].get(k,0))+'</td><td>'+str(live['maps']['FC']['played'].get(k,0))+'</td></tr>' for k,v in sorted(live['requested'].items()))
    rows=''.join('<tr><th>'+name+'</th><td>'+str(perf['v1'][key])+'</td><td>'+str(perf['phase_a'][key])+'</td></tr>' for key,name in [('average_fps','平均 FPS'),('p50_ms','中位帧时间 / ms'),('p95_ms','P95 / ms'),('max_ms','最慢帧 / ms'),('peak_active_rigid_bodies','峰值活动刚体')])
    clips=''.join('<option value="'+a['name']+'">'+a['name']+'　'+format(a['seconds'],'.2f')+' s</option>' for a in bank['assets'])
    template="""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>拆迁模拟器 · Phase A 实机审看</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101921;color:#f0f5f7;font:16px/1.6 system-ui,"Microsoft YaHei",sans-serif}main{max-width:1370px;margin:auto;padding:36px clamp(16px,4vw,68px) 60px}
header,.strip,figcaption{display:flex;justify-content:space-between;gap:16px;align-items:center;flex-wrap:wrap}header{border-top:4px solid #ffcd58;padding:22px 0}h1{font-size:clamp(24px,3vw,40px);margin:0}small,em,code{color:#ffcd58;font:600 14px/1.5 Consolas,monospace}em{font-size:18px}p{margin:6px 0 14px;color:#b1c5d2}a{color:#7ce2d7;text-underline-offset:4px}figure{margin:0}img{aspect-ratio:16/9;width:100%;height:auto;display:block;background:#192531}figcaption{padding:12px 0}button,select{font:inherit;background:#20313f;color:#e6f0f4;border:none;padding:12px;text-align:left;cursor:pointer}button small{margin-right:9px}nav{display:flex;flex-wrap:wrap;gap:5px}nav button{flex:auto}button:hover,button.active{background:#345d63;color:white;box-shadow:inset 0 -3px #74ebdb}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:36px}h2{font-size:21px;border-top:1px solid #465868;padding-top:20px;margin-top:34px}audio,select{width:100%;margin:7px 0 16px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{padding:6px;text-align:right;border-bottom:1px solid #293947}th{font-weight:500;color:#c6d7e3}th:first-child{text-align:left}td:last-child{color:#7ce2d7}.links{display:flex;gap:9px 24px;flex-wrap:wrap;overflow-wrap:anywhere}label{display:block;color:#e0eeef}#category{width:40%}#clip{width:58%}#source{overflow-wrap:anywhere}#caption{margin-right:auto}a:hover{text-decoration-thickness:2px}
@media(max-width:820px){.grid{display:block}select#category,select#clip{width:100%}body{font-size:14px}nav button{flex-basis:44%}}
</style><main>
<header><div><small>DEMOLITION SIMULATOR　/　PHASE A</small><h1>操作、碎裂与声音</h1></div><div><em>@tests@ / @tests@　UE Automation</em><br>编译 0 错误 · 0 警告　/　119 个 SoundWave</div></header>
<figure><a id="original" href="01_NewArms_Crosshair.png" target="_blank"><img id="shot" src="01_NewArms_Crosshair.png" alt="实机检查图"></a><figcaption><small id="index"></small><span id="caption"></span><span>← → 切图　·　点击查看 1600 × 900 原图</span></figcaption></figure>
<nav>@tabs@</nav>
<div class="grid"><section><h2>UE 主混音实录</h2><p>48 kHz 双声道。保留原始电平，包含场景载入后的安静片段。太和殿录音包含验收用的购置准备。</p>
<label>大英博物馆 · 连拳、展柜碎裂和追打粗块<audio controls preload="metadata" src="BM_Gameplay.wav"></audio></label>
<label>太和殿 · 铁锤、柴油机、液压回转和连锁坍塌<audio controls preload="metadata" src="FC_Gameplay.wav"></audio></label>
<h2>六种材质对听</h2><p>每组依次播放受击、碎裂和粉碎。依次为玻璃、陶瓷、木料、石材、重石、金属，每组 5.5 秒。第 33 秒进入结构坍塌。</p>
<audio id="reel" controls preload="metadata" src="Material_Audition.wav"></audio>
<h2>试听原始音效</h2><p>原始素材的电平高于游戏混音。切换素材后请先调低播放器音量。</p>
<select aria-label="分类" id="category" onchange="filter()"></select> <select aria-label="素材" id="clip" onchange="listen()">@clips@</select>
<audio id="player" controls preload="metadata"></audio><a id="source">打开 WAV</a>
<h2>太和殿 · 56 件连锁</h2><p>同一台基，约 4.34 秒的静音窗口。RTX 4070 SUPER，D3D11，1600 × 900。两次运行的视角和场景进度有差异。</p>
<table><tr><th>指标</th><th>v1.0</th><th>Phase A</th></tr>@perf@</table></section>
<section><h2>声音触发与限流</h2><p>两次独立游戏进程合计。播放数按开始播放的 UE 组件计，含循环启动。分项限流会抑制密集碎落的重复声音，峰值 @voices@ / 20 路。</p>
<table><tr><th>事件</th><th>请求</th><th>播放</th><th>大英</th><th>太和殿</th></tr>@events@</table>
<h2>报告与原始数据</h2><div class="links"><a href="../../docs/UPGRADE_A_REPORT.md">升级报告</a><a href="Build.log">编译日志</a><a href="Automation/index.json">自动化测试</a><a href="audio_manifest.csv">音频清单</a><a href="audio_verify.json">音频校验</a><a href="collapse_compare.json">帧率对比</a><a href="Benchmark_frames.csv">逐帧记录</a><a href="results.json">总验收</a></div>
<h2>核心代码</h2><div class="links">@code@<a href="../../tools/gen_audio.py">gen_audio.py</a><a href="../../tools/build_upgrade_arms.py">build_upgrade_arms.py</a></div></section></div>
<script>
const el=id=>document.getElementById(id), imgs=@images@, buttons=document.querySelectorAll('nav button')
let current=0
function show(i){current=(i+imgs.length)%imgs.length;let [file,title,cap]=imgs[current];el('shot').src=el('original').href=file+'.png';el('shot').alt=title;el('caption').textContent=cap;el('index').textContent='0'+(current+1)+' / 0'+imgs.length;buttons.forEach((b,k)=>b.classList.toggle('active',k===current))}
document.addEventListener('keydown',e=>{if(e.target.matches('select,audio,input'))return;if(e.key==='ArrowLeft')show(current-1);if(e.key==='ArrowRight')show(current+1)})
const clips=[...el('clip').options], cats={Break:'碎裂',Hit:'受击',Crush:'粉碎',Debris:'残骸落地',Swing:'挥击',Collapse:'坍塌',Excavator:'挖掘机',Reject:'受阻',UI:'入账与界面',Ambient:'环境',Step:'脚步',Charge:'蓄力'}
for(const [k,v] of Object.entries(cats))el('category').add(new Option(v,k))
function filter(){let c=el('clip');c.replaceChildren(...clips.filter(o=>o.value.startsWith('SFX_'+el('category').value+'_')));c.selectedIndex=0;listen()}
function listen(){let name=el('clip').value+'.wav';el('player').src=el('source').href='../../Exchange/Audio/'+name;el('source').textContent=name}
document.querySelectorAll('audio').forEach(a=>a.onplay=()=>document.querySelectorAll('audio').forEach(b=>{if(a!==b)b.pause()}))
el('player').volume=.25;el('reel').volume=.25;filter();show(0)
</script></main></html>"""
    for key,value in dict(tests=report['tests'],voices=live['peak_voices'],tabs=tabs,images=json.dumps(images,ensure_ascii=False),events=events,perf=rows,code=entries,clips=clips).items():
        template=template.replace('@'+key+'@',str(value))
    (out/'review.html').write_text(template,encoding='utf8')

if __name__=='__main__':
    generate(Path(__file__).resolve().parents[1]/'Saved/UpgradeA')
