#!/usr/bin/env python3
"""Boxing Dady fight breakdown, 3D action-figure version.

python3 breakdown3d.py spec3d.json voice_dir frames_root out.mp4
frames_root/<k>/<00000>.jpg are the rendered 3D shots (one folder per scene, 30 fps, any size, 9:16).
Overlay style: small white line + big line with a red accent word at the top, STEP n/3 bars,
data panel low in frame, Uzbek captions at the bottom.
Scene kinds (spec3d.json "scenes"[i]["kind"]): title, scores, bars, chips, tape, steps, quote, science,
list, cta, video.  Every scene may have: small, big, accent, acol, title2 ([t, small, big, accent]).
"""
import json, math, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import breakdown as B
from breakdown import W, H, FPS, F, ANTON, MONT, WHT, YEL, GREY, ease, pop, wrap, text

RED = (226, 40, 40); GRN = (70, 205, 110); BLUE = (70, 120, 235)
DARK = (8, 8, 10)


def grad_mask():
    y = np.arange(H, dtype=np.float32)[:, None]
    top = np.clip(1 - y / 760, 0, 1) ** 1.6 * 0.85
    bot = np.clip((y - 1050) / 870, 0, 1) ** 1.3 * 0.92
    a = np.maximum(top, bot)
    return Image.fromarray((np.repeat(a, W, 1) * 255).astype(np.uint8), "L")


GRAD = None
EN = []


def shade(im):
    global GRAD
    if GRAD is None: GRAD = grad_mask()
    dk = Image.new("RGBA", (W, H), DARK + (255,)); dk.putalpha(GRAD); im.alpha_composite(dk); return im


def title(im, small, big, accent=None, acol=RED, t=0.0, y=300, bars=None):
    """small white line, big line with the accent word(s) coloured; optional STEP bars (n, total)."""
    a = pop(t, 0.0, 0.25)
    if a <= 0: return
    d = ImageDraw.Draw(im)
    if small:
        fs = F(ANTON, 64)
        if bars:   # "STEP 1/3" style: number in accent colour
            num = f"{bars[0]}/{bars[1]}"; s1 = small + "  "
            w1, w2 = d.textlength(s1, font=fs), d.textlength(num, font=fs); x = (W - w1 - w2) / 2
            text(d, (x, y), s1, fs, WHT, anchor="lm", alpha=a, img=im); d = ImageDraw.Draw(im)
            text(d, (x + w1, y), num, fs, acol, anchor="lm", alpha=a, img=im); d = ImageDraw.Draw(im)
        else:
            text(d, (W / 2, y), small, fs, WHT, alpha=a, img=im); d = ImageDraw.Draw(im)
    fb = F(ANTON, 128); words = big.split(); acc = set((accent or "").split())
    while sum(d.textlength(w_ + " ", font=fb) for w_ in words) > 940 and fb.size > 70: fb = F(ANTON, fb.size - 8)
    sp = d.textlength(" ", font=fb); tw = sum(d.textlength(w_, font=fb) for w_ in words) + sp * (len(words) - 1)
    x = (W - tw) / 2; yb = y + 112 + (1 - a) * 30
    for w_ in words:
        text(d, (x, yb), w_, fb, acol if w_ in acc else WHT, anchor="lm", alpha=a, img=im); d = ImageDraw.Draw(im)
        x += d.textlength(w_, font=fb) + sp
    if bars:
        n, tot = bars; bw, gap = 110, 18; x0 = (W - tot * bw - (tot - 1) * gap) / 2; yy = yb + 92
        for i in range(tot):
            c = acol if i + 1 == n else (90, 90, 96)
            d.rounded_rectangle([x0 + i * (bw + gap), yy, x0 + i * (bw + gap) + bw, yy + 12], radius=6, fill=c + (int(255 * a),))


def panel(im, y0, y1, a=1.0):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle([60, y0, W - 60, y1], radius=26, fill=(10, 10, 13, int(185 * a)), outline=(255, 255, 255, int(40 * a)), width=2)
    im.alpha_composite(g)


# ---------- data panels (lower part of frame, y ~1150-1600) ----------
def p_lines(im, sc, t, D):
    d = ImageDraw.Draw(im); y = sc.get("py", 1230)
    for i, (s, size, col) in enumerate(sc.get("lines", [])):
        a = pop(t, 0.3 + i * sc.get("gap", 0.4))
        if sc.get("pill") and a > 0:
            f = F(ANTON, size); w = d.textlength(s, font=f) + 70
            d.rounded_rectangle([(W - w) / 2, y - size * 0.75, (W + w) / 2, y + size * 0.75], radius=20, fill=(10, 10, 13, int(220 * a)), outline=RED + (int(255 * a),), width=4)
        text(d, (W / 2, y + (1 - a) * 30), s, F(ANTON, size), tuple(col), alpha=a, img=im); d = ImageDraw.Draw(im)
        y += size + 26


def p_scores(im, sc, t, D):
    panel(im, 1180, 1520, pop(t, 0.2)); d = ImageDraw.Draw(im)
    for i, s in enumerate(sc["scores"]):
        a = pop(t, 0.4 + i * 0.4); x = 230 + i * 310
        text(d, (x, 1290 + (1 - a) * 30), s, F(ANTON, 96), YEL if i < 2 else WHT, alpha=a, img=im); d = ImageDraw.Draw(im)
        d.text((x, 1375), f"HAKAM {i + 1}", font=F(MONT, 28, 800), fill=GREY + (int(255 * a),), anchor="mm")
    text(d, (W / 2, 1460), sc.get("foot", ""), F(MONT, 36, 800), WHT, alpha=pop(t, 1.7), img=im)


def p_bars(im, sc, t, D):
    panel(im, 1150, 1560, pop(t, 0.2)); d = ImageDraw.Draw(im)
    vmax = max(v for _, v, _ in sc["bars"])
    for i, (lab, v, col) in enumerate(sc["bars"]):
        col = tuple(col); y = 1200 + i * 150; g = ease((t - 0.5 - i * 0.3) / 1.6)
        d.text((110, y + 10), lab, font=F(ANTON, 58), fill=WHT + (255,), anchor="lm")
        d.rounded_rectangle([110, y + 55, 900, y + 115], radius=12, fill=(44, 44, 52, 255))
        d.rounded_rectangle([110, y + 55, 110 + max(24, 790 * v / vmax * g), y + 115], radius=12, fill=col + (255,))
        d.text((970, y + 30), str(int(round(v * g))), font=F(ANTON, 90), fill=col + (255,), anchor="rm")
    text(d, (W / 2, 1515), sc.get("foot", ""), F(MONT, 30, 700), GREY, alpha=pop(t, 1.5), img=im, shadow=False)


def p_chips(im, sc, t, D):
    d = ImageDraw.Draw(im); y = 1150
    for i, s in enumerate(sc["chips"]):
        a = pop(t, 0.5 + i * 0.45)
        if a <= 0: continue
        f = F(MONT, 40, 800); w = d.textlength(s, font=f) + 60; x0 = (W - w) / 2 + (1 - a) * 80
        d.rounded_rectangle([x0, y, x0 + w, y + 80], radius=16, fill=(10, 10, 12, int(215 * a)), outline=RED + (int(255 * a),), width=3)
        d.text((x0 + w / 2, y + 40), s, font=f, fill=WHT + (int(255 * a),), anchor="mm"); y += 106


def p_tape(im, sc, t, D):
    panel(im, 1130, 1580, pop(t, 0.2)); d = ImageDraw.Draw(im)
    for i, (lab, b, s, u) in enumerate(sc["rows"]):
        y = 1170 + i * 205; g = ease((t - 0.4 - i * 0.5) / 1.2)
        d.text((W / 2, y + 10), lab, font=F(ANTON, 50), fill=WHT + (255,), anchor="mm")
        mx = max(b, s)
        for j, (name, v, col) in enumerate([("BIVOL", b, BLUE), ("SMIT", s, RED)]):
            yy = y + 50 + j * 70
            d.text((110, yy + 28), name, font=F(MONT, 32, 800), fill=col + (255,), anchor="lm")
            ln = 480 * (v / mx) * g
            d.rounded_rectangle([290, yy + 6, 290 + max(20, ln), yy + 50], radius=10, fill=col + (255,))
            d.text((290 + ln + 18, yy + 28), f"{int(v * g)} {u}", font=F(ANTON, 46), fill=WHT + (255,), anchor="lm")


def p_quote(im, sc, t, D):
    d = ImageDraw.Draw(im); f = F(ANTON, 78); lines = wrap(sc["quote"], f, 900, d)
    y = sc.get("py", 1220) - (len(lines) - 2) * 45
    d.text((90, y - 70), "“", font=F(ANTON, 200), fill=RED + (int(255 * pop(t, 0.1)),), anchor="lm")
    for i, l in enumerate(lines):
        text(d, (W / 2, y + i * 92), l, f, WHT, alpha=pop(t, 0.3 + i * 0.25), img=im); d = ImageDraw.Draw(im)
    text(d, (W / 2, y + len(lines) * 92 + 26), "— " + sc["who"], F(MONT, 40, 800), RED, alpha=pop(t, 0.9), img=im)


def p_science(im, sc, t, D):
    panel(im, 1130, 1590, pop(t, 0.2)); d = ImageDraw.Draw(im); scale = 2.6
    for i, (lab, ms, col) in enumerate(sc["rows"]):
        col = tuple(col); y = 1175 + i * 150; g = ease((t - 0.6 - i * 0.8) / 1.4)
        d.text((110, y + 10), lab, font=F(MONT, 34, 800), fill=WHT + (255,), anchor="lm")
        d.rounded_rectangle([110, y + 45, 110 + 300 * scale, y + 110], radius=12, fill=(40, 40, 48, 255))
        d.rounded_rectangle([110, y + 45, 110 + max(16, ms * scale * g), y + 110], radius=12, fill=col + (255,))
        d.text((970, y + 10), f"~{int(ms * g)} ms", font=F(ANTON, 60), fill=col + (255,), anchor="rm")
    text(d, (W / 2, 1490), sc.get("foot", ""), F(ANTON, 66), YEL, alpha=pop(t, 2.8), img=im); d = ImageDraw.Draw(im)
    text(d, (W / 2, 1560), sc.get("src", ""), F(MONT, 24, 600), GREY, alpha=pop(t, 1.0), img=im, shadow=False)


def p_list(im, sc, t, D):
    d = ImageDraw.Draw(im); y = 1150; mark = sc.get("mark", "+"); mc = GRN if mark == "+" else RED
    for i, s in enumerate(sc["items"]):
        a = pop(t, 0.5 + i * sc.get("gap", 0.9))
        if a <= 0: continue
        f = F(MONT, 42, 800); lines = wrap(s, f, 740, d); h = 70 + 54 * (len(lines) - 1)
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(g).rounded_rectangle([80 + (1 - a) * 60, y, W - 80, y + h + 20], radius=18, fill=(10, 10, 13, int(200 * a)))
        im.alpha_composite(g); d = ImageDraw.Draw(im)
        d.ellipse([105, y + 14, 167, y + 76], fill=mc + (int(255 * a),))
        d.text((136, y + 45), "✓" if mark == "+" else "✕", font=F("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40), fill=WHT + (int(255 * a),), anchor="mm")
        for k, l in enumerate(lines):
            d.text((200 + (1 - a) * 60, y + 45 + k * 54), l, font=f, fill=WHT + (int(255 * a),), anchor="lm")
        y += h + 40


def p_cta(im, sc, t, D):
    d = ImageDraw.Draw(im)
    for i, (name, sub, col) in enumerate([("BIVOL", "MASOFA · JAB · OYOQ", BLUE), ("BETERBIYEV", "BOSIM · KUCH · NOKAUT", RED)]):
        a = pop(t, 0.6 + i * 0.4); x0 = 70 + i * 480
        d.rounded_rectangle([x0, 1180, x0 + 460, 1400], radius=22, fill=(12, 12, 16, int(225 * a)), outline=col + (int(255 * a),), width=6)
        f = F(ANTON, 84 if len(name) < 7 else 66)
        d.text((x0 + 230, 1265), name, font=f, fill=WHT + (int(255 * a),), anchor="mm")
        d.text((x0 + 230, 1350), sub, font=F(MONT, 26, 800), fill=col + (int(255 * a),), anchor="mm")
    text(d, (W / 2, 1480), "IZOHDA YOZING", F(ANTON, 84), YEL, alpha=pop(t, 1.4), img=im)


PANELS = dict(title=p_lines, scores=p_scores, bars=p_bars, chips=p_chips, tape=p_tape, quote=p_quote, science=p_science,
              list=p_list, cta=p_cta, video=p_lines, steps=lambda *a: None)


class Shot:
    def __init__(self, folder):
        self.folder = folder; self.files = sorted(f for f in os.listdir(folder) if f.endswith(".jpg"))
        mp = os.path.join(folder, "marks.json"); self.marks = json.load(open(mp)) if os.path.exists(mp) else []
    def frame(self, lt):
        i = min(len(self.files) - 1, int(lt * FPS)); self.i = i
        return Image.open(os.path.join(self.folder, self.files[i])).convert("RGB").resize((W, H), Image.BICUBIC).convert("RGBA")
    def marks_now(self): return self.marks[self.i] if self.marks and self.i < len(self.marks) else []


def draw_marks(im, marks):
    """impact tags that track the contact point: ring + label; misses get a grey XATO tag."""
    d = ImageDraw.Draw(im)
    for m in marks:
        x, y = m["x"] * W, m["y"] * H
        if not (40 < x < W - 40 and 380 < y < 1640): continue
        age = m["age"]; a = max(0.0, min(1.0, age / 0.06)) * max(0.0, min(1.0, (0.85 - age) / 0.3))
        if a <= 0: continue
        col = RED if m["hit"] else (150, 150, 158)
        r = 34 + 50 * min(1, age / 0.25)
        d.ellipse([x - r, y - r, x + r, y + r], outline=col + (int(230 * a),), width=5)
        if m["hit"]: d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=WHT + (int(255 * a),))
        lab = m["lab"] + (" ✓" if False else ""); f = F(ANTON, 50)
        tw = d.textlength(lab, font=f) + 40; lx = min(W - tw - 30, x + 60); ly = max(400, y - 130)
        d.line([(x + r * 0.7, y - r * 0.7), (lx, ly + 34)], fill=col + (int(220 * a),), width=4)
        d.rounded_rectangle([lx, ly, lx + tw, ly + 68], radius=12, fill=(col if m["hit"] else (30, 30, 34)) + (int(235 * a),), outline=WHT + (int(120 * a),), width=2)
        d.text((lx + tw / 2, ly + 34), lab, font=f, fill=WHT + (int(255 * a),), anchor="mm")


def head(im, sc, t, D):
    """top title block; supports timed alternates (title2) and STEP sequences."""
    if sc["kind"] == "steps":
        steps = sc["steps"]; t0 = sc.get("intro", 0.0)
        if t < t0: title(im, sc.get("small", ""), sc.get("big", ""), sc.get("accent"), tuple(sc.get("acol", RED)), t); return
        if sc.get("at"):   # explicit start time of each step, synced to the action
            k = max(i for i, a in enumerate(sc["at"]) if t >= a) if t >= sc["at"][0] else 0; lt = t - sc["at"][k]
        else:
            seg = (D - t0) / len(steps); k = min(len(steps) - 1, int((t - t0) / seg)); lt = (t - t0) - k * seg
        title(im, "STEP", steps[k], steps[k], tuple(sc.get("acol", RED)) if False else RED, lt, bars=(k + 1, len(steps)))
        return
    small, big, acc = sc.get("small", ""), sc.get("big", ""), sc.get("accent"); tt = t
    for alt in sc.get("alts", []):   # [t_start, small, big, accent]
        if t >= alt[0]: small, big, acc, tt = alt[1], alt[2], alt[3], t - alt[0]
    title(im, small, big, acc, tuple(sc.get("acol", RED)), tt)


def build_sfx(scenes, shots, timeline, D, path, subs=(), SR=44100):
    """synthetic, royalty-free fight sound: impact thuds at every landed punch, swing whooshes, crowd bed with swells."""
    rng = np.random.default_rng(7); n = int(D * SR) + SR; out = np.zeros(n, np.float32)
    def pink(m):
        w = rng.standard_normal(m).astype(np.float32); b = np.cumsum(w); b -= np.convolve(b, np.ones(400) / 400, "same"); return b / (np.abs(b).max() + 1e-6)
    def lp(x, k):  # crude one-pole low-pass
        y = np.empty_like(x); acc = 0.0
        for i in range(len(x)): acc += k * (x[i] - acc); y[i] = acc
        return y
    def thud(k, body):
        m = int(0.32 * SR); t = np.arange(m) / SR
        f0 = (62 if body else 85) + 40 * np.exp(-t * 30)
        tone = np.sin(2 * np.pi * np.cumsum(f0) / SR) * np.exp(-t * (14 if body else 20))
        snap = rng.standard_normal(m).astype(np.float32) * np.exp(-t * 90)
        slap = lp(snap, 0.35 if not body else 0.15)
        return (0.9 * tone + 0.55 * slap + 0.12 * snap) * min(1.3, 0.55 + 0.5 * k)
    def whoosh(dur=0.22, amp=0.25):
        m = int(dur * SR); t = np.arange(m) / SR; x = rng.standard_normal(m).astype(np.float32)
        env = np.sin(np.pi * t / dur) ** 2; k = 0.08 + 0.25 * env
        y = np.empty_like(x); acc = 0.0
        for i in range(m): acc += k[i] * (x[i] - acc); y[i] = acc
        return (x - y) * env * amp * 0.6 + y * env * amp
    def put(sig, t0):
        i = int(t0 * SR)
        if i < 0 or i >= n: return
        e = min(n, i + len(sig)); out[i:e] += sig[: e - i]
    crowd_gain = np.full(n, 0.05, np.float32)
    for k, (sc, sh) in enumerate(zip(scenes, shots)):
        if sc["kind"] == "video" or not getattr(sh, "marks", None): continue
        a, b = timeline[k]; seen = set()
        for fi, ms in enumerate(sh.marks):
            for m in ms:
                key = (m["lab"], round((fi / FPS) - m["age"], 2))
                if key in seen: continue
                seen.add(key); t0 = a + fi / FPS - m["age"]
                if t0 < a or t0 > b: continue
                put(whoosh(0.2 if m["hit"] else 0.28, 0.22 if m["hit"] else 0.3), t0 - 0.17)
                if m["hit"]:
                    put(thud(m.get("k", 1), m["lab"] == "JIGARGA"), t0)
                    if m.get("k", 1) >= 0.9:   # crowd reacts to the big ones
                        i0 = int(t0 * SR); L = int(1.6 * SR); env = np.sin(np.linspace(0, np.pi, L)) ** 2 * 0.16
                        crowd_gain[i0:i0 + L] += env[: max(0, min(L, n - i0))]
    crowd = lp(pink(n), 0.08) * crowd_gain * 1.3
    mix = out * 0.9 + crowd
    # duck everything under the voice: ~-10 dB while he talks, full level in the gaps
    g = np.ones(n, np.float32)
    for (s0, s1, _) in subs: g[max(0, int((s0 - 0.12) * SR)): int((s1 + 0.2) * SR)] = 0.32
    w = int(0.15 * SR); g = np.convolve(g, np.ones(w, np.float32) / w, "same")
    mix = mix * g
    mix = mix / (np.abs(mix).max() + 1e-6) * 0.7
    sf.write(path, mix[: int(D * SR)], SR)


def captions2(im, uz, en):
    """Uzbek line(s) in white with the English translation under it in smaller yellow, one dark box."""
    if not uz: return im
    d = ImageDraw.Draw(im); fu, fe = F(MONT, 42, 800), F(MONT, 34, 600)
    lu = wrap(uz, fu, 940, d); le = wrap(en, fe, 940, d) if en else []
    h = len(lu) * 54 + (12 + len(le) * 44 if le else 0); y1 = 1800; y0 = y1 - h
    box = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(box).rounded_rectangle([40, y0 - 26, W - 40, y1 + 22], radius=18, fill=(0, 0, 0, 165))
    im.alpha_composite(box); d = ImageDraw.Draw(im); y = y0 + 27
    for l in lu: d.text((W / 2, y), l, font=fu, fill=WHT + (255,), anchor="mm"); y += 54
    if le: y += 7
    for l in le: d.text((W / 2, y), l, font=fe, fill=(255, 205, 60, 255), anchor="mm"); y += 44
    return im


def follow_pill(im, t, x1=None, y=200, label="🔔 OBUNA BO'LING"):
    """small reminder pill under the handle; t = seconds since it appeared (3.2 s life)."""
    a = max(0.0, min(1.0, t / 0.25)) * max(0.0, min(1.0, (3.2 - t) / 0.35))
    if a <= 0: return
    d = ImageDraw.Draw(im); f = F(MONT, 30, 800); lab = "OBUNA BO'LING"
    w = d.textlength(lab, font=f) + 90; x1 = x1 or W - 50; x0 = x1 - w; sc = 1 + 0.06 * max(0, 1 - abs(t - 0.6) / 0.3)
    yy = y + (1 - a) * -20
    d.rounded_rectangle([x0, yy, x1, yy + 58 * sc], radius=29, fill=RED + (int(240 * a),))
    bx, by = x0 + 34, yy + 29 * sc   # little bell
    d.pieslice([bx - 13, by - 15, bx + 13, by + 13], 180, 360, fill=WHT + (int(255 * a),)); d.rectangle([bx - 13, by - 1, bx + 13, by + 7], fill=WHT + (int(255 * a),))
    d.ellipse([bx - 4, by + 8, bx + 4, by + 15], fill=WHT + (int(255 * a),))
    d.text((x0 + 60 + (w - 60) / 2 - 10, yy + 29 * sc), lab, font=f, fill=WHT + (int(255 * a),), anchor="mm")


def outro(im, t, od, cfg):
    im = shade(im); im.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 90))); d = ImageDraw.Draw(im)
    title(im, "BOSHQA CHEMPIONLAR HIKOYALARI UCHUN", "@BOXING_DADY", "@BOXING_DADY", RED, t, y=420)
    # follow button: pops in, gets tapped, turns to "followed"
    a = pop(t, 0.6, 0.3); tap = 2.6
    if a > 0:
        f = F(ANTON, 76); done = t > tap + 0.12
        lab = "OBUNA BO'LDINGIZ" if done else "OBUNA BO'LING"
        if done: f = F(ANTON, 64)
        w = 640; x0 = (W - w) / 2; y0 = 790; sc = 1 + (0.05 * math.sin((t - 0.6) * 6) if t < tap else 0) - (0.06 if tap < t < tap + 0.12 else 0)
        ww, hh = w * sc, 140 * sc; cx = W / 2
        d.rounded_rectangle([cx - ww / 2, y0 + (140 - hh) / 2, cx + ww / 2, y0 + (140 + hh) / 2], radius=70, fill=((255, 255, 255) if done else RED) + (int(250 * a),))
        if done:
            d.text((cx + 30, y0 + 70), lab, font=F(MONT, 50, 800), fill=RED + (255,), anchor="mm")
            tw_ = d.textlength(lab, font=F(MONT, 50, 800)); kx = cx + 30 - tw_ / 2 - 50
            d.line([(kx - 16, y0 + 70), (kx - 4, y0 + 84), (kx + 18, y0 + 54)], fill=RED + (255,), width=9, joint="curve")
        else: d.text((cx, y0 + 70), lab, font=f, fill=WHT + (int(255 * a),), anchor="mm")
        if tap <= t < tap + 0.6:   # tap ripple
            u = (t - tap) / 0.6; r = 40 + 160 * u
            d.ellipse([cx + 150 - r, y0 + 95 - r, cx + 150 + r, y0 + 95 + r], outline=WHT + (int(220 * (1 - u)),), width=6)
        if t < tap + 0.5:   # finger dot
            fx, fy = cx + 150 + 120 * max(0, 1 - (t - 1.6) / 1.0) if t < tap else cx + 150, y0 + 95 + 120 * max(0, 1 - (t - 1.6) / 1.0) if t < tap else y0 + 95
            if t > 1.4: d.ellipse([fx - 30, fy - 30, fx + 30, fy + 30], fill=(255, 255, 255, 170), outline=(0, 0, 0, 120), width=3)
    text(d, (W / 2, 1540), "LAYK · IZOH · SAQLASH", F(ANTON, 58), YEL, alpha=pop(t, 3.0), img=im)
    if cfg.get("uz") and t > 0.3: im = captions2(im, cfg["uz"], cfg.get("en", ""))
    return im


def main(spec_path, vdir, froot, out):
    spec = json.load(open(spec_path)); scenes = spec["scenes"]
    tim = json.load(open(spec["timing"])); timeline = tim["timeline"]; sub = tim["subs"]; D = tim["dur"]
    global EN; EN = json.load(open(spec["subs_en"])) if spec.get("subs_en") else []
    tmp = tempfile.mkdtemp()
    shots = []
    for i, sc in enumerate(scenes):
        if sc["kind"] == "video": shots.append(B.Vid(sc["src"], sc.get("start", 0), sc.get("dim", 0.6)))
        else: shots.append(Shot(os.path.join(froot, str(i))))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", f"{tmp}/v.mp4"], stdin=subprocess.PIPE)
    OUT = spec.get("outro"); od = OUT["dur"] if OUT else 0.0
    oshot = Shot(os.path.join(froot, str(OUT["shot"]))) if OUT else None
    nudges = spec.get("nudges", [])
    n = int((D + od) * FPS); k = 0
    lim = int(os.environ.get("ONLY_FRAMES", "0"))
    for fi in range(n):
        tt = fi / FPS
        if lim and fi % lim: continue
        if tt >= D:   # follow card
            im = outro(oshot.frame(tt - D), tt - D, od, OUT); d = ImageDraw.Draw(im)
            d.rectangle([0, H - 12, W, H], fill=RED + (255,))
            if lim: im.convert("RGB").save(f"{out}_f{fi:05d}.jpg", quality=85); continue
            p.stdin.write(im.convert("RGB").tobytes()); continue
        while k < len(timeline) - 1 and tt >= timeline[k][1]: k += 1
        a, b = timeline[k]; sc = scenes[k]; dur = b - a; lt = tt - a
        im = shots[k].frame(lt / dur, dur) if sc["kind"] == "video" else shots[k].frame(lt)
        im = shade(im)
        if sc["kind"] != "video": draw_marks(im, shots[k].marks_now())
        head(im, sc, lt, dur)
        PANELS[sc["kind"]](im, sc, lt, dur)
        if lt < 0.1 and k > 0:
            im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - lt / 0.1)))))
        ci = next((i for i, (s0, s1, s) in enumerate(sub) if s0 - 0.05 <= tt < s1 + 0.25), None)
        if ci is None: pass
        elif EN: im = captions2(im, sub[ci][2], EN[ci] if ci < len(EN) else "")
        else: im = B.captions(im, sub[ci][2], tt)
        d = ImageDraw.Draw(im)
        d.rectangle([0, H - 12, W * tt / D, H], fill=RED + (255,))
        d.text((W - 60, 150), "@BOXING_DADY", font=F(MONT, 28, 800), fill=(255, 255, 255, 150), anchor="rm")
        for t0n in nudges:
            if t0n <= tt < t0n + 3.2: follow_pill(im, tt - t0n)
        if lim: im.convert("RGB").save(f"{out}_f{fi:05d}.jpg", quality=85); continue
        p.stdin.write(im.convert("RGB").tobytes())
        if fi % 600 == 0: print(f"frame {fi}/{n}", flush=True)
    p.stdin.close(); p.wait()
    if lim: return
    # audio: rebuild voice track exactly like breakdown.py, then mix boom + whooshes
    voice = f"{tmp}/voice.wav"   # same voice track as breakdown.py (same spec, same timing)
    os.environ.update(TIMING_ONLY="1", VOICE_OUT=voice)
    B.main(spec["voice_spec"], vdir, f"{tmp}/x.mp4")
    for k_ in ("TIMING_ONLY", "VOICE_OUT"): os.environ.pop(k_)
    whoosh, boom = f"{tmp}/wh.wav", f"{tmp}/bm.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.6:c=pink:a=0.5:r=44100", "-af", "bandpass=f=1600:w=1400,afade=t=in:d=0.4:curve=exp,afade=t=out:st=0.4:d=0.2,volume=0.5", whoosh], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "aevalsrc='0.9*sin(2*PI*(40+80*exp(-9*t))*t)*exp(-3*t)':s=44100:d=1.6", "-af", "lowpass=f=800,volume=0.8", boom], check=True)
    sfx = f"{tmp}/sfx.wav"; build_sfx(scenes, shots, timeline, D, sfx, sub)
    inputs = ["-i", voice, "-i", boom, "-i", sfx]; fc = "[2]adelay=0|0[b0];[3]volume=0.55[fx];"; mix = "[1][b0][fx]"; idx = 4
    for (s0, _) in timeline[1:]:
        ms = max(0, int((s0 - 0.35) * 1000)); inputs += ["-i", whoosh]; fc += f"[{idx}]adelay={ms}|{ms},volume=0.6[w{idx}];"; mix += f"[w{idx}]"; idx += 1
    if OUT:
        ms = int((D + OUT.get("voice_at", 0.35)) * 1000); inputs += ["-i", OUT["wav"]]; fc += f"[{idx}]aresample=44100,volume={OUT.get('gain', 1.0)},adelay={ms}|{ms}[ov];"; mix += "[ov]"; idx += 1
        ms = int((D + 2.6) * 1000); inputs += ["-i", whoosh]; fc += f"[{idx}]adelay={ms}|{ms},volume=0.5[tp];"; mix += "[tp]"; idx += 1
    fc += f"{mix}amix=inputs={idx - 1}:normalize=0:duration=longest,atrim=0:{D + od:.3f},loudnorm=I=-15:TP=-1.5[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/v.mp4"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("done", D)


if __name__ == "__main__":
    main(*sys.argv[1:5])
