"""Assemble the local, network-free screening room from MP4 decoder exports."""
from take_data import *
from graphics import put,bars,YELLOW,WHITE
from PIL import Image, ImageDraw
def tc(f):
    return f'{f//1800:02d}:{f//30%60:02d}:{f%30:02d}'
P=D/'thumbs';P.mkdir(exist_ok=True)
shots=read(L/'storyboard.json')
assert len(shots)==16
w,h=640,360
g,margin,top,caption=22,40,132,68
sheet=Image.new('RGB',(4*w+3*g+2*margin,top+4*(h+caption)+3*g+margin),(15,18,21))
draw=ImageDraw.Draw(sheet);width=sheet.width
bars(draw,margin,42,3,49,21,13)
put(sheet,(margin+136,65),'暴力拆迁模拟器',54,WHITE,'zh',950,1,'l')
put(sheet,(margin+580,68),'实机宣传片    /    分镜审片',30,YELLOW,'zh',750,2,'l')
put(sheet,(width-margin,52),'1920 × 1080     /     30 FPS     /     00:01:00:15',32,WHITE,'en',900,2,'r')
put(sheet,(width-margin,92),'16 个审片点      ·      下方时间码为抽帧位置（分 ∶ 秒 ∶ 帧）',22,(174,186,194),'zh',550,1,'r')
for i,s in enumerate(shots):
    x=margin+(i%4)*(w+g);y=top+(i//4)*(h+g+caption)
    with Image.open(W/f"board_{s['poster']}.png") as im:
        assert im.size==(1920,1080)
        tile=im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS)
    sheet.paste(tile,(x,y))
    tile.resize((384,216),Image.Resampling.LANCZOS).save(P/(s['id']+'.jpg'),quality=92,subsampling=0,optimize=True)
    draw.rectangle((x,y+h,x+w-1,y+h+caption-1),fill=(32,38,43))
    draw.polygon([(x,y+h),(x+90,y+h),(x+73,y+h+caption-1),(x,y+h+caption-1)],fill=YELLOW)
    cy=y+h+caption//2
    put(sheet,(x+40,cy),s['id'],29,(17,21,24),'cond',tracking=1)
    put(sheet,(x+106,cy),s['title'],27,WHITE,'zh',770,0,'l')
    put(sheet,(x+w-16,cy),tc(s['poster']),26,(204,215,221),'en',700,1,'r')
sheet.save(D/'storyboard_contact_sheet.png',compress_level=5)
sheet.resize((1600,round(sheet.height*1600/sheet.width)),Image.Resampling.LANCZOS).save(W/'review_board.jpg',quality=95)
keys=read(L/'decode.json')['keys']
strip=Image.new('RGB',(1600,1350))
names=['展柜破裂','坚毅桌重击','挖掘机登场','太和殿坍塌','正式片名','片尾彩蛋']
links=[]
for i,(f,n) in enumerate(keys.items()):
    with Image.open(D/'keyframes'/n) as im:
        assert im.size==(1920,1080)
        strip.paste(im.resize((800,450),Image.Resampling.LANCZOS),((i%2)*800,(i//2)*450))
        im.resize((480,270),Image.Resampling.LANCZOS).save(P/f'key{i+1}.jpg',quality=92,subsampling=0,optimize=True)
    links.append(f'<a href="keyframes/{n}" target="_blank"><img width="480" height="270" alt="{names[i]}" src="thumbs/key{i+1}.jpg"><span>{names[i]}<time>{tc(int(f))}</time></span></a>')
strip.save(W/'review_keys.jpg',quality=96,subsampling=0)
def shot(s):
    return f"""<button class="shot" data-frame="{s['start']}" data-end="{s['end']}" aria-label="{s['id']} {s['title']} {tc(s['start'])}"><img src="thumbs/{s['id']}.jpg" width="112" height="63" alt=""><span><small>{s['id']}<time>{tc(s['start'])} – {tc(s['end'])}</time></small><strong>{s['title']}</strong><em>{s['description']}</em></span></button>"""
tpl=(D/'scripts/review_template.html').read_text(encoding='utf8')
for key,value in [('SHOTS','\n'.join(map(shot,shots))),('KEYS','\n'.join(links)),('MOVIE',EN),('NAMED',NAME),('VBR',f"{read(L/'media.json')['video']['bitrate_bps']/1e6:.2f}"),('LUFS',str(read(L/'aac.json')['ebur128']['i'])),('PEAK',str(read(L/'aac.json')['ebur128']['tp']))]:
    tpl=tpl.replace('@@'+key+'@@',value)
(D/'review.html').write_text(tpl,encoding='utf-8')
print('Rendered',sheet.size,'16 shots, 6 keyframes, offline player.')
