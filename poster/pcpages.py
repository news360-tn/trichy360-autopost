"""owner 20 Dec: three POWER-CUT-ONLY pages - Madurai 360, Ranipet 360, Kallakurichi 360 - run from this repository (no new repository).

For each page that is switched on (poster/pcpages.json "on" and the page's "on") AND has its GitHub secrets - either
IG_TOKEN_<PAGE> (Instagram only: the Instagram-login token, 60 days, refreshed every run) or FB_PAGE_ID_<PAGE> + FB_TOKEN_<PAGE> (the
Facebook page id and its page token: Instagram + Facebook; the Instagram account linked to that Facebook page is found with it) - this job:
  1. finds the power-cut notices of the page's district (Google News / Bing searches + the district's Dinamalar page),
  2. reads each notice laid out by day and substation (research_free/cutsplit.py, the same reader as the 7 pages), keeps only the
     substations of THIS district, and only the cuts of today (before "same_day_until_hour") or a later day that are not posted yet,
  3. writes the story with EVERY area name (cutsplit: split by substation when one reel would pass 88 s, never an area left out),
  4. makes the same power-cut reel as Trichy 360 (poster/post.py + reel/reel4.py: same sound, effects, colour, the owner's power-cut
     pictures) with the page's own logo, name and follow line,
  5. posts it to the page's Instagram (the file, Instagram API with Facebook login) and Facebook (video_reels).
The posted cuts are kept in poster/pcpages_state/<page>.json (the workflow commits it), so a cut is never posted twice.

  python poster/pcpages.py live           # live=<n>: the pages switched on that have their secrets (the workflow stops at 0)
  python poster/pcpages.py find [page]    # the notices it would post now (nothing made, nothing posted)
  python poster/pcpages.py run [page]     # make + post (PCPAGES_DRY=1: make the reel only, post nothing)
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _d in (HERE, ROOT / "research_free"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

CFG_FILE = HERE / "pcpages.json"
STATE_DIR = HERE / "pcpages_state"
OUT = ROOT / "out" / "pcpages"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
PAPERS = ("dinamalar.com", "dinamani.com", "dailythanthi.com", "maalaimalar.com", "hindutamil.in", "tamil.news18.com", "tamil.samayam.com", "tamil.timesnownews.com", "tamil.abplive.com", "abplive.com")
DRY = os.environ.get("PCPAGES_DRY", "") in ("1", "true", "yes")


def log(*a):
    print(datetime.datetime.now(IST).strftime("%H:%M:%S"), "[pcpages]", *a, flush=True)


def cfg():
    return json.loads(CFG_FILE.read_text(encoding="utf-8"))


def now_ist():
    return datetime.datetime.now(IST)


# ---------------------------------------------------------------- which pages run
def creds(key):
    import facebook
    return facebook.creds(key)


IG_HOST = "https://graph.instagram.com"
PAGE_NOW = ["a new page"]      # the page being worked on (for the stop message of poster/guard.py)


def ig_token(key):
    """owner 20 Dec ("today Instagram only"): the page's Instagram-login token (GitHub secret IG_TOKEN_<PAGE>) - no Facebook page needed"""
    import guard
    PAGE_NOW[0] = key
    if guard.is_off(key) or guard.stopped():
        return ""
    return os.environ.get("IG_TOKEN_" + re.sub(r"[^A-Z0-9]", "_", key.upper()), "").strip()


def page_state(key, c=None):
    """('live' | 'off' | 'no secrets', why) of one page"""
    c = c or cfg()
    p = (c.get("pages") or {}).get(key)
    if not p:
        return "off", "not a page of poster/pcpages.json"
    import guard
    if guard.is_off(key):      # owner 31 Dec: suspended by Instagram - nothing is tried, not even the token refresh
        return "off", guard.off_pages()[key]
    if guard.stopped():
        return "off", "posting is stopped on every page - " + guard.stopped()
    if not c.get("on") or not p.get("on"):
        return "off", "switched off in poster/pcpages.json (the owner switches it on after adding the secrets)"
    if not creds(key) and not ig_token(key):
        k = key.upper()
        return "no secrets", f"neither IG_TOKEN_{k} (Instagram only) nor FB_PAGE_ID_{k} + FB_TOKEN_{k} (Instagram + Facebook) is set"
    return "live", ""


def live_pages(only=None, c=None):
    c = c or cfg()
    out = []
    for key in c.get("pages") or {}:
        if only and key != only:
            continue
        st, why = page_state(key, c)
        log(f"{key}: {st}{' - ' + why if why else ''}")
        if st == "live":
            out.append(key)
    return out


# ---------------------------------------------------------------- the district (what cutsplit needs to tell our substations)
def modern_ta(t):
    """owner 23 Dec: Dinamani / Dinamalar write 'ர்' as 'ா்' (வீரா் = வீரர்) and 'ூ' as 'ுா' (உளுந்துார்பேட்டை): without this a town of the
    district is not found in its own news"""
    return str(t or "").replace("\u0bbe\u0bcd", "\u0bb0\u0bcd").replace("\u0bc1\u0bbe", "\u0bc2")


def _sq(t):
    return re.sub(r"[\s.]+", "", modern_ta(t))


class District:
    """the small district object cutsplit.own_sub / own_district read (has_place, other_district, SECTION_NAMES)"""

    def __init__(self, key, p):
        self.key = key
        self.p = p
        self.SECTION_NAMES = tuple(p.get("section_names") or [p["district_ta"]])
        self.towns = [t for t in (p.get("towns_ta") or []) + [p["district_ta"]] if t]
        import allnews
        own = set(self.SECTION_NAMES) | {p["district_ta"]}
        self.others = [d for d in allnews.TN_DISTRICTS if d not in own and not any(d.startswith(o) or o.startswith(d) for o in own)]

    def has_place(self, text):
        t = _sq(text)
        return any(_sq(w) and _sq(w) in t for w in self.towns)

    def names_other(self, text):
        t = _sq(text)
        return any(_sq(d) in t for d in self.others)

    def other_district(self, text):
        """names another district, or a town of the 7 pages' districts / the towns allnews knows elsewhere (Manapparai, Udumalai ...),
        and no town of ours"""
        if self.has_place(text):
            return False
        if self.names_other(text):
            return True
        import allnews
        t = _sq(text)
        return bool(allnews.has_place(text)) or any(_sq(w) and _sq(w) in t for w in allnews.OTHER_PLACES)

    def url_ours(self, u):
        """the paper's section of this district: Dinamalar '/tamil-nadu-district-news-<district>/', Dinamani '/edition-<x>/<district>/'
        (20 Dec: a Theni notice in the Madurai EDITION is not Madurai's), any other paper: the district word anywhere in the link"""
        words = [w.lower() for w in self.p.get("url_words") or []]
        m = re.search(r"dinamani\.com/all-editions/edition-[^/]+/([^/]+)/", u)
        if m:
            return any(w in m.group(1) for w in words)
        m = re.search(r"dinamalar\.com/news/([^/]+)/", u)
        if m:
            return bool(self.p.get("dinamalar") and self.p["dinamalar"] == m.group(1)) or (
                m.group(1).startswith("tamil-nadu-district-news-") and any(w in m.group(1) for w in words))
        return any(w in u for w in words)

    def article_ours(self, url, title, text=""):
        """the article is this district's own notice (owner 20 Dec: the WHOLE district, not only the listed towns): the paper's page of this
        district, or its headline - else the opening lines of the notice - names this district and no other"""
        u = str(url or "").lower()
        if self.url_ours(u):
            return True
        for t in (title, str(text or "")[:300]):
            if any(_sq(n) in _sq(t) for n in self.SECTION_NAMES) and not self.names_other(t):
                return True
        return False


LAST = {"why": ""}      # why the last our_blocks() call gave nothing (read by notices() for the log)
PERIOD = "காலை|முற்பகல்|மதியம்|பிற்பகல்|மாலை|இரவு"
TIME_LOOSE = re.compile(r"(?<![\d.:/\-])(" + PERIOD + r")?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(மணி)?\s*(?:முதல்|[-–—]+|to)\s*(" + PERIOD
                        + r")?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(மணி)?(?![\d/\-])")
NOT_PLACE = re.compile(r"மின்|மணி|பணி|காரண|தகவல்|பொறியாளர்|அறிவிப்பு|படிங்க|படிக்க|விமர்ச|மேலும்|செய்தி|ADDED|UPDATED|ரத்து|நிறுத்த|பகுதிகள்|பராமரிப்பு|துணை")
SKIP_LINE = re.compile(r"ADDED|UPDATED|இதையும் படி|அதிகம் விமர்ச|Also Read|தொடர்புடைய")
CUT_WORD = re.compile(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்த")
HDR = re.compile(r"^\s*(?:\d{1,2}\s*[).]\s*)?(?:\(?\d{1,2}[./]\d{1,2}[./]\d{2,4}\)?\s*)?((?:[\u0B80-\u0BFF.]+[ \t]*){1,4}?)\s*"
                 r"துணை\s*மின்\s*நிலைய(?:ம்|ங்கள்|த்தில்)?\s*[:：]?\s*(.*)$", re.S)
MON3 = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
BULLET = re.compile(r"\s*[・•●■▪◦]\s*|^\s*[*\-]\s+")


def _near_day(y, m, d, today):
    try:
        x = datetime.date(y, m, d)
    except ValueError:
        return None
    return x if today <= x <= today + datetime.timedelta(days=7) else None


def loose_time(t):
    """('காலை 9 மணி முதல் மாலை 5 மணி வரை', 'காலை 9 – மாலை 5') of '(காலை 9:00 - மாலை 5:00 மணி)' / '9 முதல் 5 வரை' - the dash form of
    Dinamalar's district notices (cutsplit's reader wants 'முதல் ... வரை'); None when no time"""
    for m in TIME_LOOSE.finditer(t or ""):
        p1, h1, m1, w1, p2, h2, m2, w2 = m.groups()
        if not (p1 or p2 or m1 or m2 or w1 or w2) or int(h1) > 24 or int(h2) > 24:
            continue
        if not p1 and int(h1) < 12:
            p1 = "காலை"
        if not p2:
            h2i = int(h2)
            p2 = "மதியம்" if h2i in (12, 1, 2, 3) else "மாலை" if h2i < 12 else ""
        lab = lambda p, h, mi: f"{p + ' ' if p else ''}{int(h)}{'.' + mi if mi and mi != '00' else ''}"
        a, b = lab(p1, h1, m1), lab(p2, h2, m2)
        return f"{a} மணி முதல் {b} மணி வரை", f"{a} – {b}"
    return None


def _date_tokens(t):
    import cutsplit
    return bool(cutsplit.MON_DAY.search(t) or cutsplit.DAY_MON.search(t) or cutsplit.NUM.search(t) or cutsplit.DAY_ONLY.search(t))


def published_day(art):
    import cutsplit
    t = str(art.get("published") or "")
    m = re.search(r"(20\d\d)-(\d\d)-(\d\d)", t)
    try:
        if m:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m, y = cutsplit.MON_DAY.search(t), re.search(r"(20\d\d)", t)
        if m and y and cutsplit._mon(m.group(1)):
            return datetime.date(int(y.group(1)), cutsplit._mon(m.group(1)), int(m.group(2)))
    except ValueError:
        return None
    return None


def slug_day(url, today):
    """'.../tomorrow-dec-22-power-outage/...' -> 22 Dec (None when the link has no date or it is not a coming day)"""
    m = re.search(r"(?:^|[-/])(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*-(\d{1,2})(?=[-/]|$)", str(url or "").lower().split("/news/")[-1])
    if not m:
        return None
    mo = MON3[m.group(1)]
    return _near_day(today.year + (1 if mo < today.month - 6 else 0), mo, int(m.group(2)), today)


def default_day(art, today):
    """(day, why): the day of a notice whose lists carry no date - the headline's date, the link's 'dec-22', else the headline's இன்று / நாளை /
    நாளை மறுநாள் counted from the day the paper published it. Never a guess without a published day (an old 'நாளை' notice would be re-posted)"""
    import cutsplit
    title = art.get("title") or ""
    d = cutsplit.cut_dates("மின்தடை " + title, "", today)
    if len(d) == 1:
        return d[0], ""
    if _date_tokens(title):
        return None, "the headline's date is not a coming day"
    d = slug_day(art.get("url"), today)
    if d:
        return d, ""
    k = 2 if "நாளை மறுநாள்" in title else 1 if "நாளை" in title else 0 if "இன்று" in title else None
    if k is None:
        return None, "no day in the headline"
    base = published_day(art)
    if not base:
        return None, "no published day for a relative day"
    x = base + datetime.timedelta(days=k)
    return (x, "") if today <= x <= today + datetime.timedelta(days=7) else (None, "the day has passed")


def loose_blocks(art, today):
    """[{day, time, subs, reason}] of a Dinamalar-district notice that is NOT laid out '<N>ம் தேதி' + numbered substations (Madurai
    'இன்று (டிச.22) காலை 9:00 மணி' + '・ a, b ・ c, d' lists; Kallakurichi '(29.08.2026) X துணை மின் நிலையம்: காலை 9:00 மணி முதல் ...'),
    read by CODE only (these pages never use an LLM). Walks the lines: a date / time line sets the day and the time, a substation line names
    the lists after it, every comma list of places is one group. A group without a day or a time is dropped (LAST['why'] says so)."""
    import cutsplit
    title = art.get("title") or ""
    body = str(art.get("text") or "")
    full = f"{title}\n{body}"
    LAST["why"] = ""
    if not cutsplit.CUT.search(full):
        LAST["why"] = "not a power-cut text"
        return []
    if re.search(r"ரத்து|ரத்தாகிறது|ஒத்திவைப்பு|cancel", title + " " + body[:300], re.I):
        LAST["why"] = "cancelled notice"
        return []
    fday, fwhy = default_day(art, today)
    ctx_day, ctx_time, name, stale = fday, None, "", False
    groups = []      # (day, time, substation name, areas)
    segs = []
    for line in cutsplit._fix(body).split("\n"):
        segs += [x.strip() for x in BULLET.split(line) if x and x.strip()]
    for seg in segs:
        if SKIP_LINE.search(seg) or seg.startswith("{"):
            continue
        dates = cutsplit.cut_dates("மின்தடை " + seg, "", today) if len(seg) < 200 else []
        tm = loose_time(seg)
        if len(dates) == 1 and (tm or len(seg) < 120):
            ctx_day, stale = dates[0], False
            ctx_time = None
        elif not dates and len(seg) < 200 and _date_tokens(seg) and (tm or CUT_WORD.search(seg)):
            stale = True      # a date that is past / too far: the lists under it are not for a coming day
        if tm:
            ctx_time = tm
        h = HDR.match(seg)
        rest = seg
        if h:
            name = re.sub(r"^\W+", "", h.group(1)).strip()
            rest = h.group(2)
        elif re.search(r"[:：]", seg):
            left, right = re.split(r"[:：]", seg, maxsplit=1)
            if (left.strip() and len(left.split()) <= 3 and re.fullmatch(r"[\u0B80-\u0BFF. ]+", left.strip())
                    and not NOT_PLACE.search(left) and "," in right):
                name, rest = left.strip(), right
        rest = TIME_LOOSE.sub(" ", rest)
        rest = re.sub(r"(?<![\u0B80-\u0BFF])(?:வரை|முதல்)(?![\u0B80-\u0BFF])", " ", rest)
        rest = re.sub(r"\(?\d{1,2}[./]\d{1,2}[./]\d{2,4}\)?", " ", rest)
        rest = re.sub(r"\((?:இன்று|நாளை மறுநாள்|நாளை)[^)]*\)|\(?(?:" + "|".join(cutsplit.MONTHS + list(cutsplit.SHORT)) + r")\.?\s*\d{1,2}\)?", " ", rest)
        rest = re.sub(r"^.*?(?:செய்யப்படும்\s*)?பகுதிகள்\s*[:：]\s*", "", rest) if re.search(r"பகுதிகள்\s*[:：]", rest) else rest      # owner 21 Dec: '... வரை மின்நிறுத்தம் செய்யப்படும் பகுதிகள் : a, b, c' (Kallakurichi 22 Dec)
        rest = rest.strip(" .;:-–")
        if not rest or not re.search(r"[\u0B80-\u0BFF]", rest):
            continue
        ents = [a.strip(" .;:()") for a in re.split(r"\s*[,،]\s*|\s+மற்றும்\s+", rest) if a.strip(" .;:()")]
        if len(ents) < 2:      # owner 21 Dec: Kallakurichi 22 Dec - places separated by full stops / dots / dashes, not commas
            alt = [a.strip(" .;:()") for a in re.split(r"\s*[,،;•·]\s*|(?<=[\u0B80-\u0BFF])\s*\.\s+|\s+[-–]\s+|\s+மற்றும்\s+", rest) if a.strip(" .;:()")]
            if len(alt) > len(ents):
                ents = alt
        if not ents or any(NOT_PLACE.search(a) or len(a) > 40 or not re.search(r"[\u0B80-\u0BFF]", a) or len(a.split()) > 5 for a in ents):
            continue
        if len(ents) < 2 and not (h or name):
            continue
        if stale:
            continue
        groups.append((ctx_day, ctx_time, name, ents))
        if not h:
            name = ""
    blocks, why = {}, []
    flat = re.sub(r"\s+", " ", body)      # owner 21 Dec: a time cut by a line break ('காலை 10.00 மணி முதல்' / 'மதியம் 3.00 மணி வரை') - taken only when the whole text holds ONE time
    only = {loose_time(m.group(0)) for m in TIME_LOOSE.finditer(flat) if loose_time(m.group(0))}
    one_time = next(iter(only)) if len(only) == 1 else None
    for day, tm, nm, areas in groups:
        if not day:
            why.append(fwhy or "no day")
            continue
        tm = tm or one_time
        if not tm:
            why.append("no time")
            continue
        k = (day, tm[0])
        if k not in blocks:
            blocks[k] = {"day": day, "time": tm, "subs": [], "reason": cutsplit._reason(full[:1500])}
        blocks[k]["subs"].append({"name": nm, "areas": list(dict.fromkeys(areas)), "office": ""})
    if not blocks:
        LAST["why"] = ("lists dropped: " + ", ".join(sorted(set(why)))) if why else "no place list read"
        if not why:
            LAST["raw"] = full[:700].replace("\n", " | ")      # owner 21 Dec: the log shows what could not be read
    return [blocks[k] for k in sorted(blocks)]


def our_blocks(art, dist, today):
    """[(block, [our substations])] of one article: a notice laid out by day and substation (Dinamalar, Dinamani), by district (Samayam), or -
    when neither reader finds a layout - the loose reader (these pages have no LLM writer to fall back on: a notice the readers cannot lay
    out would be lost, owner 21 Dec)"""
    import cutsplit
    title, text = art.get("title") or "", art.get("text") or ""
    out = []
    LAST["why"] = ""
    blocks = cutsplit.parse_notice(f"{title}\n{text}", today)
    if blocks:
        ours = dist.article_ours(art.get("url"), title, text)
        for b in blocks:
            if ours:      # the district's own notice: every substation, except one whose office / areas are another district's
                mine = [s for s in b["subs"] if not dist.other_district(" ".join([s.get("name") or "", s.get("office") or ""]))]
            else:
                mine = [s for s in b["subs"] if cutsplit.own_sub(s, dist)]
            if mine:
                out.append((b, mine))
        return out
    secs = cutsplit.parse_districts(text, title, today)
    for b in secs:
        if cutsplit.own_district(b["district"], dist):
            out.append((b, list(b["subs"])))
    if out:
        return out
    if secs:
        LAST["why"] = "no section of this district"
        return []
    if not dist.article_ours(art.get("url"), title, text):      # a state-wide text without sections is not read loosely
        LAST["why"] = "layout not read and not this district's page"
        return []
    for b in loose_blocks(art, today):
        mine = [s for s in b["subs"] if dist.has_place(s.get("name") or "") or not dist.names_other(" ".join([s.get("name") or ""] + list(s.get("areas") or [])[:1]))]
        if mine:
            out.append((b, mine))
    return out


def cut_fresh(day, today, now=None, c=None):
    """a cut of a later day, or of today before the hour in pcpages.json same_day_until_hour (14:00) - never a cut that is over"""
    now = now or now_ist()
    c = c or cfg()
    if day > today:
        return True
    return day == today and now.hour < int(c.get("same_day_until_hour") or 14)


# ---------------------------------------------------------------- what is posted (poster/pcpages_state/<page>.json)
def state_file(key):
    return STATE_DIR / f"{key}.json"


def load_state(key):
    try:
        return json.loads(state_file(key).read_text(encoding="utf-8"))
    except Exception:
        return {"posted": [], "tries": {}}


def save_state(key, st):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    cut = (now_ist() - datetime.timedelta(days=20)).date().isoformat()
    st["posted"] = [r for r in st.get("posted") or [] if str(r.get("day") or "") >= cut]
    if "news" in st:      # owner 22 Dec: the important news of poster/pcnews.py (a list apart from the cuts)
        st["news"] = [r for r in st["news"] if str(r.get("at") or "")[:10] >= cut]
    if "news_seen" in st:
        cut3 = (now_ist() - datetime.timedelta(days=3)).date().isoformat()
        st["news_seen"] = {u: d for u, d in st["news_seen"].items() if str(d) >= cut3}
    state_file(key).write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def filed_rows(st):
    """the rows cutsplit.sub_covered reads: (cut days, squashed areas + headline, squashed headline)"""
    import cutsplit
    rows = []
    for r in st.get("posted") or []:
        try:
            d = datetime.date.fromisoformat(r["day"])
        except Exception:
            continue
        areas = " ".join(a for s in r.get("subs") or [] for a in s.get("areas") or [])
        rows.append(({d}, cutsplit._squash(f"{r.get('headline', '')} {areas}"), cutsplit._squash(r.get("headline", ""))))
    return rows


def posted_today(st, today=None):
    today = (today or now_ist().date()).isoformat()
    return sum(1 for r in st.get("posted") or [] if str(r.get("at") or "")[:10] == today and (r.get("ig") or r.get("fb")))


def gap_left(st, now=None, c=None):
    """owner 21 Dec (insights: two power-cut reels of one district compete with each other): minutes still to wait before this page may post
    another power-cut reel - pcpages.json "cut_gap_min" (30) after its last posted one. 0 = free. Nothing is dropped: a reel that waits stays
    in the notice list and the next run (every 30 minutes) posts it."""
    gap = float((c or cfg()).get("cut_gap_min") or 0)
    now = now or now_ist()
    last = None
    for r in (st.get("posted") or []) + ((st.get("news") or []) if gap >= 60 or (c or cfg()).get("gap_for_all") else []):      # owner 31 Dec: the gap counts from EVERY post, a news too
        if not (r.get("ig") or r.get("fb")):
            continue
        try:
            t = datetime.datetime.fromisoformat(str(r.get("at")))
        except ValueError:
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=now.tzinfo)
        last = t if last is None or t > last else last
    if gap <= 0 or last is None:
        return 0.0
    return max(0.0, gap - (now - last).total_seconds() / 60)


def fb_posts_today(st, today=None):
    """Facebook posts of this page today: power cuts + news (poster/pcnews.py)"""
    today = (today or now_ist().date()).isoformat()
    return sum(1 for r in (st.get("posted") or []) + (st.get("news") or []) if r.get("fb") and str(r.get("at") or "")[:10] == today)


def fb_room(st, c=None, today=None):
    """owner 22 Dec: Facebook posts of this page still allowed today - the hard maximum "fb_daily_max" (10) for power cuts and news together"""
    return int((c or cfg()).get("fb_daily_max") or 10) - fb_posts_today(st, today)


def story_id(key, day, subs):
    h = hashlib.sha1(json.dumps([[s.get("name"), s.get("areas")] for s in subs], ensure_ascii=False).encode()).hexdigest()[:6]
    return f"{key.upper()}-PC-{day:%Y%m%d}-{h}"


# ---------------------------------------------------------------- finding the notices
def queries(p):
    d = p["district_ta"]
    q = [f"{d} மின்தடை", f"{d} நாளை மின்தடை", f"{d} மின் நிறுத்தம்", f"{d} மாவட்டம் மின்தடை பகுதிகள்"]
    q += [f"{t} மின்தடை" for t in (p.get("towns_ta") or [])[1:4]]
    q += [f"{p['district_en']} power shutdown", f"{p['district_en']} power cut tomorrow affected areas",
          f"{d} மின்நிறுத்தம் நாளை ABP நாடு", f"{d} மின்தடை டைம்ஸ் நவ் தமிழ்"]      # owner 21 Dec: the Madurai notices were on ABP Nadu / Times Now Tamil
    return q


def find_links(key, p):
    """[{url, title, source, published}] power-cut links of this district (searches + the district's Dinamalar page)"""
    import allnews
    import cutsplit
    import freshness
    items = []
    for page in [x for x in [p.get("dinamalar")] + list(p.get("dinamalar_more") or []) if x]:
        try:
            h = allnews._get(f"https://www.dinamalar.com/news/{page}").text
            got = 0
            for m in re.finditer(r'(?:https://www\.dinamalar\.com)?(/news/[a-z0-9-]+/(?:\d{6,}/[a-z0-9-]+|[a-z0-9-]+/\d{6,}))', h):
                # owner 23 Dec: the page lists both '<id>/<slug>' and '<slug>/<id>'; only the second opens (the first gave 404, the notice was lost)
                u = "https://www.dinamalar.com" + re.sub(r"/(\d{6,})/([a-z0-9-]+)$", r"/\2/\1", m.group(1))
                if u in [x["url"] for x in items]:
                    continue
                if cutsplit.power_slug(u):
                    items.append({"url": u, "title": "", "source": "தினமலர்", "published": ""})
                    got += 1
            log(f"{key}: Dinamalar page {page}: {got} power-cut link(s)")
        except Exception as e:
            log(f"{key}: Dinamalar page {page} not read: {str(e)[:100]}")
    # owner 21 Dec: links the owner found by hand (poster/pcpages_links.txt: 'madurai https://...' per line) are always read
    try:
        for ln in open(os.path.join(os.path.dirname(__file__), "pcpages_links.txt"), encoding="utf-8"):
            w = ln.split()
            if len(w) == 2 and w[0] == key and w[1].startswith("http"):
                items.append({"url": w[1], "title": "", "source": "owner", "published": ""})
    except OSError:
        pass
    for q in queries(p):
        for fn in (allnews.from_google, allnews.from_bing):
            try:
                items += [x for x in fn(q) if freshness.is_power_cut(x.get("title", ""))]
            except Exception as e:
                log(f"{key}: {fn.__name__} '{q}' failed: {str(e)[:80]}")
    out, seen = [], set()
    for it in items:
        u = it.get("url") or ""
        if "news.google.com" in u:
            try:
                u = allnews.resolve(u)
            except Exception:
                continue
        u = u.split("#")[0]
        if not any(d in u for d in PAPERS) or u in seen:
            continue
        seen.add(u)
        out.append(dict(it, url=u))
    log(f"{key}: {len(out)} power-cut link(s)")
    return out


def notices(key, p, st=None, today=None, links=None, read=None):
    """[(day, block, substations, article)] - this district's cuts not posted yet, soonest first; every substation of a day once"""
    import allnews
    import cutsplit
    today = today or now_ist().date()
    st = st if st is not None else load_state(key)
    dist = District(key, p)
    rows = filed_rows(st)
    read = read or allnews.article_any
    taken = []      # substations taken from an earlier article in this run (two papers print the same notice)
    out = []
    for it in (links if links is not None else find_links(key, p)):
        try:
            art = read(it["url"]) or {}
        except Exception as e:
            log(f"{key}: not opened {it['url'][:90]}: {str(e)[:80]}")
            continue
        art = dict(art, url=it["url"], title=art.get("title") or it.get("title") or "", source=it.get("source") or art.get("source") or "")
        try:      # owner 21 Dec: one notice the readers cannot lay out (or that raises) never blocks the other notices
            got = our_blocks(art, dist, today)
        except Exception as e:
            log(f"{key}: SKIPPED {it['url'][:90]}: reader error {type(e).__name__}: {str(e)[:100]}")
            continue
        log(f"{key}: {it['url'][:80]} - {len(got)} cut day(s) of this district: "
            + (", ".join(f"{b['day']:%d %b} {len(m)} substation(s)" + ("" if cut_fresh(b["day"], today) else " (over)") for b, m in got) or "none"))
        if not got:      # say WHY (and what the text looks like, so a layout the readers do not know shows in the log)
            log(f"{key}:   skipped: {LAST['why'] or 'no cut day of this district'}; title '{art['title'][:60]}', text {len(art.get('text') or '')} chars: "
                + re.sub(r"\s+", " ", str(art.get("text") or "")[:(900 if str(LAST.get("why") or "").startswith(("lists dropped", "no place")) else 160)]))
        for b, mine in got:
            if not cut_fresh(b["day"], today):
                continue
            fresh = [s for s in mine if not cutsplit.sub_covered(b["day"], s, rows + taken)]
            if not fresh:
                log(f"{key}:   {b['day']:%d %b}: already posted / taken from another paper")
                continue
            for s in fresh:
                taken.append(({b["day"]}, cutsplit._squash(" ".join(s["areas"])), ""))
            out.append((b["day"], b, fresh, art))
    out.sort(key=lambda x: x[0])
    return out


# ---------------------------------------------------------------- the story, the reel, the caption
EN_WHEN = {"இன்று": "today", "நாளை": "tomorrow", "நாளை மறுநாள்": "day after tomorrow"}


def when_title(day, today):
    """'நாளை' / 'இன்று' / 'நாளை மறுநாள்' / 'டிச.25' - the day word of the headline"""
    import cutsplit
    return cutsplit.when_word(day, today) or f"{cutsplit.MONTHS[day.month - 1]} {day.day}".replace("டிசம்பர் ", "டிச.")


def title_for(p, day, time_long, today):
    """owner 21 Dec (insights: power-cut posts do best with a clear '<town/district> நாளை மின்தடை: <time>' title, no count line); the date is in it"""
    import cutsplit
    return f"{p['district_ta']} {cutsplit.dated(day, today)} மின்தடை: {time_long}"      # owner 21 Dec: with the date ('மதுரை நாளை (டிசம்பர் 22) மின்தடை: காலை 9 ...')


def stories(key, p, day, block, subs, art, today=None):
    """[row] - one per group of substations that fits one reel (cutsplit.pack_subs: never inside a substation's list)"""
    import cutsplit
    import cutshare
    today = today or now_ist().date()
    rows = []
    for mine in cutsplit.pack_subs(block, subs, today):
        d = cutsplit._draft(block, mine, p["district_ta"], p["follow"], today, cutshare)
        head = title_for(p, day, block["time"][0], today)
        spec = dict(d["slides_spec"], hl1=f"{p['district_ta']} {when_title(day, today)} மின்தடை", hl2=block["time"][0] if len(block["time"][0]) <= 44 else block["time"][1])
        try:      # owner 22 Dec: the hook names the well-known town the areas belong to (research_free/cuttown.py + towns.json), never only the district
            import cuttown
            res_, ld_ = cutshare.town_leads(key, [{"name": s["name"], "areas": list(s["areas"])} for s in mine])
            if ld_.get("hook"):
                head = cuttown.retitle(head, ld_["hook"]) or head
                spec["hl1"] = cuttown.retitle(spec["hl1"], ld_["hook"], limit=46) or spec["hl1"]
                if res_.get("kind") == "town" and len(res_.get("names") or []) == 1:
                    town_ = res_["names"][0]      # owner 23 Dec: a town that is the district's own name is said once ("கள்ளக்குறிச்சி", not twice)
                    spec["loc"] = town_ if town_ == p["district_ta"] else f"{town_}, {p['district_ta']}"
                d["reel_script"] = cuttown.reword_voice(d["reel_script"], [p["district_ta"]], ld_["voice"])
        except Exception as e:
            log(f"{key}: town hook skipped: {str(e)[:100]}")
        cap = d["caption"].split("\n")
        if cap and cap[0].startswith("⚡"):
            cap[0] = f"⚡ {head}"
        rows.append({"story_id": story_id(key, day, mine), "headline_ta": head,
                     "headline_en": f"{p['district_en']} power cut {EN_WHEN.get(cutsplit.when_word(day, today)) or day.strftime('%d %b')}: {block['time'][1]}",
                     "category": "மின் தடை", "location": d["location"], "reel_script": d["reel_script"], "caption": "\n".join(cap),
                     "slides_spec": spec, "source": art.get("url") or "", "source_name": art.get("source") or "",
                     "published": art.get("published") or "", "researched": now_ist().isoformat(timespec="seconds"),
                     "_day": day.isoformat(), "_subs": d["_cut_subs"]})
    return rows


SHARE_CALL = "📤 உங்கள் ஊரா? ஷேர் பண்ணுங்க"
TAG_CALL = "👥 அக்கம்பக்கத்தினரையும் Tag பண்ணுங்க"      # owner 21 Dec


def caption(p, row):
    lines = [row["caption"].replace("உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏",
                                     f"{SHARE_CALL}\n{TAG_CALL}\n{p['label']} - மின்தடை அறிவிப்புகளுக்கு Follow செய்யுங்கள் 🙏")]
    lines += ["", " ".join(p.get("hashtags") or [])]      # owner 26 Dec: a power cut names no source
    return "\n".join(lines)[:2200]


def make_reel(key, p, row, images=None):
    """the Trichy reel with this page's logo / name / follow line; returns the mp4 path. A power cut takes the owner's pictures; the news of
    poster/pcnews.py passes its own picture in images"""
    import post
    post.PAGE = key
    post.FOLLOW_LINE = p["follow"]
    post.PROMO_NOW = None
    post.CONFIG = dict(post.CONFIG, map_intro=False)      # the opening zoom is the Trichy map - never on another district's reel
    os.environ["REEL_OUTRO_EN"] = p["outro_en"]
    os.environ["REEL_NO_MAP"] = "1"
    work = OUT / row["story_id"]
    work.mkdir(parents=True, exist_ok=True)
    images = images or post.owner_cut_files(row, work)
    if not images:
        raise RuntimeError("the owner's power-cut pictures (reel/assets/powercut) were not found")
    spec = dict(row["slides_spec"], date=post.chip_date(row))
    return post.render_reel(row, spec, images, work)


# ---------------------------------------------------------------- posting (Instagram file upload, Facebook video_reels)
def _host(key):
    def up(path, kind="video"):
        import r2host
        return r2host.put_file(path, kind, key)
    return up


def ai_label(method, path, data):
    """owner 31 Dec: every post carries Instagram's "AI info" label (these pages never sent it until today). Refused = the post is not made; never without it"""
    if method == "POST" and path.endswith("/media") and not data.get("is_carousel_item") and data.get("media_type") != "STORIES":
        return dict(data, is_ai_generated="true")
    return data


def _ig(method, path, tok, **data):
    import guard
    guard.check(PAGE_NOW[0])
    import requests
    import safeerr      # noqa: E402,F401 - errors without the token (public logs)
    ver = os.environ.get("IG_API_VERSION", "v23.0")
    data = ai_label(method, path, dict(data, access_token=tok))
    r = requests.request(method, f"{IG_HOST}/{ver}/{path}", params=data if method == "GET" else None,
                         data=data if method == "POST" else None, timeout=120)
    try:
        j = r.json()
    except ValueError:
        j = {"error": r.text[:200]}
    if r.status_code >= 400 or "error" in j:
        guard.saw(PAGE_NOW[0], j.get("error", j))
        raise RuntimeError(f"Instagram {path.split('/')[-1]}: {str(j.get('error', j))[:250]}")
    return j


def ig_token_days(key, tok):
    """the Instagram-login token lives 60 days: refreshed once a run (Meta extends it); the days left are logged, a warning under 10"""
    try:
        import requests
        import safeerr      # noqa: E402,F401 - errors without the token (public logs)
        r = requests.get(f"{IG_HOST}/refresh_access_token", params={"grant_type": "ig_refresh_token", "access_token": tok}, timeout=60)
        days = int((r.json() or {}).get("expires_in") or 0) // 86400 if r.status_code == 200 else None
        if r.status_code != 200:
            log(f"{key}: Instagram token refresh refused (HTTP {r.status_code}): {r.text[:160]} - RENEW IG_TOKEN_{key.upper()}")
    except Exception as e:
        log(f"{key}: Instagram token refresh not done: {str(e)[:100]}")
        days = None
    if days is not None:
        log(f"{key}: Instagram token valid for about {days} more days" + (" - RENEW IG_TOKEN_" + key.upper() + " SOON" if days < 10 else ""))
    return days


def token_problem(msg):
    """Instagram / Facebook said the token is expired, invalid or lacks a permission (OAuthException code 190 / 102 / 10 / 200, 'access token')"""
    return bool(re.search(r"OAuthException|access token|\b(?:190|102|463|467)\b|session (?:has )?expired|permission", str(msg or ""), re.I))


def post_instagram_login(key, path, cap):
    """(media id, link) with the Instagram-login token: Meta takes only a LINK here, so the reel goes to R2 first"""
    tok = ig_token(key)
    ig_token_days(key, tok)
    me = _ig("GET", "me", tok, fields="user_id,username")
    uid = me.get("user_id") or me.get("id")
    log(f"{key}: Instagram account @{me.get('username')}")
    url = _host(key)(path)
    cid = _ig("POST", f"{uid}/media", tok, media_type="REELS", video_url=url, caption=cap, share_to_feed="true", thumb_offset="900")["id"]
    end = time.time() + 600
    while time.time() < end:
        time.sleep(10)
        s = _ig("GET", cid, tok, fields="status_code").get("status_code")
        if s == "FINISHED":
            break
        if s in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the reel ({s})")
    else:
        raise RuntimeError("Instagram still processing after 10 minutes")
    mid = _ig("POST", f"{uid}/media_publish", tok, creation_id=cid)["id"]
    try:
        link = _ig("GET", mid, tok, fields="permalink").get("permalink") or ""
    except Exception:
        link = ""
    return mid, link


def post_instagram(key, path, cap):
    """(media id, link): the reel FILE to the Instagram account linked to the page's Facebook page; the R2 link when the file is refused"""
    import facebook
    import igdirect
    import localmedia
    if not creds(key):      # Instagram only (no Facebook page yet)
        return post_instagram_login(key, path, cap)
    d = igdirect.ready(key, fresh=True)
    if not d:
        raise RuntimeError("the Facebook page is not linked to an Instagram professional account, or the token lacks instagram_basic / "
                           "instagram_content_publish")
    ig_id, tok = d
    prm = dict(media_type="REELS", caption=cap, share_to_feed="true", thumb_offset="900")
    try:
        c = facebook._call("POST", f"{ig_id}/media", tok, upload_type="resumable", **ai_label("POST", "/media", prm))
        cid = c["id"]
        uri = str(c.get("uri") or "")
        localmedia.send(uri if uri.startswith("https://rupload.facebook.com/") else igdirect.upload_url(cid), tok, str(path))
    except Exception as e:
        log(f"{key}: Instagram file upload not used ({str(e)[:150]}) - the R2 link is sent")
        c = facebook._call("POST", f"{ig_id}/media", tok, video_url=_host(key)(path), **ai_label("POST", "/media", prm))
        cid = c["id"]
    end = time.time() + 600
    while time.time() < end:
        time.sleep(10)
        s = facebook._call("GET", cid, tok, fields="status_code,status").get("status_code")
        if s == "FINISHED":
            break
        if s in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the reel ({s})")
    else:
        raise RuntimeError("Instagram still processing after 10 minutes")
    mid = facebook._call("POST", f"{ig_id}/media_publish", tok, creation_id=cid)["id"]
    try:
        link = facebook._call("GET", mid, tok, fields="permalink").get("permalink") or ""
    except Exception:
        link = ""
    return mid, link


def link_record(rec, mid, row):
    """owner 31 Dec: the post's media id and, when it offers its article by private message, "lk" + the official site (poster/linkdm.py). Never raises"""
    try:
        import post
        rec["media_id"] = str(mid or "")
        if post.link_known(row):
            rec["lk"] = 1
            rec.update({k: v for k, v in post.link_info(row).items() if v})
    except Exception as e:
        log("link record skipped:", str(e)[:120])


def first_comment(key, mid, row):
    """the page's own first comment under a news reel (post.source_comment). Never raises: the reel is posted already"""
    try:
        import facebook
        import igdirect
        import post
        msg = post.source_comment(row) if post.CONFIG.get("first_comment") else ""
        if not msg or not mid:
            return
        if not creds(key):
            _ig("POST", f"{mid}/comments", ig_token(key), message=msg)
        else:
            facebook._call("POST", f"{mid}/comments", igdirect.ready(key)[1], message=msg)
        log(f"{key}: first comment added")
    except Exception as e:
        log(f"{key}: first comment not added (the reel is fine): {str(e)[:200]}")


def facebook_on(key, c=None):
    """owner 24 Dec: these pages post to Instagram ONLY (pcpages.json "facebook": false) - no Facebook post, also when the page's Facebook
    secrets are set; YouTube is never used"""
    return bool((c or cfg()).get("facebook")) and bool(creds(key))


def total_today(st, today=None):
    """owner 24 Dec: every post of this page today - power cuts and news together"""
    today = today or now_ist().date()
    return posted_today(st, today) + sum(1 for r in st.get("news") or [] if str(r.get("at") or "")[:10] == today.isoformat() and (r.get("ig") or r.get("fb")))


def post_facebook(key, path, cap):
    import facebook
    import localmedia
    pid, tok = creds(key)
    localmedia.set_uploader(_host(key))
    return facebook.publish_reel(pid, tok, localmedia.ref(path), cap)


# ---------------------------------------------------------------- the run
def run_page(key, c=None, today=None, dry=None):
    """the power cuts first (as before), then - owner 22 Dec - at most one important news (poster/pcnews.py: daily cap, hours, gap)"""
    c = c or cfg()
    return run_cuts(key, c, today, dry) + run_news_step(key, c, dry)


def run_news_step(key, c=None, dry=None):
    c = c or cfg()
    try:
        import pcnews
        return pcnews.run_news(key, c["pages"][key], c, dry)
    except Exception as e:      # the news never stops the power cuts or the other pages
        log(f"{key}: news step failed: {type(e).__name__}: {str(e)[:200]}")
        return 0


def run_cuts(key, c=None, today=None, dry=None):
    c = c or cfg()
    dry = DRY if dry is None else dry
    p = c["pages"][key]
    st = load_state(key)
    if total_today(st) >= int(c.get("daily_max") or 10):      # owner 24 Dec: a power cut is never missed - the day's 10 stop the news only (pcnews.room)
        log(f"{key}: {total_today(st)} posts today (daily_max {c.get('daily_max')}) - only power cuts still post")
    done = 0
    for day, block, subs, art in notices(key, p, st, today):
        try:      # one notice that cannot be written never blocks the next ones
            rows = stories(key, p, day, block, subs, art, today)
        except Exception as e:
            log(f"{key}: SKIPPED the {day:%d %b} notice {str(art.get('url'))[:80]}: story not written ({type(e).__name__}: {str(e)[:120]})")
            continue
        for row in rows:
            if done >= int(c.get("max_per_run") or 2):
                return done
            sid = row["story_id"]
            wait = gap_left(st, None, c)
            if wait > 0 and not dry:      # owner 21 Dec: 30 minutes between two power-cut reels of one district
                if wait <= 12:      # a few minutes short (the last post ended after the run started): wait here, then post
                    log(f"{key}: waiting {wait:.0f} min for the gap before a power cut")
                    time.sleep(wait * 60)
                else:
                    log(f"{key}: {sid} waits - the last power cut was posted less than {c.get('cut_gap_min')} minutes ago (the next run posts it)")
                    return done
            if int((st.get("tries") or {}).get(sid) or 0) >= 3:
                log(f"{key}: {sid} failed 3 times - left out")
                continue
            log(f"{key}: {sid} {row['headline_ta']} ({sum(len(s['areas']) for s in row['_subs'])} areas)")
            try:
                mp4 = make_reel(key, p, row)
            except Exception as e:
                log(f"{key}: reel not made: {str(e)[:200]}")
                st.setdefault("tries", {})[sid] = int(st.get("tries", {}).get(sid) or 0) + 1
                save_state(key, st)
                continue
            if dry:
                log(f"{key}: DRY - reel made, nothing posted: {mp4}")
                done += 1
                continue
            cap = caption(p, row)
            rec = {"story": sid, "day": row["_day"], "headline": row["headline_ta"], "subs": row["_subs"], "source": row["source"],
                   "at": now_ist().isoformat(timespec="seconds"), "ig": "", "fb": "", "errors": []}
            try:
                mid, link = post_instagram(key, mp4, cap)
                rec["ig"], rec["at"] = link or mid, now_ist().isoformat(timespec="seconds")      # 31 Dec: the hour counts from here
                log(f"{key}: Instagram posted {rec['ig']}")
            except Exception as e:
                rec["errors"].append("instagram: " + str(e)[:200])
                log(f"{key}: Instagram not posted: {str(e)[:200]}")
            try:
                if facebook_on(key, c) and fb_room(st, c) > 0:      # Instagram only until the page's Facebook secrets are added; owner 22 Dec: 10 a day at most (cuts + news)
                    vid, link = post_facebook(key, mp4, cap)
                    rec["fb"] = link or vid
                    log(f"{key}: Facebook posted {rec['fb']}")
            except Exception as e:
                rec["errors"].append("facebook: " + str(e)[:200])
                log(f"{key}: Facebook not posted: {str(e)[:200]}")
            if rec["ig"] or rec["fb"]:
                st.setdefault("posted", []).append(rec)      # never posted twice (a platform that failed is told in the log)
                done += 1
            elif any(token_problem(e) for e in rec["errors"]):
                # owner 21 Dec: a dead / expired token is not the notice's fault - it must not use up the 3 tries (the cut would be left out
                # for good after the owner renews the token); the page stops, the other pages go on
                log(f"{key}: TOKEN PROBLEM - renew IG_TOKEN_{key.upper()}; the notice stays for the next run ({rec['errors'][0][:120]})")
                save_state(key, st)
                return done
            else:
                st.setdefault("tries", {})[sid] = int(st.get("tries", {}).get(sid) or 0) + 1
            save_state(key, st)
    return done


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "run"
    only = argv[2] if len(argv) > 2 else None
    c = cfg()
    if cmd == "status":
        for key in c["pages"]:
            print(key, *page_state(key, c))
        return 0
    if cmd == "live":      # the workflow's gate: nothing is installed or made while no page is live
        print(f"live={len(live_pages(only, c))}")
        return 0
    if cmd == "find":
        for key in ([only] if only else list(c["pages"])):
            for day, block, subs, art in notices(key, c["pages"][key], today=None):
                print(key, day, art.get("url"), "|", "; ".join(f"{s['name']}: {len(s['areas'])}" for s in subs))
        return 0
    keys = ([only] if only and DRY else live_pages(only, c))
    if not keys:
        log("no power-cut page is live - nothing to do")
        return 0
    for key in keys:      # owner 22 Dec: every page's power cuts FIRST (a slow news writer never delays another page's cut), then the news
        try:
            run_cuts(key, c)
        except Exception as e:
            log(f"{key}: run failed: {str(e)[:300]}")
    for key in keys:
        run_news_step(key, c)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
