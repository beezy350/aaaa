"""Search Wikimedia Commons for modern ambient/cinematic tracks that are free for commercial use
(CC0, public domain, CC BY), download them and make 25 s previews. Writes bebold/music/modern/."""
import json, os, re, subprocess, urllib.parse, urllib.request
UA = {"User-Agent": "BeBoldPipeline/1.0 (https://github.com/beezy350/aaaa)"}
# SET picks the search list and folder. "ambient" is the original Nov 18 library; "energy" is hard/fast music for fight Reels; "story" is emotional piano/strings for biographies.
SET = os.environ.get("MUSIC_SET", "macleodsoft")
SETS = {
 "story": ("bebold/music/modern/story", ["Ross Bugden", "Scott Buckley", "Scott Buckley piano", "WinnieTheMoog", "Alexander Nakarada", "Sascha Ende", "Keys of Moon", "Alex-Productions", "Infraction cinematic", "Infraction piano", "Oleg Mazur piano", "cinematic piano", "sad piano", "emotional", "inspiring", "inspirational", "uplifting", "MacLeod Heartbreaking", "MacLeod Despair and Triumph", "MacLeod Touching Moments", "MacLeod Bittersweet", "MacLeod At Rest", "MacLeod Reawakening", "MacLeod Anguish", "MacLeod Almost in F", "MacLeod Sad Trio", "MacLeod Dreams Become Real", "MacLeod Prelude and Action", "MacLeod Immersed", "MacLeod Long Note", "MacLeod Crusade", "MacLeod Memoriam", "MacLeod piano", "Rafael Krux", "MusicLFiles piano", "Frank Schroeter piano"], 5, 90),
 "ambient": ("bebold/music/modern", ["ambient music", "cinematic music", "ambient electronic", "dark ambient", "piano ambient", "lofi", "atmospheric music", "film score", "chill electronic", "drone ambient", "soundtrack instrumental", "meditation music"], 999, 24),
 "pianodrums": ("bebold/music/modern/pianodrums", ["dramatic piano drums", "cinematic piano percussion", "piano hip hop instrumental", "hip hop piano beat", "piano trap beat", "piano beat instrumental", "emotional piano beat", "dark piano beat", "epic piano drums", "piano rock instrumental", "Kevin MacLeod Lightless Dawn", "Kevin MacLeod Night Vigil", "Kevin MacLeod Hitman", "Kevin MacLeod Rising", "Alexander Nakarada piano", "Keys of Moon", "Scott Buckley cinematic percussion", "piano breakbeat", "lofi hip hop piano", "orchestral piano drums"], 4, 40),
 "pianoviolin": ("bebold/music/modern/pianoviolin", ["piano violin", "violin and piano", "violin piano emotional", "sad violin piano", "piano and strings", "piano strings cinematic", "cello piano", "piano trio", "emotional strings", "string quartet cinematic", "violin solo cinematic", "Kevin MacLeod violin", "Kevin MacLeod Sad Trio", "Kevin MacLeod strings", "Kevin MacLeod piano strings", "Scott Buckley strings", "Scott Buckley piano strings", "Alexander Nakarada violin", "Keys of Moon violin", "Rafael Krux strings", "Komiku violin", "filmmusic violin", "orchestral piano emotional", "violin cinematic cc-by"], 4, 45),
 "pdviolin": ("bebold/music/modern/pdviolin", ["Csardas Monti violin", "Monti Czardas violin piano", "Meditation Thais violin", "Massenet Meditation violin piano", "Salut d'Amour violin", "Elgar Salut d'Amour", "Hungarian Dance 5 violin", "Brahms Hungarian Dance violin piano", "Franck violin sonata", "Beethoven Spring Sonata violin", "Introduction and Rondo Capriccioso", "Ave Maria violin piano", "Air on the G String violin piano", "Schubert Serenade violin", "Musopen violin", "violin sonata", "violin and piano public domain", "Kreutzer sonata", "Grieg violin sonata", "Tchaikovsky Melodie violin"], 3, 40),
 "modernbeat": ("bebold/music/modern/modernbeat", ["violin trap", "violin hip hop", "violin beat", "epic violin", "piano trap", "sad trap beat", "emotional hip hop beat", "piano hip hop", "cinematic hip hop", "drill beat", "phonk", "Alexi Action", "Alexi Action phonk", "Alexi Action trap", "Alexi Action hip hop", "lofi hip hop", "boom bap instrumental", "orchestral trap", "dark trap beat", "motivational beat", "workout music", "Mesostic", "cinematic trailer hybrid", "sport rock instrumental"], 4, 60),
 "macleodsoft": ("bebold/music/modern/macleodsoft", ["Kevin MacLeod Rollin at 5", "Kevin MacLeod Late Night Radio", "Kevin MacLeod Smooth Lovin", "Kevin MacLeod Backbay Lounge", "Kevin MacLeod Comfortable Mystery", "Kevin MacLeod Hidden Agenda", "Kevin MacLeod Heavy Interlude", "Kevin MacLeod Deliberate Thought", "Kevin MacLeod Bass Walker", "Kevin MacLeod Faceoff", "Kevin MacLeod Floating Cities", "Kevin MacLeod Night Vigil", "Kevin MacLeod Thinking Music", "Kevin MacLeod Dark Times", "Kevin MacLeod Lobby Time", "Kevin MacLeod Groove Grove", "Kevin MacLeod Ossuary Air", "Kevin MacLeod Long Note"], 2, 30),
 "energy": ("bebold/music/modern/energy", ["trap beat instrumental", "hip hop beat", "hip hop instrumental", "phonk", "epic trailer music", "epic orchestral battle", "action music", "rock instrumental", "hard rock guitar", "dubstep", "drum and bass", "taiko drums", "percussion epic", "Kevin MacLeod action", "Kevin MacLeod rock", "filmmusic epic cc-by", "sport workout music", "aggressive electronic", "No Copyright Music trap", "industrial metal"], 5, 60),
}
if SET == "ccmixter":   # owner Dec 27: modern, non-classical, human-made, commercial use allowed (CC BY only)
    OUT = "bebold/music/modern/ccmixter"; os.makedirs(OUT + "/previews", exist_ok=True)
    TAGS = ["piano+trip_hop", "piano+downtempo", "piano+hip_hop", "piano+chill", "piano+ambient+beat", "trip_hop+instrumental", "downtempo+instrumental",
            "rnb+instrumental", "soul+instrumental", "jazz+hip_hop", "lofi+piano", "piano+cinematic", "ambient+hip_hop", "chillhop", "neo_soul"]   # owner Dec 27: piano, dramatic, ambient, soft beats
    seen, picks = set(), []
    for tg in TAGS:
        url = "https://ccmixter.org/api/query?f=json&sort=rank&limit=40&tags=" + tg
        try:
            res = None
            for attempt in range(4):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: res = json.load(r); break
                except Exception as e:
                    print("retry", tg, attempt, e); import time; time.sleep(15 * (attempt + 1))
            if res is None: raise RuntimeError("ccmixter down")
        except Exception as e:
            print("query fail", tg, e); continue
        n = 0
        for u in res:
            lu = (u.get("license_url") or "").lower(); name = u.get("upload_name", ""); tags = u.get("upload_tags", "")
            if "/by/" not in lu or name in seen: continue                       # CC BY only: no -nc, -nd, sampling
            if re.search(r"vocal|singing|lyrics|acapella|spoken|rap\b", tags, re.I) and not re.search(r"instrumental", tags, re.I): continue
            if re.search(r"\bai\b|suno|udio|generated", tags + " " + name, re.I): continue
            f = next((x for x in u.get("files", []) if (x.get("download_url") or "").lower().endswith(".mp3")), None)
            if not f: continue
            seen.add(name); n += 1
            picks.append({"title": name, "artist": u.get("user_real_name") or u.get("user_name"), "license": u.get("license_name"), "license_url": lu,
                          "page": u.get("file_page_url"), "url": f["download_url"], "tags": tags[:200], "query": tg})
            if n >= 4: break
    print(len(picks), "candidates")
    done = []
    for p in picks[:45]:
        slug = re.sub(r"[^a-z0-9]+", "_", (p["artist"] + " " + p["title"]).lower())[:44].strip("_")
        try:
            src = f"/tmp/{slug}.mp3"
            with urllib.request.urlopen(urllib.request.Request(p["url"], headers=UA), timeout=300) as r, open(src, "wb") as fo: fo.write(r.read())
            d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout or 0)
            if not (60 <= d <= 600): print("skip len", slug, d); continue
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ac", "2", "-ar", "44100", "-b:a", "160k", f"{OUT}/{slug}.mp3"], check=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(min(30, d / 4)), "-t", "25", "-i", src, "-af", "afade=t=in:d=1.5,afade=t=out:st=23:d=2", "-b:a", "128k", f"{OUT}/previews/{slug}.mp3"], check=True)
            p["slug"] = slug; p["dur"] = d; done.append(p); print("OK", slug, p["license"], int(d), p["query"])
        except Exception as e:
            print("FAIL", slug, e)
    json.dump(done, open(f"{OUT}/licenses.json", "w"), indent=1)
    raise SystemExit(0)
OUT, QUERIES, PER_QUERY, MAX = SETS[SET]; os.makedirs(OUT + "/previews", exist_ok=True)
BAD_CAT = re.compile(r"deletion|copyright violation|copyvio|no permission|no source|unknown source|possibly unfree|speedy|license review needed|unreviewed|dubious", re.I)
STRINGS = re.compile(r"violin|viola|cello|string|fiddle|quartet|trio|orchestra", re.I)
OK = re.compile(r"^(CC0|Public domain|CC BY [0-9.]+)$", re.I)
OLD = re.compile(r"beethoven|chopin|mozart|bach|satie|debussy|schubert|liszt|vivaldi|brahms|tchaikovsky|handel|haydn|wagner|anthem|speech|interview|bird|recording of|suno|udio|\bAI\b|christmas", re.I)
def api(**p):
    p.update(format="json")
    with urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p), headers=UA), timeout=60) as r:
        return json.load(r)
seen, picks = set(), []
for q in QUERIES:
    n = 0
    try:
        res = api(action="query", generator="search", gsrsearch=q + " filetype:audio", gsrnamespace=6, gsrlimit=40,
                  prop="imageinfo|categories", iiprop="url|extmetadata|mediatype|size", cllimit="max")
    except Exception as e:
        print("search fail", q, e); continue
    for pg in sorted((res.get("query") or {}).get("pages", {}).values(), key=lambda x: x.get("index", 999)):
        if n >= PER_QUERY: break
        t = pg["title"]
        if t in seen or (OLD.search(t) and SET != "pdviolin") or re.search(r"suno|udio|\bAI\b|speech|interview", t, re.I): continue
        seen.add(t); ii = (pg.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
        g = lambda k: re.sub("<[^>]+>", "", (md.get(k) or {}).get("value", "")).strip()
        lic = g("LicenseShortName"); dur = float(ii.get("duration") or 0)
        if not OK.match(lic) or not (50 <= dur <= 900): continue
        cats = " ".join(c["title"] for c in pg.get("categories", []))
        if BAD_CAT.search(cats): print("skip (problem tag)", t); continue   # owner Dec 27: never a flagged file
        desc = g("ImageDescription")[:300]
        if SET == "pianoviolin" and not STRINGS.search(t + " " + desc + " " + cats): continue
        if SET == "macleodsoft" and not re.search(r"macleod", t + " " + g("Artist") + " " + desc, re.I): continue
        if SET == "pdviolin" and (not re.search(r"violin|violon|geige", t + " " + desc + " " + cats, re.I) or not re.match(r"^(CC0|Public domain|PD)", lic, re.I)): continue
        picks.append({"title": t, "url": ii["url"], "license": lic, "artist": g("Artist")[:120], "dur": dur, "query": q, "desc": desc, "cats": cats[:300]}); n += 1
print(len(picks), "candidates")
done = []
for p in picks[:MAX]:
    slug = re.sub(r"[^a-z0-9]+", "_", p["title"][5:].rsplit(".", 1)[0].lower())[:40].strip("_")
    src = f"/tmp/{slug}.src"
    try:
        with urllib.request.urlopen(urllib.request.Request(p["url"], headers=UA), timeout=300) as r, open(src, "wb") as f:
            f.write(r.read())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ac", "2", "-ar", "44100", "-b:a", "160k", f"{OUT}/{slug}.mp3"], check=True)
        st = min(20, p["dur"] / 4)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(st), "-t", "25", "-i", src, "-af", "afade=t=in:d=1.5,afade=t=out:st=23:d=2", "-ac", "2", "-b:a", "128k", f"{OUT}/previews/{slug}.mp3"], check=True)
        p["slug"] = slug; done.append(p); print("OK", slug, p["license"], int(p["dur"]))
    except Exception as e:
        print("FAIL", slug, e)
old = json.load(open(f"{OUT}/licenses.json")) if os.path.exists(f"{OUT}/licenses.json") else []  # keep earlier finds
new = {x["slug"] for x in done}
json.dump([x for x in old if x["slug"] not in new] + done, open(f"{OUT}/licenses.json", "w"), indent=1)
