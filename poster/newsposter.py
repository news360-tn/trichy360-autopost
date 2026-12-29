"""News posters (owner 27-28 Dec): of the day's 30 news 15-20 are reels and the rest are portrait posters (1080x1440, 3:4) with every key point: 1 page for a simple news, else 2 or 3 airy ones (owner 29 Dec).

Everything hangs on ONE switch, config.json "news_poster": {"on": true/false}. Off = posting is exactly as before.
  wanted(...)                        which news is a poster (the news this page's viewers watch most stay reels)
  day_plan(config)                   the day's limits (30 a day, evenly spaced) while the switch is on
  content(headline, caption, ...)    the poster's text: only sentences of the caption, which is already fact-checked. A free AI may shorten them;
                                     every line it writes is checked against ONE sentence of the caption (checked()), else the sentence itself is used
  render(content, outdir)            the page pictures (JPG); the look is in posterdesign.py"""
import base64, copy, functools, html, os, re
from pathlib import Path

import posterdesign

HERE = Path(__file__).resolve().parent
ICONS = HERE / "assets" / "icons3d"      # Microsoft Fluent Emoji 3D (MIT, LICENSE beside them)
FONT = HERE / "assets" / "fonts" / "AnekTamil.ttf"      # Google Fonts, OFL
W, H = 1080, 1440
DEFAULT_REEL_TOPICS = ("power_cut", "crime", "accident", "civic", "weather", "politics")      # only used while the page has no learned score yet
# a death, a missing child, a suicide or an attack is never shown on a colourful poster - it stays a reel
SENSITIVE = re.compile(r"உயிரிழ|பலி(?!பீட)|மரண|மறைவு|தற்கொலை|கொலை|சடலம்|மாயம்|பலாத்கார|போக்சோ|பாலியல்|தாக்குதல்|காயம்|படுகாய|கைது|திருட்டு|கொள்ளை|விபத்து|மோசடி|பறிப்பு|போதை|கஞ்சா")


# ---------------------------------------------------------------- the switch
def settings(config):
    c = (config or {}).get("news_poster") or {}
    v = os.environ.get("NEWS_POSTER", "")
    on = v == "1" if v in ("0", "1") else c.get("on") is True
    return dict(c, on=on)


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


def cut_score(rows, score, topic, share=.57, last=150):
    """the learned score from which a news is a reel, so that about `share` of this page's news are reels. rows = the page's own insights rows
    (poster/insights/history.json: caption, t); score / topic = research_free/learned.py. Tested on 7 pages, 6-26 Dec (~3,000 reels): with 57-60% reels
    the reels keep 79% of all views and 84% of the page's best news. None = not enough news measured yet."""
    heads = [str(r.get("caption") or "").split("\n")[0] for r in sorted(rows, key=lambda r: str(r.get("t")))]
    heads = [h for h in heads if h and not re.search(r"ராசி\s?பலன்|தங்கம்? (?:விலை|வெள்ளி)|தங்க விலை", h)][-last:]
    if len(heads) < 60:
        return None
    rest = sorted(score(h) or 0 for h in heads if not sensitive(h) and topic(h) != "power_cut")
    forced = 1 - len(rest) / len(heads)      # deaths, arrests, power cuts are always reels
    want = min(1, max(0, (share - forced) / max(.01, 1 - forced)))
    return rest[min(len(rest) - 1, int(len(rest) * (1 - want)))] if rest else None


def wanted(headline, topic, config, blocked=False, score=None, cut=None, today=(0, 0)):
    """is this news a poster? `blocked`: urgent / power cut / must-go / the owner's own choice - always a reel, like deaths, arrests and accidents.
    The other news: the ones this page's viewers are likely to watch (learned score >= cut) are reels, the rest are posters.
    today = (reels, posters) already posted today: never more than reel_max reels or poster_max posters of these news"""
    s = settings(config)
    if not s["on"] or blocked or sensitive(headline) or topic == "power_cut":
        return False
    reels, posters = today
    if reels >= int(s.get("reel_max", 20)):
        return True
    if posters >= int(s.get("poster_max", 15)):
        return False
    if score is None or cut is None:
        return topic not in (s.get("reel_topics") or DEFAULT_REEL_TOPICS)
    return score < cut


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


def story(caption):
    """(headline line, [the sentences of the '📰 முழு விவரம்' part]) of a finished caption"""
    lines = [x.strip() for x in (caption or "").split("\n")]
    head = _EMOJI.sub("", next((x for x in lines if x), "")).strip(" :-–")
    body, inside = [], False
    for x in lines[1:]:
        if "முழு விவரம்" in x:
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
        if "முழு விவரம்" in x:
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
Return JSON {"points":[{"from":1,"text":"..."}],"sub":"...","big":{"value":"...","label":"..."}}
points: one for EVERY sentence that has a fact (a long sentence gives two or three), 35-90 letters each, complete in itself, no full stop. Keep EVERY name (person, company, office), place, number and date of the sentence: leave out only filler words.
sub: one short line (at most 42 letters) with the second most important fact, copied from one sentence. big: the ONE number people will remember (for example value "ரூ.23.5 கோடி", label "புதிய பாலம்"),
label at most 22 letters from the same sentence; leave big out when no number matters."""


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


def badge_of(head, big=None):
    """THE number of the news for the sticker: the AI's checked one, else a sum / a count the headline itself has (never a year, a date or a clock time)"""
    if big:
        return big["value"], big["label"]
    for m in _BADGE.finditer(head or ""):
        money, num, unit = m.group(1), m.group(2), m.group(3)
        after = (head or "")[m.end():]
        if not (money or unit) or re.match(r"[\u0b80-\u0bff]*த்து\s*\d|[.,:/]\d", after) or (money and not unit and re.match(r"\d", after)):
            continue      # 'ரூ.5 ஆயிரத்து 500' is not 5 thousand: no sticker rather than a wrong number
        name = "கி.மீ" if (unit or "").startswith("கி") else _UNIT_NAME.get(unit or "", "")
        return (("ரூ." if money else "") + num + (" " + name if name else "")).replace(" %", "%"), ""
    return None


_LABELLED = re.compile(r"[^:\d]{2,26}:\s*(.+)")


def content(headline, caption, place="", date="", sid="", cat="", topic="", ask=None, page="trichy", paper=""):
    head, src = story(caption)
    head = _head(head if 12 <= len(head) <= 120 else (headline or head))
    if len(src) < 2:
        raise ValueError("the caption has no full news text for a poster")
    pts, sub, big, how = [], "", None, "sentences"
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
            b = got.get("big") or {}
            v, l = str(b.get("value") or "").strip(), str(b.get("label") or "").strip()
            if _nums(v) and 2 <= len(l) <= 26 and len(v) <= 18 and any(all(n in _nums(s) for n in _nums(v)) and all(any(x.startswith(_stem(w)) for x in _words(s)) for w in _words(v + " " + l)) for s in src):
                big = {"value": v, "label": l}
        except Exception as e:
            print("poster text: the free AI did not help, the caption's own sentences are used:", str(e)[:120])
            pts, sub, big, how = [], "", None, "sentences"
    if not pts:
        pts = [p for s in src for p in _short(s)]
    if big and re.match(r"மணி(?!\s?நேர)", re.sub(r"^[\d\s.:,–-]+", "", big["value"] + " " + big["label"])):
        big = None      # a clock time is no big number
    pts = [p for p in pts if not p.rstrip().endswith(":")] or pts      # "நிகழ்வின் முக்கிய அம்சங்கள்:" alone says nothing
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
    if len(out) > 3 and says(head, out[0]):      # and so did the first point
        out = out[1:]
    out = [re.sub(rf"(?:நேற்று முன்தினம்|நேற்று|இன்று|நாளை)\s*\(({MONTH}\s\d{{1,2}})\)", r"\1", p) for p in out]      # the date alone: 'yesterday' is wrong a day later
    n = int(re.sub(r"\D", "", str(sid)) or 0)
    c = {"id": sid, "head": head, "points": out, "sub": sub, "big": big, "place": place, "date": date, "n": n, "how": how, "page": page, "paper": paper,
         "scene": scene_of(head + " " + cat, topic), "facts": facts, "badge": badge_of(head, big)}
    c["layout"] = posterdesign.layout_of(head, out, c["scene"], c["badge"], c["facts"])
    return c


# ---------------------------------------------------------------- which picture, which colours
SCENES = [      # first match wins: (scene, words)
    ("jobs", r"காலிப்\s?பணி|பணியிட|வேலை\s?வாய்ப்பு|ஆட்சேர்ப்பு"), ("road", r"போக்குவரத்து (?:மாற்ற|தடை|நெரிசல்|பாதிப்பு)"), ("bridge", r"பாலம் (?:சீரமைப்பு|மூட|பணி|இடிந்)"), ("farm", "வறட்சி"),      # the news itself, not a word beside it
    ("temple", "கோயில்|கோவில்|ஸ்ரீரங்க|பக்தர்|ஆன்மிக|தரிசன|மார்கழி|ஏகாதசி|உற்சவ|கும்பாபிஷேக|தேரோட்ட|ஆண்டாள்|அம்மன்|திருவிழா|சுவாமி|பெருமாள்|தேவாலய|மசூதி|தர்கா|கிறிஸ்துமஸ்"),
    ("bridge", "மேம்பால|உயர்மட்ட"), ("train", "ரயில்"), ("plane", "விமான"), ("bus", "பேருந்து|பஸ்|பயணிகள்|கட்டண"),
    ("water", "குடிநீர்|தண்ணீர்|காவிரி|கொள்ளிட|அணை|வாய்க்கால்|ஏரி|குளம்|ஆழ்துளை|கழிவுநீர்|பாசன|நீர்"),
    ("weather", "மழை(?! ?இல்ல)|புயல்|வானிலை|வெயில்|பனி|வெப்ப"),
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


def scene_of(text, topic=""):
    return next((k for k, w in SCENES if re.search(w, text or "")), TOPIC_SCENE.get(topic, "city"))


# sky top, sky bottom, ground, big picture, left, right, small ones
SCENE = {
    "temple": ("#ff9a3d", "#ffe9b0", "hill", "temple", "lamp", "bell", ("lotus", "flower")), "train": ("#3f9bea", "#d8f0ff", "rail", "metro", "station", "clock", ("ticket",)),
    "plane": ("#2f86e0", "#d8f0ff", "city", "plane", "cloud", "bag", ("ticket",)), "bus": ("#3f9bea", "#e3f4ff", "road", "bus", "palm", "bag", ("ticket", "clock")),
    "water": ("#36a9dd", "#d6f6ff", "river", "tap", "tree", "drop", ("drop",)), "weather": ("#34507f", "#a9c4e2", "city", "storm", "umbrella", "thermo", ("drop",)),
    "farm": ("#4db1ea", "#eefbd6", "field", "tractor", "rice", "cow", ("sun", "plant")), "bridge": ("#3f8fe0", "#d9f0ff", "flyover", "crane", "", "truck", ("barrier",)),
    "road": ("#3f9bea", "#dff3ff", "road", "car", "palm", "truck", ("bike", "barrier")), "hospital": ("#54b9d8", "#e7fbff", "city", "hospital", "ambulance", "steth", ("pill",)),
    "sports": ("#5a52d5", "#ffd9a8", "field", "trophy", "medal", "runner", ("volley", "football")), "jobs": ("#3f7fe0", "#dfeaff", "city", "brief", "laptop", "clip", ("chart",)),
    "school": ("#49a2ea", "#e2f4ff", "field", "school", "cap", "book", ("pencil", "bag")), "money": ("#2f9c74", "#e2fbe0", "city", "money", "coin", "up", ("coin", "cash")),
    "event": ("#3b1d73", "#ff9fb0", "city", "mic", "music", "drum", ("sparkles", "party")), "govt": ("#4e9fe2", "#e8f5ff", "city", "govt", "scales", "clip", ("memo",)),
    "city": ("#3f97e6", "#e0f3ff", "hill", "city", "auto", "mega", ("tree",)),
}
ICON = [      # the picture beside a point: first match wins
    ("calendar", rf"தேதி|{MONTH}|ஆம் தேதி|நாளை|நாட்கள்|மாதங்கள்|காலக்கெடு|\d\d\.\d\d\.\d{{4}}"), ("clock", r"\d\s?மணி|மணி நேர|நிமிட"), ("cash", r"ரூ\.|₹|கோடி|லட்சம் ரூபாய்|நிதி|கட்டண|வருமான|மானிய"),
    ("scales", "நீதிமன்ற|நீதிபதி|வழக்கு"), ("metro", "ரயில்"), ("bus", "பேருந்து|பஸ்"), ("plane", "விமான"), ("temple", "கோயில்|கோவில்|ஆதீன"), ("lamp", "பக்தர்|தரிசன|பூஜை|வழிபா|சேவை"),
    ("rice", "நெல்|நெற்|பயிர்|சாகுபடி"), ("tractor", "விவசாய|வேளாண்|உழவ"), ("drop", "தண்ணீர்|குடிநீர்|பாசன|காவிரி|வாய்க்கால்|நீர்"), ("rain", "மழை|புயல்"), ("wrench", "பராமரிப்பு|பழுது|தொழில்நுட்ப"),
    ("crane", "பாலம்|கட்டுமான|பணிகள்|அமைக்க|கார்டர்"), ("road", "சாலை|நெடுஞ்சாலை|கி\\.?மீ"), ("hospital", "மருத்துவ|சிகிச்சை"), ("cap", "மாணவ|கல்லூரி|பல்கலை|பட்டதாரி|பட்டமளி"), ("school", "பள்ளி|ஆசிரிய|பயிற்சி"),
    ("trophy", "போட்டி|அணி|வெற்றி|கபடி|பரிசு"), ("music", "இசை(?!வு)|கச்சேரி|பாடல்|பாடகர|பாடின"), ("mic", "பேச|கூறினா|என்றார்|தெரிவித்|வலியுறுத்|கருத்து"), ("memo", "கோரி|மனு|தீர்மான|வேண்டும்"),
    ("doc", "அறிக்கை|திட்ட|டெண்டர்|ஒப்பந்த"), ("govt", "அரசு|துறை|மாநகராட்சி|ஆட்சியர்|அதிகாரி|அலுவலக"), ("people", "பேர்|மக்கள்|பயணிகள்|பொதுமக்கள்|பணியாளர்|தலைமை"), ("pin", "பகுதி|அருகே|இடத்தில்|நகர்"),
]


def icon_of(text, used=()):
    """the best fitting picture that this poster has not shown yet, else the first fitting one"""
    fit = [k for k, w in ICON if re.search(w, text)]
    return next((k for k in fit if k not in used), next((k for k in ("mega", "check", "star") if k not in used), fit[0] if fit else "check"))


@functools.lru_cache(None)
def _uri(name):
    return "data:image/png;base64," + base64.b64encode((ICONS / f"{name}.png").read_bytes()).decode()


# ---------------------------------------------------------------- the drawing
def _img(name, x, y, s, flip=False, op=1):
    return f'<image href="{_uri(name)}" x="0" y="0" width="{s}" height="{s}" opacity="{op}" filter="url(#sh)" transform="translate({x + (s if flip else 0)},{y}){" scale(-1,1)" if flip else ""}"/>'


def _gopuram(x, base, h, c, o=1):
    """a temple tower outline (the Trichy skyline)"""
    s, y, w = "", base, h * .62
    for k in range(7):
        t = h * (.2 - k * .017)
        s += f'<path d="M{x - w / 2:.0f} {y:.0f} L{x - w * .44:.0f} {y - t:.0f} H{x + w * .44:.0f} L{x + w / 2:.0f} {y:.0f}Z"/><rect x="{x - w * .47:.0f}" y="{y - t:.0f}" width="{w * .94:.0f}" height="{h * .02:.0f}" fill="#fff" opacity=".35"/>'
        y -= t
        w *= .83
    s += "".join(f'<circle cx="{x + d * w * .16:.0f}" cy="{y - h * .01:.0f}" r="{h * .02:.1f}"/>' for d in (-2, -1, 0, 1, 2))
    return f'<g fill="{c}" opacity="{o}">{s}</g>'


def scene(kind, n=0, h=600, fort=False):
    """the drawn picture for a news without a photo"""
    s1, s2, ground, main, left, right, small = SCENE[kind]
    dark = kind in ("weather", "event")
    g = 430      # the ground line
    far = "#ffffff" if dark else "#5f86a8"
    o = f'<defs><linearGradient id="sky" x2="0" y2="1"><stop offset="0" stop-color="{s1}"/><stop offset="1" stop-color="{s2}"/></linearGradient><filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="9" stdDeviation="8" flood-color="#00142e" flood-opacity=".38"/></filter><radialGradient id="sun"><stop offset="0" stop-color="#fffbe0"/><stop offset=".25" stop-color="#ffe985" stop-opacity=".95"/><stop offset="1" stop-color="#fff3b0" stop-opacity="0"/></radialGradient><linearGradient id="gr" x2="0" y2="1"><stop offset="0" stop-color="#93cf4c"/><stop offset="1" stop-color="#3f8d2c"/></linearGradient><linearGradient id="wa" x2="0" y2="1"><stop offset="0" stop-color="#7fdcf5"/><stop offset="1" stop-color="#1579b8"/></linearGradient><linearGradient id="rd" x2="0" y2="1"><stop offset="0" stop-color="#66707c"/><stop offset="1" stop-color="#2d333b"/></linearGradient></defs>'
    o += f'<rect width="{W}" height="{h}" fill="url(#sky)"/>'
    if not dark:
        o += f'<circle cx="{820 if n % 2 else 250}" cy="235" r="330" fill="url(#sun)"/>'
    for x, y, r in ((110, 190, 1), (520, 120, .8), (900, 210, 1.15)):
        o += f'<g fill="#fff" opacity="{.25 if dark else .8}" transform="translate({x},{y}) scale({r})"><ellipse rx="95" ry="23"/><circle cx="-34" cy="-14" r="28"/><circle cx="12" cy="-27" r="38"/><circle cx="52" cy="-9" r="24"/></g>'
    # skyline: temple towers, houses; the Rockfort hill only for Trichy
    if fort:
        o += f'<g opacity="{.28 if dark else .5}"><path d="M560 {g} C600 {g - 120} 680 {g - 190} 760 {g - 185} C850 {g - 180} 900 {g - 90} 960 {g}Z" fill="{far}"/><path d="M700 {g - 180} h120 v-26 h-22 v-20 h-20 v-22 h-36 v22 h-20 v20 h-22z" fill="{far}"/></g>'
    o += _gopuram(150, g + 4, 250, far, .3 if dark else .55) + _gopuram(1000, g + 4, 170, far, .25 if dark else .45)
    if ground == "city" or dark:
        for i, x in enumerate(range(-10, 1100, 74)):
            hh = 70 + (i * 53 + n * 17) % 95
            o += f'<g opacity=".8"><rect x="{x}" y="{g - hh}" width="66" height="{hh}" fill="{"#2a3b66" if dark else "#7fa6c6"}"/>' + "".join(f'<rect x="{x + 11 + c * 26}" y="{g - hh + 13 + r * 24}" width="15" height="12" fill="{"#ffdf7a" if (i + r + c) % 3 else "#cfe6f5"}"/>' for r in range(int(hh // 26)) for c in (0, 1)) + "</g>"
    low = h - g
    if ground == "river":
        o += f'<path d="M0 {g - 12} Q270 {g - 44} 540 {g - 14} T1080 {g - 16} V{h} H0Z" fill="url(#gr)"/><path d="M0 {g + 26} Q300 {g + 2} 560 {g + 26} T1080 {g + 20} V{h} H0Z" fill="url(#wa)"/>' + "".join(f'<path d="M{x} {y} q28 -11 56 0 t56 0" fill="none" stroke="#fff" stroke-width="4" opacity=".6"/>' for x, y in ((70, g + 58), (330, g + 80), (760, g + 56), (930, g + 86)))
    elif ground in ("field", "hill"):
        o += f'<path d="M0 {g - 6} Q300 {g - 56} 600 {g - 8} T1080 {g - 22} V{h} H0Z" fill="#a9d86a"/><path d="M0 {g + 16} Q540 {g - 30} 1080 {g + 16} V{h} H0Z" fill="url(#gr)"/>'
        if kind == "farm":
            o += "".join(f'<path d="M540 {g - 6} L{x} {h}" stroke="#2f7a25" stroke-width="7" opacity=".45"/>' for x in range(-900, 2100, 170))
    else:
        o += f'<rect y="{g - 14}" width="{W}" height="{low + 14}" fill="url(#gr)"/>'
        if ground == "rail":
            o += f'<rect y="{g + 22}" width="{W}" height="66" fill="#b59a7a"/>' + "".join(f'<rect x="{x}" y="{g + 30}" width="24" height="50" fill="#6b4a2e"/>' for x in range(0, 1080, 60)) + f'<rect y="{g + 36}" width="{W}" height="8" fill="#cfd8e0"/><rect y="{g + 64}" width="{W}" height="8" fill="#cfd8e0"/>'
        else:
            o += f'<rect y="{g + 14}" width="{W}" height="104" fill="url(#rd)"/><rect y="{g + 8}" width="{W}" height="9" fill="#f4f4f4"/>' + "".join(f'<rect x="{x}" y="{g + 8}" width="36" height="9" fill="#1d1d1d"/>' for x in range(0, 1080, 72)) + "".join(f'<rect x="{x}" y="{g + 60}" width="76" height="9" rx="4" fill="#ffe24a"/>' for x in range(-20, 1080, 140))
    if ground == "flyover":
        o += "".join(f'<path d="M{x} {g - 96} h64 l-14 26 v98 h-36 v-98z" fill="#9aa7b3"/><path d="M{x + 32} {g - 96} h32 l-14 26 v98 h-18z" fill="#7d8a96"/>' for x in (90, 380, 670, 960)) + f'<rect y="{g - 128}" width="{W}" height="36" fill="#cbd5dd"/><rect y="{g - 98}" width="{W}" height="9" fill="#8997a3"/><rect y="{g - 142}" width="{W}" height="14" fill="#eef3f6"/>'
        o += _img("bus", 90, g - 246, 120) + _img("car", 330, g - 214, 88) + _img("crane", 670, g - 290, 330) + _img("truck", 120, g - 22, 130) + _img("barrier", 540, g + 2, 96)
        return f'<svg class="scene" width="{W}" height="{h}" viewBox="0 0 {W} {h}">{o}</svg>'
    big = 330
    pos = (375, 345, 395)[n % 3]
    if main in ("plane", "storm"):
        o += _img(main, pos, g - 335, big)
    else:
        o += _img(main, pos, g - big + 46, big)
    if left:
        o += _img(left, 92, g - 168, 210, left in ("auto", "ambulance"))
    if right:
        o += _img(right, 778, g - 168, 210)
    for i, s in enumerate(small):
        o += _img(s, (268, 706)[i % 2] + (-10 if s in ("sun",) else 0), g - (330 if s in ("sun", "sparkles", "party") else 48), 104)
    return f'<svg class="scene" width="{W}" height="{h}" viewBox="0 0 {W} {h}">{o}</svg>'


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
    out, last = "", 0
    for m in HOT.finditer(t):
        out += html.escape(t[last:m.start()]) + f'<b class="{cls}">{html.escape(m.group(0))}</b>'
        last = m.end()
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
    ("நீதிமன்ற|ஐகோர்ட்|ஹைகோர்ட்|தீர்ப்பு", "court_01 court_02 court_03 court_04"),
    ("ரேஷன்|குடும்ப அட்டை|அரிசி வழங்", "welfare_01"),
    ("மின்\s?(?:வாரிய|இணைப்பு|கட்டண|கம்ப|மாற்றி)|மின்சார|ஸ்மார்ட் மீட்டர்|டிரான்ஸ்பார்மர்", "power_01 power_03 power_04"),
    ("வேலை\s?வாய்ப்பு|பணியிட|காலிப்\s?பணி|ஆட்சேர்ப்பு|டிஎன்பிஎஸ்சி|குரூப்\s?-?\s?\d", "jobs_01 jobs_02 jobs_03 jobs_04"),
    ("கோயில்|கோவில்|தரிசன|பக்தர்|கும்பாபிஷேக", "temple_01 temple_02 temple_04 temple_03"),
    ("கிரிக்கெட்", "sports_01"), ("விளையாட்டு|போட்டி|சாம்பியன்|பதக்க|கோப்பை", "sports_03 sports_02 sports_04"),
    ("ரயில்", "transport_03"), ("மேம்பால|பாலம்|பாலத்த|நெடுஞ்சாலை", "transport_02 transport_04"), ("குண்டும் குழி|சாலை சேத|பள்ளம்", "civic_01"), ("சாலை|போக்குவரத்து|வாகன", "transport_04 transport_02"),
    ("குடிநீர்|தண்ணீர் தட்டுப்பாடு", "civic_02"), ("குப்பை|கழிவு", "civic_03 environment_02"), ("மரக்கன்று|மரம் நட|மரங்கள்", "environment_04 environment_01"),
    ("வெயில்|வெப்ப", "weather_04"), ("மழை|புயல்|வானிலை|வெள்ள", "weather_01 weather_02 weather_03"),
    ("கால்வாய்|வாய்க்கால்|பாசன", "agriculture_04"), ("விவசாய|நெல்|பயிர|சாகுபடி|வேளாண்|உழவ", "agriculture_01 agriculture_03 agriculture_02 agriculture_04"),
    ("தடுப்பூசி", "health_03"), ("மாத்திரை|மருந்து", "health_04"), ("மருத்துவ|சுகாதார|நோய்|காய்ச்சல்", "health_01 health_02"),
    ("தேர்வு", "jobs_01 education_01"), ("பள்ளி|கல்லூரி|மாணவ|கல்வி|பல்கலை", "education_01 education_02 education_04"),
    ("தங்கம்|நகை", "business_01"), ("காய்கறி|தக்காளி|வெங்காய|சந்தை", "business_02"), ("வியாபாரி|வணிக|கடைகள்", "business_04"),
    ("பொங்கல்|தீபாவளி|திருவிழா|பண்டிகை", "festival_01 festival_02 festival_03"), ("புத்தாண்டு", "festival_04"),
    ("திமுக|அதிமுக|தவெக|பாஜக|கட்சி|தேர்தல்|பொதுக்கூட்ட", "politics_01 politics_03 politics_02"),
    ("கட்டட|கட்டுமான|கட்டிட|வீட்டு வசதி|வீடு கட்ட|ஆவாஸ்", "welfare_04"), ("உதவித்\s?தொகை|நலத்திட்ட|உரிமைத்\s?தொகை|நிவாரண|ஓய்வூதிய", "welfare_03 welfare_02"),
    ("முகாம்|கூட்டம்", "welfare_02 government_03"), ("அரசு|ஆட்சியர்|கலெக்டர்|அமைச்சர்|மாநகராட்சி|நகராட்சி|அரசாணை", "government_01 government_02 government_03"),
)


def topic_picture(text, sid, folder):
    """the file of an owner's topic picture that suits this headline, by turns; None = no kind fits or the file cannot be read (the drawn scene is used)"""
    names = next((v.split() for k, v in TOPIC_PICS if re.search(k, text or "")), None)
    if not names:
        return None
    name = names[int(re.sub(r"\D", "", str(sid))[-6:] or 0) % len(names)] + ".jpg"
    try:
        here = HERE / "topic" / name
        if here.exists():
            return here
        import requests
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


BLANK = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'/%3E"      # stands for an icon while a layout is only measured
def sign_of(kind, head):
    """the picture sign of a news without a number: its subject's (rain cloud, tractor, train ...), else what the headline speaks of"""
    return SCENE[kind][3] if kind in SCENE and kind != "city" else icon_of(head)


TOOLS = {"icon": _uri, "icon_of": icon_of, "sign_of": sign_of, "hot": _hot, "split_head": split_head, "logo": _logo}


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
    tools = dict(TOOLS, scene=lambda kind, n: scene(kind, n, fort=c["page"] == "trichy"))
    with sync_playwright() as pw:
        b = pw.chromium.launch(**({"executable_path": exe} if exe else {}))
        try:
            g = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
            bad = ["no points"]
            letters = sum(map(len, c["points"]))
            sizes = lambda n: ((690, 38, 1), (600, 37, 1), (520, 36, .94), (450, 36, .86), (400, 36, .8)) if n == 1 else ((690, 38, 1), (600, 36, 1), (500, 35, .92))      # picture height, smallest letters, headline size
            # owner 29 Dec: a SIMPLE news on one page; more text = 2 or 3 pages with big letters, never a crowded page ("very crowded on single post") and never a detail left out
            simple = letters <= SIMPLE[0] and len(c["points"]) <= SIMPLE[1]
            pages = [[(size, parts) for size in group for parts in splits(c["points"], 3) if len(parts) == n] for group, some in PAGES_SIZES for n in some]
            # the designs that suit this news (posterdesign.designs); first every design on the airy pages, then the ways with smaller letters
            looks = posterdesign.designs(c["layout"], c["scene"], c["n"], c["points"], tall=_tall(c.get("pic")), simple=simple, recent=c.get("recent") or (), photo=bool(c.get("pic")))
            one = [(size, parts, look) for look in looks for size, parts in ([(size, [c["points"]]) for size in ONE_PAGE] if look[0] == "strip" else [(size, parts) for size in sizes(1)[:3] for parts in splits(c["points"], 1)])] if simple else []
            many = [x for x in looks if x[0] != "strip"]
            ways = one + [(size, parts, look) for step in pages for look in many[:3] for size, parts in step]
            found = faces(c["pic"]) if c.get("pic") else []
            css = f"<!doctype html><meta charset=utf-8><style>{posterdesign.CSS % FONT.as_uri()}</style>"

            def load(size, parts, look, draft, band=()):
                (hero, need, big), one = size, look[0] == "strip"
                kit = dict(tools, icon=lambda k: BLANK, logo=lambda p: BLANK) if draft else tools
                d = dict(c, _used=[], _no=0, draft=draft, headsize=big, band=band, design=look)
                if c.get("pic") and not draft:
                    high, hidden = (1440, 1440 - hero + 170) if look[0] == "full" else (max(250, hero - 190), 20) if look[0] == "under" else (hero, 40 if one else 170)
                    d["oy"], d["oy_band"] = strip_oy(c["pic"], high, found, c.get("oy", 38), hidden), strip_oy(c["pic"], 330, found, c.get("oy", 38), 52)      # each strip shows its own part
                body = posterdesign.one_page(d, parts[0], hero, need, kit) if one else "".join(posterdesign.page_html(d, p, k, len(parts), hero, need, kit) for k, p in enumerate(parts))
                if draft and g.url.endswith("poster.html"):
                    g.evaluate("h=>{document.body.innerHTML=h}", body)
                else:
                    f.write_text(css + body, encoding="utf-8")
                    g.goto(f.as_uri())
                g.evaluate("()=>document.fonts.ready.then(()=>1)")
                return g.evaluate(posterdesign.FIT)
            for size, parts, look in ways:      # measured without the picture and the paint (fast), then drawn once in full
                bad = load(size, parts, look, True)
                if bad:
                    continue
                band = g.evaluate("()=>[...document.querySelectorAll('.p')].filter(p=>p.dataset.k!='0'&&+p.dataset.free>320).map(p=>+p.dataset.k)")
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
