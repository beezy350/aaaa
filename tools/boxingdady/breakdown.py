#!/usr/bin/env python3
"""Boxing Dady fight-breakdown Reel renderer (tactical diagrams + stills + Uzbek captions).

python3 breakdown.py spec.json voice_dir out.mp4
spec.json: {"scenes":[{"type":..., ...}, ...]}  one scene per voice line (s{i}_{j}.wav)
Scene types: still, scores, bars, chips, tape, ring_range, pendulum, quote, science,
             counter, list, video, cta.
"""
import json, math, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H, FPS, SR = 1080, 1920, 30, 44100
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
YEL = (255, 196, 0); WHT = (255, 255, 255); RED = (232, 58, 58); BG = (12, 12, 15); GREY = (170, 170, 178)
BIV = (255, 196, 0); SMI = (232, 58, 58)
_fc = {}


def F(path, size, w=None):
    k = (path, size, w)
    if k not in _fc:
        f = ImageFont.truetype(path, size)
        if w:
            try: f.set_variation_by_axes([w])
            except Exception: pass
        _fc[k] = f
    return _fc[k]


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def pop(t, t0, d=0.35): return ease((t - t0) / d)


def text(d, xy, s, f, fill, anchor="mm", alpha=1.0, shadow=True, img=None):
    if alpha <= 0: return
    fill = tuple(int(c) for c in fill[:3]) + (int(255 * alpha),)
    if shadow and img is not None:
        x0, y0, x1, y1 = d.textbbox((xy[0] + 4, xy[1] + 6), s, font=f, anchor=anchor)
        pad = 24; bx0, by0 = int(max(0, x0 - pad)), int(max(0, y0 - pad))
        bx1, by1 = int(min(img.width, x1 + pad)), int(min(img.height, y1 + pad))
        if bx1 > bx0 and by1 > by0:
            sh = Image.new("RGBA", (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
            ImageDraw.Draw(sh).text((xy[0] + 4 - bx0, xy[1] + 6 - by0), s, font=f, fill=(0, 0, 0, int(200 * alpha)), anchor=anchor)
            img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (bx0, by0))
        d = ImageDraw.Draw(img)
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def wrap(s, f, maxw, d):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines


class Still:
    def __init__(self, path, dim=0.55, zoom=(1.0, 1.12), pan=(0, -40)):
        im = Image.open(path).convert("RGB")
        r = max(W / im.width, H / im.height) * 1.2
        self.im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
        self.im = ImageEnhance.Brightness(self.im).enhance(dim)
        self.zoom, self.pan = zoom, pan

    def frame(self, u):
        z = self.zoom[0] + (self.zoom[1] - self.zoom[0]) * ease(u)
        cw, ch = W / z * (self.im.width / (W * 1.2)) , H / z * (self.im.height / (H * 1.2))
        cw, ch = min(cw, self.im.width), min(ch, self.im.height)
        cx = self.im.width / 2 + self.pan[0] * ease(u); cy = self.im.height / 2 + self.pan[1] * ease(u)
        box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        return self.im.crop(tuple(int(v) for v in box)).resize((W, H), Image.BILINEAR).convert("RGBA")


def base_bg(t):
    im = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(im)
    for i in range(0, W, 90):  # faint grid, drifts slowly
        x = (i + int(t * 12)) % W
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 10))
    for j in range(0, H, 90):
        d.line([(0, j), (W, j)], fill=(255, 255, 255, 10))
    return im


def vignette(im):
    v = Image.new("L", (W, H), 0); dv = ImageDraw.Draw(v)
    for r in range(0, 900, 30):
        dv.ellipse([W / 2 - 900 + r, H / 2 - 1300 + r, W / 2 + 900 - r, H / 2 + 1300 - r], fill=int(r / 900 * 255))
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 255)); dark.putalpha(Image.eval(v.filter(ImageFilter.GaussianBlur(60)), lambda p: int((255 - p) * 0.55)))
    im.alpha_composite(dark); return im


def kicker(im, s, t):
    a = pop(t, 0.05)
    if a <= 0: return
    d = ImageDraw.Draw(im); f = F(MONT, 34, 800)
    w = d.textlength(s, font=f) + 48
    x0 = (W - w) / 2; y0 = 230
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 62], radius=10, fill=YEL + (int(255 * a),))
    d.text((W / 2, y0 + 31), s, font=f, fill=(15, 15, 15, int(255 * a)), anchor="mm")


# ---------- ring geometry (top-down) ----------
RX0, RY0, RS = 140, 560, 800   # ring square


def ring(im, alpha=1.0):
    d = ImageDraw.Draw(im)
    d.rectangle([RX0, RY0, RX0 + RS, RY0 + RS], fill=(30, 44, 74, int(255 * alpha)))
    for k, c in enumerate([(220, 220, 225), (200, 60, 60), (60, 90, 200)]):
        o = 10 + k * 12
        d.rectangle([RX0 - o, RY0 - o, RX0 + RS + o, RY0 + RS + o], outline=c + (int(200 * alpha),), width=4)
    for (x, y) in [(RX0, RY0), (RX0 + RS, RY0), (RX0, RY0 + RS), (RX0 + RS, RY0 + RS)]:
        d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=(240, 240, 240, int(255 * alpha)))


def fighter(im, x, y, col, label, r=34, glow=True):
    d = ImageDraw.Draw(im)
    if glow:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([x - r * 2, y - r * 2, x + r * 2, y + r * 2], fill=col + (90,))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(18))); d = ImageDraw.Draw(im)
    d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,), outline=(255, 255, 255, 255), width=4)
    d.text((x, y - r - 30), label, font=F(MONT, 30, 800), fill=WHT + (255,), anchor="mm")


def arrow(d, p0, p1, col, w=8, head=26, alpha=1.0):
    c = col + (int(255 * alpha),)
    d.line([p0, p1], fill=c, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for s in (-1, 1):
        a = ang + math.pi - s * 0.45
        d.line([p1, (p1[0] + head * math.cos(a), p1[1] + head * math.sin(a))], fill=c, width=w)


# ---------- scenes ----------
def sc_still(sc, t, D, st):
    im = st.frame(t / D); im = vignette(im); d = ImageDraw.Draw(im)
    if sc.get("kicker"): kicker(im, sc["kicker"], t)
    y = sc.get("y", 760)
    for i, (s, size, col) in enumerate(sc.get("lines", [])):
        a = pop(t, 0.15 + i * 0.35)
        f = F(ANTON, size)
        text(d, (W / 2, y + (1 - a) * 40), s, f, col, alpha=a, img=im); d = ImageDraw.Draw(im)
        y += size + 30
    return im


def sc_scores(sc, t, D, st):
    im = vignette(base_bg(t)); d = ImageDraw.Draw(im); kicker(im, sc.get("kicker", "HAKAMLAR"), t)
    y = 560
    for i, s in enumerate(sc["scores"]):
        a = pop(t, 0.3 + i * 0.45)
        text(d, (W / 2, y + i * 230 + (1 - a) * 50), s, F(ANTON, 170), YEL if i < 2 else WHT, alpha=a, img=im); d = ImageDraw.Draw(im)
    a = pop(t, 1.8)
    text(d, (W / 2, 1330), sc.get("foot", ""), F(MONT, 44, 800), WHT, alpha=a, img=im)
    return im


def sc_bars(sc, t, D, st):
    im = vignette(base_bg(t)); d = ImageDraw.Draw(im); kicker(im, sc.get("kicker", "ZARBALAR"), t)
    vmax = max(v for _, v, _ in sc["bars"])
    for i, (lab, v, col) in enumerate(sc["bars"]):
        y = 620 + i * 300; g = ease((t - 0.4 - i * 0.3) / 1.6)
        d.text((120, y), lab, font=F(ANTON, 72), fill=WHT + (255,), anchor="lm")
        d.rounded_rectangle([120, y + 70, 960, y + 160], radius=14, fill=(40, 40, 48, 255))
        d.rounded_rectangle([120, y + 70, 120 + max(30, 840 * v / vmax * g), y + 160], radius=14, fill=col + (255,))
        d.text((960, y), str(int(round(v * g))), font=F(ANTON, 96), fill=col + (255,), anchor="rm")
    text(d, (W / 2, 1300), sc.get("foot", ""), F(MONT, 38, 700), GREY, alpha=pop(t, 1.5), img=im)
    return im


def sc_chips(sc, t, D, st):
    im = st.frame(t / D) if st else base_bg(t); im = vignette(im); d = ImageDraw.Draw(im)
    if sc.get("kicker"): kicker(im, sc["kicker"], t)
    text(d, (W / 2, 420), sc["title"], F(ANTON, 130), WHT, alpha=pop(t, 0.1), img=im); d = ImageDraw.Draw(im)
    y = 620
    for i, s in enumerate(sc["chips"]):
        a = pop(t, 0.5 + i * 0.45)
        if a <= 0: continue
        f = F(MONT, 42, 800); w = d.textlength(s, font=f) + 60
        x0 = (W - w) / 2 + (1 - a) * 80
        d.rounded_rectangle([x0, y, x0 + w, y + 86], radius=16, fill=(10, 10, 12, int(200 * a)), outline=YEL + (int(255 * a),), width=3)
        d.text((x0 + w / 2, y + 43), s, font=f, fill=WHT + (int(255 * a),), anchor="mm")
        y += 120
    return im


def sc_tape(sc, t, D, st):
    im = vignette(base_bg(t)); d = ImageDraw.Draw(im); kicker(im, "QOG'OZDA", t)
    rows = sc["rows"]   # [label, bivol, smith, unit]
    for i, (lab, b, s, u) in enumerate(rows):
        y = 560 + i * 420; g = ease((t - 0.4 - i * 0.5) / 1.2)
        d.text((W / 2, y), lab, font=F(ANTON, 70), fill=WHT + (255,), anchor="mm")
        mx = max(b, s)
        for j, (name, v, col) in enumerate([("BIVOL", b, BIV), ("SMIT", s, SMI)]):
            yy = y + 70 + j * 120
            d.text((120, yy + 40), name, font=F(MONT, 36, 800), fill=col + (255,), anchor="lm")
            ln = 560 * (v / mx) * g
            d.rounded_rectangle([320, yy + 10, 320 + max(20, ln), yy + 70], radius=10, fill=col + (255,))
            d.text((320 + ln + 20, yy + 40), f"{int(v * g)} {u}", font=F(ANTON, 54), fill=WHT + (255,), anchor="lm")
    a = pop(t, 2.2)
    text(d, (W / 2, 1520), sc.get("foot", ""), F(ANTON, 72), YEL, alpha=a, img=im)
    return im


def sc_ring_range(sc, t, D, st):
    im = base_bg(t); ring(im); d = ImageDraw.Draw(im); kicker(im, sc.get("kicker", "MASOFA"), t)
    sx, sy = RX0 + 480, RY0 + 400
    rr = 300  # Smith punch range
    a = pop(t, 0.3)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=SMI + (int(60 * a),), outline=SMI + (int(230 * a),), width=5)
    im.alpha_composite(g); d = ImageDraw.Draw(im)
    text(d, (sx, sy + rr - 40), sc.get("zone", "ZARBA ZONASI"), F(MONT, 30, 800), SMI, alpha=a, shadow=False)
    # Bivol orbits just outside the circle with a pendulum in/out
    ang = math.radians(200 + 40 * math.sin(t * 0.9))
    rad = rr + 45 + 30 * math.sin(t * 5.0)
    bx, by = sx + rad * math.cos(ang), sy + rad * math.sin(ang)
    fighter(im, sx, sy, SMI, "SMIT", r=40); fighter(im, bx, by, BIV, "BIVOL")
    d = ImageDraw.Draw(im)
    if sc.get("quote"):
        f = F(MONT, 44, 800); lines = wrap(sc["quote"], f, 900, d); y = 1450
        for i, l in enumerate(lines):
            text(d, (W / 2, y + i * 60), l, f, WHT, alpha=pop(t, 1.0 + i * 0.2), img=im); d = ImageDraw.Draw(im)
    return im


def sc_pendulum(sc, t, D, st):
    im = st.frame(t / D) if st else base_bg(t); im = vignette(im)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 150)); im.alpha_composite(sh); d = ImageDraw.Draw(im)
    kicker(im, "SOVET MAKTABI", t)
    text(d, (W / 2, 420), "MAYATNIK", F(ANTON, 170), YEL, alpha=pop(t, 0.1), img=im); d = ImageDraw.Draw(im)
    # side view lane
    y = 1000; xs = 820
    d.line([(100, y + 60), (980, y + 60)], fill=(255, 255, 255, 80), width=4)
    lx = 520  # range line
    d.line([(lx, y - 120), (lx, y + 120)], fill=SMI + (255,), width=6)
    d.text((lx, y - 150), "SMITNING ZARBA CHEGARASI", font=F(MONT, 28, 800), fill=SMI + (255,), anchor="mm")
    fighter(im, xs, y, SMI, "SMIT", r=46, glow=False)
    ph = (t * 1.1) % 1.0   # cycle: back - in - punch - out
    bx = 260 + 230 * (math.sin(ph * 2 * math.pi - math.pi / 2) * 0.5 + 0.5)
    fighter(im, bx, y, BIV, "BIVOL", r=40)
    d = ImageDraw.Draw(im)
    if 0.42 < ph < 0.6:
        arrow(d, (bx + 45, y), (bx + 230, y), YEL, w=10)
    labels = [("KIRADI", 0.25), ("URADI", 0.5), ("CHIQADI", 0.8)]
    for i, (s, c) in enumerate(labels):
        on = abs(ph - c) < 0.15
        col = YEL if on else (110, 110, 118)
        d.text((240 + i * 300, 1300), s, font=F(ANTON, 86), fill=col + (255,), anchor="mm")
    return im


def sc_quote(sc, t, D, st):
    im = st.frame(t / D) if st else base_bg(t); im = vignette(im)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 110)); im.alpha_composite(sh); d = ImageDraw.Draw(im)
    d.text((110, 560), "“", font=F(ANTON, 260), fill=YEL + (int(255 * pop(t, 0.1)),), anchor="lm")
    f = F(ANTON, 92); lines = wrap(sc["quote"], f, 860, d); y = 760
    for i, l in enumerate(lines):
        text(d, (W / 2, y + i * 112), l, f, WHT, alpha=pop(t, 0.3 + i * 0.25), img=im); d = ImageDraw.Draw(im)
    text(d, (W / 2, y + len(lines) * 112 + 60), "— " + sc["who"], F(MONT, 44, 800), YEL, alpha=pop(t, 0.9), img=im)
    return im


def sc_science(sc, t, D, st):
    im = vignette(base_bg(t)); d = ImageDraw.Draw(im); kicker(im, "ILM", t)
    text(d, (W / 2, 420), "VAQT POYGASI", F(ANTON, 140), WHT, alpha=pop(t, 0.1), img=im); d = ImageDraw.Draw(im)
    scale = 2.0   # px per ms
    rows = sc["rows"]  # [label, ms, colour]
    for i, (lab, ms, col) in enumerate(rows):
        y = 700 + i * 330; g = ease((t - 0.6 - i * 0.8) / 1.4)
        d.text((100, y), lab, font=F(MONT, 40, 800), fill=WHT + (255,), anchor="lm")
        d.rounded_rectangle([100, y + 50, 100 + 300 * scale, y + 140], radius=12, fill=(36, 36, 44, 255))
        d.rounded_rectangle([100, y + 50, 100 + max(16, ms * scale * g), y + 140], radius=12, fill=col + (255,))
        d.text((980, y), f"~{int(ms * g)} ms", font=F(ANTON, 70), fill=col + (255,), anchor="rm")
    text(d, (W / 2, 1380), sc.get("foot", ""), F(ANTON, 86), YEL, alpha=pop(t, 2.8), img=im); d = ImageDraw.Draw(im)
    text(d, (W / 2, 1480), sc.get("src", ""), F(MONT, 28, 600), GREY, alpha=pop(t, 1.0), img=im, shadow=False)
    return im


def sc_counter(sc, t, D, st):
    im = base_bg(t); ring(im); d = ImageDraw.Draw(im); kicker(im, "HIYLA", t)
    u = t / D
    sx0, sy = RX0 + 560, RY0 + 420
    bx0 = RX0 + 230
    # phase 1: Bivol steps to his right (down on screen), Smith follows
    p1 = ease(u / 0.35); p2 = ease((u - 0.35) / 0.25); p3 = ease((u - 0.62) / 0.2)
    bx, by = bx0 + 40 * p1, sy + 170 * p1
    sx = sx0 - 120 * p2
    fighter(im, sx, sy + 60 * p2, SMI, "SMIT", r=40); fighter(im, bx, by, BIV, "BIVOL")
    d = ImageDraw.Draw(im)
    if p1 > 0 and p2 < 1:
        arrow(d, (bx0, sy + 60), (bx0 + 40, sy + 200), YEL, alpha=min(1, p1 * 2) * (1 - p2 * 0.7))
    if p2 > 0:   # Smith's lead hook arc (misses)
        p0 = (sx - 50, sy + 60 * p2); pc = ((sx + bx0) / 2, sy - 170); pe = (bx0 + 70, sy + 30)
        pts = [((1 - q) ** 2 * p0[0] + 2 * (1 - q) * q * pc[0] + q * q * pe[0], (1 - q) ** 2 * p0[1] + 2 * (1 - q) * q * pc[1] + q * q * pe[1]) for q in np.linspace(0, p2, 24)]
        d.line(pts, fill=SMI + (255,), width=9)
        d.text((sx + 40, sy - 130), "CHAP HOOK", font=F(MONT, 32, 800), fill=SMI + (255,), anchor="mm")
    if p3 > 0:
        arrow(d, (bx + 40, by - 10), (bx + 40 + (sx - bx - 80) * p3, by - 10 + (sy + 60 - by) * p3), YEL, w=12, head=34)
        if p3 > 0.9:
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([sx - 90, sy - 30, sx + 90, sy + 150], fill=YEL + (120,))
            im.alpha_composite(g.filter(ImageFilter.GaussianBlur(20))); d = ImageDraw.Draw(im)
            text(d, (W / 2, 1450), "QARSHI ZARBA!", F(ANTON, 100), YEL, img=im)
    steps = ["1. O'NGGA YURADI", "2. SMITNI TORTADI", "3. QARSHI ZARBA"]
    for i, s in enumerate(steps):
        on = [p1 > 0.05, p2 > 0.05, p3 > 0.05][i]
        d.text((W / 2, 360 + i * 56), s, font=F(MONT, 38, 800), fill=(YEL if on else (100, 100, 108)) + (255,), anchor="mm")
    return im


def sc_list(sc, t, D, st):
    im = st.frame(t / D) if st else base_bg(t); im = vignette(im)
    if st: im.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 120)))
    d = ImageDraw.Draw(im)
    if sc.get("kicker"): kicker(im, sc["kicker"], t)
    text(d, (W / 2, 430), sc["title"], F(ANTON, 140), sc.get("tcol", YEL), alpha=pop(t, 0.1), img=im); d = ImageDraw.Draw(im)
    y = 640; mark = sc.get("mark", "+"); mc = (90, 210, 120) if mark == "+" else RED
    for i, s in enumerate(sc["items"]):
        a = pop(t, 0.5 + i * sc.get("gap", 0.9))
        if a <= 0: continue
        d.ellipse([110, y + 6, 190, y + 86], fill=mc + (int(255 * a),))
        d.text((150, y + 46), "✓" if mark == "+" else "✕", font=F("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52), fill=WHT + (int(255 * a),), anchor="mm")
        f = F(MONT, 46, 800); lines = wrap(s, f, 760, d)
        for k, l in enumerate(lines):
            d.text((230 + (1 - a) * 60, y + 46 + k * 58), l, font=f, fill=WHT + (int(255 * a),), anchor="lm")
        y += 90 + 58 * (len(lines) - 1) + 60
    return im


def sc_cta(sc, t, D, st):
    im = vignette(base_bg(t)); d = ImageDraw.Draw(im)
    text(d, (W / 2, 420), "SIZ QAYSI BIRINI", F(ANTON, 110), WHT, alpha=pop(t, 0.1), img=im); d = ImageDraw.Draw(im)
    text(d, (W / 2, 550), "TANLAYSIZ?", F(ANTON, 140), YEL, alpha=pop(t, 0.3), img=im); d = ImageDraw.Draw(im)
    for i, (name, sub, col) in enumerate([("BIVOL", "MASOFA · JAB · OYOQ", BIV), ("BETERBIYEV", "BOSIM · KUCH · NOKAUT", SMI)]):
        a = pop(t, 0.6 + i * 0.4); y = 760 + i * 330
        d.rounded_rectangle([110, y, 970, y + 270], radius=24, fill=(20, 20, 26, int(230 * a)), outline=col + (int(255 * a),), width=6)
        d.text((W / 2, y + 100), name, font=F(ANTON, 110), fill=col + (int(255 * a),), anchor="mm")
        d.text((W / 2, y + 205), sub, font=F(MONT, 38, 800), fill=WHT + (int(255 * a),), anchor="mm")
    text(d, (W / 2, 1440), "IZOHDA YOZING", F(ANTON, 90), WHT, alpha=pop(t, 1.4), img=im); d = ImageDraw.Draw(im)
    text(d, (W / 2, 1530), "@BOXING_DADY", F(MONT, 40, 800), YEL, alpha=pop(t, 1.6), img=im, shadow=False)
    return im


class Vid:
    def __init__(self, path, start, dim=0.6):
        self.path, self.start, self.dim, self.cache = path, start, dim, None

    def load(self, D):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(self.start), "-t", str(D + 0.5), "-i", self.path, "-vf",
                              f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},eq=brightness={-(1-self.dim)*0.5}:saturation=0.9",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        self.cache = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)

    def frame(self, u, D):
        if self.cache is None: self.load(D)
        i = min(len(self.cache) - 1, int(u * D * FPS))
        return Image.fromarray(self.cache[i]).convert("RGBA")


def sc_video(sc, t, D, st):
    im = st.frame(t / D, D); im = vignette(im); d = ImageDraw.Draw(im)
    if sc.get("kicker"): kicker(im, sc["kicker"], t)
    y = sc.get("y", 560)
    for i, (s, size, col) in enumerate(sc.get("lines", [])):
        a = pop(t, 0.2 + i * 0.45)
        text(d, (W / 2, y + (1 - a) * 40), s, F(ANTON, size), col, alpha=a, img=im); d = ImageDraw.Draw(im)
        y += size + 34
    return im


def norm(x):
    """JSON colours arrive as lists; turn every [r,g,b] into a tuple."""
    if isinstance(x, list):
        if len(x) == 3 and all(isinstance(v, int) for v in x): return tuple(x)
        return [norm(v) for v in x]
    if isinstance(x, dict): return {k: norm(v) for k, v in x.items()}
    return x


SCENES = dict(still=sc_still, scores=sc_scores, bars=sc_bars, chips=sc_chips, tape=sc_tape, ring_range=sc_ring_range,
              pendulum=sc_pendulum, quote=sc_quote, science=sc_science, counter=sc_counter, list=sc_list, cta=sc_cta, video=sc_video)


def captions(im, s, t_in):
    if not s: return im
    d = ImageDraw.Draw(im); f = F(MONT, 44, 800); lines = wrap(s, f, 920, d)
    y0 = 1720 - 60 * (len(lines) - 1)
    box = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
    bd.rounded_rectangle([50, y0 - 46, W - 50, y0 + 60 * (len(lines) - 1) + 46], radius=18, fill=(0, 0, 0, 150))
    im.alpha_composite(box); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text((W / 2, y0 + i * 60), l, font=f, fill=WHT + (255,), anchor="mm")
    return im


def main(spec_path, vdir, out):
    spec = json.load(open(spec_path)); scenes = norm(spec["scenes"])
    lines = spec["lines"]  # list of list of sentences (caption text) per scene
    tmp = tempfile.mkdtemp()
    audio, timeline, sub = [], [], []; t = 0.0
    lead = spec.get("lead", 0.6)
    audio.append(np.zeros(int(SR * lead))); t += lead
    for i, sents in enumerate(lines):
        s0 = t if i else 0.0
        for j, s in enumerate(sents):
            p = f"{vdir}/s{i+1}_{j+1}.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-af", f"atempo={spec.get('tempo', 1.0)}", "-ar", str(SR), "-ac", "1", f"{tmp}/a.wav"], check=True)
            a, _ = sf.read(f"{tmp}/a.wav", dtype="float32")
            nz = np.where(np.abs(a) > 0.015)[0]
            a = a[max(nz[0] - 300, 0): nz[-1] + 1200] if len(nz) else a
            a = a / (np.abs(a).max() + 1e-6) * 0.9
            sub.append((t, t + len(a) / SR, s)); audio.append(a); t += len(a) / SR
            gap = spec.get("gap_in", 0.22) if j < len(sents) - 1 else spec.get("gap_out", 0.42)
            audio.append(np.zeros(int(SR * gap))); t += gap
        timeline.append((s0, t))
    tail = spec.get("tail", 1.4); audio.append(np.zeros(int(SR * tail))); t += tail
    timeline[-1] = (timeline[-1][0], t); D = t
    sf.write(f"{tmp}/voice.wav", np.concatenate(audio), SR)
    if os.environ.get("VOICE_OUT"): sf.write(os.environ["VOICE_OUT"], np.concatenate(audio), SR)
    json.dump({"timeline": timeline, "subs": sub, "dur": D}, open(out + ".timing.json", "w"), indent=1)
    if os.environ.get("TIMING_ONLY"): print(D); return
    # assets per scene
    assets = []
    for sc in scenes:
        if sc["type"] == "video": assets.append(Vid(sc["src"], sc.get("start", 0), sc.get("dim", 0.6)))
        elif sc.get("img"): assets.append(Still(sc["img"], sc.get("dim", 0.55), tuple(sc.get("zoom", (1.0, 1.12))), tuple(sc.get("pan", (0, -40)))))
        else: assets.append(None)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", f"{tmp}/v.mp4"], stdin=subprocess.PIPE)
    n = int(D * FPS); k = 0
    prog = Image.new("RGBA", (W, 10))
    for fi in range(n):
        tt = fi / FPS
        while k < len(timeline) - 1 and tt >= timeline[k][1]: k += 1
        a, b = timeline[k]; sc = scenes[k]; dur = b - a; lt = tt - a
        im = SCENES[sc["type"]](sc, lt, dur, assets[k])
        # scene cut flash
        if lt < 0.12 and k > 0:
            im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(120 * (1 - lt / 0.12)))))
        cap = next((s for (s0, s1, s) in sub if s0 - 0.05 <= tt < s1 + 0.25), "")
        im = captions(im, cap, tt)
        d = ImageDraw.Draw(im)
        d.rectangle([0, H - 12, W * tt / D, H], fill=YEL + (255,))
        d.text((W - 60, 150), "@BOXING_DADY", font=F(MONT, 28, 800), fill=(255, 255, 255, 150), anchor="rm")
        p.stdin.write(im.convert("RGB").tobytes())
        if fi % 300 == 0: print(f"frame {fi}/{n}", flush=True)
    p.stdin.close(); p.wait()
    # sound: voice + soft whoosh on cuts + boom at start
    sfx = []
    whoosh = f"{tmp}/wh.wav"; boom = f"{tmp}/bm.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.6:c=pink:a=0.5:r=44100", "-af", "bandpass=f=1600:w=1400,afade=t=in:d=0.4:curve=exp,afade=t=out:st=0.4:d=0.2,volume=0.5", whoosh], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "aevalsrc='0.9*sin(2*PI*(40+80*exp(-9*t))*t)*exp(-3*t)':s=44100:d=1.6", "-af", "lowpass=f=800,volume=0.8", boom], check=True)
    inputs = ["-i", f"{tmp}/voice.wav", "-i", boom]; fc = "[2]adelay=0|0[b0];"; mix = "[1][b0]"; idx = 3  # input 0 is the video
    for (s0, _) in timeline[1:]:
        ms = max(0, int((s0 - 0.35) * 1000)); inputs += ["-i", whoosh]; fc += f"[{idx}]adelay={ms}|{ms}[w{idx}];"; mix += f"[w{idx}]"; idx += 1
    fc += f"{mix}amix=inputs={idx - 1}:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/v.mp4"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    print("done", D)


if __name__ == "__main__":
    main(*sys.argv[1:4])
