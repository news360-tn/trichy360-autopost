"""owner 10 Dec ("the categories with very low views and low audience - post them this way"): which news goes into the news
carousel (poster/lowcar.py, twice a day) instead of a reel of its own.

The news types and how they did come from the 30-day study of 3,599 news reels on all pages (views of a reel divided by the
page's normal views in the same week; 1.00 = normal). Each page has its own weakest types in config.json lowcar.groups; the three
types that are weak on EVERY page (sports 0.52, awareness 0.56, welfare aid 0.59) are always added (COMMON).
Urgent or much-watched kinds of news never wait for the carousel, whatever words they share (NEVER): a death, an accident, a crime,
a case / complaint / allegation / quarrel, gold price, disease alerts, public hardship (அவதி, சிரமம்), a power cut, rain / flood, fire, jobs (words are stems: விபத் also catches விபத்தில்)."""
import json
import re
from pathlib import Path
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))

# key: (Tamil label for the slide, words in the Tamil headline, icon name in lowcar_render.ICONS)
GROUPS = {
    "sports": ("விளையாட்டு", r"போட்டி|சாம்பியன்|பதக்கம்|விளையாட்டு|கோப்பை", "trophy"),
    "awareness": ("விழிப்புணர்வு", r"விழிப்புணர்வு", "megaphone"),
    "welfare": ("நலத்திட்டம்", r"நலத்திட்ட|வழங்கினார்|வழங்கப்பட்ட|வழங்கல்", "gift"),
    "minister": ("அமைச்சர் / MLA", r"அமைச்சர்|எம்எல்ஏ|எம்\.எல்\.ஏ|எம்பி|எம்\.பி|சட்டமன்ற உறுப்பினர்", "mic"),
    "function": ("விழா", r"விழா|பாராட்டு|விருது|கௌரவ", "star"),
    "consult": ("ஆலோசனை", r"ஆலோசனை|அறிவுறுத்|அறிவுரை", "chat"),
    "inaug": ("திறப்பு விழா", r"திறப்பு|திறந்து வைத்|அடிக்கல்|தொடங்கி வைத்", "ribbon"),
    "market": ("சந்தை நிலவரம்", r"ஏலம்|விலை|சந்தை|மார்க்கெட்|முட்டை|கோழி", "cart"),
    "camp": ("முகாம் / பயிற்சி", r"பயிற்சி|முகாம்", "tent"),
    "temple": ("ஆன்மிகம்", r"கோவில்|கோயில்|கும்பாபிஷேக|திருவிழா|பூஜை", "temple"),
    "school": ("கல்வி", r"பள்ளி|கல்லூரி|மாணவ", "school"),
    "officials": ("அரசு நிர்வாகம்", r"ஆட்சியர்|கலெக்டர்", "building"),
    "review": ("ஆய்வு", r"ஆய்வு", "search"),
    "protest": ("போராட்டம்", r"ஆர்ப்பாட்டம்|போராட்டம்|மறியல்|முற்றுகை", "flag"),
    "petition": ("மனு", r"மனு|குறைதீர்", "doc"),
    "meeting": ("கூட்டம்", r"கூட்டம்", "people"),
    "politics": ("அரசியல்", r"திமுக|அதிமுக|பாஜக|காங்கிரஸ்|தவெக|நாதக|கட்சி", "flag"),
    "scheme": ("அரசு திட்டம்", r"திட்ட", "building"),
    "notice": ("அறிவிப்பு", r"தேர்வு|விண்ணப்ப|கடைசி நாள்|அவகாசம்", "doc"),
}
COMMON = ("sports", "awareness", "welfare")
NEVER = re.compile(r"உயிரிழ|பலி|விபத்|சடல|மரண|இறந்|தற்கொலை|கொலை|கைது|போலீஸ்|போலீசார்|காவல் துறை|திருட|கொள்ளை|மோசடி|கஞ்சா|"
                   r"பாலியல்|போக்சோ|தாக்க|வழக்கு|குற்றச்சாட்டு|புகார்|அத்துமீற|சர்ச்சை|அவதூறு|மீது நடவடிக்கை|லஞ்ச|ஊழல்|கூச்சல்|குழப்பம்|மோதல்|வாக்குவாதம்|"
                   r"தங்கம்|காய்ச்சல்|நோய் பரவல்|தொற்று|அவதி|சிரமம்|அச்சம்|அபாயம்|"
                   r"மின் தடை|மின்தடை|மின் நிறுத்த|மழை|வெள்ள|புயல்|வானிலை|எச்சரிக்கை|அவசர|தீ விபத்|தீப்பிடி|காணவில்லை|"
                   r"வேலைவாய்ப்பு|வேலை வாய்ப்பு|காலிப்பணி|காலியிட|பணியிட|ஆட்சேர்ப்பு|பணி:|பணிக்கு|ஊதிய|சம்பள|ஐ\.டி\.ஐ")


def keys_for(cfg, page):
    """the news types this page sends to the carousel: its own (config lowcar.groups[page]) + the three weak on every page"""
    own = ((cfg or {}).get("groups") or {}).get(page) or []
    return [k for k in dict.fromkeys(list(own) + list(COMMON)) if k in GROUPS]


def group(headline, keys):
    """the first of `keys` whose words are in the Tamil headline; '' for urgent kinds of news or when none matches"""
    h = str(headline or "")
    if not h or NEVER.search(h):
        return ""
    return next((k for k in keys if re.search(GROUPS[k][1], h)), "")


def best_slot(cfg, hist=None, now=None):
    """owner 12 Dec: the page's best carousel time from its OWN Instagram views (poster/insights/history.json, the last 21 days): among
    lowcar.slot_choices (default 09:00 / 13:00 / 18:00 / 20:00) the one whose 2 hours had the highest median views (at least 5 posts);
    else the first lowcar.at (default 18:00)."""
    cfg = cfg or {}
    at = cfg.get("at") or ["18:00"]
    default = at if isinstance(at, str) else at[0]
    choices = cfg.get("slot_choices") or ["09:00", "13:00", "18:00", "20:00"]
    try:
        if hist is None:
            hist = json.loads((Path(__file__).resolve().parent / "insights" / "history.json").read_text(encoding="utf-8"))
        rows = list(hist.values()) if isinstance(hist, dict) else list(hist)
    except Exception:
        return default
    now = (now or datetime.now(IST)).astimezone(IST)
    by = {c: [] for c in choices}
    for r in rows:
        if r.get("page", "trichy") != "trichy":      # owner 22 Dec: power-cut pages' reels are another audience
            continue
        try:
            t = datetime.fromisoformat(str(r.get("t")).replace("Z", "+00:00").replace("+0000", "+00:00")).astimezone(IST)
            v = int(r.get("views"))
        except Exception:
            continue
        if not (now - timedelta(days=21) <= t <= now):
            continue
        m = t.hour * 60 + t.minute
        for c in choices:
            hh, mm = map(int, c.split(":"))
            if hh * 60 + mm <= m < hh * 60 + mm + 120:
                by[c].append(v)
    import statistics
    scored = [(statistics.median(v), c) for c, v in by.items() if len(v) >= 5]
    return max(scored)[1] if scored else default


def slots(cfg, day):
    """owner 10 Dec 23:40 ("morning one time, evening the remaining news - two times a day"): the carousel times on `day` (IST
    datetimes, earliest first), config lowcar.at - a list ["09:00", "18:00"] (a single "HH:MM" works too)"""
    at = (cfg or {}).get("at") or ["09:00", "18:00"]
    if (cfg or {}).get("best_slot"):      # owner 12 Dec: one carousel a day, at the page's best time from its own views
        at = [best_slot(cfg)]
        if per_day(cfg) >= 2:      # owner 13 Dec: a 2nd carousel 2-3 hours after the best time (it posts only with 5+ news left)
            second = second_slot(cfg, at[0])
            if second:
                at.append(second)
    out = []
    for t in ([at] if isinstance(at, str) else list(at)):
        hh, mm = (str(t) + ":00").split(":")[:2]
        out.append(datetime(day.year, day.month, day.day, int(hh), int(mm), tzinfo=IST))
    return sorted(out)


def per_day(cfg):
    """owner 13 Dec: at most this many carousels a day (lowcar.max_per_day, default 2; the old one_a_day = 1)"""
    cfg = cfg or {}
    if "max_per_day" in cfg:
        return max(1, int(cfg.get("max_per_day") or 1))
    return 1 if cfg.get("one_a_day") else 2


def second_slot(cfg, first):
    """owner 13 Dec: the 2nd carousel time - the first of lowcar.slot_choices (then 21:00) at least lowcar.second_gap_min (150) minutes
    after the best time `first` ("HH:MM"); None when none is left that day"""
    cfg = cfg or {}
    gap = int(cfg.get("second_gap_min", 150))
    hh, mm = map(int, str(first).split(":")[:2])
    f = hh * 60 + mm
    for c in list(cfg.get("slot_choices") or []) + list(cfg.get("late_choices") or ["21:00"]):
        ch, cm = map(int, str(c).split(":")[:2])
        if ch * 60 + cm >= f + gap:
            return f"{ch:02d}:{cm:02d}"
    return None


def next_slot(cfg, s):
    """the carousel time after `s` (the same day's later one, else the next day's first)"""
    s = s.astimezone(IST)
    later = [x for x in slots(cfg, s) if x > s]
    if later:
        return later[0]
    return slots(cfg, s + timedelta(days=1))[0]


def left_over(state, s):
    """owner 13 Dec: the story ids a carousel time `s` did not take (fewer than lowcar.min, or more than lowcar.max) - poster/lowcar.py
    writes them to its state; they wait for the next carousel"""
    try:
        return set((state or {}).get("left", {}).get(f"{s.astimezone(IST):%Y-%m-%d %H:%M}") or [])
    except Exception:
        return set()


def target(filed, cfg, sid=None, state=None):
    """owner 13 Dec ("no news lost"): the carousel a low-interest news waits for - slot_for, then, when that carousel left it over
    (fewer than 5 news, or past 7), the next carousel while the news is still fresh (at most fresh_hours, 24, after it was filed).
    None = a normal reel."""
    s = slot_for(filed, cfg)
    if s is None or not sid:
        return s
    fresh = timedelta(hours=float((cfg or {}).get("fresh_hours", 24)))
    for _ in range(4):
        if sid not in left_over(state, s):
            break
        n = next_slot(cfg, s)
        if n - filed.astimezone(IST) > fresh:
            return None      # never stale news in a carousel: it goes out as a reel (if the day's reel cap allows)
        s = n
    return s


def cutoff(cfg, day):
    """the LAST carousel time on `day` (news filed after it is a normal reel)"""
    return slots(cfg, day)[-1]


def slot_for(filed, cfg):
    """the carousel a low-interest news filed at `filed` goes into: the first carousel time of that day after it (None after the
    last one - that news would be half a day old by the next morning, so it is a normal reel)"""
    if filed is None:
        return None
    f = filed.astimezone(IST)
    return next((s for s in slots(cfg, f) if f < s), None)


def current_slot(cfg, now=None):
    """the carousel time the job serves now: the latest one today that has started (None before the first)"""
    now = (now or datetime.now(IST)).astimezone(IST)
    return next((s for s in reversed(slots(cfg, now)) if s <= now), None)


def waits(filed, cfg, now=None, sid=None, state=None):
    """True while a low-interest news filed at `filed` (IST datetime) waits for its carousel (target): until that carousel time +
    release_min (a carousel that failed never keeps news back: after that it is posted as a normal reel). owner 13 Dec: a news a
    carousel left over (state from poster/lowcar.py) waits for the next one while fresh."""
    s = target(filed, cfg, sid, state) if sid else slot_for(filed, cfg)
    if s is None:
        return False
    now = (now or datetime.now(IST)).astimezone(IST)
    return now < s + timedelta(minutes=int((cfg or {}).get("release_min", 90)))
