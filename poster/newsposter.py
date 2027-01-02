"""News posters (owner 27-28 Dec): of the day's 30 news 15-20 are reels and the rest are portrait posters (1080x1440, 3:4) with every key point: 1 page for a simple news, else 2 or 3 airy ones (owner 29 Dec).

Everything hangs on ONE switch, config.json "news_poster": {"on": true/false}. Off = posting is exactly as before.
  decide(...) / wanted(...)          which news is a poster and why (the news this page's viewers watch most stay reels)
  day_plan(config)                   the day's limits (30 a day, evenly spaced) while the switch is on
  content(headline, caption, ...)    the poster's text: only sentences of the caption, which is already fact-checked. A free AI may shorten them;
                                     every line it writes is checked against ONE sentence of the caption (checked()), else the sentence itself is used
  render(content, outdir)            the page pictures (JPG); the look is in posterdesign.py"""
import base64, copy, datetime, html, json, os, re
from pathlib import Path

import posterdesign

HERE = Path(__file__).resolve().parent
FONT = HERE / "assets" / "fonts" / "AnekTamil.ttf"      # Google Fonts, OFL
W, H = 1080, 1440
DEFAULT_REEL_TOPICS = ("power_cut", "crime", "accident", "civic", "weather", "politics")      # only used while the page has no learned score yet
# a death, a missing person, a suicide, an attack or any other crime is never a poster - it stays a reel. Owner 30 Dec: smuggling, seizures, bribes, threats, a rape case and
# "missing" were not in this list and went out as posters, though such reels run about twice as far as others (missing people 10 times). A pest or a disease that attacks a crop is no crime
SENSITIVE = re.compile(r"உயிரிழ|பலி(?!பீட)|மரண|மறைவு|தற்கொலை|தீக்குளி|கொலை|சடலம்|மாயம்|காணாமல்|காணவில்லை|பலாத்கார|வன்கொடுமை|போக்சோ|பாலியல்|"
                       r"(?<!பூச்சி )(?<!பூச்சித் )(?<!நோய் )(?<!நோய்த் )(?<!புழு )(?<!புழுத் )தாக்(?:குதல்|கிய|கின|கப்பட்ட)|காயம்|படுகாய|கத்திக்?\s?குத்து|அரிவாள்|மிரட்ட(?:ல்|ிய)|தகராறு|"
                       r"கைது|திருட்டு|கொள்ளை|விபத்து|மோசடி|பறிப்பு|பறிமுதல்|கடத்தல்|(?<![\u0b80-\u0bff])(?<!காலம் )கடத்த|லஞ்ச|சிறைத்?\s?தண்டனை|ஆயுள்\s?தண்டனை|போதை|கஞ்சா")


# ---------------------------------------------------------------- the switch
def settings(config):
    c = (config or {}).get("news_poster") or {}
    v = os.environ.get("NEWS_POSTER", "")
    on = v == "1" if v in ("0", "1") else c.get("on") is True
    return dict(c, on=on, **ramp(c))


def ramp(c, today=None):
    """31 Dec: the first days after a stop - fewer news a day ({} = a normal day). The first day: news_poster.ramp.from or poster/started.json
    (written by the workflow "start posting again")"""
    r = c.get("ramp") or {}
    if not r.get("max"):
        return {}
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = today or datetime.datetime.now(ist).date()
    days = [str(r.get("from") or ""), os.environ.get("NEWS_RAMP_DAY", "")]      # the second: guard.started_day, also of another repository
    try:
        days.append(str(json.loads((HERE / "started.json").read_text(encoding="utf-8")).get("day") or ""))
    except Exception:
        pass
    for d in days:
        try:
            n = (today - datetime.date.fromisoformat(d)).days
        except ValueError:
            continue
        if 0 <= n < int(r.get("days", 4)):
            return {k: min(int(c[k]), int(r["max"])) for k in ("day_max", "hard_max") if c.get(k)}
    return {}


def on(config):
    return settings(config)["on"]


def pages(config):
    """the pages whose news may go out as posters (news_poster.pages, this repository's own district page); none when it is not set"""
    return tuple(settings(config).get("pages") or ())


def day_plan(config):
    """the config with the poster day's limits (news_poster.day_max news, a minimum gap, block quotas); the same object when the switch is off"""
    s = settings(config)
    if not s["on"]:
        return config
    c = copy.deepcopy(config)
    ts = c.setdefault("time_shape", {})
    for k in ("block_caps", "per_hour"):
        if s.get(k):
            ts[k] = s[k]
    if s.get("spacing_min"):
        c.setdefault("posting", {})["spacing_min"] = max(float(s["spacing_min"]), float(c.get("posting", {}).get("spacing_min", 0)))
    c.setdefault("topic_mix", {})["day_total"] = int(s.get("day_max", 30))
    if isinstance(c.get("lowcar"), dict):
        c["lowcar"]["on"] = False      # the low-interest news are posters now, not one evening carousel
    return c


_SLOGAN = re.compile(r"போதை(?:ப்\s?பொருள்|ப்பொருட்கள்)?\s*(?:இல்லா(?:த|மல்)?|விழிப்புணர்வு|ஒழிப்பு|எதிர்ப்பு)\S*")


def no_drug_slogan(headline):
    """the headline without 'போதைப்பொருள் இல்லாத …' / '… விழிப்புணர்வு': a sports or school event with that motto is no crime news (RN-727 went out as a reel).
    With an arrest, a seizure or a case in the headline nothing is taken out"""
    h = headline or ""
    return h if re.search(r"கைது|பறிமுதல்|வழக்கு|கடத்த|சிறை|போலீசில்", h) else _SLOGAN.sub("", h)


def sensitive(headline):
    return bool(SENSITIVE.search(headline or ""))


# owner 30 Dec ("which news suits a poster, which a reel, how to decide"). 35 days, 5,145 reels: a news of low interest reaches as many people as a poster as it does as a
# reel (0.90 / 0.97 of a normal reel), a news of high interest far more as a reel (4.8 / 3.4), and a reel is shared twice as often. So the learned score decides, and two
# groups of words lean on it: trouble of the public, animals, rescues and firsts (these reels often run far) - functions, meetings, temple events, sport, party news and
# prices (4 to 6 of 100 run far). Tested on six weeks of November and December: the reels keep 49.1% instead of 47.5% of the views of these news, in no week less.
# Jobs, exams and schemes do not lean: their reels do well too (2.9 times a normal reel on average).
STRONG = re.compile(r"அவதி|அச்சம்|தட்டுப்பாடு|அட்டகாச|சீர்கேடு|அபாய|தவிப்ப|ஆக்கிரமிப்பு|முறைகேடு|சர்ச்சை|பரபரப்பு|ஆச்சரிய|மீட்பு|முதன்முறை|முதல்முறை|சாதனை|நெகிழ்ச்சி|வைரல்|மர்ம|அதிசய|சிக்கிய|யானை|சிறுத்தை|புலி(?!ய)|கரடி|பாம்பு")
WEAK = re.compile(r"விழா(?!ழ)|கூட்டம்|பிறந்த ?நாள்|மாநாடு|கருத்தரங்கு|பாராட்டு|நிகழ்ச்சி|கொண்டாட்ட|பயிற்சி|கோவில்|கோயில்|பூஜை|தரிசன|பக்தர்|வழிபாடு|அபிஷேக|போட்டி|சாம்பியன்|பதக்கம்|திமுக|அதிமுக|பாஜக|காங்கிரஸ்|தவெக|கட்சி|தேர்தல்|அமைச்சர்|விலை|ஏலம்")
LEAN = .1


def lean(headline):
    """+ = more a reel, - = more a poster; it is added to the learned score"""
    h = headline or ""
    return LEAN if STRONG.search(h) else -LEAN if WEAK.search(h) else 0.0


def cut_score(rows, score, topic, share=.57, last=150, least=60):
    """the learned score from which a news is a reel, so that about `share` of this page's news are reels. rows = the page's own insights rows
    (poster/insights/history.json: caption, t); score / topic = research_free/learned.py. Tested on 7 pages, 6-26 Dec (~3,000 reels): with 57-60% reels
    the reels keep 79% of all views and 84% of the page's best news. None = not enough news measured yet."""
    heads = [str(r.get("caption") or "").split("\n")[0] for r in sorted(rows, key=lambda r: str(r.get("t")))]
    heads = [h for h in heads if h and not re.search(r"ராசி\s?பலன்|தங்கம்? (?:விலை|வெள்ளி)|தங்க விலை", h)][-last:]
    if len(heads) < least:
        return None
    rest = sorted((score(h) or 0) + lean(h) for h in heads if not sensitive(h) and topic(h) != "power_cut")
    forced = 1 - len(rest) / len(heads)      # deaths, arrests, power cuts are always reels
    want = min(1, max(0, (share - forced) / max(.01, 1 - forced)))
    return rest[min(len(rest) - 1, int(len(rest) * (1 - want)))] if rest else None


def decide(headline, topic, config, blocked=False, score=None, cut=None, today=(0, 0)):
    """(is this news a poster?, why). `blocked`: urgent / power cut / must-go / the owner's own choice - always a reel, like deaths, arrests and accidents.
    The other news: the ones this page's viewers are likely to watch (learned score + lean >= cut) are reels, the rest are posters.
    today = (reels, posters) already posted today: never more than reel_max reels or poster_max posters of these news"""
    s = settings(config)
    if not s["on"]:
        return False, "the posters are switched off"
    if blocked or sensitive(headline) or topic == "power_cut":
        return False, "urgent, must-go, crime, accident, death or power cut: always a reel"
    reels, posters = today
    if reels >= int(s.get("reel_max", 20)):
        return True, f"the day's {reels} reels are made"
    if posters >= int(s.get("poster_max", 15)):
        return False, f"the day's {posters} posters are made"
    if score is None or cut is None:
        return topic not in (s.get("reel_topics") or DEFAULT_REEL_TOPICS), f"by its topic {topic} (no learned score yet)"
    k = lean(headline)
    return score + k < cut, f"interest {score:.2f}{f' {k:+.1f} for its kind' if k else ''}, a reel from {cut:.2f}"


def wanted(*a, **k):
    return decide(*a, **k)[0]


# ---------------------------------------------------------------- the text
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2139\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200d\u20e3]+")
_ABBR = {"ரூ", "கி.மீ", "கி", "மீ", "டி", "எஸ்", "பி", "கே", "ஆர்", "எம்", "என்", "ஜி", "வி", "சி", "ஏ", "எல்", "எஃப்", "எப்", "ஜே", "இ", "ஐ", "ஓ", "யு", "டாக்டர்", "பேரா", "திரு", "ஜன", "பிப்",
         "ஏப்", "ஆக", "செப்", "அக்", "நவ", "டிச", "எண்", "நெ", "பு", "Dr", "Rs", "No"}
UNIT = r"(?:கோடியே|கோடி|லட்சம்|லட்சத்து|ஆயிரம்|ஆயிரத்து|கி\.?மீ\.?|மீட்டர்|ஏக்கர்|ஹெக்டேர்|பேருக்கு|பேர்|நாட்கள்|மாதங்கள்|ஆண்டுகள்|வயது|நிமிடங்கள்|நிமிடம்|மணி நேரம்|ஆம் தேதி|சதவீதம்|டன்|கிலோ|லிட்டர்|கன அடி|மணி|வழி|வது|ஆவது)"
MONTH = r"(?:ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே(?![\u0b80-\u0bff])|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்)"
HOT = re.compile(rf"(?:(?:ரூ\.?|₹)\s?\d[\d,.]*\d?(?:\s?{UNIT})*|{MONTH}\s\d{{1,2}}(?:,\s?\d{{4}})?|\d[\d,.:/]*(?:[-–]\d+)?(?:[-\s]?{UNIT})?)")
NOT = re.compile(r"இல்லை|வில்லை|அல்ல\b|அல்ல(?=[\s.,]|$)|கூடாது|முடியாது|மறுப்பு|மறுத்|ரத்து|தடை|இல்லாத|இன்றி|நிறுத்த")
SOFT = re.compile(r"கோரிக்கை|கோரி|வலியுறுத்|எதிர்பார்|திட்டமிட|உத்தேச|பரிசீல|வாய்ப்பு|குற்றச்சாட்|குற்றம்சாட்|புகார்|எனக் கூறப்படு|கூறப்படுகிற|தெரிகிறது|வேண்டும்|படும்|படலாம்|உள்ளது என|என்றார்|என்றும்|கூறினா|தெரிவித்")


_INITIAL = re.compile(r"[\u0b85-\u0bb9][\u0bbe-\u0bcd\u0bd7]*|[A-Z]")


def sentences(text):
    out, cur = [], ""
    for part in re.split(r"(?<=[.!?])\s+|\n+", text or ""):
        part = part.strip()
        if not part:
            continue
        cur = f"{cur} {part}".strip()
        last = cur.split()[-1]
        core = last.rstrip(".").split(".")[-1].strip("(\"'“‘")
        # owner 29 Dec (Namakkal RN-1576 'ஆட்சியர் லி | மதுபாலன்'): one single letter with a dot is the initial of a name
        if last.endswith(".") and (core in _ABBR or last.rstrip(".") in _ABBR or _INITIAL.fullmatch(core)) or re.fullmatch(r"\(?\d{1,2}[.)]", cur):      # "1." alone = the number of a list line
            continue
        out.append(cur)
        cur = ""
    return out + ([cur] if cur else [])


# 31 Dec: "📩 ... source link வேணுமா? LINK ... முழு விவரம் ..." is not the heading of the full text, and the source, LINK, correction, court and helpline lines are no points of the news
_SERVICE = ("📩", "✉", "⚖", "💙", "🔗", "📰 Source", "📰 இணையதள")


def _full_head(x):
    return "முழு விவரம்" in x and "வேணுமா" not in x


def _news_lines(caption):
    return [x.strip() for x in (caption or "").split("\n") if not x.strip().startswith(_SERVICE)]


def story(caption):
    """(headline line, [the sentences of the '📰 முழு விவரம்' part]) of a finished caption"""
    lines = _news_lines(caption)
    head = _EMOJI.sub("", next((x for x in lines if x), "")).strip(" :-–")
    body, inside = [], False
    for x in lines[1:]:
        if _full_head(x):
            inside = True
            continue
        if not inside:
            continue
        if x.startswith(("📍", "#", "உள்ளூர் செய்திகளுக்கு", "📌")) or (x and not re.search(r"[\u0b80-\u0bff]", x)):
            if body:
                break
            continue
        if x:
            body.append(_EMOJI.sub("", x).strip(" •-"))
    src = _times_together(lines, sentences("\n".join(body)))
    return head, (src + _only_on_top(lines, head, src) if src else src)


_DAYPART = r"(?:அதிகாலை|காலை|முற்பகல்|நண்பகல்|மதியம்|பிற்பகல்|மாலை|இரவு|நள்ளிரவு)"
_ONLY_TIME = re.compile(rf"(?:(?:{_DAYPART}|\d{{1,2}}(?:[.:]\d\d)?|மணி(?:க்கு)?|முதல்|வரை|மற்றும்)[\s,–-]*)+\.?")


def _times_together(lines, src):
    """bare time lines ('காலை 6 – 9 மணி') say nothing alone: they become one point behind the caption's own label ('தரிசன நேரம்:', RN-725)"""
    bare = [s for s in src if len(s) <= 60 and _nums(s) and re.search(_DAYPART + "|மணி", s) and _ONLY_TIME.fullmatch(s)]
    if not bare:
        return src
    label = next((m.group(1) for x in lines for m in [re.fullmatch(r"([^:]{0,30}நேரம்)\s*:", _EMOJI.sub("", x).strip())] if m), "நேரம்")
    at = src.index(bare[0])
    return [s for s in src[:at] if s not in bare] + [label + ": " + "; ".join(s.rstrip(".") for s in bare)] + [s for s in src[at:] if s not in bare]


_CALL = re.compile(r"அனுப்பு|\bSave\b|Follow|Share|பதிவிடுவோம்|பின்தொடர|கமெண்ட்|Comment|வைத்துக்கொள்ளுங்கள்|கவனத்திற்கு|^இடம்\s*:")


def _only_on_top(lines, head, src):
    """owner 27 Dec (all key points): the short lines above '📰 முழு விவரம்' mostly repeat the full text, but some facts stand only there (a phone number, a last date,
    the demand itself - RN-721 'மார்கழி மாதம் முழுவதும்'). Those sentences come too; calls to save / share, the place and the news date do not"""
    top = []
    for x in [x for x in lines if x][1:]:
        if _full_head(x):
            break
        if re.search(r"[\u0b80-\u0bff]", x) and not x.startswith(("📍", "#")):
            top.append(_EMOJI.sub("", x).strip(" •-–"))
    day, out = set(_nums(date_of("\n".join(lines)))), []
    for s in sentences("\n".join(top)):
        known = head + " " + " ".join(src + out)
        ws = [w for w in _words(s) if w not in _GLUE]
        new = [w for w in ws if not any(x.startswith(_stem(w)) for x in _words(known))]
        fresh = [n for n in _nums(s) if n not in _nums(known) and n not in day]
        if not _CALL.search(s) and len(ws) >= 3 and (fresh or (len(new) >= 3 and len(new) >= .3 * len(ws))):
            out.append(re.sub(r"^(?:எனவே|ஆகவே|மேலும்),?\s+", "", s))
    return out


_EN = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), "ஜனவரி பிப்ரவரி மார்ச் ஏப்ரல் மே ஜூன் ஜூலை ஆகஸ்ட் செப்டம்பர் அக்டோபர் நவம்பர் டிசம்பர்".split()))


def date_of(caption, fallback=""):
    """'27 டிசம்பர் 2026' of the caption's 📍 line"""
    for x in (caption or "").split("\n"):
        if x.strip().startswith("📍"):
            m = re.search(rf"\d{{1,2}}\s+{MONTH}\s+\d{{4}}", x)
            if m:
                return m.group(0)
            m = re.search(r"(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{4})", x)
            if m:
                return f"{m.group(1)} {_EN[m.group(2)]} {m.group(3)}"
    return fallback


def _words(t):
    return re.findall(r"[\u0b80-\u0bff]+|[A-Za-z]+", t or "")


def _nums(t):
    return [re.sub(r"[,.:/]+$", "", n) for n in re.findall(r"\d[\d,.:/]*", t or "")]


def _stem(w):
    return w.lower() if w.isascii() else w[:max(3, min(5, len(w) - 1))].rstrip("\u0bcd")


_GLUE = {"மற்றும்", "உள்ள", "முதல்", "வரை", "என", "என்று", "ஆக", "இதில்", "இது", "மேலும்", "தகவல்", "அறிவிப்பு", "விவரம்", "முக்கிய", "மூலம்", "அருகே", "உள்ளிட்ட", "நடந்தது", "நடைபெற்றது"}


def checked(line, src):
    """is this shortened line true to ONE of the caption's sentences? every number and (nearly) every word must stand in that sentence, and a 'not' / 'asked for' /
    'planned' of the sentence must not get lost"""
    ws = [w for w in _words(line) if w not in _GLUE]
    if not ws or len(line) > 130:
        return False
    for s in src:
        nums = _nums(s)
        if any(n not in nums for n in _nums(line)):
            continue
        hits = sum(1 for w in ws if any(x.startswith(_stem(w)) for x in (y.lower() if y.isascii() else y for y in _words(s))))
        if len(ws) - hits > (1 if len(ws) >= 6 else 0):
            continue
        if bool(NOT.search(s)) != bool(NOT.search(line)) or (SOFT.search(s) and not SOFT.search(line)):
            continue
        return True
    return False


ASK = """You shorten a Tamil news into the text of ONE Instagram poster. Use ONLY the numbered sentences given. Never add, guess, merge two sentences, or change a number, name, date or place.
Keep 'not', 'demanded', 'planned', 'said', 'expected' exactly as strong as in the sentence. Simple everyday Tamil, words copied from the sentence.
Return JSON {"points":[{"from":1,"text":"..."}],"sub":"...","big":{"value":"...","label":"..."},"figures":[{"value":"...","label":"..."}]}
points: one for EVERY sentence that has a fact (a long sentence gives two or three), 35-90 letters each, complete in itself, no full stop. Keep EVERY name (person, company, office), place, number and date of the sentence: leave out only filler words.
sub: one short line (at most 42 letters) with the second most important fact, copied from one sentence. big: the ONE number people will remember (for example value "ரூ.23.5 கோடி", label "புதிய பாலம்"),
label at most 22 letters from the same sentence; leave big out when no number matters.
figures: only when the news is about 2 or 3 amounts that a reader compares (old and new price, two dams and the total): each with its unit in value and what it counts in label
(at most 22 letters, words of the same sentence that stand beside that number). Never dates, years, ages or a rank; else an empty list."""


def _kept(short, s):
    """the share of a sentence's words that its short lines keep: under 60% the names and places are gone (RN-729: which hotel, where)"""
    ws = [w for w in _words(s) if w not in _GLUE]
    have = _words(short)
    return sum(1 for w in ws if any(x.startswith(_stem(w)) for x in have)) / max(1, len(ws))


def _head(t):
    """a dash between the two halves of a headline becomes ':' (it stood alone at a line's end, RN-729); a route 'திருச்சி - புதுக்கோட்டை' keeps it"""
    m = re.fullmatch(r"(.+?)\s+[-–—]\s+(.+)", t)
    if not m or ":" in t or re.search(r"\s[-–—]\s", m.group(2)) or re.search(r"ரயில்|ரெயில்|சாலை|இடையே|பேருந்து|பஸ்|விமான|வழி|மார்க்க", t):
        return t
    a, b = m.groups()
    if re.search(r"[\d?!]$|மணி$", a) or re.match(_DAYPART, b):      # 'காலை 10 - பிற்பகல் 3 மணி', a question
        return t
    return f"{a}: {b}" if len(a.split()) >= 3 and len(b.split()) >= 2 else t


def _short(s, limit=118):
    """a sentence as a point without AI: whole, or - when long - cut only at ';' or before a clause that stands alone; never in the middle"""
    s = s.strip().rstrip(".").strip()
    if len(s) <= limit:
        return [s]
    parts = [p.strip() for p in re.split(r";\s+", s) if p.strip()]
    return parts if len(parts) > 1 and all(len(p) > 18 for p in parts) else [s]


FACT = {"நாள்": "calendar", "தேதி": "calendar", "கடைசி நாள்": "calendar", "விண்ணப்பிக்க கடைசி நாள்": "calendar", "காலம்": "calendar", "நேரம்": "clock", "தரிசன நேரம்": "clock", "இடம்": "pin", "இடங்கள்": "pin",
        "வழித்தடம்": "road", "நிதி": "cash", "திட்ட மதிப்பீடு": "cash", "மதிப்பீடு": "cash", "கட்டணம்": "cash", "சம்பளம்": "cash", "தொடர்புக்கு": "phone", "வயது": "people", "தகுதி": "cap"}
MAIN_FACT = ("calendar", "clock", "cash", "phone")


def facts_of(caption, date="", place=""):
    """[(picture, label, value)] - at most 3 short facts the caption itself writes as 'label: value' above its full text. The news date alone is no fact of the news"""
    out = []
    for x in (caption or "").split("முழு விவரம்")[0].split("\n")[1:]:
        m = re.fullmatch(r"([^:]{2,26}?)\s*:\s*(.{2,44}?)\.?", _EMOJI.sub("", x).strip(" •-–"))
        if not m or m.group(1).strip() not in FACT:
            continue
        a, v = m.group(1).strip(), m.group(2).strip()
        if FACT[a] == "calendar" and (re.fullmatch(rf"(?:\d{{1,2}}\s+{MONTH}|{MONTH}\s+\d{{1,2}}),?\s+\d{{4}}", v) or (date and set(_nums(v)) <= set(_nums(date)) and not re.search(r"முதல்|வரை|அமல்", v))):
            continue
        if FACT[a] == "pin" and (v == place or len(v) > 34):
            continue
        out.append((FACT[a], a, v))
    out = out[:3]
    return out if any(i in MAIN_FACT for i, _, _ in out) else []


_BADGE = re.compile(r"(?<![\d.,/-])(ரூ\.?\s?|₹\s?)?(\d+(?:,\d+)*(?:\.\d+)?)\s?(கோடி|லட்ச|ஆயிர|ஏக்கர|கி\.?\s?மீ|சதவீத|டன்|அடி(?![\u0b80-\u0bff])|பேர(?=்|ு)|நாட்கள|இடங்கள|பணியிடங்கள|மாவட்டங்கள|மண்டலங்கள|%)?")
_UNIT_NAME = {"கோடி": "கோடி", "லட்ச": "லட்சம்", "ஆயிர": "ஆயிரம்", "ஏக்கர": "ஏக்கர்", "சதவீத": "சதவீதம்", "டன்": "டன்", "அடி": "அடி", "பேர": "பேர்", "நாட்கள": "நாட்கள்", "இடங்கள": "இடங்கள்",
              "பணியிடங்கள": "பணியிடங்கள்", "மாவட்டங்கள": "மாவட்டங்கள்", "மண்டலங்கள": "மண்டலங்கள்", "%": "%"}


def _says_something(value, label=""):
    """owner 30 Dec: '3', '17', '2027' or '142-ஆம்' alone stood big on a poster and told nothing. A big number needs money, a unit or a label; never a year, a date or a rank"""
    v = (value or "").strip()
    if not _nums(v) or re.search(MONTH, v) or re.fullmatch(r"(?:19|20)\d\d", v) or re.search(r"\d\s?-?\s?(?:ஆம்|ஆவது|வது|ம்)(?![\u0b80-\u0bff])", v):
        return False
    if re.search(rf"ரூ|₹|%|\d\s?{UNIT}", v):
        return True
    return bool(label) and not re.fullmatch(r"\d", v)


def _beside(value, label, s):
    """does the label belong to THIS number? its words stand nearer to it in the sentence than to any other number ('ஆழியாறு அணையில் 7.25, சோலையாறு அணையில் 12.3')"""
    mine, at = _nums(value), [(m.start(), m.end(), re.sub(r"[,.:/]+$", "", m.group())) for m in re.finditer(r"\d[\d,.:/]*", s)]
    words = [m for w in _words(label) for m in re.finditer(re.escape(_stem(w)) + r"[\u0b80-\u0bff]*", s)]

    def gap(n):
        """letters between the number and the nearest label word; a comma between them = another part of the sentence"""
        return min((max(w.start() - n[1], n[0] - w.end(), 0) + (30 if re.search(r"[,;]\s", s[min(w.end(), n[1] - 1):max(w.start(), n[0])]) else 0) for w in words), default=999)
    own, other = [gap(n) for n in at if n[2] in mine], [gap(n) for n in at if n[2] not in mine]
    return bool(own) and bool(words) and (not other or min(own) < min(other))


def badge_of(head, big=None):
    """THE number of the news: the AI's checked one, else a sum / a count the headline itself has (never a year, a date or a clock time)"""
    if big and _says_something(big["value"], big["label"]):
        return big["value"], big["label"]
    for m in _BADGE.finditer(head or ""):
        money, num, unit = m.group(1), m.group(2), m.group(3)
        after = (head or "")[m.end():]
        if not (money or unit) or re.match(r"[\u0b80-\u0bff]*த்து\s*\d|[.,:/]\d", after) or (money and not unit and re.match(r"\d", after)):
            continue      # 'ரூ.5 ஆயிரத்து 500' is not 5 thousand: no big number rather than a wrong one
        name = "கி.மீ" if (unit or "").startswith("கி") else _UNIT_NAME.get(unit or "", "")
        return (("ரூ." if money else "") + num + (" " + name if name else "")).replace(" %", "%"), ""
    return None


_LABELLED = re.compile(r"[^:\d]{2,26}:\s*(.+)")


def content(headline, caption, place="", date="", sid="", cat="", topic="", ask=None, page="trichy", paper=""):
    head, src = story(caption)
    head = _head(head if 12 <= len(head) <= 120 else (headline or head))
    if len(src) < 2:
        raise ValueError("the caption has no full news text for a poster")
    pts, sub, big, how, figures = [], "", None, "sentences", []
    if ask:
        try:
            got = ask(ASK, "HEADLINE: " + head + "\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(src, 1)))
            got = got[0] if isinstance(got, tuple) else got
            by = {}
            for p in got.get("points") or []:
                k, t = int(p.get("from") or 0), str(p.get("text") or "").strip().rstrip(".").strip()
                if 1 <= k <= len(src) and checked(t, [src[k - 1]]):
                    by.setdefault(k, []).append(t)
            for k, s in enumerate(src, 1):      # a sentence without a good short line stands in full: no key point is lost
                t = by.get(k)
                lost = t and ([n for n in _nums(s) if n not in _nums(" ".join(t))] or _kept(" ".join(t), s) < .6)
                pts += t if t and not lost else _short(s)
            how = f"AI {len(by)}/{len(src)}"
            t = str(got.get("sub") or "").strip().rstrip(".")
            sub = t if 8 <= len(t) <= 46 and checked(t, src) else ""
            def number(b, longest):
                """(value, label) when all of it stands in ONE sentence of the caption, the label beside its number; else None"""
                v, l = str((b or {}).get("value") or "").strip(), str((b or {}).get("label") or "").strip()
                if not (_nums(v) and 2 <= len(l) <= longest and len(v) <= 18):
                    return None
                return (v, l) if any(all(n in _nums(s) for n in _nums(v)) and all(any(x.startswith(_stem(w)) for x in _words(s)) for w in _words(v + " " + l)) and _beside(v, l, s) for s in src) else None
            b = number(got.get("big"), 26)
            big = {"value": b[0], "label": b[1]} if b else None
            for x in (got.get("figures") or [])[:3]:
                x = number(x, 24)
                if x and _says_something(*x) and x[0] not in [v for v, _ in figures] and x[1] not in [l for _, l in figures]:
                    figures.append(x)
        except Exception as e:
            print("poster text: the free AI did not help, the caption's own sentences are used:", str(e)[:120])
            pts, sub, big, how, figures = [], "", None, "sentences", []
    if not pts:
        pts = [p for s in src for p in _short(s)]
    if big and re.match(r"மணி(?!\s?நேர)", re.sub(r"^[\d\s.:,–-]+", "", big["value"] + " " + big["label"])):
        big = None      # a clock time is no big number
    # "நிகழ்வின் முக்கிய அம்சங்கள்:" alone says nothing; "இந்த தகவலை அனுப்புங்கள்" is no fact of the news (the last page has its own share line)
    pts = [p for p in pts if not p.rstrip().endswith(":") and not (not _nums(p) and re.search(r"(?:தகவல|செய்தி|விவர)\S*\s.*(?:அனுப்புங்கள்|பகிருங்கள்|பகிரவும்)|(?:தகவல|செய்தி)\S*\s+(?:அனுப்புங்கள்|பகிருங்கள்)", p))] or pts
    def says(q, p):
        """q already has the numbers and (nearly) all words of p"""
        ws = [w for w in _words(p) if w not in _GLUE]
        return set(_nums(p)) <= set(_nums(q)) and sum(1 for w in ws if any(x.startswith(_stem(w)) for x in _words(q))) >= .9 * len(ws)
    facts = facts_of(caption, date, place)
    full = [p for p in pts if not _LABELLED.fullmatch(p)]

    def told(p):
        """a line 'label: value' whose value stands in the headline, in a full point or on a fact card of page 1"""
        m = _LABELLED.fullmatch(p)
        return bool(m) and any(says(q, m.group(1)) for q in [head] + full + [v for _, _, v in facts])
    seen, out = set(), []
    for p in pts:
        if p not in seen and not told(p) and not any(says(q, p) for q in out):      # the short "key points" at a caption's end repeat its sentences
            seen.add(p)
            out.append(p)
    if sub and says(head, sub):      # owner 29 Dec: the strip under the headline said the headline again
        sub = ""
    if len(out) > 3 and (says(head, out[0]) or len(out[0].split()) > 4 and says(head, out[0].rsplit(" ", 1)[0])):      # and so did the first point (its last word is only the verb)
        out = out[1:]
        if len(out) > 1 and not _nums(out[0]) and re.search(r"(?<![\u0b80-\u0bff])(?:இதனை|இதை|இத்தகவலை|இந்த தகவலை)\s+\S*(?:தெரிவித்|அறிவித்|கூறி)\S*(?:\s\S+)?$", out[0]):
            out = out[1:] + out[:1]      # 'the officer said this' says nothing before the news itself
    out = [re.sub(rf"(?:நேற்று முன்தினம்|நேற்று|இன்று|நாளை)\s*\(({MONTH}\s\d{{1,2}})\)", r"\1", p) for p in out]      # the date alone: 'yesterday' is wrong a day later
    n = int(re.sub(r"\D", "", str(sid)) or 0)
    c = {"id": sid, "head": head, "points": out, "sub": sub, "big": big, "place": place, "date": date, "n": n, "how": how, "page": page, "paper": paper,
         "scene": scene_of(head + " " + cat, topic), "facts": facts, "badge": badge_of(head, big), "figures": figures if len(figures) >= 2 else []}
    c["layout"] = posterdesign.layout_of(head, out, c["scene"], c["badge"], c["facts"], c["figures"])
    return c


# ---------------------------------------------------------------- the subject of the news (its colours: posterdesign.SUBJECT)
SCENES = [      # first match wins: (subject, words)
    ("jobs", r"காலிப்\s?பணி|பணியிட|வேலை\s?வாய்ப்பு|ஆட்சேர்ப்பு"), ("road", r"போக்குவரத்து (?:மாற்ற|தடை|நெரிசல்|பாதிப்பு)"), ("bridge", r"பாலம் (?:சீரமைப்பு|மூட|பணி|இடிந்)"), ("farm", "வறட்சி"),      # the news itself, not a word beside it
    ("temple", "கோயில்|கோவில்|ஸ்ரீரங்க|பக்தர்|ஆன்மிக|தரிசன|மார்கழி|ஏகாதசி|உற்சவ|கும்பாபிஷேக|தேரோட்ட|ஆண்டாள்|அம்மன்|திருவிழா|சுவாமி|பெருமாள்|தேவாலய|மசூதி|தர்கா|கிறிஸ்துமஸ்"),
    ("bridge", "மேம்பால|உயர்மட்ட"), ("train", "ரயில்"), ("plane", "விமான"), ("bus", "பேருந்து|பஸ்|பயணிகள்|கட்டண"),
    ("water", "குடிநீர்|தண்ணீர்|காவிரி|கொள்ளிட|அணை|வாய்க்கால்|ஏரி|குளம்|ஆழ்துளை|கழிவுநீர்|பாசன|நீர்"),
    ("weather", "மழை(?! ?இல்ல|க்கால|யின்றி| ?இன்றி|யில்லா| ?பொய்)|புயல்|வானிலை|வெயில்|பனி|வெப்ப"),
    ("farm", "விவசாய|நெல்|நெற்|பயிர்|வேளாண்|உழவ|வாழை|காய்கறி|கரும்பு|கால்நடை|மாடு|ஆடு|கோழி|முட்டை|பால்|சாகுபடி|தேங்காய்"),
    ("bridge", "மேம்பால|பாலம்|உயர்மட்ட"), ("road", "சாலை|நெடுஞ்சாலை|போக்குவரத்து|சிக்னல்|வாகன"),
    ("hospital", "மருத்துவ|சுகாதார|நோய்|காய்ச்சல்|தடுப்பூசி|ரத்த"),
    ("sports", "கபடி|கிரிக்கெட்|போட்டி|விளையாட்டு|சாம்பியன்|கால்பந்து|மாரத்தான்|பதக்க"),
    ("jobs", "வேலைவாய்ப்பு|வேலை|பணியிட|ஆட்சேர்ப்பு|முகாம்"),
    ("school", "பள்ளி|கல்லூரி|மாணவ|கல்வி|தேர்வு|பல்கலை|ஆசிரிய|பயிற்சி"),
    ("money", "தங்கம்|விலை|கடன்|வங்கி|நிதி|வரி|மானிய|உதவித்தொகை|ரேஷன்|பரிசு"),
    ("event", "இசை|கச்சேரி|நிகழ்ச்சி|மாநாடு|கண்காட்சி|புத்தக|கலை|புத்தாண்டு|பொங்கல்|தீபாவளி"),
    ("govt", "ஆட்சியர்|மாநகராட்சி|நகராட்சி|ஊராட்சி|அரசு|நீதிமன்ற|மனு|குறைதீர்|தாலுகா|அமைச்சர்|ஆணையர்"),
]
TOPIC_SCENE = {"temple": "temple", "poultry_agri": "farm", "education": "school", "jobs": "jobs", "weather": "weather", "sports_culture": "event", "civic": "city"}


_SCENES = [(k, re.compile(posterdesign.forms(w))) for k, w in SCENES]


def scene_of(text, topic=""):
    return next((k for k, w in _SCENES if w.search(text or "")), TOPIC_SCENE.get(topic, "city"))


def split_head(t, limit=25):
    """the headline in 2-4 lines of similar length; a ':' / ';' ends a line where it can"""
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"^(திருச்சி|தமிழகம்|தமிழ்நாடு):\s*", r"\1: ", t)
    ws = t.split(" ")
    want = min(4, max(2, -(-len(t) // limit)))
    want = min(want, len(ws))
    best = None

    def go(i, k, lines):
        nonlocal best
        if k == 1:
            ls = lines + [" ".join(ws[i:])]
            cost = max(len(x) for x in ls) * 3 + sum(abs(len(x) - len(t) / want) for x in ls)
            cost -= sum(9 for x in ls[:-1] if x.endswith((":", ";", ",")))
            cost += sum(30 for x in ls if re.match(rf"^(?:{UNIT})\b|^[-–]", x) or re.search(r"(?:ரூ\.?|\d)$", x)) + sum(6 for x in ls if len(x) < 7)
            cost += sum(45 for x in ls if re.search(r"[:;] ", x))
            cost += sum(60 for x, y in zip(ls, ls[1:]) if re.search(rf"(?:{MONTH})$", x) and re.match(r"\d", y))      # 'ஜனவரி 1-ல்' stays on one line
            if best is None or cost < best[0]:
                best = (cost, ls)
            return
        for j in range(i + 1, len(ws) - k + 2):
            go(j, k - 1, lines + [" ".join(ws[i:j])])
    go(0, want, [])
    return [x.rstrip(";,").strip() for x in best[1]]      # a ":" stays (who said it)


def _hot(t, cls="hot"):
    t = re.sub(r"(?<=\d)[ -](?=\d{3,}(?!\d*[%.,]))", "\u00a0", t) if re.search(r"(?<!\d)(?:1800|0\d{2,4}|[6-9]\d{4})[ -]\d{3}", t) else t      # 31 Dec: a phone number is never broken over two lines
    out, last = "", 0
    for m in HOT.finditer(t):
        if m.start() < last:
            continue
        end = m.end()      # the whole word is coloured: '3.8 கிலோமீட்டர்', '50 பேருக்கும்'
        while "\u0b80" <= t[end - 1] <= "\u0bff" and "\u0b80" <= t[end:end + 1] <= "\u0bff":
            end += 1
        out += html.escape(t[last:m.start()]) + f'<b class="{cls}">{html.escape(t[m.start():end])}</b>'
        last = end
    return out + html.escape(t[last:])


def splits(points, most=4):
    """ways to share the points over pages, in the order they are tried: one page, two, three, four (never a dropped point)"""
    size = lambda ps: sum(1.4 + len(p) / 46 for p in ps)
    out, tot = [[points]], size(points)
    for n in range(2, min(most, len(points)) + 1):
        opts = []

        def go(i, k, acc):
            if k == 1:
                opts.append(acc + [points[i:]])
                return
            for j in range(i + 1, len(points) - k + 2):
                go(j, k - 1, acc + [points[i:j]])
        go(0, n, [])
        ways = []
        for first in (.8, .4):      # page 1 also carries the picture and the big headline: a little less text there, or much less
            share = [tot * (first if k == 0 else 1) / (n - 1 + first) for k in range(n)]
            ways += sorted(opts, key=lambda c: sum((size(x) - y) ** 2 for x, y in zip(c, share)))[:3]
        out += [c for i, c in enumerate(ways) if c not in ways[:i]]
    return out


def _logo(page):
    f = HERE.parent / "kit" / f"logo_{page}.png"
    return "data:image/png;base64," + base64.b64encode(f.read_bytes()).decode()


def photo(path, w=1080):
    """(data address, where the subject stands from top 0-100) of the news picture; the tall reel picture is cut around the part with the most detail"""
    import io
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB")
    if min(im.size) < 400:
        raise ValueError("picture too small")
    g = im.convert("L").resize((54, max(20, round(54 * im.height / im.width)))).filter(ImageFilter.FIND_EDGES)
    rows = [sum(g.getpixel((x, y)) for x in range(3, 51)) for y in range(2, g.height - 2)]
    win = max(6, round(len(rows) * .36))
    mid = lambda y: 1 - .55 * abs((y + win / 2) / len(rows) - .44)      # the middle-upper part counts more: a reel's picture keeps its subject there
    best = max(range(len(rows) - win + 1), key=lambda y: sum(rows[y:y + win]) * mid(y))
    oy = round(100 * best / max(1, len(rows) - win))
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if im.width > w else im
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode(), max(8, min(70, oy))


# the owner's own topic pictures (3:2, made with AI): the photo of a poster whose news got no picture; never for reels. First match wins; no fire, crime, accident here
TOPIC_URL = "https://raw.githubusercontent.com/news360-tn/trichy360-autopost/main/poster/topic/"      # the files stand in the Trichy repository, for all pages
TOPIC_PICS = (
    (r"நீதிமன்ற|(?<![\u0b80-\u0bff])கோர்ட்|ஐகோர்ட்|ஹைகோர்ட்|தீர்ப்பு", "court_01 court_02 court_03 court_04"),
    ("ரேஷன்|குடும்ப அட்டை|அரிசி வழங்", "welfare_01"),
    (r"மின்\s?(?:வாரிய|இணைப்பு|கட்டண|கம்ப|மாற்றி)|மின்சார|ஸ்மார்ட் மீட்டர்|டிரான்ஸ்பார்மர்", "power_01 power_03 power_04"),
    (r"வேலை\s?வாய்ப்பு|பணியிட|காலிப்\s?பணி|ஆட்சேர்ப்பு|டிஎன்பிஎஸ்சி|குரூப்\s?-?\s?\d", "jobs_01 jobs_02 jobs_03 jobs_04"),
    ("கோயில்|கோவில்|தரிசன|பக்தர்|கும்பாபிஷேக", "temple_01 temple_02 temple_04 temple_03"),
    ("கிரிக்கெட்", "sports_01"), ("விளையாட்டு|போட்டி|சாம்பியன்|பதக்க|கோப்பை", "sports_03 sports_02 sports_04"),
    ("ரயில்", "transport_03"), ("மேம்பால|பாலம்|பாலத்த|நெடுஞ்சாலை", "transport_02 transport_04"), ("குண்டும் குழி|சாலை சேத|பள்ளம்", "civic_01"), ("சாலை|போக்குவரத்து|வாகன", "transport_04 transport_02"),
    ("குடிநீர்|தண்ணீர் தட்டுப்பாடு", "civic_02"), ("குப்பை|கழிவு", "civic_03 environment_02"), ("மரக்கன்று|மரம் நட|மரங்கள்", "environment_04 environment_01"),
    (r"வெயில்|வெப்ப|வறட்சி|மழை ?(?:யின்றி|இன்றி|இல்லா|பொய்)|பயிர்\S* கருகி", "weather_04"), ("மழை(?! ?இல்ல|க்கால|யின்றி| ?இன்றி|யில்லா| ?பொய்)|புயல்|வானிலை|வெள்ள", "weather_01 weather_02 weather_03"),
    ("கால்வாய்|வாய்க்கால்|பாசன", "agriculture_04"), ("விவசாய|நெல்|பயிர|சாகுபடி|வேளாண்|உழவ", "agriculture_01 agriculture_03 agriculture_02 agriculture_04"),
    ("தடுப்பூசி", "health_03"), ("மாத்திரை|மருந்து", "health_04"), ("மருத்துவ|சுகாதார|நோய்|காய்ச்சல்", "health_01 health_02"),
    ("தேர்வு", "jobs_01 education_01"), ("பள்ளி|கல்லூரி|மாணவ|கல்வி|பல்கலை", "education_01 education_02 education_04"),
    ("தங்கம்|நகை", "business_01"), ("காய்கறி|தக்காளி|வெங்காய|சந்தை", "business_02"), ("வியாபாரி|வணிக|கடைகள்", "business_04"),
    ("பொங்கல்|தீபாவளி|திருவிழா|பண்டிகை", "festival_01 festival_02 festival_03"), ("புத்தாண்டு", "festival_04"),
    ("திமுக|அதிமுக|தவெக|பாஜக|கட்சி|தேர்தல்|பொதுக்கூட்ட", "politics_01 politics_03 politics_02"),
    (r"கட்டட|கட்டுமான|கட்டிட|வீட்டு வசதி|வீடு கட்ட|ஆவாஸ்", "welfare_04"), (r"உதவித்\s?தொகை|நலத்திட்ட|உரிமைத்\s?தொகை|நிவாரண|ஓய்வூதிய", "welfare_03 welfare_02"),
    ("முகாம்|கூட்டம்", "welfare_02 government_03"), ("அரசு|ஆட்சியர்|கலெக்டர்|அமைச்சர்|மாநகராட்சி|நகராட்சி|அரசாணை", "government_01 government_02 government_03"),
)


def topic_picture(text, sid, folder):
    """the file of an owner's topic picture that suits this headline, by turns; None = no kind fits or the file cannot be read (the poster then stands without a photo)"""
    names = next((v.split() for k, v in TOPIC_PICS if re.search(posterdesign.forms(k), text or "")), None)
    if not names:
        return None
    name = names[int(re.sub(r"\D", "", str(sid))[-6:] or 0) % len(names)] + ".jpg"
    try:
        here = HERE / "topic" / name
        if here.exists():
            return here
        import requests
        import safeerr      # noqa: E402,F401 - errors without the token (public logs)
        r = requests.get(TOPIC_URL + name, timeout=20)
        r.raise_for_status()
        if r.content[:3] != b"\xff\xd8\xff":
            raise ValueError("not a picture")
        Path(folder).mkdir(parents=True, exist_ok=True)
        f = Path(folder) / ("topic_" + name)
        f.write_bytes(r.content)
        return f
    except Exception as e:
        print("topic picture not read:", str(e)[:120])
        return None


def faces(pic, w=540):
    """[(top, bottom, size), ...] of the faces in the picture, as parts of its height; [] = none, or no face finder on this computer (kit/face.onnx = YuNet, MIT licence)"""
    try:
        import io
        import cv2
        import numpy
        from PIL import Image
        im = Image.open(io.BytesIO(base64.b64decode(pic.split(",", 1)[1]))).convert("RGB")
        im = im.resize((w, round(im.height * w / im.width)))
        found = cv2.FaceDetectorYN.create(str(HERE.parent / "kit" / "face.onnx"), "", im.size, .6).detect(numpy.array(im)[:, :, ::-1].copy())[1]
        return [(float(f[1]) / im.height, float(f[1] + f[3]) / im.height, float(f[2] * f[3])) for f in (found if found is not None else [])]
    except Exception:
        return []


def strip_oy(pic, hero, found, oy, cover=40):
    """where the picture stands in a strip of this height (0-100 from the top): the heads stay whole and free of the logo line and the banner; without a face `oy`.
    cover = how much of the strip the headline hides at the bottom"""
    from PIL import Image
    import io
    if not found:
        return oy
    im = Image.open(io.BytesIO(base64.b64decode(pic.split(",", 1)[1])))
    h = im.height * W / im.width
    if h <= hero:
        return 50
    boxes = [((a - .3 * (b - a)) * h, (b + .1 * (b - a)) * h, s) for a, b, s in found]      # with the hair and the chin
    mid = lambda y: y + 60 + (hero - 60 - cover) / 2      # the middle of the part that is seen
    seen = lambda y: sum(s * max(0, min(b, y + hero - cover) - max(a, y + 8)) / (b - a) for a, b, s in boxes)
    big = max(boxes, key=lambda x: x[2])
    y = max(range(0, int(h - hero) + 1, 6), key=lambda y: (round(seen(y) / sum(x[2] for x in boxes), 2), -abs(mid(y) - (big[0] + big[1]) / 2)))
    return round(100 * y / (h - hero), 1)


BLANK = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'/%3E"      # stands for the logo while a layout is only measured
TOOLS = {"hot": _hot, "split_head": split_head, "logo": _logo}


SIMPLE = (420, 5)      # at most this many letters and points = a simple news: one page
ONE_PAGE = ((470, 40, 1), (420, 38, 1))      # its two-column page when the big design has no room: (picture height, smallest letters, headline size)
# the pages of every other news, airy first: 2 pages, 3 pages, then the same with a little smaller letters; a very long one gets 3 full pages
PAGES_SIZES = ((((690, 42, 1), (600, 41, 1), (500, 40, .92)), (2, 3)), (((600, 37, 1), (500, 36, .92)), (2, 3)), (((450, 32, .86), (380, 30, .78)), (3,)))


def _tall(pic):
    """an upright photo can fill the whole page"""
    if not pic:
        return False
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(base64.b64decode(pic.split(",", 1)[1])))
    return im.height >= 1.25 * im.width


def render(c, outdir, scale=1):
    """[jpg, ...] - 1 page for a simple news, else 2 or 3; raises when a text would not fit or would be too small to read (the caller then makes the usual reel)"""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    outdir = Path(outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    f, out = outdir / "poster.html", []
    exe = os.environ.get("CHROME_PATH")
    with sync_playwright() as pw:
        b = pw.chromium.launch(**({"executable_path": exe} if exe else {}))
        try:
            g = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
            bad = ["no points"]
            letters = sum(map(len, c["points"]))
            sizes = lambda n: ((690, 38, 1), (600, 37, 1), (520, 36, .94), (450, 36, .86), (400, 36, .8)) if n == 1 else ((690, 38, 1), (600, 36, 1), (500, 35, .92))      # picture height, smallest letters, headline size
            # owner 29 Dec: a SIMPLE news on one page; more text = 2 or 3 pages with big letters, never a crowded page ("very crowded on single post") and never a detail left out
            simple = letters <= SIMPLE[0] and len(c["points"]) <= SIMPLE[1]
            # a little text never goes to a third, nearly empty page while two pages hold it (30 Dec)
            steps = [(group, n) for group, some in PAGES_SIZES for n in ((2,) if letters <= SIMPLE[0] else some)] + ([(PAGES_SIZES[-1][0], 3)] if letters <= SIMPLE[0] else [])
            pages = [[(size, parts) for size in group for parts in splits(c["points"], 3) if len(parts) == n] for group, n in steps]
            # the designs that suit this news (posterdesign.designs); first every design on the airy pages, then the ways with smaller letters
            looks = posterdesign.designs(c["layout"], c["scene"], c["n"], c["points"], tall=_tall(c.get("pic")), simple=simple, recent=c.get("recent") or (), photo=bool(c.get("pic")),
                                         head=c["head"], number=bool(c.get("badge")) and len(c.get("figures") or ()) < 2)
            one = [(size, parts, look) for look in looks for size, parts in ([(size, [c["points"]]) for size in ONE_PAGE] if look[0] == "strip" else [(size, parts) for size in sizes(1)[:3] for parts in splits(c["points"], 1)])] if simple else []
            many = [x for x in looks if x[0] != "strip"]
            ways = one + [(size, parts, look) for step in pages for look in many[:3] for size, parts in step]
            found = faces(c["pic"]) if c.get("pic") else []
            css = f"<!doctype html><meta charset=utf-8><style>{posterdesign.CSS % FONT.as_uri()}</style>"

            def load(size, parts, look, draft, band=()):
                (hero, need, big), one = size, look[0] == "strip"
                kit = dict(TOOLS, logo=lambda p: BLANK) if draft else TOOLS
                d = dict(c, _no=0, draft=draft, headsize=big, band=band, design=look)
                if c.get("pic") and not draft:
                    # the height of the picture in this frame (a split page shows it 610 wide) and how much of it the headline hides
                    high, hidden = {"full": (1440, 1440 - hero + 170), "front": (hero - 230, 0), "head": (hero - 210, 0), "split": (round(hero * W / 610), 90), "lead": (hero, 210)}.get(look[0], (hero, 51))
                    d["oy"], d["oy_band"] = strip_oy(c["pic"], high, found, c.get("oy", 38), hidden), strip_oy(c["pic"], 330, found, c.get("oy", 38), 52)      # each strip shows its own part
                body = posterdesign.one_page(d, parts[0], hero, need, kit) if one else "".join(posterdesign.page_html(d, p, k, len(parts), hero, need, kit) for k, p in enumerate(parts))
                if draft and g.url.endswith("poster.html"):
                    g.evaluate("h=>{document.body.innerHTML=h}", body)
                else:
                    f.write_text(css + body, encoding="utf-8")
                    g.goto(f.as_uri())
                g.evaluate("()=>document.fonts.ready.then(()=>1)")
                return g.evaluate(posterdesign.FIT)
            for size, parts, look in ways:      # measured without the picture (fast), then drawn once in full
                bad = load(size, parts, look, True)
                if bad:
                    continue
                band = g.evaluate("()=>[...document.querySelectorAll('.p')].filter(p=>p.dataset.k!='0'&&+p.dataset.free>345).map(p=>+p.dataset.k)") if c.get("pic") else []
                bad = load(size, parts, look, False, band) if band else ["-"]
                if bad:
                    bad = load(size, parts, look, False)
                if not bad:
                    c["design"] = " ".join(x for x in look if x)      # kept with the post: the page's next posters look different
                    break
            if bad:
                raise RuntimeError("poster: " + "; ".join(bad))
            g.evaluate("()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>1)))")
            g.wait_for_timeout(300)
            for k, el in enumerate(g.query_selector_all(".p"), 1):
                png = outdir / f"poster{k}.png"
                el.screenshot(path=str(png))
                jpg = png.with_suffix(".jpg")
                Image.open(png).convert("RGB").save(jpg, "JPEG", quality=93, optimize=True)
                png.unlink()
                out.append(jpg)
        finally:
            b.close()
    return out
