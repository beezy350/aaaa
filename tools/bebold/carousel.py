#!/usr/bin/env python3
"""Be Bold TikTok carousel renderer (1080x1920), two house styles.

python3 carousel.py spec.json out_dir
spec: {"style": "ink" | "engraving", "slides": [
   {"img": "path.png", "label": "I · GI · RIGHTEOUSNESS", "title": "Do what's right, even when no one is watching.",
    "accent": ["no one"], "sub": "italic line", "body": ["line", ...], "kicker": "bold italic line", "src": "— The Prince, ch. 12"}, ...]}
ink: Japanese/Chinese sumi-e look (image fades into cream paper, Lora headline with red accent words, BE BOLD stamp).
engraving: Machiavelli look (framed engraving, Playfair caps headline, Lora body, page counter).
Fonts: Lora (system google-fonts), Playfair Display + Oswald from npm @fontsource (FONTS env = node_modules/@fontsource dir).
"""
import json, os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1080, 1920
GF = "/usr/share/fonts/truetype/google-fonts/"
FS = os.environ.get("FONTS", "/home/claude/bbfonts/node_modules/@fontsource")
PAPER = (236, 230, 218); INK = (38, 34, 31); GREY = (96, 89, 82); RED = (168, 40, 34)
_c = {}


def font(kind, size):
    k = (kind, size)
    if k in _c: return _c[k]
    if kind.startswith("lora"):
        path = GF + ("Lora-Italic-Variable.ttf" if "it" in kind else "Lora-Variable.ttf")
        f = ImageFont.truetype(path, size)
        w = {"lora": 400, "lora_semi": 600, "lora_bold": 700, "lora_it": 400, "lora_boldit": 700}[kind]
        try: f.set_variation_by_axes([w])
        except Exception: pass
    elif kind.startswith("play"):
        wt = {"play900": 900, "play800": 800, "play700": 700}[kind]
        f = ImageFont.truetype(f"{FS}/playfair-display/files/playfair-display-latin-{wt}-normal.woff", size)
    else:
        f = ImageFont.truetype(f"{FS}/oswald/files/oswald-latin-500-normal.woff", size)
    _c[k] = f; return f


def paper():
    rng = np.random.default_rng(3)
    a = np.ones((H, W, 3), np.float32) * np.array(PAPER, np.float32)
    n = rng.normal(0, 4.0, (H // 4, W // 4, 1)).astype(np.float32)
    n = np.array(Image.fromarray(np.clip(n + 128, 0, 255).astype(np.uint8)[:, :, 0]).resize((W, H), Image.BICUBIC), np.float32)[:, :, None] - 128
    a += n * 0.8
    y, x = np.mgrid[0:H, 0:W]; v = ((x - W / 2) / (W * 0.75)) ** 2 + ((y - H / 2) / (H * 0.75)) ** 2
    a *= (1 - 0.10 * np.clip(v, 0, 1))[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def wrap(d, words_text, f, maxw, balance=True):
    """greedy wrap, then rebalanced so the last line is not a lonely word."""
    g = _wrap(d, words_text, f, maxw)
    if not balance or len(g) < 2: return g
    lo, hi = maxw * 0.5, maxw
    for _ in range(18):
        mid = (lo + hi) / 2
        if len(_wrap(d, words_text, f, mid)) > len(g): lo = mid
        else: hi = mid
    return _wrap(d, words_text, f, hi)


def _wrap(d, words_text, f, maxw):
    out, cur = [], ""
    for w in words_text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: out.append(cur); cur = w
    if cur: out.append(cur)
    return out


def rich_line(d, y, line, f, accents, base, acc, cx=W / 2):
    """centered line where accent phrases are coloured."""
    spans = []; low = line
    i = 0
    marks = [False] * len(line)
    for a in accents:
        s = low.lower().find(a.lower())
        while s != -1:
            for j in range(s, s + len(a)): marks[j] = True
            s = low.lower().find(a.lower(), s + 1)
    cur, cm = "", None
    for ch, m in zip(line, marks):
        if cm is None or m == cm: cur += ch; cm = m
        else: spans.append((cur, cm)); cur, cm = ch, m
    if cur: spans.append((cur, cm))
    tw = sum(d.textlength(s, font=f) for s, _ in spans); x = cx - tw / 2
    for s, m in spans:
        d.text((x, y), s, font=f, fill=acc if m else base, anchor="ls"); x += d.textlength(s, font=f)


def accent_lines(title, accents, f, d, maxw):
    """wrap, keeping each accent phrase on one line where possible."""
    return wrap(d, title, f, maxw)


def ink_slide(s, idx, n):
    im = paper()
    art = Image.open(s["img"]).convert("RGB")
    r = W / art.width; art = art.resize((W, int(art.height * r)), Image.LANCZOS)
    top = s.get("img_y", 0); hmax = s.get("img_h", 1200)
    art = art.crop((0, 0, W, min(art.height, hmax)))
    # multiply onto paper with soft fade at bottom and sides
    mask = Image.new("L", art.size, 255); md = np.array(mask, np.float32)
    hh = art.height; yy = np.arange(hh)[:, None]; xx = np.arange(W)[None, :]
    fy = np.clip((hh - yy) / 260, 0, 1); fx = np.clip(np.minimum(xx, W - xx) / 90, 0, 1)
    m = (fy * fx * 255).astype(np.uint8)
    base = im.crop((0, top, W, top + hh))
    mult = ImageChops.multiply(base, Image.fromarray(np.clip(np.array(art, np.float32) * 1.06 + 8, 0, 255).astype(np.uint8)))
    im.paste(Image.composite(mult, base, Image.fromarray(m)), (0, top))
    d = ImageDraw.Draw(im)
    y = s.get("text_y", 1290)
    if s.get("label"):
        d.text((W / 2, y), s["label"].upper(), font=font("oswald", 32), fill=RED, anchor="ms"); y += 78
    ft = font("lora_semi", s.get("size", 76)); lines = wrap(d, s["title"], ft, 900)
    # accent marks per word of the whole title, so a phrase split over two lines stays red
    words = s["title"].split(); flags = [False] * len(words); low = [w.lower() for w in words]
    for a in s.get("accent", []):
        aw = a.lower().split()
        for i in range(len(words) - len(aw) + 1):
            if low[i:i + len(aw)] == aw:
                for j in range(i, i + len(aw)): flags[j] = True
    k = 0
    for ln in lines:
        lw = ln.split(); fl = flags[k:k + len(lw)]; k += len(lw)
        tw = d.textlength(ln, font=ft); x = W / 2 - tw / 2; sp = d.textlength(" ", font=ft)
        for w_, f_ in zip(lw, fl):
            d.text((x, y + 60), w_, font=ft, fill=RED if f_ else INK, anchor="ls"); x += d.textlength(w_, font=ft) + sp
        y += int(ft.size * 1.2)
    if s.get("sub"):
        fs_ = font("lora_it", 40)
        for ln in wrap(d, s["sub"], fs_, 900):
            d.text((W / 2, y + 70), ln, font=fs_, fill=GREY, anchor="ms"); y += 52
    # BE BOLD stamp
    sf = font("oswald", 26); tw = d.textlength("BE BOLD", font=sf) + 34
    d.rectangle([(W - tw) / 2, 1812, (W + tw) / 2, 1852], outline=RED, width=3)
    d.text((W / 2, 1841), "BE BOLD", font=sf, fill=RED, anchor="ms")
    return im


def eng_slide(s, idx, n):
    im = paper(); d = ImageDraw.Draw(im)
    art = Image.open(s["img"]).convert("RGB")
    if idx == 0:   # cover: big image with a thin frame, giant caps headline
        bw, bh = 960, 1110; art = fit(art, bw, bh); x0 = (W - bw) // 2; y0 = 70
        im.paste(art, (x0, y0)); d.rectangle([x0 - 2, y0 - 2, x0 + bw + 1, y0 + bh + 1], outline=INK, width=3)
        sizes = s.get("sizes"); lines = s["title_lines"]; fs_ = []
        for i, ln in enumerate(lines):
            f = font("play900", sizes[i] if sizes else 108)
            while d.textlength(ln, font=f) > 980: f = font("play900", f.size - 4)
            fs_.append(f)
        block = sum(int(f.size * 1.08) for f in fs_) + (70 if s.get("sub") else 0)
        y = y0 + bh + max(60, (1880 - (y0 + bh) - block) // 2)
        for ln, f in zip(lines, fs_):
            y += int(f.size * 1.08); d.text((W / 2, y - int(f.size * 0.2)), ln, font=f, fill=INK, anchor="ms")
        if s.get("sub"): d.text((W / 2, y + 60), s["sub"], font=font("lora_it", 34), fill=GREY, anchor="ms")
        return im
    d.text((W - 70, 70), f"{idx + 1} / {n}", font=font("lora", 26), fill=GREY, anchor="rs")
    bw, bh = 860, 1000; art = fit(art, bw, bh); x0 = (W - bw) // 2; y0 = 110
    im.paste(art, (x0, y0)); d.rectangle([x0 - 10, y0 - 10, x0 + bw + 9, y0 + bh + 9], outline=INK, width=2)
    d.rectangle([x0 - 3, y0 - 3, x0 + bw + 2, y0 + bh + 2], outline=INK, width=2)
    y = y0 + bh + 120
    f = font("play800", s.get("size", 68))
    for ln in wrap(d, s["title"].upper(), f, 960):
        d.text((W / 2, y), ln, font=f, fill=INK, anchor="ms"); y += int(f.size * 1.15)
    y += 30
    fb = font("lora", 42)
    for ln in s.get("body", []):
        for l2 in wrap(d, ln, fb, 880): d.text((W / 2, y), l2, font=fb, fill=INK, anchor="ms"); y += 56
    if s.get("kicker"):
        fk = font("lora_boldit", 42)
        for l2 in wrap(d, s["kicker"], fk, 880): d.text((W / 2, y), l2, font=fk, fill=INK, anchor="ms"); y += 56
    if s.get("src"): d.text((W / 2, y + 40), s["src"], font=font("lora_it", 28), fill=GREY, anchor="ms")
    return im


def fit(img, w, h):
    r = max(w / img.width, h / img.height); img = img.resize((int(img.width * r + 1), int(img.height * r + 1)), Image.LANCZOS)
    x = (img.width - w) // 2; y = (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def main(spec_path, out):
    spec = json.load(open(spec_path)); os.makedirs(out, exist_ok=True)
    base = os.path.dirname(os.path.abspath(spec_path)); n = len(spec["slides"])
    for i, s in enumerate(spec["slides"]):
        if not os.path.isabs(s["img"]): s["img"] = os.path.join(base, s["img"])
        im = (ink_slide if spec["style"] == "ink" else eng_slide)(s, i, n)
        im.convert("RGB").save(os.path.join(out, f"slide_{i + 1:02d}.jpg"), quality=92)
    print(out, n)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
