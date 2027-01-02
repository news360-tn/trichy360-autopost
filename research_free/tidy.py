"""2 Jan 2027 (Erode RN-1214, Trichy RN-819, Karur RN-849): faults of the finished text that code can put right, so that the news still goes out:

  * a field line of the caption with nothing behind it ('🕘 நேரம் (எழும்பூர் - மதுரை):') goes; its value is told further down
  * a sentence that only says again what another sentence of the same text has said ('5 பேர் கைது செய்யப்பட்டனர்.' after '... மது விற்ற 5 பேர் கைது செய்யப்பட்டனர்.') goes
  * the line 'send this to those who use that road' goes from a news that is not about a road (a train, a fire, a crowd)

  repair(story)   a copy without these faults; a story without one comes back as it is
  told(t)         known_issues check: a fault is still there
Same file on all 7 pages."""
import json
import re

_TA = "஀-௿"
_CUT = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்த|மின்\s*விநியோக")
_FIELD = re.compile(rf"^\s*(?:🗓️?|📅|🕘|⏰|🕒|📞|👮|🏥|🎓|💰|📦|📍|🎟️?|📌)\s*[{_TA}][^:：\n]{{1,45}}[:：]\s*(?:[-–—.]|தெரியவில்லை|குறிப்பிடப்படவில்லை|unknown|N/?A)?\s*\.?\s*$", re.I)
_NEW = re.compile(r"^\s*(?:🗓|📅|🕘|⏰|🕒|📞|👮|🏥|🎓|💰|📦|📍|🎟|📌|📰|📢|🔔|🔖|💡|ℹ|⚠|🔋|#)")
_ROAD_LINE = re.compile(r"அந்தச்?\s*சாலையில்\s*பயணிப்பவர்களுக்கு|அந்தப்?\s*பகுதியில்\s*வாகனம்\s*ஓட்டும்|அந்த\s*வழியாகச்\s*செல்லும்\s*உங்கள்\s*நண்பர்கள்\s*கவனமாக|அந்த\s*வழியில்\s*வேலைக்குச்\s*செல்லும்|அந்த\s*வழியாகப்\s*பயணம்\s*செய்யும்")
_KEEP = re.compile(r"பின்தொடரு|அனுப்புங்கள்|Follow|Share|LINK|https?:|#")


def _sents(s):
    return [x for x in re.split(r"(?<=[^.\s][^.\s][^.\s][.!?])\s+", s) if x.strip()]


def _words(s):
    return re.findall(rf"[{_TA}]+|[A-Za-z]+|\d+(?:[.,]\d+)*", s)


def _again(a, b):
    """the sentence a says nothing that b has not said"""
    x, y = _words(a), _words(b)
    if len(x) < 3 or len(x) > len(y):
        return False
    if any(y[i:i + len(x)] == x for i in range(len(y) - len(x) + 1)):
        return True
    p, q = set(x), set(y)
    return len(x) >= 6 and len(p & q) >= 0.9 * len(p | q) and {w for w in p if w[0].isdigit()} == {w for w in q if w[0].isdigit()}


def _twice(lines):
    """(line, sentence) numbers of the sentences that go: the shorter one of two that say the same"""
    flat = [(i, j, s) for i, ln in enumerate(lines) for j, s in enumerate(_sents(ln))]
    out = set()
    for i, j, s in flat:
        if _KEEP.search(s) or re.search(r"\.\S", s.strip()) or len(flat) - len(out) <= 3:      # '.x' = initials, not a sentence
            continue
        for k, m, t in flat:
            if (k, m) == (i, j) or (k, m) in out or _KEEP.search(t):
                continue
            if _again(s, t) and (len(_words(s)) < len(_words(t)) or (k, m) < (i, j)):
                out.add((i, j))
                break
    return out


def _without(s):
    lines = s.split("\n")
    out = _twice(lines)
    if not out:
        return s
    new = []
    for i, ln in enumerate(lines):
        if any(a == i for a, _ in out):
            ln = " ".join(x for j, x in enumerate(_sents(ln)) if (i, j) not in out)
            if not ln.strip():
                continue
        new.append(ln)
    return "\n".join(new)


def _empty(lines):
    """the numbers of the field lines with nothing behind them and no list under them"""
    out = []
    for i, ln in enumerate(lines):
        if _FIELD.match(ln):
            after = lines[i + 1] if i + 1 < len(lines) else ""
            if not after.strip() or _NEW.match(after):
                out.append(i)
    return out


def _story_block(cap):
    """(before, the full-details block, after) of a caption: a sentence is only said twice inside the block"""
    m = re.search(r"(?m)^📰[^\n]*:\s*$\n", cap)
    if not m:
        return cap, "", ""
    end = re.search(r"\n(?=\n|📍|#|🔋)", cap[m.end():])
    b = m.end() + (end.start() if end else len(cap[m.end():]))
    return cap[:m.end()], cap[m.end():b], cap[b:]


_ON_ROAD = re.compile(r"(?:பைக்|லாரி|(?<![஀-௿])கார்(?![஀-௿])|(?<![஀-௿])கார்[கமி]|காரில்|பஸ்|பேருந்து|வேன்|ஆட்டோ|டூ\s*வீலர்|இருசக்கர|வாகன|மொபட்|மொபெட்|டிராக்டர்|டிப்பர்|ஸ்கூட்டர்|சாலை|ரோடு|ரோட்டில்|மலைப்பாதை|மேம்பால)")
_NO_ROAD = re.compile(r"ரயில்|ரெயில்|தீ\s*விபத்|தீப்பிடி|தீப்பற்றி|வெடி|ரேக்ளா|பந்தய|விமான|(?:பஸ்|பேருந்து)\s*(?:ஸ்டாண்ட|நிலைய)[஀-௿]*(?![^\n]*(?:மோதி|விபத்))")


def _off_road(head, script, category=""):
    """the news is not about a road: a train, a fire, an explosion, a crowd at the bus stand"""
    return bool(_NO_ROAD.search(head) or not _ON_ROAD.search(head + " " + script))


def _caption(cap):
    lines = cap.split("\n")
    gone = set(_empty(lines))
    cap = "\n".join(x for i, x in enumerate(lines) if i not in gone) if gone else cap
    a, b, c = _story_block(cap)
    return a + _without(b) + c


def _clean(story):
    out = dict(story)
    head = str(out.get("headline_ta") or out.get("tamil_headline") or "")
    script, cap = out.get("reel_script"), out.get("caption")
    cut = _CUT.search(head)
    if isinstance(cap, str) and isinstance(script, str) and (_ROAD_LINE.search(cap) or _ROAD_LINE.search(script)) and not cut and _off_road(head, script, str(out.get("category") or "")):
        script = " ".join(x for x in _sents(script) if not (_ROAD_LINE.search(x) and "அனுப்புங்கள்" in x))
        cap = "\n".join(x for x in cap.split("\n") if not (_ROAD_LINE.search(x) and "அனுப்புங்கள்" in x))
    if isinstance(script, str) and not cut:
        script = _without(script)
    if isinstance(cap, str) and not cut:
        cap = _caption(cap)
    for k, v in (("reel_script", script), ("caption", cap)):
        if isinstance(v, str) and v != out.get(k):
            out[k] = v
    sp = out.get("slides_spec")
    as_text = isinstance(sp, str)
    sp = json.loads(sp) if as_text and sp.strip() else sp
    if isinstance(sp, dict):
        sp = json.loads(json.dumps(sp, ensure_ascii=False))
        new = False
        for sl in sp.get("slides") or []:
            ls = sl.get("lines")
            if isinstance(ls, list) and len(ls) > 1:
                keep = [x for i, x in enumerate(ls) if not (isinstance(x, str) and i == len(ls) - 1 and _FIELD.match(re.sub(r"<[^>]+>", "", x)))]
                if keep != ls:
                    sl["lines"], new = keep, True
        if new:
            out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
    return out


def repair(story):
    """a copy without the faults; anything unexpected leaves the story as it is"""
    try:
        out = _clean(story)
        return story if all(out.get(k) == story.get(k) for k in ("reel_script", "caption", "slides_spec")) else out
    except Exception as e:
        print("the finished text was not tidied:", str(e)[:100], flush=True)
        return story


def told(t):
    """known_issues check"""
    try:
        head, script, cap = (str(t.get(k) or "") for k in ("headline", "script", "caption"))
        if _CUT.search(head):
            return ""
        d = {"headline_ta": head, "reel_script": script, "caption": cap}
        out = _clean(d)
        if out.get("caption") != cap and _empty(cap.split("\n")):
            return "a field line of the caption has nothing behind it (for example 'நேரம்:') - write the value behind the label on the same line, or leave the line out"
        if out.get("caption") != cap or out.get("reel_script") != script:
            return "a sentence says again what another sentence has said, or the send line is about a road the news is not about - every sentence must tell something new"
    except Exception as e:
        print("the finished text was not checked:", str(e)[:100], flush=True)
    return ""
