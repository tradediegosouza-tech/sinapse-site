#!/usr/bin/env python3
"""Sinapse · montador custo zero (cliente Linda Reis, plano mensal) · 29/11/2026
Uso: python3 render.py <chave do roteiro> [...]
Entradas (mesma pasta): roteiros.json (frases + cena), words.json (faster-whisper small, palavra a palavra),
<chave>.wav (voz Gemini Sulafat 48 kHz), fotos/{logo.png, foto-*.jpg, tela-final.png}, cenas em ESTOQUE (site /estoque/).
Saída: out/<chave>.mp4 1080x1920 30 fps, legenda em caixa creme + texto vinho (paleta dela), logo no topo,
foto dela no convite, tela final aprovada em 27/11, 'Conteúdo criado com IA' no rodapé.
"""
import json, subprocess, sys, os, re, unicodedata, difflib
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ESTOQUE = '/home/claude/sinapse-site/estoque'
FONT = '/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'
FONT_B = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
VINHO = (94, 29, 33, 255)
CREME = (248, 242, 233, 255)
FOTO = {'solidao': 'fotos/foto-estudio.jpg', 'familia': 'fotos/foto-lobby.jpg', 'promessas': 'fotos/foto-estudio.jpg', 'bastar': 'fotos/foto-lobby.jpg', 'saudade': 'fotos/foto-estudio.jpg', 'dizerno': 'fotos/foto-lobby.jpg', 'balanco': 'fotos/foto-estudio.jpg', 'sumir': 'fotos/foto-lobby.jpg', 'forte': 'fotos/foto-estudio.jpg'}

def norm(w):
    w = unicodedata.normalize('NFD', w.lower()); w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', w)

def align(roteiro_words, whisper):
    """devolve [(start,end,palavra_do_roteiro)] usando os tempos do whisper (palavras não casadas são interpoladas)."""
    a = [norm(w) for w in roteiro_words]; b = [norm(w[2]) for w in whisper]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    times = [None] * len(a)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1): times[i1 + k] = (whisper[j1 + k][0], whisper[j1 + k][1])
        elif tag == 'replace' and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1): times[i1 + k] = (whisper[j1 + k][0], whisper[j1 + k][1])
        elif tag == 'replace':
            s = whisper[j1][0]; e = whisper[j2 - 1][1]; n = i2 - i1
            for k in range(n): times[i1 + k] = (s + (e - s) * k / n, s + (e - s) * (k + 1) / n)
    # interpola o que sobrou
    for i, t in enumerate(times):
        if t is None:
            prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), prev + 0.4)
            times[i] = (prev, nxt)
    return [(times[i][0], times[i][1], roteiro_words[i]) for i in range(len(a))]

def chunks(ws, maxw=6):
    """trechos por oração (quebra em , . ? ! :), orações longas divididas em partes equilibradas de até maxw palavras."""
    import math
    cls, cur = [], []
    for w in ws:
        cur.append(w)
        if w[2][-1] in '.?!:,;':
            cls.append(cur); cur = []
    if cur: cls.append(cur)
    cs = []
    for c in cls:
        n = math.ceil(len(c) / maxw); size = math.ceil(len(c) / n)
        for i in range(0, len(c), size): cs.append(c[i:i + size])
    return cs

def wrap(d, text, font, maxw):
    words = text.split(); lines = []; cur = ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) > maxw and cur: lines.append(cur); cur = w
        else: cur = t
    if cur: lines.append(cur)
    return lines

def run(cmd): subprocess.run(cmd, check=True)

def dur_of(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)

def scene_clip(src, dur, out, zoom_in=True):
    """clipe do estoque (720x1280, 5 s) -> 1080x1920 com a duração pedida (câmera lenta leve; se faltar, vai e volta)."""
    d = dur_of(src)
    factor = dur / d
    if factor <= 1.0:
        vf = f'trim=0:{dur:.3f},setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos'
        inputs = ['-i', src]; fc = f'[0:v]{vf}[v]'
    elif factor <= 1.6:
        vf = f'setpts={factor:.4f}*PTS,scale=1080:1920:flags=lanczos,trim=0:{dur:.3f},setpts=PTS-STARTPTS'
        inputs = ['-i', src]; fc = f'[0:v]{vf}[v]'
    else:
        f2 = max(1.0, dur / (2 * d))
        inputs = ['-i', src, '-i', src]
        fc = (f'[0:v]setpts={f2:.4f}*PTS[a];[1:v]reverse,setpts={f2:.4f}*PTS[b];[a][b]concat=n=2:v=1:a=0,'
              f'scale=1080:1920:flags=lanczos,trim=0:{dur:.3f},setpts=PTS-STARTPTS[v]')
    run(['ffmpeg', '-y', '-loglevel', 'error'] + inputs + ['-filter_complex', fc, '-map', '[v]', '-r', str(FPS),
         '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p', '-an', out])

def photo_clip(src, dur, out):
    """foto dela em tela cheia com zoom suave (Ken Burns) sobre fundo desfocado dela mesma."""
    n = int(dur * FPS) + 1
    fc = (f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5[bg];"
          f"[0:v]scale=-2:1500:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,"
          f"zoompan=z='min(1.0+0.0007*on,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps={FPS},"
          f"trim=0:{dur:.3f},setpts=PTS-STARTPTS[v]")
    run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-i', src, '-filter_complex', fc, '-map', '[v]',
         '-t', f'{dur:.3f}', '-r', str(FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p', '-an', out])

def still_clip(src, dur, out):
    run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-i', src, '-t', f'{dur:.3f}', '-vf', 'scale=1080:1920',
         '-r', str(FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p', '-an', out])

def overlay_frame(cache, logo, chunk_text, show_logo, show_sel):
    key = (chunk_text, show_logo, show_sel)
    if key in cache: return cache[key]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if show_logo: im.alpha_composite(logo, ((W - logo.size[0]) // 2, 70))
    if chunk_text:
        size = 56; font = ImageFont.truetype(FONT, size)
        lines = wrap(d, chunk_text, font, 860)
        while len(lines) > 2 and size > 40:
            size -= 4; font = ImageFont.truetype(FONT, size); lines = wrap(d, chunk_text, font, 860)
        lh = int(size * 1.35); pad = 26
        tw = max(d.textlength(l, font=font) for l in lines)
        bw, bh = int(tw + 2 * pad + 20), int(len(lines) * lh + 2 * pad - 8)
        x0, y0 = (W - bw) // 2, 1240 - bh // 2
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=22, fill=CREME)
        d.rectangle((x0 + 30, y0 + bh - 6, x0 + bw - 30, y0 + bh - 2), fill=(94, 29, 33, 120))
        for i, l in enumerate(lines):
            lw = d.textlength(l, font=font)
            d.text(((W - lw) / 2, y0 + pad - 6 + i * lh), l, font=font, fill=VINHO)
    if show_sel:
        f = ImageFont.truetype(FONT, 22); t = 'Conteúdo criado com IA'
        d.text(((W - d.textlength(t, font=f)) / 2, 1838), t, font=f, fill=(255, 255, 255, 170))
    cache[key] = im.tobytes(); return cache[key]

def build(key):
    R = json.load(open('roteiros.json'))[key]; WD = json.load(open('words.json'))[key]
    os.makedirs('tmp', exist_ok=True); os.makedirs('out', exist_ok=True)
    adur = dur_of(f'{key}.wav')
    # palavras do roteiro por frase
    frases = R['frases']; rw = []; owner = []
    for i, (txt, cena) in enumerate(frases):
        for w in txt.split(): rw.append(w); owner.append(i)
    al = align(rw, WD)
    # tempos por frase
    seg = []
    for i in range(len(frases)):
        idx = [k for k, o in enumerate(owner) if o == i]
        seg.append([al[idx[0]][0], al[idx[-1]][1]])
    # início de cada cena = início da frase (a 1ª começa em 0); fim = início da próxima; última vai até o fim do áudio+0.6
    starts = [0.0] + [seg[i][0] for i in range(1, len(frases))]
    ends = starts[1:] + [adur + 0.6]
    # frase final (convite): divide em foto dela (até 'psicológico.') e tela final
    last = len(frases) - 1
    idx_last = [k for k, o in enumerate(owner) if o == last]
    cut = next(al[k][1] for k in idx_last if norm(al[k][2]).startswith(norm(R.get('corte', 'psicol'))))
    plan = []
    for i, (txt, cena) in enumerate(frases):
        if cena == 'FINAL':
            plan.append(('foto', FOTO[key], starts[i], cut + 0.15))
            plan.append(('final', R.get('tela_final', 'fotos/tela-final.png'), cut + 0.15, ends[i]))
        else:
            plan.append(('cena', f'{ESTOQUE}/{cena}.mp4', starts[i], ends[i]))
    parts = []
    for n, (tipo, src, s, e) in enumerate(plan):
        d = e - s; outp = f'tmp/{key}-{n:02d}.mp4'
        if tipo == 'cena': scene_clip(src, d, outp)
        elif tipo == 'foto': photo_clip(src, d, outp)
        else: still_clip(src, d, outp)
        parts.append(outp); print(f'  {n} {tipo} {os.path.basename(src)} {s:.2f}-{e:.2f} ({d:.2f}s)')
    open('tmp/list.txt', 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    base = f'tmp/{key}-base.mp4'
    run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'tmp/list.txt', '-c', 'copy', base])
    total = dur_of(base); nfr = int(round(total * FPS))
    # legenda: trechos com tempo (sem legenda na tela final; na foto a legenda continua)
    final_start = plan[-1][2]
    cs = chunks(al); cstarts = [c[0][0] for c in cs]
    logo = Image.open('fotos/logo.png').convert('RGBA'); logo = logo.resize((300, int(300 * logo.size[1] / logo.size[0])))
    cache = {}
    final_out = f'out/{key}.mp4'
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-i', base, '-i', f'{key}.wav',
                           '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-filter_complex', '[0:v][2:v]overlay=0:0:shortest=1,format=yuv420p[v];[1:a]apad[a]', '-map', '[v]', '-map', '[a]',
                           '-c:v', 'libx264', '-profile:v', 'main', '-crf', '19', '-preset', 'medium', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000',
                           '-t', f'{total:.3f}', '-movflags', '+faststart', final_out], stdin=subprocess.PIPE)
    try:
        for i in range(nfr):
            t = i / FPS
            if t >= final_start - 0.02:
                ff.stdin.write(overlay_frame(cache, logo, '', False, False)); continue
            k = max([j for j, s in enumerate(cstarts) if s <= t + 0.05] or [0])
            txt = ' '.join(x[2] for x in cs[k])
            ff.stdin.write(overlay_frame(cache, logo, txt, True, True))
    except BrokenPipeError:
        print('AVISO: ffmpeg fechou antes do fim (quadro', i, 'de', nfr, ')')
    ff.stdin.close(); ff.wait()
    print(key, 'pronto', final_out, f'{total:.2f}s', 'rc', ff.returncode)
    json.dump({'plan': plan, 'chunks': [[c[0][0], c[-1][1], ' '.join(x[2] for x in c)] for c in cs]},
              open(f'out/{key}-plano.json', 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    for k in sys.argv[1:]: build(k)
