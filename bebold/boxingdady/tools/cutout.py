#!/usr/bin/env python3
"""Boxing Dady: cut a boxer out of a FREE Wikimedia Commons photo for the news cards.
Owner approved Dec 27 2026 (only free-licence photos, never agency/TV/Instagram photos, even edited).

Usage: python3 -I cutout.py <commons_dir> <file e.g. c00.jpg> <out.png> --fighter "Israil Madrimov"
  <commons_dir> = bebold/raw/commons/<job> made by the fetch-commons workflow (has meta.json).
Writes out.png (transparent cutout, cropped to the person) and out.credit.txt (credit line for the
card and the caption). Exits with an error and writes nothing if the photo fails a safety check.

Automatic checks: licence is CC0 / public domain / CC BY / CC BY-SA; author is known and is not an
agency, broadcaster, promoter or the fighter himself (likely a press photo); the Commons page is not
tagged for deletion or copyright problems (checked by fetch_commons.py, flag "problem"); not a
stamp/logo/poster/screenshot; at least 400 px tall.
The visual check is still yours (Read the cutout at full size): ONE person only, it is really the
fighter, face clearly visible, no politicians or political events/flags, no big brand logos, no
extra heads or arms from people behind. If any fails, pick another photo or use no photo.
Needs: pip install --break-system-packages rembg onnxruntime (model u2net_human_seg downloads once).
"""
import json, os, re, sys

BAD_AUTHOR = re.compile(r"getty|associated press|\bap\b|reuters|afp|epa|press|photo agency|matchroom|top ?rank|"
                        r"queensberry|golden boy|premier boxing|\bpbc\b|dazn|espn|showtime|sky ?sports|\btv\b|"
                        r"channel|broadcast|promotions?\b|unknown|anonymous|not provided|"
                        r"president|government|ministry|minist|kremlin|white house|parliament|embassy|cabinet|"
                        r"\u5185\u95a3|\u5b98\u90b8|\u043f\u0440\u0435\u0437\u0438\u0434\u0435\u043d\u0442", re.I)  # no politics (owner, Dec 24)
BAD_TITLE = re.compile(r"stamp|logo|poster|screenshot|screen ?shot|banknote|coin|signature|autograph|"
                       r"cover|flyer|ticket|belts?\b|\btitles?\b|medals?\b|trophy|"
                       r"president|minister|zelensk|putin|mirziyoyev|kremlin|parliament|meeting with|award|ceremony", re.I)
OK_LIC = re.compile(r"^(cc0|public domain|pd\b|cc by(-sa)? [0-9.]+)", re.I)


def fail(msg):
    print("REJECTED:", msg); sys.exit(2)


def main():
    a = sys.argv[1:]
    if len(a) < 5 or a[3] != "--fighter":
        print(__doc__); sys.exit(1)
    cdir, fname, out, fighter = a[0], a[1], a[2], a[4]
    rows = json.load(open(os.path.join(cdir, "meta.json")))
    m = next((r for r in rows if r.get("file") == fname), None)
    if not m: fail(f"{fname} not in meta.json")
    lic, author, title = m.get("license", ""), (m.get("author") or "").strip(), m.get("title", "")
    if not OK_LIC.match(lic): fail(f"licence '{lic}' is not free")
    if not author: fail("no author recorded")
    if BAD_AUTHOR.search(author): fail(f"author '{author}' is blocked (agency, broadcaster, promoter or government source)")
    parts = [p for p in re.split(r"\W+", fighter.lower()) if len(p) > 2]
    if parts and all(p in author.lower() for p in parts[-1:]):
        fail(f"author '{author}' is the fighter himself (likely a press photo)")
    if BAD_TITLE.search(title): fail(f"title '{title}' is not a photo of the fighter")
    if m.get("problem"): fail(f"Commons page has a problem tag: {m['problem']}")

    from PIL import Image
    import numpy as np
    from scipy import ndimage
    im = Image.open(os.path.join(cdir, fname)).convert("RGB")
    if im.height < 400: fail(f"too small ({im.width}x{im.height})")
    from rembg import remove, new_session
    cut = remove(im, session=new_session("u2net_human_seg")).convert("RGBA")
    al = np.array(cut.split()[3])
    lab, n = ndimage.label(al > 40)
    if n == 0: fail("no person found")
    sizes = ndimage.sum(np.ones_like(al), lab, range(1, n + 1))
    keep = lab == (1 + int(np.argmax(sizes)))          # largest blob = the fighter; drops stray bits
    al = np.where(ndimage.binary_dilation(keep, iterations=3), al, 0).astype("uint8")
    cut.putalpha(Image.fromarray(al))
    cut = cut.crop(cut.getbbox())
    if cut.height < 300 or cut.height < 0.8 * cut.width:
        fail(f"person too small or not standing/portrait ({cut.width}x{cut.height})")
    cut.save(out)
    lic_s = "jamoat mulki" if re.match(r"public domain|pd\b", lic, re.I) else lic
    credit = f"Foto: {author[:40]} / Wikimedia Commons, {lic_s} (o'zgartirilgan)"
    open(os.path.splitext(out)[0] + ".credit.txt", "w").write(credit + "\n" + (m.get("page") or "") + "\n")
    print("OK", out, cut.size, "|", credit)


if __name__ == "__main__":
    main()
