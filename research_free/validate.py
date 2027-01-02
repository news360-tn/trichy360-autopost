"""Checks on a free-model draft. Returns a list of problems (empty = passes). Used for the retry loop and as the first gate."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
OUTLETS = ["தினமலர்", "தினத்தந்தி", "தினமணி", "மாலைமலர்", "தினகரன்", "இந்து தமிழ்", "தி இந்து", "புதிய தலைமுறை", "நியூஸ்18", "நியூஸ் 18",
           "பாலிமர்", "சன் நியூஸ்", "நியூஸ்7", "நியூஸ் 7", "கலைஞர் செய்திகள்", "விகடன்", "ஒன்இந்தியா", "வே2நியூஸ்", "டாப் தமிழ்",
           "தமிழ் மணி", "டைம்ஸ் ஆஃப் இந்தியா", "dinamalar", "dinamani", "dinathanthi", "daily thanthi", "maalaimalar", "dinakaran",
           "the hindu", "hindu tamil", "times of india", "dt next", "indian express", "news18", "polimer", "sun news", "news7", "vikatan",
           "oneindia", "way2news", "puthiya thalaimurai", "kalaignar", "toptamilnews", "ஆதாரம்", "source:", "http", "www."]
PAGE = "Trichy 360"      # post_to value (the only page)
LAST = "மேலும் செய்திகளுக்கு திருச்சி த்ரீ சிக்ஸ்டி பக்கத்தை பின்தொடருங்கள்."
FOLLOW = "உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏"
KEYS = ["tamil_headline", "english_headline", "category", "location", "importance", "post_to", "slides_spec", "reel_script", "caption", "scenes"]


def _tags(t):
    return re.sub(r"<[^>]+>", "", t or "")


def _digits_in(text):
    t = text or ""
    # "2,600" counts as 2600 as well
    return set(re.findall(r"\d+", t)) | set(re.findall(r"\d+", re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", t)))


def _num(n):
    """owner 2 Nov: a number by its value - '02' is 2 ('📍 இடம் | 02 நவம்பர் 2026' held every story on 1-9 Nov), '000' is 0"""
    return n.lstrip("0") or "0"


_SCALE = {"ஆயிரம்": 1000, "ஆயிர": 1000, "லட்சம்": 100000, "லட்ச": 100000, "கோடி": 10000000}


def _scaled_digits(text):
    """'10 ஆயிரம்' / '2 லட்சம்' / '1.5 கோடி' in the article: the script may write 10000 / 200000 / 15000000"""
    out = set()
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(ஆயிர|லட்ச|கோடி)", text or ""):
        out.add(str(int(round(float(m.group(1)) * _SCALE[m.group(2)]))))
    return out


# owner 13 Dec (deep check): numbers the article writes in WORDS (நூறு, பத்தாயிரம், இருபது) or as a RANGE ('7 முதல் 9', '7-9ஆம் வகுப்பு')
# held correct news for good (Coimbatore RN-1162 '100', Trichy RN-456 '10000', Tirupur RN-767 '7, 8, 9' - autofix tries used up)
_TA_NUM_WORDS = {11: ("பதினொன்று", "பதினோரு"), 12: ("பன்னிரண்டு", "பன்னிரு"), 15: ("பதினைந்து",), 20: ("இருபது",), 25: ("இருபத்தைந்து",),
                 30: ("முப்பது",), 40: ("நாற்பது",), 50: ("ஐம்பது",), 60: ("அறுபது",), 70: ("எழுபது",), 80: ("எண்பது",), 90: ("தொண்ணூறு",),
                 100: ("நூறு", "நூற்று"), 200: ("இருநூறு",), 300: ("முந்நூறு", "முன்னூறு"), 400: ("நானூறு",), 500: ("ஐநூறு", "ஐந்நூறு"),
                 600: ("அறுநூறு",), 700: ("எழுநூறு",), 800: ("எண்ணூறு",), 900: ("தொள்ளாயிரம்",), 1000: ("ஆயிரம்",),
                 2000: ("இரண்டாயிரம்",), 5000: ("ஐயாயிரம்",), 10000: ("பத்தாயிரம்",)}


def article_number_extras(art):
    """the numbers an article gives in words or inside a range ('7 முதல் 9' = 7, 8, 9) - as digit strings"""
    t = art or ""
    out = {str(v) for v, words in _TA_NUM_WORDS.items() if any(w in t for w in words)}
    for m in re.finditer(r"(?<![\d.,])(\d{1,4})\s*(?:ஆம்|-ம்|ம்)?\s*(?:முதல்|-|–|—|to)\s*(\d{1,4})(?![\d.,])", t):
        a, b = int(m.group(1)), int(m.group(2))
        if a < b <= a + 31:
            out |= {str(v) for v in range(a, b + 1)}
    return out


def _calendar_digits():
    """today's / yesterday's / tomorrow's day, the month number and the year (IST): a story written today may name them"""
    import datetime as _dt
    now = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=5, minutes=30)))
    out = {str(now.month)} | {str((now + _dt.timedelta(days=k)).year) for k in (-60, 0, 60)}      # owner 29 Dec: in December the year of a January date too
    for k in (-2, -1, 0, 1, 2):
        out.add(str((now + _dt.timedelta(days=k)).day))
    return out


def _tamil_words(t):
    return [w for w in re.findall(r"[\u0B80-\u0BFF]+", t or "") if len(w) >= 4]


def _stem(w):
    return _old_print(w)[:4]      # Dinamalar writes ூ as ுா ('வேலுார்' = 'வேலூர்')


def _old_print(t):
    """the old print forms the papers still use: ூ as ுா ('வேலுார்' = 'வேலூர்'), ர் as ா் (Dinamani: 'குமாா் நகா்' = 'குமார் நகர்';
    owner 27 Nov - the Kumar Nagar power cut (Tirupur RN-259) was held as 'place word நகர் is not in the article')"""
    return (t or "").replace("\u0bc1\u0bbe", "\u0bc2").replace("\u0bbe\u0bcd", "\u0bb0\u0bcd")


def _initial(w):
    """the first letter of a word as papers abbreviate it: 'பரமத்தி' -> 'ப', 'திருச்செங்கோடு' -> 'தி'"""
    return w[:2] if len(w) > 1 and "\u0bbe" <= w[1] <= "\u0bcd" else w[:1]


# owner 23 Nov: common words of a location are not a place - "திருப்பூர் நகரம்", "பஸ் நிலையம்", "உழவர் சந்தை", "கோவை ரோடு" were held
# because the article writes "நகர்", "பேருந்து நிலையம்" etc. Only the real place word is checked against the article.
GENERIC_LOC = {"நகரம்", "நகர்", "நகரில்", "ரோடு", "சாலை", "நிலையம்", "உழவர்", "சந்தை", "பகுதி", "பகுதிகள்", "தெரு", "காலனி", "கிராமம்",
               "ஊராட்சி", "நகராட்சி", "மாநகராட்சி", "பேரூராட்சி", "பஸ்", "பேருந்து", "அருகே", "அருகில்", "மாவட்டம்", "வட்டம்", "தாலுகா"}


def _initials(article):
    """{('ப', stem of 'வேலுார்')} for every 'ப.வேலுார்' in the article (owner 2 Nov, RN-284: 'பரமத்தி வேலூர்' was 'not in the article')"""
    return {(m.group(1), _stem(m.group(2))) for m in re.finditer(r"(?<![\u0B80-\u0BFF])([\u0B85-\u0BB9][\u0BBE-\u0BCD]?)\.\s*([\u0B80-\u0BFF]{3,})", article or "")}


NO_PLACE = re.compile(r"விவரம்|தெரியவில்லை|இல்லை|குறிப்பிடப்பட|unknown", re.I)
NOT_A_PLACE = {"மாவட்டம்", "மாவட்டத்தில்", "மாவட்ட", "அருகே", "அருகில்", "பகுதி", "பகுதியில்", "பகுதிகள்", "மற்றும்"}


def place_words(loc):
    """the town / village / area words of slides_spec.loc ('பள்ளிப்பாளையம், குமாரபாளையம்' -> both; 'நாமக்கல் மாவட்டம்' -> district only)"""
    return [w for w in re.findall(r"[\u0B80-\u0BFF]+", loc or "") if len(w) >= 3 and w not in NOT_A_PLACE]


def district_only(loc):
    return bool(re.search(r"மாவட்ட", loc or "")) and len(place_words(loc)) <= 1 and "," not in (loc or "")


def names_place(text, loc):
    t = _old_print(text)
    return any(_stem(w) in t for w in place_words(loc))


def place_problems(d):
    """owner 2 Nov: people share news of THEIR area - the place is on the first screen. loc = the town / village / area (never only the
    district, never 'not known'); hl1 / hl2 (the headline the reel opens with) name that place"""
    sp = d.get("slides_spec") or {}
    loc = sp.get("loc", "") if isinstance(sp, dict) else ""
    if not loc.strip() or NO_PLACE.search(loc):
        return []      # reported by grounding_problems
    if district_only(loc):
        return [f"slides_spec.loc '{loc}' is only the district: write the town / village / area the article names (people share news of their own area)"]
    if not names_place(sp.get("hl1", "") + " " + sp.get("hl2", ""), loc):
        return [f"hl1 (the first headline on screen) must name the place '{loc.split(',')[0].strip()}', e.g. '{loc.split(',')[0].strip()}: ...' or "
                f"'{loc.split(',')[0].strip()}-இல் ...' - viewers share news of their own area"]
    return hook_problems(d, loc)


TEASER = re.compile(r"\?|தெரியுமா|என்ன நடந்தது|அதிர்ச்சி சம்பவம்|பரபரப்பு சம்பவம்|பரபரப்பான சம்பவம்|ஒரு சம்பவம்|முழு விவரம்|பார்ப்போம்|காணலாம்")


HOOK_MAX_WORDS = 16      # owner 21 Dec: about 5 seconds of speech (a news reel is read at +15%)
POWER_WORDS = re.compile(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்த")
SLOW_OPEN = re.compile(r"\s*(?:வணக்கம்|இன்றைய\s+செய்தி|முக்கிய(?:ச்)?\s+செய்தி|செய்தி(?:கள்)?\s*[:,]|கேளுங்கள்|பார்க்கலாம்|நண்பர்களே)")


def first_sentence(rs):
    """sentence 1 of the reel_script ('ப.வேலூரில்' / 'டி.என்.பாளையம்' keep their dots: a sentence ends at . ! ? followed by a space)"""
    return re.split(r"(?<=[.!?])\s+", (rs or "").strip())[0]


def hook_problems(d, loc):
    """owner 13 Nov (insights: half the viewers leave within ~7 s, a quarter within 4.6 s): the SPOKEN sentence 1 is heard in the first
    3 seconds - it names the town / area and states the news itself (what happened, the number), never a question or a teaser"""
    s1 = first_sentence(d.get("reel_script") or "")
    if not s1:
        return []
    p = []
    town = loc.split(",")[0].strip()
    if not names_place(s1, loc):
        p.append(f"reel_script sentence 1 (heard in the first 3 seconds) must name the place '{town}' and the news itself, e.g. "
                 f"'{town}-இல் ... 3 பேர் கைது.' - viewers decide in 3 seconds whether the news is about their area")
    t = TEASER.search(s1)
    if t:
        p.append(f"reel_script sentence 1 is a teaser ('{t.group(0)}'): state the news itself in the first 3 seconds - what happened, where, "
                 "the number or result - never a question or 'shocking incident'")
    if not POWER_WORDS.search(s1):      # owner 21 Dec: a power cut's sentence 1 is built by research_free/cutshare.py (place, count, day, time)
        if SLOW_OPEN.match(s1):
            p.append("reel_script sentence 1 opens with a slow intro ('" + s1.split()[0] + "'): the first 3-5 seconds must already tell who / what / where / when - start with the place and the main fact")
        elif len(s1.split()) > HOOK_MAX_WORDS:
            p.append(f"reel_script sentence 1 has {len(s1.split())} words (more than {HOOK_MAX_WORDS}): the hook is heard in the first 3-5 seconds - state the main fact (who, what, where, when) in "
                     "one short sentence and move the other details to sentence 2")
    return p


def grounding_problems(d, article):
    """a draft built from the article re-uses the article's words. Invented places/garbled words do not appear in it."""
    art_words = _tamil_words(article)
    try:      # owner 2 Nov (review): 'கு.பாளையம்' / 'ஸ்ரீரங்கம்' in the article = 'குமாரபாளையம்' / 'ஸ்ரீரங்கம்' in the draft
        import names
        art_words = art_words + _tamil_words(names.full_places(article))
    except Exception:
        pass
    stems = {_stem(w) for w in art_words}
    out = []
    # 1) the place named in the headline / location must be in the article
    for fld in ("tamil_headline",):
        for w in _tamil_words(d.get(fld, ""))[:3]:
            if re.search(r"(ூர்|புரம்|பாளையம்|பட்டி|பேட்டை|கோடு|மலை|நகர்|பாளை|ம்பட்டி)", w) and _stem(w) not in stems and w not in GENERIC_LOC:
                out.append(f"not grounded: place word '{w}' is not in the article")
    loc = (d.get("slides_spec") or {}).get("loc", "")
    if NO_PLACE.search(loc):      # owner 2 Nov (RN-289: loc 'விவரம் இல்லை') - a location never says that it is not known
        out.append(f"not grounded: location '{loc}' is not a place: write the town or village the article names (never 'விவரம் இல்லை' / unknown)")
        loc = ""
    loc_words = re.findall(r"[\u0B80-\u0BFF]+", loc)
    inits = _initials(article)
    for i, w in enumerate(loc_words):
        if len(w) < 4 or (i + 1 < len(loc_words) and (_initial(w), _stem(loc_words[i + 1])) in inits):
            continue      # 'பரமத்தி வேலூர்' when the article writes 'ப.வேலுார்'
        if _stem(w) not in stems and w not in GENERIC_LOC and w not in ("மாவட்டம்", "திருச்சி", "திருச்சிராப்பள்ளி"):
            out.append(f"not grounded: location '{w}' is not in the article")
    # 2) most words of the reel script and slides must come from the article
    body = LAST
    rs = (d.get("reel_script") or "").replace(body, "")
    sl = " ".join(l for s_ in (d.get("slides_spec") or {}).get("slides", []) for l in s_.get("lines", []))
    words = _tamil_words(rs + " " + _tags(sl))
    if words:
        miss = [w for w in words if _stem(w) not in stems]
        ratio = 1 - len(miss) / len(words)
        if ratio < 0.5:
            out.append(f"not grounded: only {int(ratio*100)}% of the words come from the article (e.g. {', '.join(miss[:5])}); use the article's own words and facts")
    return out


DANGLING = re.compile(r"(க்|ச்|த்|ப்)$")      # a Tamil word ending in a doubling consonant always runs into the next word


def _cut(text, n):
    """shorten to at most n characters at a word boundary (keeps the words that fit; the facts stay whole)"""
    t = (text or "").strip()
    if len(t) <= n:
        return t
    c = t[:n]
    c = (c[:c.rfind(" ")] if " " in c else c).rstrip(" ,;:-")
    while " " in c and DANGLING.search(c):      # 29 Oct RN-34 'சிறந்த 3 இறுதிப்': never end on a word that joins the next one
        c = c[:c.rfind(" ")].rstrip(" ,;:-")
    return c


# owner 14 Dec (Salem RN-763: the cut dropped "வேண்டாம்" and a river warning became advice): a screen line is shortened ONLY when no negation
# word and no <b> mark is lost; otherwise the long line stays and validate() sends it back to the writer (like hl1)
try:
    from tamilcheck import NEG as _NEG
except Exception:
    _NEG = ("அற்ற", "இல்லை", "இல்லாத", "மாட்டா", "கூடாது", "வேண்டாம்", "அல்ல", "இன்றி")


def _safe_cut(text, n):
    t = (text or "").strip()
    c = _cut(t, n)
    if c == t:
        return t
    if any(w in t and w not in c for w in _NEG) or c.count("<b>") != c.count("</b>"):
        return t
    return c


# owner 14 Dec (Erode RN-653/660/701/730/755, Salem RN-752: "சேர்க்கப்பட்டார் சேர்க்கப்பட்டார்.", "போலீசார் உள்ளனர் பணியில் உள்ளனர்"): a word said twice
_LEGIT_TWICE = ("மெல்ல", "மெதுவாக", "மீண்டும்", "அடிக்கடி", "பல", "சிறிது", "நாளுக்கு")
_VERB_END = r"(?:னர்|ார்|ான்|ாள்|ன்றன|ின்றன|ட்டது|ட்டன|ள்ளது|ள்ளன|ள்ளனர்|ள்ளார்|ப்பட்டார்|ப்பட்டனர்|ப்பட்டது)"
_ABA = re.compile(r"(?<![஀-௿])(\S{4,}" + _VERB_END + r")\s+([஀-௿]+)\s+\1(?=[.,!?]|\s|$)")
_AA = re.compile(r"(?<![஀-௿])([஀-௿]{4,})\s+\1(?=[.,!?]|\s|$)")


def collapse_repeats(t):
    t = str(t or "")
    t = _ABA.sub(lambda m: f"{m.group(2)} {m.group(1)}", t)      # 'உள்ளனர் பணியில் உள்ளனர்' -> 'பணியில் உள்ளனர்'
    return _AA.sub(lambda m: m.group(0) if m.group(1) in _LEGIT_TWICE else m.group(1), t)


def repeat_problems(texts):
    out = []
    for name, t in texts:
        for rx in (_ABA, _AA):
            m = rx.search(str(t or ""))
            if m and m.group(1) not in _LEGIT_TWICE:
                out.append(f"{name} says a word twice ('{m.group(0)[:50]}') - say it once")
                break
    return out


def _screen_texts(d):
    sp = d.get("slides_spec") if isinstance(d.get("slides_spec"), dict) else {}
    out = [("tamil_headline", d.get("tamil_headline")), ("reel_script", d.get("reel_script")), ("caption", str(d.get("caption") or "").split("#")[0]),
           ("hl1", sp.get("hl1")), ("hl2", sp.get("hl2"))]
    for i, s in enumerate(sp.get("slides") or [], 1):
        if isinstance(s, dict):
            out.append((f"slide {i} title", s.get("title")))
            out += [(f"slide {i} line {j}", l) for j, l in enumerate(s.get("lines") or [], 1)]
    return out


def _map_texts(d, fn):
    """apply fn to every text of a draft (headline, voice, caption, hl1, hl2, slide titles and lines)"""
    for k in ("tamil_headline", "reel_script", "caption"):
        if isinstance(d.get(k), str):
            d[k] = fn(d[k])
    sp = d.get("slides_spec")
    if isinstance(sp, dict):
        for k in ("hl1", "hl2"):
            if isinstance(sp.get(k), str):
                sp[k] = fn(sp[k])
        for x in sp.get("slides") or []:
            if isinstance(x, dict):
                x["title"] = fn(str(x.get("title") or ""))
                x["lines"] = [fn(str(l)) for l in (x.get("lines") or [])]


# owner 14 Dec (audit, 35+ cases): the writer copied the article's இன்று / நேற்று / நாளை; a reel is watched days later. Day words are written
# as explicit dates counted from the article's PUBLISHED day (a power cut keeps its own owner format).
_MON_ALL = "ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்"
_MON_TA = _MON_ALL.split("|")
_DW = re.compile(r"(?<![஀-௿])(?<!பிறந்த\s)(?<!நினைவு\s)(?<!பிறந்தநாள்\s)(நேற்று\s+முன்தினம்|நாளை\s+மறுநாள்|நேற்றிரவு|இன்றிரவு|நேற்று|இன்று|நாளை)(?![஀-௿])")
_DW_K = {"நேற்று முன்தினம்": -2, "நாளை மறுநாள்": 2, "நேற்றிரவு": -1, "இன்றிரவு": 0, "நேற்று": -1, "இன்று": 0, "நாளை": 1}
_DATE_NEAR = re.compile(r"(?:" + _MON_ALL + r"|ஜன\.|பிப்\.|ஏப்\.|ஆக\.|செப்\.|அக்\.|நவ\.|டிச\.)[\s,.]*\d{1,2}|\d{1,2}\s*(?:ஆம்|ம்)?\s*தேதி|\d{1,2}[./-]\d{1,2}[./-]\d{2,4}")


def _pub(published):
    if not published:
        return None
    try:
        import freshness
        return freshness.pub_date(published)
    except Exception:
        return None


def _dw_dated(t, m):
    return bool(_DATE_NEAR.search(t[m.end():m.end() + 24]) or _DATE_NEAR.search(t[max(0, m.start() - 16):m.start()]))


def relative_day_problems(d, article="", published=None):
    out, cut = [], _is_cut(d)
    pub = _pub(published)
    art_nalai = bool(re.search(r"(?<![஀-௿])நாளை(?![஀-௿ய])", str(article or "")))
    for name, t in _screen_texts(d):
        t = str(t or "")
        for m in _DW.finditer(t):
            word = re.sub(r"\s+", " ", m.group(1))
            if not _dw_dated(t, m):
                if not cut:
                    out.append(f"{name} has the day word '{word}' with no date - write the day as an explicit date (e.g. 'டிசம்பர் 15'), counted from the article's PUBLISHED day")
                continue
            if pub and art_nalai and word == "நாளை":      # the article says நாளை: its date is published + 1
                m2 = re.match(r"[\s,(]*(" + _MON_ALL + r")\s*(\d{1,2})", t[m.end():m.end() + 24])
                if m2:
                    want = pub + __import__("datetime").timedelta(days=1)
                    if (m2.group(1), int(m2.group(2))) != (_MON_TA[want.month - 1], want.day):
                        out.append(f"{name}: the article's நாளை is {_MON_TA[want.month - 1]} {want.day} (published day + 1), not {m2.group(1)} {m2.group(2)}")
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x); uniq.append(x)
    return uniq[:4]


def repair_day_words(d, published):
    """a bare day word of a normal news becomes its date, counted from the article's published day (voice: 'டிசம்பர் 15ஆம் தேதி', screen / caption: 'டிசம்பர் 15')"""
    pub = _pub(published)
    if not pub or _is_cut(d):
        return
    import datetime as _dt

    def make(voice):
        def f(t):
            def rep(m):
                if _dw_dated(t, m):
                    return m.group(0)
                w = re.sub(r"\s+", " ", m.group(1))
                x = pub + _dt.timedelta(days=_DW_K[w])
                s = f"{_MON_TA[x.month - 1]} {x.day}" + ("ஆம் தேதி" if voice else "")
                return s + (" இரவு" if w in ("நேற்றிரவு", "இன்றிரவு") else "")
            return _DW.sub(rep, t)
        return f
    for k in ("tamil_headline", "caption"):
        if isinstance(d.get(k), str):
            d[k] = make(False)(d[k])
    if isinstance(d.get("reel_script"), str):
        d["reel_script"] = make(True)(d["reel_script"])
    sp = d.get("slides_spec")
    if isinstance(sp, dict):
        for k in ("hl1", "hl2"):
            if isinstance(sp.get(k), str):
                sp[k] = make(False)(sp[k])
        for x in sp.get("slides") or []:
            if isinstance(x, dict):
                x["title"] = make(False)(str(x.get("title") or ""))
                x["lines"] = [make(False)(str(l)) for l in (x.get("lines") or [])]


# owner 14 Dec (news_hold audit: 29 of 56 Trichy reels flagged, posted): a month / count the script names must be in the article
_ART_MON = {"jan": 0, "feb": 1, "mar": 2, "apr": 3, "may": 4, "jun": 5, "jul": 6, "aug": 7, "sep": 8, "oct": 9, "nov": 10, "dec": 11}
_COUNT_W = {"இரண்டு": "2", "மூன்று": "3", "நான்கு": "4", "ஐந்து": "5", "ஆறு": "6", "ஏழு": "7", "எட்டு": "8", "ஒன்பது": "9", "பத்து": "10"}


def article_fact_problems(d, article, published=None):
    art = str(article or "")
    if not art:
        return []
    import datetime as _dt
    IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
    ok = set()
    for i, m in enumerate(_MON_TA):
        if m in art or re.search(r"(?<![A-Za-z])" + [k for k, v in _ART_MON.items() if v == i][0] + r"[a-z]*\.?\s*\d", art, re.I):
            ok.add(i)
    for m in re.finditer(r"\d{1,2}[./-](\d{1,2})[./-]\d{2,4}", art):
        ok.add(int(m.group(1)) - 1)
    for m in re.finditer(r"(?<![஀-௿])(ஜன|பிப்|ஏப்|ஆக|செப்|அக்|நவ|டிச)\.", art):
        ok.add({"ஜன": 0, "பிப்": 1, "ஏப்": 3, "ஆக": 7, "செப்": 8, "அக்": 9, "நவ": 10, "டிச": 11}[m.group(1)])
    pub = _pub(published)
    now = _dt.datetime.now(IST).date()
    for base in (pub, now):      # a day word turned into a date may land in the next / previous month
        if base:
            for k in range(-3, 4):
                ok.add((base + _dt.timedelta(days=k)).month - 1)
    out = []
    text = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script")) + " " + str(d.get("caption") or "").split("#")[0]
    for i, m in enumerate(_MON_TA):
        pat = (m + r"\s*\d") if m == "மே" else m
        if i not in ok and re.search(r"(?<![஀-௿])" + pat, text):
            out.append(f"month '{m}' is not in the article (and is not the article's day +-3) - write only dates the article gives")
    for w, n in _COUNT_W.items():
        if re.search(r"(?<![஀-௿])" + w + r"\s+பே(?:ர்|ரை|ரிடம்|ருக்கு)", text) and w not in art and not re.search(r"(?<![\d,.])" + n + r"(?![\d,.])", art):
            out.append(f"count '{w} பேர்' is not in the article")
    return out[:4]


_KOVAI = ("கோவை", "கோயம்புத்தூர்"[:4])      # the first 4 letters, as the place check below compares them ("கோயம்" has 5 and never matched)


def _lead_not_in_article(d, article, rank):
    """owner 14 Dec (Salem RN-687 'சென்னையில்...', Erode RN-696): a known place that opens the headline / voice sentence 1 must be in the article"""
    if not rank or not article or _is_cut(d):
        return []
    art = _old_print(article)
    try:      # owner 29 Dec (Namakkal RN-1565 held for good): the paper prints 'ப.வேலுார்', the writer gives the full name 'பரமத்தி வேலூர்' - the same place
        import names
        for pat, full in names.PLACES:
            if re.search(pat, art) or re.search(pat, str(article)):
                art += " " + full
    except Exception:
        pass
    if "கோவை" in art or "கோயம்" in art:      # the city's two names
        art += " கோவை கோயம்புத்தூர்"
    out = []
    own = _old_print(_district())[:4]
    for field, text in (("tamil_headline", d.get("tamil_headline")), ("reel_script", _first_sentence(d.get("reel_script")))):
        w = _lead_word(text)
        r = _lead_rank(w, rank) if w else None
        if not r:
            continue
        st = _old_print(r[0])[:4]
        if st == own or st in _KOVAI and own in _KOVAI:
            continue
        if st not in art and _old_print(w)[:4] not in art:
            out.append(f"event place wrong (இடம் தவறு) in {field}: '{w}' opens it but the article never names it - open with the place the event HAPPENED, from the article body")
    return out


def _brackets_ok(c):
    """owner 14 Dec: a shortened headline never keeps half a bracket ('நாளை 15) மின்தடை') - an unmatched ( or ) is dropped"""
    if c.count("(") == c.count(")") and not re.search(r"\)[^(]*$", c.split("(")[0]):
        return c
    return re.sub(r"\s+", " ", re.sub(r"[()]", " ", c)).strip()


# owner 23 Dec: 'காதை அறுத்து நகை, பணம்' - a list of things with no verb
_LOOT = r"(?:தங்க\s*)?(?:நகைகள்|நகை|பணம்|செல்போன்|பொருட்கள்|வெள்ளி)"
BARE_LOOT = re.compile(_LOOT + r"\s*(?:,|மற்றும்)\s*" + _LOOT + r"\s*[.!]?$")
BARE_PREFIX = "hl2 ends in a bare list with no verb"
# the words without which a headline makes no sense: never dropped to make it fit
_ACTION = re.compile(r"^(?:விழுந்து|மோதி|அறுத்து|கவிழ்ந்து|மூழ்கி|தாக்கி|வெட்டி|குத்தி|உடைத்து|பறித்து|திருடி|ஏமாற்றி|கடத்தி|எரித்து|சிக்கி|பாய்ந்து|கடித்து)$")


# owner 29 Dec (Ranipet reel: 'திருத்தணியில் ஆட்டோ ஓட்டுநர் மீது தாக்குதல்' was shortened to 'ஆட்டோ மீது தாக்குதல்' - the driver was attacked, not the
# auto): a word before one of these is what the news is about
_GOVERNS = re.compile(r"^(?:மீது|மேல்|மீதான|எதிராக|எதிரான|குறித்து|பற்றி|உடன்|சார்பில்|மூலம்|மற்றும்|பெயரில்|உட்பட|உள்பட)$")
# the person the news is about: goes last, and together with the next word ("தொழிலதிபர் வீட்டில்")
_PERSON = re.compile(r"^(?:ஓட்டுந|ஓட்டுன|டிரைவ|கண்டக்ட|நடத்துந|மனைவி|கணவ|மாணவ|உரிமையாள|பெண்|வாலிப|இளைஞ|மூதாட்டி|முதியவ|சிறுவ|சிறுமி|குழந்தை|விவசாயி|"
                     r"தொழிலாள|தொழிலதிப|ஊழிய|ஆசிரிய|போலீஸ|காவல|அதிகாரி|டாக்ட|மருத்துவர்|நர்ஸ|செவிலிய|வியாபாரி|பக்த|பயணி|அமைச்ச|தலைவ|தந்தை|தாய்|மகன்|மகள்)")
# only describe: a headline says the same without them
_PLAIN = re.compile(r"^(?:பெரும்|மாபெரும்|பயங்கர|பரபரப்பு|அதிரடி|திடீர்)$")
WHOLE = {"hl1": 64, "hl2": 44}      # letters the reel shows whole, as on the power-cut covers: it wraps the line and fits the letters (reel/newsdesign.py)


def fit_headline(text, n, whole):
    """owner 29 Dec: a too-long opening headline (hl1 / hl2) without a change of meaning: words that only describe are left out; when that is
    not enough the whole line stays, on two or three lines (every other word may be who did it, to whom, or where). Only a line longer than
    `whole` letters is still cut to `n` (finish_phrase, which keeps the person)"""
    t = re.sub(r"\s+", " ", (text or "").strip())
    if len(t) <= n:
        return t
    w = t.split(" ")
    c = " ".join(x for i, x in enumerate(w) if i in (0, len(w) - 1) or not _PLAIN.search(x)
                 and not (i == 1 and x == "மாவட்டம்" and re.search(r"(?:ில்|அருகே)$", w[2])))      # 'திருப்பூர் மாவட்டம் காங்கயத்தில்'
    if len(c) <= n:
        return c
    return t if len(t) <= whole else finish_phrase(t, n)


def finish_phrase(text, n=40):
    """owner 20 Nov: shorten a too-long opening headline WITHOUT leaving it half-said ('...வீட்டில் பெரும்').
    Keeps the place (first word) and the action at the end (the last 2 words, else the last word: கொள்ளை / கைது செய்யப்பட்டனர் /
    மின் தடை) and drops describing words in between - never a number or the 2 words after it ('3 பேர் கைது', '90% இருதய அடைப்பு').
    Only if that cannot fit: the part before a colon, then the old word-boundary cut."""
    t = re.sub(r"\s+", " ", (text or "").strip())
    if len(t) <= n:
        return t
    w = re.findall(r"\([^()]*\)|\S+", t)      # owner 14 Dec (Coimbatore RN-1208): a bracket group is one word - never "நாளை 15) மின்தடை"
    for k, who in ((2, 9), (1, 9), (2, 1), (1, 1), (2, 0), (1, 0)):      # owner 29 Dec: no person is lost, else not the last one (who it happened to)
        if len(w) < k + 2:
            continue
        head, tail = w[:-k], w[-k:]
        keep = {i for i, x in enumerate(head) if _ACTION.search(x)}
        for i, x in enumerate(head):
            if re.search(r"\d", x):
                keep.update({i, i + 1, i + 2})      # the number and its 2 words ("90% இருதய அடைப்பு", "25 வீடுகள் சேதம்")
            if _GOVERNS.search(w[i + 1]):      # owner 29 Dec: whom / what it is about stays ("ஆட்டோ ஓட்டுநர் மீது" was cut to "ஆட்டோ மீது")
                keep.update({i, i + 1})
        for i in [i for i, x in enumerate(head) if _PERSON.search(x)][-who:] if who else []:
            keep.update({i, i + 1} if who > 1 else {i})
        i = len(head) - 1
        while i >= 1 and len(" ".join(head + tail)) > n:
            if i not in keep:
                head.pop(i)
            i -= 1
        c = (" ".join(head).rstrip(" ,;:-–") + " " + " ".join(tail)).strip()
        if len(c) <= n and len(head) >= 1:
            return _brackets_ok(c)
    i = t.find(":")
    if 0 < i:
        c = t[:t.rfind(",", i, n + 1)] if "," in t[i:n + 1] else ""
        c = c.strip(" ,:-–")
        if 12 <= len(c) <= n and not DANGLING.search(c):
            return _brackets_ok(c)
    return _brackets_ok(_cut(t, n))


# owner 13 Dec (english_in_voice): English words the writer leaves in the voice script are written in Tamil letters here; any English
# word still left sends the script back to the writer (validate)
EN_TA = {"caption": "விவரப்பகுதி", "captions": "விவரப்பகுதி", "description": "விவரப்பகுதி", "bio": "பயோ", "link": "லிங்க்",
         "police": "போலீஸ்", "bus": "பஸ்", "school": "பள்ளி", "college": "கல்லூரி", "hospital": "மருத்துவமனை", "online": "ஆன்லைன்",
         "offline": "ஆஃப்லைன்", "website": "இணையதளம்", "app": "செயலி", "phone": "போன்", "mobile": "மொபைல்", "whatsapp": "வாட்ஸ்அப்",
         "instagram": "இன்ஸ்டாகிராம்", "facebook": "ஃபேஸ்புக்", "youtube": "யூடியூப்", "video": "வீடியோ", "lorry": "லாரி", "car": "கார்",
         "bike": "பைக்", "auto": "ஆட்டோ", "train": "ரயில்", "ration": "ரேஷன்", "card": "கார்டு", "camp": "முகாம்", "exam": "தேர்வு",
         "result": "முடிவு", "results": "முடிவுகள்", "ward": "வார்டு", "office": "அலுவலகம்", "bank": "வங்கி", "gold": "தங்கம்",
         "silver": "வெள்ளி", "petrol": "பெட்ரோல்", "diesel": "டீசல்", "cylinder": "சிலிண்டர்", "ticket": "டிக்கெட்", "booking": "முன்பதிவு",
         "station": "நிலையம்", "flyover": "மேம்பாலம்", "bridge": "பாலம்", "road": "சாலை", "smart": "ஸ்மார்ட்", "city": "சிட்டி",
         "news": "செய்தி", "update": "அப்டேட்", "alert": "எச்சரிக்கை", "rain": "மழை", "power": "மின்", "cut": "தடை", "ok": "சரி"}


def tamil_english(text):
    """English words in a voice script -> Tamil letters: known words from EN_TA, short capital abbreviations letter by letter
    (ATM -> ஏ டி எம்); anything else is left as it is (validate then sends the script back)"""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "reel"))
        import tamilnum
        letters = tamilnum._letters
    except Exception:
        letters = None

    def one(m):
        w = m.group(0)
        if w.lower() in EN_TA:
            return EN_TA[w.lower()]
        if letters and w.isupper() and len(w) <= 5:
            return letters(w)
        return w
    return re.sub(r"(?<![A-Za-z])[A-Za-z]{2,}(?![A-Za-z])", one, text or "")


def autofix(d, published=None):
    """Small mechanical repairs of a draft, done BEFORE the checks, so a fine story is not thrown away for a length or a label.
    It never adds or changes a fact: it only shortens lines at a word boundary, fixes the version number and the page label."""
    if not isinstance(d, dict):
        return d
    if isinstance(d.get("reel_script"), str) and re.search(r"[A-Za-z]{2,}", d["reel_script"]):
        d["reel_script"] = re.sub(r"\s*[(\[]\s*[A-Za-z][A-Za-z0-9 .,'&/-]*[)\]]", "", d["reel_script"])      # owner 17 Dec: '(Balambalpuram)' spelling help out
        d["reel_script"] = tamil_english(d["reel_script"])      # owner 13 Dec: english_in_voice - fixed here when the word is known
    try:      # owner 13 Dec: party names in one undotted form (திமுக, அதிமுக, தவெக, பாஜக ...); பா.ஜ. -> பாஜக; மா.கம்யூ. -> full name
        import names
        for k in ("tamil_headline", "caption", "reel_script"):
            if isinstance(d.get(k), str):
                d[k] = names.parties(d[k])
        sp0 = d.get("slides_spec")
        if isinstance(sp0, dict):
            for k in ("hl1", "hl2", "cat"):
                if isinstance(sp0.get(k), str):
                    sp0[k] = names.parties(sp0[k], short=True)
            for x in sp0.get("slides") or []:
                if isinstance(x, dict):
                    x["title"] = names.parties(str(x.get("title") or ""), short=True)
                    x["lines"] = [names.parties(str(l), short=True) for l in (x.get("lines") or [])]
    except Exception:
        pass
    _map_texts(d, collapse_repeats)      # owner 14 Dec: a word said twice is said once
    try:
        repair_day_words(d, published)      # owner 14 Dec: day words as dates from the article's published day
    except Exception:
        pass
    sp = d.get("slides_spec")
    if isinstance(sp, dict):
        sp["v"] = 3
        sp["hl1"] = re.sub(r"\s+", " ", str(sp.get("hl1") or "").strip())      # owner 20 Nov: never cut here - a long hl1 goes back to the writer
        loc_ = str(sp.get("loc") or "")
        town = loc_.split(",")[0].strip()
        if town and place_words(town) and not NO_PLACE.search(loc_) and not district_only(loc_) \
                and ":" not in sp["hl1"] and not names_place(sp["hl1"] + " " + str(sp.get("hl2") or ""), loc_) and len(town) + 2 + len(sp["hl1"]) <= 40:
            sp["hl1"] = f"{town}: {sp['hl1']}"      # owner 2 Nov: the place is in the first headline on screen
        sp["hl2"] = _safe_cut(sp.get("hl2", ""), 28) if _is_cut(d) else str(sp.get("hl2") or "").strip()      # owner 23 Dec: never cut here - the cut dropped the verb
        sl = sp.get("slides") or []
        sl = sl[:4]
        for x in sl:
            tt = x.get("title", "")
            if len(_tags(tt)) > 18:
                x["title"] = _safe_cut(tt, 18)
            ln = x.get("lines") or []
            x["lines"] = [_safe_cut(l, 60) if len(_tags(l)) > 60 else l for l in ln[:3]]
        sp["slides"] = sl
    d["post_to"] = PAGE      # single page: always Trichy 360 (no collab)
    sc = d.get("scenes")
    if isinstance(sc, str) and sc.strip():
        d["scenes"] = [sc.strip()]
    elif isinstance(sc, list):
        d["scenes"] = [x for x in sc if isinstance(x, str) and x.strip()][:2]      # Trichy: exactly ONE image prompt per story
    return d


META = ["கட்டுரை", "தகவல் இல்லை", "விவரம் இல்லை", "தெரியவந்ததும் பகிரப்படும்", "தொடர்புடையது அல்ல", "செய்தியில் இல்லை",
        "குறிப்பிடப்படவில்லை", "the article", "this article", "not mentioned in", "no information"]


def _reach():
    """owner 29 Oct views plan: poster/config.json "reach" switches ({} = the old behaviour)"""
    try:
        from pathlib import Path
        return json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("reach") or {}
    except Exception:
        return {}


def _views_test():
    """owner 26 Nov: poster/config.json "views_test" (Trichy) - short reels while it is enabled"""
    try:
        from pathlib import Path
        return bool((json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8"))
                     .get("views_test") or {}).get("enabled"))
    except Exception:
        return False


def _power_cut():
    """owner 30 Oct: poster/config.json "power_cut" limits ({} = a power cut has the normal limits)"""
    try:
        from pathlib import Path
        return json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("power_cut") or {}
    except Exception:
        return {}


def caption_problems(cap, reach=None):
    """the caption carries the FULL story (viewers ask for 'full details') and one English search line"""
    reach = _reach() if reach is None else reach
    p = []
    lines = [l.strip() for l in str(cap or "").split("\n")]
    if reach.get("caption_full_details"):
        if not any("முழு விவரம்" in l for l in lines):
            p.append('caption has no "📰 முழு விவரம்:" block - put the whole story (every fact) in the caption')
        else:
            i = next(k for k, l in enumerate(lines) if "முழு விவரம்" in l)
            body = [l for l in lines[i + 1:] if len(l.split()) >= 4 and not l.startswith("#")]
            if len(body) < 3:
                p.append("caption full details are too short - at least 3-4 sentences with every fact of the article")
    return p      # the English search line is ADDED at posting when missing (poster/post.py final_caption) - no rewrite needed


def _stems4(t):
    return {w[:4] for w in re.findall(r"[\u0B80-\u0BFF]{4,}", _old_print(t))}


GENERIC4 = {"நாமக்", "மாவட", "திரு", "ராசி", "இராச", "செய்", "தெரி", "இந்த", "அந்த", "பகுத", "மேலு", "நடைப", "வருக", "உள்ள", "என்ற",
            "அதிக", "போலீ", "தமிழ", "அரசு", "மக்க", "இதனா", "அருக", "நகரா", "ஊராட"}


AGE_IN = re.compile(r"\(\s*(?:வயது\s*)?(\d{1,2})(?:\s*வயது)?\s*\)|(?<=[\u0B80-\u0BFF],\s)(\d{1,2})(?=,)|(\d{1,2})\s*வயத?|வயது\s*(\d{1,2})")


_DATE_MONTHS = ("ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்")
_NUM_DATE = re.compile(r"(?<![\d./-])(\d{1,2})([./-])(\d{1,2})\2((?:20)?\d{2})(?![\d/-])")


def _dates_told(sent, cap):
    """owner 27 Dec: '24-12-2026' of the article is told by 'டிசம்பர் 24' in the caption - its '12' was a 'missing fact' that no rewrite could
    ever mend (most of the paid power-cut rewrites). A numeric date whose day AND month the caption names is taken out; any other stays"""
    def one(m):
        day, mon = int(m.group(1)), int(m.group(3))
        if not (1 <= day <= 31 and 1 <= mon <= 12):
            return m.group(0)
        name = _DATE_MONTHS[mon - 1]
        told = (re.search(rf"{name}\s*0?{day}(?!\d)|(?<!\d)0?{day}(?:-?ஆம்|-?ம்)?(?:\s*தேதி)?\s*{name}", cap)
                or re.search(rf"(?<!\d)0?{day}[./-]0?{mon}(?!\d)", cap))
        return " " if told else m.group(0)
    return _NUM_DATE.sub(one, sent)


def caption_missing_facts(cap, article, story):
    """owner 29 Oct: the caption must hold ALL the information of the news. Every number and place in the article sentences that are
    about THIS story (they share 2+ words with the headline / script - other headlines on the same web page are ignored) must be in the caption."""
    if not article or not cap:
        return []
    ref = _stems4(story) - GENERIC4      # district / filler words link every headline on a page - they do not mark THIS story
    capd = set(n.replace(",", "") for n in re.findall(r"\d[\d,]*", cap))
    try:
        import allnews
        places = [w for w in getattr(allnews, "TRICHY_WORDS", None) or getattr(allnews, "NAMAKKAL_WORDS", []) if not w.isascii()]
    except Exception:
        places = []
    try:
        import noname
        crime = noname.is_crime(story.split("\n")[0][:200])
    except Exception:
        crime = False
    miss = []
    for sent in re.split(r"(?<=[.!?])\s+|\n+", article[:4000]):
        sent = re.sub(r"^[\u0B80-\u0BFF.\s]+,\s*[\u0B80-\u0BFF]+\.?\s*\d{1,2}\s*:", "", sent.strip())      # dateline 'சேந்தமங்கலம், அக்.29:'
        if len(ref & _stems4(sent)) < 3:
            continue
        agen = {g for m in AGE_IN.finditer(sent) for g in m.groups() if g}      # owner 12 Dec: ages are left out on purpose (a child's / elder's is kept by the writer)
        for n in re.findall(r"\d[\d,]*", _dates_told(sent, cap)):
            k = n.replace(",", "")
            if k in agen:
                continue
            if k in ("0", "00") or (len(k) == 4 and k.startswith("20")) or k in capd:
                continue
            miss.append(f"{n} ('{sent.strip()[:60]}')")
        told = re.sub(r"\S+\s+(?:பகுதி|கிராம|ஊர)\S*\s+சேர்ந்த|\S+\s+சேர்ந்த", " ", sent) if crime else sent      # owner 2 Jan: where somebody in a crime news is from is no missing fact
        for w in places:
            stem = w[:-1] if w.endswith("ம்") else w
            if stem in told and stem not in cap:
                miss.append(f"{w} ('{sent.strip()[:60]}')")
    return list(dict.fromkeys(miss))



# owner 31 Oct: what finally happened, as the article's last lines tell it - a reel must never stop before the end of the story.
# Matched by MEANING (any verb form: விடுவித்தனர் / விடுவிக்கப்பட்டது / விடுவத்தனர் are all 'released')
OUTCOME = {"complaint": r"புகார்", "promise": r"உறுதியளி|உறுதி\s*அளி|உறுதி\s*கூறி", "released": r"விடுவி|விடுவத்|விடுதலை",
           "arrest": r"கைது", "case": r"வழக்குப்?\s*பதிவு", "jail": r"சிறையில்\s*அடை", "seizure": r"பறிமுதல்", "fine": r"அபராத",
           "rescue": r"மீட்க|மீட்ட", "order": r"உத்தரவிட்|உத்தரவு\s*பிறப்பி", "action": r"நடவடிக்கை", "traffic": r"போக்குவரத்து\s*(?:பாதி|சீரா|நெரிசல்)",
           "handed": r"ஒப்படை", "dispersed": r"கலைந்து", "fire_out": r"தீயை\s*அணை|தீ\s*அணைக்கப்", "treatment": r"சிகிச்சை", "death": r"உயிரிழ|பலியான"}


def _outcomes(t):
    return {k for k, p in OUTCOME.items() if re.search(p, t or "")}


def ending_missing(script, article):
    """'' or the article's ending sentence when it tells an outcome and the reel script mentions none of it"""
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", (article or "").strip()) if len(x.strip()) > 15]
    want = _outcomes(" ".join(sents[-2:]))
    return sents[-1] if want and not (want & _outcomes(script)) else ""


NUM_WORDS = {"1": ("ஒரு", "ஒன்று", "ஒருவர்"), "2": ("இரண்டு", "இரு", "இருவர்"), "3": ("மூன்று", "மூவர்"), "4": ("நான்கு", "நால்வர்"),
             "5": ("ஐந்து", "ஐவர்"), "6": ("ஆறு",), "7": ("ஏழு",), "8": ("எட்டு",), "9": ("ஒன்பது",), "10": ("பத்து",),
             "11": ("பதினொ",), "12": ("பன்னிரண்டு",), "13": ("பதின்மூன்று",), "14": ("பதினான்கு",), "15": ("பதினைந்து",),
             "16": ("பதினாறு",), "17": ("பதினேழு",), "18": ("பதினெட்டு",), "19": ("பத்தொன்பது",), "20": ("இருபது",)}


def says_number(text, x):
    """owner 14 Dec: the number x said in words - each word at a word start ('பத்து' is not inside 'இருபத்து'); the short 'இரு' / 'ஒரு'
    as whole words only (they were found inside இருந்த / ஒருங்கிணைந்த, so the check always passed)"""
    for w in NUM_WORDS.get(x, ()):
        tail = r"(?![\u0B80-\u0BFF])" if w in ("இரு", "ஒரு") else ""
        if re.search(r"(?<![\u0B80-\u0BFF])" + w + tail, text or ""):
            return True
    return False


def script_story_problems(d):
    """owner 12 Dec: a shorter reel must still tell the WHOLE news - the voice says WHERE (slides_spec.loc) and every number the headline
    shows (date / time / count / amount). A draft that misses one is sent back (rewritten), never posted shorter-but-incomplete."""
    rs = d.get("reel_script") or ""
    sp = d.get("slides_spec") if isinstance(d.get("slides_spec"), dict) else {}
    p = []
    loc = str(sp.get("loc", "") or "")
    if loc.strip() and not NO_PLACE.search(loc) and place_words(loc) and not names_place(rs, loc):
        p.append(f"reel_script never says the place '{loc.split(',')[0].strip()}' - say WHERE it happened (shorter must not mean incomplete)")
    shown = _digits_in(" ".join([str(d.get("tamil_headline") or ""), str(sp.get("hl1", "")), str(sp.get("hl2", ""))]))
    miss = sorted(x for x in shown - _digits_in(rs) if not re.fullmatch(r"20\d\d", x)
                  and not says_number(rs, x))      # 'ஐந்து பேர்' says the 5 of the headline
    if miss:
        p.append("reel_script leaves out the headline's key number(s) " + ", ".join(miss[:4]) + " (date / time / count / amount) - "
                 "say them; shorten by dropping repetition and side details instead")
    return p


PHONE_RE = re.compile(r"(?:\+\s?91[\s-]?)?(?<![\d,.])(?:\d{5}[\s-]\d{5}|[6-9]\d{9}|0\d{2,4}[\s-]\d{6,8}|1800[\s-]?\d{3}[\s-]?\d{3,4})(?!\d|[,.]\d)")


def phone_numbers(text):
    """owner 13 Dec: phone / landline / toll-free numbers in a text (the voice must not read them). owner 14 Dec: a number with a unit
    or a range of round numbers ('25000-50000 பேர்', '120000 கனஅடி') is an amount, not a phone number (tamilnum.is_amount)"""
    text = text or ""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "reel"))
        import tamilnum
        amount = tamilnum.is_amount
    except Exception:
        amount = lambda t, a, b: False      # noqa: E731
    return [m.group().strip() for m in PHONE_RE.finditer(text) if not amount(text, m.start(), m.end())]


# owner 13 Dec (Salem 360 viewer comment): in "X அருகே Y" / "X அடுத்த Y" the place X is the BIGGER, better-known one that people
# know and Y the smaller village / area ("பொள்ளாச்சி அருகே நெகமம்", never "நெகமம் அருகே பொள்ளாச்சி")
SMALLER_NEAR = [("கெங்கவல்லி", "தம்மம்பட்டி")]      # (smaller, bigger) pairs viewers corrected - "கெங்கவல்லி அருகே தம்மம்பட்டி" is wrong
NEAR_RE = re.compile(r"([\u0B80-\u0BFF]{3,})\s+(?:அருகே|அருகில்|அடுத்த|அருகேயுள்ள|அருகே\s+உள்ள|அருகில்\s+உள்ள)\s+([\u0B80-\u0BFF]{3,})(\s+[\u0B80-\u0BFF]+)?")
NEAR_NOT_PLACE = ("பள்ளி", "கோவில்", "கோயில்", "பால", "மேம்பால", "நிலைய", "அலுவலக", "சாலை", "ரோடு", "வீடு", "வீட்", "கடை", "மருத்துவமனை",
                  "ஆலை", "குள", "ஏரி", "ஆற்", "சந்திப்பு", "ரயில்", "பஸ்", "பேருந்து", "டோல்", "சுங்க", "அணை", "தொழிற்சாலை", "மைதான", "பூங்கா")
NEAR_ROAD = ("சாலை", "ரோடு", "பைபாஸ்", "நெடுஞ்சாலை", "மெயின்", "புறவழி", "மாவட்ட", "ரயில்", "பேருந்து", "பஸ்")


def _place_rank():
    try:
        import allnews
    except Exception:
        return None
    rank = {}
    for w in getattr(allnews, "CITY_AREAS", []):
        rank.setdefault(w, 0)      # city areas: never compared (0 = known, but no size)
    for name in ("TOWNS", "NEIGHBOUR_TOWNS", "SOUTH_AND_OTHER_TOWNS"):
        for w in getattr(allnews, name, []):
            if not w.isascii():
                rank[w] = 2
    for w in getattr(allnews, "TN_DISTRICTS", ()):
        rank[w] = 3
    for w in getattr(allnews, "OTHER_PLACES", []) + getattr(allnews, "COIMBATORE_WORDS", []) + getattr(allnews, "CANON_PLACES", []):
        if not w.isascii():
            rank.setdefault(w, 1)      # other known villages / small places
    areas = tuple(w for w in getattr(allnews, "CITY_AREAS", []) if not w.isascii())
    for k in list(rank):
        if areas and k.startswith(areas) and rank[k] < 2:
            rank[k] = 0      # a city area has no size to compare
    return rank


def _near_stem(k):
    """'ஆத்தூர்' -> 'ஆத்தூர' (matches ஆத்தூரில்), 'நெகமம்' -> 'நெகம' (matches நெகமத்தில்)"""
    if k.endswith("ம்") and len(k) > 4:
        return k[:-2]
    return k[:-1] if k.endswith("\u0bcd") else k


def _rank_of(word, rank):
    best = None
    for k, v in rank.items():
        if " " not in k and word.startswith(_near_stem(k)) and (best is None or len(k) > len(best[0])):
            best = (k, v)
    return best


def near_problems(text, rank=None):
    """owner 13 Dec: 'X அருகே Y' must have the bigger place first - returns the wrong pairs"""
    rank = _place_rank() if rank is None else rank
    out = []
    for m in NEAR_RE.finditer(text or ""):
        x, y, nxt = m.group(1), m.group(2), (m.group(3) or "").strip()
        if nxt.startswith(NEAR_ROAD) or y.startswith(NEAR_ROAD):
            continue      # "ஆத்தூர் அருகே சேலம் சாலையில்" names a road, not a place order
        if any(x.startswith(s) and y.startswith(b) for s, b in SMALLER_NEAR):
            out.append(m.group(0).strip())
            continue
        if not rank:
            continue
        ry, rx = _rank_of(y, rank), _rank_of(x, rank)
        if not ry or ry[1] < 2:
            continue      # Y is not a known town / district - nothing to compare
        if y == ry[0] and (ry[1] == 3 or nxt.startswith(("செல்லும்", "நோக்கி", "வழி", "செல்ல"))):
            continue      # a bare district name after அருகே is a road / direction ("சமயபுரம் அருகே திருச்சி - சென்னை சாலையில்")
        if x.endswith(("க்கு", "டம்", "ிடம்")):
            continue      # "உறுப்பினருக்கு அருகில்" - not a place
        if rx is None:
            if not x.endswith(("ின்", "ன்", "து")) and not x.startswith(NEAR_NOT_PLACE):
                out.append(m.group(0).strip())      # an unknown village before a known town
        elif rx[1] and rx[1] < ry[1]:
            out.append(m.group(0).strip())      # a town before its district
    return out


# owner 14 Dec (Kovai Minnal vs Coimbatore 360, same power cut: 3,562 views opening "கோவை மாவட்டத்தில் நாளை மின்தடை" vs 903 views opening
# "மன்னம்பாளையத்தில் நாளை ..."): the headline, voice sentence 1 and cover hl1 OPEN with a place most viewers know - the district / its
# headquarters city or a big town. A small village or city area comes after it ("பொள்ளாச்சி அருகே நெகமத்தில்", "கோவை காந்திபுரத்தில்").
# Places are ranked only from the page's own lists (_place_rank: 3 district, 2 town, 1 village, 0 city area).
LEAD_SKIP = ("நாளை", "இன்று", "நேற்று", "நாளைய", "இன்றைய", "மின்தடை", "மின்", "தடை", "டிசம்பர்", "ஜனவரி", "நவம்பர்")
_LEAD_END = re.compile(r"^(?:த்|ம்|\u0bcd)?(?:த்தில்|தில்|ில்|இல்|யில்|வில்|ல்|ிலிருந்து|யிலிருந்து|க்கு|ுக்கு|வுக்கு|ின்|யின்|த்தின்|ை|யை|த்தை|"
                       r"ும்|யும்|ிலும்|யிலும்|த்திலும்|ிற்கு|ப்|ப்பகுதி|ப்பகுதியில்|\u0bcd)?$")
LEAD_PREFIX = "place opening:"


def _lead_rank(word, rank):
    best = None
    for k, v in rank.items():
        if " " in k or not k:
            continue
        st = _near_stem(k)
        if word == k or (word.startswith(st) and _LEAD_END.match(word[len(st):])):
            if best is None or len(k) > len(best[0]):
                best = (k, v)
    return best


def _lead_word(text):
    """the first word of a headline / sentence that could be a place (time words, dates, emoji and punctuation skipped)"""
    for w in str(text or "").replace("\n", " ").split()[:6]:
        w = w.strip(" ,.:;!?()[]'\"-–—⚡📍🗓️⏰")
        if not w or re.search(r"\d", w) or not re.search(r"[\u0B80-\u0BFF]", w) or w.startswith(LEAD_SKIP):
            continue
        return w
    return ""


def _first_sentence(script):
    return re.split(r"(?<=[.!?])\s+", str(script or "").strip())[0]


def _is_cut(d):
    try:
        import freshness
        return bool(freshness.is_power_cut(d.get("tamil_headline"), d.get("english_headline"), d.get("category")))
    except Exception:
        return bool(re.search(r"மின்\s*தடை|மின்தடை", str(d.get("tamil_headline") or "")))


def _hl1(d):
    sp = d.get("slides_spec")
    if isinstance(sp, str):
        try:
            sp = json.loads(sp)
        except Exception:
            sp = {}
    return str((sp or {}).get("hl1") or "") if isinstance(sp, dict) else ""


def lead_places(d, rank=None):
    """[(field, word, rank)] for each opening that starts with a low-rank place (or, for a power cut, with any small area)"""
    rank = _place_rank() if rank is None else rank
    if not rank or not isinstance(d, dict):
        return []
    cut = _is_cut(d)
    if not cut:
        return []      # owner 14 Dec: a normal news opens with the place the event happened (audit: the forced district put Chennai / the wrong place in headlines)
    out = []
    for field, text in (("tamil_headline", d.get("tamil_headline")), ("reel_script", _first_sentence(d.get("reel_script"))), ("hl1", _hl1(d))):
        if field == "hl1" and cut and re.search(r"உட்பட|உள்ளிட்ட", text or ""):
            continue      # a power-cut cover names its best-known area "X உட்பட பல பகுதிகளில்" (the district is in the headline)
        w = _lead_word(text)
        if not w:
            continue
        r = _lead_rank(w, rank)
        if r is not None and r[1] <= 1:
            out.append((field, w, r[1]))
        elif r is None and cut and field != "hl1" and re.search(r"(?:ில்|இல்|யில்|த்தில்)$", w) and not w.startswith(("மாவட்ட", "பகுதி", "மாநகர", "நகர")):
            out.append((field, w, -1))      # a power cut opening with an unlisted small area ("மன்னம்பாளையத்தில் நாளை")
    return out


# owner 14 Dec (Trichy RN-478: "சமயபுரத்தில் லாரி மோதி தாய், மகன், மகள் பலி" - the family LIVED in சமயபுரம, the accident was at பழைய
# பால்பண்ணை; viewers said the place is wrong): a place the article gives only as a person's home / where they were going is never the
# event place of the headline, 📍 இடம், slides_spec.loc
_HOME_RE = re.compile(r"((?:[஀-௿]+[,\s]+){0,2}[஀-௿]+)\s+(?:சேர்ந்த|வசிக்கும்|வசித்து|வசிப்பவர்|வசித்த)")
_GOING_RE = re.compile(r"([஀-௿]+)\s+(?:நோக்கி[஀-௿]*|புறப்பட[஀-௿]*|திரும்பி[஀-௿]*)")
_EVENT_SENT = re.compile(r"மோத|விபத்து|உயிரிழ|பலி|கொலை|வெட்டி|தாக்கி|திருட|கொள்ளை|கவிழ்|தற்கொலை|சடலம|தீப்பிடி|தீ\s*விபத்து|நடந்த|ஏற்பட்ட|நிகழ்ந்த")
_NEAR_EV = re.compile(r"((?:[஀-௿]+\s+)?[஀-௿]+)\s+(?:அருகே|அருகில்|பகுதியில்|சந்திப்பில்|சாலையில்)")
# owner 27 Dec: the words before சேர்ந்த / வசித்து are not all places. 'சிறுமி விழுப்புரத்தைச் சேர்ந்த', 'ஆற்றில் மூழ்கி, கோவையைச் சேர்ந்த',
# 'வயது மகளுடன் வசித்து', 'நண்பருடன் சேர்ந்த': சிறுமி, ஆற்றில், வயது, நண்பர் were taken for the home town, so right headlines were held as
# "event place wrong" and no rewrite could cure them (18 news in 5 days). Only the word with the place ending counts.
_NOT_HOME_END = re.compile(r"(?:உடன்|ுடன்|ோடு|ும்)$")
_NOT_HOME = ("வகுப்ப", "கட்சி", "அணி", "சமூக", "சமுதாய", "குடும்ப", "பிரிவ", "அமைப்ப", "துறை", "இன", "மத", "கல்லூரி", "பள்ளி", "நிறுவன",
             "சங்க", "குழு", "குழுவ", "கும்பல", "கூட்டணி", "படை", "வயத", "வீட்ட", "வீடு", "இயக்க", "மன்ற", "பேரவை", "ஜாதி", "சாதி", "வர்க", "ஆண்ட", "குடிசை",
             "மாடி", "அறை", "விடுதி", "முகாம", "தனிமை", "நிலைய", "ரக", "வகை", "வடக்க", "தெற்க", "கிழக்க", "மேற்க", "எதிர", "அரச", "திமுகவ", "திமுக",
             "அதிமுக", "அதிமுகவ", "பாஜக", "காங்கிரஸ", "தவெக", "பாமக", "விசிக", "வேலை", "ஊர", "நாட்ட", "ஆற்ற", "மருத்துவமனை", "அலுவலக", "அப்பகுதி", "இப்பகுதி", "அதே", "பல்வேற", "மாநிலங்கள", "நாடுகள", "போர்ட")
_PLACE_LIKE = re.compile(r"[஀-௿]{2}(?:பாளையம்|பட்டி|பாடி|புரம்|ூர்|மங்கலம்|பேட்டை|கோட்டை|பாக்கம்|குறிச்சி|துறை|கரை|குப்பை|வலசு)$")
_AREA_NOUN = ("பகுதி", "கிராம", "மாவட்ட", "மாநில", "ஊராட்சி", "பேரூராட்சி", "நகராட்சி", "மாநகர", "மாநகராட்சி", "தாலுகா", "தாலுகாவ", "வட்ட", "வட்டார", "ஒன்றிய",
              "ஊர", "பஞ்சாயத்த", "மலைகிராம", "சுற்றுவட்டார")
_STREET_NOUN = ("நகர", "தெரு", "தெருவ", "காலனி", "குடியிருப்ப", "வீதி", "சாலை", "ரோட்ட")      # 'காந்தி நகரைச் சேர்ந்த': காந்தி alone is no place
_PLACE_END = re.compile(r"^(?:ம்|்|ு)?$|^(?:ய|வ|த)?(?:ில்|ல்|ை|ின்|ிலிருந்து|ிலும்|ுகு|ிற்கு|ும்)(?:[கசதப]்)?$|^(?:கு|ல்|ிலிருந்து)$")


def _sq(t):
    """கரும்புக்கடை = கரும்புகடை"""
    return re.sub(r"([கசதப])்\1", r"\1", t)


def _place_stems(w, ending=""):
    """the spellings a place word can start with: 'விழுப்புரத்தைச்' -> விழுப்புர, 'ஏற்காட்டில்' -> ஏற்காட்ட / ஏற்காடு"""
    w = re.sub(r"[கசதப]்$", "", w)
    if ending == "acc" and w.endswith("ை"):
        w = re.sub(r"(?:த்த|ய|வ)?ை$", "", w) if re.search(r"(?:த்த|ய|வ)ை$", w) else w[:-1]
    elif ending == "loc":
        w = re.sub(r"(?:த்த|ய|வ)?(?:ி)?ல்$", "", w)
    out = {w[:-2] if w.endswith("ம்") and len(w) > 4 else w[:-1] if w.endswith("்") else w}
    for a, b in (("ட்ட", "டு"), ("ற்ற", "று")):
        if w.endswith(a):
            out.add(w[:-len(a)] + b)
        if w.endswith(b):
            out.add(w[:-len(b)] + a)
    return {_sq(x) for x in out if len(x) >= 3}


def _is_place(w, stems):
    w = _sq(w)
    return any(w.startswith(s) and _PLACE_END.match(w[len(s):]) for s in map(_sq, stems))


def _home_words(art, rank=None):
    """[(spellings of the place, the article's words)] for every home town ('X-ஐச் சேர்ந்த', 'X-ல் வசித்து') and every place people were
    going to ('X நோக்கி', 'X புறப்பட்டார்')"""
    def known(w):
        return bool(rank) and _lead_rank(w, {_old_print(k): v for k, v in rank.items()}) is not None
    out = []
    for m in _HOME_RE.finditer(art):
        toks = [x for x in re.split(r"[,\s]+", m.group(1)) if x]
        live = re.search(r"வசி\S*$", m.group(0)) is not None
        while live and len(toks) > 1 and (not re.search(r"ல்$", toks[-1]) or _is_place(toks[-1], _NOT_HOME)):      # 'சேலத்தில் மகளுடன் / வாடகை வீட்டில் வசித்து'
            toks.pop()
        w = toks[-1]
        area, street = _is_place(w, _AREA_NOUN), _is_place(w, _STREET_NOUN)
        if _NOT_HOME_END.search(w) or not (area or street) and _is_place(w, _NOT_HOME) or not re.search(r"ல்$" if live else r"ை(?:[கசதப]்)?$", w):
            continue
        where = m.group(0).strip()[:60]
        if area:      # 'சிங்காநல்லூர் பகுதியைச் சேர்ந்த': the place is the word before
            back = [x for x in toks[:-1] if not _is_place(x, _AREA_NOUN + _STREET_NOUN)]
            if back and not _NOT_HOME_END.search(back[-1]) and not _is_place(back[-1], _NOT_HOME):
                out.append((_place_stems(back[-1]), where))
        elif not street:
            out.append((_place_stems(w, "loc" if live else "acc"), where))
        out += [(_place_stems(x), where) for x in toks[:-1] if known(x) or _PLACE_LIKE.search(x)]      # 'சமயபுரம், அண்ணாநகரைச் சேர்ந்த'
    for m in _GOING_RE.finditer(art):
        w = m.group(1)
        if known(w) or ("நோக்கி" in m.group(0) and not w.endswith("ை") and not _is_place(w, _NOT_HOME) and not _NOT_HOME_END.search(w)):
            out.append((_place_stems(w), m.group(0).strip()[:60]))
    return [(s, x) for s, x in out if s]


_EV_SKIP4 = GENERIC4 | {"சம்ப", "இடத்", "சென்", "கொண்", "வந்த", "போது", "பழைய", "புதி"}


def _ev_stems(t):
    return {w[:4] for w in re.findall(r"[஀-௿]{3,}", _old_print(t))} - _EV_SKIP4


def event_place_problems(d, article, rank=None):
    """owner 14 Dec (Trichy RN-478): the headline / hl1 / slides_spec.loc / 📍 இடம் names a place the article gives only as where a person
    lives ('X-ஐச் சேர்ந்த') or was going ('X புறப்பட்டார்', 'X நோக்கி') while the article's event sentence names another place"""
    art = _old_print(article or "")
    if not art:
        return []
    sents = re.split(r"(?<=[.!?])\s+|\n", art)
    event = set()
    for s in sents:
        if not _EVENT_SENT.search(s):
            continue
        s_wo = _HOME_RE.sub(" ", s)      # 'சமயபுரத்தைச் சேர்ந்த X ... பலி': the home in an event sentence is still a home
        for m in _NEAR_EV.finditer(s_wo):
            event |= _ev_stems(m.group(1))
        for w in re.findall(r"[஀-௿]+(?:த்தில்|யில்|வில்|இல்|ல்)(?=\s)", s_wo):      # 'சமயபுரத்தில் நடந்த'
            if rank and any(k[:4] == _old_print(w)[:4] for k in rank):
                event |= _ev_stems(w)
    if not event:
        return []
    home = _home_words(art, rank)
    district = {k[:4] for k, v in (rank or {}).items() if v == 3}
    sp = d.get("slides_spec") if isinstance(d.get("slides_spec"), dict) else {}
    cap = str(d.get("instagram_caption") or d.get("caption") or "")
    fields = [("tamil_headline", str(d.get("tamil_headline") or "")), ("hl1", str(sp.get("hl1", "") or "")), ("slides_spec.loc", str(sp.get("loc", "") or "")),
              ("📍 இடம்", " ".join(ln for ln in cap.split("\n") if "இடம்" in ln)),
              ("voice sentence 1", _first_sentence(d.get("reel_script"))), ("hashtags", " ".join(re.findall(r"#[^\s#]+", cap)))]      # owner 14 Dec: also the voice and the tags
    out = []
    for name, txt in fields:
        txt = _HOME_RE.sub(" ", _old_print(txt))      # the draft may say 'சமயபுரத்தைச் சேர்ந்த ...' - that is right
        for w in re.findall(r"[஀-௿]{3,}", txt):
            st = _old_print(w)[:4]
            why = next((x for s, x in home if _is_place(w, s)), "") if st not in event and st not in district and st not in _EV_SKIP4 else ""
            if why:
                where = sorted(event)[:3]
                ev_words = [x for x in re.findall(r"[஀-௿]{3,}", art) if x[:4] in event][:3]
                out.append(f"event place wrong (இடம் தவறு) in {name}: '{w}' is where the people in the news live / were going "
                           f"('{why}'); the article says it happened at {' / '.join(dict.fromkeys(ev_words)) or ', '.join(where)} - write THAT "
                           f"place in the headline, hl1, slides_spec.loc and 📍 இடம், and '{w}' only as 'X-ஐச் சேர்ந்த' in the story")
                break
    return out


def lead_place_problems(d, rank=None):
    out = []
    for field, w, r in lead_places(d, rank):
        out.append(f"{LEAD_PREFIX} {field} starts with the small place '{w}' - start with the district / its city or the big town people know "
                   "(e.g. 'BIGTOWN அருகே " + w + "', 'CITY " + w + "'; a power cut: 'DISTRICT மாவட்டத்தில் நாளை (date) மின்தடை'), then the small place")
    return out


def _district():
    try:
        import allnews
        return (getattr(allnews, "SECTION_NAMES", ()) or ("",))[0]
    except Exception:
        return ""


def _prefix(text, w, r, district, cut):
    i = str(text).find(w)
    if i < 0 or not district:
        return text
    head = (district + " ") if r == 0 else (district + " மாவட்டம் ")
    if cut and text[:i].strip(" ⚡") == "" and r != 0:
        head = district + " மாவட்டம் "
    return text[:i] + head + text[i:]


def fix_lead_places(d, rank=None):
    """the writer could not put a known place first in any try: the district (or its city for a city area) is put before the small place.
    Nothing is invented - the district name is always true. Returns the fields changed."""
    rank = _place_rank() if rank is None else rank
    district, cut, done = _district(), _is_cut(d), []
    for field, w, r in lead_places(d, rank):
        if field == "tamil_headline":
            d["tamil_headline"] = _prefix(d["tamil_headline"], w, r, district, cut)
        elif field == "reel_script":
            s = str(d.get("reel_script") or "")
            first = _first_sentence(s)
            d["reel_script"] = _prefix(first, w, r, district, cut) + s[len(first):] if s.startswith(first) else s
        elif field == "hl1":
            sp = d.get("slides_spec")
            as_text = isinstance(sp, str)
            sp = json.loads(sp) if as_text else sp
            new = _prefix(sp.get("hl1", ""), w, r, district, cut)
            if len(new) <= 40:
                sp["hl1"] = new
                d["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
            else:
                continue
        done.append(field)
    return done


def fame_order(areas, rank=None, counts=None):
    """power-cut areas, best-known first: by the page's rank (town > village > area), then by how often our news named them"""
    rank = _place_rank() if rank is None else rank
    counts = {} if counts is None else counts      # owner 14 Dec: an empty Counter is falsy - only a missing one is replaced

    def key(a):
        r = _lead_rank(a, rank) if rank else None
        return (-(r[1] if r else 0), -counts.get(a, 0))
    return sorted(areas, key=key)


def validate(d, article, today_digits=("2026",), published=None):
    p = []
    if not isinstance(d, dict):
        return ["output is not a JSON object"]
    for k in KEYS:
        if not d.get(k):
            p.append(f"missing key: {k}")
    if p:
        return p
    try:      # owner 29 Nov: POCSO news names nobody and tells only the town (research_free/pocso.py) - a problem here is rewritten / held
        import pocso
        p += pocso.problems(d, article)
    except Exception:
        pass
    # 29 Oct (Namakkal RN-189, owner deleted it): the paper's page had no news, and the model wrote ABOUT the article ("the price is not
    # given in this article ... will be shared when known") and mixed in another story. A news reel never talks about "the article".
    for k in ("reel_script", "caption", "tamil_headline"):      # 29 Oct RN-20: 'ச監獄탈옥 ... பயிற்சি' - Chinese / Korean / Bengali letters in Tamil text
        bad = re.findall(r"[\u0980-\u0AFF\u0C00-\u0DFF\u3000-\u9FFF\uAC00-\uD7AF\u0400-\u04FF\u0600-\u06FF]", str(d.get(k) or ""))
        if bad:
            p.append(f"{k} has letters of another script ({''.join(bad[:4])}) - write only Tamil (and English names)")
    for k in ("reel_script", "caption", "tamil_headline"):
        t = re.sub(r"கட்டுரைப்?\s*போட்டி", " ", str(d.get(k) or ""))      # an essay competition is real school news
        hit = [w for w in META if w.lower() in t.lower()]
        if hit:
            p.append(f"{k} talks about the article instead of the news ({hit[0]}) - if the article has no real news, return an empty reel_script")
    eng = sorted(set(re.findall(r"[A-Za-z]{2,}", str(d.get("reel_script") or ""))))
    if eng:      # 29 Oct RN-34: the voice drops every English letter ('FBN Global Summit' was not read at all)
        p.append(f"reel_script has English words ({', '.join(eng[:4])}) - the voice cannot read them; write them in Tamil letters")
    phones = phone_numbers(str(d.get("reel_script") or ""))
    if phones:      # owner 13 Dec (Tirupur RN-717): nobody can note a phone number from a reel - the voice points to the caption
        p.append(f"reel_script reads out phone / contact numbers ({', '.join(phones[:3])}) - keep every contact number in the caption "
                 "only; in the voice say: 'தொடர்பு எண்கள், முழு விவரம் விவரப்பகுதியில் உள்ளன'")
    near = near_problems(" ".join(str(d.get(k) or "") for k in ("reel_script", "tamil_headline", "caption")))
    if near:      # owner 13 Dec: viewers correct a small village written before the big town
        p.append(f"place order is wrong ({'; '.join(near[:3])}): in 'X அருகே Y' / 'X அடுத்த Y' X must be the BIGGER, well-known town "
                 "and Y the smaller village - swap them, e.g. 'பெரிய ஊர் அருகே சிறிய கிராமத்தில்'")
    p += lead_place_problems(d)
    p += repeat_problems(_screen_texts(d))      # owner 14 Dec: doubled words
    p += relative_day_problems(d, article, published)      # owner 14 Dec: day words as dates
    p += article_fact_problems(d, article, published)      # owner 14 Dec: month / count must be in the article
    try:      # owner 29 Dec: claims the article does not make (sourcematch.py: one week of posts compared with their articles)
        import sourcematch
        p += sourcematch.problems(d, article)
    except Exception as e:
        print("source match check skipped:", str(e)[:100])
    try:
        p += _lead_not_in_article(d, article, _place_rank())
    except Exception as e:
        print("lead place check skipped:", str(e)[:100])
    try:      # owner 14 Dec (Trichy RN-478): the event place, never the victims' hometown
        p += event_place_problems(d, article, _place_rank())
    except Exception as e:
        print("event place check skipped:", str(e)[:100])
    try:      # owner 13 Dec: the viral pattern - a vague headline while the article names the specifics (SOFT: one more try only)
        import viral
        p += viral.headline_problems(d, article)
    except Exception:
        pass      # owner 14 Dec: popular place first (headline, voice sentence 1, cover hl1)
    sp = d["slides_spec"]
    if sp.get("v") != 3:
        p.append("slides_spec.v must be 3")
    sl = sp.get("slides") or []
    if not 3 <= len(sl) <= 4:
        p.append("slides must have 3 or 4 items")
    if len(sp.get("hl1", "")) > 40:
        p.append(f"hl1 is {len(sp.get('hl1', ''))} characters (max 40) - write a SHORTER COMPLETE phrase with fewer words that still ends "
                 "with its key word (what happened: e.g. 'X அருகே வீட்டில் கொள்ளை'); never stop a phrase in the middle")
    if len(sp.get("hl2", "")) > 28:
        p.append(f"hl2 is {len(sp.get('hl2', ''))} characters (max 28) - write a SHORTER COMPLETE phrase that keeps its verb / key word at the end")
    if BARE_LOOT.search(str(sp.get("hl2") or "").strip()):
        p.append(f"{BARE_PREFIX} ('{sp.get('hl2')}') - say what happened to them: end with கொள்ளை / பறிப்பு / திருட்டு / பறிமுதல் / மீட்பு")
    for i, s in enumerate(sl, 1):
        if len(_tags(s.get("title", ""))) > 18:
            p.append(f"slide {i} title longer than 18 characters")
        ln = s.get("lines") or []
        if not 2 <= len(ln) <= 3:
            p.append(f"slide {i} must have 2-3 lines")
        for j, l in enumerate(ln, 1):
            if len(_tags(l)) > 60:
                p.append(f"slide {i} line {j} longer than 60 characters")
            if DANGLING.search(_tags(l).strip(" .,;:")):
                p.append(f"slide {i} line {j} is cut off mid-phrase ('{_tags(l)[-20:]}') - write a complete short phrase")
    # scenes: exactly ONE image prompt (the main scene of this news); the reel moves the camera over that one picture
    sc = d.get("scenes")
    if not isinstance(sc, list) or not 1 <= len(sc) <= 3 or not all(isinstance(x, str) and len(x.strip()) >= 40 for x in sc):
        p.append("scenes must be a list of 2-3 clear English image prompts (1: the main scene of this news, 2-3: other details of it; each at least 40 characters)")
    rs = d["reel_script"].strip()
    if re.search(r"[A-Za-z]", rs):
        p.append("reel_script must have no English letters (write English words and abbreviations in Tamil script)")
    if not rs.endswith(LAST):
        p.append("reel_script must end with exactly: " + LAST)
    p += script_story_problems(d)      # owner 12 Dec: complete story, always
    wc = len(rs.split())
    maxw = int(_reach().get("script_max_words") or 170)      # owner 29 Oct: reels at most 60 s (105 words); the caption keeps every detail
    need = min(130, int(len(_tamil_words(article)) * 0.55)) if article else 60      # owner 28 Oct: full detail - a longer article needs a longer reel
    need = min(need, maxw - 20, 100)      # owner 31 Oct: up to 90 s for the full news, but a long article never FORCES more than ~100 words
    import freshness
    if freshness.is_power_cut(d.get("tamil_headline"), d.get("english_headline"), d.get("category")):      # owner 30 Oct: a power cut reads EVERY area (up to 90 s)
        maxw = 10 ** 6      # owner 20 Dec: a power cut reads EVERY area name - no upper word limit (the length does not matter)
    lo = int(_reach().get("script_min_words") or 60)      # owner 12 Dec: 55 - reels of about 35-45 s (55-75 words)
    if article:      # owner 13 Dec: the 40 s minimum needs the material - a short notice / police brief is told whole, never padded
        lo = min(lo, max(45, int(len(_tamil_words(article)) * 0.6)))      # (an article of 110+ Tamil words keeps the full 66)
    if _views_test():      # owner 26 Nov (Trichy views test): short reels - hook + the 3-4 key facts; the caption keeps every detail
        lo = int(_reach().get("script_min_words") or 35)
    if freshness.is_power_cut(d.get("tamil_headline"), d.get("english_headline"), d.get("category")):
        lo = min(lo, 20)      # owner 14 Dec: the power-cut voice format (opening + reason + substations + areas) is short for a small cut - never padded
    if not lo <= wc <= maxw + 5:
        p.append(f"reel_script has {wc} words; need {lo}-{maxw} (the key facts once each, in about 40-{45 if maxw <= 110 else 90} seconds; "
                 "every other detail goes in the caption's 📰 முழு விவரம் block)")
    ages = re.findall(r"[\u0B80-\u0BFF]+,\s?\d{1,2},", rs)
    if ages:      # owner 28 Oct (RN-158): "ராஜா, 12," is newspaper shorthand; read aloud it is confusing
        p.append(f"reel_script writes ages as newspaper shorthand ({', '.join(ages[:3])}); say it as a news reader: '12 வயது மகன் ராஜா', 'கவுசிக் (14 வயது)' -> '14 வயதான கவுசிக்'")
    end = ending_missing(rs, article)
    if end:      # owner 31 Oct (RN-241 stopped before 'the depot manager promised action, the bus was released, 15 min traffic'): tell how it ended
        p.append(f"reel_script must tell how the story ENDED, as the article's last lines say ('{end[:160]}') - say what finally happened "
                 "(complaint, action promised, released, arrested, case filed, how long it lasted); never write that details are unknown")
    first = rs.split(".")[0].split()
    if len(first) > 11:      # owner 28 Oct: the one-line story is heard in the first 2-3 seconds, then the explanation
        p.append(f"sentence 1 (one-line story) has {len(first)} words; make it 6-9 words (about 2-3 seconds), the details follow in the next sentences")
    MONTHS = "ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்"
    bare = [m.group(0).strip() for m in re.finditer(r"(?:^|[\s,(])(\d{1,3}(?:,\d{3})*)(?=\s*[,.)](?:\s|$))", rs)
            if not re.search(rf"({MONTHS}|வயது)[\s\d,]*$", rs[max(0, m.start(1) - 30):m.start(1)])]      # "அக்டோபர் 13, 14, 15", "வயது 40" are clear
    if bare:      # owner 28 Oct: "ஸ்ரீதர், 15," - a number with no word is not understood when it is heard
        p.append(f"reel_script has numbers without their meaning ({', '.join(bare[:4])}); write what each number is: '15 வயது', '30 பாட்டில்கள்', 'அக்டோபர் 26ஆம் தேதி'")
    if "வணக்கம்" in rs.split(".")[0]:
        p.append("reel_script must not start with a greeting")
    cap = d["caption"]
    if FOLLOW not in cap:
        p.append("caption must contain the exact follow line")
    tags = re.findall(r"#\S+", cap)
    if not 3 <= len(tags) <= 5:
        p.append(f"caption needs 5 hashtags (Instagram max), has {len(tags)}")
    if d.get("importance") not in ("High", "Medium", "Low"):
        p.append("importance must be High, Medium or Low")
    if d["post_to"] != PAGE:
        p.append(f"post_to must be '{PAGE}'")
    blob = json.dumps(d, ensure_ascii=False).lower()
    try:      # owner 29 Dec: the official portal of a job / scheme / exam news is told - only an address that stands in the article
        import viral
        blob = viral.without_portals(blob, article)
    except Exception as e:
        print("official portals not checked:", str(e)[:100])
    hits = [o for o in OUTLETS if (re.search(r"ஆதாரம்\s*[:\-\u2013\u2014]", blob) if o == "ஆதாரம்" else o.lower() in blob)]      # owner 29 Nov: "ஆதாரம்" also means EVIDENCE - only its use as a source label is a problem
    if hits:
        p.append("source/outlet name or link appears: " + ", ".join(hits[:3]))
    if re.search(r"AI (image|generated)|AI பிரதிநிதித்துவ", blob, re.I):
        p.append("no AI-image notes allowed")
    # every number must come from the article
    src = {_num(n) for n in _digits_in(article) | _scaled_digits(article) | article_number_extras(article) | set(today_digits) | _calendar_digits() | {"1", "2", "3", "4", "5"}}
    text = " ".join([d["tamil_headline"], d["english_headline"], _tags(json.dumps(sp, ensure_ascii=False)), cap.split("#")[0], rs])      # the spoken script too
    stray = sorted(n for n in _digits_in(text) if _num(n) not in src and _num(n) not in ("0", "360"))
    if stray:      # owner 27 Dec: 'டிசம்பர் 21' of a நேற்று news read on a later day is not a wrong number
        try:
            import daynote
            stray = [n for n in stray if not daynote.date_number(n, text, article, published)]
        except Exception as e:
            print("day numbers not checked:", str(e)[:100])
    if stray:
        p.append("numbers not found in the article: " + ", ".join(stray[:6]))
    p += grounding_problems(d, article)
    p += place_problems(d)
    blob_all = " ".join([d.get("tamil_headline", ""), rs, cap, json.dumps(sp, ensure_ascii=False)])
    foreign = sorted(set(re.findall(r"[\u0900-\u0B7F\u0C00-\u0D7F\u3040-\u30FF\u3400-\u9FFF\uAC00-\uD7AF]", blob_all)))
    if foreign:      # owner 29 Oct: letters of another script inside Tamil words (Trichy RN-5, RN-20 ...)
        p.append("letters of another script inside Tamil words: " + " ".join(foreign[:8]) + " - write every word only in Tamil letters")
    try:
        from verify import tamil_sequence_problems
        for t in [d["tamil_headline"], rs, _tags(cap)]:
            p += tamil_sequence_problems(t) or []
    except Exception:
        pass
    p += caption_problems(d.get("caption"))
    if _reach().get("caption_all_facts"):
        miss = caption_missing_facts(d.get("caption"), article, " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script")))
        if miss:
            p.append("caption misses facts of the article (put every one in 📰 முழு விவரம்): " + "; ".join(miss[:6]))
    try:      # owner 29 Oct: every known issue is checked here AND right before posting (research_free/known_issues.py)
        import known_issues
        seen = " ".join(p)
        found = known_issues.problems(d)
        if any(i in known_issues.BY_CODE for i, _ in found):      # owner 2 Jan: what the code puts right before posting needs no second writing
            left = [i for i, _ in known_issues.problems(known_issues.repair(d))]
            found = [x for x in found if x[0] not in known_issues.BY_CODE or x[0] in left]
        for iid, why in found:
            if why not in seen:
                p.append(f"known issue {iid}: {why} - rewrite so it does not happen again")
    except ImportError:
        pass
    return p
