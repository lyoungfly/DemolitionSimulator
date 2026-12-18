"""Replace the title GOPs only, retaining every decoded gameplay frame and the original AAC packets."""
from graphics import titles, REPO, cv2
from take_data import D, W, L, NAME, FF, read, save, sha
import subprocess as sp
import shutil
original=D/'original_before_github'
src=original/NAME
assert sha(src)==read(original/'native_check.json')['master_sha256']
dst=W/'github.mp4'
v=read(original/'video_command.json')
v[0]=str(FF)
v[-1]=str(W/'title.mp4')
v[-1:-1]=['-video_track_timescale','30000']
v[v.index('-force_key_frames')+1]='0'
if '--reuse' not in __import__('sys').argv:
    with sp.Popen(v,stdin=sp.PIPE) as proc:
        for i in range(240):
            proc.stdin.write(titles('title',i).tobytes())
        proc.stdin.close()
        assert proc.wait()==0
def run(*a):
    cmd=list(map(str,[FF,'-nostdin','-y','-loglevel','error','-xerror',*a]))
    sp.run(cmd,check=True)
    return cmd
a=run('-i',src,'-an','-frames:v',1470,'-c:v','copy',W/'pre.mp4')
b=run('-ss',57,'-i',src,'-an','-c:v','copy',W/'post.mp4')
(W/'join.txt').write_text('file pre.mp4\nduration 49.000\nfile title.mp4\nduration 8.000\nfile post.mp4\n')
mux=run('-f','concat','-safe','1','-i',W/'join.txt','-i',src,'-map','0:v','-map','1:a','-c','copy','-metadata','title=暴力拆迁模拟器','-metadata','comment='+REPO,'-movflags','+faststart','-video_track_timescale','30000','-movie_timescale','48000',dst)
def inspect(path):
    raw=sp.check_output([FF,'-v','error','-xerror','-i',path,'-map','0:v','-map','0:a','-c:a','copy','-f','framemd5','-']).decode().splitlines()
    return [[row for row in raw if row.startswith(str(i)+',')] for i in [0,1]]
old,audio=inspect(src)
new,sound=inspect(dst)
print('frames',len(old),len(new),'audio',len(audio),len(sound),audio==sound)
assert len(old)==len(new)==1815 and audio==sound
diff=[i for i in range(len(old)) if old[i]!=new[i]]
print('changed',min(diff),max(diff),len(diff))
assert min(diff)>=1470 and max(diff)<1710 and 1580 in diff
cap=cv2.VideoCapture(str(dst))
qr=cv2.QRCodeDetector()
tests=[]
for i in (1505,1580,1678):
    cap.set(1,i);ok,im=cap.read();assert ok
    for width in (1920,1280):
        frame=cv2.resize(im,(width,width*9//16),interpolation=cv2.INTER_AREA)
        val=qr.detectAndDecode(frame)[0]
        print(i,width,val,flush=True)
        assert val==REPO
        tests.append([i,width])
cap.release()
save(L/'github_edit.json',dict(url=REPO,original_sha256=sha(src),master_sha256=sha(dst),aac_packets_identical=len(audio),frames_identical_outside_title=1575,first_changed=min(diff),last_changed=max(diff),qr_checks=tests,pre=a,post=b))
save(L/'video_command.json',v)
save(L/'mux_command.json',mux)
shutil.copyfile(dst,D/NAME)
