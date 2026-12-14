"""owner 11 Dec ("power cut news missed / posted twice"): how the DAY of a power cut is read. The same file on all 7 pages.

  day_only_dates   '11ம் தேதி', '11-ம் தேதி', '11ஆம் தேதி', '11ல்', '11இல்' with no month: the next day 11 on or after the day the notice
                   was printed (printed 30 Dec, '2ம் தேதி' = 2 Jan)
  text_cut_day     the cut day from an ARTICLE text: a date in brackets first ('நாளை (12.12.2026)'), else the EARLIEST date from the
                   printing day to 30 days later, else நாளை / நாளை மறுநாள் / இன்று. Never the latest date anywhere in the text (Coimbatore's 11 Dec
                   notice was read as 24 Dec - the text also named the next month's meeting)
  both_cuts        two texts that are both power-cut notices: such a pair is the same news ONLY when the cut day and the places match
                   (freshness.same_power_cut / same_cut_areas) - never by similar words (every notice is worded alike)
"""
import datetime
import os
import re
import sys

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
_CUT = re.compile(r"(?:மின்\s*தடை|மின்\s*நிறுத்த|மின்\s*வெட்டு|மின்\s*விநியோகம்\s*(?:நிறுத்த|தடை)|power\s*(?:cut|shut))(?!க்கும்|யால்)", re.I)
_NOT_CUT = re.compile(r"லிப்ட்|லிஃப்ட்|லிப்டில்|லிஃப்டில்|\blift\b|elevator|புதுச்சேரி|puducherry", re.I)
_MONTHS = ("ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்",
           "ஜன", "பிப்", "மார்", "ஏப்", "ஆக", "செப்", "அக்", "நவ", "டிச")
_MONTH_BEFORE = re.compile(r"(?:%s|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*-?\s*$" % "|".join(_MONTHS), re.I)
_NOT_A_DAY = re.compile(r"(?:வார்டு|வார்டில்|எண்|நம்பர்|பிளாக்|தெரு|ward|no\.?)\s*-?\s*$", re.I)      # 'வார்டு 5ல்' is a ward
DAY_THEDI = re.compile(r"(?<![\d.:/])(\d{1,2})\s*-?\s*(?:ம்|ஆம்|வது)?\s*தேதி")
DAY_IL = re.compile(r"(?<![\d.:/])(\d{1,2})\s*-?\s*(?:ல்|இல்)(?![஀-௿])")
# owner 14 Dec: 'நாளை மறுநாள்' (the day after tomorrow) is day + 2, never நாளை (day + 1)
TOMORROW = re.compile(r"(?<![஀-௿])நாளை(?!ய|க்கு|யும்|\s*மறு\s*(?:நாள்|தினம்))|(?<!after\s)\btomorrow\b", re.I)
DAY_AFTER = re.compile(r"(?<![஀-௿])நாளை\s*மறு\s*(?:நாள்|தினம்)|\bday\s+after\s+tomorrow\b", re.I)
TODAY = re.compile(r"(?<![஀-௿])இன்று|\btoday\b", re.I)
NUM_DATE = re.compile(r"(?<![\d.])(\d{1,2})[./-](\d{1,2})[./-](20\d\d|\d\d)(?![\d.])")


def _fr():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.append(here)
    import freshness
    return freshness


def is_cut(text):
    t = str(text or "")
    return bool(_CUT.search(t)) and not _NOT_CUT.search(t)


def both_cuts(a, b):
    """both texts open as a power-cut notice (their first 300 letters - a story that only mentions a cut is not one)"""
    return is_cut(str(a or "")[:300]) and is_cut(str(b or "")[:300])


def _next_day_n(ref, n):
    if not 1 <= n <= 31:
        return None
    y, m = ref.year, ref.month
    if n < ref.day:
        m += 1
        if m > 12:
            y, m = y + 1, 1
    try:
        return datetime.date(y, m, n)
    except ValueError:
        return None


def day_only_dates(text, ref):
    """days written without a month ('11ம் தேதி', '11ல் மின் தடை') -> dates: the next such day on or after `ref` (the printing day)"""
    t, out = str(text or ""), []
    if not ref:
        return out
    for rx, need_power in ((DAY_THEDI, False), (DAY_IL, True)):
        for m in rx.finditer(t):
            before = t[max(0, m.start() - 16):m.start()]
            if _MONTH_BEFORE.search(before) or _NOT_A_DAY.search(before):
                continue      # 'டிசம்பர் 11ம் தேதி' is read with its month elsewhere; 'வார்டு 5ல்' is no day
            if need_power and not re.search(r"மின்|power", t[max(0, m.start() - 60):m.end() + 60], re.I):
                continue      # '11ல்' is a day only next to the power cut it dates
            d = _next_day_n(ref, int(m.group(1)))
            if d and d not in out:
                out.append(d)
    return out


def num_dates(text):
    out = []
    for m in NUM_DATE.finditer(str(text or "")):
        y = int(m.group(3))
        try:
            out.append(datetime.date(y + 2000 if y < 100 else y, int(m.group(2)), int(m.group(1))))
        except ValueError:
            pass
    return out


def explicit_dates(text, ref):
    """dates with a month ('12 டிசம்பர்', 'டிச.12', '12.12.2026') near `ref`; a January date read in December is next year's"""
    F = _fr()
    out = []
    for d in list(F.dates_in(str(text or ""), ref.year)) + num_dates(text):
        if (d - ref).days < -200:
            try:
                d = d.replace(year=d.year + 1)
            except ValueError:
                continue
        if abs((d - ref).days) < 300 and d not in out:
            out.append(d)
    return out


def text_cut_day(text, published, today=None):
    """(cut day, True when a date was printed) of a notice's TEXT - see the module note. (None, False) when it says no day."""
    F = _fr()
    pub = F.pub_date(published)
    ref = pub or today or datetime.datetime.now(IST).date()
    t = str(text or "")
    def ok(d):
        return d >= ref and (d - ref).days <= 30
    for m in re.finditer(r"[(\[]([^()\[\]]{1,40})[)\]]", t):      # 'நாளை (12.12.2026)' - the paper's own date for this notice
        ds = [d for d in explicit_dates(m.group(1), ref) + day_only_dates(m.group(1), ref) if ok(d)]
        if ds:
            return min(ds), True
    ds = [d for d in explicit_dates(t, ref) + day_only_dates(t, ref) if ok(d)]
    if ds:
        return min(ds), True
    if pub and TOMORROW.search(t):
        return pub + datetime.timedelta(days=1), False
    if pub and DAY_AFTER.search(t):
        return pub + datetime.timedelta(days=2), False
    if pub and TODAY.search(t):
        return pub, False
    return None, False
