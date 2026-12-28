# viralbio5 = viralbio4 + (Giyasov, Dec 27 2026; owner asked for a new, different editing style):
#   HOOK_STYLE=count: the hook counts a number up over slide 0 (COUNT='[24,"KUN","19-MART  >  12-APREL"]')
#   PHOTO='[slide,...]': memory scenes shown as an old family photo (white border, tilt, slow drift) on a dark blurred table
#   TRANS 'burn': warm film-burn light sweep into the scene
#   TYPE='{"slide":"text"}': typewriter text (a quote) typed letter by letter, gold quote marks
#   FOLLOW='[slide,"line1","line2"]': follow card slides in from the top at that scene for 3 s (owner Dec 27: subscribers)
#   PILL_DUR=7.8 (default, owner Dec 27): seconds the glove CTA stays on screen
#   PILL='[4.3,"s13"]': follow pill (bell + @boxing_dady + OBUNA BO'LING) slides in at these seconds / slide starts, 2.8 s each
#   SERIES='CHEMPION HIKOYASI #14': series tag shown after the hook (replaces the English CHAMPION STORIES title)
#   CALL items may carry a 5th value: the y position of the callout (default 300)
#   MUSICSEG='[["hitman.mp3",0,7],["cool_hard_facts.mp3",7,-1]]' MUSIC_ON=1: several music tracks by section (owner defaults Dec 27)
# viralbio4 = viralbio3 + HOOK_STYLE=cards (photo cards fly in from top/left/bottom/right/far, then push into the hero shot,
#   word-by-word title slam), new moves roll/vertigo/crane/drone, new transitions spin/push/iris.
# viralbio3 = viralbio2 + per-scene camera moves (MOVE) and per-scene transitions (TRANS), handheld drift on fight shots.
# MOVE='{"slide":"pushin|pullback|orbit|rise|tiltdown|handheld|dolly"}' TRANS='{"slide":"whip|zoom|fade|flash|glitch|cut"}'
# viralbio2 = viralbio + beast-mode edit: hook flash montage, zoom/whip transitions, impact hits
# (shake, RGB split, flash), knockdown slow-pulse, karaoke subtitles, ducked music bed.
# extra env: IMPACT='[slide,...]' KD='[slide,...]' MONTAGE='[slide,...]' MUSIC=path MUSIC_OFF=sec MUSIC_GAIN=0.3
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
TEMPO = float(os.environ.get('TEMPO', '1.0')); GAPS = E('GAPS', [0.3, 0.45, 0.6]); HOOK = float(os.environ.get('HOOK', '0'))
HOOK_TXT = E('HOOK_TXT', []); CTA = E('CTA', []); SFX = {int(k): v for k, v in E('SFX', {}).items()}
CALL = E('CALL', []); LEAK = set(E('LEAK', [])); VID = {int(k): v for k, v in E('VIDEO', {}).items()}
MOVE = {int(k): v for k, v in E('MOVE', {}).items()}; TRANS = {int(k): v for k, v in E('TRANS', {}).items()}
PHOTO = set(E('PHOTO', [])); TYPE = {int(k): v for k, v in E('TYPE', {}).items()}; FOLLOW = E('FOLLOW', []); PILL = E('PILL', []); PILL_DUR = float(os.environ.get('PILL_DUR', '7.8')); COUNT = E('COUNT', []); SERIES = os.environ.get('SERIES', '')
IMPACT = set(E('IMPACT', [])); KD = set(E('KD', [])); MONTAGE = E('MONTAGE', []); HOOK_STYLE = os.environ.get('HOOK_STYLE', 'montage')
MUSIC = os.environ.get('MUSIC', ''); MUSIC_OFF = float(os.environ.get('MUSIC_OFF', '0')); MUSIC_GAIN = float(os.environ.get('MUSIC_GAIN', '0.3'))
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
    s0 = 0.0 if i == 0 else t; lead = np.zeros(int(SR * GAPS[0])); audio.append(lead); t += len(lead) / SR
    parts = split(line); en = split(subl[i]) if subl else parts
    assert len(en) == len(parts), (i, parts, en)
    for j, p in enumerate(parts):
        a = load(f'{VD}/s{i+1}_{j+1}.wav'); d = len(a) / SR
        sents.append((t, t + d, en[j])); audio.append(a); t += d
        g = np.zeros(int(SR * (GAPS[1] if j < len(parts) - 1 else GAPS[2]))); audio.append(g); t += len(g) / SR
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
        SHOT[k] = (im, (np.full(im.shape[:2], 0.5, np.float32) if os.environ.get('FLAT') else depth(im)), MOVE.get(k, MOVES[k % len(MOVES)]))
def video_frame(k, tsec, L):
    fr_, fps, off = VFR[k]; n = len(fr_); av = n / fps - off
    if L > av: tsec *= max(0.6, av / L)                       # slow the clip to fill the slide
    j = int((tsec + off) * fps); per = 2 * (n - 1)
    if j >= n: j = j % per; j = j if j < n else per - j        # ping-pong, never freeze
    return cv2.resize(fr_[max(0, min(n - 1, j))], (W, H), interpolation=cv2.INTER_CUBIC)
def shot_frame(k, u):
    im, d, mv = SHOT[k]; h, w = d.shape; ox, oy = (w - W) / 2, (h - H) / 2; e = u * u * (3 - 2 * u)
    if mv == 'dolly': sx, sy, z = 0, 0, 0.14 * e
    elif mv == 'pushin': sx, sy, z = 0, 0, 0.20 * e
    elif mv == 'pullback': sx, sy, z = 0, 0, 0.20 * (1 - e)
    elif mv == 'orbit': sx, sy, z = 64 * (e - .5), 0, 0.05
    elif mv == 'tiltdown': sx, sy, z = 0, 70 * (e - .5), 0.07
    elif mv == 'roll':
        z = 0.08 + 0.06 * e; sx = sy = 0; ang = -3 + 6 * e
        dd = d[int(oy):int(oy) + H, int(ox):int(ox) + W]; zz = 1 + z * (0.35 + dd)
        mx = (xx - W / 2) / zz + W / 2 + ox; my = (yy - H / 2) / zz + H / 2 + oy
        fr = cv2.remap(im, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        R = cv2.getRotationMatrix2D((W / 2, H / 2), ang, 1.07); return cv2.warpAffine(fr, R, (W, H), borderMode=cv2.BORDER_REFLECT)
    elif mv == 'vertigo':
        dd = d[int(oy):int(oy) + H, int(ox):int(ox) + W]; zz = 1.06 + 0.22 * e * (0.5 - dd) + 0.04
        mx = (xx - W / 2) / zz + W / 2 + ox; my = (yy - H / 2) / zz + H / 2 + oy
        return cv2.remap(im, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    elif mv == 'crane': sx, sy, z = 0, 150 * (1 - e) - 40, 0.18 * (1 - e) + 0.04
    elif mv == 'drone':
        sx, sy, z = 90 * (e - .5), 30 * (e - .5), 0.06 + 0.05 * e
    elif mv == 'handheld':
        tt_ = u * 6; sx = 14 * np.sin(tt_ * 2.1) + 7 * np.sin(tt_ * 5.3); sy = 10 * np.sin(tt_ * 1.7 + 1) + 5 * np.sin(tt_ * 4.1); z = 0.06 + 0.06 * e
    else: sx, sy, z = 0, -56 * (e - .5), 0.06 * e
    dd = d[int(oy):int(oy) + H, int(ox):int(ox) + W]; zz = 1 + z * (0.35 + dd)
    mx = (xx - W / 2) / zz + W / 2 + ox - sx * dd; my = (yy - H / 2) / zz + H / 2 + oy - sy * dd
    return cv2.remap(im, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
PBG = {}
def photo_frame(k, u):
    if k not in PBG:
        im = SHOT[k][0]; h, w = im.shape[:2]; ox, oy = (w - W) // 2, (h - H) // 2; full = im[oy:oy + H, ox:ox + W]
        bg = cv2.GaussianBlur(full, (0, 0), 30); bg = (bg * 0.35).astype(np.uint8)
        pw = int(W * 0.78); ph = int(pw * 1.18); x0 = (W - pw) // 2; y0 = (H - ph) // 2
        crop = cv2.resize(full[int(H * 0.08):int(H * 0.08) + int(W * 1.18), :], (pw, ph), interpolation=cv2.INTER_AREA)
        crop = (crop.astype(np.float32) * np.array([1.04, 1.0, 0.9]) * 0.95 + 10).clip(0, 255).astype(np.uint8)   # aged warm print
        card = cv2.copyMakeBorder(crop, 26, 120, 26, 26, cv2.BORDER_CONSTANT, value=(238, 232, 218))                  # instant-photo border
        PBG[k] = (bg, card)
    bg, card = PBG[k]; e = u * u * (3 - 2 * u)
    ang = (-4 if k % 2 else 3.5) + (2.5 if k % 2 else -2) * e
    return paste_card(bg.copy(), card, W / 2 + 18 * (e - .5), H / 2 - 40 - 30 * e, ang, 0.98 + 0.06 * e)
def frame_at(k, tt):
    a, b = slides[k]
    if k in VFR: return video_frame(k, tt - a, b - a)
    u = min(1, max(0, (tt - a) / (b - a)))
    return photo_frame(k, u) if k in PHOTO else shot_frame(k, u)
# ---------- look ----------
vig = np.zeros((H, W), np.float32); cv2.ellipse(vig, (W // 2, H // 2), (int(W * .75), int(H * .62)), 0, 0, 360, 1, -1)
vig = cv2.GaussianBlur(vig, (0, 0), 160)[..., None] * 0.45 + 0.55
rng = np.random.default_rng(7)
LOOK = os.environ.get('LOOK', 'dark'); SOUND = os.environ.get('SOUND', 'scene')  # scene (default, owner Dec 19: voice + copyright-free ElevenLabs scene effects, no music) | voice | fx
if LOOK in ('bright', 'film', 'vivid'):
    vig = np.zeros((H, W), np.float32); cv2.ellipse(vig, (W // 2, H // 2), (int(W * .85), int(H * .7)), 0, 0, 360, 1, -1)
    vig = cv2.GaussianBlur(vig, (0, 0), 200)[..., None] * 0.18 + 0.82
LIGHTS = set(E('LIGHTS', []))
def grade(fr):
    if LOOK == 'vivid':                                         # v5 (owner Dec 27: brighter, modern live colour light)
        a = fr.astype(np.float32) / 255
        a = a ** 0.78                                           # lift shadows and mids
        lum = a.mean(2, keepdims=True)
        a = lum + (a - lum) * 1.2                               # richer colour
        a = np.clip((a - .5) * 1.08 + .5, 0, 1)
        lum = a.mean(2, keepdims=True)
        a = a + (0.5 - lum) * np.array([-.03, .015, .055]) + (lum - .5) * np.array([.07, .035, -.03])   # teal shadows, warm highlights
        small = cv2.resize(np.clip(a - 0.62, 0, 1), (W // 4, H // 4)); glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), 9), (W, H))
        a = a + glow * np.array([1.0, 0.82, 0.6]) * 0.9        # soft bloom around lights
        a = a * vig + rng.normal(0, 0.01, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
        return np.clip(a, 0, 1)
    if LOOK in ('cold', 'film', 'mono'):                       # Dec 24: extra free looks so Reels don't all look the same
        a = fr.astype(np.float32) / 255; lum = a.mean(2, keepdims=True)
        if LOOK == 'cold':                                      # steel blue shadows, punchy contrast, cool highlights
            a = a ** 0.9; a = np.clip((a - .5) * 1.18 + .5, 0, 1)
            a = a + (0.5 - lum) * np.array([-.05, .01, .07]) + (lum - .5) * np.array([.02, .03, .05])
            a = lum + (a - lum) * 0.85
        elif LOOK == 'film':                                    # faded warm film, lifted blacks, soft teal shadows
            a = 0.06 + a * 0.9; a = a ** 0.95
            a = a + (0.5 - lum) * np.array([-.03, .02, .04]) + (lum - .5) * np.array([.07, .03, -.05])
            a = lum + (a - lum) * 0.8
        else:                                                   # mono: high-contrast black and white
            m = np.clip((lum - .5) * 1.35 + .52, 0, 1); a = np.repeat(m, 3, 2) * np.array([1.0, .98, .94])
        a = a * vig + rng.normal(0, 0.016, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
        return np.clip(a, 0, 1)
    if LOOK == 'bright':
        a = fr.astype(np.float32) / 255
        a = a ** 0.82                                            # lift shadows and mids
        lum = a.mean(2, keepdims=True)
        glow = cv2.GaussianBlur(np.clip(a - 0.6, 0, 1), (0, 0), 25) * 0.9   # soft bloom from highlights
        a = a + glow * np.array([1.0, 0.85, 0.65])
        a = a + (lum - .5) * np.array([.03, .015, -.02])         # gentle warm highlights
        a = lum + (a - lum) * 1.05
        a = a * vig + rng.normal(0, 0.012, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
        return np.clip(a, 0, 1)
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
    words = cur[2].split(); cs = np.cumsum([len(w) + 1 for w in words]); pr = (tt - cur[0]) / max(0.2, cur[1] - cur[0])
    wi = int(np.searchsorted(cs, pr * cs[-1], side='right')); n = 0
    for r, row in enumerate(rows):
        x = (W - d.textlength(row, font=f)) / 2; y = y0 + 12 + r * lh
        for w in row.split():
            col = GOLD if n == wi else (255, 255, 255)
            d.text((x, y), w, font=f, fill=col, stroke_width=2, stroke_fill=(0, 0, 0)); x += d.textlength(w + ' ', font=f); n += 1
    return im
CALLS = []
for c in CALL:
    k = c[0]; a = slides[k][0] + (0.35 if k else HOOK + 0.35); CALLS.append((a, a + 2.4, c[1], c[2], len(c) > 3 and c[3], c[4] if len(c) > 4 else 300))
def callout(im, tt):
    for a, b, big, small, cnt, cy in CALLS:
        if not (a <= tt < b): continue
        u = min(1, (tt - a) / 0.6); txt = big
        if cnt:
            m = re.match(r'(\d+)(.*)', big)
            if m: txt = str(int(round(int(m.group(1)) * u))) + m.group(2)
        sc = 1 + 0.25 * max(0, 1 - (tt - a) / 0.18)
        f = FA(int(150 * sc)); fs = FB(46)
        while ImageDraw.Draw(im).textlength(txt, font=f) > W - 80: f = FA(f.size - 6)   # v5: long callouts never clip
        shadow(im, lambda d: (ctext(d, cy, txt, f, 210), small and ctext(d, cy + int(175 * sc), small.upper(), fs, 210)))
        d = ImageDraw.Draw(im); ctext(d, cy, txt, f, GOLD, 6)
        if small: ctext(d, cy + int(175 * sc), small.upper(), fs, (255, 255, 255), 3)
    return im
# ---------- beast-mode fx ----------
def zoom(fr, s, cx=W / 2, cy=H / 2):
    M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]]); return cv2.warpAffine(fr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
def zoom_blur(fr, s):
    acc = fr.astype(np.float32)
    for i in range(1, 6): acc += zoom(fr, 1 + s * i / 5)
    return (acc / 6).astype(np.uint8)
def whip(fr, dx, bl):
    fr = np.roll(fr, int(dx), axis=1); bl = int(bl)
    return cv2.blur(fr, (bl, 1)) if bl > 2 else fr
def rgb_split(fr, px):
    px = int(px)
    if px < 1: return fr
    o = fr.copy(); o[..., 0] = np.roll(fr[..., 0], px, 1); o[..., 2] = np.roll(fr[..., 2], -px, 1); return o
HITS = [slides[k][0] + 0.1 for k in sorted(IMPACT)]
srng = np.random.default_rng(3)
def fx(fr, k, tt):
    a, b = slides[k]
    # outgoing: blur ramps up during the last 0.14 s
    tin = TRANS.get(k, 'zoom' if k % 2 == 0 else 'whip'); tout = TRANS.get(k + 1, 'zoom' if (k + 1) % 2 == 0 else 'whip')
    if k < len(slides) - 1 and b - tt < 0.14:
        u = 1 - (b - tt) / 0.14
        if tout == 'zoom': fr = zoom_blur(fr, 0.12 * u)
        elif tout == 'whip': fr = whip(fr, -260 * u * u, 90 * u)
        elif tout == 'glitch': fr = rgb_split(np.roll(fr, int(40 * u * np.sin(tt * 90)), 1), 24 * u)
        elif tout == 'spin':
            R = cv2.getRotationMatrix2D((W / 2, H / 2), 18 * u * u, 1 + 0.2 * u); fr = zoom_blur(cv2.warpAffine(fr, R, (W, H), borderMode=cv2.BORDER_REFLECT), 0.1 * u)
        elif tout == 'push':
            sh = int(H * 0.3 * u * u); fr = np.roll(fr, -sh, 0); fr = cv2.blur(fr, (1, max(1, int(60 * u))))
    if k < len(slides) - 1 and tout == 'fade' and b - tt < 0.35:
        fr = (fr * ((b - tt) / 0.35)).astype(np.uint8)
    if k > 0 and tin == 'fade' and tt - a < 0.45:
        fr = (fr * ((tt - a) / 0.45)).astype(np.uint8)
    if k > 0 and tt - a < 0.2:
        u = 1 - (tt - a) / 0.2
        if tin == 'zoom': fr = zoom_blur(zoom(fr, 1 + 0.1 * u), 0.12 * u)
        elif tin == 'whip': fr = whip(fr, 260 * u * u, 90 * u)
        elif tin == 'glitch': fr = rgb_split(np.roll(fr, int(-40 * u * np.cos(tt * 80)), 1), 24 * u)
        elif tin == 'flash': fr = zoom(fr, 1 + 0.06 * u)
        elif tin == 'spin':
            R = cv2.getRotationMatrix2D((W / 2, H / 2), -18 * u * u, 1 + 0.25 * u); fr = zoom_blur(cv2.warpAffine(fr, R, (W, H), borderMode=cv2.BORDER_REFLECT), 0.1 * u)
        elif tin == 'push':
            sh = int(H * 0.35 * u * u); fr = np.roll(fr, sh, 0); fr[:sh] = 0; fr = cv2.blur(fr, (1, max(1, int(60 * u))))
    if k > 0 and tin == 'iris' and tt - a < 0.45:
        r = (tt - a) / 0.45; m = np.zeros((H, W), np.uint8); cv2.circle(m, (W // 2, H // 2 - 100), int(1250 * r * r) + 1, 255, -1)
        m = cv2.GaussianBlur(m, (0, 0), 25)[..., None] / 255.0; fr = (fr * m).astype(np.uint8)
    # knockdown: desaturate + heartbeat zoom pulse
    if k in KD:
        ph = ((tt - a) * 1.1) % 1; pulse = np.exp(-ph * 9) * 0.035
        g = fr.mean(2, keepdims=True); fr = (fr * 0.35 + g * 0.65).astype(np.uint8); fr = zoom(fr, 1 + pulse)
        fr = rgb_split(fr, 10 * pulse / 0.035)
    # impact: shake + punch zoom + rgb split
    for h in HITS:
        if h <= tt < h + 0.45:
            u = 1 - (tt - h) / 0.45; amp = 26 * u * u
            fr = zoom(fr, 1 + 0.09 * u * u); fr = np.roll(fr, (int(srng.normal(0, amp)), int(srng.normal(0, amp))), (0, 1))
            fr = rgb_split(fr, 14 * u)
    return fr
CARD = {}
def card_img(k):
    if k not in CARD:
        im = shot_frame(k, 0.5) if k not in VFR else frame_at(k, slides[k][0] + 0.5)
        cw, ch = int(W * 0.74), int(H * 0.74); c = cv2.resize(im, (cw, ch), interpolation=cv2.INTER_AREA)
        c = cv2.copyMakeBorder(c, 18, 18, 18, 18, cv2.BORDER_CONSTANT, value=(245, 240, 228)); CARD[k] = c
    return CARD[k]
ENTR = [(0, -1.3, -9), (-1.4, 0, 7), (0, 1.3, -5), (1.4, 0, 8), ('far', 0, -3), (0, -1.3, 4)]
def paste_card(bg, c, cx, cy, ang, sc, shade=1.0):
    h, w = c.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, sc); M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    warped = cv2.warpAffine(c, M, (W, H)); mask = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (W, H))
    sm = cv2.warpAffine(np.full((h, w), 120, np.uint8), M + np.float32([[0, 0, 22], [0, 0, 30]]), (W, H)); sm = cv2.GaussianBlur(sm, (0, 0), 18)[..., None] / 255.0
    bg = (bg * (1 - sm)).astype(np.uint8); m = mask[..., None] / 255.0
    return (bg * (1 - m) + warped * shade * m).astype(np.uint8)
def cards_frame(tt):
    n = len(MONTAGE); push = 0.75; seg = (HOOK - push) / n
    bg = np.zeros((H, W, 3), np.uint8); bg[:] = (14, 12, 10)
    last = min(n - 1, int(tt / seg)) if tt < HOOK - push else n - 1
    for i in range(last + 1):
        k = MONTAGE[i]; c = card_img(k); u = min(1, (tt - i * seg) / (seg * 0.7)) if tt < HOOK - push or i < n - 1 else 1
        eu = 1 - (1 - u) ** 3; ex, ey, ang = ENTR[i % len(ENTR)]
        rest = ((i % 3) - 1) * 28, ((i % 2) * 2 - 1) * 18, ang * 0.5
        if ex == 'far': cx, cy, sc = W / 2 + rest[0], H / 2 + rest[1], 2.4 - 1.4 * eu
        else: cx = W / 2 + rest[0] + ex * W * (1 - eu); cy = H / 2 + rest[1] + ey * H * (1 - eu); sc = 1.0
        rot = rest[2] + ang * (1 - eu) * 2
        shade = 0.55 if i < last else 1.0
        if tt >= HOOK - push and i == n - 1:
            v = (tt - (HOOK - push)) / push; v = v * v * (3 - 2 * v)
            sc = 1 + (1 / 0.74 * 1.06 - 1) * v; rot = rot * (1 - v); cx = cx + (W / 2 - cx) * v; cy = cy + (H / 2 - cy) * v
        bg = paste_card(bg, c, cx, cy, rot, sc, shade)
        if u < 0.12 and i > 0: bg = np.roll(bg, (int(10 * (1 - u / .12)), 0), (0, 1))
    return bg, (tt % seg) / seg
VS = E('VS', [])
def versus_frame(tt):
    a, b = VS; L = shot_frame(a, 0.5); R = shot_frame(b, 0.5)
    hit = 0.75; u = min(1, tt / hit); e = 1 - (1 - u) ** 3
    sl = int(W * 0.12)                                   # slant of the split
    xs = np.arange(W)[None, :]; ys = np.arange(H)[:, None]
    split = W / 2 + sl * (0.5 - ys / H)
    off = (1 - e) * W * 0.6
    Ls = np.roll(L, int(-off), 1); Rs = np.roll(R, int(off), 1)
    if tt > hit:
        v = min(1, (tt - hit) / (HOOK - hit)); z = 1 + 0.06 * v
        Ls = zoom(Ls, z, W * 0.3, H / 2); Rs = zoom(Rs, z, W * 0.7, H / 2)
    left = (xs < split - off)[..., None]; right = (xs > split + off)[..., None]
    fr = np.where(left, Ls, np.where(right, Rs, 0))
    fr = fr.astype(np.uint8)
    line = (np.abs(xs - split) < 5)
    if tt >= hit * 0.9: fr[line] = (255, 196, 0)
    if hit <= tt < hit + 0.18:
        q = 1 - (tt - hit) / 0.18; fr = np.roll(fr, (int(srng.normal(0, 18 * q)), int(srng.normal(0, 18 * q))), (0, 1)); fr = rgb_split(fr, 16 * q)
    return fr, (1.0 if tt < hit else (tt - hit) / 0.12)
def montage_frame(tt):
    if HOOK_STYLE == 'count': return (frame_at(0, tt) * (0.55 + 0.45 * min(1, tt / HOOK) ** 2)).astype(np.uint8), 1.0
    if HOOK_STYLE == 'versus': return versus_frame(tt)
    if HOOK_STYLE == 'cards': return cards_frame(tt)
    seg = HOOK / len(MONTAGE); i = min(len(MONTAGE) - 1, int(tt / seg)); u = (tt - i * seg) / seg; k = MONTAGE[i]
    fr = frame_at(k, slides[k][0] + 0.5) if k in VFR else shot_frame(k, 0.5)
    fr = zoom(fr, 1.22 - 0.14 * u)
    if u < 0.25: fr = zoom_blur(fr, 0.1 * (1 - u / 0.25))
    return fr, u
GLOVE = {}
def glove_sprite():
    """Red boxing glove (side view, punching left) with a long black cuff carrying the follow text (owner Dec 27)."""
    if 'g' in GLOVE: return GLOVE['g']
    S = 3; f1 = FB(38 * S); f2 = FB(30 * S); t1 = "OBUNA BO'LING"; t2 = "@boxing_dady"
    tmpd = ImageDraw.Draw(Image.new('L', (1, 1))); tw = max(tmpd.textlength(t1, font=f1), tmpd.textlength(t2, font=f2))
    fw, h = 200 * S, 160 * S; cuffw = int(tw + 60 * S); w = fw + cuffw
    g = Image.new('RGBA', (w + 30 * S, h + 30 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    OUT = (25, 8, 8, 255); RED = (205, 28, 38, 255); DRK = (140, 14, 22, 255)
    ox, oy = 12 * S, 12 * S; ccy = oy + h // 2 + 10 * S
    # cuff: black band with gold edge, starts under the back of the fist
    d.rounded_rectangle([ox + fw - 60 * S, ccy - 50 * S, ox + w, ccy + 50 * S], 16 * S, fill=(16, 16, 18, 255), outline=(255, 196, 0, 255), width=4 * S)
    # wrist part of the glove (red, joins fist and cuff)
    d.rounded_rectangle([ox + fw - 95 * S, ccy - 56 * S, ox + fw - 20 * S, ccy + 56 * S], 22 * S, fill=RED, outline=OUT, width=5 * S)
    for k in range(4):                                          # white laces criss-cross on the wrist
        y = ccy - 38 * S + k * 24 * S; d.line([ox + fw - 80 * S, y, ox + fw - 36 * S, y + 14 * S], fill=(245, 245, 245, 255), width=4 * S)
    # main fist: egg shape, fuller at the knuckles (left)
    d.ellipse([ox, oy + 18 * S, ox + fw - 40 * S, oy + h], fill=RED, outline=OUT, width=5 * S)
    d.chord([ox + 10 * S, oy + 70 * S, ox + fw - 60 * S, oy + h - 6 * S], 20, 160, fill=DRK)          # shadow underneath
    d.arc([ox, oy + 18 * S, ox + fw - 40 * S, oy + h], 20, 160, fill=OUT, width=5 * S)
    d.arc([ox + 26 * S, oy + 40 * S, ox + 96 * S, oy + h - 20 * S], 110, 250, fill=DRK, width=6 * S)   # finger roll crease
    # thumb lying along the top
    d.ellipse([ox + 60 * S, oy, ox + fw - 50 * S, oy + 62 * S], fill=RED, outline=OUT, width=5 * S)
    d.arc([ox + 60 * S, oy, ox + fw - 50 * S, oy + 62 * S], 20, 160, fill=DRK, width=5 * S)
    # glossy highlight
    hl = Image.new('L', g.size, 0); ImageDraw.Draw(hl).ellipse([ox + 30 * S, oy + 42 * S, ox + 110 * S, oy + 78 * S], fill=120)
    g.paste((255, 255, 255), (0, 0), hl.filter(ImageFilter.GaussianBlur(8 * S))); d = ImageDraw.Draw(g)
    cx0 = ox + fw - 10 * S
    d.text((cx0 + 18 * S, ccy - 42 * S), t1, font=f1, fill=(255, 196, 0, 255)); d.text((cx0 + 18 * S, ccy + 6 * S), t2, font=f2, fill=(255, 255, 255, 255))
    g = g.resize((g.width // S, g.height // S), Image.LANCZOS); GLOVE['g'] = g; return g
def glove_cta(u):
    """u = seconds since start: punch in from the right (overshoot), small shake, hold for PILL_DUR (owner Dec 27:
    default ~8 s on screen, 5 s longer than before), a light re-punch every 2.5 s to keep attention, then slide out."""
    g = glove_sprite(); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    rest = W - 30 - g.width; y = 210; out_at = PILL_DUR - 0.35
    if u < 0.22: e = u / 0.22; x = W + (rest - 40 - W) * (e * e)                       # fast punch, overshoots 40 px
    elif u < 0.4: e = (u - 0.22) / 0.18; x = rest - 40 + 40 * (e * (2 - e))
    elif u < out_at:
        x = rest; ph = (u - 0.4) % 2.5
        if u > 2.0 and ph < 0.25: x = rest - 28 * np.sin(np.pi * ph / 0.25)            # small re-punch jab
    else: e = min(1, (u - out_at) / 0.35); x = rest + (W - rest) * e * e
    if 0.22 <= u < 0.5: y += int(6 * np.sin((u - 0.22) * 60) * (1 - (u - 0.22) / 0.28))  # impact shake
    lay.paste(g, (int(x), y), g); return lay
# ---------- render ----------
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', f'{tmp}/v.mp4'], stdin=subprocess.PIPE)
XF = 0.3
for fi in range(int(D * FPS)):
    tt = fi / FPS; k = next((i for i, (a, b) in enumerate(slides) if a <= tt < b), len(slides) - 1)
    a, b = slides[k]; mu = None
    if MONTAGE and tt < HOOK: fr, mu = montage_frame(tt)
    else: fr = fx(frame_at(k, tt), k, tt)
    g = grade(fr)
    if mu is not None and mu < 0.12 and HOOK_STYLE == 'montage': g = np.clip(g + 0.45 * (1 - mu / 0.12), 0, 1)
    if any(h <= tt < h + 0.12 for h in HITS): g = np.clip(g + 0.4 * (1 - min(tt - h for h in HITS if h <= tt) / 0.12), 0, 1)
    if k in LEAK and tt - a < 1.2: g = leak(g, (tt - a) / 1.2)
    if k in LIGHTS:                                             # slow coloured stage beams from the top corners
        ph = tt * 0.35
        xs_ = (np.arange(W) / W)[None, :]; ys_ = (np.arange(H) / H)[:, None]
        b1 = np.exp(-((xs_ - (0.15 + 0.25 * np.sin(ph)) - ys_ * 0.45) ** 2) / 0.012) * np.clip(1.1 - ys_ * 1.3, 0, 1)
        b2 = np.exp(-((xs_ - (0.85 - 0.25 * np.sin(ph + 1.3)) + ys_ * 0.45) ** 2) / 0.012) * np.clip(1.1 - ys_ * 1.3, 0, 1)
        g = np.clip(g + b1[..., None] * np.array([0.55, 0.12, 0.45]) * 0.22 + b2[..., None] * np.array([0.1, 0.45, 0.6]) * 0.22, 0, 1)
    if k > 0 and TRANS.get(k) == 'burn' and tt - a < 0.55:
        u = (tt - a) / 0.55; yy_ = (np.arange(H) / H)[:, None, None]; xx_ = (np.arange(W) / W)[None, :, None]
        blob = np.exp(-(((xx_ - (1.1 - 1.3 * u)) ** 2) / 0.05 + ((yy_ - 0.35) ** 2) / 0.25)) * (1 - u) * 1.4
        g = np.clip(g * (0.35 + 0.65 * u) + blob * np.array([1.0, 0.45, 0.12]), 0, 1)
    if k < len(slides) - 1 and TRANS.get(k + 1) == 'burn' and b - tt < 0.25:
        u = 1 - (b - tt) / 0.25; g = np.clip(g + u * 0.55 * np.array([1.0, 0.5, 0.15]), 0, 1)
    tin = TRANS.get(k, '')
    if k > 0 and tin == 'flash' and tt - a < 0.3: g = np.clip(g + 0.85 * (1 - (tt - a) / 0.3), 0, 1)
    elif k > 0 and tin not in ('fade', 'cut', 'iris', 'burn') and tt - a < 0.1: g = np.clip(g + 0.25 * (1 - (tt - a) / 0.1), 0, 1)     # cut flash
    im = Image.fromarray((g * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, BAR], fill=(0, 0, 0)); d.rectangle([0, H - BAR, W, H], fill=(0, 0, 0))
    d.rectangle([0, H - BAR + 6, int(W * tt / D), H - BAR + 12], fill=GOLD)              # progress bar
    if tt < HOOK and HOOK_TXT:
        al = min(1, tt / 0.25); sc = 1 + 0.2 * max(0, 1 - tt / 0.2)
        if HOOK_STYLE == 'count' and COUNT:
            n_, word_, small_ = (COUNT + ['', ''])[:3]; u = min(1, max(0, (tt - 0.2) / (HOOK * 0.75))); u = 1 - (1 - u) ** 2
            num = str(max(1, int(round(n_ * u)))); f = FA(300); fw = FA(110)
            shadow(im, lambda dd: ctext(dd, 560, num, f, 220)); d = ImageDraw.Draw(im)
            ctext(d, 560, num, f, GOLD, 8); ctext(d, 900, word_, fw, (255, 255, 255), 6)
            if small_: ctext(d, 1035, small_, FB(48), (230, 230, 230), 3)
            for r, line in enumerate(HOOK_TXT):
                ff = FA(84)
                while d.textlength(line, font=ff) > W - 100: ff = FA(ff.size - 4)
                if tt > 0.6 + r * 0.5: ctext(d, 1180 + r * 105, line, ff, GOLD if r == len(HOOK_TXT) - 1 else (255, 255, 255), 6)
        elif HOOK_STYLE in ('cards', 'versus'):
            words = [(r, w) for r, line in enumerate(HOOK_TXT) for w in line.split()]; t0 = 0.25
            for r, line in enumerate(HOOK_TXT):
                f = FA(118 if r == 0 else 138)
                while d.textlength(line, font=f) > W - 100: f = FA(f.size - 4)
                x = (W - d.textlength(line, font=f)) / 2; y = 1450 + r * 165
                for w in line.split():
                    idx = words.index((r, w)); ts = t0 + idx * 0.16; wl = d.textlength(w + ' ', font=f)
                    if tt >= ts:
                        q = min(1, (tt - ts) / 0.12); fs = FA(int(f.size * (1.9 - 0.9 * q)))
                        col = GOLD if r == len(HOOK_TXT) - 1 else (255, 255, 255)
                        d.text((x + d.textlength(w, font=f) / 2, y), w, font=fs, fill=col, anchor='ms', stroke_width=8, stroke_fill=(0, 0, 0))
                    x += wl
            HOOK_TXT_DONE = True
        else:
          dim = Image.new('L', im.size, int(110 * al)); im.paste((0, 0, 0), (0, 0), dim); d = ImageDraw.Draw(im)
          for r, line in enumerate(HOOK_TXT):
              f = FA(int((118 if r == 0 else 128) * sc))
              while d.textlength(line, font=f) > W - 100: f = FA(f.size - 4)
              ctext(d, 700 + r * int(150 * sc), line, f, GOLD if r == len(HOOK_TXT) - 1 else (255, 255, 255), 7)
    elif SERIES and HOOK <= tt < HOOK + 2.8:
        al = min(1, (tt - HOOK) / 0.4, (HOOK + 2.8 - tt) / 0.4); f = FB(40); tw = d.textlength(SERIES, font=f)
        ov = Image.new('L', im.size, 0); ImageDraw.Draw(ov).rounded_rectangle([60, BAR + 40, 60 + tw + 44, BAR + 108], 12, fill=int(255 * al))
        im.paste(GOLD, (0, 0), ov); d = ImageDraw.Draw(im); d.text((82, BAR + 50), SERIES, font=f, fill=(15, 15, 15))
    elif TITLE and HOOK <= tt < HOOK + 2.6:
        al = min(1, (tt - HOOK) / 0.4, (HOOK + 2.6 - tt) / 0.4)
        ctext(d, 190, 'CHAMPION STORIES', FB(44), tuple(int(240 * al) for _ in range(3))); ctext(d, 245, TITLE, FA(110), tuple(int(v * al) for v in GOLD), 6)
    if CTA and tt > D - 3.2:
        al = min(1, (tt - (D - 3.2)) / 0.4)
        for r, line in enumerate(CTA):
            f = FA(104 if r == 0 else 92)
            while d.textlength(line, font=f) > W - 100: f = FA(f.size - 4)
            ctext(d, 220 + r * 125, line, f, tuple(int(v * al) for v in (GOLD if r == 0 else (255, 255, 255))), 6)
    if k in TYPE and tt - a > 0.3:
        txt = TYPE[k]; nch = int((tt - a - 0.3) * 22); shown = txt[:nch]
        f = FB(64); rows = wrap(d, txt, f, W - 160); full_rows = rows; out_rows = []; left = len(shown)
        for row in full_rows:
            take = row[:max(0, left)]; out_rows.append(take); left -= len(row) + 1
        y = 520
        shadow(im, lambda dd: [dd.text((80, y + i * 84), r_, font=f, fill=200) for i, r_ in enumerate(out_rows)]); d = ImageDraw.Draw(im)
        d.text((60, y - 120), '\u201c', font=FA(200), fill=GOLD)
        for i, r_ in enumerate(out_rows):
            d.text((80, y + i * 84), r_, font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
        if nch < len(txt) and int(tt * 3) % 2 == 0 and out_rows:
            i = max(j for j, r_ in enumerate(out_rows) if r_ or j == 0); x = 80 + d.textlength(out_rows[i], font=f)
            d.rectangle([x + 6, y + i * 84 + 8, x + 12, y + i * 84 + 66], fill=GOLD)
    if FOLLOW and FOLLOW[0] < len(slides):
        fa = slides[FOLLOW[0]][0] + 0.4
        if fa <= tt < fa + 3.2:
            q = min(1, (tt - fa) / 0.35, (fa + 3.2 - tt) / 0.35); q = q * q * (3 - 2 * q)
            y = int(BAR + 30 - 260 * (1 - q)); ov = Image.new('L', im.size, 0)
            ImageDraw.Draw(ov).rounded_rectangle([50, y, W - 50, y + 190], 26, fill=225); im.paste((12, 12, 14), (0, 0), ov); d = ImageDraw.Draw(im)
            d.rounded_rectangle([50, y, W - 50, y + 190], 26, outline=GOLD, width=5)
            ff = FA(70)
            while d.textlength(FOLLOW[1], font=ff) > W - 160: ff = FA(ff.size - 4)
            ctext(d, y + 18, FOLLOW[1], ff, (255, 255, 255), 0); ctext(d, y + 112, FOLLOW[2], FB(54), GOLD, 0)
    for pv in PILL:
        pa = (slides[int(pv[1:].split('+')[0])][0] + (float(pv.split('+')[1]) if '+' in pv else 0.6)) if isinstance(pv, str) else float(pv)
        if pa <= tt < pa + PILL_DUR:
            im.paste(glove_cta(tt - pa), (0, 0), glove_cta(tt - pa)); d = ImageDraw.Draw(im)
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
if SOUND == 'scene':
    for k, (a, b) in enumerate(slides):
        for name, gn in SFX.get(k, []): add(name, a + 0.05, gn)
    if HOOK_STYLE == 'versus': add('glove_hits', 0.6, 0.5)
elif True:
  add('impact_boom', 0.05, 0.9); add('bell', 0.1, 0.6)
  for k, (a, b) in enumerate(slides):
    if k and TRANS.get(k, 'whip') not in ('fade', 'cut', 'iris'): add('whoosh', max(0, a - 0.15), 0.45)
    for name, gn in SFX.get(k, []): add(name, a + 0.1, gn)
  for a, *_ in CALLS: add('stamp', a, 0.6)
  for h in HITS: add('impact_boom', h, 0.55)
if MONTAGE and SOUND != 'scene':
    if HOOK_STYLE == 'versus':
        add('whoosh', 0.05, 0.4); add('whoosh', 0.3, 0.35); add('impact_boom', 0.72, 0.7); add('punch', 0.74, 0.5)
    elif HOOK_STYLE == 'cards':
        sg = (HOOK - 0.75) / len(MONTAGE)
        for i in range(len(MONTAGE)): add('whoosh', i * sg, 0.3); add('punch', i * sg + sg * 0.6, 0.22)
        add('impact_boom', HOOK - 0.1, 0.5)
    else:
      for i in range(1, len(MONTAGE)): add('whoosh', i * HOOK / len(MONTAGE) - 0.08, 0.35)
if CTA and SOUND != 'scene': add('impact_boom', D - 3.2, 0.7)
if SOUND == 'voice': ev = []  # voiceover only
if os.environ.get('MUSIC_ON') != '1': MUSIC = ''  # owner adds music in Instagram; no music in the file unless MUSIC_ON=1
MUSICSEG = E('MUSICSEG', [])   # v5 (owner Dec 27): '[["track.mp3", from_slide, to_slide_or_-1, start_offset_s], ...]' -> one bed, 1.5 s crossfades
if MUSICSEG and os.environ.get('MUSIC_ON') == '1':
    parts, fls = [], []
    for i, sg in enumerate(MUSICSEG):
        path, a0, b0 = sg[0], int(sg[1]), int(sg[2]); off = float(sg[3]) if len(sg) > 3 else 0.0
        st = 0.0 if a0 == 0 else max(0.0, slides[a0][0] - 0.75); en = D if b0 < 0 else slides[b0][0] + 0.75
        ln = max(1.0, en - st); parts += ['-ss', str(off), '-t', f'{ln:.2f}', '-i', path]
        fls.append(f'[{i}]aresample={SR},aformat=channel_layouts=mono,afade=t=in:d={0.6 if a0 == 0 else 1.5},afade=t=out:st={max(0, ln - 1.5):.2f}:d=1.5,adelay={int(st*1000)}|{int(st*1000)},apad=whole_dur={D:.2f}[g{i}]')
    fls.append(''.join(f'[g{i}]' for i in range(len(MUSICSEG))) + f'amix=inputs={len(MUSICSEG)}:duration=longest:normalize=0[out]')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *parts, '-filter_complex', ';'.join(fls), '-map', '[out]', '-t', f'{D:.2f}', f'{tmp}/musicbed.wav'], check=True)
    MUSIC, MUSIC_OFF = f'{tmp}/musicbed.wav', 0.0
# voice + effects bus (ducked under the voice) + optional music (ducked harder)
inputs = ['-i', f'{tmp}/voice.wav']; fl = ['[0]highpass=f=70,acompressor=threshold=0.1:ratio=2.5:attack=8:release=120:makeup=1.5[v0]']
nk = int(bool(ev)) + int(bool(MUSIC)); fl[0] += f';[v0]asplit={nk + 1}[v]' + ''.join(f'[key{j}]' for j in range(nk)) if nk else ''
if not nk: fl[0] = fl[0].replace('[v0]', '[v]')
mix = '[v]'; kj = 0
for i, (fp, at, gn) in enumerate(ev):
    inputs += ['-i', fp]; fl.append(f'[{i+1}]volume={gn:.2f},adelay={int(at*1000)}|{int(at*1000)},apad[s{i}]')
if ev:
    fl.append(''.join(f'[s{i}]' for i in range(len(ev))) + f'amix=inputs={len(ev)}:duration=longest:normalize=0[fxb]')
    fl.append(f'[fxb][key{kj}]sidechaincompress=threshold=0.04:ratio=5:attack=20:release=400[fx]'); mix += '[fx]'; kj += 1
if MUSIC:
    n = len(ev) + 1; inputs += ['-ss', str(MUSIC_OFF), '-i', MUSIC]
    fl.append(f'[{n}]aresample={SR},aformat=channel_layouts=mono,volume={MUSIC_GAIN},afade=t=in:d=0.6,afade=t=out:st={D-2.5:.2f}:d=2.5[m0]')
    fl.append(f'[m0][key{kj}]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=350[mu]'); mix += '[mu]'
fl.append(f'{mix}amix=inputs={mix.count("[")}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5,alimiter=limit=0.84:level=disabled[a]')
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *inputs, '-filter_complex', ';'.join(fl), '-map', '[a]', '-ar', '48000', f'{tmp}/mix.wav'], check=True)
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{tmp}/v.mp4', '-i', f'{tmp}/mix.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                '-shortest', '-movflags', '+faststart', OUT], check=True)
shutil.rmtree(tmp); print(OUT, round(D, 1))
