"""Fetch freely licensed photos from Wikimedia Commons with licence + author metadata.
Job: bebold/commons_jobs/<id>.json {"category": "Oleksandr_Usyk", "limit": 40, "download": 12}
Output: bebold/raw/commons/<id>/ images + meta.json. Only CC0 / public domain / CC BY / CC BY-SA kept."""
import glob, json, os, re, time, urllib.error, urllib.parse, urllib.request
UA = {"User-Agent": "BoxingDadyBot/1.0 (github beezy350)"}
def get(url):
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or a == 4: raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 20 * (a + 1))
OK = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? [0-9.]+)", re.I)
for job in sorted(glob.glob("bebold/commons_jobs/*.json")):
    jid = os.path.splitext(os.path.basename(job))[0]; out = f"bebold/raw/commons/{jid}"
    if os.path.exists(f"{out}/meta.json"): continue
    os.makedirs(out, exist_ok=True); spec = json.load(open(job))
    q = {"action": "query", "format": "json", "generator": "categorymembers", "gcmtitle": "Category:" + spec["category"],
         "gcmtype": "file", "gcmlimit": str(spec.get("limit", 40)), "prop": "imageinfo",
         "iiprop": "url|size|extmetadata|mime", "iiurlwidth": "1280"}
    data = json.loads(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)))
    rows = []
    for p in data.get("query", {}).get("pages", {}).values():
        ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", ""); art = re.sub("<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()
        if ii.get("mime") != "image/jpeg" or not OK.match(lic): continue
        rows.append({"title": p["title"], "license": lic, "author": art, "page": ii.get("descriptionurl"),
                     "date": re.sub("<[^>]+>", "", m.get("DateTimeOriginal", {}).get("value", ""))[:20],
                     "w": ii["width"], "h": ii["height"], "thumb": ii.get("thumburl")})
    rows.sort(key=lambda r: r["date"], reverse=True)
    for i, r in enumerate(rows[:spec.get("download", 12)]):
        fn = f"{out}/c{i:02d}.jpg"
        try: open(fn, "wb").write(get(r["thumb"])); r["file"] = os.path.basename(fn)
        except Exception as e: print("skip", r["title"], e); os.path.exists(fn) and os.remove(fn)
        time.sleep(3)
    json.dump(rows, open(f"{out}/meta.json", "w"), indent=1, ensure_ascii=False); print(jid, len(rows))
