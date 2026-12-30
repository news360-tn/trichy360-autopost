"""owner 27 Dec: the dates a draft may write although the article prints no date.

The papers write நேற்று / நேற்று முன்தினம் / சனிக்கிழமை / 24-ஆம் தேதி. Our own rule makes the writer turn these into a date counted from the
article's PUBLISHED day (a reel is watched days later). The fact-checker was never told this rule: it called the right date "invented", the
right news was held and rewritten up to three times (Namakkal RN-1436, RN-1521, Karur RN-801, Erode RN-1069) and some never went out.

  note()          the lines put before the ARTICLE for a fact-checker: which date each day word of this article is
  only_dates()    True when a fact-check problem is about nothing but such a date (it is dropped)
  fine()          True when the checker lists something and says itself that it is right ("... so no issue there")
  date_number()   True when a number of the draft is only the day of such a date (validate.py, poster/post.py: "numbers not found")
  base()          owner 29 Dec: the day the article's day words are counted from. Dinamalar puts TOMORROW's paper on its site in the evening:
                  its நேற்று is then the day of the upload itself (28 Dec 19:02: "நேற்று ... குறைதீர் கூட்டம்", the Monday meeting of the 28th;
                  24 Dec 23:38: "இன்று கிறிஸ்துமஸ்"). Counted from the upload day, 15 posts of one week told a date one day too early.

A date the article does not give stays a problem. The same file is in all 7 page repositories."""
import datetime
import re

MONTHS_TA = ("ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்")
MONTHS_EN = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
WEEKDAYS = (("திங்க", "monday"), ("செவ்வாய்", "tuesday"), ("புதன்", "wednesday"), ("வியாழ", "thursday"), ("வெள்ளி", "friday"),
            ("சனி", "saturday"), ("ஞாயிற", "sunday"))
_L, _R = r"(?<![\u0B80-\u0BFF])", r"(?![\u0B80-\u0BFF])"
# longest first: நேற்று முன்தினம் is not நேற்று
DAY_WORDS = (("நேற்று முன்தினம்", -2, r"நேற்று\s*முன்\s*தினம்|நேற்று\s*முன்தின\w*"), ("நாளை மறுநாள்", 2, r"நாளை\s*மறுநாள்|நாளை\s*மறுதினம்"),
             ("நேற்று", -1, r"நேற்றிரவு|நேற்றைய|நேற்று"), ("இன்று", 0, r"இன்றிரவு|இன்றைய|இன்று"), ("நாளை", 1, r"நாளைய|நாளை"))
_MON = "|".join(MONTHS_TA)
# '24-ஆம் தேதி', '29, 30, 31 தேதிகளில்', '11 முதல் 18-ஆம் தேதி'
_BARE = re.compile(r"(?<![\d./-])((?:\d{1,2}\s*[-\u2013]?\s*(?:ஆம்|ம்|ந்)?\s*(?:தேதி\s*)?(?:,|மற்றும்|முதல்|ஆகிய)\s*){0,5}\d{1,2})\s*[-\u2013]?\s*(?:ஆம்|ம்|ந்|ஆந்|ஆகிய)?\s*தேதி")
_FINE = re.compile(r"(?:\bno (?:\w+ )?(?:issue|problem|error|conflict)s?(?: (?:there|here|with (?:this|that|it)))?|\bnot (?:a|an) (?:\w+ )?(?:issue|problem|error))"
                   r"(?:\s*\([^()]*\))?[\s.]*$|\b(?:which|this) (?:matches|is consistent with|agrees with) the article['s]*(?: \w+)?[\s.]*$", re.I)
_WANT = re.compile(r"\bnot\b|n't\b|\bno (?:specific |explicit |exact )?(?:date|month|year|weekday|day)\b|\bonly (?:says?|states?|mentions?|gives?)\b|invent|"
                   r"unspecified|unsupported|absent|without (?:a |any )?(?:date|month)|\badds?\b", re.I)
# the problem is about something else too: it stays
_OTHER = re.compile(r"\b(?:name[sd]?|aged?|ages|years? old|amount|rupees?|lakhs?|crores?|role|designation|location|town|village|district|street|"
                    r"number of|count|wrong date|contradict\w*|differs?|different|instead of)\b", re.I)


def _pub(published):
    if isinstance(published, datetime.datetime):
        return published.date()
    if isinstance(published, datetime.date):
        return published
    try:
        import freshness
        return freshness.pub_date(published)
    except Exception:
        return None


_NO_DATE = r"(?!\s*[,(]*\s*(?:" + "|".join(MONTHS_TA) + r"|ஜன|பிப்|ஏப்|ஆக|செப்|அக்|நவ|டிச|\d{1,2}\s*[./-]))"
_PAST_WORD = re.compile(_L + r"(?:நேற்று\s*முன்\s*தின\w*|நேற்றைய|நேற்றிரவு|நேற்று)" + _R + _NO_DATE)
_NOW_WORD = re.compile(_L + r"(?:இன்று|இன்றிரவு|நாளை)" + _R + r"(?!\s*வரை\s*சே)" + _NO_DATE)
_TODAY_IS = re.compile(_L + r"இன்று\s*[,(]*\s*(?:" + "|".join(MONTHS_TA) + r"|டிச|ஜன|பிப்|ஏப்|ஆக|செப்|அக்|நவ)[ ,.]*(\d{1,2})")
NEXT_PAPER, MAYBE_NEXT = (18, 30), (17, 0)      # from this hour the page is tomorrow's paper; between the two it can be either


def _clock(published):
    """(hour, minute) in IST of a published value, None when it has no time"""
    s = str(published or "")
    try:
        t = datetime.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        if t.tzinfo is not None:
            t = t.astimezone(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
        elif len(s.strip()) <= 10:
            return None
        return t.hour, t.minute
    except ValueError:
        m = re.search(r"(?<!\d)(\d{2}):(\d{2})", s)
        return (int(m.group(1)), int(m.group(2))) if m else None


def base(art):
    """the day (as text) from which நேற்று / இன்று / நாளை of this article are counted; '' when it cannot be known (the day word is then left
    out, never guessed); the article's own published value in every other case"""
    pub = str((art or {}).get("published") or "")
    try:
        if "dinamalar.com" not in str(art.get("url") or art.get("source") or ""):
            return pub
        at, day = _clock(pub), _pub(pub)
        if not at or not day or at < MAYBE_NEXT:
            return pub
        text = f"{art.get('title') or ''}\n{art.get('text') or ''}".replace("\u200b", "")
        if re.search(r"மின்\s*(?:தடை|நிறுத்த|வினியோக|விநியோக)", text[:600]):
            return pub      # a power cut's day is found by its own code (poster/freshness.py cut_day)
        past, now = _PAST_WORD.search(text), _NOW_WORD.search(text)
        if not past and not now:
            return pub
        said = _TODAY_IS.search(text)
        if not past and said:      # 'இன்று (டிச.,28)' stands in the same article: its other இன்று is that day
            return pub if int(said.group(1)) == day.day else (day + datetime.timedelta(days=1)).isoformat()
        return (day + datetime.timedelta(days=1)).isoformat() if at >= NEXT_PAPER else ""
    except Exception:
        return pub


def day_lines(art):
    """for the writer: the date of each day word of this article ('' when it has none)"""
    try:
        b, text = base(art), f"{art.get('title') or ''}\n{art.get('text') or ''}"
        words = [w for w, _k, rx in DAY_WORDS if re.search(_L + "(?:" + rx + ")" + _R + _NO_DATE, text)]
        if not words:
            return ""
        if not b:
            return "DAY WORDS: which day the article's நேற்று is cannot be known - leave the day out, never write நேற்று and never guess a date."
        day = _pub(b)
        out = [f"{w} = {MONTHS_TA[d.month - 1]} {d.day}" for w, k, _rx in DAY_WORDS if w in words for d in [day + datetime.timedelta(days=k)]] if day else []
        return "DAY WORDS OF THIS ARTICLE (write these dates, no other): " + "; ".join(out) if out else ""
    except Exception:
        return ""


def _day(y, m, n):
    try:
        return datetime.date(y + (m - 1) // 12, (m - 1) % 12 + 1, n)
    except ValueError:
        return None


def resolved(article, published):
    """[(what the article prints, date)] for every day word, weekday and month-less day number of the article"""
    pub = _pub(published)
    if not pub:
        return []
    t, out = str(article or ""), []
    left, late = t, (_clock(published) or (0, 0)) >= MAYBE_NEXT
    for word, k, rx in DAY_WORDS:
        rx = re.compile(_L + "(?:" + rx + ")" + _R)
        if rx.search(left):
            out.append((word, pub + datetime.timedelta(days=k)))
            if late:      # an evening upload can be tomorrow's paper: that date is right too (never called "invented")
                out.append((word, pub + datetime.timedelta(days=k + 1)))
            left = rx.sub(" ", left)
    for i, (ta, _en) in enumerate(WEEKDAYS):
        m = re.search(_L + "(" + ta + r"[\u0B80-\u0BFF]*?கிழமை)", t)
        if m:      # the last such day up to the published day, and the next one after it
            back = (pub.weekday() - i) % 7
            out.append((m.group(1), pub - datetime.timedelta(days=back)))
            out.append((m.group(1), pub + datetime.timedelta(days=(7 - back) if back else 7)))
    for m in _BARE.finditer(t):
        if re.search("(?:" + _MON + r")\s*(?:\d{1,2}\s*,\s*)*$", t[max(0, m.start() - 24):m.start()]):
            continue      # the article gives the month itself
        for n in map(int, re.findall(r"\d{1,2}", m.group(1))):
            near = [d for d in (_day(pub.year, pub.month + k, n) for k in (-1, 0, 1)) if d]
            past, ahead = [d for d in near if d <= pub], [d for d in near if d > pub]
            out += [(m.group(0).strip(), d) for d in ([max(past)] if past else []) + ([min(ahead)] if ahead else [])]
    return list(dict.fromkeys(out))


def note(article, published):
    """'' when the published day is not known"""
    pub = _pub(published)
    if not pub:
        return ""
    lines = [f"'{w}' = {MONTHS_EN[d.month - 1].capitalize()} {d.day} ({MONTHS_TA[d.month - 1]} {d.day}, {d:%A})" for w, d in resolved(article, pub)][:14]
    return (f"NOTE (verified, not part of the article): the article was published on {pub.day} {MONTHS_EN[pub.month - 1].capitalize()} {pub.year} "
            f"({pub:%A}). Our writer must turn the article's day words into dates counted from that day, so a date in the draft that follows from this "
            "list is CORRECT and never 'invented' or 'not in the article'"
            + (": " + "; ".join(lines) if lines else "") + f". Naming the year {pub.year} for such a date is correct too. Any other date that the "
            "article does not give is still a problem.\n\n")


# owner 30 Dec (Trichy RN-774): 'The article states that the TVK party is in power, which is a factual error as it contradicts current real-world facts' -
# the checker compared the ARTICLE with what it once learnt. Only the draft is checked, and only against the article
_WORLD = re.compile(r"real[- ]world|current political reality|political reality|(?:contradict|conflict|inconsistent)\w*[^.]{0,30}\b(?:current|present|actual|known)\b[^.]{0,20}\b(?:reality|facts?|situation|government)\b"
                    r"(?!\s+(?:of|in|given|stated|from|told)\b[^.]{0,12}\barticle)", re.I)
_ARTICLE_SAYS = re.compile(r"\barticle\s+(?:itself\s+)?(?:states|mentions|says|claims|describes|refers|implies)\b(?!\s+\d)", re.I)


def fine(problem):
    """'... this is consistent with the article, so no issue there.' is no problem (the checker's last words decide), nor is a flag that calls the
    article itself wrong"""
    p = re.sub(r"\s+", " ", str(problem or "")).strip()
    return bool(_FINE.search(p) or (_WORLD.search(p) and _ARTICLE_SAYS.search(p)))


def _dates_in(p):
    """[(month, day)] a problem text names, in Tamil or English, and the text without them"""
    out = []

    def ta(m):
        out.append((MONTHS_TA.index(m.group(1)) + 1, int(m.group(2))))
        return " "

    def en(m):
        out.append((MONTHS_EN.index((m.group(1) or m.group(4)).lower()) + 1, int(m.group(2) or m.group(3))))
        return " "
    p = re.sub("(" + _MON + r")\s*(\d{1,2})(?!\d)(?:\s*(?:ஆம்|ம்)\s*தேதி)?", ta, p)
    e = "|".join(MONTHS_EN)
    p = re.sub(rf"\b(?:({e})\s+(\d{{1,2}})(?:st|nd|rd|th)?(?!\d)|(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({e}))\b", en, p, flags=re.I)
    return out, p


def only_dates(problem, article, published):
    """True when the problem says no more than 'this date / weekday / month is not in the article' and the article's own day words give it"""
    p = re.sub(r"\s+", " ", str(problem or ""))
    if not _WANT.search(p):
        return False
    pub, got = _pub(published), resolved(article, published)
    if not pub or not got:
        return False
    names = {w for w, _k, _rx in DAY_WORDS}
    quoted = {w for w, _d in resolved(p, pub)} & names      # 'the article only says நேற்று': only நேற்று's date is right then
    if quoted:
        got = [(w, d) for w, d in got if w in quoted or w not in names]
    ok = {(d.month, d.day) for _w, d in got}
    wd = {d.weekday() for _w, d in got}
    dates, rest = _dates_in(p)
    low = rest.lower()
    days = [i for i, (ta, en) in enumerate(WEEKDAYS) if re.search(ta + r"[\u0B80-\u0BFF]*கிழமை", rest) or en in low]
    alone = [i + 1 for i, (ta, en) in enumerate(zip(MONTHS_TA, MONTHS_EN)) if re.search(_L + ta + _R, rest) or re.search(rf"\b{en}\b", low)]
    if alone and ("month" not in low or any(m not in {a for a, _b in ok} for m in alone)):
        return False      # 'the month December is not in the article (only 23-ஆம் தேதி)'
    year = "year" in low and str(pub.year) in rest
    if not dates and not days and not alone and not year:
        return False
    if any(x not in ok for x in dates) or any(i not in wd for i in days):
        return False
    for w, _d in got:      # what the article prints ('24-ஆம் தேதி'), the day numbers just accepted, the year
        rest = rest.replace(w, " ")
    rest = re.sub(rf"(?<!\d)(?:{pub.year}|{pub.year + 1}|{pub.year - 1})(?!\d)", " ", rest)
    rest = _BARE.sub(" ", rest)
    rest = re.sub(r"\bnam(?:e|es|ed|ing) (?:the|a|any|no) (?:specific )?(?:month|date|year|weekday|day)\b|\b(?:month|date|year|weekday|day) (?:is |was |being )?(?:not )?named\b", " ", rest, flags=re.I)
    rest = re.sub(r"(?:\bto|\band|,|['\u2018\"(])\s*(?:" + "|".join(str(d) for _m, d in ok) + r")(?!\d)", " ", rest)
    rest = re.sub(r"\b(?:" + "|".join(str(d) for _m, d in ok) + r")(?:st|nd|rd|th)\b", " ", rest)
    rest = re.sub(r"\b(?:slide|line|sentence|scene|card|hl)s?\s*\d+", " ", rest, flags=re.I)
    return not re.search(r"\d", rest) and not _OTHER.search(rest)


def date_number(n, text, article, published):
    """True when every place the draft writes the number n is the day of a date the article's own day words give"""
    if not re.fullmatch(r"\d{1,2}", str(n)):
        return False
    ok = {(d.month, d.day) for _w, d in resolved(article, published)}
    if int(n) not in {d for _m, d in ok}:
        return False
    hits = list(re.finditer(rf"(?<![\d.,:/])0?{int(n)}(?![\d:/]|[.,]\d)", str(text or "")))
    for m in hits:
        a, b = text[max(0, m.start() - 24):m.start()], text[m.end():m.end() + 24]
        mon = re.search("(" + _MON + r")\s*(?:\d{1,2}\s*,\s*)*$", a) or re.match(r"\s*(?:ஆம்\s*தேதி\s*)?(" + _MON + ")", b)
        if mon:
            if (MONTHS_TA.index(mon.group(1)) + 1, int(n)) not in ok:
                return False
        elif not re.match(r"\s*[-\u2013]?\s*(?:ஆம்|ம்|ந்)?\s*தேதி", b):
            return False
    return bool(hits)
