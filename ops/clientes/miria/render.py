import json,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
W,BH,Y0=1080,140,1190
FONT=ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf',82)
YEL=(255,214,10,255)
words=json.load(open('words.json')); final=json.load(open('final.json'))
FIX={'-te':'te','da':None}
def clean(ws):
    out=[]
    for i,(s,e,t) in enumerate(ws):
        if t=='-te': t='te'
        if t=='da' and i>0 and ws[i-1][2]=='-te': t='dá'
        t=t.replace('recentimento','ressentimento')
        if i>1 and ws[i-2][2]=='-te' and t=='culpa,': t='culpa?'
        out.append([s,e,t])
    return out
def chunks(ws):
    cs=[];cur=[]
    for w in ws:
        txt=' '.join(x[2] for x in cur+[w])
        if cur and (len(cur)>=3 or len(txt)>17 or cur[-1][2][-1] in '.?!,'):
            cs.append(cur);cur=[]
        cur.append(w)
    if cur: cs.append(cur)
    return cs
def box_img(text):
    im=Image.new('RGBA',(W,BH),(0,0,0,0));d=ImageDraw.Draw(im)
    d.rounded_rectangle((60,8,W-60,BH-8),radius=30,fill=(0,0,0,255))
    if text:
        tw=d.textlength(text,font=FONT); sz=82; f=FONT
        while tw>W-170:
            sz-=4; f=ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf',sz); tw=d.textlength(text,font=f)
        bb=d.textbbox((0,0),text,font=f); h=bb[3]-bb[1]
        d.text(((W-tw)/2,(BH-h)/2-bb[1]),text,font=f,fill=YEL)
    return im.tobytes()
for f in sys.argv[1:]:
    ws=clean(words[f]); cs=chunks(ws); fin=final[f]
    dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','orig/'+f+'.mp4'],capture_output=True,text=True).stdout)
    n=int(round(dur*30)); empty=bytes(W*BH*4)
    cache={}
    starts=[c[0][0] for c in cs]
    ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-i','orig/'+f+'.mp4','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{BH}','-r','30','-i','-',
        '-filter_complex',f'[0:v][1:v]overlay=0:{Y0}:shortest=1[v]','-map','[v]','-map','0:a','-c:v','libx264','-profile:v','main','-bf','0','-pix_fmt','yuv420p','-crf','19','-preset','medium','-c:a','copy','-movflags','+faststart',f'out/{f}-am.mp4'],stdin=subprocess.PIPE)
    for i in range(n):
        t=i/30
        if t>=fin: ff.stdin.write(empty); continue
        idx=max([k for k,s in enumerate(starts) if s<=t+0.03] or [0])
        txt=' '.join(x[2] for x in cs[idx])
        if txt not in cache: cache[txt]=box_img(txt)
        ff.stdin.write(cache[txt])
    ff.stdin.close(); ff.wait()
    print(f,'chunks',len(cs),'ok',ff.returncode)
