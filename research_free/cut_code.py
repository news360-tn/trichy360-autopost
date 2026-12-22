"""owner 21 Dec (Trichy 360, 20-21 Dec: 5 power-cut checks failed, 'NOT POSTED ... the writer failed ... all free models failed: no usable answer
from the models; claude: anthropic 400 Your credit balance is too low'): a POWER CUT NEVER DEPENDS ON AN AI WRITER.

When the AI writers (free models, then Claude) fail on a power-cut notice - or when the notice's story they wrote is refused - the story is
written HERE, by code, from the notice itself (same idea as poster/pcpages.py, which has never used a model):

  1. a notice laid out by day / substation (or by district): research_free/cutsplit.py build_drafts (force) - every substation, every area;
  2. any other notice: research_free/cut_template.py build (lenient) - the cut day, the time window, the area list copied word for word.
     A merged notice (several papers of one cut day, collect.open_merged) is built part by part, a part whose areas another part already
     names is left out.

Nothing is invented; a notice that names no cut day / no time / no area cannot be written by code either - that is said in the log.
The same file on all 7 pages. rescue() never raises."""
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _d in (HERE, HERE.parent / "poster"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
SCENE = "A TNEB lineman working on an electric pole during a scheduled maintenance shutdown, shops with lights off."
SCENES = (      # owner 22 Dec: each notice its own picture (the same pictures on every power cut lost the views) - one is picked per notice
    SCENE,
    "Two electricity board workers in safety helmets on a bucket lift repairing high-tension lines above a busy South Indian town road, morning light.",
    "A South Indian electricity substation with transformers and steel towers, a maintenance crew walking inside, clear daylight, wide shot.",
    "A quiet South Indian market street at midday with shop lights and fans switched off, shopkeepers waiting outside, power lines overhead.",
    "Close view of a lineman's gloved hands fixing a cable on a concrete electric pole, a Tamil Nadu town in soft focus behind.",
    "A residential lane in a Tamil Nadu town with houses, a ceiling fan stopped in a window, an electricity pole with workers on ladders.",
    "Rural Tamil Nadu farmland with an electric line crossing coconut groves, a TNEB jeep parked below and workers checking the line.",
)
NOTE = "notice (code writer, no AI text)"
KEEP_REFUSED = re.compile(r"^(stale|duplicate|already)|another district|not this district|not Trichy|not news: the draft tells another story", re.I)


def failed(res):
    """True when the AI writer gave no usable story (an exception, or not (story dict, ...))"""
    return isinstance(res, Exception) or not isinstance(res, tuple) or not res or not isinstance(res[0], dict)


def _day_of(fixed, today):
    m = re.search(r"நாள்:\s*(\d{1,2})\s+(\S+)\s+(\d{4})", str(fixed.get("caption") or ""))
    if m:
        import cut_template as T
        try:
            return datetime.date(int(m.group(3)), T.MONTHS.index(m.group(2)) + 1, int(m.group(1)))
        except Exception:
            pass
    return today


def _page_key(d):
    """Namakkal's file_story reads d['post_to'] (the writer's 'Namakkal 360'; collect.py then sets the real page) - the other pages do not use it"""
    try:
        import validate
        if "post_to" in getattr(validate, "KEYS", ()):
            d.setdefault("post_to", "Namakkal 360")
    except Exception:
        pass
    return d


def scene_for(fixed):
    """one of SCENES, picked from the notice's place and headline (the same notice always gets the same scene)"""
    import zlib
    key = f"{fixed.get('location') or ''}|{fixed.get('headline_en') or ''}".encode("utf-8")
    return SCENES[zlib.crc32(key) % len(SCENES)]


def _draft(fixed):
    spec = fixed.get("slides_spec")
    spec = json.loads(spec) if isinstance(spec, str) else spec
    return {"tamil_headline": fixed["headline_ta"], "english_headline": fixed["headline_en"], "category": "மின் தடை",
            "location": fixed.get("location") or "", "importance": "High", "scope": "district", "slides_spec": spec,
            "reel_script": fixed["reel_script"], "caption": fixed["caption"], "scenes": [scene_for(fixed)], "_code_writer": True}


def drafts(art, allnews, district, today=None, recent=None):
    """([(cut day, draft dict)], why). [] + why = nothing can / should be written (another district, already filed, no day / time / area)"""
    import cut_template
    import cutsplit
    today = today or datetime.datetime.now(IST).date()
    notes = []
    try:      # 1. a notice laid out by day / substation / district: the notice's own draft with every area
        got = cutsplit.build_drafts(art, allnews, district, today, recent, force=True)
        if got:
            return got, "by day / substation"
        if got == []:
            return [], f"the notice has nothing of this district to write ({cutsplit.LAST.get('why') or 'another district / already filed'})"
    except Exception as e:
        notes.append(f"day / substation reading failed: {str(e)[:80]}")
    out, covered = [], set()
    follow = ""
    try:
        follow = cutsplit._follow_line()
    except Exception:
        pass
    for part in list(art.get("_parts") or [art]):      # 2. the plain notice(s)
        try:
            fixed, why = cut_template.build({"reel_script": follow}, dict(part, cut_day=part.get("cut_day") or art.get("cut_day")), 3, today, lenient=True)
        except Exception as e:
            fixed, why = None, f"failed: {str(e)[:100]}"
        if not fixed:
            notes.append(why)
            continue
        text = re.sub(r"\s+", " ", f"{part.get('title') or ''} {part.get('text') or ''}")
        try:
            areas = set(cut_template._areas(text[:6000], True))
        except Exception:
            areas = set()
        if areas and areas <= covered:      # the same cut printed by another paper
            continue
        covered |= areas
        out.append((_day_of(fixed, today), _draft(fixed)))
    return out, "; ".join(dict.fromkeys(notes))


def rescue(art, allnews, district, today=None, recent=None, area=""):
    """[{'art', 'res', 'scenes', 'area'}] - the stories (one per cut day / part) written by code for this notice, [] when none can be.
    The caller files them like the writer's result."""
    try:
        got, why = drafts(art, allnews, district, today, recent)
    except Exception as e:
        print(f"power cut [{area}]: code writer failed: {str(e)[:120]}", flush=True)
        return []
    if not got:
        print(f"power cut [{area}]: code writer wrote nothing - {why[:200]}", flush=True)
        return []
    multi = []
    for day, d in got:
        _page_key(d)
        multi.append({"art": dict(art, cut_day=day, cut_days=[x for x, _ in got]) if len(got) > 1 else art,
                      "res": (d, f"{NOTE} - the AI writers failed", [], 1), "scenes": None, "area": area})
    print(f"power cut [{area}]: the AI writers gave no story - {len(multi)} story(ies) written by code from the notice ({NOTE})", flush=True)
    return multi
