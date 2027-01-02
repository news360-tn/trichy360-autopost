"""The owner's reusable picture library (owner 26 Dec): ready-made AI pictures shared by all pages, used ONLY when one shows this news very closely.

plan(...) says which pictures of ONE reel come from the library: {scene number (0 = cover): (file name, picture bytes)}.
Every scene that is not in the answer is made new by the normal flow, exactly as before.
The FIRST picture (owner 26 Dec) is an opening picture of the kind of news (THEMES: arrest, fraud, farming, temple festival ...) when the
headline clearly says the kind and two vision models find that it suits the news (`theme_match`); else it is made new. The inner pictures:
A library picture is used only when all of this is true:
  1. the Tamil headline has every "must" word of the picture and none of its "never" words (catalog.json)
  2. two vision models looked at the picture and BOTH gave it `min_match` (90) or more out of 100 for THIS news; the best ones win
  3. the same page did not use the same picture in the last `rest_days` days (1 = not twice on one day); another page may use it at any time
No key, no answer, an error, a slow answer or a lower mark = no library picture. Nothing here ever raises or stops a reel.
Power cuts never use it (owner 22 Dec: every notice gets its own pictures).

Settings: poster/config.json "image_library". Library: catalog.json and thumbs/ under "url", the full
pictures in the GitHub Releases library-1, library-2 ... under "pictures_url" (IMAGE_LIBRARY_DIR = a local copy of all).
"repo" (owner 26 Dec) = the PRIVATE copy (catalog.json, thumbs/, pictures/), read first with the read-only key LIBRARY_KEY; when it cannot be
read, the public copy above is read, and without that the pictures are made new.
What was used when: research_free/archive/library_used.json {"page|file": "YYYY-MM-DD"} (merged by tools/json_merge.py)."""
import base64
import datetime
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import requests
from pathlib import Path as _Here      # noqa: E402
from sys import path as _path      # noqa: E402
_path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
import safeerr      # noqa: E402,F401 - errors without the token (public logs)

ROOT = Path(__file__).resolve().parent.parent
USED_FILE = ROOT / "research_free" / "archive" / "library_used.json"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DEFAULTS = {"on": False, "url": "", "pictures_url": "", "max_per_reel": 2, "new_cover": True, "rest_days": 1, "min_match": 90, "look_at": 6,
            "themes": False, "theme_match": 75, "repo": ""}
BUDGET = 60      # seconds for one news: after that the normal flow makes the pictures
POWER_CUT = re.compile(r"மின் ?தடை|மின் ?நிறுத்த|மின் ?வெட்டு|மின் ?விநியோக|power (cut|shutdown|outage)", re.I)
NAME = re.compile(r"[a-z0-9_]+\.jpg")
_ROWS = []
_PRIVATE = []      # [folder of the private copy], [None] = it could not be opened in this run
GITHUB_HOST = "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl"      # GitHub's published host key

# the kind of news by the words of the Tamil headline, the most special first: (words, words that forbid it, kinds of opening pictures)
_ARREST = r"கைது|சிறையில் அடை|சிக்கின|சிக்கிய|சுற்றிவளை"
_CRIME = r"கைது|கொலை|கொன்ற|குத்த|வெட்ட|பாலியல்|போக்சோ|கடத்த|கொள்ளை|திருட|திருட்டு|மோசடி|லஞ்ச|கஞ்சா|தற்கொலை|பலி|உயிரிழ|சடலம்|விபத்|தாக்க|மிரட்ட|வழக்க|மரணம்|இறந்த|மோதி|மோதல்"
THEMES = [(re.compile(a), re.compile(b) if b else None, k) for a, b, k in (
    (r"லஞ்ச", "", ("bribe",)),
    (r"கஞ்சா|போதை ?(பொருள்|மாத்திரை|ஊசி)|குட்கா|கள்ளச்சாராய", r"விழிப்புணர்வு|பலி|உயிரிழ", ("drugs",)),
    (r"(மோசடி|ஏமாற்ற).*(" + _ARREST + r")|(" + _ARREST + r").*(மோசடி|ஏமாற்ற)", "", ("fraud_arrest",)),
    (r"மோசடி|ஏமாற்ற|சைபர்", r"விழிப்புணர்வு", ("fraud",)),
    (r"தற்கொலை", "", ("death",)),
    (r"கொலை|வெட்டிக் ?கொ|குத்திக் ?கொ|அடித்துக் ?கொ", r"தீர்ப்பு|ஆயுள்|தண்டனை|மிரட்டல்|முயற்சி", ("murder",)),
    (r"தீர்ப்பு|ஆயுள் தண்டனை|சிறைத் ?தண்டனை|ஆண்டு சிறை|ஆண்டுகள் சிறை|நீதிமன்ற|ஐகோர்ட|ஹைகோர்ட|கோர்ட", "", ("court",)),
    (r"(திருட|திருட்டு|கொள்ளை|பறிப்பு|பறித்த)", r"விலை", ("theft",)),
    (_ARREST, "", ("arrest", "crime")),
    (r"மாயம|காணவில்லை|காணாமல்", "", ("missing",)),
    (r"தீ ?விபத்|தீப்பிடி|தீப்பற்றி|தீயில் (கருகி|எரிந்து)|தீக்கிரை", "", ("fire",)),
    (r"விபத்|கவிழ்ந்|மோதி|மோதல்|மோதின", r"யானை|சிறுத்தை|கோஷ்டி|தரப்பின|ரயில்", ("accident",)),
    (r"இரங்கல்|காலமான|மறைவு|அஞ்சலி", r"தலைமறைவு", ("death",)),
    (r"பாலியல்|போக்சோ|கடத்த|தாக்குதல்|மிரட்டல்|போலீசார் விசாரணை|போலீஸ் விசாரணை", r"விழிப்புணர்வு|விமான", ("crime",)),
    (r"யானை|சிறுத்தை|கரடி|வனத்துறை|புலி ", _CRIME, ("wildlife",)),
    (r"தேரோட்ட|கும்பாபிஷேக|குடமுழுக்க|திருவிழா|கோயில்|கோவில்|வைகுண்ட ஏகாதசி|ஆருத்ரா|தைப்பூச|சொர்க்கவாசல்", _CRIME + r"|ஆர்ப்பாட்ட|ஆக்கிரமிப்பு|மேயர்|கோவிலில் நகை", ("temple",)),
    (r"ஆர்ப்பாட்ட|மறியல|போராட்ட|முற்றுகை|உண்ணாவிரத", _CRIME, ("protest",)),
    (r"ரயில்", _CRIME, ("train",)),
    (r"வேலைவாய்ப்பு|வேலை வாய்ப்பு|பணியிட|ஆட்சேர்ப்பு", _CRIME, ("jobs",)),
    (r"நிலவரம்:? .*விலை|விலை (உயர்|சரி|குறை|ஏற்ற|வீழ்)|முட்டை விலை|விசைத்தறி|ஜவுளி|கொள்முதல் விலை", _CRIME, ("business",)),
    (r"விவசாய|நெல் |நெல்|பயிர|சாகுபடி|வேளாண்|உழவர்", _CRIME + r"|ஆர்ப்பாட்ட|யானை", ("farming",)),
    (r"அணை|நீர்வரத்து|நீர்மட்ட|குடிநீர|ஏரி ", _CRIME, ("water",)),
    (r"கனமழை|மழை|புயல|வெள்ள", _CRIME + r"|மழைக்கால கூட்ட", ("rain",)),
    (r"பள்ளி|கல்லூரி|மாணவ|தேர்வு|பொதுத்தேர்வு|பட்டமளிப்பு", _CRIME, ("education",)),
    (r"மருத்துவ|மருத்துவமனை|காய்ச்சல|டெங்கு|ரத்ததான|சுகாதார", _CRIME, ("health",)),
    (r"சாலை|மேம்பால|பாலம்|பாலத்த|போக்குவரத்து", _CRIME, ("road",)),
    (r"குப்பை|சாக்கடை|கழிவுநீர|தெருவிளக்கு|சுகாதார சீர்கேடு", _CRIME, ("civic",)),
    (r"தேர்தல|வாக்காள|வாக்குப்பதிவு|பொதுக்கூட்ட|கட்சி ", _CRIME, ("politics",)),
    (r"கலெக்டர|ஆட்சிய|குறைதீர்|அரசாணை|நலத்திட்ட|முகாம|அரசு ", _CRIME, ("government",)))]


def settings():
    try:
        own = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8")).get("image_library") or {}
    except Exception:
        own = {}
    return {**DEFAULTS, **own}


def _git(*a, timeout=40, **k):
    return subprocess.run(["git", *a], check=True, capture_output=True, timeout=timeout, **k).stdout


def _private(cfg):
    """the private copy, opened once per run: only the list of files is fetched, a picture comes when it is asked for; None = not possible"""
    key = os.environ.get("LIBRARY_KEY")
    if not key or not cfg.get("repo"):
        return None
    if not _PRIVATE:
        _PRIVATE.append(None)
        try:
            home = Path(tempfile.mkdtemp(prefix="library"))      # outside the repository: the key is never saved with the work
            (home / "key").touch(mode=0o600)
            (home / "key").write_text(key.strip() + "\n")
            (home / "hosts").write_text(GITHUB_HOST + "\n")
            os.environ["LIBRARY_SSH"] = (f"ssh -i {home}/key -o IdentitiesOnly=yes -o UserKnownHostsFile={home}/hosts "
                                         "-o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=15")
            _git("clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", f"git@github.com:{cfg['repo']}.git", str(home / "r"), env=_env())
            _PRIVATE[0] = home / "r"
            print("picture library: the private copy is used", flush=True)
        except Exception as e:
            print("private picture library not opened:", type(e).__name__, (getattr(e, "stderr", b"") or b"").decode(errors="replace")[-120:], flush=True)
    return _PRIVATE[0]


def _env():
    return {**os.environ, "GIT_SSH_COMMAND": os.environ.get("LIBRARY_SSH", "ssh"), "GIT_TERMINAL_PROMPT": "0"}


def _own(cfg, path):
    """a file of the private copy; None = read the public one"""
    if os.environ.get("IMAGE_LIBRARY_DIR"):
        return None
    folder = _private(cfg)
    if folder:
        try:
            return _git("-C", str(folder), "show", f"HEAD:{path}", timeout=25, env=_env())
        except Exception as e:
            print("not read from the private library:", path, type(e).__name__, flush=True)
    return None


def _get(cfg, path, timeout=20, base="url"):
    local = os.environ.get("IMAGE_LIBRARY_DIR")
    if local:
        return (Path(local) / path).read_bytes()
    r = requests.get(cfg[base].rstrip("/") + "/" + path, timeout=timeout)
    r.raise_for_status()
    return r.content


def _picture(cfg, folder, name, release=""):
    """thumbs: the small copy for the check; pictures: the full one, a file of its GitHub Release"""
    data = _own(cfg, f"{folder}/{name}")
    if data is not None:
        pass
    elif folder == "pictures" and not os.environ.get("IMAGE_LIBRARY_DIR"):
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
        for r in json.loads((_own(cfg, "catalog.json") or _get(cfg, "catalog.json")).decode("utf-8"))["pictures"]:
            if NAME.fullmatch(r["file"]) and (r["must"] or r.get("theme")):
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
        if r.get("theme"):      # an opening picture is only for the first picture of a reel
            continue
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


def kinds(headline_ta):
    """the kinds of opening pictures for this headline; () = the kind is not clear"""
    for words, never, k in THEMES:
        if words.search(headline_ta) and not (never and never.search(headline_ta)):
            return k
    return ()


def openings(cfg, headline_ta, where):
    """up to 8 opening pictures of this kind of news not used today on these pages, the longest unused first"""
    d, ks, fit = used(), kinds(headline_ta), []
    for r in rows(cfg):
        if r.get("theme") not in ks or any(f"{p}|{r['file']}" in d and _days_ago(d[f"{p}|{r['file']}"]) < cfg["rest_days"] for p in where):
            continue
        here = max((d.get(f"{p}|{r['file']}", "") for p in where), default="")
        fit.append((here, ks.index(r["theme"]), max((v for k, v in d.items() if k.endswith("|" + r["file"])), default=""), r["file"], r))
    return [x[-1] for x in sorted(fit, key=lambda x: x[:4])][:8]


THEME_ASK = ("The pictures are symbolic OPENING pictures for the kind of news (an arrest, a festival, farming ...), not the scene itself. Give each picture a "
             "mark 0-100: how well does it open THIS news? 90-100: the right kind of news, the right mood, nothing in it contradicts the headline. 75-89: "
             "suits it. Below 60: another kind of news, a mood that does not suit (happy people for sad news), or it shows something the headline "
             "contradicts (a man arrested when the news is about a woman, another vehicle, animal, crop or place, a victim shown as an accused). ")


def scores(thumbs, headline_ta, headline_en, until, ask=""):
    """the LOWER mark (0-100) of two vision models for each picture - both must find it close; [] when two clear answers did not come"""
    import imagegen
    key = os.environ.get("GEMINI_API_KEY")
    if not key or not thumbs:
        return []
    parts = []
    for i, t in enumerate(thumbs, 1):
        parts += [{"text": f"Picture {i}:"}, {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(t).decode()}}]
    parts.append({"text":
        f'You are the strict picture editor of a Tamil Nadu news page. News headline (Tamil): "{headline_ta}". English: "{headline_en}". ' + (ask or
        "The pictures are ready-made illustrations. Give each picture a mark 0-100: how exactly does it show THIS news - the same kind of "
        "place, the same event or subject, the same objects and people? 95-100: it looks made for this news. 90-94: every main thing of the news is "
        "in it and nothing is wrong. 60-89: only the general topic is the same. 0-59: another event, place or subject. Mark below 60 when "
        "it shows something the news does not say or contradicts (another vehicle, crop, animal, sport, age or gender of the people, weather, damage, an "
        "accident, an arrest, a signboard of another office or place). ") + "When in doubt, the lower mark. "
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


def _look(cfg, some, headline_ta, headline_en, until, least, ask=""):
    """[(mark, row)] of the pictures both models gave `least` or more, the best first"""
    fit, thumbs = [], []
    for r in some:
        if time.time() > until:
            return []
        try:
            thumbs.append(_picture(cfg, "thumbs", r["file"]))
            fit.append(r)
        except Exception as e:
            print("library picture not read:", str(e)[:120], flush=True)
    marks = scores(thumbs, headline_ta, headline_en, until, *([ask] if ask else []))
    print("library check:" if not ask else "opening check:", ", ".join(f"{r['file']} {m}" for m, r in zip(marks, fit)) or "nothing fits", flush=True)
    return sorted(((m, r) for m, r in zip(marks, fit) if m >= least), key=lambda x: (-x[0], x[1]["file"]))


def plan(headline_ta, headline_en, post_to, scenes, taken=(), cover=False):
    """{scene number: (file, bytes)} for one reel of `scenes` pictures; {} = the normal flow makes them all.
    taken: scene numbers that already have a picture (made in an earlier run).
    cover=True: the first picture may come from the library too (the pages whose reel has one picture only)."""
    out = {}
    try:
        cfg = settings()
        where, headline_ta = pages(post_to), str(headline_ta or "")
        if not cfg["on"] or os.environ.get("IMAGE_LIBRARY") == "0" or not os.environ.get("GEMINI_API_KEY") or not where:
            return {}
        if not (cfg["url"] or cfg["repo"] or os.environ.get("IMAGE_LIBRARY_DIR")) or POWER_CUT.search(f"{headline_ta} {headline_en}"):
            return {}
        until = time.time() + BUDGET
        free = [i for i in range(1 if cfg["new_cover"] and not cover else 0, scenes) if i not in taken][:cfg["max_per_reel"]]
        best = _look(cfg, candidates(cfg, headline_ta, where), headline_ta, headline_en, until, cfg["min_match"]) if free else []
        for scene, (_, r) in zip(free, best):
            out[scene] = (r["file"], _picture(cfg, "pictures", r["file"], r.get("release", "")))
        if cfg["themes"] and 0 not in taken and 0 not in out and scenes:
            some = openings(cfg, headline_ta, where)
            good = _look(cfg, some, headline_ta, headline_en, time.time() + BUDGET, cfg["theme_match"], THEME_ASK) if some else []
            if good:      # of those that suit, the longest unused one
                r = min((r for _, r in good), key=lambda r: some.index(r))
                out[0] = (r["file"], _picture(cfg, "pictures", r["file"], r.get("release", "")))
        return out
    except Exception as e:
        print("picture library not used:", str(e)[:160], flush=True)
        return out
