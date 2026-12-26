"""The owner's reusable picture library (owner 26 Dec): ready-made AI pictures shared by all pages, used ONLY when one shows this news very closely.

plan(...) says which pictures of ONE reel come from the library: {scene number (0 = cover): (file name, picture bytes)}.
Every scene that is not in the answer is made new by the normal flow, exactly as before.
A library picture is used only when all of this is true:
  1. the Tamil headline has every "must" word of the picture and none of its "never" words (catalog.json)
  2. two vision models looked at the picture and BOTH gave it `min_match` (90) or more out of 100 for THIS news; the best ones win
  3. the same page did not use the same picture in the last `rest_days` (3) days; another page may use it at any time
No key, no answer, an error, a slow answer or a lower mark = no library picture. Nothing here ever raises or stops a reel.
Power cuts never use it (owner 22 Dec: every notice gets its own pictures).

Settings: poster/config.json "image_library". Library: catalog.json and thumbs/ under "url", the full
pictures in the GitHub Releases library-1, library-2 ... under "pictures_url" (IMAGE_LIBRARY_DIR = a local copy of all).
What was used when: research_free/archive/library_used.json {"page|file": "YYYY-MM-DD"} (merged by tools/json_merge.py)."""
import base64
import datetime
import json
import os
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
USED_FILE = ROOT / "research_free" / "archive" / "library_used.json"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DEFAULTS = {"on": False, "url": "", "pictures_url": "", "max_per_reel": 2, "new_cover": True, "rest_days": 3, "min_match": 90, "look_at": 6}
BUDGET = 60      # seconds for one news: after that the normal flow makes the pictures
POWER_CUT = re.compile(r"மின் ?தடை|மின் ?நிறுத்த|மின் ?வெட்டு|மின் ?விநியோக|power (cut|shutdown|outage)", re.I)
NAME = re.compile(r"[a-z0-9_]+\.jpg")
_ROWS = []


def settings():
    try:
        own = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8")).get("image_library") or {}
    except Exception:
        own = {}
    return {**DEFAULTS, **own}


def _get(cfg, path, timeout=20, base="url"):
    local = os.environ.get("IMAGE_LIBRARY_DIR")
    if local:
        return (Path(local) / path).read_bytes()
    r = requests.get(cfg[base].rstrip("/") + "/" + path, timeout=timeout)
    r.raise_for_status()
    return r.content


def _picture(cfg, folder, name, release=""):
    """thumbs: the small copy for the check; pictures: the full one, a file of its GitHub Release"""
    if folder == "pictures" and not os.environ.get("IMAGE_LIBRARY_DIR"):
        data = _get(cfg, f"{release}/{name}", base="pictures_url")
    else:
        data = _get(cfg, f"{folder}/{name}")
    if data[:3] != b"\xff\xd8\xff" or data[-2:] != b"\xff\xd9":
        raise RuntimeError(f"{folder}/{name} is not a complete picture")
    return data


def rows(cfg):
    """the catalog, read once per run"""
    if not _ROWS:
        out = []
        for r in json.loads(_get(cfg, "catalog.json").decode("utf-8"))["pictures"]:
            if NAME.fullmatch(r["file"]) and r["must"]:
                out.append(dict(r, must=[re.compile(m) for m in r["must"]], never=re.compile(r["never"]) if r.get("never") else None))
        _ROWS.extend(out)
    return _ROWS


def pages(post_to):
    """"Rasipuram 360 (collab: Namakkal 360)" -> ["rasipuram", "namakkal"]"""
    return list(dict.fromkeys(p.lower() for p in re.findall(r"([A-Za-z]+) ?360", str(post_to or ""))))


def used():
    try:
        d = json.loads(USED_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except FileNotFoundError:
        return {}


def _today():
    return datetime.datetime.now(IST).date()


def _days_ago(day):
    return (_today() - datetime.date.fromisoformat(day)).days


def mark(name, post_to):
    """the picture is in a reel of these pages from today; records older than 60 days are dropped"""
    try:
        d = {k: v for k, v in used().items() if _days_ago(v) <= 60}
        d.update({f"{p}|{name}": _today().isoformat() for p in pages(post_to)})
        USED_FILE.parent.mkdir(parents=True, exist_ok=True)
        USED_FILE.write_text(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    except Exception as e:
        print("library use not saved:", str(e)[:120], flush=True)


def candidates(cfg, headline_ta, where):
    """pictures whose words fit and that rested on these pages: the closest rule first, then the longest unused; one per subject"""
    d, fit = used(), []
    for r in rows(cfg):
        if r.get("pages", "all") != "all" and not set(where) <= set(r["pages"].split(",")):
            continue
        if not all(m.search(headline_ta) for m in r["must"]) or (r["never"] and r["never"].search(headline_ta)):
            continue
        if any(f"{p}|{r['file']}" in d and _days_ago(d[f"{p}|{r['file']}"]) < cfg["rest_days"] for p in where):
            continue
        last = max((v for k, v in d.items() if k.endswith("|" + r["file"])), default="")
        fit.append((-len(r["must"]), last, r["file"], r))
    out, groups = [], set()
    for *_, r in sorted(fit, key=lambda x: x[:3]):
        if r["group"] not in groups:
            groups.add(r["group"])
            out.append(r)
    return out[:cfg["look_at"]]


def scores(thumbs, headline_ta, headline_en, until):
    """the LOWER mark (0-100) of two vision models for each picture - both must find it close; [] when two clear answers did not come"""
    import imagegen
    key = os.environ.get("GEMINI_API_KEY")
    if not key or not thumbs:
        return []
    parts = []
    for i, t in enumerate(thumbs, 1):
        parts += [{"text": f"Picture {i}:"}, {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(t).decode()}}]
    parts.append({"text":
        f'You are the strict picture editor of a Tamil Nadu news page. News headline (Tamil): "{headline_ta}". English: "{headline_en}". '
        "The pictures are ready-made illustrations. Give each picture a mark 0-100: how exactly does it show THIS news - the same kind of "
        "place, the same event or subject, the same objects and people? 95-100: it looks made for this news. 90-94: every main thing of the news is "
        "in it and nothing is wrong. 60-89: only the general topic is the same. 0-59: another event, place or subject. Mark below 60 when "
        "it shows something the news does not say or contradicts (another vehicle, crop, animal, sport, age or gender of the people, weather, damage, an "
        "accident, an arrest, a signboard of another office or place). When in doubt, the lower mark. "
        f'Answer only JSON: {{"scores": [{len(thumbs)} whole numbers, in picture order]}}'})
    body = {"contents": [{"parts": parts}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
    answers = {}      # model -> its marks
    others = [m for m in imagegen._vision_models(key) if m not in imagegen.LITE]
    for model in imagegen.LITE * 2 + others:      # lite first (quick, a free quota of their own), once more when busy
        if model in answers:
            continue
        left = until - time.time()
        if left < 5 or len(answers) == 2:
            break
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=body, timeout=min(20, left))
            if r.status_code != 200:
                raise RuntimeError(r.status_code)
            got = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])["scores"]
            if len(got) == len(thumbs) and all(type(x) in (int, float) and 0 <= x <= 100 for x in got):
                answers[model] = got
        except Exception as e:
            print(f"library check, {model}: {type(e).__name__} {str(e)[:40]}", flush=True)
    return [min(two) for two in zip(*answers.values())] if len(answers) == 2 else []


def plan(headline_ta, headline_en, post_to, scenes, taken=(), cover=False):
    """{scene number: (file, bytes)} for one reel of `scenes` pictures; {} = the normal flow makes them all.
    taken: scene numbers that already have a picture (made in an earlier run).
    cover=True: the first picture may come from the library too (the pages whose reel has one picture only)."""
    try:
        cfg = settings()
        where, headline_ta = pages(post_to), str(headline_ta or "")
        if not cfg["on"] or os.environ.get("IMAGE_LIBRARY") == "0" or not os.environ.get("GEMINI_API_KEY") or not where:
            return {}
        if not (cfg["url"] or os.environ.get("IMAGE_LIBRARY_DIR")) or POWER_CUT.search(f"{headline_ta} {headline_en}"):
            return {}
        free = [i for i in range(1 if cfg["new_cover"] and not cover else 0, scenes) if i not in taken][:cfg["max_per_reel"]]
        if not free:
            return {}
        until = time.time() + BUDGET
        fit, thumbs, release = [], [], {}
        for r in candidates(cfg, headline_ta, where):
            if time.time() > until:
                return {}
            try:
                thumbs.append(_picture(cfg, "thumbs", r["file"]))
                fit.append(r["file"])
                release[r["file"]] = r.get("release", "")
            except Exception as e:
                print("library picture not read:", str(e)[:120], flush=True)
        marks = scores(thumbs, headline_ta, headline_en, until)
        best = sorted(((m, f) for m, f in zip(marks, fit) if m >= cfg["min_match"]), key=lambda x: (-x[0], x[1]))
        print("library check:", ", ".join(f"{f} {m}" for m, f in zip(marks, fit)) or "nothing fits", flush=True)
        out = {}
        for scene, (_, name) in zip(free, best):
            out[scene] = (name, _picture(cfg, "pictures", name, release[name]))
        return out
    except Exception as e:
        print("picture library not used:", str(e)[:160], flush=True)
        return {}
