"""News posters for Trichy 360 (owner 27 Dec): a news that is not reel news becomes a 1-2 page portrait poster (1080x1440, 3:4) - brush / ribbon
headline in white + yellow, icon rows with every key point, a scene drawn by code (no AI picture, no picture cost).

Everything hangs on ONE switch, config.json "news_poster": {"on": true/false}. Off = posting is exactly as before.
  wanted(row, cfg, topic, blocked)   which news is a poster
  day_plan(config)                   the day's limits (35 a day, evenly spaced) while the switch is on
  content(headline, caption, ...)    the poster's text: only sentences of the caption, which is already fact-checked. A free AI may shorten them;
                                     every line it writes is checked against ONE sentence of the caption (checked()), else the sentence itself is used
  render(content, outdir)            the page pictures (JPG)"""
import base64, copy, functools, html, os, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ICONS = HERE / "assets" / "icons3d"      # Microsoft Fluent Emoji 3D (MIT, LICENSE beside them)
FONT = HERE / "assets" / "fonts" / "AnekTamil.ttf"      # Google Fonts, OFL
W, H = 1080, 1440
DEFAULT_REEL_TOPICS = ("power_cut", "crime", "accident", "civic", "weather", "politics")      # 48% of the last 160 news (27 Dec); the other 52% are posters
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
    c.setdefault("topic_mix", {})["day_total"] = int(s.get("day_max", 35))
    if isinstance(c.get("lowcar"), dict):
        c["lowcar"]["on"] = False      # the low-interest news are posters now, not one evening carousel
    return c


_SLOGAN = re.compile(r"போதை(?:ப்\s?பொருள்|ப்பொருட்கள்)?\s*(?:இல்லா(?:த|மல்)?|விழிப்புணர்வு|ஒழிப்பு|எதிர்ப்பு)\S*")


def no_drug_slogan(headline):
    """the headline without 'போதைப்பொருள் இல்லாத …' / '… விழிப்புணர்வு': a sports or school event with that motto is no crime news (RN-727 went out as a reel).
    With an arrest, a seizure or a case in the headline nothing is taken out"""
    h = headline or ""
    return h if re.search(r"கைது|பறிமுதல்|வழக்கு|கடத்த|சிறை|போலீசில்", h) else _SLOGAN.sub("", h)


def wanted(headline, topic, config, blocked=False):
    """is this news a poster? `blocked`: urgent / power cut / must-go / the owner's own choice - always the earlier way (reel)"""
    s = settings(config)
    if not s["on"] or blocked or SENSITIVE.search(headline or ""):
        return False
    return topic not in (s.get("reel_topics") or DEFAULT_REEL_TOPICS)


# ---------------------------------------------------------------- the text
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2139\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200d\u20e3]+")
_ABBR = {"ரூ", "கி.மீ", "கி", "மீ", "டி", "எஸ்", "பி", "கே", "ஆர்", "எம்", "என்", "ஜி", "வி", "சி", "ஏ", "எல்", "எஃப்", "எப்", "ஜே", "இ", "ஐ", "ஓ", "யு", "டாக்டர்", "பேரா", "திரு", "ஜன", "பிப்",
         "ஏப்", "ஆக", "செப்", "அக்", "நவ", "டிச", "எண்", "நெ", "பு", "Dr", "Rs", "No"}
UNIT = r"(?:கோடியே|கோடி|லட்சம்|லட்சத்து|ஆயிரம்|ஆயிரத்து|கி\.?மீ\.?|மீட்டர்|ஏக்கர்|ஹெக்டேர்|பேருக்கு|பேர்|நாட்கள்|மாதங்கள்|ஆண்டுகள்|வயது|நிமிடங்கள்|நிமிடம்|மணி நேரம்|ஆம் தேதி|சதவீதம்|டன்|கிலோ|லிட்டர்|கன அடி|மணி|வழி|வது|ஆவது)"
MONTH = r"(?:ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே(?![\u0b80-\u0bff])|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்)"
HOT = re.compile(rf"(?:(?:ரூ\.?|₹)\s?\d[\d,.]*\d?(?:\s?{UNIT})*|{MONTH}\s\d{{1,2}}(?:,\s?\d{{4}})?|\d[\d,.:/]*(?:[-–]\d+)?(?:[-\s]?{UNIT})?)")
NOT = re.compile(r"இல்லை|வில்லை|அல்ல\b|அல்ல(?=[\s.,]|$)|கூடாது|முடியாது|மறுப்பு|மறுத்|ரத்து|தடை|இல்லாத|இன்றி|நிறுத்த")
SOFT = re.compile(r"கோரிக்கை|கோரி|வலியுறுத்|எதிர்பார்|திட்டமிட|உத்தேச|பரிசீல|வாய்ப்பு|குற்றச்சாட்|குற்றம்சாட்|புகார்|எனக் கூறப்படு|கூறப்படுகிற|தெரிகிறது|வேண்டும்|படும்|படலாம்|உள்ளது என|என்றார்|என்றும்|கூறினா|தெரிவித்")


def sentences(text):
    out, cur = [], ""
    for part in re.split(r"(?<=[.!?])\s+|\n+", text or ""):
        part = part.strip()
        if not part:
            continue
        cur = f"{cur} {part}".strip()
        last = cur.split()[-1]
        core = last.rstrip(".").split(".")[-1].strip("(\"'“‘")
        if last.endswith(".") and (core in _ABBR or last.rstrip(".") in _ABBR):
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


def date_of(caption, fallback=""):
    """'27 டிசம்பர் 2026' of the caption's 📍 line"""
    for x in (caption or "").split("\n"):
        if x.strip().startswith("📍"):
            m = re.search(rf"\d{{1,2}}\s+{MONTH}\s+\d{{4}}", x)
            if m:
                return m.group(0)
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


def content(headline, caption, place="", date="", sid="", cat="", topic="", ask=None):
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
    if big and set(_nums(big["value"])) <= set(_nums(head)):
        big = None      # the headline shows this number already
    seen, out = set(), []
    for p in pts:
        ws = [w for w in _words(p) if w not in _GLUE]
        again = any(set(_nums(p)) <= set(_nums(q)) and sum(1 for w in ws if any(x.startswith(_stem(w)) for x in _words(q))) >= .9 * len(ws) for q in out)
        if p not in seen and not again:      # the short "key points" at a caption's end repeat its sentences
            seen.add(p)
            out.append(p)
    out = [re.sub(rf"(?:நேற்று முன்தினம்|நேற்று|இன்று|நாளை)\s*\(({MONTH}\s\d{{1,2}})\)", r"\1", p) for p in out]      # the date alone: 'yesterday' is wrong a day later
    n = int(re.sub(r"\D", "", str(sid)) or 0)
    return {"id": sid, "head": head, "points": out, "sub": sub, "big": big, "place": place or "திருச்சி", "date": date, "n": n, "how": how,
            "scene": scene_of(head + " " + cat, topic)}


# ---------------------------------------------------------------- which picture, which colours
SCENES = [      # first match wins: (scene, words)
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


# banner dark, banner light, bright line, highlight in text, page top, page bottom, second colour (labels, footer)
PAL = {
    "maroon": ("#6d0710", "#b5121f", "#ffe600", "#b3121d", "#fbe3ad", "#f0c069", "#0f2a63"),
    "navy": ("#071c4d", "#12439c", "#ffe600", "#b3121d", "#dcecff", "#8fbdf0", "#a30f1b"),
    "green": ("#063d22", "#0d7a42", "#ffee32", "#0a6b38", "#ecf8cf", "#a9d877", "#8a4b08"),
    "teal": ("#033f4d", "#04809a", "#fff04a", "#b3121d", "#d9f7fa", "#84d3df", "#0b2f6b"),
    "purple": ("#32095e", "#7420b8", "#ffe600", "#8c1294", "#f3e3ff", "#cda2ef", "#b01657"),
    "saffron": ("#7a2100", "#d4570a", "#fff04a", "#b32a00", "#fff0c4", "#ffc860", "#7d0f3f"),
    "pink": ("#6b0a3f", "#c31768", "#ffee32", "#b30f55", "#ffe6ef", "#f7b0cb", "#1c2f7d"),
    "night": ("#0a1027", "#27356f", "#ffd91a", "#b3121d", "#dfe5f7", "#a6b4dd", "#a30f1b"),
}
THEME = {"temple": ("saffron", "maroon", "purple"), "train": ("navy", "maroon", "teal"), "plane": ("navy", "purple"), "bus": ("maroon", "navy", "teal"), "water": ("teal", "navy"),
         "weather": ("night", "teal", "navy"), "farm": ("green", "saffron"), "bridge": ("navy", "maroon", "night"), "road": ("maroon", "navy", "night"), "hospital": ("teal", "pink", "navy"),
         "sports": ("purple", "green", "navy"), "jobs": ("navy", "green", "purple"), "school": ("purple", "navy", "pink"), "money": ("green", "maroon"), "event": ("pink", "purple", "night"),
         "govt": ("maroon", "navy", "teal"), "city": ("navy", "maroon", "purple")}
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
    ("trophy", "போட்டி|அணி|வெற்றி|கபடி|பரிசு"), ("music", "இசை|கச்சேரி|பாட"), ("mic", "பேச|கூறினா|என்றார்|தெரிவித்|வலியுறுத்|கருத்து"), ("memo", "கோரி|மனு|தீர்மான|வேண்டும்"),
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


def scene(kind, n=0, h=600):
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
    # skyline: Rockfort hill, temple towers, houses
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


def brush(c1, c2, seed, w, h):
    """a dry-brush stroke; the ends are torn, the middle stays solid so the letters are readable"""
    import random
    r, o, rows = random.Random(seed), "", max(6, int(h / 24))
    for k in range(rows):
        y = h * (.05 + .9 * k / (rows - 1))
        o += f'<path d="M{r.uniform(4, 62):.0f} {y + 7:.0f} Q{w / 2} {y - 9:.0f} {w - r.uniform(4, 62):.0f} {y - 7:.0f}" stroke-width="{h / rows * 1.8:.0f}"/>'
    return (f'<svg class="br" preserveAspectRatio="none" viewBox="0 0 {w} {h}"><defs><linearGradient id="g{seed}" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset=".5" stop-color="{c2}"/><stop offset="1" stop-color="{c1}"/></linearGradient>'
            f'<filter id="f{seed}" x="-10%" y="-30%" width="120%" height="160%"><feTurbulence type="fractalNoise" baseFrequency=".012 .15" numOctaves="3" seed="{seed}"/><feDisplacementMap in="SourceGraphic" scale="44" xChannelSelector="R" yChannelSelector="G"/></filter></defs>'
            f'<g filter="url(#f{seed})" stroke="{c1 if c1 == c2 else f"url(#g{seed})"}" fill="none">{o}</g></svg>')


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
            cost += sum(30 for x in ls if re.match(rf"^({UNIT})\b", x) or re.search(r"(?:ரூ\.?|\d)$", x)) + sum(6 for x in ls if len(x) < 7)
            cost += sum(45 for x in ls if re.search(r"[:;] ", x))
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
        share = lambda c: [tot * (.8 if k == 0 else 1) / (n - .2) for k in range(n)]      # page 1 also carries the picture and the big headline
        opts.sort(key=lambda c: sum((size(x) - y) ** 2 for x, y in zip(c, share(c))))
        out += opts[:3]
    return out


CSS = """@font-face{font-family:Anek;src:url(%s);font-weight:100 800;font-stretch:75%% 125%%}
*{box-sizing:border-box;margin:0;padding:0}body{background:#222}
.p{width:1080px;height:1440px;position:relative;overflow:hidden;font-family:Anek;font-weight:700;font-stretch:80%%;color:#15110d;display:flex;flex-direction:column}
.scene{position:absolute;left:0;top:0}.fade{position:absolute;left:0;right:0;top:470px;height:135px}
.top{position:relative;z-index:3;display:flex;justify-content:space-between;align-items:center;padding:24px 26px 0;gap:14px}
.chip{border-radius:17px;padding:9px 22px 3px;font-size:33px;line-height:1.25;white-space:nowrap;box-shadow:0 4px 10px #0007;border:3px solid #fff}
.loc{display:flex;align-items:center;gap:12px}.logo{height:58px;width:58px;clip-path:circle(48.4%% at 49.6%% 49.2%%)}
.hd{position:relative;z-index:2;margin:0 24px;text-align:center;padding:36px 40px 26px;transform:rotate(-1.6deg)}
.br{position:absolute;inset:0;width:100%%;height:100%%;z-index:-1;overflow:visible;filter:drop-shadow(0 8px 9px #0006)}
.hd .l{white-space:nowrap;display:block;width:max-content;margin:0 auto;font-weight:800;line-height:1.16;transform:skewX(-8deg);color:#fff;text-shadow:0 4px 0 #0009,0 7px 12px #0009}
.hd .l.y{color:var(--y)}.box{position:absolute;inset:8px 6px;z-index:-1;border-radius:32px;transform:skewX(-5deg);background:linear-gradient(170deg,var(--l),var(--d) 65%%);border:5px solid #fff;box-shadow:0 0 0 4px var(--y),0 12px 22px #0008}
.strip{position:absolute;z-index:-1;left:-34px;right:-34px;top:3px;bottom:3px}.hd.tri .l{margin:5px auto 0;padding:9px 34px 0;position:relative;z-index:1}
.hd.tri .l .bg{position:absolute;inset:0 -6px;z-index:-1}.hd.tri .l.y{color:#17110a;text-shadow:none}
.sub{position:relative;z-index:3;align-self:center;margin-top:-10px;padding:20px 58px 10px;font-size:41px;white-space:nowrap;transform:rotate(-1.6deg)}
.sub span{display:block;transform:skewX(-8deg)}
.big{position:relative;z-index:2;align-self:center;display:flex;align-items:center;gap:26px;background:linear-gradient(170deg,var(--l),var(--d));border:5px solid #ffe08a;border-radius:28px;color:#fff;padding:16px 40px 4px;margin:14px 0 0;box-shadow:0 8px 18px #0006;white-space:nowrap}
.big b{font-size:88px;line-height:1.05;font-weight:800;color:var(--y);text-shadow:0 4px 0 #0008}.big i{font-style:normal;font-size:46px;line-height:1.1}
.rows{position:relative;z-index:2;flex:1;min-height:0;display:flex;flex-direction:column;justify-content:space-evenly;gap:12px;margin:16px 28px 14px}
.row{display:flex;align-items:stretch;background:#fffefa;border-radius:24px;box-shadow:0 5px 13px #0003;border:3px solid #fff;overflow:hidden;flex:0 1 auto}
.row.alt{background:#fff6bf}.ic{width:126px;flex:none;background:linear-gradient(160deg,var(--l),var(--d));display:flex;align-items:center;justify-content:center;border-radius:20px;margin:-1px}
.ic img{width:94px;height:94px;filter:drop-shadow(0 4px 5px #0007)}.tx{flex:1;padding:16px 24px 8px 24px;margin:12px 0 12px 18px;border-left:6px solid var(--h);line-height:1.24;font-size:var(--fs,40px);display:flex;align-items:center;padding-block:4px 0}
.hot{color:var(--h);font-weight:800;font-size:1.1em;white-space:nowrap}
.more{position:relative;z-index:2;align-self:center;background:var(--s);color:#fff;border:4px solid #fff;border-radius:40px;padding:11px 40px 3px;font-size:36px;margin-bottom:12px;box-shadow:0 5px 12px #0005}.more em{font-style:normal;color:var(--y)}
.ft{position:relative;z-index:2;flex:none;height:84px;background:linear-gradient(90deg,var(--d),var(--l),var(--d));border-top:7px solid #ffd21a;color:#fff;display:flex;align-items:center;justify-content:center;gap:20px;font-size:35px;padding-top:4px}
.ft span{background:#ffe600;color:#17110a;border-radius:30px;padding:9px 26px 3px;font-size:34px;font-weight:800}"""

FIT = """()=>{const bad=[];for(const p of document.querySelectorAll('.p')){
for(const l of p.querySelectorAll('.hd .l')){const max=l.closest('.tri')?880:920;let f=parseFloat(getComputedStyle(l).fontSize);while(l.offsetWidth>max&&f>30){f-=1;l.style.fontSize=f+'px'}}
for(const [q,max] of [['.sub span',860],['.loc .chip',560]])for(const s of p.querySelectorAll(q)){let f=parseFloat(getComputedStyle(s).fontSize);while(s.scrollWidth>max&&f>20){f-=1;s.style.fontSize=f+'px'}s.style.maxWidth='none'}
const b=p.querySelector('.big');if(b){let k=1;while(b.offsetWidth>1000&&k>.4){k-=.04;b.querySelector('b').style.fontSize=88*k+'px';b.querySelector('i').style.fontSize=46*k+'px'}}
const r=p.querySelector('.rows');const over=()=>{const hs=[...r.children].reduce((a,c)=>a+c.offsetHeight,0)+12*(r.children.length-1);return hs>r.clientHeight+1||[...r.querySelectorAll('.tx')].some(t=>t.scrollWidth>t.clientWidth+1||t.scrollHeight>t.parentElement.clientHeight+2)};
for(const c of r.children)c.style.flexShrink=0;let f=54;p.style.setProperty('--fs',f+'px');while(over()&&f>24){f-=1;p.style.setProperty('--fs',f+'px')}
const need=p.dataset.k=='0'?32:33;if(over()||f<need)bad.push('text too small: '+f);p.dataset.fs=f;
const sc=p.querySelector('.scene');if(sc){const y=p.querySelector('.hd').offsetTop;const fr=p.querySelector('.fade');sc.style.top=(y+52-476)+'px';fr.style.top=(y+20)+'px'}
for(const l of p.querySelectorAll('.hd .l'))if(l.offsetWidth>960)bad.push('headline too wide')}
return bad}"""


def _logo():
    f = HERE.parent / "kit" / "logo_trichy.png"
    return "data:image/png;base64," + base64.b64encode(f.read_bytes()).decode()


def page_html(c, points, k, total, space=300, handle="trichy360.official"):
    kind, n = c["scene"], c["n"]
    d, l, y, h, t1, t2, s = PAL[THEME[kind][n % len(THEME[kind])]]
    lines = split_head(c["head"], 25 if k == 0 else 44)
    style = ("brush", "box", "tri")[n % 3] if k == 0 else "box"
    has = [bool(re.search(r"\d", x)) for x in lines]
    hot = has.index(True) if any(has) and not all(has) else (1 if len(lines) > 1 else 0)
    size = {2: 100, 3: 84, 4: 72}.get(len(lines), 90) if k == 0 else {2: 60, 3: 52, 4: 48}.get(len(lines), 60)
    if style == "tri":
        hd = '<div class="hd tri">' + "".join(
            f'<div class="l{" y" if i == hot else ""}" style="font-size:{size + (6 if i == hot else 0)}px"><i class="bg">{brush("#ffe21a", "#ffe21a", n + i + 3, 900, 110) if i == hot else brush(d, l, n + i + 3, 900, 110)}</i>{html.escape(x)}</div>' for i, x in enumerate(lines)) + "</div>"
    else:
        bg = brush(d, l, n + 2, 1030, 300) if style == "brush" else '<div class="box"></div>'
        hd = f'<div class="hd">{bg}' + "".join(f'<div class="l{" y" if i == hot else ""}" style="font-size:{size + (10 if i == hot else 0)}px">{html.escape(x)}</div>' for i, x in enumerate(lines)) + "</div>"
    used, rows = set(c.setdefault("_used", [])), ""
    for i, p in enumerate(points):
        ic = icon_of(p, used)
        used.add(ic)
        rows += f'<div class="row{" alt" if i % 2 else ""}"><div class="ic"><img src="{_uri(ic)}"></div><div class="tx"><div>{_hot(p)}</div></div></div>'
    c["_used"] = list(used)
    sub = ""
    if k == 0 and c["sub"]:
        sub = f'<div class="sub">{brush("#ffffff", "#ffffff", n + 9, 800, 84)}<span>{_hot(c["sub"])}</span></div>'
    big = f'<div class="big"><b>{html.escape(c["big"]["value"])}</b><i>{html.escape(c["big"]["label"])}</i></div>' if k == 0 and c["big"] else ""
    space = space if k == 0 else 34      # how much of the scene stays free above the headline
    more = '<div class="more"><em>அடுத்த பக்கம்</em> – முழு விவரம் ➜</div>' if k + 1 < total else ""
    top = (f'<div class="top"><div class="loc"><img class="logo" src="{_logo()}"><div class="chip" style="background:{d};color:#fff">{html.escape(c["place"])}</div></div>'
           f'<div class="chip" style="background:#fff;color:{h}">{html.escape(c["date"])}</div></div>')
    sc = f'{scene(kind, n)}<div class="fade" style="background:linear-gradient({t1}00,{t1})"></div>'
    if k:
        sc = '<div style="position:absolute;inset:0;background:repeating-conic-gradient(from 0deg at 50% 12%,#ffffff55 0 7deg,#ffffff00 7deg 14deg)"></div>'
    return (f'<div class="p" data-k="{k}" style="--d:{d};--l:{l};--y:{y};--h:{h};--s:{s};background:linear-gradient({t1} 40%,{t2})">{sc}{top}<div style="height:{space}px;flex:none"></div>{hd}{sub}{big}'
            f'<div class="rows">{rows}</div>{more}<div class="ft">உள்ளூர் செய்திகளுக்கு <span>@{handle}</span> Follow செய்யுங்கள்</div></div>')


def render(c, outdir, scale=1):
    """[jpg, ...] - 1 or 2 pages; raises when a text would not fit or would be too small to read (the caller then makes the usual reel)"""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    f, out = outdir / "poster.html", []
    exe = os.environ.get("CHROME_PATH")
    with sync_playwright() as pw:
        b = pw.chromium.launch(**({"executable_path": exe} if exe else {}))
        try:
            g = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
            bad = ["no points"]
            tries = [(sp, parts) for n in range(1, 5) for sp in (330, 270, 215) for parts in splits(c["points"]) if len(parts) == n]
            for space, parts in tries:
                body = "".join(page_html(dict(c, _used=[]), p, k, len(parts), space) for k, p in enumerate(parts))
                f.write_text(f"<!doctype html><meta charset=utf-8><style>{CSS % FONT.as_uri()}</style>{body}", encoding="utf-8")
                g.goto(f.as_uri())
                g.evaluate("()=>document.fonts.ready.then(()=>1)")
                bad = g.evaluate(FIT)
                if not bad:
                    break
            if bad:
                raise RuntimeError("poster: " + "; ".join(bad))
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
