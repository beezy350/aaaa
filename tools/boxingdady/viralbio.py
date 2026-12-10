# Viral champion-biography Reel (rebuilt): parallax stills + optional video clips per slide, hook card,
# number callouts, English subtitle band, gold progress bar, CTA, sound effects under the voice. No music.
# python3 viralbio.py <slides_dir> <lines.txt> <voice_dir (s{i}_{j}.wav)> <out.mp4> [title]
# env: VIDEO='{"slide_idx":[path,crop_cx,start_off]}' HOOK=sec HOOK_TXT='["l1","l2"]' CTA='["l1","l2"]'
#      SFXD=dir SFX='{"slide_idx":[["name",gain],...]}' CALL='[[slide_idx,"BIG","small",count01],...]'
#      LEAK='[slide_idx,...]' SUBS=english.txt SUBFS=66 SUBA=140 TEMPO=1.0
import sys, re, os, json, shutil, subprocess, tempfile, numpy as np, cv2, soundfile as sf, onnxruntime as ort
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter
SD, LF, VD, OUT = sys.argv[1:5]; TITLE = sys.argv[5] if len(sys.argv) > 5 else ''
W, H, FPS, SR = 1080, 1920, 30, 24000
E = lambda k, d: json.loads(os.environ[k]) if os.environ.get(k) else d
TEMPO = float(os.environ.get('TEMPO', '1.0')); HOOK = float(os.environ.get('HOOK', '0'))
HOOK_TXT = E('HOOK_TXT', []); CTA = E('CTA', []); SFX = {int(k): v for k, v in E('SFX', {}).items()}
CALL = E('CALL', []); LEAK = set(E('LEAK', [])); VID = {int(k): v for k, v in E('VIDEO', {}).items()}
SFXD = os.environ.get('SFXD', ''); SUBS = os.environ.get('SUBS', '')
SUBFS = int(os.environ.get('SUBFS', '66')); SUBA = int(os.environ.get('SUBA', '140'))
FP = '/home/claude/fonts/'
FB = lambda s: ImageFont.truetype(FP + 'barlow800.ttf', s); FA = lambda s: ImageFont.truetype(FP + 'anton.ttf', s)
GOLD = (255, 196, 0); BAR = 96
split = lambda line: [p for p in re.split(r'(?<=[.?!…])\s+', line.strip()) if p.strip()]
# ---------- voice timeline ----------
lines = [l.strip() for l in open(LF) if l.strip()]
subl = [l.strip() for l in open(SUBS) if l.strip()] if SUBS else []
tmp = tempfile.mkdtemp(); audio, sents, slides = [np.zeros(int(SR * HOOK))], [], []; t = HOOK
def load(p):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', p, '-af', f'atempo={TEMPO}', '-ar', str(SR), '-ac', '1', f'{tmp}/a.wav'], check=True)
    a, _ = sf.read(f'{tmp}/a.wav', dtype='float32'); nz = np.where(np.abs(a) > 0.02)[0]
    a = a[max(nz[0] - 200, 0):nz[-1] + 800] if len(nz) else a
    return a / (np.abs(a).max() + 1e-6) * 0.85
for i, line in enumerate(lines):
    s0 = 0.0 if i == 0 else t; lead = np.zeros(int(SR * 0.3)); audio.append(lead); t += len(lead) / SR
    parts = split(line); en = split(subl[i]) if subl else parts
    assert len(en) == len(parts), (i, parts, en)
    for j, p in enumerate(parts):
        a = load(f'{VD}/s{i+1}_{j+1}.wav'); d = len(a) / SR
        sents.append((t, t + d, en[j])); audio.append(a); t += d
        g = np.zeros(int(SR * (0.45 if j < len(parts) - 1 else 0.6))); audio.append(g); t += len(g) / SR
    slides.append((s0, t))
TAIL = 1.6; t += TAIL; slides[-1] = (slides[-1][0], t); D = t
voice = np.concatenate(audio + [np.zeros(int(SR * TAIL))]); sf.write(f'{tmp}/voice.wav', voice, SR)
if os.environ.get('MAXT'): D = min(D, float(os.environ['MAXT']))
# ---------- shots ----------
sess = ort.InferenceSession('/home/claude/models/midas_small.onnx')
def depth(rgb):
    x = cv2.resize(rgb, (256, 256)).astype(np.float32) / 255
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    d = sess.run(None, {'0': x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
    d = cv2.resize(d, (rgb.shape[1], rgb.shape[0])); return (d - d.min()) / (d.max() - d.min() + 1e-6)
imgs = sorted(f for f in os.listdir(SD) if f.endswith('.jpg'))
assert len(imgs) == len(slides), (len(imgs), len(slides))
MOVES = ['dolly', 'orbit', 'rise', 'dolly', 'orbit', 'dolly', 'rise', 'orbit', 'dolly', 'rise', 'dolly']
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); SHOT = {}; VFR = {}
for k, f in enumerate(imgs):
    if k in VID:
        path, cx, off = VID[k]
        pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip().split(',')
        vw, vh = int(pr[0]), int(pr[1]); fps = eval(pr[2])
        cw = min(vw, int(vh * 9 / 16)) // 2 * 2; x0 = int(min(max(cx * vw - cw / 2, 0), vw - cw))
        raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-vf', f'crop={cw}:{vh}:{x0}:0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        VFR[k] = (np.frombuffer(raw, np.uint8).reshape(-1, vh, cw, 3), fps, off)
    else:
        im = np.asarray(ImageOps.fit(Image.open(f'{SD}/{f}').convert('RGB'), (int(W * 1.12), int(H * 1.12))), np.uint8)
        SHOT[k] = (im, depth(im), MOVES[k % len(MOVES)])
def video_frame(k, tsec, L):
    fr_, fps, off = VFR[k]; n = len(fr_); av = n / fps - off
    if L > av: tsec *= max(0.6, av / L)                       # slow the clip to fill the slide
    j = int((tsec + off) * fps); per = 2 * (n - 1)
    if j >= n: j = j % per; j = j if j < n else per - j        # ping-pong, never freeze
    return cv2.resize(fr_[max(0, min(n - 1, j))], (W, H), interpolation=cv2.INTER_CUBIC)
def shot_frame(k, u):
    im, d, mv = SHOT[k]; h, w = d.shape; ox, oy = (w - W) / 2, (h - H) / 2; e = u * u * (3 - 2 * u)
    if mv == 'dolly': sx, sy, z = 0, 0, 0.09 * e
    elif mv == 'orbit': sx, sy, z = 40 * (e - .5), 0, 0.03
    else: sx, sy, z = 0, -36 * (e - .5), 0.04 * e
    dd = d[int(oy):int(oy) + H, int(ox):int(ox) + W]; zz = 1 + z * (0.35 + dd)
    mx = (xx - W / 2) / zz + W / 2 + ox - sx * dd; my = (yy - H / 2) / zz + H / 2 + oy - sy * dd
    return cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def frame_at(k, tt):
    a, b = slides[k]
    return video_frame(k, tt - a, b - a) if k in VFR else shot_frame(k, min(1, max(0, (tt - a) / (b - a))))
# ---------- look ----------
vig = np.zeros((H, W), np.float32); cv2.ellipse(vig, (W // 2, H // 2), (int(W * .75), int(H * .62)), 0, 0, 360, 1, -1)
vig = cv2.GaussianBlur(vig, (0, 0), 160)[..., None] * 0.45 + 0.55
rng = np.random.default_rng(7)
def grade(fr):
    a = fr.astype(np.float32) / 255; lum = a.mean(2, keepdims=True)
    a = np.clip((a - .5) * 1.1 + .5, 0, 1)
    a = a + (0.5 - lum) * np.array([-.02, .0, .035]) + (lum - .5) * np.array([.05, .02, -.04])
    a = lum + (a - lum) * 0.92
    a = a * vig + rng.normal(0, 0.02, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
    return np.clip(a, 0, 1)
def leak(a, u):                                                # warm light leak sweeping across
    x = (np.arange(W) / W)[None, :, None]; c = -0.3 + 1.6 * u
    g = np.exp(-((x - c) ** 2) / 0.02) * 0.35
    return np.clip(a + g * np.array([1.0, 0.55, 0.15]), 0, 1)
def ctext(d, y, s, f, fill, sw=0):
    w = d.textlength(s, font=f); d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=sw, stroke_fill=(0, 0, 0))
def shadow(im, fn):
    sh = Image.new('L', im.size, 0); fn(ImageDraw.Draw(sh)); im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
def wrap(d, txt, f, maxw):
    rows = ['']
    for w in txt.split():
        if d.textlength((rows[-1] + ' ' + w).strip(), font=f) > maxw and rows[-1]: rows.append(w)
        else: rows[-1] = (rows[-1] + ' ' + w).strip()
    return rows
def subtitle(im, tt):
    cur = next((s for s in sents if s[0] - 0.05 <= tt < s[1] + 0.25), None)
    if not cur: return im
    d = ImageDraw.Draw(im); f = FB(SUBFS); rows = wrap(d, cur[2], f, 960); lh = int(SUBFS * 1.22)
    hgt = lh * len(rows) + 30; y0 = H - BAR - 40 - hgt
    ov = Image.new('L', im.size, 0); ImageDraw.Draw(ov).rounded_rectangle([40, y0, W - 40, y0 + hgt], 22, fill=SUBA)
    im.paste((0, 0, 0), (0, 0), ov); d = ImageDraw.Draw(im)
    for r, row in enumerate(rows): ctext(d, y0 + 12 + r * lh, row, f, (255, 255, 255), 2)
    return im
CALLS = []
for c in CALL:
    k = c[0]; a = slides[k][0] + (0.35 if k else HOOK + 0.35); CALLS.append((a, a + 2.4, c[1], c[2], len(c) > 3 and c[3]))
def callout(im, tt):
    for a, b, big, small, cnt in CALLS:
        if not (a <= tt < b): continue
        u = min(1, (tt - a) / 0.6); txt = big
        if cnt:
            m = re.match(r'(\d+)(.*)', big)
            if m: txt = str(int(round(int(m.group(1)) * u))) + m.group(2)
        sc = 1 + 0.25 * max(0, 1 - (tt - a) / 0.18)
        f = FA(int(150 * sc)); fs = FB(46)
        shadow(im, lambda d: (ctext(d, 300, txt, f, 210), small and ctext(d, 300 + int(175 * sc), small.upper(), fs, 210)))
        d = ImageDraw.Draw(im); ctext(d, 300, txt, f, GOLD, 6)
        if small: ctext(d, 300 + int(175 * sc), small.upper(), fs, (255, 255, 255), 3)
    return im
# ---------- render ----------
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', f'{tmp}/v.mp4'], stdin=subprocess.PIPE)
XF = 0.3
for fi in range(int(D * FPS)):
    tt = fi / FPS; k = next((i for i, (a, b) in enumerate(slides) if a <= tt < b), len(slides) - 1)
    a, b = slides[k]; fr = frame_at(k, tt)
    if k > 0 and tt - a < XF:
        m = (tt - a) / XF; fr = (fr * m + frame_at(k - 1, a - 1 / FPS) * (1 - m)).astype(np.uint8)
    g = grade(fr)
    if k in LEAK and tt - a < 1.2: g = leak(g, (tt - a) / 1.2)
    if k > 0 and tt - a < 0.1: g = np.clip(g + 0.25 * (1 - (tt - a) / 0.1), 0, 1)     # cut flash
    im = Image.fromarray((g * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, BAR], fill=(0, 0, 0)); d.rectangle([0, H - BAR, W, H], fill=(0, 0, 0))
    d.rectangle([0, H - BAR + 6, int(W * tt / D), H - BAR + 12], fill=GOLD)              # progress bar
    if tt < HOOK and HOOK_TXT:
        al = min(1, tt / 0.25); sc = 1 + 0.2 * max(0, 1 - tt / 0.2)
        dim = Image.new('L', im.size, int(110 * al)); im.paste((0, 0, 0), (0, 0), dim); d = ImageDraw.Draw(im)
        for r, line in enumerate(HOOK_TXT):
            f = FA(int((118 if r == 0 else 128) * sc))
            while d.textlength(line, font=f) > W - 100: f = FA(f.size - 4)
            ctext(d, 700 + r * int(150 * sc), line, f, GOLD if r == len(HOOK_TXT) - 1 else (255, 255, 255), 7)
    elif TITLE and HOOK <= tt < HOOK + 2.6:
        al = min(1, (tt - HOOK) / 0.4, (HOOK + 2.6 - tt) / 0.4)
        ctext(d, 190, 'CHAMPION STORIES', FB(44), tuple(int(240 * al) for _ in range(3))); ctext(d, 245, TITLE, FA(110), tuple(int(v * al) for v in GOLD), 6)
    if CTA and tt > D - 3.2:
        al = min(1, (tt - (D - 3.2)) / 0.4)
        for r, line in enumerate(CTA):
            f = FA(104 if r == 0 else 92)
            while d.textlength(line, font=f) > W - 100: f = FA(f.size - 4)
            ctext(d, 220 + r * 125, line, f, tuple(int(v * al) for v in (GOLD if r == 0 else (255, 255, 255))), 6)
    im = callout(im, tt); im = subtitle(im, tt)
    out = np.asarray(im)
    if tt > D - 0.5: out = (out * max(0, (D - tt) / 0.5)).astype(np.uint8)
    p.stdin.write(out.tobytes())
p.stdin.close(); p.wait()
# ---------- sound effects bed ----------
ev = []
def add(name, at, gain):
    for ext in ('mp3', 'wav'):
        fp = f'{SFXD}/{name}.{ext}'
        if SFXD and os.path.exists(fp): ev.append((fp, at, gain * 0.5)); return
add('impact_boom', 0.05, 0.9); add('bell', 0.1, 0.6)
for k, (a, b) in enumerate(slides):
    if k: add('whoosh', max(0, a - 0.15), 0.45)
    for name, gn in SFX.get(k, []): add(name, a + 0.1, gn)
for a, *_ in CALLS: add('stamp', a, 0.6)
if CTA: add('impact_boom', D - 3.2, 0.7)
inputs = ['-i', f'{tmp}/voice.wav']; fl = ['[0]highpass=f=70,acompressor=threshold=0.1:ratio=2.5:attack=8:release=120:makeup=1.5[v]']; mix = '[v]'
for i, (fp, at, gn) in enumerate(ev):
    inputs += ['-i', fp]; fl.append(f'[{i+1}]volume={gn:.2f},adelay={int(at*1000)}|{int(at*1000)},apad[s{i}]'); mix += f'[s{i}]'
fl.append(f'{mix}amix=inputs={len(ev)+1}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5,alimiter=limit=0.84:level=disabled[a]')
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *inputs, '-filter_complex', ';'.join(fl), '-map', '[a]', '-ar', '48000', f'{tmp}/mix.wav'], check=True)
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{tmp}/v.mp4', '-i', f'{tmp}/mix.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                '-shortest', '-movflags', '+faststart', OUT], check=True)
shutil.rmtree(tmp); print(OUT, round(D, 1))
