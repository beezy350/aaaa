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
  layout      "classic" (default, the design above) | "scoreboard" | "breaking"

layout "scoreboard" (fight RESULTS; owner approved Dec 27 2026):
  header       default "JANG NATIJASI"
  winner_short / loser_short   big names, e.g. "KEMERON" / "MEYER"
  winner_record / loser_record e.g. "24-1" / "22-4" (optional)
  scores       list of judges' cards, e.g. ["97-93","96-94","96-94"]  (decisions)
  result       instead of scores for stoppages, e.g. "KO · 4-RAUND · 2:13"
  result_label default "HAKAMLAR HISOBI" (with scores) / "QANDAY TUGADI" (with result)
  facts        up to 2 short lines (2nd one is yellow)
  draw         true for a draw: both tags read "DURRANG"
layout "breaking" (shock news: upsets, KOs, records; owner approved Dec 27 2026):
  tape         default "SHOSHILINCH"
  big          one huge number/short stat, e.g. "3 / 3", "12-3", "2:59"
  headline     one line under it
  sub          one smaller grey line (optional)
  facts        up to 2 short centred lines (optional)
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


RED = (225, 30, 45, 255); BLK = (12, 12, 14, 255)


def load_bg(s, dark=1.0, blur=0):
    im = Image.new("RGB", (W, H), (14, 14, 16))
    if s.get("photo"):
        ph = Image.open(s["photo"]).convert("RGB")
        r = max(W / ph.width, H / ph.height)
        ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
        x, y = (ph.width - W) // 2, (ph.height - H) // 2
        im = ph.crop((x, y, x + W, y + H))
        if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
        im = ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.8)).enhance(dark)
    return im.convert("RGBA")


def ctext(d, y, t, f, fill):
    d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=fill)


def footer_row(d, s):
    bf = font(MONT, 28, 700)
    if s.get("footer"):
        d.text((60, H - 70), s["footer"], font=bf, fill=GREY)
    h = "@BOXING_DADY"
    d.text((W - 60 - d.textlength(h, font=bf), H - 70), h, font=bf, fill=YEL)


def scoreboard(s, out):
    im = load_bg(s, 0.35, 6); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rectangle((0, 0, W, 120), fill=YEL)
    d.rectangle((0, 170, W // 2 - 4, 760), fill=(255, 196, 0, 40))
    d.rectangle((W // 2 + 4, 170, W, 760), fill=(255, 255, 255, 18))
    im.alpha_composite(ov); d = ImageDraw.Draw(im)
    hd = s.get("header", "JANG NATIJASI")
    ctext(d, 22, hd, fit(d, hd, ANTON, 70, W - 120), BLK)
    draw = s.get("draw")
    for x, name, rec, win in [(W // 4, s["winner_short"], s.get("winner_record"), True),
                              (3 * W // 4, s["loser_short"], s.get("loser_record"), False)]:
        f = fit(d, name, ANTON, 120, 380)
        d.text((x - d.textlength(name, font=f) / 2, 450 - f.size), name, font=f, fill=YEL if (win or draw) else WHT)
        if rec:
            f2 = font(MONT, 44, 800); d.text((x - d.textlength(rec, font=f2) / 2, 490), rec, font=f2, fill=GREY)
        tag = "DURRANG" if draw else ("G'OLIB" if win else "MAG'LUB")
        hi = win or draw
        f3 = font(MONT, 36, 900); tw = d.textlength(tag, font=f3)
        d.rounded_rectangle((x - tw / 2 - 24, 590, x + tw / 2 + 24, 650), 10, fill=YEL if hi else (70, 70, 70, 255))
        d.text((x - tw / 2, 597), tag, font=f3, fill=BLK if hi else WHT)
    d.ellipse((W // 2 - 70, 395, W // 2 + 70, 535), fill=RED)
    ctext(d, 418, "VS", font(ANTON, 76), WHT)
    sc = s.get("scores") or []
    if sc:
        ctext(d, 800, s.get("result_label", "HAKAMLAR HISOBI"), font(MONT, 34, 800), GREY)
        n = min(len(sc), 3); bw = (W - 150 - (n - 1) * 30) // n
        for i, t in enumerate(sc[:3]):
            x0 = 75 + i * (bw + 30)
            d.rounded_rectangle((x0, 860, x0 + bw, 1010), 18, outline=YEL, width=5, fill=(0, 0, 0, 255))
            f = fit(d, t, ANTON, 86, bw - 30)
            d.text((x0 + bw / 2 - d.textlength(t, font=f) / 2, 935 - f.size * 0.62), t, font=f, fill=WHT)
    elif s.get("result"):
        ctext(d, 800, s.get("result_label", "QANDAY TUGADI"), font(MONT, 34, 800), GREY)
        d.rounded_rectangle((75, 860, W - 75, 1010), 18, outline=YEL, width=5, fill=(0, 0, 0, 255))
        f = fit(d, s["result"], ANTON, 86, W - 210)
        ctext(d, 935 - f.size * 0.62, s["result"], f, WHT)
    for i, line in enumerate(s.get("facts", [])[:2]):
        ctext(d, 1060 + i * 60, line, fit(d, line, MONT, 40, W - 120, 700), YEL if i else WHT)
    footer_row(d, s)
    im.convert("RGB").save(out, quality=92)


def breaking(s, out):
    im = load_bg(s, 0.5)
    tape_txt = s.get("tape", "SHOSHILINCH")
    tape = Image.new("RGBA", (1500, 110), RED); td = ImageDraw.Draw(tape)
    td.text((20, 14), "  ·  ".join([tape_txt] * 6), font=font(ANTON, 70), fill=WHT)
    tape = tape.rotate(-6, expand=True, resample=Image.BICUBIC)
    g = Image.new("L", (1, H))
    for y in range(H): g.putpixel((0, y), int(240 * min(1, max(0, (y - 380) / 450))))
    shade = Image.new("RGBA", (W, H), BLK); shade.putalpha(g.resize((W, H)))
    im.alpha_composite(shade)
    im.paste(tape, (-200, 90), tape)
    d = ImageDraw.Draw(im)
    bf = fit(d, s["big"], ANTON, 330, W - 140)
    ctext(d, 720 - bf.size * 1.18, s["big"], bf, YEL)
    hf = fit(d, s["headline"], ANTON, 100, W - 120)
    ctext(d, 730, s["headline"], hf, WHT)
    y = 730 + int(hf.size * 1.3) + 10
    if s.get("sub"):
        sf = fit(d, s["sub"], MONT, 40, W - 120, 600); ctext(d, y, s["sub"], sf, GREY); y += 60
    d.rectangle((W // 2 - 60, y + 20, W // 2 + 60, y + 28), fill=YEL); y += 70
    for line in s.get("facts", [])[:2]:
        ctext(d, y, line, fit(d, line, MONT, 46, W - 120, 800), WHT); y += 70
    footer_row(d, s)
    im.convert("RGB").save(out, quality=92)


def main(spec_path, out):
    s = json.load(open(spec_path))
    lay = s.get("layout", "classic")
    if lay == "scoreboard": return scoreboard(s, out)
    if lay == "breaking": return breaking(s, out)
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
