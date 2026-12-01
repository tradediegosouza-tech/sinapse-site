import subprocess
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,30
E='/home/claude/sinapse-site/estoque'; G='/usr/share/fonts/truetype/google-fonts/'
B=ImageFont.truetype(G+'Poppins-Bold.ttf',62); S=ImageFont.truetype(G+'Poppins-Regular.ttf',34); SB=ImageFont.truetype(G+'Poppins-Bold.ttf',40)
TEAL=(94,234,212); ORANGE=(255,181,71); DARK=(11,15,20)
cenas=[("burnout-01","Você posta,","aparece nos stories...",1.9),
("impacto-espelho-01","...e sente que","nada muda?",1.95),
("procrastinacao-01","Já comprou curso,","baixou modelo...",2.2),
("burnout-03","...e ainda tem que","gravar e editar tudo.",2.85),
("pensativa-alivio-00","Na Sinapse, o Reel","chega pronto.",2.1),
("autocuidado-01","Com o seu nome.","Você aprova e posta.",3.5)]
def run(c): subprocess.run(c,check=True)
def cap(l1,l2,hl):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im); y=1180
    for i,t in enumerate([l1,l2]):
        tw=d.textlength(t,font=B); x=(W-tw)/2
        d.rectangle((x-22,y-8,x+tw+22,y+84),fill=(0,0,0,235))
        d.text((x,y),t,font=B,fill=(TEAL if (i==1 and hl==1) else ORANGE if (i==1 and hl==2) else (255,255,255)))
        y+=100
    t='Conteúdo criado com IA'; d.text(((W-d.textlength(t,font=S))/2,1840),t,font=ImageFont.truetype(G+'Poppins-Regular.ttf',22),fill=(255,255,255,160))
    return im
def gancho(im):
    d=ImageDraw.Draw(im); F=ImageFont.truetype(G+'Poppins-Bold.ttf',84)
    for i,t in enumerate(['Você posta','e nada muda?']):
        tw=d.textlength(t,font=F); x=(W-tw)/2; y=330+i*120
        d.rectangle((x-26,y-6,x+tw+26,y+112),fill=ORANGE if i==1 else (255,255,255)); d.text((x,y),t,font=F,fill=DARK)
    return im
parts=[]
for n,(c,l1,l2,dur) in enumerate(cenas):
    im0=cap(l1,l2,1 if n in (1,3) else 2 if n in (4,5) else 0)
    (gancho(im0) if n in (0,1) else im0).save(f'c{n}.png')
    run(['ffmpeg','-y','-loglevel','error','-i',f'{E}/{c}.mp4','-i',f'c{n}.png','-filter_complex',
      f'[0:v]setpts=1.15*PTS,scale=1080:1920,trim=0:{dur},setpts=PTS-STARTPTS[v];[v][1:v]overlay=0:0','-r',str(FPS),'-t',str(dur),
      '-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-an',f'p{n}.mp4']); parts.append(f'p{n}.mp4')
im=Image.new('RGB',(W,H),DARK); d=ImageDraw.Draw(im)
d.ellipse((440,300,462,322),fill=TEAL); d.text((476,296),'SINAPSE',font=ImageFont.truetype(G+'Poppins-Bold.ttf',28),fill=(255,255,255))
for i,t in enumerate(['Reels para psicólogas,','sem você gravar.']):
    d.text(((W-d.textlength(t,font=B))/2,760+i*90),t,font=B,fill=(255,255,255))
for i,t in enumerate(['1 Reel pronto, com o seu nome, de presente.','Você aprova antes de postar.']):
    d.text(((W-d.textlength(t,font=S))/2,980+i*50),t,font=S,fill=(200,205,210))
bt='Comente REEL'; bw=d.textlength(bt,font=SB)
d.rectangle(((W-bw)/2-40,1160,(W+bw)/2+40,1260),fill=ORANGE); d.text(((W-bw)/2,1180),bt,font=SB,fill=DARK)
im.save('final.png')
run(['ffmpeg','-y','-loglevel','error','-loop','1','-i','final.png','-t','3.5','-r',str(FPS),'-c:v','libx264','-crf','19','-pix_fmt','yuv420p','p9.mp4']); parts.append('p9.mp4')
open('l.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i','l.txt','-c','copy','base.mp4'])
run(['ffmpeg','-y','-loglevel','error','-f','lavfi','-i','sine=f=220:d=20','-f','lavfi','-i','sine=f=277.18:d=20','-f','lavfi','-i','sine=f=329.63:d=20',
 '-filter_complex','[0][1][2]amix=inputs=3,tremolo=f=0.25:d=0.4,lowpass=f=1000,volume=0.12,afade=t=in:d=1,afade=t=out:st=16.5:d=2','-ar','48000','pad.wav'])
run(['ffmpeg','-y','-loglevel','error','-i','voz.wav','-i','pad.wav','-filter_complex','[0:a]aresample=48000,adelay=150|150,loudnorm=I=-16[v];[v][1:a]amix=inputs=2:duration=longest:normalize=0[a]','-map','[a]','-ar','48000','mix.wav'])
run(['ffmpeg','-y','-loglevel','error','-i','base.mp4','-i','mix.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart','posto-e-nada-muda-v3.mp4'])
