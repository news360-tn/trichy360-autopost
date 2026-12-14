"""owner 11 Dec: taken from Kovai Minnal (their 22 Nov change, a viewer's comment): never 'நாளை' alone - people watch the reel later, so the date goes with it.

  voice (reel_script):        நாளை காலை 9 மணி   ->  நாளை, நவம்பர் 23ஆம் தேதி, காலை 9 மணி
  caption / headline:         நாளை மின்தடை       ->  நாளை (நவம்பர் 23) மின்தடை
  short screen text (hl1/2):  நாளை (நவ.23), or only நவ.23 when the line has no room

'நாளை மறுநாள்' / 'நாளை மறுதினம்' get the day after tomorrow. A நாளை that already has a date next to it is left alone.
The date is counted from the day the story is written (the writer's rule: இன்று / நாளை as from TODAY), and a story whose
நாளை has come is never posted (poster/freshness.tomorrow_is_late)."""
import datetime
import re

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
SHORT = ["ஜன.", "பிப்.", "மார்ச்", "ஏப்.", "மே", "ஜூன்", "ஜூலை", "ஆக.", "செப்.", "அக்.", "நவ.", "டிச."]
_MONTH_WORDS = "|".join(re.escape(m) for m in MONTHS + SHORT)
# நாளை as its own word (not நாளைய / நாளைக்கு / நாளையும்), optionally followed by மறுநாள் / மறுதினம்
DAY = re.compile(r"(?<![஀-௿])(?<!பிறந்த\s)(?<!நினைவு\s)(?<!பிறந்தநாள்\s)நாளை(\s*(?:மறுநாள்|மறுதினம்))?(?![஀-௿])")
HAS_DATE = re.compile(r"\d{1,2}\s*(?:ஆம்|ம்)?\s*தேதி|\d{1,2}[./-]\d{1,2}|" + _MONTH_WORDS)      # a clock time (9 மணி) is not a date


def _dated(text, m):
    """a date already sits right after (or just before) this நாளை"""
    after = text[m.end():m.end() + 22]
    before = text[max(0, m.start() - 14):m.start()]
    return bool(HAS_DATE.search(after) or HAS_DATE.search(before))


def _sub(text, make):
    out, pos = [], 0
    for m in DAY.finditer(text):
        out.append(text[pos:m.end()])
        if not _dated(text, m):
            out.append(make(m))
        pos = m.end()
    out.append(text[pos:])
    return "".join(out)


def spoken(text, today):
    def make(m):
        d = today + datetime.timedelta(days=2 if m.group(1) else 1)
        return f", {MONTHS[d.month - 1]} {d.day}ஆம் தேதி,"
    s = _sub(text, make)
    return re.sub(r",\s*([.?!,])", r"\1", s)        # no comma right before a full stop


def written(text, today, short=False):
    def make(m):
        d = today + datetime.timedelta(days=2 if m.group(1) else 1)
        return f" ({SHORT[d.month - 1]}{d.day})" if short else f" ({MONTHS[d.month - 1]} {d.day})"
    return _sub(text, make)


def screen(text, today, limit):
    """on-screen line with a length limit: 'நாளை (நவ.23)' when it fits, else the date in place of நாளை, else as it was"""
    t = written(text, today, short=True)
    if len(t) <= limit:
        return t
    def only_date(m):
        if _dated(text, m):
            return m.group(0)
        d = today + datetime.timedelta(days=2 if m.group(1) else 1)
        return f"{SHORT[d.month - 1]}{d.day}"
    # owner 11 Dec (Salem RN-691 hl1): the date in place of நாளை even when the line is still long - never a bare நாளை on screen
    return DAY.sub(only_date, text)


# 30 Nov (Salem RN-3 hl2 'நாலை காலை 9 – மாலை 4 வரை'): the writer misspelled நாளை, so it also got no date. Only before a time word,
# மின்..., மறுநாள் or a bracket: நாலை is a real word too (நாலு = four).
MISSPELT = re.compile(r"(?<![஀-௿])நாலை(?=\s*(?:காலை|மாலை|மதிய|பிற்பகல்|முற்பகல்|இரவு|அதிகாலை|மின்|மறுநாள்|மறுதினம்|\())")


def _spelled(x):
    """the same JSON with a misspelt நாளை put right (every text in it)"""
    if isinstance(x, str):
        return MISSPELT.sub("நாளை", x)
    if isinstance(x, list):
        return [_spelled(i) for i in x]
    if isinstance(x, dict):
        for k in x:
            x[k] = _spelled(x[k])
    return x


def announced_day(art):
    """the ONE coming day the newspaper's notice is about, None when it is not certain: a date printed in the TITLE, else the title's
    நாளை மறுநாள் / மறுதினம் or நாளை counted from the day it was PRINTED. Never a date of the text: Chennai RN-329 (27 Nov) printed only
    today's date there ("இன்று (27.11.2026) பறவைகள் உயிரிழந்தன ... நாளை முதல் 30-ம் தேதி வரை மூடல்") and its right நாளை would have become இன்று"""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "poster"))
    import freshness as F
    title, pub = str((art or {}).get("title") or ""), F.pub_date((art or {}).get("published"))
    ref = pub or datetime.datetime.now(IST).date()
    def dates(t):
        return {x for x in list(F.dates_in(t, ref.year)) + list(F._num_dates(t)) if ref <= x <= ref + datetime.timedelta(days=20)}
    ds = dates(title)
    if not ds and pub:
        m = DAY.search(title)
        ds = {pub + datetime.timedelta(days=2 if m.group(1) else 1)} if m else set()
    return next(iter(ds)) if len(ds) == 1 else None


def right_words(x, day, today):
    """1 Dec (Kovai RN-476, Chennai RN-375, the Madurai sample): the writer copied நாளை மறுதினம் from a notice printed YESTERDAY, so today it
    meant the wrong day and got the wrong date. A day word that does not mean the notice's one day becomes the word that does; a word with another
    date next to it is left alone (it speaks of something else)."""
    if isinstance(x, list):
        return [right_words(i, day, today) for i in x]
    if isinstance(x, dict):
        return {k: right_words(v, day, today) for k, v in x.items()}
    if not isinstance(x, str):
        return x
    word = {0: "இன்று", 1: "நாளை", 2: "நாளை மறுதினம்"}.get((day - today).days)
    out, pos = [], 0
    for m in DAY.finditer(x):
        out.append(x[pos:m.start()])
        means, w = today + datetime.timedelta(days=2 if m.group(1) else 1), m.group(0)
        if means != day and word:
            near = x[m.end():m.end() + 22] + " " + x[max(0, m.start() - 14):m.start()]
            if not _dated(x, m) or re.search(rf"(?<!\d){day.day}(?!\d)", near):
                w = word
        out.append(w)
        pos = m.end()
    out.append(x[pos:])
    return "".join(out)


def add_dates(d, today=None, art=None):
    """the finished draft (writer JSON): every நாளை gets its date - voice, headline, screen lines and caption"""
    if not isinstance(d, dict):
        return d
    d = _spelled(d)
    today = today or datetime.datetime.now(IST).date()
    try:
        day = announced_day(art) if art else None
        if day and day >= today:
            for k in ("reel_script", "tamil_headline", "caption", "slides_spec"):
                if d.get(k):
                    d[k] = right_words(d[k], day, today)
    except Exception as e:
        print("day words not checked:", str(e)[:120])
    if d.get("reel_script"):
        d["reel_script"] = spoken(str(d["reel_script"]), today)
    for k in ("tamil_headline", "caption"):
        if d.get(k):
            d[k] = written(str(d[k]), today)
    sp = d.get("slides_spec")
    if isinstance(sp, dict):
        if sp.get("hl1"):
            sp["hl1"] = screen(str(sp["hl1"]), today, 40)
        if sp.get("hl2"):
            sp["hl2"] = screen(str(sp["hl2"]), today, 28)
        for x in sp.get("slides") or []:
            if isinstance(x, dict):
                if x.get("title"):
                    x["title"] = screen(str(x["title"]), today, 18)
                x["lines"] = [screen(str(l), today, 60) for l in (x.get("lines") or [])]
    return d
