"""2 Jan 2027 (owner: one event is posted once; Salem posted the bus accident near Attur twice, RN-1218 and RN-1221, and the New Year bike accident twice, RN-1232 and
RN-1233, told with another town by the second paper). IS IT THE SAME EVENT, told by two papers? The same file in all 7 repositories.

  marks(title, text)   what a report says of the event: {"k": kind of event, "v": vehicles, "p": places of the district, "d": somebody died, "n": how many, "q": amounts (20 பவுன், 5 கிலோ), "r": who did it to whom in a family,
                       "f": short hashes of name + age ("மணி (28)"), never the names themselves}. Made from the paper's own article when it is read, saved beside the
                       news in research_free/archive/day_list.json ("e"), because our own text has no names and the made files are deleted after the post
  same(a, b)           '' or why two reports tell one event: two people with the same name and age (or one of them and the same kind of event); the same place and the
                       same two kinds of vehicle; the same place, kind of event and amount; the same kind, number of dead and two rare words of the headline
Used by pick.py and collect.py (ranking: the better report of an event stays; a news already written or posted is not written again) and by post.py (the queue and
right before the post). A later development (an arrest, a verdict, a higher number of dead) stays a news of its own: freshness.follow_up is asked by the callers."""
import hashlib
import re
import unicodedata

VEHICLES = (("bus", r"(?<![\u0b80-\u0bff])பஸ்|பேருந்து|ஆம்னி"), ("truck", r"லாரி|டிப்பர|டேங்கர|கன்டெய்னர|கண்டெய்னர|டிராக்டர|சரக்கு\s?வாக"),
            ("bike", r"பைக்|இருசக்கர|இரு\s?சக்கர|மோட்டார்\s?சைக்கிள|ஸ்கூட்டர|ஸ்கூட்டி|மொபட்|டூ\s?வீலர"),
            ("car", r"(?<![\u0b80-\u0bff])கார்(?![\u0b80-\u0bff]*த்தி)|(?<![\u0b80-\u0bff])காரில்|சொகுசு\s?கார்"), ("auto", r"(?<![\u0b80-\u0bff])ஆட்டோ"),
            ("van", r"(?<![\u0b80-\u0bff])வேன்|(?<![\u0b80-\u0bff])வேனில்"), ("train", r"ரயில்|ரெயில்"))
_COUNT = {"ஒருவ": 1, "இருவ": 2, "இரண்டு": 2, "மூவ": 3, "மூன்று": 3, "நால்வ": 4, "நான்கு": 4, "ஐவ": 5, "ஐந்து": 5}
_DEAD = r"பலி(?!ஜ)|உயிரிழ|உயிர்\s?இழ|சாவு|மரண|இறந்த"
_PEOPLE = r"(?:பேர்|பேரும்|பெண்கள்|வாலிபர்கள்|இளைஞர்கள்|மாணவர்கள்|மாணவிகள்|தொழிலாளர்கள்|சிறுவர்கள்|குழந்தைகள்|பக்தர்கள்)?"
_AGED = re.compile(r"([\u0b80-\u0bff.]{2,})(?:\s*\(\s*(?:வயது\s*)?(\d{1,2})\s*(?:வயது)?\s*\)|,\s*(\d{2})\s*[,;.])")      # மணி (28) / மணிகண்டன், 22,
_AMOUNT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(பவுன்|சவரன்|கிலோ|டன்|லட்ச|கோடி|ஆயிர|கிராம்|மூட்டை|லிட்டர்|பாட்டில்)")
_COMMON = re.compile(r"^(?:மோதி|மோதல|லாரி|கார்|ஆட்டோ|பைக்|டூவீல|டிராக்|டிப்பர|தாய்|மகன்|மகள்|பெண்|அரசு|நேற்|இன்று|அடுத்த|அருகே|உயிரிழ|படுகா|விபத்|பரிதா|மோதிய|மோதல்|பலியா|வாலிப|இளைஞ|தொழிலா|பெண்க|போலீச|போலீஸ|விசார|கைது|சம்பவ|சோகம|அதிர்ச|பரபரப|சென்ற|நடந்த|இருந்த|பேருந்|மோட்டா|சைக்கி|"
                     r"இருசக|வாகனம|சாலையி|மாவட்|நேருக்|பயங்கர|கோர|ஒருவர|இருவர|மூவர|காயம்|கவலைக|மருத்து|அனுமதி|மீட்பு|தீவிர|திடீர)")
# who did it to whom inside a family ('தந்தையை வெட்டிய மகன்'): two reports of one place with the same pair are one event (2 Jan: Salem RN-1235 / RN-1240 had no amount in common)
_KIN = (("father", r"தந்தை|அப்பா"), ("mother", r"தாய|தாயை|தாயார|அம்மா"), ("wife", r"மனைவி"), ("husband", r"கணவ"), ("son", r"மகன|மகனை"), ("daughter", r"மகள"), ("brother", r"தம்பி|அண்ணன|சகோதரன|சகோதரர"),
        ("sister", r"அக்கா|தங்கை|சகோதரி"), ("motherinlaw", r"மாமியார"), ("fatherinlaw", r"மாமனார"), ("soninlaw", r"மருமகன"), ("daughterinlaw", r"மருமகள"), ("grandmother", r"பாட்டி"), ("grandfather", r"தாத்தா"))
_DID = r"(?:வெட்டி|தாக்கி|குத்தி|கொன்ற|கொலை\s*செய்|அடித்|எரித்|கொளுத்தி|கடித்|மிரட்டி|கழுத்த)"
_PAIR = re.compile(rf"(?<![\u0b80-\u0bff])({'|'.join(p for _, p in _KIN)})[\u0b80-\u0bff]*(?:யை|ளை|னை|ரை|வை|தை|க்கு|யின்)[கசதப]?்?\s+(?:[^\s.,:;]+\s+){{0,5}}?{_DID}[\u0b80-\u0bff]*\s+(?:[^\s.,:;]+\s+){{0,2}}?({'|'.join(p for _, p in _KIN)})")
LEAD, TEXT = 900, 3000      # the first lines tell where and what; the names come later


def _norm(t):
    t = unicodedata.normalize("NFC", str(t or "")).replace("\u0bbe\u0bcd", "ர்").replace("\u200c", "").replace("\u200d", "")
    return re.sub(r"\s+", " ", t)


def _stems(t):
    return {w[:6] for w in re.findall(r"[\u0b80-\u0bff]{4,}", _norm(t))}


def _kind(title, lead):
    """accident / the fine type of a crime or a death / '' for anything else"""
    import typescore
    k = typescore.kind(title)
    g = typescore.GROUP.get(k, "other")
    if g in ("other", "death", "event", "human") and re.search(r"விபத்த|மோதி", lead) and re.search(_DEAD + r"|காய", lead):
        return "accident"
    return "accident" if g == "accident_road" else k if g.startswith(("crime", "death", "accident", "animal")) else ""


def _dead(t):
    m = re.search(r"(\d+|" + "|".join(_COUNT) + r")[\u0b80-\u0bff]*\s*(?:\d+\s*)?" + _PEOPLE + r"[^.,:;!?]{0,28}?(?:" + _DEAD + ")", t)
    if not m:
        return None
    return int(m.group(1)) if m.group(1).isdigit() else _COUNT[m.group(1)]


def _pair(t):
    """'father<son' when the text says who in a family did it to whom, else '' """
    m = _PAIR.search(t)
    if not m:
        return ""
    who = [next((k for k, p in _KIN if re.match(p, w)), "") for w in m.groups()]
    return f"{who[0]}<{who[1]}" if all(who) and who[0] != who[1] else ""


def marks(title, text=""):
    """what this report says of its event; {} when it cannot be read. Never raises"""
    try:
        import allnews
        title, text = _norm(title), _norm(text)[:TEXT]
        lead = f"{title}. {text[:LEAD]}"
        people = {hashlib.sha1(f"{n.split('.')[-1][:5]}|{a}".encode()).hexdigest()[:8] for n, a in ((m.group(1), m.group(2) or m.group(3)) for m in _AGED.finditer(text)) if len(n.split(".")[-1]) >= 2}
        out = {"k": _kind(title, lead), "v": [k for k, p in VEHICLES if re.search(p, lead)], "p": sorted(allnews.places_in(lead))[:8], "n": _dead(title) or _dead(lead), "d": int(bool(re.search(_DEAD, lead))),
               "r": _pair(title) or _pair(lead), "q": sorted({a.replace(",", "") + " " + b for a, b in _AMOUNT.findall(lead)})[:6], "f": sorted(people)[:12]}
        return {k: v for k, v in out.items() if v}
    except Exception as e:
        print("the marks of a news were not made:", str(e)[:100], flush=True)
        return {}


def same(a, b):
    """'' or why two reports tell one event. a, b = {"t": headline, "e": marks}"""
    x, y = a.get("e") or {}, b.get("e") or {}
    f, g = set(x.get("f") or ()), set(y.get("f") or ())
    kind = x.get("k") if x.get("k") and x.get("k") == y.get("k") else ""
    if len(f & g) >= 2 or (f & g and kind):
        return "the same people"
    if not kind:
        return ""
    strangers = len(f) >= 2 and len(g) >= 2      # both papers name the people and nobody is the same
    places, cars = set(x.get("p") or ()) & set(y.get("p") or ()), set(x.get("v") or ()) & set(y.get("v") or ())
    dead = (x.get("n"), y.get("n"))
    if kind == "accident" and places and len(cars) >= 2 and not strangers and x.get("d") == y.get("d") and (None in dead or dead[0] == dead[1]):
        return "the same place and vehicles"
    if places and x.get("r") and x.get("r") == y.get("r") and not strangers and (None in dead or dead[0] == dead[1]):
        return "the same place and family"
    if places and set(x.get("q") or ()) & set(y.get("q") or ()) and not strangers:
        return "the same place and amount"
    rare = {w for w in _stems(a.get("t")) & _stems(b.get("t")) if not _COMMON.search(w) and not _place(w)}
    if None not in dead and dead[0] == dead[1] and not strangers and (cars or kind != "accident") and (len(rare) >= 2 or (rare and dead[0] >= 2)):
        return "the same number of dead and words"
    return ""


LATER = re.compile(r"கைது|சரண்|தண்டனை|தீர்ப்பு|சிறை|ஜாமீன்|குற்றப்பத்திரிகை|மீட்பு|சிக்கினர்|சிக்கினார்")


def later(old, new, hours):
    """a new development of an event told at least 8 hours ago is a news of its own: an arrest, a verdict, the first death, more dead. old, new = {"t", "e"}"""
    x, y = old.get("e") or {}, new.get("e") or {}
    if hours < 8:
        return False
    if LATER.search(str(new.get("t"))) and not LATER.search(str(old.get("t"))):
        return True
    return bool(y.get("d") and not x.get("d") and re.search(_DEAD, str(new.get("t")))) or (y.get("n") or 0) > (x.get("n") or 99)


_KEPT, _MADE = {}, {}


def _link(url):
    """one form for a report's address: no www, no amp, no query"""
    u = next(iter(re.findall(r"https?://[^\s|]+", str(url or ""))), "")
    return re.sub(r"^https?://(?:l-)?(?:www\.)?", "", u.split("?")[0].replace("/amp/story/", "/")).rstrip("/")


def event(title, text="", url=""):
    """{"t", "e"} of a news that is written or posted: the marks of the paper's article when it was read, else those of our own text"""
    import daylist
    if "d" not in _KEPT:
        _KEPT["d"] = {_link(v.get("u")): v["e"] for v in daylist.kept().values() if v.get("e")}
    key = (str(title or ""), str(text or "")[:200])
    if key not in _MADE:
        _MADE[key] = marks(title, text)
    return {"t": key[0], "e": {**_MADE[key], **(_KEPT["d"].get(_link(url)) or {} if url else {})}}


def told(news, others, now=None, hours=48):
    """'' or 'the same event as <id> (why)'. news = event(...) of a news that is to be chosen, written or posted; others = [(id, event, time or None)] of what is already
    written or posted in the last days"""
    for i, o, at in others:
        try:
            h = (now - at).total_seconds() / 3600 if now and at else 0
            why = "" if abs(h) > hours else same(o, news)
            if why and not later(o, news, h):
                return f"the same event as {i} ({why})"
        except Exception:
            continue
    return ""


def once(items, others=(), now=None):
    """(the news with one report of every event, [(news, why)] left out). items in the order of their score, each with "title" and "event": the better report stays"""
    keep, out, seen = [], [], list(others)
    for it in items:
        ev = {"t": it.get("title") or "", "e": it.get("event") or marks(it.get("title"), it.get("summary") or it.get("snippet") or "")}
        why = told(ev, seen, now)
        if why:
            out.append((it, why))
            continue
        keep.append(it)
        seen.append((str(it.get("title") or "")[:40], ev, now))
    return keep, out


def posted(folder, page, now, hours=48):
    """[(id, event, time)] of what went out on this page in the last two days (poster/posted/*.json)"""
    import datetime
    import json
    import pathlib
    out = []
    for f in sorted(pathlib.Path(folder).glob(f"*-{page}-*.json"))[-60:]:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
            at = datetime.datetime.fromisoformat(str(r["at"]).replace("Z", "+00:00"))
            if 0 <= (now - at).total_seconds() <= hours * 3600 and r.get("headline"):
                out.append((str(r.get("story") or f.stem), event(r["headline"], "", r.get("source")), at))
        except Exception:
            continue
    return out


def _place(stem):
    try:
        import typescore
        return typescore._place(stem)
    except Exception:
        return False
