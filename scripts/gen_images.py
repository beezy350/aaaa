"""Generate images for Be Bold job files using the OpenAI Images API.

A job file is bebold/jobs/<job_id>.json:
{"images": [{"name": "1A", "prompt": "...", "size": "1024x1536", "quality": "medium", "engine": "openai|cloudflare",
             "ref": "bebold/raw/<id>/<file>.png" (optional, openai only: image edit from a reference so the same character repeats)}]}
Output goes to bebold/raw/<job_id>/<name>.png plus status.json.
Jobs that already have a status.json are skipped.
"""
import base64, glob, json, os, re, sys, time, urllib.request, urllib.error

KEY = os.environ.get("OPENAI_API_KEY", "")
BEBOLD_KEY = KEY
# Boxing and other non-Be-Bold jobs use their own key (own OpenAI project and cap) when it is set.
OTHER_KEY = os.environ.get("OPENAI_API_KEY_BOXING", "") or KEY
OTHER_KEY_LABEL = "boxing" if os.environ.get("OPENAI_API_KEY_BOXING", "") else "main (boxing secret missing)"
CF_ACC = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
CF_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")
CF_MODELS = os.environ.get("CF_MODELS", "flux-2-klein-4b,flux-1-schnell").split(",")


def cf_call(model, prompt, w, h):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACC}/ai/run/@cf/black-forest-labs/{model}"
    if model.startswith("flux-2"):
        b = "----bebold" + str(int(time.time() * 1000))
        parts = []
        for k, v in (("prompt", prompt), ("width", str(w)), ("height", str(h))):
            parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n")
        body = ("".join(parts) + f"--{b}--\r\n").encode()
        ctype = f"multipart/form-data; boundary={b}"
    else:
        body = json.dumps({"prompt": prompt, "steps": 8}).encode()
        ctype = "application/json"
    req = urllib.request.Request(url, data=body, headers={"Authorization": f"Bearer {CF_TOKEN}",
                                                          "Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
    try:
        j = json.loads(raw)
    except Exception:
        return raw  # binary image
    res = j.get("result", j)
    return base64.b64decode(res["image"])


def gen_cf(img):
    errors = []
    w, h = (int(x) for x in img.get("size", "1024x1536").split("x"))
    for model in CF_MODELS:
        model = model.strip()
        for attempt in range(3):   # retry free Cloudflare before giving up (rate limits / 5xx)
            try:
                return "cf/" + model, cf_call(model, img["prompt"], w, h), None, None
            except urllib.error.HTTPError as e:
                errors.append(f"{model}: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")
                if e.code not in (429, 500, 502, 503, 504): break
                time.sleep(15)
            except Exception as e:
                errors.append(f"{model}: {e}")
                time.sleep(10)
    return None, None, None, errors
MODELS = os.environ.get("IMAGE_MODELS", "gpt-image-2,gpt-image-1.5,gpt-image-1").split(",")
MAX_OPENAI = int(os.environ.get("MAX_OPENAI_PER_RUN", "8"))   # hard cap on paid images per workflow run
spent = [0]
T0 = time.time(); BUDGET_S = int(os.environ.get('TIME_BUDGET_S', '2700'))
def budget_ok(): return spent[0] < MAX_OPENAI


def call(model, prompt, size, quality):
    body = json.dumps({"model": model, "prompt": prompt, "size": size,
                       "quality": quality, "n": 1}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
                                 headers={"Authorization": f"Bearer {KEY}",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def call_edit(model, prompt, size, quality, ref_paths):
    """image edit with reference image(s): keeps the same character across scenes."""
    b = "----bebold" + str(int(time.time() * 1000))
    parts = []
    for k, v in (("model", model), ("prompt", prompt), ("size", size), ("quality", quality), ("n", "1")):
        parts.append((f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode())
    for rp in ref_paths:
        data = open(rp, "rb").read(); ext = "png" if rp.endswith(".png") else "jpeg"
        parts.append((f"--{b}\r\nContent-Disposition: form-data; name=\"image[]\"; filename=\"{os.path.basename(rp)}\"\r\nContent-Type: image/{ext}\r\n\r\n").encode() + data + b"\r\n")
    body = b"".join(parts) + f"--{b}--\r\n".encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/edits", data=body,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def gen(img):
    errors = []
    for model in MODELS:
        model = model.strip()
        for attempt in range(2):
            try:
                if img.get("ref"):
                    refs = img["ref"] if isinstance(img["ref"], list) else [img["ref"]]
                    res = call_edit(model, img["prompt"], img.get("size", "1024x1536"), img.get("quality", "medium"), refs)
                else:
                    res = call(model, img["prompt"], img.get("size", "1024x1536"), img.get("quality", "medium"))
                return model, base64.b64decode(res["data"][0]["b64_json"]), res.get("usage"), None
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")[:400]
                errors.append(f"{model}: HTTP {e.code} {msg}")
                if e.code in (400, 403, 404) and ("model" in msg.lower() or e.code == 404):
                    break  # try next model
                if e.code in (401,):
                    return None, None, None, errors
                time.sleep(5)
            except Exception as e:  # network etc.
                errors.append(f"{model}: {e}")
                time.sleep(5)
    return None, None, None, errors


def main():
    global KEY
    if not KEY and not CF_TOKEN:
        sys.exit("No image API secrets found")
    for job in sorted(glob.glob("bebold/jobs/*.json")):
        jid = os.path.splitext(os.path.basename(job))[0]
        out = f"bebold/raw/{jid}"
        if os.path.exists(f"{out}/status.json"):
            continue
        is_bebold = bool(re.match(r"^\d{4}-\d{2}-\d{2}", jid))   # Be Bold jobs are named by date
        is_fix = is_bebold and "fix" in jid
        KEY = BEBOLD_KEY if is_bebold else OTHER_KEY
        key_label = "main" if is_bebold else OTHER_KEY_LABEL
        os.makedirs(out, exist_ok=True)
        spec = json.load(open(job))
        prev = f"{out}/partial.json"
        status = json.load(open(prev)) if os.path.exists(prev) else {"job": jid, "results": []}
        have = {e["name"] for e in status["results"] if e.get("ok")}
        status["results"] = [e for e in status["results"] if e.get("ok")]
        for img in spec["images"]:
            if img["name"] in have:
                continue
            if time.time() - T0 > BUDGET_S:   # save progress before the workflow timeout; next run continues
                json.dump(status, open(prev, "w"), indent=1); print("time budget reached, partial saved", flush=True); return
            engine = img.get("engine", "openai")
            # BUDGET RULE (Dec 23): in Be Bold jobs only the covers (names ending in "C") may use OpenAI,
            # and fix jobs never do. Everything else goes to Cloudflare (free).
            if is_bebold and (is_fix or not img["name"].endswith("C")):
                engine = "cloudflare"; img = {k: v for k, v in img.items() if k != "allow_openai_fallback"}
            if engine == "cloudflare" and CF_TOKEN:
                model, data, usage, err = gen_cf(img)
                # BUDGET GUARD (Nov 21): no silent paid fallback. Only if the job explicitly allows it.
                if not data and KEY and img.get("allow_openai_fallback") and budget_ok():
                    model, data, usage, err2 = gen({**img, "quality": "medium"}); spent[0] += 1
                    err = (err or []) + (err2 or [])
            elif is_bebold and engine == "cloudflare":   # no Cloudflare token: fail rather than pay
                model, data, usage, err = None, None, None, ["Cloudflare not configured; Be Bold rule forbids OpenAI here"]
            elif budget_ok():
                model, data, usage, err = gen(img); spent[0] += 1
            else:
                model, data, usage, err = None, None, None, [f"OpenAI per-run cap reached ({MAX_OPENAI})"]
            entry = {"name": img["name"], "quality": img.get("quality", "medium")}
            if data:
                ext = "jpg" if data[:3] == b"\xff\xd8\xff" else "png"
                open(f"{out}/{img['name']}.{ext}", "wb").write(data)
                entry.update(ok=True, model=model, usage=usage)
                if not (model or "").startswith("cf/"): entry["openai_key"] = key_label
                if err: entry["cf_errors"] = err[:3]
            else:
                entry.update(ok=False, errors=err)
            status["results"].append(entry)
            print(json.dumps(entry)[:300], flush=True)
            json.dump(status, open(prev, "w"), indent=1)
        json.dump(status, open(f"{out}/status.json", "w"), indent=1)
        if os.path.exists(prev): os.remove(prev)


main()
