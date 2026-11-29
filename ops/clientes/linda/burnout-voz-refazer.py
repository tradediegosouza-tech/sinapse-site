#!/usr/bin/env python3
"""Burnout (Dra. Linda) com a voz dela + 'superego' sem hífen · 29/11/2026
Mantém as cenas do Reel entregue (3-burnout.mp4), troca a narração pela voz clonada dela
(cada frase começa no mesmo instante da frase original, então cena e fala continuam juntas)
e cobre a legenda antiga com a legenda nova (caixa creme + texto vinho, padrão da semana 2)."""
import json, subprocess, sys, re, unicodedata, difflib, math
sys.path.insert(0, '/home/claude/linda2/src')
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = '/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'
VINHO = (94, 29, 33, 255); CREME = (248, 242, 233, 255)
FINAL_CARD = 36.30   # a partir daqui é a tela final (sem legenda, igual ao original)

def norm(w):
    w = unicodedata.normalize('NFD', w.lower()); w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', w)

def align(rw, wh):
    a = [norm(w) for w in rw]; b = [norm(w[2]) for w in wh]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False); t = [None] * len(a)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): t[i1 + k] = (wh[j1 + k][0], wh[j1 + k][1])
        elif tag == 'replace':
            s, e, n = wh[j1][0], wh[j2 - 1][1], i2 - i1
            for k in range(n): t[i1 + k] = (s + (e - s) * k / n, s + (e - s) * (k + 1) / n)
    for i in range(len(t)):
        if t[i] is None:
            p = next((t[j][1] for j in range(i - 1, -1, -1) if t[j]), 0.0)
            q = next((t[j][0] for j in range(i + 1, len(t)) if t[j]), p + 0.4)
            t[i] = (p, q)
    return t

frases = json.load(open('frases.json'))
orig = json.load(open('orig_words.json')); novo = json.load(open('voz_words.json'))
rw, owner = [], []
for i, f in enumerate(frases):
    for w in f.split(): rw.append(w); owner.append(i)
to = align(rw, orig); tn = align(rw, novo)
idx = lambda i: [k for k, o in enumerate(owner) if o == i]
n = len(frases)
o_start = [to[idx(i)[0]][0] for i in range(n)]
n_start = [tn[idx(i)[0]][0] for i in range(n)]; n_end = [tn[idx(i)[-1]][1] for i in range(n)]
adur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'voz.wav'], capture_output=True, text=True).stdout)
# cada frase recortada justa (0,08 s antes/depois) e posta com a 1ª palavra no instante da original;
# se não couber até a próxima frase original, acelera só aquela frase (atempo)
offs = [o_start[i] - n_start[i] for i in range(n)]
parts = []; tempos = []
for i in range(n):
    s = max(0.0, n_start[i] - 0.08); e = min(adur, n_end[i] + 0.12)
    slot = (o_start[i + 1] - 0.10 if i < n - 1 else 41.0) - (o_start[i] - 0.08)
    dur = e - s; tempo = max(1.0, dur / slot) if slot > 0 else 1.0
    tempos.append(round(tempo, 3))
    d = max(0.0, o_start[i] - 0.08)
    chain = f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS" + (f",atempo={tempo:.4f}" if tempo > 1.0 else "") + f",adelay={int(d*1000)}|{int(d*1000)}[p{i}]"
    parts.append(chain)
print('aceleração por frase:', tempos)
fc = ';'.join(parts) + ';' + ''.join(f'[p{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0:duration=longest,apad=whole_dur=41.067[a]'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'voz.wav', '-filter_complex', fc, '-map', '[a]', '-ar', '48000', '-ac', '1', 'voz_final.wav'], check=True)
# tempos finais das palavras -> trechos de legenda (até 4 palavras, quebra em pontuação)
def tf(t, i):
    s0 = max(0.0, n_start[i] - 0.08); return max(0.0, o_start[i] - 0.08) + (t - s0) / tempos[i]
fw = [(tf(tn[k][0], owner[k]), tf(tn[k][1], owner[k]), rw[k]) for k in range(len(rw))]
cs, cur = [], []
for w in fw:
    if cur and (len(cur) >= 4 or cur[-1][2][-1] in '.,?!:'): cs.append(cur); cur = []
    cur.append(w)
cs.append(cur)
starts = [c[0][0] for c in cs]

def frame(txt, cache={}):
    if txt in cache: return cache[txt]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if txt is not None:
        x0, y0, x1, y1 = 150, 1200, 930, 1318          # cobre 100% da legenda antiga (y 1234-1282, x 290-790)
        d.rounded_rectangle((x0, y0, x1, y1), radius=24, fill=CREME)
        d.rectangle((x0 + 40, y1 - 7, x1 - 40, y1 - 3), fill=(94, 29, 33, 110))
        size = 54; f = ImageFont.truetype(FONT, size)
        while d.textlength(txt, font=f) > (x1 - x0 - 50) and size > 36: size -= 2; f = ImageFont.truetype(FONT, size)
        tw = d.textlength(txt, font=f); bb = d.textbbox((0, 0), txt, font=f)
        d.text(((W - tw) / 2, (y0 + y1) / 2 - (bb[1] + bb[3]) / 2 - 2), txt, font=f, fill=VINHO)
    cache[txt] = im.tobytes(); return cache[txt]

total = 41.067; nfr = int(round(total * FPS))
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'orig.mp4', '-i', 'voz_final.wav',
    '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-filter_complex', '[0:v][2:v]overlay=0:0:shortest=1,format=yuv420p[v]', '-map', '[v]', '-map', '1:a',
    '-c:v', 'libx264', '-profile:v', 'main', '-crf', '19', '-preset', 'medium', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000',
    '-t', f'{total:.3f}', '-movflags', '+faststart', 'burnout-voz-linda.mp4'], stdin=subprocess.PIPE)
for i in range(nfr):
    t = i / FPS
    if t >= FINAL_CARD: ff.stdin.write(frame(None)); continue
    k = max([j for j, s in enumerate(starts) if s <= t + 0.05] or [0])
    ff.stdin.write(frame(' '.join(x[2] for x in cs[k])))
ff.stdin.close(); ff.wait()
json.dump({'offs': offs, 'tempos': tempos, 'legenda': [[c[0][0], c[-1][1], ' '.join(x[2] for x in c)] for c in cs]}, open('plano.json', 'w'), ensure_ascii=False, indent=1)
print('pronto rc', ff.returncode)
