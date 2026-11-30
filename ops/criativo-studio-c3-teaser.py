import subprocess
from PIL import Image, ImageDraw, ImageFont
V='/home/claude/sinapse-site/studio/vsl-v6.mp4'; G='/usr/share/fonts/truetype/google-fonts/'
W,H=1080,1920; ROXO=(124,77,255); BG=(18,12,38); AM=(255,214,10)
def run(c): subprocess.run(c,check=True)
def F(s,b=True): return ImageFont.truetype(G+('Poppins-Bold.ttf' if b else 'Poppins-Medium.ttf'),s)
def selo(d):
    f=F(26,False); t='Encenação ilustrativa · demonstração do app'; tw=d.textlength(t,font=f)
    d.rounded_rectangle(((W-tw)/2-22,40,(W+tw)/2+22,92),radius=24,fill=(0,0,0,170)); d.text(((W-tw)/2,48),t,font=f,fill=(255,255,255,230))
# overlay gancho
o=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(o); selo(d)
for i,t in enumerate(['Psicóloga, e se o seu','Reel chegasse pronto?']):
    f=F(64); tw=d.textlength(t,font=f); x=(W-tw)/2; y=1290+i*96
    d.rectangle((x-24,y-6,x+tw+24,y+88),fill=ROXO+(255,)); d.text((x,y),t,font=f,fill=(255,255,255))
o.save('o1.png')
# overlay reel pronto (cobre a legenda de baixo)
o=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(o); selo(d)
d.rectangle((0,1600,W,1880),fill=BG+(255,))
f=F(70); t='O Reel chega pronto.'; tw=d.textlength(t,font=f); d.rectangle(((W-tw)/2-24,1690,(W+tw)/2+24,1790),fill=(0,0,0)); d.text(((W-tw)/2,1696),t,font=f,fill=AM)
o.save('o2.png')
# cartão final
im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im); selo(d)
for i,t in enumerate(['Olha como é,','na prática:']):
    f=F(86); tw=d.textlength(t,font=f); d.text(((W-tw)/2,700+i*110),t,font=f,fill=(255,255,255))
f=F(54); t='Saiba mais'; tw=d.textlength(t,font=f)
d.rounded_rectangle(((W-tw)/2-60,1010,(W+tw)/2+60,1130),radius=60,fill=ROXO); d.text(((W-tw)/2,1032),t,font=f,fill=(255,255,255))
d.ellipse((W/2-150,1262,W/2-126,1286),fill=ROXO); f=F(40); d.text((W/2-112,1250),'Sinapse Studio',font=f,fill=(230,230,240))
im.save('card.png')
enc=['-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-r','30','-c:a','aac','-ar','48000','-b:a','160k']
run(['ffmpeg','-y','-loglevel','error','-ss','0','-t','2.9','-i',V,'-i','o1.png','-filter_complex','[0:v][1:v]overlay[v]','-map','[v]','-map','0:a']+enc+['s1.mp4'])
run(['ffmpeg','-y','-loglevel','error','-ss','25.0','-t','0.6','-i',V,'-ss','24.18','-t','1.5','-i',V,'-i','o2.png','-filter_complex',
     '[0:v]tpad=stop_mode=clone:stop_duration=0.9[a];[a][2:v]overlay,trim=0:1.5[v];[1:a]afade=t=out:st=1.3:d=0.2[au]','-map','[v]','-map','[au]','-t','1.5']+enc+['s2.mp4'])
run(['ffmpeg','-y','-loglevel','error','-loop','1','-t','2.6','-i','card.png','-ss','6.55','-t','2.6','-i',V,'-filter_complex','[1:a]afade=t=out:st=2.4:d=0.2[au]','-map','0:v','-map','[au]','-t','2.6']+enc+['s3.mp4'])
open('c3.txt','w').write("file 's1.mp4'\nfile 's2.mp4'\nfile 's3.mp4'\n")
run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i','c3.txt','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','studio-c3-teaser.mp4'])
