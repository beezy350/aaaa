#!/usr/bin/env python3
"""Boxing Dady news card (1080x1350, Instagram 4:5).

Usage: python3 -I newscard.py spec.json out.jpg

spec.json keys (all text in Latin Uzbek, ASCII apostrophe '):
  kicker      e.g. "BOKS YANGILIKLARI"          (small yellow label, top)
  date        e.g. "14-DEKABR"                    (next to the kicker)
  headline    e.g. "BIVOL YUTDI"                  (big, 1 line, <= 14 chars works best)
  winner      e.g. "DMITRIY BIVOL"
  loser       e.g. "KALLUM SMIT"
  method      e.g. "HAKAMLAR QARORI (BIRDAM)"
  scores      e.g. "119-109 · 119-109 · 118-110"  (optional)
  facts       list of 2-4 short lines             (optional)
  footer      e.g. "YEKATERINBURG · 12-DEKABR"    (optional)
  photo       path to a background photo with a free licence (optional)
  photo_focus "top" | "center" (optional, default "top")
"""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
W, H = 1080, 1350
YEL = (255, 196, 0, 255); WHT = (255, 255, 255, 255); GREY = (200, 200, 200, 255)


def font(p, s, w=None):
    f = ImageFont.truetype(p, s)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f


def fit(d, txt, path, size, maxw, w=None):
    while size > 20:
        f = font(path, size, w)
        if d.textlength(txt, font=f) <= maxw:
            return f
        size -= 4
    return font(path, size, w)


def main(spec_path, out):
    s = json.load(open(spec_path))
    im = Image.new("RGBA", (W, H), (14, 14, 16, 255))
    if s.get("photo"):
        ph = Image.open(s["photo"]).convert("RGB")
        r = max(W / ph.width, H / ph.height)
        ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
        x = (ph.width - W) // 2
        y = 0 if s.get("photo_focus", "top") == "top" else (ph.height - H) // 2
        ph = ph.crop((x, y, x + W, y + H))
        ph = ImageEnhance.Contrast(ImageEnhance.Color(ph).enhance(0.85)).enhance(1.1)
        im.paste(ph.convert("RGBA"))
    # dark gradient from mid to bottom so text always reads
    g = Image.new("L", (1, H))
    for y in range(H):
        g.putpixel((0, y), int(235 * min(1, max(0, (y - 380) / 520)) ** 0.9))
    shade = Image.new("RGBA", (W, H), (10, 10, 12, 255)); shade.putalpha(g.resize((W, H)))
    im.alpha_composite(shade)
    top = Image.new("L", (1, H))
    for y in range(H):
        top.putpixel((0, y), int(150 * max(0, 1 - y / 260)))
    shade2 = Image.new("RGBA", (W, H), (0, 0, 0, 255)); shade2.putalpha(top.resize((W, H)))
    im.alpha_composite(shade2)
    d = ImageDraw.Draw(im)

    # kicker row
    kf = font(MONT, 34, 800)
    k = s.get("kicker", "BOKS YANGILIKLARI")
    kw = d.textlength(k, font=kf)
    d.rounded_rectangle([60, 60, 60 + kw + 44, 118], radius=10, fill=YEL)
    d.text((82, 68), k, font=kf, fill=(15, 15, 15, 255))
    if s.get("date"):
        d.text((60 + kw + 64, 68), s["date"], font=kf, fill=WHT)

    y = 610
    hf = fit(d, s["headline"], ANTON, 170, W - 120)
    d.text((60, y), s["headline"], font=hf, fill=YEL)
    y += hf.size + 40
    vs = f"{s['winner']}  vs  {s['loser']}" if s.get("loser") else s["winner"]
    vf = fit(d, vs, MONT, 46, W - 120, 800)
    d.text((60, y), vs, font=vf, fill=WHT)
    y += vf.size + 22
    if s.get("method"):
        mf = font(MONT, 34, 600)
        d.text((60, y), s["method"], font=mf, fill=GREY); y += 50
    if s.get("scores"):
        sf = font(ANTON, 64)
        d.text((60, y), s["scores"], font=sf, fill=WHT); y += 90
    d.rectangle([60, y, 200, y + 6], fill=YEL); y += 28
    ff = font(MONT, 32, 600)
    for line in s.get("facts", [])[:4]:
        d.text((60, y), "• " + line, font=ff, fill=WHT); y += 46
    bf = font(MONT, 28, 700)
    if s.get("footer"):
        d.text((60, H - 70), s["footer"], font=bf, fill=GREY)
    h = "@BOXING_DADY"
    d.text((W - 60 - d.textlength(h, font=bf), H - 70), h, font=bf, fill=YEL)
    im.convert("RGB").save(out, quality=92)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
