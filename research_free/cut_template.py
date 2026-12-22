"""owner 11 Dec: a POWER CUT the fact-check keeps holding (the AI writers' text has a detail the notice does not) is posted as a plain
factual reel built only from the notice itself - the cut day, the time and the areas, copied word for word. Only when the notice reads
CLEANLY: one cut day, one time window, at least one of the district's known areas (every one printed in the notice). Otherwise nothing
is made and the notice stays held (reported in the daily power-cut e-mail). The same file on all 7 pages."""
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "poster"))

MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
SHORT = ["ஜன.", "பிப்.", "மார்ச் ", "ஏப்.", "மே ", "ஜூன் ", "ஜூலை ", "ஆக.", "செப்.", "அக்.", "நவ.", "டிச."]
_PART = r"(காலை|முற்பகல்|மதியம்|பிற்பகல்|மாலை|இரவு)"
TIME = re.compile(_PART + r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி)?\s*(?:முதல்|மணிமுதல்)\s*" + _PART + r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி)?\s*வரை")
WORK = re.compile(r"பராமரிப்பு")
MAX_AREAS = 400      # owner 22 Dec: every area of the notice (was 14) - the reel pages them on screen, the caption lists them all
DATE_WORD = r"(?:\d\s*மணி(?:\s*(?:முதல்|வரை))?|(?<![஀-௿])(?:மணி\s*)?வரை(?![஀-௿])|(?<![஀-௿])(?:நாளை|இன்று|தேதி|காரணமாக|மின்தடை)(?![஀-௿])|\dஆம்\s*தேதி)"      # owner 22 Dec (review): a whole word only - 'தங்கமணி நகர்', 'முதல் தெரு' stay areas
NOT_AREA = re.compile(r"^(?:\d[\d\s./-]*|.*(?:\d\s*மணி(?:\s*(?:முதல்|வரை))?|(?<![஀-௿])(?:மணி\s*)?வரை(?![஀-௿])|(?<![஀-௿])(?:நாளை|இன்று|தேதி|காரணமாக|மின்தடை)(?![஀-௿])|\dஆம்\s*தேதி).*|ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்)$")


def _clean_area(a):
    """owner 22 Dec (Trichy 22 Dec '2026 உள்ளிட்ட பகுதிகளில்', 'வரை. காளப்பட்டி'): a year / date word is never an area; a date word stuck in front is dropped"""
    a = re.sub(r"^.*" + DATE_WORD + r"\.?\s+", "", a.strip(" .;:")).strip(" .;:")
    return "" if (not a or NOT_AREA.match(a)) else a


DASH_TIME = re.compile(_PART + r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி)?\s*[-–—]\s*" + _PART + r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*மணி")


def _time(text, lenient=False):
    """the ONE time window of the notice -> ('காலை 9 மணி முதல் மாலை 5 மணி வரை', 'காலை 9 – மாலை 5') or None (none / several).
    owner 21 Dec (code writer, lenient=True): several windows -> the most often printed one (the first on a tie); '9 மணி - மாலை 5 மணி' is read too"""
    found = []
    pats = [TIME] + ([DASH_TIME] if lenient else [])
    ms = [m for p in pats for m in p.finditer(text)] if lenient else list(TIME.finditer(text))
    ms.sort(key=lambda m: m.start())
    counts = {}
    for m in ms:
        counts[(m.group(2), m.group(3) or "", m.group(5), m.group(6) or "")] = counts.get((m.group(2), m.group(3) or "", m.group(5), m.group(6) or ""), 0) + 1
    for m in ms:
        a = f"{m.group(1) + ' ' if m.group(1) else ''}{m.group(2)}{'.' + m.group(3) if m.group(3) else ''}"
        b = f"{m.group(4) + ' ' if m.group(4) else ''}{m.group(5)}{'.' + m.group(6) if m.group(6) else ''}"
        key = (m.group(2), m.group(3) or "", m.group(5), m.group(6) or "")
        if key not in [k for k, _, _ in found]:
            found.append((key, f"{a} மணி முதல் {b} மணி வரை", f"{a} – {b}"))
    if lenient and found:
        best = max(found, key=lambda x: counts.get(x[0], 0))      # max() keeps the first of equal counts
        return best[1:]
    return found[0][1:] if len(found) == 1 else None


def _list_areas(text):
    """owner 21 Dec (Erode RN-903 kept 2 of the notice's 31 areas): every name of the notice's own 'பகுதிகள்:' list, known place or not"""
    m = re.search(r"பகுதிகள்\s*[:：]\s*", text)
    if not m:
        return []
    out = []
    for p in text[m.end():m.end() + 8000].split(","):
        p = p.strip()
        i = p.find(". ")      # the list ends with the sentence ('பி.மேட்டுப்பாளையம்' keeps its dot)
        stop = i >= 0
        p = re.sub(r"\s*(?:ஆகிய|உள்ளிட்ட)?\s*(?:பகுதிகள்|பகுதிகளில்|இடங்கள்)\s*$", "", (p[:i] if stop else p).strip(" .;"))
        p = re.split(r"\s+மற்றும்\s+", p)
        for a in p:
            a = _clean_area(a)
            if not a or len(a) > 40:      # owner 22 Dec: a long or empty piece is skipped, the list goes on (was: the whole list stopped)
                continue
            out.append(a)
        if stop:
            break
    return list(dict.fromkeys(out))


def _substation(text):
    """the notice's one substation name ('கவுந்தப்பாடி துணை மின் நிலையத்தில் ...' -> 'கவுந்தப்பாடி'), '' when none or several"""
    names = {m.group(1) for m in re.finditer(r"([\u0B80-\u0BFF.]+)\s+(?:\d+\s*கி\.?\s*வோ\.?\s*)?துணை\s*மின்\s*நிலைய", text)}
    return names.pop() if len(names) == 1 else ""


def _comma_areas(text):
    """owner 21 Dec (code writer): every 'a, b, c ஆகிய பகுதிகளில்' list of the notice (a comma list that ends in 'பகுதிகளில்' / 'பகுதிகள்' /
    'இடங்களில்'), all lists joined, in the notice's order"""
    out = []
    for m in re.finditer(r"((?:[஀-௿.()\-]+(?:\s+[஀-௿.()\-]+){0,2}\s*,\s*)+[஀-௿.()\-]+(?:\s+[஀-௿.()\-]+)?)\s*(?:ஆகிய|உள்ளிட்ட)?\s*(?:பகுதிகளில்|பகுதிகள்|இடங்களில்|இடங்கள்)", text):
        items = [x.strip(" .;:") for x in m.group(1).split(",")]
        items[0] = re.split(r"(?:வரை|முதல்|மணி|நாளை|இன்று|தேதி|காரணமாக|பகுதிகளில்|பகுதிகள்)\s+", items[0])[-1].strip(" .;:")
        items[-1] = re.sub(r"\s*(?:ஆகிய|உள்ளிட்ட)$", "", items[-1]).strip(" .;:")
        out += [x for x in (_clean_area(i) for i in items) if x and len(x) <= 40]
    return list(dict.fromkeys(out))


def _areas(text, lenient=False):
    lst = _list_areas(text)
    if len(lst) >= 2:      # owner 21 Dec: the notice's whole list, not only the places our list knows
        return lst[:MAX_AREAS]
    if lenient:
        cm = _comma_areas(text)
        if len(cm) >= 2:
            return cm[:MAX_AREAS]
    import allnews
    own = tuple(getattr(allnews, "OWN_NAMES", ()))
    seen = []
    for a in allnews.places_in(text):
        i = text.find(a)
        if i >= 0 and not (own and a.startswith(own)):
            seen.append((i, a))
    return [a for _, a in sorted(seen)][:MAX_AREAS]


def _area_counts():
    """how often our posted news named each place (a better-known area is named more often)"""
    import json as _j
    p = HERE.parent / "poster" / "insights" / "history.json"
    try:
        rows = _j.loads(p.read_text())
        rows = list(rows.values()) if isinstance(rows, dict) else rows
        text = " ".join(str((x or {}).get("caption") or "")[:300] for x in rows if isinstance(x, dict) and x.get("page", "trichy") == "trichy")
    except Exception:
        return {}
    return _Counter(text)


class _Counter(dict):
    def __init__(self, text):
        super().__init__()
        self.text = text

    def get(self, k, default=0):
        return self.text.count(k[:-1] if k.endswith("\u0bcd") else k)


def _cover(areas, short):
    """owner 14 Dec: the cover names the best-known area - 'X உட்பட பல பகுதிகளில் டிச.14' (max 40 characters)"""
    if len(areas) > 1:
        for t in (f"{areas[0]} உட்பட பல பகுதிகளில் {short}", f"{areas[0]} உட்பட {short} மின்தடை"):
            if len(t) <= 40:
                return t
    t = f"{areas[0]} பகுதியில் {short} மின்தடை"
    return t if len(t) <= 40 else f"{short} மின்தடை"


def _follow(row):
    s = [x.strip() for x in re.split(r"(?<=[.!?])\s+", str(row.get("reel_script") or "")) if "பின்தொடரு" in x]
    return s[-1] if s else ""


def _slides(n, when, time_line, areas):
    """exactly n slides (n = pictures - 1) from the facts, or None when the facts cannot fill them"""
    if n <= 0:
        return []
    lines = [", ".join(areas[i:i + 3]) for i in range(0, len(areas), 3)]
    if n == 1:
        return [{"title": "எப்போது?", "lines": [when, time_line] + lines[:2]}]
    head, k = [{"title": "எப்போது?", "lines": [when, time_line]}], n - 1
    if len(areas) < k:
        head, k = [{"title": "எப்போது?", "lines": [when]}, {"title": "நேரம்", "lines": [time_line]}], n - 2
        if len(areas) < k:
            return None
    groups = [areas[i * len(areas) // k:(i + 1) * len(areas) // k] for i in range(k)]
    return head + [{"title": "பகுதிகள்", "lines": [", ".join(g[j:j + 3]) for j in range(0, len(g), 3)][:4]} for g in groups]


def build(row, art, n_images, today=None, lenient=False):
    """(fixed text dict like autofix.rewrite gives, '') or (None, why it is not clean).
    owner 21 Dec: lenient=True (the code writer, research_free/cut_code.py) reads a notice with several time windows / an area list no known place
    matches too - a power cut never waits for the AI writers"""
    import freshness as F
    title = str((art or {}).get("title") or "")
    text = re.sub(r"\s+", " ", f"{title} {(art or {}).get('text') or ''}")
    pub = (art or {}).get("published") or row.get("published") or ""
    if hasattr(F, "cut_day"):
        day, printed = F.cut_day(title, pub)
        if not printed and not re.search(r"நாளை|இன்று", title):
            day, printed = F._cutdate().text_cut_day(text[:2000], pub, today)
    else:      # Namakkal's freshness.py has no cut_day
        day, printed = F._cutdate().text_cut_day(f"{title} {text[:2000]}", pub, today)
    if not day and lenient and (art or {}).get("cut_day"):      # powercut.py's own reading of the notice's day
        try:
            day = datetime.date.fromisoformat(str(art["cut_day"])[:10])
        except Exception:
            day = None
    if not day:
        return None, "the notice names no clear cut day"
    today = today or datetime.datetime.now(F.IST).date()
    if day < today:
        return None, f"the cut day {day} has passed"
    tm = _time(text[:4000], lenient)
    if not tm:
        return None, "the notice has no single clear time (none or several)"
    areas = _areas(text[:12000], lenient)
    if not areas:
        return None, "the notice names none of the district's known areas"
    try:      # owner 14 Dec: the best-known areas first (cover, script, caption)
        import validate as _V
        areas = _V.fame_order(areas, counts=_area_counts())
        district = _V._district()
    except Exception:
        district = ""
    say_day = f"{MONTHS[day.month - 1]} {day.day}ஆம் தேதி"
    short = f"{SHORT[day.month - 1]}{day.day}".replace("  ", " ")
    lead = f"{areas[0]} உள்ளிட்ட பகுதிகளில்" if len(areas) > 1 else f"{areas[0]} பகுதியில்"
    wide = f"{district} மாவட்டத்தில்" if district else lead      # owner 14 Dec (Kovai Minnal 3,562 vs our 903 views): the district first
    dw_ = {0: "இன்று", 1: "நாளை", 2: "நாளை மறுநாள்"}.get((day - today).days, "")      # owner 14 Dec: near days by name with the date, far days by date
    dwhen = f"{MONTHS[day.month - 1]} {day.day}"
    dtext = (f"({dwhen}) {dw_}" if dw_ == "நாளை மறுநாள்" else f"{dw_} ({dwhen})") if dw_ else dwhen      # owner 14 Dec: '(டிசம்பர் 16) நாளை மறுநாள்'
    main_ = areas[0]      # owner 15 Dec: the headline names the most popular area of the notice (the district stays in the caption and the voice)
    base_ = main_ if (not district or main_.startswith(district)) else f"{district} {main_}"
    head = f"{base_} பகுதியில் {dtext} மின்தடை"      # owner 14 Dec: the time is on screen only (cover hl2)
    try:      # owner 14 Dec: the notice's own reason when it names one
        import cutshare as _C
        reason = _C.reason_line({"caption": text[:4000]})
    except Exception:
        reason = "பராமரிப்பு பணி காரணமாக இந்த மின்தடை."
    script = [f"{wide} {dw_ or dwhen} மின்தடை.", reason]      # owner 14 Dec: opening, reason, the areas - no count, no time

    sub_ = _substation(text[:4000])      # owner 21 Dec: the substation name, then its areas one by one
    if sub_:
        script.append(f"{sub_} துணை மின் நிலையம்.")
    script.append(", ".join(areas) + ".")
    if _follow(row):
        script.append(_follow(row))
    try:      # owner 21 Dec: the one voice form of every power cut (cutshare.owner_voice)
        import cutshare as _C2
        script = [_C2.owner_voice(district, dw_ or dwhen, reason, [{"name": sub_, "areas": areas}], _follow(row),
                                  main=sub_ or areas[0], day=day, time_long=tm[0])] if district else script
    except Exception:
        pass
    tags = " ".join(t for t in re.findall(r"#[^\s#]+", str(row.get("caption") or ""))[:5])
    caption = "\n".join([f"⚡ {head}", "", f"🗓️ நாள்: {day.day} {MONTHS[day.month - 1]} {day.year}", f"⏰ நேரம்: {tm[0]}",
                         (f"🏘️ {sub_} துணை மின் நிலையம்: " if sub_ else "📍 பகுதிகள்: ") + ", ".join(areas), "", "உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏", "", tags]).strip()
    when = f"<b>{day.day} {MONTHS[day.month - 1]}</b>"
    slides = _slides(max(0, int(n_images) - 1), when, tm[0], areas)
    if slides is None:
        return None, f"too few facts for {int(n_images) - 1} slides"
    loc_tail = str(row.get("location") or "").split(",")[-1].strip()
    spec = {"v": 3, "cat": "மின்தடை", "loc": areas[0], "hl1": head if len(head) <= 64 else _cover(areas, short), "hl2": tm[0] if len(tm[0]) <= 44 else tm[1] + " வரை",
            "slides": slides}      # owner 14 Dec: big headline, the time below it
    fixed = {"headline_ta": head, "headline_en": f"Power shutdown on {day:%d %b}: {len(areas)} area(s) listed in the notice",
             "caption": caption, "reel_script": " ".join(script),
             "location": f"{areas[0]}, {loc_tail}" if loc_tail and loc_tail != areas[0] else areas[0],
             "slides_spec": json.dumps(spec, ensure_ascii=False),
             "verification": "TEMPLATE (owner 11 Dec): cut day, time and areas copied word for word from the notice - no AI text"}
    try:      # owner 13 Dec: the share-ready power cut (research_free/cutshare.py) - the same text as the writer's
        import cutshare
        tmp = {"tamil_headline": fixed["headline_ta"], "english_headline": fixed["headline_en"], "category": "மின் தடை",
               "reel_script": fixed["reel_script"], "caption": fixed["caption"], "slides_spec": fixed["slides_spec"]}
        cutshare.apply(tmp, now=datetime.datetime.combine(today, datetime.datetime.now(F.IST).timetz()) if today else None)
        if tmp.get("_late"):
            return None, tmp["_late"]
        fixed.update(headline_ta=tmp["tamil_headline"], reel_script=tmp["reel_script"], caption=tmp["caption"], slides_spec=tmp["slides_spec"],
                     headline_en=tmp.get("english_headline") or fixed["headline_en"])      # owner 14 Dec: with the time ('10 am to 3 pm')
    except Exception as e:
        print("power-cut share lines not added:", str(e)[:120])
    return fixed, ""
