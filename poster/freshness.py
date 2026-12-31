"""Date checks for announcement-type news (power cuts, job fairs / interviews, camps, 'today' / 'tomorrow' items):
such a story is only worth posting while the date it announces has not passed. Pure functions, used by the poster and by the collector."""
import datetime, re

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
EN_M = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
TA_FULL = {"ஜனவரி": 1, "பிப்ரவரி": 2, "மார்ச்": 3, "ஏப்ரல்": 4, "மே": 5, "ஜூன்": 6, "ஜூலை": 7, "ஆகஸ்ட்": 8, "செப்டம்பர்": 9, "அக்டோபர்": 10, "நவம்பர்": 11, "டிசம்பர்": 12}
TA_ABB = {"ஜன": 1, "பிப்": 2, "மார்": 3, "ஏப்": 4, "ஆக": 8, "செப்": 9, "அக்": 10, "நவ": 11, "டிச": 12}
TRIGGER = re.compile(r"மின்\s?தடை|power\s?cut|shutdown|வேலைவாய்ப்பு|job\s?fair|interview|recruitment|camp\b|முகாம்|நேர்முகத்|walk-?in|இன்று|நாளை|tonight|\btoday\b|\btomorrow\b", re.I)
SHUT = re.compile(r"மின்\s?தடை|power\s?cut|shutdown", re.I)
TODAY = re.compile(r"இன்று|\btoday\b|tonight", re.I)
# owner 14 Dec: 'நாளை மறுநாள்' (the day after tomorrow) is never நாளை - its cut is 2 days after the paper, not 1
TOMORROW = re.compile(r"நாளை(?!\s*மறு\s*(?:நாள்|தினம்))|(?<!after\s)\btomorrow\b", re.I)
DAY_AFTER = re.compile(r"நாளை\s*மறு\s*(?:நாள்|தினம்)|\bday\s+after\s+tomorrow\b", re.I)


def _cutdate():
    """owner 11 Dec: the power-cut day reader shared by all 7 pages (poster/cutdate.py)"""
    import os as _o, sys as _s
    p = _o.path.dirname(_o.path.abspath(__file__))
    if p not in _s.path:
        _s.path.append(p)
    import cutdate
    return cutdate


def word_day(text, pub):
    """owner 14 Dec: the day a text names in words, counted from `pub` (the paper's day): நாளை = pub + 1, நாளை மறுநாள் = pub + 2
    (both in one text = the first of them); None when it names neither"""
    if not pub:
        return None
    if TOMORROW.search(text or ""):
        return pub + datetime.timedelta(days=1)
    if DAY_AFTER.search(text or ""):
        return pub + datetime.timedelta(days=2)
    return None


def _mon_en(t):
    return EN_M.get(t[:3].lower())


def near_year(ref, month, day):
    """owner 29 Dec: the date of a day and month written without a year, seen from `ref`: 'ஜன. 8' read on 29 December is next year's
    (Tirupur: a job fair on 8 January and a power cut on 2 January were refused as "has passed"), 'டிச. 30' read on 2 January last year's"""
    d = datetime.date(ref.year, month, day) if (month, day) != (2, 29) else datetime.date(ref.year, 2, 28)
    y = ref.year + (1 if (d - ref).days < -200 else -1 if (d - ref).days > 300 else 0)
    return datetime.date(y, month, day)


def dates_in(text, year):
    """explicit dates ('23 Oct', 'Oct 23', '23 அக்டோபர்', 'அக். 23') found in the text -> list of date objects. `year`: a year, or
    the day the text is read on (then each date gets the year near that day, see near_year)"""
    out = []
    pats_en = [(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*", 1, 2),
               (r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})\b", 2, 1)]
    for p, di, mi in pats_en:
        for m in re.finditer(p, text, re.I):
            out.append((int(m.group(di)), _mon_en(m.group(mi))))
    tamil_mon = "|".join(sorted(list(TA_FULL) + list(TA_ABB), key=len, reverse=True))
    tam = {**TA_ABB, **TA_FULL}
    def word(m, mon, dot):
        """owner 30 Dec: 'ஆக' beside a number is mostly the word 'as' ('முட்டை விலை ரூ.6-ஆக' was read as 6 August, the news was thrown away): a month only with its dot, never after a price"""
        return mon == "ஆக" and (not dot or bool(re.search(r"(?:ரூ\.?|₹|\d[.,]?)\s*$", text[:m.start()])))
    for m in re.finditer(r"(\d{1,2})\s*-?\s*(%s)(\.?)(?![஀-௿])" % tamil_mon, text):
        if word(m, m.group(2), m.group(3)):
            continue
        out.append((int(m.group(1)), tam[m.group(2)]))
    for m in re.finditer(r"(%s)\.?\s*-?\s*(\d{1,2})(?!\d)" % tamil_mon, text):
        if m.group(1) == "ஆக" and not m.group(0).startswith("ஆக."):
            continue
        out.append((int(m.group(2)), tam[m.group(1)]))
        cur = int(m.group(2))      # owner 13 Dec (RN-1181): 'டிசம்பர் 14, 15' / 'டிச.14 மற்றும் 15' - the next days of a cut of several days
        rest = text[m.end():]
        while True:
            n = re.match(r"(?:ஆம்|ம்)?\s*(?:,|மற்றும்|&)\s*(\d{1,2})(?!\d)(?!\s*(?:பகுதி|இடங்|ஊர்|கிராம|மணி|நாள்|மின்))", rest)
            if not n or not cur < int(n.group(1)) <= cur + 6:
                break
            cur, rest = int(n.group(1)), rest[n.end():]
            out.append((cur, tam[m.group(1)]))
    res = []
    for d, mo in out:
        try:
            res.append(near_year(year, mo, d) if isinstance(year, datetime.date) else datetime.date(year, mo, d))
        except (ValueError, TypeError):
            pass
    return res


def pub_date(s):
    """date of the 'published' cell: ISO or '21 Oct 2026, 05:24 IST'"""
    s = str(s or "")
    try:      # owner 29 Oct: an ISO time with a zone ('...T22:17:23Z' = 03:47 next morning in IST) is read in IST, not by its UTC date
        t = datetime.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        if t.tzinfo is not None:
            return t.astimezone(IST).date()
    except ValueError:
        pass
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})", s)
    if m and _mon_en(m.group(2)):
        return datetime.date(int(m.group(3)), _mon_en(m.group(2)), int(m.group(1)))
    return None


def stale_reason(headline_ta, headline_en, category, published, today=None):
    """'' when the story is still current, else why it must not be posted"""
    today = today or datetime.datetime.now(IST).date()
    text = f"{headline_ta} {headline_en} {category}"
    price = bool(RECUR.search(text))
    if not TRIGGER.search(text) and not price:
        return ""
    pub = pub_date(published)
    ds = dates_in(f"{headline_ta} {headline_en}", pub or today)      # near the day it was published: an old January story is never next year's
    ds = [d for d in ds if (d - today).days < 300]
    if not ds and SHUT.search(text):      # owner 11 Dec: '11ம் தேதி' / '11ல்' with no month is a date too
        ds = [d for d in _cutdate().day_only_dates(f"{headline_ta} {headline_en}", pub or today) if (d - today).days < 300]
    if ds:
        if max(ds) < today:
            return f"announced date {max(ds):%d %b} has passed"
        return ""
    if pub:
        if price and pub < today:           # a daily price is only news on the day it applies to
            return f"price news from {pub:%d %b}, not today"
        if TODAY.search(text) and pub < today:
            return f"says 'today' but was published {pub:%d %b}"
        if TOMORROW.search(text) and pub + datetime.timedelta(days=1) < today:
            return f"says 'tomorrow' but was published {pub:%d %b}"
        if DAY_AFTER.search(text) and not TOMORROW.search(text) and pub + datetime.timedelta(days=2) < today:
            return f"says 'day after tomorrow' but was published {pub:%d %b}"
        if SHUT.search(text) and pub < today and not (TOMORROW.search(text) or DAY_AFTER.search(text)):
            return f"power-cut notice from {pub:%d %b} with no date"
    return ""


def news_date(published, source_url="", filed=None):
    """the day the news was published: the 'published' cell, else the date in the newspaper's link (/2026/Oct/26/, 2026-10-26,
    dinakaran trichy-261026-3), else the day it was filed (never earlier than the real day, so it can only be lenient)"""
    d = pub_date(published)
    if d:
        return d
    u = str(source_url or "")
    m = re.search(r"/(20\d\d)/([A-Za-z]{3})[a-z]*/(\d{1,2})/", u)
    if m and _mon_en(m.group(2)):
        return datetime.date(int(m.group(1)), _mon_en(m.group(2)), int(m.group(3)))
    m = re.search(r"/(20\d\d)[/-](\d{2})[/-](\d{2})(?:/|\b)", u)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    m = re.search(r"dinakaran\.com/district/[a-z]+-(\d{2})(\d{2})(\d{2})", u)
    if m:
        try:
            return datetime.date(2000 + int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            pass
    return filed.date() if filed else None


# owner 14 Dec: the time of a cut in every form the papers and our own power-cut format write it - 'காலை 10 – மாலை 3',
# 'காலை 10 மணி முதல் மதியம் 3 மணி வரை', 'மாலை 5 வரை', '9.30 முதல் 2.30 வரை', '10 am to 3 pm', 'till 5 pm'
_DAYPART = r"(அதிகாலை|காலை|முற்பகல்|நண்பகல்|மதியம்|பகல்|பிற்பகல்|மாலை|இரவு)"
_TA_RANGE = re.compile(r"(?<![\d./-])" + _DAYPART + r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(மணி)?\s*(முதல்|[-–—]|டு|to)\s*" + _DAYPART +
                       r"?\s*(\d{1,2})(?:[.:](\d{2}))?(?![\d/])\s*(மணி)?\s*(வரை)?")
_TA_END = re.compile(_DAYPART + r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி\s*)?வரை")
_TA_START = re.compile(_DAYPART + r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி\s*)?(?:முதல்|மணிமுதல்)")
_AMPM = r"(a\.?\s?m\.?|p\.?\s?m\.?)"
_EN_RANGE = re.compile(r"(?<![\d./-])(\d{1,2})(?:[.:](\d{2}))?\s*" + _AMPM + r"?\s*(?:to|till|until|-|–|—)\s*(\d{1,2})(?:[.:](\d{2}))?\s*" + _AMPM + r"(?![a-z])", re.I)
_EN_END = re.compile(r"\b(?:till|to|until)\s*(\d{1,2})(?:[.:](\d{2}))?\s*" + _AMPM + r"?(?![\d/])", re.I)
_DAY_FROM = re.compile(r"(?:ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்|ஜன|பிப்|ஏப்|ஆக|செப்|அக்|நவ|டிச)\.?\s*\d{1,2}\s*(?:-?ஆம்|ம்)?\s*(?:தேதி)?\s*(?:முதல்|[-–—])\s*$")
_NOT_TIME = re.compile(r"(?:ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்|ஜன|பிப்|ஏப்|ஆக|செப்|அக்|நவ|டிச)\.?\s*$")


def _h24(part, h, mi, ampm=""):
    """(hour, minute) on the 24-hour clock: மதியம் / பிற்பகல் / மாலை / இரவு / pm add 12; a bare 1-7 is afternoon (cuts run in daytime)"""
    h, mi = int(h), int(mi or 0)
    ap = re.sub(r"[^ap]", "", str(ampm or "").lower())[:1]
    if ap == "p" and h < 12:
        h += 12
    elif ap == "a" and h == 12:
        h = 0
    elif ap:
        pass
    elif part in ("பிற்பகல்", "மாலை", "இரவு") and h < 12:
        h = 23 if part == "இரவு" and h == 12 else h + 12
    elif part == "இரவு" and h == 12:
        h, mi = 23, 59      # 'இரவு 12 மணி வரை' = midnight
    elif part in ("மதியம்", "பகல்", "நண்பகல்") and h <= 7:
        h += 12
    elif not part and 1 <= h <= 7:
        h += 12
    return (min(h, 23), min(mi, 59)) if h <= 24 else None


def cut_window(text):
    """(start, end) of the cut's time in a text, each (hour, minute) on the 24-hour clock or None: the earliest start and the LATEST end
    of every time window it names (a cut is over only when its last window is). (None, None) when it gives no time."""
    t = str(text or "")
    starts, ends = [], []
    for m in _TA_RANGE.finditer(t):
        p1, h1, m1, mani1, conn, p2, h2, m2, mani2, vara = m.groups()
        if conn == "முதல்" and not (p1 or p2 or mani1 or mani2 or vara):
            continue      # '10 முதல் 15 இடங்களில்' is no time
        if conn != "முதல்" and not (p1 or p2 or mani1 or mani2 or vara):
            continue      # '14 - 15' (dates, numbers) is no time; a dash range needs a part of the day or மணி
        if _NOT_TIME.search(t[max(0, m.start() - 12):m.start()]) or re.match(r"\s*(?:-?ஆம்|ம்)?\s*தேதி", t[m.end():m.end() + 12]):
            continue      # 'டிசம்பர் 14 முதல் 16 வரை' / '14 முதல் 16ஆம் தேதி வரை' are days
        a, b = _h24(p1, h1, m1), _h24(p2, h2, m2)
        if not a or not b:
            continue
        if not p2 and b <= a and b[0] < 12:
            b = (b[0] + 12, b[1])      # 'காலை 9 முதல் 11' stays 11; '10 முதல் 3' = 3 pm
        starts.append(a)
        ends.append(b)
    if not ends:
        for m in _EN_RANGE.finditer(t):
            a, b = _h24("", m.group(1), m.group(2), m.group(3) or m.group(6)), _h24("", m.group(4), m.group(5), m.group(6))
            if a and b:
                starts.append(a)
                ends.append(b)
    if not ends:
        for m in _TA_END.finditer(t):
            if _NOT_TIME.search(t[max(0, m.start() - 12):m.start()]) or _DAY_FROM.search(t[max(0, m.start() - 30):m.start()]):
                continue      # 'டிசம்பர் 14 முதல் 16 வரை' - days
            b = _h24(m.group(1), m.group(2), m.group(3))
            if b:
                ends.append(b)
    if not ends:
        for m in _EN_END.finditer(t):
            b = _h24("", m.group(1), m.group(2), m.group(3))
            if b:
                ends.append(b)
    if not starts:
        for m in _TA_START.finditer(t):
            if _NOT_TIME.search(t[max(0, m.start() - 12):m.start()]):
                continue
            a = _h24(m.group(1) or ("காலை" if int(m.group(2)) >= 6 else ""), m.group(2), m.group(3))
            if a:
                starts.append(a)
    return (min(starts) if starts else None), (max(ends) if ends else None)


def power_cut_over(headline_ta, headline_en, published, now=None, extra=""):
    """'' or why a power-cut notice is too late to post: the cut is today and its end time ('மதியம் 2 வரை', 'till 5 pm') is less
    than 1 hour away or past. Checked even for stories filed today (27 Oct: a 9-2 cut was about to go out at 1:40 pm as 'tomorrow').
    owner 14 Dec: the power-cut headline has no time any more (it is on screen only) - the time is read from the Tamil headline, else
    the English headline, else `extra` (caption / cover text), in every form cut_window() knows."""
    text = f"{headline_ta} {headline_en}"
    if not SHUT.search(text):
        return ""
    now = now or datetime.datetime.now(IST)
    today, pub = now.date(), pub_date(published)
    ds = [d for d in dates_in(text, pub or today) if abs((d - today).days) < 300]
    ds = ds or _cutdate().day_only_dates(text, pub or today)      # owner 11 Dec: '11ம் தேதி' with no month
    day = max(ds) if ds else (word_day(text, pub) or pub)      # owner 14 Dec: நாளை மறுநாள் = +2
    if day != today:
        return ""
    start = end = None
    for t in (headline_ta, headline_en, extra):
        start, end = cut_window(t)
        if start or end:
            break
    if end:
        e = now.replace(hour=end[0], minute=end[1], second=0, microsecond=0)
        if now >= e - datetime.timedelta(minutes=60):
            return f"power cut ends today at {e:%H:%M} - too late to post"
        return ""
    if start:      # owner 13 Dec (Salem 360, 8 Dec 17:01: 'ஜலகண்டாபுரத்தில் இன்று மின்தடை: காலை 10 மணி முதல்'): no end time - the START decides
        st_ = now.replace(hour=start[0], minute=start[1], second=0, microsecond=0)
        if now >= st_ + datetime.timedelta(minutes=60):
            return f"power cut started today at {st_:%H:%M} (no end time given) - too late to post"
    return ""


# ---- repeating topics (daily egg price, gold rate, fuel price ...): the same headline every day is NEW news each day
RECUR = re.compile(r"முட்டை\s*(விலை|கொள்முதல்)|egg\s*(price|rate)|தங்கம்\s*விலை|gold\s*(rate|price)|பெட்ரோல்\s*விலை|டீசல்\s*விலை|petrol|diesel", re.I)


def recurring(text):
    return bool(RECUR.search(text or ""))


def different_numbers(a, b):
    """both headlines give numbers and none of them match: a different event (8 arrested / Rs 1,47,000 is not 6 people / Rs 11,600)"""
    na = set(re.findall(r"\d+", (a or "").replace(",", "")))
    nb = set(re.findall(r"\d+", (b or "").replace(",", "")))
    return bool(na) and bool(nb) and not (na & nb)


POWER = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்த|power\s*(cut|shut)", re.I)
POWER_ANY = re.compile(r"(?:" + POWER.pattern + r"|மின்\s*வெட்டு|மின்\s*விநியோகம்\s*(?:நிறுத்த|தடை))(?!க்கும்|யால்)", re.I)      # not a bare 'shutdown' (TASMAC / shop shutdown); 31 Oct: not 'மின் தடைக்கும்' (a remark) / 'மின் தடையால்' (a complaint)


# owner 3 Dec: not a district power cut - a person trapped in a power-cut lift, or a Puducherry cut (Erode notice list)
NOT_A_CUT = re.compile(r"லிப்ட்|லிஃப்ட்|லிப்டில்|லிஃப்டில்|\blift\b|elevator|புதுச்சேரி|puducherry", re.I)


def is_power_cut(*texts):
    """owner 30 Oct (Trichy): the ONE test for 'this is a power-cut notice' - such a reel may run to 90 s, is judged by the day of
    the cut (power_cut_ahead) and is never held back by a daily cap"""
    text = " ".join(str(t or "") for t in texts)
    if NOT_A_CUT.search(text):
        return False
    return bool(POWER_ANY.search(text))


NUM_DATE = re.compile(r"(?<![\d.])(\d{1,2})[./-](\d{1,2})[./-](20\d\d|\d\d)(?![\d.])")


def _num_dates(text):
    """day-first number dates of power-cut notices: 'நாளை 29.10.26', '(29.10.2026)', '30-10-2026' (30 Oct archive titles)"""
    out = []
    for m in NUM_DATE.finditer(text or ""):
        y = int(m.group(3))
        try:
            out.append(datetime.date(y + 2000 if y < 100 else y, int(m.group(2)), int(m.group(1))))
        except ValueError:
            pass
    return out


def power_cut_ahead(headline, published, today=None):
    """owner 30 Oct (Trichy): a power cut is judged by the day of the CUT, not the day it was published - 'நாளை மின்தடை' published
    last evening is TODAY's cut and is still posted. True only when the headline is a power cut whose day is today or later
    (a cut that is over is still skipped by power_cut_over)."""
    if not is_power_cut(headline):
        return False
    today = today or datetime.datetime.now(IST).date()
    ds = [d for d in dates_in(headline or "", pub_date(published) or today) + _num_dates(headline) if abs((d - today).days) < 300]
    ds = ds or _cutdate().day_only_dates(headline, pub_date(published) or today)      # owner 11 Dec: '11ம் தேதி' with no month
    if ds:
        return max(ds) >= today
    pub = pub_date(published)
    wd = word_day(headline or "", pub)      # owner 14 Dec: நாளை = +1, நாளை மறுநாள் = +2
    return bool(wd and wd >= today)


_POWER_COMMON = ("மின்", "தடை", "நாளை", "இன்று", "இன்றை", "காலை", "மதியம", "மாலை", "வரை", "முதல்", "பகுதி", "துணை", "நிலைய",
                 "பராமர", "பணி", "காரண", "அறிவி", "மணி", "திரு", "மாவட", "எந்தெ", "power", "cut", "shut", "tomorr", "today",
                 "areas", "mainte", "substa", "trich", "from", "till", "will", "the")
_POWER_COMMON = _POWER_COMMON + ("மாநகர", "உட்பட", "கூடுதல", "நீடிக்", "குடும்ப", "நண்பர்", "ஷேர்", "share")      # owner 13 Dec: power-cut share headline words (research_free/cutshare.py)


def different_power_cut(a, b, other_filed=None, today=None):
    """two power-cut notices look alike ('நாளை மின்தடை ... 9 முதல் 2 வரை'); they are the same news only when they name the same
    place and were filed within 3 days (27 Oct: Kalappanaickenpatti's cut was skipped as a 'duplicate' of an older notice)"""
    if not (POWER.search(a or "") and POWER.search(b or "")):
        return False
    def places(t):
        return {w[:6] for w in re.findall(r"[\u0B80-\u0BFFa-zA-Z]{4,}", t.lower()) if not w.startswith(_POWER_COMMON) and not _date_word(w)}
    pa, pb = places(a), places(b)
    if pa and pb and not (pa & pb):
        return True
    d = pub_date(other_filed)
    today = today or datetime.datetime.now(IST).date()
    return bool(d and (today - d).days >= 3)


# words of a power-cut headline that are no place of their own ('நேரு நகர்' and 'காந்தி நகர்' are not the same place)
# owner 14 Dec: only the month stems no place starts with; 'மே' and the weekdays are matched as WHOLE words (_date_word) - their starts
# are real places (மேட்டுப்பாளையம், மேட்டூர், செவ்வாய்ப்பேட்டை, புதன்சந்தை, வெள்ளியணை, திங்களூர்)
_DATE_WORDS = ("ஜனவரி", "பிப்ரவ", "மார்ச்", "ஏப்ரல்", "ஜூன்", "ஜூலை", "ஆகஸ்", "செப்டம", "அக்டோ", "நவம்ப", "டிசம்ப",
               "கிழமை", "தேதி", "அன்று", "வரும்",
               "january", "februa", "march", "april", "june", "july", "august", "septem", "octobe", "novemb", "decemb")
_DATE_WHOLE = re.compile(r"(?:(?:திங்கள்|திங்கட்|செவ்வாய்|புதன்|வியாழன்|வியாழ|வெள்ளி|சனி|ஞாயிறு|ஞாயிற்று)(?:க்|ச்)?கிழமை[\u0B80-\u0BFF]*"
                         r"|திங்கள்|செவ்வாய்|புதன்|வியாழன்|வெள்ளி|ஞாயிறு|திங்களன்று|செவ்வாயன்று|புதனன்று|வியாழனன்று|வெள்ளியன்று"
                         r"|சனியன்று|ஞாயிறன்று|மேமாத[\u0B80-\u0BFF]*|மேயில்)")


def _date_word(w):
    """owner 14 Dec: True for a whole weekday / 'மே' word ('செவ்வாய்க்கிழமை', 'புதன்') - never for a place that starts like one"""
    return bool(_DATE_WHOLE.fullmatch(str(w or "")))
# owner 13 Dec (Tirupur: கரடிவாவி 14 Dec cut refused as a duplicate of உடுமலை 14 Dec - the only shared word was "டிசம்பர்"):
# a month, weekday or date word is never a place, so two cuts on the same day in different areas are never one news
_PLACE_COMMON = _POWER_COMMON + _DATE_WORDS + ("நகர்", "நகரில்", "காலனி", "சாலை", "ரோடு", "வீதி", "தெரு", "கிராம", "ஊராட்", "பஞ்சா", "மற்றும்", "உள்ளிட்",
                                 "இடங்க", "இடங்கள", "விநியோ", "நிறுத்", "பகுதிக", "தமிழ்", "முக்கி", "அறிவிப்")

_PLACE_COMMON = _PLACE_COMMON + ("மாநகர", "உட்பட", "கூடுதல", "நீடிக்", "பகுதிக", "குடும்ப", "நண்பர்", "ஷேர்", "share")      # owner 13 Dec: the power-cut share headline's own words (research_free/cutshare.py)
_PLACE_COMMON = _PLACE_COMMON + ("மறுநா", "மறுதின")      # owner 14 Dec: '(டிசம்பர் 16) நாளை மறுநாள்' in two headlines is no shared place


def cut_day(headline, published):
    """the day of the cut a power-cut headline announces: its own date ('29.10.26', '30 அக்டோபர்'), else the day after publishing
    for 'நாளை', else the day it was published"""
    pub = pub_date(published)
    ref = pub or datetime.datetime.now(IST).date()
    ds = [d for d in dates_in(headline or "", ref) + _num_dates(headline) if abs((d - ref).days) < 300]
    ds = ds or _cutdate().day_only_dates(headline, ref)      # owner 11 Dec: '11ம் தேதி' / '11ல்' with no month = the next 11th
    if ds:
        return max(ds), True
    wd = word_day(headline, pub)      # owner 14 Dec: நாளை = +1, நாளை மறுநாள் = +2
    if wd:
        return wd, False
    return pub, False


def text_cut_day(text, published, today=None):
    """owner 11 Dec: the cut day from a notice's TEXT - a date in brackets, else the earliest coming date (never the latest date
    anywhere in the article: Coimbatore's 11 Dec notice was read as 24 Dec), else நாளை / இன்று (poster/cutdate.py)"""
    return _cutdate().text_cut_day(text, published, today)


def same_power_cut(a, a_published, b, b_published):
    """owner 30 Oct (Trichy): two power-cut notices are the SAME news when they announce the same cut day and name the same place
    ('நாளை காளப்பட்டியில் மின் தடை' posted last night = 'காளப்பட்டி பகுதியில் இன்று மின் தடை' this morning). The headline check alone
    misses these (different words). Without a shared place nothing is blocked: a power cut is never lost as a false duplicate.
    A day from 'நாளை' may be one day off (posted after midnight, Instagram time), so it may differ by 1; two printed dates must match."""
    if not (is_power_cut(a) and is_power_cut(b)):
        return False
    (da, fa), (db, fb) = cut_day(a, a_published), cut_day(b, b_published)
    if not da or not db or abs((da - db).days) > (0 if fa and fb else 1):
        return False
    def places(t):
        return {w[:6] for w in re.findall(r"[\u0B80-\u0BFFa-zA-Z]{4,}", (t or "").lower()) if not w.startswith(_PLACE_COMMON) and not _date_word(w)}
    return bool(places(a) & places(b))


_GENERIC = ("திரு", "மாவட்", "trich", "அருகே", "அருகில்", "இன்று", "நாளை", "நேற்று", "உயிரிழ",
            "தொழிலா", "கைது", "பகுதி", "நடந்த", "வழங்க")


def shares_words(a, b):
    """Tamil headlines share many letters, so a letter match alone is weak (27 Oct: 'திருச்சி நீதிமன்றத்திலிருந்து தப்பியோடிய
    கைதி பிடிப்பு' was taken for 'திருச்சியில் நீதிமன்ற உத்தரவுப்படி ஆர்எஸ்எஸ் ஊர்வலம்'). The same news also shares a third of
    its own words (place names and common words left out), or is almost letter-for-letter the same."""
    import difflib
    n = lambda t: (t or "").replace("ா்", "ர்").lower()
    w = lambda t: {x[:4] for x in re.findall(r"[\u0B80-\u0BFFa-z0-9]{3,}", n(t)) if not x.startswith(_GENERIC)}
    x, y = w(a), w(b)
    if x and y and len(x & y) / min(len(x), len(y)) >= 0.34:
        return True
    return difflib.SequenceMatcher(None, n(a), n(b)).ratio() >= 0.75


def different_places(a, b):
    """owner 2 Nov (review): two headlines naming different towns of the district are two news (research_free/allnews.places_in)"""
    try:
        import sys as _sys, pathlib as _pl
        p = str(_pl.Path(__file__).resolve().parent.parent / "research_free")
        if p not in _sys.path:
            _sys.path.append(p)
        import allnews
        return allnews.different_places(a, b)
    except Exception:
        return False


def similar(a, b, thr, other_filed=None, today=None):
    """True when headline a and b are the same news. A repeating-price topic (e.g. today's egg price) counts as the same
    only when the other story was filed the same day - tomorrow's price is a new post."""
    import difflib
    if (not a or not b or difflib.SequenceMatcher(None, a, b).ratio() <= thr or different_numbers(a, b)
            or different_power_cut(a, b, other_filed, today) or not shares_words(a, b) or different_places(a, b)):
        return False
    if recurring(a) or recurring(b):
        today = today or datetime.datetime.now(IST).date()
        return pub_date(other_filed) == today
    return True


FOLLOW = re.compile(r"கைது|சிறை|தீர்ப்பு|மீட்பு|மீட்கப்|பறிமுதல்|இழப்பீடு|குற்றப்பத்திரிகை|ஜாமீன்|சரண்|உயிரிழப்பு|பலி|"
                    r"arrest|held|nabbed|sentenc|verdict|convict|rescued|recovered|seized|compensation|bail|surrender|died|dead", re.I)


# owner 24 Nov (Trichy: "முசிறி விபத்து: மேலும் ஒருவர் உயிரிழப்பு - இறந்தோர் எண்ணிக்கை 9 ஆக உயர்வு" the day after the 8-death crash was dropped as
# the same event): a death-toll update is new news on any day (Dinamani writes ர் as ா்)
TOLL_UPDATE = re.compile(r"மேலும்\s*(ஒருவ(ர்|ா்)|இருவ(ர்|ா்)|\d+\s*பே(ர்|ா்))\s*(உயிரிழப்பு|பலி|சாவு|மரணம்)|"
                         r"(உயிரிழப்பு|பலி|இறந்தோ(ர்|ா்)|உயிரிழந்தோ(ர்|ா்)|சாவு)\s*எண்ணிக்கை\s*\d*\s*(ஆக)?\s*உய(ர்|ா்)|"
                         r"எண்ணிக்கை\s*\d+\s*ஆக\s*உய(ர்|ா்)|death toll (rises|climbs|goes up)", re.I)


def toll_update(new):
    return bool(TOLL_UPDATE.search((new.get("headline_ta") or "") + " " + (new.get("headline_en") or "") + " " + (new.get("title") or "")))


def owner_follow_up(row):
    """owner 28 Nov: a news the owner added in the News360 Backend as a FOLLOW-UP of an earlier post (research_free/backend_news.py
    writes 'backend follow-up' in the Sheet row's notes) is never held as a duplicate of the news it continues"""
    return "backend follow-up" in str((row or {}).get("notes") or "").lower()


def follow_up(old, new, days=2):
    """28 Oct (RN-159 '3 arrested for stealing laptops' was blocked as a duplicate of RN-42 'laptops stolen', 6 days earlier):
    a later report that brings a new development (arrest, verdict, rescue, seizure ...) about a story filed more than `days`
    days before is new news, not a duplicate"""
    if owner_follow_up(new):
        return True
    if toll_update(new) and not toll_update(old):      # owner 24 Nov: a death-toll update is always new news
        return True
    o, n = pub_date(old.get("researched")), pub_date(new.get("researched"))
    if not o or not n or (n - o).days <= days:
        return False
    text = lambda r: (r.get("headline_ta") or "") + " " + (r.get("headline_en") or "")
    return bool(FOLLOW.search(text(new))) and not FOLLOW.search(text(old))


# owner 29 Oct (RN-189 egg price): a story that only says the article has no facts is NOT news and is never filed or posted.
# The writer sometimes "explains" a page it could not read (price in an image, wrong text scraped) instead of reporting news.
NO_NEWS_TA = ("கட்டுரையில் இல்லை", "கட்டுரையில் குறிப்பிடப்படவில்லை", "கட்டுரையில் வெளியிடப்படவில்லை", "இந்தக் கட்டுரையில்",
              "விவரம் இன்னும் தெரியவரவில்லை", "விவரம் தெரியவரவில்லை", "விவரம் இன்னும் தெரியவில்லை", "தகவல் இல்லை",
              "எண்ணோ தகவலோ இல்லை", "விவரம் கிடைத்ததும் பகிரப்படும்",
              # owner 31 Oct (Trichy RN-102: "முழு விவரங்கள் இன்னும் தெரியவரவில்லை ... வெளியானதும் தெரிவிக்கப்படும்")
              "விவரங்கள் இன்னும் தெரியவரவில்லை", "விவரங்கள் தெரியவரவில்லை", "இன்னும் தெரியவரவில்லை", "வெளியானதும் தெரிவிக்கப்படும்",
              "வெளியானதும் பகிரப்படும்", "தெரியவந்ததும் தெரிவிக்கப்படும்", "முழுமையாக வெளியிடப்படவில்லை", "விவரங்களுக்கு காத்திருங்கள்", "தெரியவந்ததும் பகிரப்படும்", "தொடர்புடையது அல்ல", "தொடர்பில்லை")
NO_NEWS_EN = ("not in the article", "not mentioned in the article", "article does not", "article doesn't", "no details available",
              "details not available", "details are not available", "will be shared when", "not related to")


# owner 31 Oct (RN-241 'மேலும் விவரங்கள் இன்னும் தெரியவரவில்லை'): every form - plural, மேலும் / இன்னும், 'இவ்வளவுதான்' (that is all)
NO_DETAILS = re.compile(r"(?:விவரம்|விவரங்கள்|விவரங்களும்|தகவல்|தகவல்கள்)\S*\s+(?:(?:மேலும்|இன்னும்)\s+)*"
                        r"(?:தெரியவரவில்லை|தெரியவில்லை|வெளியாகவில்லை|வெளியிடப்படவில்லை|கிடைக்கவில்லை|தெரியவரும்)|இவ்வளவுதான்|இவ்வளவே")


def _meta(sentence):
    low = sentence.lower()
    return [x for x in NO_NEWS_TA if x in sentence] + [x for x in NO_NEWS_EN if x in low] + [m.group(0) for m in NO_DETAILS.finditer(sentence)]


def _sentences(text):
    import re as _re
    return [x.strip() for x in _re.split(r"(?<=[.!?\u0964])\s+|\n+", str(text or "")) if x.strip()]


def no_news(headline, reel_script="", caption=""):
    """'' = real news. Otherwise why the story is only about missing facts: the headline/hook says so, or at least
    40% of the reel script's news sentences (the follow line not counted) talk about details that are missing."""
    found = _meta(str(headline or ""))
    if found:
        return f"not news: the headline says the details are missing ({found[0]})"
    sents = [x for x in _sentences(reel_script) if "பின்தொடரு" not in x and "follow" not in x.lower()]
    bad = [x for x in sents if _meta(x)]
    if sents and len(bad) / len(sents) >= 0.4:
        return f"not news: {len(bad)} of {len(sents)} sentences only say the article has no details"
    return ""


def strip_no_news(text):
    """remove the sentences/lines that only say a detail is missing from the article (the rest of a real story stays)"""
    import re as _re
    out = []
    for line in str(text or "").split("\n"):
        keep = [x for x in _re.split(r"(?<=[.!?\u0964])\s+", line) if not _meta(x)]
        if line.strip() and not "".join(keep).strip():
            continue
        out.append(" ".join(keep))
    return "\n".join(out)


# owner 29 Oct (Trichy RN-29, a 2025 wedding re-told in a new article): a story whose every dated fact is months old and that
# has no sign of anything happening now (today / yesterday / a weekday / "so far" / an arrest or verdict) is an old event.
RECENT_WORDS = ("இன்று", "நேற்று", "நேற்றிரவு", "முன்தினம்", "இன்றிரவு", "இந்த வாரம்", "நாளை", "இதுவரை", "தற்போது", "இன்னும்",
                "சமீபத்தில்", "திங்கள்", "செவ்வாய்", "புதன்", "வியாழ", "வெள்ளிக்கிழமை", "சனிக்கிழமை", "ஞாயிற்று")


def old_event(text, today=None):
    t = text or ""
    today = today or datetime.datetime.now(IST).date()
    if any(w in t for w in RECENT_WORDS) or FOLLOW.search(t):
        return ""
    if any(abs((d - today).days) <= 7 for d in dates_in(t, today)):
        return ""
    tam = {**TA_ABB, **TA_FULL}
    mon = "|".join(sorted(tam, key=len, reverse=True))
    olds = []
    for m in re.finditer(r"(\d{1,2})?\s*(%s)\.?\s*,?\s*(20\d\d)" % mon, t):
        try:
            olds.append(datetime.date(int(m.group(3)), tam[m.group(2)], int(m.group(1) or 1)))
        except (ValueError, KeyError):
            pass
    if olds and all((today - d).days >= 60 for d in olds):
        return f"old event: the story is about {max(olds):%d %b %Y}, nothing in it happened in the last days"
    return ""


# owner 29 Oct (Trichy RN-13 / RN-24 bus fight, Namakkal RN-86 / RN-115 Collector wall): the same event reported by two outlets
# in different words. Compared on the DISTINCTIVE words of the two reel scripts (words that appear in few other stories: names,
# places, numbers), not on the headline wording.
def _event_stems(t):
    t = re.sub(r"மேலும் செய்திகளுக்கு.*$", "", t or "")
    return {w[:5] for w in re.findall(r"[஀-௿]{5,}", t)} | set(re.findall(r"\d{2,}", t))


def event_df(scripts):
    import collections
    df = collections.Counter()
    for s in scripts:
        df.update(_event_stems(s))
    return df, max(1, len(scripts))


def same_event(a, b, df_n):
    df, n = df_n
    rare = lambda t: {s for s in _event_stems(t) if df[s] <= max(2, n * 0.05)}
    x, y = rare(a), rare(b)
    if len(x) < 4 or len(y) < 4:
        return False
    shared = len(x & y)
    r = shared / min(len(x), len(y))
    # 30 Oct RN-214 = RN-209 (short scripts, 8 shared rare stems, 0.62): short reports of one event share fewer words.
    # In 80 filed Namakkal stories no two different events shared more than 5 rare stems.
    return (shared >= 9 and r >= 0.45) or (shared >= 6 and r >= 0.55) or same_incident(a, b, df_n, shared, r)


# 31 Oct (Trichy RN-96 = RN-95, one prisoner's escape told by two outlets; earlier RN-39 = RN-76, RN-17 = RN-54 posted twice):
# word overlap cannot tell "the same event" from "the same kind of story" (two temple poojas share as many rare words as two reports of one
# escape). An INCIDENT is the same event when both reports name the same person or the same distinctive number - or share many rare words.
INCIDENT = {"escape": r"தப்பி", "arrest": r"கைது", "verdict": r"தண்டனை", "accident": r"விபத்து|மோதி", "death": r"உயிரிழ|பலி|சடலம",
            "fire": r"தீப்பிடி|தீப்பற்|தீ விபத்து", "transfer": r"இடமாற்ற", "seizure": r"பறிமுதல்", "fraud": r"மோசடி", "theft": r"திருட|கொள்ளை",
            "murder": r"கொலை", "fight": r"அடிதடி|கைகலப்பு|தாக்கிக்கொண்|மோதிக்கொண்",
            "collapse": r"இடிந்து|இடிந்த|சரிந்து விழு"}      # owner 31 Oct: Namakkal RN-115 = RN-86 (collector bungalow wall, two outlets)      # owner 31 Oct: RN-13 = RN-24 (bus drivers' fight) posted twice
_NAME = (re.compile(r"([஀-௿]{3,})\s*\(\d{1,3}\)"), re.compile(r"([஀-௿]{3,}),?\s+(?:என்பவ|என்ற\s)"),
         re.compile(r"என்பவர(?:ின்|து)\s+(?:மகன்|மகள்|மனைவி)\s+([஀-௿]{3,})"),      # owner 31 Dec: 'சக்தி என்பவரின் மகன் தமிழரசன், என்பவர்'
         re.compile(r"\d{1,3}\s*வயது(?:டைய|ான|ுடைய)?\s+([஀-௿]{3,})"))


def _incidents(t):
    return {k for k, p in INCIDENT.items() if re.search(p, t or "")}


# role words written like a name before an age ('இளைஞர் (25)', 'பெண் (40)') - not a person's name
_ROLES = ("இளைஞ", "வாலிப", "பெண்", "முதிய", "மூதாட", "தொழில", "விவசா", "மாணவ", "சிறுவ", "சிறுமி", "கணவர", "மனைவ", "டிரைவ", "ஓட்டுந",
          "கூலித", "ஒருவர", "நபர்", "தந்தை", "தாய்", "மகன்", "மகள்", "குழந்", "நண்பர", "உறவின", "ஊழியர", "காவலர", "போலீஸ", "அதிகா")


def _names(t):
    return {m.group(1)[:5] for p in _NAME for m in p.finditer(t or "") if not m.group(1).startswith(_ROLES)}


def _numbers(t):
    """distinctive numbers: 3+ digits or with a decimal point (2015, 2.25, 11.15) - not this, last or next year, not round amounts"""
    y = datetime.datetime.now(IST).year
    t = re.sub(r"(?<=\d),(?=\d)", "", t or "")
    return {n for n in re.findall(r"\d+(?:\.\d+)?", t)
            if (len(n) >= 3 or "." in n) and n not in (str(y), str(y - 1), str(y + 1)) and not ("." not in n and int(n) % 100 == 0)}      # 1,000 police / Rs 500 are not distinctive


def same_incident(a, b, df_n, shared=None, r=None):
    """two reports of one incident: a common incident type AND (the same rarely seen person's name, the same rarely seen distinctive number,
    or 8+ shared rare words). Two different poojas / health tips / recipes are no incident, so they are never matched here."""
    if not (_incidents(a) & _incidents(b)):
        return False
    df, n = df_n
    if any(df[x] <= 3 for x in _names(a) & _names(b)):
        return True
    if any("." in x or df[x] <= 3 for x in _numbers(a) & _numbers(b)):
        return True
    # owner 31 Oct: RN-13 = RN-24 (one bus drivers' fight, two outlets: 8 shared rare words, 0.50) - on all posted stories of both pages this
    # matched no two different incidents
    # owner 31 Oct (Trichy RN-102 / RN-103 = RN-95): an escape of a prisoner from the same town's prison is one event, however it is
    # told (the follow-ups named no prisoner)
    if "escape" in _incidents(a) & _incidents(b) and "கைதி" in a and "கைதி" in b and _prison_towns(a) & _prison_towns(b):
        return True
    return shared is not None and ((shared >= 9 and r >= 0.3) or (shared >= 7 and r >= 0.45))


_PRISON = re.compile(r"([஀-௿]{2,})\s+(?:மத்திய(?:ச்)?\s+|மாவட்ட(?:ச்)?\s+|கிளை(?:ச்)?\s+|பெண்கள்\s+)?சிறை")


def _prison_towns(t):
    return {m.group(1)[:4] for m in _PRISON.finditer(t or "") if not m.group(1).startswith(("மத்திய", "மாவட்ட", "இந்த", "அந்த", "எந்த"))}


# ---- owner 11 Nov (Trichy): a power cut that was CANCELLED / POSTPONED / moved to another day after it was posted is NEW news -
# people stay home or plan for it. It names the same place and day as the original notice, so every duplicate test took it for the
# same news and it was never posted. A notice and its cancellation / change are now never the same news.
CUT_CHANGE = re.compile(r"ரத்து|ரத்தா|நிறுத்தி\s*வைப்பு|ஒத்தி\s*வை|ஒத்திவை|தள்ளி\s*வை|தள்ளிவை|நடைபெறாது|இருக்காது|"
                        r"மாற்றம்|மாற்றப்பட|cancel|postpone|deferred|withdrawn|rescheduled", re.I)      # மாற்றம் = changed (not மின்மாற்றி, a transformer)
_POW = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்த|மின்\s*வெட்டு|power\s*(cut|shut|outage)", re.I)


def cut_change(text):
    """True when the text is about a power cut being cancelled / postponed / moved"""
    return bool(_POW.search(text or "") and CUT_CHANGE.search(text or ""))


def cancel_differs(a, b):
    """one text is a power cut, the other its cancellation / change - never the same news"""
    a, b = str(a or ""), str(b or "")
    return bool((_POW.search(a) or _POW.search(b)) and cut_change(a) != cut_change(b))



_similar, _same_power_cut, _different_power_cut, _same_event, _same_incident = similar, same_power_cut, different_power_cut, same_event, same_incident


def _cut_pair(a, b, other_filed=None, today=None):
    """owner 11 Dec: two POWER-CUT notices are the same news only by their cut day + places (same_power_cut / same_cut_areas) - every
    notice is worded alike, so similar words made different cuts 'duplicates' (Coimbatore 8 / 10 Dec lists, Erode Thoppampalayam,
    Trichy Manikandam). The very same words on the same day stay a duplicate (one notice filed twice in a run)."""
    if not _cutdate().both_cuts(a, b):
        return False
    norm = lambda t: re.sub(r"[\W_]+", "", str(t or ""))
    if norm(a) and norm(a) == norm(b):
        if not _cut_areas_named(a):      # owner 14 Dec: every cut of a day has the SAME headline now - its areas decide (same_cut_areas)
            return True
        d = pub_date(other_filed)
        return bool(d and d != (today or datetime.datetime.now(IST).date()))
    return True


def _cut_areas_named(text):
    """owner 14 Dec: True when a power-cut text names a place of its own (not only '<district> மாவட்டத்தில் நாளை (டிசம்பர் 15)
    மின்தடை', the headline every cut of that day has); unknown (any error) = True, the old rule"""
    try:
        common = globals().get("_PLACE_COMMON")
        if common is None:      # Namakkal keeps the power-cut word lists in research_free/powercut_compat.py
            import sys as _s
            from pathlib import Path as _P
            p = str(_P(__file__).resolve().parent.parent / "research_free")
            if p not in _s.path:
                _s.path.append(p)
            from powercut_compat import _PLACE_COMMON as common
        common = tuple(common) + tuple(n[:4] for n in _DISTRICT_NAMES) + ("மாவட", "மின்தட")
        return any(not w.startswith(common) and not _date_word(w) for w in re.findall(r"[\u0B80-\u0BFFa-zA-Z]{4,}", str(text or "").lower()))
    except Exception:
        return True


def similar(a, b, thr, other_filed=None, today=None):
    return False if cancel_differs(a, b) or _cut_pair(a, b, other_filed, today) else _similar(a, b, thr, other_filed, today)


def same_power_cut(a, a_published, b, b_published):
    return False if cancel_differs(a, b) else _same_power_cut(a, a_published, b, b_published)


def different_power_cut(a, b, other_filed=None, today=None):
    return True if cancel_differs(a, b) else _different_power_cut(a, b, other_filed, today)


def same_event(a, b, df_n):
    return False if cancel_differs(a, b) or _cut_pair(a, b) else _same_event(a, b, df_n)


def same_incident(a, b, df_n, shared=None, r=None):
    return False if cancel_differs(a, b) or _cut_pair(a, b) else _same_incident(a, b, df_n, shared, r)


_CUT_COMMON = ("மின்தடை", "மின்தட", "மின்நி", "நாளை", "இன்று", "காலை", "மாலை", "மதியம்", "முதல்", "வரை", "பகுதி", "ரத்து", "ரத்தா",
               "ஒத்தி", "தள்ளி", "மாற்ற", "நிறுத", "அறிவி", "துணை", "நிலைய", "மின்வா", "பராமரி", "தேதி", "power", "outag")


def change_of_posted(change, original):
    """owner 11 Nov: a cancellation / change is posted ONLY for a power cut this page already posted - True when `original` (a posted
    power-cut headline, not itself a change) names the same place as the cancellation / change `change`"""
    if not (cut_change(change) and _POW.search(original or "") and not cut_change(original)):
        return False
    try:
        import sys as _s
        from pathlib import Path as _P
        _s.path.insert(0, str(_P(__file__).resolve().parent.parent / "research_free"))
        import allnews
        pa, pb = set(allnews.places_in(change)), set(allnews.places_in(original))
        if pa and pb:
            return bool(pa & pb)
    except Exception:
        pass
    st = lambda t: {w[:5] for w in re.findall(r"[஀-௿a-zA-Z]{4,}", t.lower()) if not w.startswith(_CUT_COMMON)}
    return bool(st(change) & st(original))


_DISTRICT_NAMES = ("கோவை", "கோயம்புத்தூர்", "ஈரோடு", "கரூர்", "சேலம்", "திருப்பூர்", "திருச்சி", "நாமக்கல்")


def same_cut_areas(a_head, a_script, a_published, b_head, b_script, b_published):
    """owner 11 Dec (Kovai Minnal's check, 19 Nov): the same power cut from a second paper, worded differently - the headlines share no
    place ('கோவையில் நாளை மின்தடை' / 'சரவணம்பட்டியில் நாளை மின்தடை'), but headline + script name the same areas. Same cut day + at
    least 2 of the district's known areas in common (1 when a notice names only one) = the same news. A cancellation / change is
    judged on the headlines only and is never the same news. Any error = not the same (a power cut is never lost)."""
    try:
        if cancel_differs(a_head, b_head) or len(str(a_script or "")) < 40 or len(str(b_script or "")) < 40:
            return False      # the areas are compared only when both full texts are known
        a, b = f"{a_head} {a_script}", f"{b_head} {b_script}"
        if not (is_power_cut(a_head or a) and is_power_cut(b_head or b)):
            return False
        (da, _), (db, _) = cut_day(a_head or a, a_published), cut_day(b_head or b, b_published)
        if not da or not db or da != db:
            return False
        import sys as _s
        from pathlib import Path as _P
        p = str(_P(__file__).resolve().parent.parent / "research_free")
        if p not in _s.path:
            _s.path.append(p)
        import allnews
        own = tuple(getattr(allnews, "OWN_NAMES", ())) + _DISTRICT_NAMES      # the district's own name never makes two cuts one
        pa = {x for x in allnews.places_in(a) if not x.startswith(own)}
        pb = {x for x in allnews.places_in(b) if not x.startswith(own)}
        shared = pa & pb
        # ours: a district-wide list that also names one already-posted area is still news (Salem 26 Nov: Chathirapatti + the list)
        # owner 14 Dec (Coimbatore Ce68c8bd refused as RN-1198 though வடவள்ளி was in no posted cut): duplicates per AREA + DAY - b (the newer
        # notice) is the same news only when EVERY area it names is already in a (the filed / posted one); a notice that adds areas is posted
        return bool(shared) and not (pb - pa)
    except Exception:
        return False


def cut_areas_covered(filed, b_head, b_script, b_published):
    """owner 14 Dec (duplicates per AREA + DAY): the story ids of the filed / posted power cuts of the new story's cut day whose areas
    TOGETHER name every area of the new story ('' = not covered). filed = [(story id, head, script, published)]. Areas spread over two
    posted cuts of one day are not written again; a story that adds one area is. Any error = '' (a power cut is never lost)."""
    try:
        if len(str(b_script or "")) < 40:
            return ""
        import sys as _s
        from pathlib import Path as _P
        p = str(_P(__file__).resolve().parent.parent / "research_free")
        if p not in _s.path:
            _s.path.append(p)
        ipc, cd = globals().get("is_power_cut"), globals().get("cut_day")
        if not (ipc and cd):
            from powercut_compat import is_power_cut as ipc, cut_day as cd      # Namakkal: the power-cut helpers live there
        import allnews
        b = f"{b_head} {b_script}"
        if not ipc(b_head or b):
            return ""
        db, _ = cd(b_head or b, b_published)
        if not db:
            return ""
        own = tuple(getattr(allnews, "OWN_NAMES", ())) + _DISTRICT_NAMES
        pb = {x for x in allnews.places_in(b) if not x.startswith(own)}
        if not pb:
            return ""
        ids, union = [], set()
        for sid, head, script, pub in filed:
            if not head or len(str(script or "")) < 40 or cancel_differs(head, b_head) or not ipc(head):
                continue
            da, _ = cd(head, pub)
            if da != db:
                continue
            pa = {x for x in allnews.places_in(f"{head} {script}") if not x.startswith(own)}
            if pa & pb:
                ids.append(str(sid or "a filed cut"))
                union |= pa
        return ", ".join(ids) if pb <= union else ""
    except Exception:
        return ""


def tomorrow_is_late(texts, published, now=None):
    """'' or why a story must not go out as written: it says நாளை (tomorrow) but that day has come (owner 12 Dec (Kovai Minnal comparison); our Coimbatore power-cut
    reel at 00:41 on 11 Dec said நாளை for an 11 Dec cut). texts = what is SPOKEN and SHOWN (headline, script, slide texts) - never the
    caption footer, which always carries today's date."""
    t = " ".join(x for x in texts if x)
    after = bool(DAY_AFTER.search(t)) and not TOMORROW.search(t)      # owner 14 Dec: 'நாளை மறுநாள்' is right only 2 days before its day
    if not TOMORROW.search(t) and not after:
        return ""
    now = now or datetime.datetime.now(IST)
    today = now.date()
    nums = globals().get("_num_dates")
    ds = {d for d in dates_in(t, pub_date(published) or today) + (nums(t) if nums else []) if abs((d - today).days) < 300}      # also 19-11-2026
    if after:
        if ds:
            day = max(ds)
            if day >= today + datetime.timedelta(days=2):
                return ""
            return f"says நாளை மறுநாள் but its day ({day:%d %b}) is {'tomorrow' if day == today + datetime.timedelta(days=1) else 'today' if day == today else 'over'}"
        pub = pub_date(published)
        return f"says நாளை மறுநாள், written from the paper of {pub:%d %b} - that day is tomorrow or sooner" if pub and pub < today else ""
    if ds:
        if today + datetime.timedelta(days=1) in ds or any(d > today for d in ds):
            return ""
        day = max(ds)
        return f"says நாளை but its day ({day:%d %b}) is {'today' if day == today else 'over'}"
    pub = pub_date(published)
    if pub and pub < today:
        return f"says நாளை, written from the paper of {pub:%d %b} - that tomorrow is today or over"
    return ""


# ---- owner 14 Dec (audit: Erode RN-667/658, 696/695; Karur 496, 511; Salem 706/704, 707/715; Coimbatore 1193/1184, 1035/1045): the SAME event told by
# two papers in other words was posted twice - the rare-word overlap needs 4+ rare stems per side, so short stories slipped through.
# The event is the same when both name the same person AND the same place AND the same kind of incident (or the same amount) on the same day.
_NAME2 = re.compile(r"([஀-௿]{3,})\s*,\s*(?:வயது\s*)?\d{2}\s*[,.]")
_PLACE_LOC = re.compile(r"([஀-௿]{4,}?)(?:த்தில்|யில்|ரில்|ட்டில்|ில்|த்தை அடுத்த|அருகே|அருகில்)(?![஀-௿])")
_PLACE_NEAR = re.compile(r"([஀-௿]{4,})\s+(?:அருகே|அருகில்|பகுதியில்)")
_EV_GENERIC = ("இந்த", "அந்த", "மாவட்ட", "மாநகர", "காவல்", "போலீ", "சம்பவ", "பகுதி", "அரசு", "தமிழ", "பள்ளி", "கல்லூ", "மருத்து", "அலுவல", "சாலை", "நேற்று", "இன்று")


def _person_names(t):
    """names given with an age ('ராஜா (35)', 'ராஜா, 35,') or 'X என்பவர்' - first 4 letters (the endings vary: சூர்யா / சூா்யா)"""
    out = set(_names(t))
    out |= {m.group(1)[:5] for m in _NAME2.finditer(t or "") if not m.group(1).startswith(_ROLES)}
    return {n.replace("ா்", "ர்")[:4] for n in out}


def _place_stems(t):
    t = re.sub(r"மேலும் செய்திகளுக்கு.*$", "", t or "")
    got = {m.group(1) for m in _PLACE_LOC.finditer(t)} | {m.group(1) for m in _PLACE_NEAR.finditer(t)}
    return {g[:4] for g in got if not g.startswith(_EV_GENERIC)}


_DAILY = re.compile(r"நீர்மட்டம்|நிலவரம்|விலை|ராசிபலன்|தங்கம்|வானிலை")      # daily figures are never a repeat of yesterday


def _main_place(t):
    """the first place stem a text names (its headline place)"""
    t = re.sub(r"மேலும் செய்திகளுக்கு.*$", "", t or "")
    ms = sorted([(m.start(), m.group(1)[:4]) for rx in (_PLACE_LOC, _PLACE_NEAR) for m in rx.finditer(t) if not m.group(1).startswith(_EV_GENERIC)])
    return ms[0][1] if ms else ""


def same_event_entities(a, b, df_n=None):
    """two short reports of ONE event told in other words: the same main place and (the same person's name with an age, or 4+ shared rare
    words plus the same kind of incident / the same distinctive number, or 6+ shared rare words). Two camps / poojas in different towns share
    words but not the place; a daily figure (dam level, price) is a recurring topic, never a repeat."""
    if cancel_differs(a, b) or _cut_pair(a, b) or different_numbers(a, b) or (recurring(a) and recurring(b)) \
            or (_DAILY.search(a) and _DAILY.search(b)):
        return False
    pa, pb = _place_stems(a), _place_stems(b)
    ma, mb = _main_place(a), _main_place(b)
    if not (pa & pb) or not (ma in pb or mb in pa):
        return False
    kinds, nums = _incidents(a) & _incidents(b), _numbers(a) & _numbers(b)
    if _person_names(a) & _person_names(b) and (kinds or nums):
        return True
    if df_n is None or df_n[1] < 10:      # a corpus of a few stories makes every word 'rare'
        return False
    df, n = df_n
    rare = lambda t: {x for x in _event_stems(t) if df[x] <= 3}
    shared = len(rare(a) & rare(b))
    return (shared >= 4 and bool(kinds or nums)) or shared >= 6


_same_event_words = same_event


def same_event(a, b, df_n):
    return _same_event_words(a, b, df_n) or same_event_entities(a, b, df_n)


# ---- owner 14 Dec (audit: announcements posted after their day): 'will start / will be held' news whose day (or hour today) has passed is not posted
_FUTURE = re.compile(r"நடைபெறும்|நடைபெறவுள்ள|நடைபெற\s*உள்ள|நடக்க\s*உள்ள|நடக்கவுள்ள|தொடங்கும்|தொடங்கவுள்ள|தொடங்க\s*உள்ள|தொடங்குகிறது|நடைபெறுகிறது|"
                     r"திறக்கப்படும்|திறக்கப்படவுள்ள|நடத்தப்படும்|நடத்தப்பட\s*உள்ள|அறிவிக்கப்படும்|தொடங்கி\s*வைக்கிறார்|will\s+(?:start|begin|be\s+held)", re.I)
_PAST = re.compile(r"நடைபெற்றது|தொடங்கியது|நடந்தது|நடைபெற்ற|தொடங்கி\s*வைத்தார்|நடத்தப்பட்டது")
_TIME = re.compile(r"(காலை|மதியம்|பிற்பகல்|மாலை|இரவு)?\s*(\d{1,2})(?:[:.](\d{2}))?\s*மணி(?:க்கு|யளவில்|வரை)?")


def past_due(texts, published, now=None):
    """'' or why a 'will start / will be held' announcement must not go out: its day has passed, or it is today and the hour it names is over.
    Power cuts are judged by power_cut_over / cut_window, not here.
    owner 14 Dec: judged sentence by sentence - only a date / hour in the SAME sentence as the 'will be held' verb counts (an old date or a
    dam reading 'at 8 am' elsewhere in a normal report never holds it); one coming event still ahead lets the story go out."""
    if not any(x and _FUTURE.search(x) for x in texts) or SHUT.search(" ".join(x for x in texts if x)):
        return ""
    now = now or datetime.datetime.now(IST)
    today = now.date()
    pub = pub_date(published)
    nums = globals().get("_num_dates")
    over = ""
    for x in texts:
        for sent in re.split(r"(?<=[.!?])\s+|\n+", x or ""):
            if not _FUTURE.search(sent) or (_PAST.search(sent) and not _FUTURE.search(_PAST.sub(" ", sent))):
                continue
            if any(int(y) > today.year for y in re.findall(r"(?<!\d)(20\d\d)(?!\d)", sent)):
                return ""      # a later year is named (2028ஆம் ஆண்டு மே 31): still ahead
            plain = re.sub(r"\d+[.,]\d+\s*(?=லட்ச|கோடி|ஏக்கர்|கிலோ|கி\.?மீ|சதவீ|%|டன்|அடி|மீட்டர்|ரூ)", " ", sent)      # 3.25 லட்சம் is not a date
            ds = [d for d in dates_in(plain, pub or today) + (nums(plain) if nums else []) if abs((d - today).days) < 300]
            day = max(ds) if ds else (word_day(sent, pub) or (pub if pub and TODAY.search(sent) else None))
            if not day:
                continue
            if day > today:
                return ""      # an event still ahead: the story is news
            if day < today:
                over = over or f"announcement of a coming event, but its day ({day:%d %b}) has passed"
                continue
            ends = [e for e in (_h24(m.group(1), m.group(2), m.group(3)) for m in _TIME.finditer(sent)) if e]
            if not ends or max(ends) >= (now.hour, now.minute):
                return ""      # today and not over yet (or no hour given)
            over = over or f"announcement of an event today at {max(ends)[0]:02d}:{max(ends)[1]:02d}, already over"
    return over


# ---- owner 30 Dec (Coimbatore RN-1645 / RN-1646: 'the police custody ended a day early' of one murder case, posted twice in 90 minutes): a case
# that is in the news every day makes its own names common words, so same_event() (rare words) lets the next paper's copy through. Here the newer
# HEADLINE decides: both headlines are about one case and the earlier story already tells nearly every word of the newer one.
_STEP_COMMON = ("மாவட்", "கோவை", "கோயம்", "ஈரோட", "கரூர", "சேலம", "சேலத", "திருப்", "திருச", "நாமக", "தமிழக", "தமிழ்", "இன்று", "நாளை", "நேற்ற", "அருகே", "பகுதி",
                "டிசம்", "ஜனவர")

_PARTY = re.compile(r"அதிமுக|திமுக|பாஜக|தவெக|விசிக|பாமக|தேமுதிக|மதிமுக|தமாகா|காங்கிரஸ்|கம்யூ")
_REACTION = re.compile(r"கோரிக்கை|வலியுறுத்த|கண்டன|விளக்க|கேள்வி|எச்சரிக்கை|விமர்சன|பேட்டி|பதிலடி|நிறைவு|விடுவிப்பு|ரத்து|நீட்டிப்பு")


def _step_words(t):
    return {w[:5] for w in re.findall(r"[஀-௿]{4,}", str(t or "").replace("ா்", "ர்")) if not w.startswith(_STEP_COMMON)}


def same_step(old_head, old_text, new_head):
    """True when `new_head` tells nothing the earlier story (its headline + script / caption) has not told. A new arrest, verdict, rescue or
    toll, other numbers, another town, a power cut and a daily figure are never the same news. Any error = not the same (no news is lost)."""
    try:
        if cancel_differs(old_head, new_head) or _cut_pair(old_head, new_head) or different_numbers(old_head, new_head) \
                or is_cut_text(new_head) or (_DAILY.search(old_head) and _DAILY.search(new_head)) \
                or globals().get("toll_update", lambda r: False)({"headline_ta": new_head}):
            return False
        a, b = _step_words(old_head), _step_words(new_head)
        if len(a & b) < 3 or len(b) < 4:
            return False
        import sys as _s
        from pathlib import Path as _P
        p = str(_P(__file__).resolve().parent.parent / "research_free")
        if p not in _s.path:
            _s.path.append(p)
        import allnews
        if allnews.different_places(old_head, new_head):
            return False
        old = re.sub(r"மேலும் செய்திகளுக்கு.*$|#\S+", " ", f"{old_head} {old_text or ''}", flags=re.S).replace("ா்", "ர்")
        if _incidents(new_head) - _incidents(old) or any(w.lower() not in old.lower() for w in FOLLOW.findall(new_head)):
            return False
        told = sum(w in old for w in b) / len(b)
        if _incidents(old_head) & _incidents(new_head):
            return told >= 0.8
        # no crime / accident / court case (a protest, a speech, a camp): only when every word is told and most of them already in the headline
        pa, pb = set(_PARTY.findall(old_head.replace(".", ""))), set(_PARTY.findall(new_head.replace(".", "")))
        if (pa and pb and not (pa & pb)) or any(w not in old_head for w in _REACTION.findall(new_head)):
            return False
        return told == 1 and len(b) >= 5 and len(a & b) / len(b) >= 0.6
    except Exception:
        return False


def is_cut_text(t):
    return bool(_POW.search(str(t or "")))


# ---- owner 30 Dec (Tirupur RN-1200 / RN-1205 the Avinashi bus, RN-1195 / RN-1204 the Udumalai old students; Coimbatore RN-1558 / RN-1600): one
# event of two papers was posted twice. Every pick round is automatic, so EVERY news counted as "picked" and passed by the duplicate check. A
# picked news is now checked too, by a stricter rule: the headlines AND the scripts must agree (14 stops in 4,000 stories of December).
_COPY_SAME = (("ா்", "ர்"), ("பேருந்து", "பஸ்"), ("பாடல்", "பாட்டு"), ("ஆட்சியர்", "கலெக்டர்"), ("கோயில்", "கோவில்"), ("ரெயில்", "ரயில்"),
              ("இளைஞர்", "வாலிபர்"), ("ஓட்டுநர்", "டிரைவர்"), ("தேநீர்", "டீ"))
COPY_HOURS = 36


def _copy_words(t):
    t = str(t or "")
    for a, b in _COPY_SAME:
        t = t.replace(a, b)
    return {w[:4] for w in re.findall(r"[஀-௿]{3,}", t) if not w.startswith(_STEP_COMMON)}


# owner 31 Dec (Namakkal RN-1606 / 1626, Karur RN-888 / 893, Tirupur RN-1240 / 1235): two papers' reports of one event that begin with the same place,
# share half of their headline words and either their rare words or the same amount. Measured on 7,150 stories: 5 more doubles found, no wrong one.
# People are not counted as an amount ('2 பேர் கைது' is in every second headline).
_COPY_AMOUNT = re.compile(r"(\d[\d,.]*)\s*(கோடி|லட்ச|ஆயிர|பவுன்|சவரன்|கிலோ|டன்|ஏக்கர்|மாணவ|மாத்திரை|பயனாளி)")


def _copy_amounts(t):
    return {(m.group(1).replace(",", "").rstrip("."), m.group(2)) for m in _COPY_AMOUNT.finditer(str(t or ""))}


def _copy_first(t):
    w = re.findall(r"[஀-௿]{3,}", _norm_copy(str(t or "")))
    return w[0][:4] if w else ""


def same_copy(old, new, df_n, hours=None):
    """True when the row `new` is another paper's copy of the row `old` (headline_ta, headline_en, reel_script), filed at most COPY_HOURS apart.
    Needs the same event in the scripts AND shared headline words, or near-same headlines with some shared rare script words. Other numbers, other
    towns, a new arrest / verdict / toll, a reaction, a power cut and a daily figure are never a copy. Any error = no copy (no news is lost)."""
    try:
        if hours is not None and abs(hours) > COPY_HOURS:
            return False
        ho, hn = str(old.get("headline_ta") or ""), str(new.get("headline_ta") or "")
        so, sn = str(old.get("reel_script") or ""), str(new.get("reel_script") or "")
        if not (ho and hn and so and sn) or is_cut_text(hn) or is_cut_text(ho) or different_numbers(ho, hn) \
                or (_DAILY.search(ho) and _DAILY.search(hn)) or follow_up(old, new):
            return False
        a, b = _copy_words(ho), _copy_words(hn)
        k = len(a & b)
        q = k / max(1, min(len(a), len(b)))
        if k < 3:
            return False
        import sys as _s
        from pathlib import Path as _P
        p = str(_P(__file__).resolve().parent.parent / "research_free")
        if p not in _s.path:
            _s.path.append(p)
        import allnews
        if allnews.different_places(ho, hn):
            return False
        told = _norm_copy(f"{ho} {so}")
        if any(w.lower() not in told.lower() for w in FOLLOW.findall(_norm_copy(hn))) or any(w not in told for w in _REACTION.findall(hn)):
            return False      # the newer headline brings a new step
        pa, pb = set(_PARTY.findall(ho.replace(".", ""))), set(_PARTY.findall(hn.replace(".", "")))
        if pa and pb and not (pa & pb):
            return False
        df, n = df_n
        rare = lambda t: {x for x in _event_stems(t) if df[x] <= max(2, n * 0.05)}
        x, y = rare(so), rare(sn)
        shared = len(x & y)
        r = shared / max(1, min(len(x), len(y)))
        head = similar(ho, hn, 0.62) or similar(str(old.get("headline_en") or "").lower(), str(new.get("headline_en") or "").lower(), 0.65)
        if head and k >= 5 and q >= 0.6 and shared >= 3:
            return True
        event = bool(same_event(so, sn, df_n))
        if event and ((head and k >= 4) or (k >= 4 and q >= 0.5 and r >= 0.42) or r >= 0.5):
            return True
        if k >= 4 and q >= 0.5 and _copy_first(ho) == _copy_first(hn):      # owner 31 Dec
            return (event and r >= 0.33) or (r >= 0.2 and bool(_copy_amounts(ho) & _copy_amounts(hn)))
        return False
    except Exception:
        return False


def _norm_copy(t):
    for a, b in _COPY_SAME:
        t = t.replace(a, b)
    return t
