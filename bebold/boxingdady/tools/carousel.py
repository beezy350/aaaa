#!/usr/bin/env python3
"""Boxing Dady carousel slides (1080x1350), same look as newscard.py.

Usage: python3 -I carousel.py spec.json out_dir
Writes out_dir/s01.jpg, s02.jpg, ...

spec.json:
{
  "series": "AFSONAVIY JANG",            # yellow label on every slide
  "subtitle": "TAYSON vs BERBIK · 1986",  # white text next to the label
  "slides": [
    {"bg": "../../assets/bg1.jpg", "focus": "center",
     "kind": "cover" | "body" | "end",
     "big": "5:35",                       # optional huge yellow stat/number
     "headline": "...",                   # Anton, wraps to max 3 lines
     "body": ["line", "line"],            # Montserrat, each item wraps
     "quote": "...", "quote_by": "..."}   # optional quote block
  ]
}
Every slide gets a page counter (2/7) and @BOXING_DADY in the footer.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
W, H = 1080, 1350
M = 60
YEL = (255, 196, 0, 255); WHT = (255, 255, 255, 255); GREY = (200, 200, 200, 255)
DARK = (15, 15, 15, 255)


def font(p, s, w=None):
    f = ImageFont.truetype(p, s)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f


def wrap(d, txt, f, maxw):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def background(path, focus, strength):
    im = Image.new("RGBA", (W, H), (14, 14, 16, 255))
    if path:
        ph = Image.open(path).convert("RGB")
        r = max(W / ph.width, H / ph.height)
        ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
        x = (ph.width - W) // 2
        y = 0 if focus == "top" else (ph.height - H) // 2
        ph = ph.crop((x, y, x + W, y + H))
        ph = ImageEnhance.Contrast(ImageEnhance.Color(ph).enhance(0.8)).enhance(1.1)
        im.paste(ph.convert("RGBA"))
    # overall dim + bottom gradient so text always reads
    g = Image.new("L", (1, H))
    for y in range(H):
        base = strength
        grad = int(240 * min(1, max(0, (y - 300) / 600)) ** 0.9)
        g.putpixel((0, y), max(base, grad))
    shade = Image.new("RGBA", (W, H), (10, 10, 12, 255)); shade.putalpha(g.resize((W, H)))
    im.alpha_composite(shade)
    return im


def render(spec, sl, idx, total, out):
    kind = sl.get("kind", "body")
    im = background(sl.get("bg"), sl.get("focus", "center"), 90 if kind == "cover" else 150)
    d = ImageDraw.Draw(im)

    # top label row
    kf = font(MONT, 32, 800)
    k = spec.get("series", "AFSONAVIY JANG")
    kw = d.textlength(k, font=kf)
    d.rounded_rectangle([M, 60, M + kw + 44, 116], radius=10, fill=YEL)
    d.text((M + 22, 67), k, font=kf, fill=DARK)
    if spec.get("subtitle"):
        sf = font(MONT, 30, 700)
        d.text((M + kw + 64, 70), spec["subtitle"], font=sf, fill=WHT)

    maxw = W - 2 * M
    # measure content block, then place it so it ends above the footer
    blocks = []
    if sl.get("big"):
        bf = font(ANTON, 260 if kind == "cover" else 200)
        blocks.append(("big", sl["big"], bf, YEL, int(bf.size * 1.14)))
    if sl.get("headline"):
        hs = 130 if kind == "cover" else 96
        while True:
            hf = font(ANTON, hs)
            lines = wrap(d, sl["headline"], hf, maxw)
            if len(lines) <= 3 and all(d.textlength(l, font=hf) <= maxw for l in lines):
                break
            hs -= 6
        for i, l in enumerate(lines):
            col = YEL if (kind != "cover" or i == len(lines) - 1) and not sl.get("big") else WHT
            if kind == "cover" and not sl.get("big"):
                col = YEL if i == len(lines) - 1 else WHT
            blocks.append(("h", l, hf, col, int(hf.size * 1.0)))
        blocks.append(("gap", None, None, None, int(hf.size * 0.25) + 34))
    if sl.get("body"):
        blocks.append(("bar", None, None, None, 34))
        bfnt = font(MONT, 38 if kind != "cover" else 40, 600)
        for item in sl["body"]:
            for j, l in enumerate(wrap(d, item, bfnt, maxw - 30)):
                blocks.append(("b", ("• " if j == 0 else "   ") + l if kind == "body" else l,
                               bfnt, WHT, int(bfnt.size * 1.38)))
            blocks.append(("gap", None, None, None, 10))
    if sl.get("quote"):
        qf = font(MONT, 40, 700)
        blocks.append(("gap", None, None, None, 16))
        for l in wrap(d, "“" + sl["quote"] + "”", qf, maxw - 40):
            blocks.append(("q", l, qf, YEL, int(qf.size * 1.35)))
        if sl.get("quote_by"):
            blocks.append(("qb", "— " + sl["quote_by"], font(MONT, 30, 600), GREY, 50))
    if sl.get("cta"):
        blocks.append(("gap", None, None, None, 30))
        blocks.append(("cta", sl["cta"], font(MONT, 40, 800), DARK, 90))

    total_h = sum(b[4] for b in blocks)
    bottom = H - 130
    y = max(200, bottom - total_h) if kind != "cover" else max(200, bottom - total_h - 20)
    for typ, txt, f, col, h in blocks:
        if typ == "bar":
            d.rectangle([M, y + 4, M + 140, y + 10], fill=YEL)
        elif typ == "cta":
            tw = d.textlength(txt, font=f)
            d.rounded_rectangle([M, y, M + tw + 48, y + 72], radius=12, fill=YEL)
            d.text((M + 24, y + 12), txt, font=f, fill=col)
        elif txt is not None:
            x = M + (20 if typ in ("q", "qb") else 0)
            d.text((x, y), txt, font=f, fill=col)
        y += h
    if any(b[0] == "q" for b in blocks):
        pass

    ff = font(MONT, 28, 700)
    d.text((M, H - 70), f"{idx}/{total}", font=ff, fill=GREY)
    if kind == "cover":
        sw = "SURING  →"
        d.text((W // 2 - d.textlength(sw, font=ff) // 2, H - 70), sw, font=ff, fill=WHT)
    h = "@BOXING_DADY"
    d.text((W - M - d.textlength(h, font=ff), H - 70), h, font=ff, fill=YEL)
    if y > H - 100:
        print(f"WARNING slide {idx}: content overflows footer (y={y})")
    im.convert("RGB").save(out, quality=92)


def main(spec_path, out_dir):
    spec = json.load(open(spec_path))
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.dirname(os.path.abspath(spec_path))
    n = len(spec["slides"])
    for i, sl in enumerate(spec["slides"], 1):
        if sl.get("bg") and not os.path.isabs(sl["bg"]):
            sl["bg"] = os.path.join(base, sl["bg"])
        render(spec, sl, i, n, os.path.join(out_dir, f"s{i:02d}.jpg"))
    print(f"wrote {n} slides to {out_dir}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
