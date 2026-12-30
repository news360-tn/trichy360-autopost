"""owner 29 Dec ("original source vs news written ... do not produce that kind of issue again"): one week of posts (23-29 Dec, 1,068 posts of
the 11 pages) was compared with the articles they came from. This file holds what was found, as code, the same file on all 7 repos.

  * repair(d, article, title, published): faults that code can put right without a doubt - the same date said twice, a day word (நேற்று) left
    in the text, மதுரி for மதுரை, a verb said twice, 'வழக்குப்பதிவு செய்து' and filler sentences the article does not have, a town before MP / MLA that the
    article does not join with a seat, a headline
    that ends with a full stop or says the same death twice.
  * problems(d, article, title): claims the article does not make - a released / arrested / murdered / suspended that is nowhere in it, another
    office for a person (முதல்வர் -> துணை முதல்வர்), an office holder's name the article does not give, a recommendation told as a decision,
    the dead person listed among the arrested, a voice that opens with another news than the headline. They go back to the writer.
  * last(row, log): both once more on the text that is really posted. The second fact check rewrites a story minutes before it goes out
    (poster/factgate.py) and nothing looked at that text again: 37 posts of the week said நேற்று although the writer had put the date.

Nothing here adds a fact. Never raises to its callers' harm: every caller goes on without it."""
import datetime
import json
import re

import validate as V

TA = "\u0B80-\u0BFF"
B, E = rf"(?<![{TA}])", rf"(?![{TA}])"
MON = V._MON_ALL
PREFIX = "not as in the article:"

# ---------------------------------------------------------------- repairs
_DATE = re.compile(rf"(?P<m>{MON})\s*(?P<d>\d{{1,2}})(?P<s>\s*[-\u2010-\u2013]?\s*(?:ஆம்|ம்)?(?:\s*தேதி(?:யன்று|யில்)?)?)" + rf"(?![\d{TA}])")
_GAP = re.compile(r"[\s,(]*(?:அன்று[\s,(]*)?")


def one_date(t):
    """'டிசம்பர் 25ஆம் தேதி டிசம்பர் 25ஆம் தேதி', 'டிசம்பர் 28ஆம் தேதி (டிசம்பர் 28)' -> the date once"""
    t = str(t or "")
    for _ in range(6):
        prev = None
        for m in _DATE.finditer(t):
            if prev and (prev["m"], int(prev["d"])) == (m["m"], int(m["d"])) and _GAP.fullmatch(t[prev.end():m.start()]):
                gap, tail = t[prev.end():m.start()], t[m.end():]
                if "(" in gap:
                    if not tail.lstrip().startswith(")"):
                        prev = m
                        continue
                    tail = tail.lstrip()[1:]
                keep = prev.group(0) if len(prev.group(0)) >= len(m.group(0)) else m.group(0)
                t = t[:prev.start()] + keep.rstrip() + (" " if tail and re.match(rf"[\d{TA}(]", tail) else "") + tail
                break
            prev = m
        else:
            break
    return t


_NOUN = r"(?:தினம்|தேதி|நாள்)"
_DAYTIME = r"(?:அதிகாலை|காலை|மதியம்|பிற்பகல்|மாலை|இரவு|நள்ளிரவு)"
_ADJ = re.compile(rf"{B}(நேற்றைய|இன்றைய|நாளைய)(?:\s+{_NOUN}{E}|(?=\s+{_DAYTIME}))")
_YDAY = re.compile(rf"{B}நேற்றைய{E}(?!\s+நிலவர)")
_PAST = re.compile(rf"{B}(?:நேற்று\s+முன்தினம்|நேற்றைய\s+{_NOUN}|நேற்றைய\s+நிலவரப்படி|நேற்றைய|நேற்று){E}[ \t]*,?[ \t]*")
_PAST_LINE = re.compile(rf"(?m)^[^\n{TA}]*(?:நாள்|தேதி)\s*:\s*(?:நேற்று\s+முன்தினம்|நேற்று)\s*$\n?")
_PAST_DATED = re.compile(rf"{B}(?:நேற்று\s+முன்தினம்|நேற்றைய\s+{_NOUN}|நேற்று)\s*\(\s*((?:{MON})\s*\d{{1,2}}(?:\s*ஆம்\s*தேதி)?)\s*\)")
_OFF = {"நேற்றைய": -1, "இன்றைய": 0, "நாளைய": 1}


def _written(day, voice):
    return f"{V._MON_TA[day.month - 1]} {day.day}" + ("ஆம் தேதி" if voice else "")


def paper_day(art):
    """the published value the day words are counted from (daynote.base)"""
    try:
        import daynote
        return daynote.base(art)
    except Exception:
        return (art or {}).get("published")


def day_words(d, published):
    """day words become dates; when the article's day is not known a past day word goes (no date is guessed)"""
    if V._is_cut(d):
        return
    pub = V._pub(published)
    dated = lambda t: _PAST_DATED.sub(r"\1", str(t or ""))
    _fields(d, dated)
    if pub:
        def rep(voice):
            def f(m):
                return _written(pub + datetime.timedelta(days=_OFF.get(m.group(0).split()[0], -1)), voice)
            return lambda t: _YDAY.sub(f, _ADJ.sub(f, str(t or "")))
        _fields(d, rep(False), rep(True))
        V.repair_day_words(d, published)
    else:
        def drop(t):
            t = _PAST_LINE.sub("", str(t or ""))
            t = re.sub(rf"{B}நேற்றிரவு{E}", "இரவு", t)
            return _PAST.sub("", t)
        _fields(d, drop, drop)


def right_day(d, art):
    """an evening upload is tomorrow's paper (daynote.base): a date that was counted from the upload day is one day early - put right"""
    try:
        import daynote
        b, raw = V._pub(daynote.base(art)), V._pub((art or {}).get("published"))
        text = f"{art.get('title') or ''}\n{art.get('text') or ''}".replace("\u200b", "")
        if not b or not raw or b == raw or V._is_cut(d) or re.search(rf"{B}நேற்று\s*முன்", text) or not re.search(rf"{B}(?:நேற்று|நேற்றைய|நேற்றிரவு){E}", text):
            return
        early = raw - datetime.timedelta(days=1)
        if re.search(rf"(?<![\d.,:]){early.day}(?![\d.,:]*\d)\s*(?:-?\s*(?:ஆம்|ம்|ந்)|[./-]\s*{early.month}(?!\d))|(?:{MON}|டிச|ஜன|பிப்|ஏப்|ஆக|செப்|அக்|நவ)[ ,.]*{early.day}(?!\d)", text):
            return      # the article prints that date itself
        rx = re.compile(rf"{V._MON_TA[early.month - 1]}(\s*){early.day}(?!\d)")
        _fields(d, lambda t: rx.sub(lambda m: f"{V._MON_TA[raw.month - 1]}{m.group(1)}{raw.day}", str(t or "")))
    except Exception as e:
        print("day not checked:", str(e)[:100])


def _fields(d, fn, voice_fn=None):
    """fn over every text of the draft (voice_fn for the voice)"""
    keep = d.get("reel_script")
    V._map_texts(d, fn)
    if voice_fn and isinstance(keep, str):
        d["reel_script"] = voice_fn(keep)
    if isinstance(d.get("instagram_caption"), str):
        d["instagram_caption"] = fn(d["instagram_caption"])


_TWICE = ((re.compile(rf"{B}இறந்ததாக\s+(?=உயிரிழந்ததாக)"), ""), (re.compile(rf"{B}உயிரிழந்ததாக\s+(?=இறந்ததாக)"), ""),
          (re.compile(rf"{B}மோதி\s+(?=மோதி)"), ""), (re.compile(rf"{B}கைது\s+செய்து\s+(?=கைது)"), ""),
          (re.compile(rf"{B}(?:உயிரிழந்து|இறந்து|பலியாகி)\s+(?=உயிரிழந்|இறந்|பலியா)"), ""))


def verbs_once(t):
    for rx, by in _TWICE:
        t = rx.sub(by, str(t or ""))
    return t


_CASE_IN_ART = re.compile(r"வழக்கு|வழக்க|எஃப்\.?ஐ\.?ஆர்|எப்\.?ஐ\.?ஆர்|\bFIR\b|\bcase\b|பதிவு\s*செய்|பதிந்து", re.I)
_CASE = re.compile(rf"{B}வழக்கு(?:ப்)?\s*பதிவு\s*செய்து(?:ள்ள)?[ \t]*,?[ \t]+(?=(?:\S+[ \t]+){{0,3}}?(?:விசார|தேடி|ஆய்வு|போலீ|காவல்))")
_CASE_BY = re.compile(rf"{B}வழக்கு(?:ப்)?\s*பதிவு\s*செய்த[ \t]+(?=\S*(?:போலீ|காவல்))")


def no_made_up_case(t):
    """'வழக்குப்பதிவு செய்து விசாரிக்கின்றனர்' of an article that only says the police are looking into it"""
    return _CASE_BY.sub("", _CASE.sub("", str(t or "")))


# (the sentence, what the article must hold for it to stay) - sentences the writer closes a short news with
_FILLER = (
    (re.compile(r"(?:விவரங்கள்|தகவல்கள்|தகவல்|விவரம்)\s+(?:\S+\s+){0,3}(?:வெளியா|கிடைத்த|கிடைக்க|வந்த)\S*\s+(?:\S+\s+){0,2}(?:பகிர|பதிவிட|தெரிவிக்கப்படும்|வெளியிட)"), None),
    (re.compile(r"விசாரணை\s+(?:\S+\s+){0,3}(?:தொடர்கிறது|நடந்து\s+வருகிறது|நடைபெற்று\s+வருகிறது|நடக்கிறது)"), r"விசார|தேடி\s*வரு|investigat"),
    (re.compile(r"(?:அறிவிப்பு|அறிவிப்பும்|தகவல்|தகவலும்|விவரம்|விவரங்கள்)\s+(?:\S+\s+){0,3}(?:வெளியாகவில்லை|வெளியிடப்படவில்லை|தெரிவிக்கப்படவில்லை)"),
     r"வெளியாகவில்லை|வெளியிடப்படவில்லை|வெளியிடவில்லை|தெரிவிக்கப்படவில்லை|அறிவிக்கவில்லை|அறிவிக்கப்படவில்லை|தெரியவில்லை|தகவல்\s*இல்லை"),
    (re.compile(r"(?:யாரும்|எவரும்|இதுவரை)\s+(?:\S+\s+){0,3}கைது\s+செய்யப்படவில்லை"), r"கைது\s*செய்யப்படவில்லை|கைது\s*செய்யவில்லை|கைது\s*இல்லை"),
    (re.compile(r"பரபரப்பை\s+(?:\S+\s+){0,2}ஏற்படுத்தி"), r"பரபரப்"),
    (re.compile(r"சோகத்தை\s+(?:\S+\s+){0,2}ஏற்படுத்தி"), r"சோக"),
    (re.compile(r"(?:நிம்மதி|மகிழ்ச்சி)\s*(?:அடைந்|யடைந்)"), r"நிம்மதி|மகிழ்"),
    (re.compile(r"அதிர்ச்சி(?:யை\s+(?:\S+\s+){0,2}ஏற்படுத்தி|\s*அடைந்|யடைந்)"), r"அதிர்ச்சி"),
)
_KEEP = re.compile(r"பின்தொடரு|அனுப்புங்கள்|பதிவிடுவோம்|Follow|Save|^\s*[#📞☎🌐🔗]")
FILLER_WORDS = 10
_FACT = re.compile(r"கைது|சிறை|தூக்கி|மீட்|தேடி|பறிமுதல்|உயிரிழ|பலி|கண்டு|கண்ட|பார்த்து|விற்ப|அளித்த|வழங்க|உத்தரவ")      # the sentence tells something


def no_filler(t, article):
    """a closing sentence without a fact that the article does not have goes; a sentence with a number, or a long one, is left to the checks"""
    out = []
    for line in str(t or "").split("\n"):
        kept = []
        for s in re.split(r"(?<=[.!?])\s+", line):
            words = re.findall(rf"[{TA}\w]+", s)
            bad = 0 < len(words) <= FILLER_WORDS and not re.search(r"\d", s) and not _KEEP.search(s) and not _FACT.search(re.sub(r"கைது\s+செய்யப்படவில்லை", "", s)) and any(
                rx.search(s) and not (need and re.search(need, article, re.I)) for rx, need in _FILLER)
            if not bad:
                kept.append(s)
        if kept or not line.strip():
            out.append(" ".join(kept))
    return "\n".join(out)


_DEAD = r"(?:உயிரிழப்பு|பலி|மரணம்|சாவு|உயிரிழந்தார்|இறந்தார்|இறப்பு)"
_WHO = r"(?:இளைஞர்|வாலிபர்|முதியவர்|மூதாட்டி|பெண்|ஆண்|ஒருவர்|தொழிலாளி|டிரைவர்|ஓட்டுநர்|விவசாயி|மாணவர்|மாணவி|சிறுவன்|சிறுமி|குழந்தை)"


def headline(t):
    """no full stop at the end; 'உரிமையாளர் உயிரிழப்பு: இளைஞர் பலி' (one death read as two) -> the first part"""
    t = str(t or "").strip()
    m = re.search(rf"(?:^|\s)([{TA}]{{3,}})\.$", t)
    if m:
        t = t[:-1].rstrip()
    if t.count(":") == 1:
        a, b = (x.strip() for x in t.split(":"))
        if re.search(_DEAD + r"$", a) and re.fullmatch(rf"{_WHO}\s+{_DEAD}", b):
            t = a
    return t


# owner 30 Dec (Trichy RN-770 'திருச்சி எம்பி அருண் நேரு'; the article has 'திமுக எம்பி அருண் நேரு', his seat is Perambalur): the writer puts the page's
# town before MP / MLA to have the place in the first words. A seat the article does not give is left out.
_SEAT = r"(?:எம்\.?\s?பி(?![\u0B80-\u0BFF]*ி?ஏ)|எம்\.?\s?எல்\.?\s?ஏ)"
_PARTY = r"(?:(?:முன்னாள்|தி\.?மு\.?க\.?|அ\.?தி\.?மு\.?க\.?|த\.?வெ\.?க\.?|பா\.?ஜ\.?(?:க\.?)?|ம\.?தி\.?மு\.?க\.?|தே\.?மு\.?தி\.?க\.?|பா\.?ம\.?க\.?|வி\.?சி\.?க\.?|காங்கிரஸ்|காங்\.?)\s+){0,2}"
_SEAT_WORD = r"(?:தொகுதி|மக்களவை|லோக்சபா|நாடாளுமன்ற|பாராளுமன்ற|சட்டமன்ற|சட்டசபை|" + _SEAT + ")"


def no_made_up_seat(t, art):
    """'X எம்பி அருண் நேரு' without the X when the article never joins X with a seat; at the start of a short line X stays as the place ('X: எம்பி ...')"""
    t = str(t or "")
    if not re.search(_SEAT, t):
        return t
    import samename
    for names in samename.DISTRICTS.values():
        for n in names:
            rx = re.compile(rf"{B}{re.escape(n)}\s+(?={_PARTY}{_SEAT}\.?\s+(?!அலுவலக|பதவி|தேர்தல|இடைத்தேர்தல|வேட்பாளர|நிதி|சீட்|தொகுதி)[{TA}])")
            if rx.search(t) and not re.search(rf"{samename._stem(n)}[{TA}]*[\s,]+(?:\S+\s+){{0,3}}{_SEAT_WORD}", art):
                short = len(t) <= 110 and "\n" not in t and not re.search(r"[.!?]\s*$", t)
                t = rx.sub(lambda m: f"{n}: " if short and m.start() == 0 else "", t)
    return t


MISSPELT = ((re.compile(rf"{B}மதுரி(?=யில்|யின்|யை|யி|க்|ச்|த்|ப்|{E})"), "மதுரை", "மதுரி"),)


def repair(d, article="", title="", published=None):
    """puts the draft right in place and returns it; article = '' (not readable): only what needs no article"""
    if not isinstance(d, dict):
        return d
    article = str(article or "").replace("\u200b", "")
    art = f"{title or ''}\n{article}"
    day_words(d, published)
    steps = [one_date, verbs_once]
    for rx, right, wrong in MISSPELT:
        if wrong not in art:
            steps.append(lambda t, rx=rx, right=right: rx.sub(right, str(t or "")))
    if len(str(article or "")) >= 200:
        if not _CASE_IN_ART.search(art):
            steps.append(no_made_up_case)
        steps.append(lambda t: no_made_up_seat(t, art))
    for fn in steps:
        _fields(d, fn)
    if len(str(article or "")) >= 200:
        for k in ("reel_script", "caption", "instagram_caption"):      # never a headline or a card line
            if isinstance(d.get(k), str):
                d[k] = no_filler(d[k], art)
    if isinstance(d.get("tamil_headline"), str):
        d["tamil_headline"] = headline(d["tamil_headline"])
    sp = d.get("slides_spec")
    if isinstance(sp, dict):
        for k in ("hl1", "hl2"):
            if isinstance(sp.get(k), str):
                sp[k] = headline(sp[k])
    return d


def mend_heads(d, article=""):
    """an opening line with a dropped word ('தங்கக் நம்பெருமாள்') becomes the matching part of the full headline, whole (validate.WHOLE letters)"""
    sp = d.get("slides_spec")
    if not isinstance(sp, dict):
        return
    parts = [x.strip() for x in re.split(r"[:;]", str(d.get("tamil_headline") or "")) if x.strip()]
    for k in ("hl1", "hl2"):
        one = dict(d, slides_spec={k: sp.get(k)}, tamil_headline="", caption=f"{d.get('tamil_headline') or ''}\n{d.get('caption') or ''}")
        if sp.get(k) and broken_problems(one, article):
            fits = [x for x in (parts if k == "hl1" else parts[1:]) if len(x.split()) >= 3 and len(x) <= getattr(V, "WHOLE", {}).get(k, 40)]
            if fits:
                print(f"{k} had lost a word: {sp[k]!r} -> {fits[0]!r}")
                sp[k] = fits[0]


def put_right(d, art):
    """all repairs of a draft with its article (dict: url, title, text, published)"""
    right_day(d, art or {})
    mend_heads(d, (art or {}).get("text") or "")
    return repair(d, (art or {}).get("text") or "", (art or {}).get("title") or "", paper_day(art))


# ---------------------------------------------------------------- problems
# (what the draft says, what the article must hold, what to tell the writer)
_DIED = r"உயிரிழ|பலி|இறந்|இறப்|மரண|சாவு|சடல|பிணம|கொலை|கொன்ற|காலமான|மறைந்|மறைவு|உடலை|உடல்|\bdie|dead|death|kill|murder"
CLAIMS = (
    (rf"{B}(?:விடுதலையா|விடுதலை\s*(?:செய்யப்|ஆன|ஆகி|பெற்ற)|விடுவிக்கப்பட்ட)", r"விடுதலை|விடுவி|ஜாமீன்|releas|acquit|\bbail|freed", "a release (விடுதலை)"),
    (rf"{B}கைது", r"கைது|கைதா|கைதி|சிறை|பிடித்த|பிடிபட்|பிடிப்பட்|சிக்கி|சுற்றி\s*வளை|காவலில்|ஆஜர்|arrest|custody|held|nabbed", "an arrest (கைது)"),
    (rf"{B}(?:கொலை|படுகொலை)", r"கொலை|கொன்ற|கொல்ல|வெட்டி|வெட்டிக்|குத்தி|அடித்து|எரித்து|கழுத்து|murder|kill|hack|stab", "a murder (கொலை)"),
    (rf"{B}தற்கொலை", r"தற்கொலை|தூக்கு|தூக்கில்|தூக்கிட்|விஷம்|விஷ|பூச்சிக்கொல்லி|பூச்சி\s*மருந்து|உயிரை\s*மாய்|தீக்குளி|குதித்|suicide|hang", "a suicide (தற்கொலை)"),
    (rf"{B}சிறையில்\s*அடை", r"சிறை|காவலில்|ரிமாண்ட்|jail|prison|remand", "that someone was sent to prison (சிறை)"),
    (rf"{B}(?:உயிரிழந்|உயிரிழப்பு|பலியா|பலி{E}|மரணமடை|இறந்தா)", _DIED, "a death (உயிரிழப்பு)"),
    (rf"{B}(?:சஸ்பெண்ட்|பணியிடை\s*நீக்க|இடைநீக்க)", r"சஸ்பெண்ட்|பணியிடை|இடைநீக்க|இடை\s*நீக்க|நீக்க|suspen", "a suspension (பணியிடை நீக்கம்)"),
    (rf"{B}சாலை\s*மறியல்", r"மறியல்|மறித்|block", "a road block (சாலை மறியல்)"),
    (rf"{B}(?:உண்ணாவிரத)", r"உண்ணாவிரத|உண்ணா|பட்டினி|fast", "a fast (உண்ணாவிரதம்)"),
    (rf"{B}(?:ஆயுள்\s*தண்டனை|தூக்குத்\s*தண்டனை|மரண\s*தண்டனை)", r"ஆயுள்|தூக்கு|மரண\s*தண்டனை|life|death", "a sentence (தண்டனை)"),
    (rf"{B}(?:உறுதியாகியுள்ள|உறுதி\s*செய்யப்பட்ட|நிரூபண|அம்பல)", r"உறுதி|நிரூப|அம்பல|தெரியவந்|தெரிய\s*வந்|கண்டுபிடி|கண்டறி|confirm|prove", "a proof (உறுதி)"),
    (rf"{B}(?:ராஜினாமா)", r"ராஜினாமா|பதவி\s*விலக|விலகி|விலகு|resign", "a resignation (ராஜினாமா)"),
)
CLAIMS = tuple((re.compile(a), re.compile(b, re.I), c) for a, b, c in CLAIMS)
_NO_CLAIM = re.compile(r"விடுதலைச்\s*சிறுத்தை\S*|விடுதலைப்\s*(?:போர\S*|புலி\S*)|உடல்\s*நல\S*|உடல்நல\S*|உடற்\S*")

_OFFICE = (      # an office, its words in the article; the longest form first
    ("துணை முதல்வர்", rf"{B}துணை\s*(?:முதல்வர்|முதலமைச்சர்)", r"துணை\s*(?:முதல்வ|முதலமைச்ச)|deputy"),
    ("முதல்வர்", rf"{B}(?<!துணை )(?<!முன்னாள் )(?:முதல்வர்|முதலமைச்சர்)", r"முதல்வ|முதலமைச்ச|\bCM\b|chief minister"),
    ("பிரதமர்", rf"{B}(?<!முன்னாள் )பிரதமர்", r"பிரதம|\bPM\b|prime minister"),
    ("ஆளுநர்", rf"{B}(?<!முன்னாள் )(?:ஆளுநர்|கவர்னர்)", r"ஆளுந|கவர்ன|governor"),
    ("ஜனாதிபதி", rf"{B}(?<!முன்னாள் )(?:ஜனாதிபதி|குடியரசுத்\s*தலைவர்)", r"ஜனாதிபதி|குடியரசு|president"),
)
# the head of a college / school is a முதல்வர் too: the name check is only for the offices of the state and the country
_SCHOOL = re.compile(r"கல்லூரி|பள்ளி|வித்யாலயா|பல்கலை|கல்வி\s*நிறுவன")
_NOT_NAME = re.compile(r"உத்தரவ|அறிவி|தலைமை|மருந்த|காப்பீட்|கோப்பை|தனிப்|தனிப்பிரிவ|அலுவல|திட்ட|பதவி|வேட்பாளர்|வெளியிட|தொடங்|திறந்|வருகை|நிவாரண|பொது|மற்றும்|தெரிவி|கூறி|மீது|முன்ன|கலந்து|"
                       r"இன்று|நேற்று|நாளை|வழங்|ஆய்வு|ஆலோசனை|கடிதம்|பேசி|பேச்சு|சிறப்பு|உள்ளிட்ட|ஆகிய|பங்கேற்|காலை|இலவச|நேரில்|கவனத்|சந்தி|அவர்|என்ற|பதில்|ரோடு|வரும்|விரைவில்|"
                       r"வீட்டு|மாநில|தமிழ|மத்திய|அமைச்ச|ஆணை|பரிந்|பரிசு|ஒப்பு|மேற்|குறை|சாலை|கிராம|நகர|மு\.க|டாக்டர்|திரு")


def _stems(t, n=4):
    return {w[:n] for w in re.findall(rf"[{TA}]{{3,}}", str(t or ""))}


def office_problems(d, art):
    out, flat = [], re.sub(r"\s+", " ", art)
    for name, text in V._screen_texts(d):
        text = re.sub(r"\s+", " ", str(text or ""))
        for office, rx, in_art in _OFFICE:
            for m in re.finditer(rx, text):
                near = text[max(0, m.start() - 60):m.end() + 30]
                if _SCHOOL.search(near) or office != "துணை முதல்வர்" and _SCHOOL.search(flat) and "அரசு" not in near:
                    continue
                told = re.search(in_art, flat, re.I)
                if not told and office == "துணை முதல்வர்":
                    out.append(f"{PREFIX} {name} says '{m.group(0)}', the article never does - write the office exactly as the article gives it")
                    continue
                n = re.match(rf"\s+((?:[{TA}]{{1,3}}\.\s*)*)([{TA}]{{4,}})", text[m.end():])
                if not n or _NOT_NAME.match(n.group(2)):
                    continue
                stem = n.group(2)[:4]
                if stem not in flat:
                    out.append(f"{PREFIX} {name} names '{m.group(0)} {n.group(2)}', the article does not give this name - leave the name out, never add an office holder from your own knowledge")
                elif office == "முதல்வர்" and not re.search(rf"(?<!துணை )(?<!முன்னாள் )(?:முதல்வ|முதலமைச்ச)\S*\s+(?:\S+\s+){{0,3}}\S*{re.escape(stem)}|{re.escape(stem)}\S*\s+(?:\S+\s+){{0,2}}(?:முதல்வ|முதலமைச்ச)", flat) \
                        and re.search(rf"(?:துணை\s*முதல்வ|துணை\s*முதலமைச்ச|முன்னாள்|அமைச்சர்|எம்\.?எல்\.?ஏ|எம்\.?பி|தலைவர்|செயலாளர்|செயலர்)\S*\s+(?:\S+\s+){{0,2}}\S*{re.escape(stem)}", flat):
                    out.append(f"{PREFIX} {name} calls '{n.group(2)}' {m.group(0)}, the article gives this person another office - write it exactly as the article does")
    return out


_DECIDED = re.compile(r"(?:அறிவிப்பு|அறிவிக்கப்பட்டது|அறிவிக்கப்பட்டுள்ளது|ஒப்புதல்|அனுமதி)\s*$")
_ONLY_ASKED = re.compile(r"பரிந்துரை|அறிவிக்க(?:ப்பட|க்)?\s*(?:உள்ள|வேண்டும்|கோரி|வலியுறுத்|இருக்கி)|கருத்துரு|முன்மொழி")
_ASKED = re.compile(r"பரிந்துரை|கோரிக்கை|கோரி|வலியுறுத்|முன்மொழி|கருத்துரு|எதிர்பார்|வேண்டுகோள்")
_SOFT_HEAD = re.compile(_ASKED.pattern + r"|கேட்டு|வேண்டும்|மனு|முடிவு|திட்ட|ஆலோசனை|உள்ள")
_IS_DECIDED = re.compile(r"அறிவிக்கப்பட்டு|அறிவிக்கப்பட்ட|அறிவித்த|அறிவித்து|அறிவிப்பு\s*(?:வெளி|செய்|விடு)|அறிவிப்பை|அறிவித்தார்|ஒப்புதல்\s*(?:அளி|வழங்|பெற|தந்)|அனுமதி\s*(?:அளி|வழங்|தந்|பெற)|அரசாணை")


def decision_problems(d, art, title=""):
    sp = d.get("slides_spec") if isinstance(d.get("slides_spec"), dict) else {}
    heads = [("tamil_headline", d.get("tamil_headline")), ("hl1", sp.get("hl1")), ("hl2", sp.get("hl2"))]
    main = str(d.get("tamil_headline") or "")
    if _DECIDED.search(re.split(r"[:;]", main)[0].strip()) and not _SOFT_HEAD.search(main):
        voice1 = re.split(r"(?<=[.!?])\s+", str(d.get("reel_script") or "").strip())[0]
        if re.search(r"அறிவிக்கப்பட\s*(?:உள்ள|வுள்ள)", voice1) or _ASKED.search(str(title or "")) and not re.search(r"அறிவி|உத்தரவ|ஒப்புதல்|அனுமதி", str(title or "")):
            return [f"{PREFIX} tamil_headline tells a decision, the article only a recommendation / demand / what is still to come - say பரிந்துரை / கோரிக்கை / அறிவிக்கப்பட உள்ளது"]
    if _ONLY_ASKED.search(art) and not _IS_DECIDED.search(art):
        for name, t in heads:
            for part in re.split(r"[:;,]", str(t or "")):
                if _DECIDED.search(part.strip()):
                    return [f"{PREFIX} {name} tells a decision ('{part.strip()[-40:]}'), the article only tells a recommendation / plan - say பரிந்துரை / கோரிக்கை / திட்டம் as the article does"]
    return []


_VICTIM = re.compile(rf"(?:உயிரிழந்த|கொலை\s*செய்யப்பட்ட|கொல்லப்பட்ட|இறந்த|பலியான|மரணமடைந்த)\s+(?:\S+\s+){{0,2}}?([{TA}]{{4,}})")
_CASE_OF = re.compile(rf"([{TA}]{{4,}})\s+(?:காவல்\s*|லாக்கப்\s*|மர்ம\s*)?(?:மரண|கொலை)\s*வழக்")
_LISTED = rf"(?:\s+[{TA}]{{2,}})?(?:\s*,|\s+(?:மற்றும்|ஆகிய|ஆகியோர்|உள்ளிட்ட|உட்பட))"
_OF_DEATH = re.compile(r"கொலை|மரண|உயிரிழ|இறந்|இறப்பு|பலி|தாக்கிய|கொன்ற")


def victim_problems(d, art):
    cases = {m.group(1) for m in _CASE_OF.finditer(art)}
    names_ = {m.group(1) for m in _VICTIM.finditer(art)} | cases
    names_ = {n for n in names_ if (n in cases or len(re.findall(re.escape(n[:5]), art)) >= 2) and not re.search(r"வர்$|வரின்|சம்ப|வழக்|குடும்ப|நபர|இளைஞ|பெண்|தொழில|மாணவ|சிறுவ|சிறுமி|காவல|போலீ|பேரின்|அவர|மகள்|மகன்|தாய்|மனைவி|கணவ|ஆணவ|இரட்டை|படுகொ|பெண்|ஊழிய|தொடர்|மாநில|பகுதி|இந்த|அந்த|ஒருவ", n)}
    for name, text in V._screen_texts(d):
        for s in re.split(r"(?<=[.!?])\s+|\n", str(text or "")):
            if not re.search(r"கைது\s*(?:செய்யப்பட்ட|$)|கைதான", s.strip(" .")):
                continue
            for n in names_:
                for m in re.finditer(re.escape(n[:5]) + rf"[{TA}]*", s):
                    after = s[m.end():]
                    if re.match(_LISTED, after) and not _OF_DEATH.search(after[:40]) and not _OF_DEATH.search(s[max(0, m.start() - 25):m.start()]):
                        return [f"{PREFIX} {name} lists '{m.group(0)}', the person who died, among the arrested - only the accused are arrested"]
    return []


def opening_problems(d, art):
    """the voice opens with the news of the headline"""
    head = re.sub(rf"\S*(?:மாவட்ட|அருகே|அடுத்த)\S*|[{TA}]+(?:யில்|த்தில்|ரில்|னில்|லில்|டில்)" + E, " ", str(d.get("tamil_headline") or ""))
    h = _stems(head)
    first = " ".join(re.split(r"(?<=[.!?])\s+", str(d.get("reel_script") or "").strip())[:2])
    if len(h) >= 4 and len(first.split()) >= 4 and not (h & _stems(first)):
        return [f"{PREFIX} the voice opens with another news than the headline - sentence 1 tells the headline's news"]
    return []


_STRAY = re.compile(rf"([{TA}]*(?:க்|ச்|த்|ப்))\s+([{TA}]+)")


def broken_problems(d, article=""):
    """'தங்கக் நம்பெருமாள்', 'தேவாங்குகளைப் முயற்சி': the word between the two was dropped. An English word (பைக் மோதி, வெப் சீரிஸ்) is no such
    case: the same word stands before other letters in the full text too."""
    sp = d.get("slides_spec") if isinstance(d.get("slides_spec"), dict) else {}
    heads = [("tamil_headline", d.get("tamil_headline")), ("hl1", sp.get("hl1")), ("hl2", sp.get("hl2"))]
    whole = " ".join([str(article or ""), str(d.get("reel_script") or ""), str(d.get("caption") or ""), str(d.get("tamil_headline") or "")])
    for name, t in heads:
        for m in _STRAY.finditer(str(t or "")):
            w, first = m.group(1), m.group(2)[0]
            if len(w) <= 3 or w[-2] == first:
                continue
            text = whole if name != "tamil_headline" else " ".join([str(article or ""), str(d.get("reel_script") or ""), str(d.get("caption") or "")])
            after = {x[0] for x in re.findall(rf"{B}{re.escape(w)}\s+([{TA}])", text)}
            if after == {w[-2]}:
                return [f"{PREFIX} {name} is broken at '{m.group(0)}' (a word is missing between them) - write one complete phrase"]
    return []


def problems(d, article="", title=""):
    """the claims the article does not make (at most 4), [] when the article cannot be read"""
    if not isinstance(d, dict) or V._is_cut(d):
        return []
    article = str(article or "").replace("\u200b", "")      # the Hindu Tamil site puts invisible marks inside its words
    out = broken_problems(d, article)
    art = _NO_CLAIM.sub(" ", f"{title or ''}\n{article}")
    if len(article) < 120 or len(re.findall(rf"[{TA}]{{3,}}", art)) < 12:
        return out
    for name, text in V._screen_texts(d):
        t = _NO_CLAIM.sub(" ", str(text or ""))
        for rx, need, what in CLAIMS:
            if rx.search(t) and not need.search(art) and not any(what in x for x in out):
                out.append(f"{PREFIX} {name} tells {what}, the article does not - tell only what the article says")
    out += office_problems(d, art) + decision_problems(d, art, title) + victim_problems(d, art) + opening_problems(d, art)
    return list(dict.fromkeys(out))[:4]


# ---------------------------------------------------------------- the text that is really posted
def last(row, log=print, article=None):
    """the repairs and the checks on a story right before it is posted; returns the problems (the caller holds the story)"""
    d = {"tamil_headline": row.get("headline_ta") or "", "reel_script": row.get("reel_script") or "", "caption": row.get("caption") or "", "category": row.get("category") or ""}
    try:
        d["slides_spec"] = json.loads(row.get("slides_spec") or "{}")
    except Exception:
        d["slides_spec"] = {}
    a = article
    if a is None:
        a = {}
        if str(row.get("source") or "").startswith("http"):
            try:
                import allnews
                a = allnews.article_any(row["source"].strip()) or {}
            except Exception as e:
                log("source not readable for the last check:", str(e)[:80])
    before = json.dumps(d, ensure_ascii=False, sort_keys=True)
    put_right(d, dict(a, published=a.get("published") or row.get("published") or "", url=a.get("url") or row.get("source") or ""))
    if json.dumps(d, ensure_ascii=False, sort_keys=True) != before:
        row["headline_ta"], row["reel_script"], row["caption"] = d["tamil_headline"], d["reel_script"], d["caption"]
        if d["slides_spec"]:
            row["slides_spec"] = json.dumps(d["slides_spec"], ensure_ascii=False)
        log("last check: text put right (day word / doubled date / filler)")
    return problems(d, a.get("text") or "", a.get("title") or "") + elsewhere(row, d, a, log)


def elsewhere(row, d, a, log=print):
    """[why] when the ARTICLE itself is not our district's news. Owner 30 Dec: the writer put a place of ours into a news that had none ('எடப்பாடியில் ...' for
    a statement of Edappadi Palaniswami in Chennai, Salem RN-1111), so the check of our own text let it through. A power cut has its own checks."""
    try:
        if len(str(a.get("text") or "")) < 200 or V._is_cut(d):
            return []
        import os
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "poster"))
        import allnews
        import districtguard
        why = districtguard.article_problem(row.get("source"), a.get("title"), a.get("text"), tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",))))
        return [why] if why else []
    except Exception as e:
        log("district of the article not checked:", str(e)[:100])
        return []
