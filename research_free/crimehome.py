"""2 Jan 2027 (Erode RN-1216, Salem RN-1235): the owner's rule 'the accused person only by the town, never the area' also counts when the crime happened in that person's
own house: ganja grown, liquor or ration rice kept, gambling at home, a son who attacked his father in the family's house. There the village, colony, street or landmark of
the crime IS the accused person's home, so the news tells only the town ('சத்தியமங்கலம் அருகே ஒரு வீட்டில்'). Every other place of a crime is told in full, as before.

  at_home(story_text, head)   did it happen in the accused person's own house
  told(t)                     known_issues check: a small place is still told in such a news
  repair(story)               a copy with the town instead of the small place, in the headline, the voice, the cards and the caption; any other story comes back as it is
Same file on all 7 pages."""
import json
import re

try:
    import accused as _a
except ImportError:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
    import accused as _a
import pocso as _p

_TA = "஀-௿"
# things that are kept, grown, sold or played at home
KEPT = re.compile(r"கஞ்சா|குட்கா|ஹான்ஸ்|புகையிலை|மது(?!ர|க்கர|ரை)|சாராய|கள்\s*விற்|லாட்டரி|சூதாட|சீட்டாட|பணம்\s*வைத்து|ரேஷன்|அரிசி|போதை|பட்டாசு|வெடி|துப்பாக்கி|விபசார|விபச்சார|கள்ள\s*நோட்டு|மணல்|மான்\s*(?:கறி|இறைச்சி)|மாத்திரை|கருக்கலைப்பு|போலி\s*(?:டாக்டர்|மருத்துவ)")
_HOUSE = r"(?:வீட்டில்|வீட்டின்|வீட்டுக்குள்|வீட்டுக்கு\s*பின்|வீட்டு\s*(?:மாடி|தோட்ட|வளாக|பின்|கொல்லை)|வீட்டிலேயே|வீட்டை|குடிசையில்|வீடுகளில்|வீட்டுடன்\s*கூடிய|வீட்டோடு\s*சேர்ந்த)"
_OWN = re.compile(rf"(?:தனது|தன்|தங்கள்|தங்களது|அவரது|அவருடைய|இவரது|இவருடைய|அவர்களது)\s+(?:சொந்த\s+|வாடகை\s+|குடியிருக்கும்\s+)?{_HOUSE}")
_KEEPS = re.compile(rf"{_HOUSE}\s*,?\s*(?:[^\s.]+\s+){{0,7}}?(?:பதுக்க|பதுக்கி|வளர்|வைத்திரு|வைத்து|காய்ச்|சூதா|சீட்டா|விளையாட|அச்சடி|தயாரி|விற்பனை|விற்ப|விற்ற|நடத்தி)")
# a quarrel in the family: the one who did it lives where it happened
_KIN = r"(?:மனைவி|கணவ[னர]|கணவர்|தந்தை|அப்பா|தாய்|தாயை|தாயார்|அம்மா|மகன்|மகனை|மகள்|மகளை|அண்ண[னி]|தம்பி|சகோதர|அக்கா|தங்கை|மாமியார|மாமனார|மருமக[னள]|பெற்றோர|பாட்டி|தாத்தா|பேரன்|மைத்துன)"
_HARM = re.compile(r"தாக்க|தாக்கி|வெட்டி|வெட்டு|குத்தி|கத்தி|கொன்ற|கொலை|அடித்து|அடித்த|மிரட்ட|எரித்|தீ\s*வைத்|கொளுத்தி|கடித்|கழுத்த|சேதப்படுத்த|விரலை")
_FAMILY = re.compile(r"குடும்பத்?\s*(?:தகராறு|பிரச்)")
_OBJECT = re.compile(r"(?:மனைவியை|மனைவியின்|மனைவிக்கு|தாயை|தாயாரை|தாய்க்கு|அம்மாவை|தந்தையை|தந்தைக்கு|அப்பாவை|கணவனை|கணவரை|மகளை|மகனை|மாமியாரை|மாமனாரை|மருமகனை|மருமகளை|பெற்றோரை|தம்பியை|அண்ணனை|சகோதரனை|சகோதரியை|பாட்டியை|தாத்தாவை|மைத்துனரை)")
# it happened somewhere else: that place is told as before
_OUTSIDE = re.compile(rf"(?:சாலையில்|ரோட்டில்|நடுரோட்டில்|நடுவழியில்|பஸ்\s*(?:ஸ்டாண்ட|நிலைய|ஸ்டாப்)[{_TA}]*|பஸ்சில்|பேருந்தில்|பேருந்து\s*நிலைய[{_TA}]*|காட்டில்|வயலில்|தோப்பில்|கடையில்|ஹோட்டலில்|லாட்ஜில்|விடுதியில்|சந்தையில்|மலைப்பாதையில்|ஆற்றில்|நீதிமன்ற[{_TA}]*|"
                      rf"பணியிடத்தில்|நிறுவனத்தில்|கோ[வய]ிலில்)[^.\n]{{0,80}}(?:தாக்க|தாக்கி|வெட்டி|குத்தி|கொலை|கொன்ற|நடந்த|சம்பவ|மறித்து|தகராறு)|தள்ளுவண்டி|வாகன\s*(?:சோதனை|தணிக்கை)")


def at_home(head, text):
    """the crime happened in the accused person's own house"""
    head, text = str(head or ""), str(text or "")
    if not _a._crime(head):
        return False
    if KEPT.search(head) and not _HARM.search(head):
        return bool(re.search(_HOUSE, head) or _OWN.search(text) or _KEEPS.search(text)) and not _OUTSIDE.search(text)
    kin = {m.group(0)[:3] for m in re.finditer(_KIN, head)}
    if _HARM.search(head + " " + text[:260]) and (_FAMILY.search(head) and kin or _OBJECT.search(head) and len(kin) >= 2):
        return bool(re.search(_HOUSE, text)) or not _OUTSIDE.search(text)
    return False


_MARK = re.compile(r"(?m)^(\W*(?:📍\s*)?(?:இடம்|சம்பவ\s*இடம்)\s*[:：-]\s*|\W*📍\s*)([^|\n]+)")
_GENERIC = (r"(?:கிராம[{0}]*|பகுதி[{0}]*|தெரு[{0}]*|வீதி[{0}]*|காலனி[{0}]*|நகர்|நகரில்|நகரை(?:ச்)?|ஊராட்சி[{0}]*|சந்து(?:வில்|வு)?(?![{0}])|கோ[யவ]ில்|கோ[யவ]ிலுக்கு|மேடு|தோட்ட[{0}]*|ரோடு|ரோட்டில்|சாலை(?:யில்)?|குடியிருப்பு[{0}]*|"
            r"(?:குடி|நடு|மேல|கீழ|புது|பெரிய|சின்ன)[{0}]*\s+(?:தெரு|வீதி|காலனி)[{0}]*|வட்ட[{0}]*|முதல்(?=\s+(?:தெரு|வீதி|குறுக்கு))|\d+(?:-?வது|-?ம்|-?ஆவது)?(?=\s+(?:தெரு|வீதி|குறுக்கு|கிராஸ்|வார்டு|பிளாக்))|கிழக்கு|மேற்கு|வடக்கு|தெற்கு|மெயின்|குறுக்கு)").replace("{0}", _TA)
_LANDMARK = rf"(?:கோ[யவ]ில்|பள்ளி|பள்ளிவாசல்|சர்ச்|மில்|டேங்க்|தொட்டி|பஸ்\s*ஸ்டாப்|பஸ்\s*நிறுத்தம்|ரேஷன்\s*கடை|மண்டபம்|பாலம்|குளம்|ஏரி)"
_SAFE_AFTER = re.compile(r"\s*(?:அனைத்து\s*மகளிர்\s*|தாலுகா\s*|நகர\s*|டவுன்\s*|புறநகர\s*|மகளிர்\s*|மதுவிலக்கு\s*)?(?:போலீ|காவல்|இன்ஸ்|எஸ்\.?\s*ஐ|அரசு\s*(?:மருத்துவ|தலைமை|ஆஸ்பத்திரி)|அரசு\s*பொது|மருத்துவமனை|ஆர்\.?டி\.?ஓ|கோர்ட்|நீதிமன்ற|கிளை\s*சிறை|மத்திய\s*சிறை|சிறை)")


def _as_town(w):
    """the known town in this word, '' = none"""
    towns = _a._known_towns()
    return next((c for c in (_nom(w), _a._base(w), w) if c in towns and not re.search(r"(?:த்தில்|ட்டில்|லில்|யில்)$", c)), "")


def _town(head, parts, names, loc=""):
    """the town that is told instead: the one the headline is near to, a town of the headline or of the place line, or the town told right beside the small place. Never a
    guess: '' = none, then the writer is asked (told())"""
    for m in re.finditer(rf"([{_TA}]{{4,}})\s+(?:அருகே|அடுத்த)(?![{_TA}])", head):
        before = re.findall(rf"[{_TA}]+", head[:m.start()])
        if _as_town(m.group(1)) or _a._like_place(_nom(m.group(1))) and not (before and _as_town(before[-1])):
            return _as_town(m.group(1)) or _nom(m.group(1))
    lines = [m.group(2) for s in parts for m in _MARK.finditer(s)]
    for s in (head, loc, *lines):
        for w in re.findall(rf"[{_TA}]+", s):
            if _as_town(w) and not re.match(r"\s*(?:மாவட்ட|மாநகர)", s[s.index(w) + len(w):]):
                return _as_town(w)
    near, whole = _p._near_towns()[0], "\n".join(parts)
    for n in names:
        for t in near.get(n, []):
            if re.search(rf"(?<![{_TA}]){_p._stem(t)}", whole):
                return t
        m = re.search(rf"([{_TA}]+)\s*(?:அருகேயுள்ள|அருகே|அடுத்த|அடுத்துள்ள|,)(?:\s+உள்ள)?\s+(?:[{_TA}]+\s+)?{_stem(n)}", whole)
        if m and _as_town(m.group(1)):
            return _as_town(m.group(1))
    return ""


def _nom(w):
    """a place word without its case ending"""
    w = re.sub(r"(பேட்டை|கோட்டை|குட்டை|துறை|சாலை|பாறை|சந்தை|மலை|கரை|ஓடை|அணை)(?:யை)?[சதகப]?்?$", r"\1", w)
    if re.search(r"(?:பேட்டை|கோட்டை|குட்டை|துறை|சாலை|பாறை|சந்தை|மலை|கரை|ஓடை|அணை)$", w):
        return w
    for a, b in (("த்தில்", "ம்"), ("த்தின்", "ம்"), ("த்துக்கு", "ம்"), ("ட்டில்", "டு"), ("லில்", "ல்"), ("யில்", ""), ("வில்", ""), ("ில்", "்"), ("யின்", ""), ("ின்", "்"), ("க்கு", ""), ("ுக்கு", "்")):
        if w.endswith(a) and len(w) > len(a) + 2:
            return w[:-len(a)] + b
    return _a._base(w) if re.search(r"ை[சதகப]?்?$", w) else w


_GEN_ONLY = re.compile(rf"^{_GENERIC}$|^{_LANDMARK}$")
_NOT_PLACE = re.compile(r"^(?:அருகே|அருகில்|உள்ள|அடுத்த|மாவட்ட[஀-௿]*|மாநகர[஀-௿]*|நகரம்|மற்றும்|வீடு|வீட்டில்|வீட்டின்|ஒரு|அதே|அப்பகுதி|இப்பகுதி|அந்த|இந்த|அவரது|தனது|நேற்று|இன்று|காலை|மாலை|இரவு|[஀-௿]*பகல்|அதிகாலை|நள்ளிரவு|போலீசார்|சம்பவ[஀-௿]*|இடம்|இடத்தில்|நிலையில்|வகையில்|விசாரணையில்|சோதனையில்|மருத்துவமனையில்|"
                        r"தகராறில்|வழக்கில்|சிறையில்|போதையில்|ஆத்திரத்தில்|நிலையத்தில்|முதல்|தமிழ்நாடு|தமிழகம்|தமிழகத்தில்|டவுன்|நகராட்சி|தாலுகா|நிலையம்|விமான|மருத்துவ|பிரதான|எஸ்டேட்|எஸ்டேட்டில்|[஀-௿]*(?:யுள்ள|லுள்ள|வரும்|ுடன்|னர்|ார்)|குடித்[஀-௿]*|பேருந்து|பஸ்|ரயில்|மெயின்)$")


_STREET = re.compile(r"(?:தெரு|வீதி|காலனி|நகர்$|நகரில்$|நகரை(?:ச்)?$|நகரைச்$)")


def _names(head, parts):
    """the words of the small places this news tells (without their case endings)"""
    towns, near = _a._known_towns(), _p._near_towns()[0]
    out = []

    def take(place, sure=False):
        words = re.findall(rf"[{_TA}]+(?:\.[{_TA}]+)*", place)
        for w, after in zip(words, words[1:] + [""]):
            n = _nom(w)
            if _STREET.match(after) and len(n) >= 3 and not _GEN_ONLY.match(w) and not re.match(r"(?:அதே|அந்த|இந்த|ஒரு|மெயின்|பிரதான|முதல்)$", w):      # 'பெரியார் தெரு'
                out.append(n)
                continue
            if len(n) < 3 or n in towns or w in towns or _NOT_PLACE.match(w) or _NOT_PLACE.match(n) or _GEN_ONLY.match(w) or _GEN_ONLY.match(n) or _a.WIDE.search(n):
                continue
            if sure or _a._like_place(n) or n in near:
                out.append(n)
    for s in parts:
        for m in _MARK.finditer(s):
            take(m.group(2), True)
        for m in re.finditer(r"\S+(?=\s+சேர்ந்த)", s):      # '<place>-ஐச் சேர்ந்த'
            a = _a._place_start(s, m.start())
            if _a._town_of(s[a:m.end()], s)[0] is False:
                take(s[a:m.end()], True)
        for m in re.finditer(rf"[{_TA}]+(?:த்தில்|ட்டில்|யில்|லில்|வில்|ில்)(?![{_TA}])", s):
            n = _nom(m.group(0))
            if _a._like_place(n) or n in near or _GEN_ONLY.match(n) and re.match(r"(?:நகர்|காலனி|தெரு|வீதி|கிராமம்|தோட்டம்|குடியிருப்பு)$", n):
                a = _a._place_start(s, m.start())
                take(s[a:m.end()], a < m.start() and bool(_GEN_ONLY.match(n)))
        for m in re.finditer(rf"([{_TA}]+)\s+(?:{_LANDMARK}|கிராம[{_TA}]*|ஊராட்சி[{_TA}]*)", s):
            take(m.group(1))
    return sorted(set(out), key=len, reverse=True)


def _stem(n):
    return re.escape(re.sub(r"(?:ம்|்|ு)$", "", n)) if len(n) > 4 else re.escape(re.sub(r"்$", "", n))


def _near(town, text):
    return f"{town} அருகே" if re.search(rf"{_p._stem(town)}\s*(?:யை|ஐ|ை)?\s*(?:அருகே|அடுத்த|அருகில்|அருகேயுள்ள)|{re.escape(_a._acc(town))}\s+அடுத்த", text) else _p.town_in(town)


def _general(s, names, town, near):
    """one text with the town instead of the small places"""
    if not names or not s:
        return s
    unit = rf"(?:(?:{'|'.join(map(_stem, names))})[{_TA}]*)"
    lead = rf"(?:(?:{_p._stem(town)}|{re.escape(_a._acc(town))})(?:\s*,)?\s+(?:(?:அருகேயுள்ள|அருகிலுள்ள|அருகே|அருகில்|அடுத்துள்ள|அடுத்த)(?:\s+உள்ள)?\s+|மாவட்டம்\s*,?\s*)?)?"
    more = rf"(?:[\s,]+(?:{unit}|{_GENERIC}(?![{_TA}])))*"
    mark = rf"(?:[\s,]+(?:[{_TA}.]+\s+)?{_LANDMARK}(?![{_TA}]))?"
    tail = rf"(?:\s+(?:அருகேயுள்ள|அருகிலுள்ள|அருகே|அருகில்|அடுத்த|எதிரே|எதிரில்|பின்புறம்|பின்புறத்தில்|முன்பு|பகுதியில்)(?![{_TA}]))?(?:\s+உள்ள(?![{_TA}]))?"
    rx = re.compile(rf"(?<![{_TA}#.]){lead}(?:{_GENERIC}\s+)?{unit}{more}{mark}{more}{tail}")
    out, at = [], 0
    for m in rx.finditer(s):
        g = m.group(0)
        if _SAFE_AFTER.match(s[m.end():]) and not re.search(r"(?:ில்|உள்ள|அருகே)$", g):
            last = re.search(rf"[{_TA}]+$", g)
            if last and last.start():      # '<area> <station's town> போலீசார்': the station stays
                pass
            continue
        out.append(s[at:m.start()])
        at = m.end()
        after = s[at:]
        if re.match(r"\s+சேர்ந்த", after):
            out.append(_a._acc(town) + "ச்")
        elif re.search(r"(?:ில்|ுள்ள|உள்ள|அருகே|அருகில்|அடுத்த|எதிரே|எதிரில்|முன்பு|பின்புறம்)$", g):
            out.append(near)
        elif re.search(r"(?:யின்|ின்)$", g):
            out.append(f"{town} பகுதியின்")
        elif re.search(r"க்கு$", g):
            out.append(f"{town} பகுதிக்கு")
        else:
            out.append(town)
    out.append(s[at:])
    v = "".join(out)
    t, loc = re.escape(town), re.escape(near)
    v = re.sub(rf"{loc}[\s,]+(?:உள்ள\s+)?(?={loc})", "", v)
    v = re.sub(rf"(?:{t}\s+அருகே(?:\s+உள்ள)?|{re.escape(_a._acc(town))}\s+அடுத்த|{t}\s*,)\s+(?={loc})", "", v)
    v = re.sub(rf"(?<![{_TA}]){t}\s*,\s*(?={t}(?![{_TA}]))", "", v)
    v = re.sub(rf"(?<![{_TA}]){t}\s*,?\s+(?={re.escape(_p.town_in(town))}|{re.escape(_a._acc(town))}ச்)", "", v)
    v = re.sub(rf"(?<![{_TA}])({t})\s+{t}(?![{_TA}])", r"\1", v)
    v = re.sub(rf"(?<![{_TA}])({t}(?:\s+அருகே)?)\s+<b>\s*{t}\s*</b>", r"\1", v)
    v = re.sub(rf"(?<![{_TA}]){t}\s+(?=<b>\s*{re.escape(_p.town_in(town))})", "", v)
    v = re.sub(rf"(?:(?<=\n)|^|(?<=\. ))[^.\n]*அருகே\s+உள்ளது\s+{t}\s*\.[ \t]*", "", v)      # 'X is a village near town': nothing is left to tell
    v = re.sub(rf"([{_TA}]+\s+(?:அருகே|அடுத்த))(?:\s+உள்ள)?\s+(?:{loc}|{re.escape(_p.town_in(town))}|{t})(?![{_TA}])", r"\1", v)      # 'near the airport in town'
    v = re.sub(rf"({loc})\s*,?\s+(?:உள்ள\s+)?(?:ஒரு\s+)?(வீட்டில்|வீடு)(?![{_TA}])", r"\1 ஒரு \2", v)
    v = re.sub(r"[ \t]{2,}", " ", v)
    return re.sub(r"[ \t]+([,.])", r"\1", v)


def _hashes(s, names):
    """the small place's own hashtag goes"""
    return re.sub(rf"#(?:{'|'.join(map(_stem, names))})[{_TA}]*\s*", "", s) if names else s


def _read(story):
    import known_issues
    t = known_issues.texts(story)
    head = str(story.get("headline_ta") or story.get("tamil_headline") or t.get("headline") or "")
    return head, [head, str(t.get("script") or ""), str(t.get("caption") or ""), *map(str, t.get("cards") or []), *map(str, t.get("hook") or [])]


def _found(head, parts, loc=""):
    """(the town that is told, the small places that are not)"""
    whole = "\n".join(parts)
    if not at_home(head, whole):
        return "", [], ""
    names = _names(head, parts)
    town = _town(head, parts, names, loc)
    return town, [n for n in names if n != town and _nom(town) != n], whole


def told(t):
    """known_issues check; a fault in the check itself never stops a news"""
    try:
        head = str(t.get("headline") or "")
        parts = [head, str(t.get("script") or ""), str(t.get("caption") or ""), *map(str, t.get("cards") or []), *map(str, t.get("hook") or [])]
        _, names, _ = _found(head, parts)
        rest = [n for n in names if any(re.search(rf"(?<![{_TA}]){_stem(n)}[{_TA}]*(?!{_SAFE_AFTER.pattern})", p) and not _only_station(p, n) for p in parts)]
        if rest:
            return ("the crime happened in the accused person's own house, and its village, colony, street or landmark is told - tell only the town ('<town> அருகே ஒரு வீட்டில்'), "
                    "also in the place line of the caption and on the cards")
    except Exception as e:
        print("the house of the accused person was not checked:", str(e)[:100], flush=True)
    return ""


def _only_station(p, n):
    """the word stands only in the name of a police station, a court or a hospital"""
    return all(_SAFE_AFTER.match(p[m.end():]) for m in re.finditer(rf"(?<![{_TA}]){_stem(n)}[{_TA}]*", p))


def _take(story, names, town, whole):
    near = _near(town, whole)
    fix = lambda v: _hashes(_general(v, names, town, near), names)      # noqa: E731
    out = _a._each_text(story, fix)
    sp = out.get("slides_spec")
    as_text = isinstance(sp, str)
    sp = json.loads(sp) if as_text and sp.strip() else sp
    if isinstance(sp, dict) and isinstance(sp.get("loc"), str) and fix(sp["loc"]) != sp["loc"]:
        sp = dict(sp, loc=town)
        out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
    if isinstance(out.get("location"), str) and fix(out["location"]) != out["location"]:
        out["location"] = town
    return out


def repair(story):
    """a copy of the story with the town instead of the small place, or the story itself"""
    try:
        head, parts = _read(story)
        sp = story.get("slides_spec")
        try:
            sp = json.loads(sp) if isinstance(sp, str) and sp.strip() else sp
        except Exception:
            sp = None
        town, names, whole = _found(head, parts, f"{(sp or {}).get('loc') or ''} {story.get('location') or ''}" if isinstance(sp or {}, dict) else "")
        if not town or not names:
            return story
        out = _take(story, names, town, whole)
        head, parts = _read(out)
        again, rest, whole = _found(head, parts, town)      # a second place that stood beside the first one
        if again and rest:
            out = _take(out, rest, town, whole)
        return out
    except Exception as e:
        print("the house of the accused person was not taken out:", str(e)[:100], flush=True)
        return story
