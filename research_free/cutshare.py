"""owner 13 Dec (Salem Minnal's power cuts: "சேலம் மாவட்டத்தில் நாளை மின்தடை / மாநகரம், அஸ்தம்பட்டி" 4,028 shares and "சேலம் மாவட்டத்தில்
நாளை (நவம்பர் 27) 11 பகுதிகளில் மின்தடை" 1,571 shares / 109k views, against "தம்மம்பட்டி பகுதிகளில் டிச.9 மின்தடை" 19 shares; our Salem 360
posts of the same cuts 126, 2 and 0+2 shares): a POWER CUT is written for SHARES - the same rules on all 7 pages.

  * headline + caption line 1: "<district> மாவட்டத்தில் நாளை (டிசம்பர் 14) 11 பகுதிகளில் மின்தடை: காலை 9 – மாலை 5" - the AREA COUNT when
    3+ areas; "<district> மாநகரம் உட்பட 11 பகுதிகளில் ..." when the list has the district city's own areas; never "14-12-2026"
  * cover: hl1 "<district> மாவட்டத்தில் நாளை (டிச.14) மின்தடை", hl2 (yellow) "மாநகரம், <best-known area>" or the best 1-2 areas;
    the top tag "மின் தடை" and the 📍 chip "<district> மாநகரம்" / "<district> மாவட்டம்"
  * a SHARE line before the follow sentence of the voice and in the caption, the 🔋 tip and #<City>PowerCut #<lead area>
  * a cut of a day for which this page already POSTED another cut: "<district> மாவட்டத்தில் நாளை (date) கூடுதல் N பகுதிகளில் மின்தடை"
  * a cut of TODAY that started more than an hour ago but runs on: "<district> மாவட்டத்தில் இன்று <end> வரை மின்தடை நீடிக்கும்"

Everything comes from the story's own text (its area list, day and time) - nothing is invented. apply() runs again safely on its own
result (the writer, file_story and cut_template all call it). Never raises: any error leaves the story as it was."""
import datetime
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent / "poster") not in sys.path:
    sys.path.append(str(HERE.parent / "poster"))

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
SHORT = ["ஜன.", "பிப்.", "மார்ச் ", "ஏப்.", "மே ", "ஜூன் ", "ஜூலை ", "ஆக.", "செப்.", "அக்.", "நவ.", "டிச."]
CITY_EN = {"coimbatore": "Coimbatore", "salem": "Salem", "erode": "Erode", "karur": "Karur", "tirupur": "Tiruppur", "trichy": "Trichy",
           "news": "Namakkal", "namakkal": "Namakkal"}
SHARE_VOICE = "உங்கள் பகுதி குடும்பத்தினர், நண்பர்களுக்கு இந்த தகவலை ஷேர் செய்யுங்கள்."
LEGACY_SHARE_CAPTION = "📢 உங்கள் பகுதி குடும்பத்தினர், நண்பர்களுக்கு இந்த தகவலை Share செய்யுங்கள்."
# owner 21 Dec (power-cut posts lost their shares: 2-5% share rate before 16 Dec, ~0.2% now): a short share call, spoken (under 3 s, after the last
# area, before the follow line), in the caption and on the end card - 'your town? share it' + 'tag your neighbours'
CTA_VOICE = "உங்கள் ஊரா, ஷேர் பண்ணுங்க."
SHARE_WORD = "ஷேர் பண்ணுங்க"
CTA_CARD = "📢 உங்கள் ஊரா? ஷேர் பண்ணுங்க"
SHARE_CAPTION = "📢 உங்கள் ஊரா? ஷேர் பண்ணுங்க!\n👥 அக்கம்பக்கத்தினரையும் Tag பண்ணுங்க."
TIP = "🔋 மொபைல் சார்ஜ், குடிநீர் போன்றவற்றை முன்கூட்டியே தயார் செய்துகொள்ளுங்கள்."
CHANGE = re.compile(r"ரத்து|ஒத்திவை|ஒத்தி\s*வை|தள்ளிவை|மாற்றம்|மாற்றப்|cancel|postpone", re.I)
_PART = r"(காலை|முற்பகல்|மதியம்|பிற்பகல்|மாலை|இரவு)"
START_END = re.compile(_PART + r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி)?\s*(?:முதல்|மணிமுதல்)\s*(?:" + _PART +
                       r"?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி)?\s*வரை)?")
DMY = re.compile(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](20\d\d)\b")
MD = re.compile(r"(" + "|".join(MONTHS) + r")\s*(\d{1,2})")


def log(*a):
    print("cut share:", *a, flush=True)


def _page():
    name = (os.environ.get("GITHUB_REPOSITORY") or HERE.parent.name).split("/")[-1].lower()
    return name.split("360")[0] if "360" in name else name


def _district():
    try:
        import allnews
        return (getattr(allnews, "SECTION_NAMES", ()) or ("",))[0]
    except Exception:
        return ""


def _city_stems():
    try:
        import allnews
        return tuple(w for w in getattr(allnews, "CITY_AREAS", []) if not w.isascii() and not w.startswith("மாநகராட்சி") and len(w) >= 3)
    except Exception:
        return ()


def _isp(*texts):
    try:
        import freshness
        if hasattr(freshness, "is_power_cut"):
            return bool(freshness.is_power_cut(*texts))
        from powercut_compat import is_power_cut      # Namakkal keeps the power-cut helpers there
        return bool(is_power_cut(*texts))
    except Exception:
        return bool(re.search(r"மின்\s*தடை|மின்தடை|power\s*(?:cut|shut)", " ".join(str(t or "") for t in texts), re.I))


def _cday(head, published):
    try:
        import freshness
        if hasattr(freshness, "cut_day"):
            return freshness.cut_day(head, published)[0]
        from powercut_compat import cut_day
        return cut_day(head, published)[0]
    except Exception:
        return None


def is_cut(d):
    head = str((d or {}).get("tamil_headline") or "")
    return _isp(head, d.get("english_headline"), d.get("category")) and not CHANGE.search(head)


def _spec(d):
    sp = d.get("slides_spec")
    if isinstance(sp, str):
        try:
            return json.loads(sp), True
        except Exception:
            return None, True
    return (sp if isinstance(sp, dict) else None), False


def _hour(part, h, mi):
    h, mi = int(h), int(mi or 0)
    if part in ("மதியம்", "பிற்பகல்", "மாலை", "இரவு") and h < 12:
        h += 12
    elif not part and h <= 7:
        h += 12      # "2 மணி வரை" with no part of day = 2 pm (cuts run in daytime)
    return min(h, 23), mi


def times(text):
    """(start, end, long, short) of the first time window: start/end as (h, m) or None; long 'காலை 9 மணி முதல் மாலை 5 மணி வரை'"""
    m = START_END.search(text or "")
    if not m:
        return None
    p1, h1, m1, p2, h2, m2 = m.groups()
    start = _hour(p1 or "காலை" if int(h1) >= 6 else p1, h1, m1)
    lab = lambda p, h, mi: f"{p + ' ' if p else ''}{h}{'.' + mi if mi else ''}"
    if not h2:
        return start, None, f"{lab(p1, h1, m1)} மணி முதல்", f"{lab(p1, h1, m1)} மணி முதல்"
    end = _hour(p2, h2, m2)
    return start, end, f"{lab(p1, h1, m1)} மணி முதல் {lab(p2, h2, m2)} மணி வரை", f"{lab(p1, h1, m1)} – {lab(p2, h2, m2)}"


TIME_LIST = re.compile(r"^\s*(?:🕘|⏰|🕙|🕐)\s*(?:நேரம்\s*\d*\s*[:：]\s*)?((?:காலை|மதியம்|மாலை|இரவு|பிற்பகல்)[^:：\n]*?மணி\s*வரை)\s*[:：]\s*(.+)$")
BAT_LINE = re.compile(r"^\s*(?:🔋|🔌)\s*((?:[஀-௿.]+\s*){1,6}?)\s*(?:துணை\s*மின்\s*நிலைய(?:ம்|த்தில்)?\s*)?[:：]\s*(.+)$")      # owner 21 Dec (Tirupur RN-947: '🔋 நல்லூர்: a, b' lines - the voice said only 'நல்லூர்.')
LIST_LINE = re.compile(r"^\s*(?:📍\s*(?:பகுதிகள்|மின்தடை பகுதிகள்|இடங்கள்)\s*:|(?:🕘|⏰|🕙|🕐)\s*(?:நேரம்\s*\d*\s*[:：]\s*)?(?:காலை|மதியம்|மாலை|இரவு|பிற்பகல்)[^:\n|]{0,70}?மணி\s*வரை\s*[:：]|(?:🏘️?|🔋|🔌)\s*[^:\n|]{0,60}:|[^:\n|]{0,60}துணை\s*மின்\s*நிலைய[^:\n|]{0,20}:)\s*(.+)$")


def list_lines(cap):
    """owner 13 Dec (Coimbatore RN-1181: 47 areas under 3 substation lines '🏘️ <substation> துணை மின் நிலையம்: a, b, c' were counted
    as '3 பகுதிகளில்'): every area-list line of the caption - '📍 பகுதிகள்: ...', '🏘️ <substation>: ...', '<x> துணை மின் நிலையம்: ...'.
    The footer '📍 <place> | <date>' is not a list."""
    out = []
    for ln in str(cap or "").split("\n"):
        if "|" in ln or ln.strip().startswith("#"):
            continue
        m = LIST_LINE.match(ln)
        if m and "," in m.group(1):
            out.append(m.group(1))
    return out


def split_areas(text):
    """the areas of one list line ('a, b மற்றும் c பகுதிகள்.' -> [a, b, c])"""
    t = re.sub(r"\s*(?:ஆகிய|உள்ளிட்ட)?\s*(?:பகுதிகள்|பகுதிகளில்|இடங்கள்)\s*[.]?\s*$", "", str(text or "").strip())
    parts = re.split(r"\s*(?:,|،|(?<![஀-௿])மற்றும்(?![஀-௿]))\s*", t)      # owner 14 Dec: \b never matched beside Tamil letters - 'a மற்றும் b' was lost
    return [a.strip(" .;") for a in parts if a.strip(" .;") and len(a.strip(" .;")) <= 40]


def areas_of(d):
    """the story's areas, best-known first (the caption's 📍 list when there is one, else every known place the text names)"""
    cap = str(d.get("caption") or "")
    district = _district()
    lists = list_lines(cap)
    if lists:
        areas = [a for ln in lists for a in split_areas(ln)]
    else:
        try:
            import allnews
            text = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script")) + " " + cap.split("#")[0]
            own = tuple(getattr(allnews, "OWN_NAMES", ()) or ())
            seen = []
            for a in allnews.places_in(text):
                i = text.find(a)
                if i >= 0 and not (own and a.startswith(own)) and not (district and a.startswith(district)):
                    seen.append((i, a))
            areas = [a for _, a in sorted(seen)]
        except Exception:
            areas = []
    areas = [a for a in dict.fromkeys(areas) if a and not (district and a in (district, district + " மாவட்டம்"))]
    try:
        import validate as V
        import cut_template as T
        areas = V.fame_order(areas, counts=T._area_counts())
    except Exception:
        pass
    return areas


def foreign_town(name):
    """owner 25 Dec (Trichy, the 24 Dec cut never filed): True when the name alone reads as a town of ANOTHER district. 'நெய்வேலி' in a
    Trichy notice is a small village, but the headline 'நெய்வேலி பகுதியில் ...' was refused as Cuddalore news"""
    try:
        import allnews
        t = f"{name} பகுதியில் மின்தடை"
        return bool(allnews.other_district(t)) and not allnews.has_place(t)
    except Exception:
        return False


def lead_areas(areas):
    """the areas that may open the headline / voice / cover: without the namesakes of another district's town. A list that is mostly
    another district's stays as it is (cuttown reads it with that district's towns)"""
    areas = list(areas or [])
    own = [a for a in areas if not foreign_town(a)]
    return own if len(own) * 2 > len(areas) else areas


def towns_named(d, areas=()):
    """owner 13 Dec (RN-1181: the cover read 'கூடுதல்: செட்டிபாளையம்' - a village - while the notice is for the Pollachi / Negamam /
    Udumalai side): the big TOWNS the headline / voice name (rank 2 in the page's place lists), in the order they come - the cover and
    the area hashtag use these when the area list itself is only villages. [] when none."""
    try:
        import validate as V
        rank = V._place_rank() or {}
        if not rank:
            return []
        district = _district()
        text = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script"))[:600]
        out = []
        for w in re.findall(r"[\u0B80-\u0BFF.]+", text):
            r = V._lead_rank(w.strip("."), rank)
            if r and r[1] == 2 and r[0] not in out and not (district and r[0].startswith(district)):
                out.append(r[0])
        for a in areas:
            r = V._lead_rank(a, rank)
            if r and r[1] == 2 and r[0] not in out:
                out.append(r[0])
        return out
    except Exception:
        return []


def city_in(areas, text=""):
    stems = _city_stems()
    if any(a.startswith(stems) for a in areas if stems):
        return True
    return bool(re.search(r"மாநகர(?:ம்|த்தில்|ப்\s*பகுதி)", text or ""))


def cut_date(d, today=None):
    """(date or None, 'நாளை' / 'இன்று' / '') of the cut, from the story's own words"""
    today = today or datetime.datetime.now(IST).date()
    text = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script"))[:1500]
    h_ = str(d.get("tamil_headline") or "")
    word = ("நாளை மறுநாள்" if re.search(r"நாளை\s*மறு\s*நாள்|நாளை\s*மறுதினம்", h_) else "நாளை" if "நாளை" in h_
            else "இன்று" if "இன்று" in h_ else "")      # owner 13 Dec: the second day of a split notice is 'நாளை மறுநாள்'
    for rx in (MD, DMY):
        m = rx.search(str(d.get("tamil_headline") or "")) or rx.search(text)
        if not m:
            continue
        try:
            if rx is MD:
                mo, dy = MONTHS.index(m.group(1)) + 1, int(m.group(2))
                yr = today.year + (1 if mo < today.month - 6 else 0)
            else:
                dy, mo, yr = int(m.group(1)), int(m.group(2)), int(m.group(3))
            day = datetime.date(yr, mo, dy)
            want = {0: "இன்று", 1: "நாளை", 2: "நாளை மறுநாள்"}.get((day - today).days, "")
            if not word or (word != want and want):      # the printed date decides the day word (a 15 Dec cut written on 13 Dec is நாளை மறுநாள்)
                word = want
            return day, word
        except Exception:
            continue
    if word == "நாளை மறுநாள்":
        return today + datetime.timedelta(days=2), word
    if word == "நாளை":
        return today + datetime.timedelta(days=1), word
    if word == "இன்று":
        return today, word
    return None, ""


def _dated(word, day, short=False, days=None):
    """owner 14 Dec (the power-cut format): 'நாளை (டிசம்பர் 15)', '(டிசம்பர் 16) நாளை மறுநாள்', 'இன்று (டிசம்பர் 14)', a later day
    'டிசம்பர் 18' and a notice of several days 'டிசம்பர் 15, 16' (the dates alone - no day word)"""
    if not day:
        return word
    when = f"{SHORT[day.month - 1]}{day.day}".replace("  ", " ") if short else f"{MONTHS[day.month - 1]} {day.day}"
    more = [x for x in (days or []) if x > day]
    if more and all(x.month == day.month for x in more):      # owner 13 Dec (RN-1181, a 14 AND 15 Dec cut): every day is named
        when += ", " + ", ".join(str(x.day) for x in more)
    elif more:
        when += ", " + ", ".join(_dated("", x, short) for x in more)
    if more or not word:
        return when
    return f"({when}) {word}" if word == "நாளை மறுநாள்" else f"{word} ({when})"


MORE_DAY = re.compile(r"^(?:ஆம்|ம்|-?ஆம்)?\s*(?:தேதி(?:களில்|யில்|யும்)?)?\s*(?:,|மற்றும்|&|–|-|முதல்)\s*(?:(" + "|".join(MONTHS) +
                      r")\s*)?(\d{1,2})(?!\d)(?!\s*(?:பகுதி|இடங்|ஊர்|கிராம|மணி|நாள்))")


def cut_days(d, day):
    """owner 13 Dec: every day of a cut that runs on more than one day ('டிசம்பர் 14ஆம் தேதி மற்றும் டிசம்பர் 15ஆம் தேதிகளில்',
    'டிசம்பர் 14, 15') - [day] when the notice names one day. Only the days right after the first one (at most 6) are taken."""
    if not day:
        return []
    out = [day]
    text = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script", "caption"))[:3000]
    for m in MD.finditer(text):
        try:
            mo, dy = MONTHS.index(m.group(1)) + 1, int(m.group(2))
        except Exception:
            continue
        if (mo, dy) != (day.month, day.day):
            continue
        rest, cur = text[m.end():], day
        while True:
            n = MORE_DAY.match(rest)
            if not n:
                break
            mo2 = MONTHS.index(n.group(1)) + 1 if n.group(1) else cur.month
            try:
                nxt = datetime.date(cur.year + (1 if mo2 < cur.month else 0), mo2, int(n.group(2)))
            except ValueError:
                break
            if not (cur < nxt <= day + datetime.timedelta(days=6)):
                break
            out.append(nxt)
            cur, rest = nxt, rest[n.end():]
        if len(out) > 1:
            break
    return sorted(set(out))


def _fit(text, n):
    return text if len(text) <= n else ""


def earlier_posted(day, recent, own_source=""):
    """the story id of a POSTED (or queued) power cut of the same cut day in this page's Sheet rows ('' = none)"""
    if not day or not recent:
        return ""
    for r in recent:
        h = str(r.get("headline_ta") or "")
        if not h or CHANGE.search(h) or not _isp(h):
            continue
        if own_source and str(r.get("source") or "") == own_source:
            continue
        st = str(r.get("post_status") or "").lower()
        posted = st.startswith(("posted", "partly")) or any(str(v).startswith("http") for k, v in r.items() if str(k).endswith("_link"))
        if not posted:
            continue
        if _cday(h, r.get("published") or r.get("researched")) == day:
            return str(r.get("story_id") or "posted")
    return ""


def lead_town(head):
    """the big TOWN a headline already opens with ('சத்தியமங்கலத்தில் நாளை ...' -> 'சத்தியமங்கலம்'), else '' - owner 13 Dec: our most
    shared cuts of 14 days opened with a big town (Erode சத்தியமங்கலம் 3,910 shares, Tirupur அவிநாசி 992) - that town stays first"""
    try:
        import validate as V
        rank = V._place_rank() or {}
        r = V._lead_rank(V._lead_word(head), rank)
        return r[0] if r and r[1] == 2 else ""
    except Exception:
        return ""


def headline(district, word, day, n, city, tm, extra=False, ongoing_end="", town="", days=None, main=""):
    """the share headline (or '' when the facts are not enough).
    owner 18 Dec (Kovai Minnal's Irugur reel 24,753 views / 578 shares vs ours 1,162 / 5): the whole fact in one line -
    "<district> மாவட்டத்தில் நாளை (டிசம்பர் 19) மின்தடை: <main area> உள்ளிட்ட பகுதிகளில் காலை 10 மணி முதல் பிற்பகல் 3 மணி வரை";
    the cover keeps the part before ':' (hl1) and the time below it (hl2)"""
    if not district:
        return ""
    when = _dated(word, day, days=days)
    if ongoing_end:
        return f"{district} மாவட்டத்தில் இன்று {ongoing_end} வரை மின்தடை நீடிக்கும்"
    lbl = main_label(district, main) if main and main != district else ""
    if lbl == "மாநகரப்":
        tail = "மாநகரப் பகுதிகளில்"
    elif lbl:
        tail = f"{lbl} உள்ளிட்ட பகுதிகளில்" if (n or 0) > 1 else f"{lbl} பகுதியில்"
    else:
        tail = ""
    if tm and len(tm) > 2 and tm[2]:
        tail = f"{tail} {tm[2]}".strip()
    base = f"{district} மாவட்டத்தில் {when} மின்தடை"
    return (f"{base}: {tail}" if tail else base).replace("  ", " ")


def main_label(district, main):
    """the area without the district word: 'கோவை மேட்டுப்பாளையம்' -> 'மேட்டுப்பாளையம்'; 'கோவை மாநகரம்' -> 'மாநகரப்'"""
    if main.startswith(district):
        rest = main[len(district):].strip()
        return "மாநகரப்" if (rest.startswith("மாநகர") or not rest) else rest
    return main


def opening(district, main):
    """'கோவை செஞ்சேரிபுதூர் பகுதியில்' - never the district twice ('கோவை கோவை மாநகர' -> 'கோவை மாநகரப் பகுதியில்')"""
    if main.startswith(district):
        rest = main[len(district):].strip()
        return f"{district} மாநகரப் பகுதியில்" if rest.startswith("மாநகர") or not rest else f"{district} {rest} பகுதியில்"
    return f"{district} {main} பகுதியில்"


def count_line(n, extra=False):
    """owner 21 Dec: the '📌 N பகுதிகளில் மின்தடை' line is gone (nobody shared those posts); the count lives in the spoken / on-screen hook only"""
    return ""


COUNT_LINE = re.compile(r"[ \t]*📌\s*(?:கூடுதல்\s+)?\d{1,3}\s+பகுதிகளில்\s+மின்தடை\.?")


def no_count(text):
    """the headline / caption without any '📌 N பகுதிகளில் மின்தடை' count line or suffix"""
    t = COUNT_LINE.sub("", str(text or ""))
    return re.sub(r"\n{3,}", "\n\n", t).strip() if "\n" in t else re.sub(r"\s{2,}", " ", t).strip()


def voice_open(script, district, main, word):
    """owner 13 Dec 21:58: voice sentence 1 is exactly '<district> <main area> பகுதியில் நாளை மின்தடை.' - the writer's own first sentence
    stays after it when it carries the date / time (digits), else it is replaced"""
    s = str(script or "").strip()
    if not (district and word):
        return s
    first = f"{district} மாவட்டத்தில் {word} மின்தடை."
    if s.startswith(first):
        return s
    parts = re.split(r"(?<=[.!?])\s+", s, maxsplit=1)
    if parts and re.search(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்த", parts[0]) and not re.search(r"மணி|\d[.:]\d", parts[0]):      # a time stays
        rest = parts[1] if len(parts) > 1 else ""
        m = re.search("(?:" + "|".join(MONTHS) + r")\s*\d{1,2}(?:\s*(?:-?ஆம்|ம்)\s*தேதி(?:யும்|களில்)?)?", parts[0])
        if m and not re.search("|".join(MONTHS), rest[:80]):      # the writer's date moves into sentence 2
            rest = f"{m.group(0).strip()} {rest}".strip()
        if m or not re.search(r"\d", parts[0]):
            s = rest
    return f"{first} {s}".strip()


REASON = "பராமரிப்பு பணி காரணமாக இந்த மின்தடை."
_REASON_RX = re.compile(r"((?:[஀-௿]+\s+){0,3}பணி(?:கள்|களின்|யின்)?)\s*(?:காரணமாக|நடைபெறுவதால்|நடைபெற\s*உள்ளதால்|மேற்கொள்ளப்படுவதால்)")
SUB_LINE = re.compile(r"^\s*[^஀-௿A-Za-z]*\s*((?:[஀-௿.]+\s*){1,6}?)\s*துணை\s*மின்\s*நிலைய(?:ம்|த்தில்|த்திற்கு)?[^:：\n]{0,20}[:：]\s*(.+)$")


def reason_line(d):
    """owner 14 Dec: the voice's reason line - the notice's own reason when it names one ('மின் பாதை மாற்றும் பணி காரணமாக இந்த
    மின்தடை.'), else 'பராமரிப்பு பணி காரணமாக இந்த மின்தடை.' (monthly / routine maintenance is that same line)"""
    text = " ".join(str(d.get(k) or "") for k in ("reel_script", "caption"))
    m = _REASON_RX.search(text)
    if not m:
        return REASON
    words = [w for w in m.group(1).split() if not w.startswith(("இந்த", "இதனால்", "மேலும்", "என்று", "நாளை", "இன்று", "மின்தடை"))]
    phrase = re.sub(r"பணி(?:கள்|களின்|யின்)$", "பணி", " ".join(words)).strip()
    if not phrase or phrase == "பணி" or "பராமரிப்" in phrase or re.search(r"\d|" + "|".join(MONTHS), phrase):
        return REASON
    return f"{phrase} காரணமாக இந்த மின்தடை."


def groups_of(d, areas=None):
    """[{'name', 'areas'}] of a power-cut story, substation by substation: the notice's own list (_cut_subs), else the caption's
    '<substation> துணை மின் நிலையம்: a, b, c' lines, else its '📍 பகுதிகள்:' list (no substation name), else the story's areas"""
    if d.get("_cut_subs"):
        return [{"name": s.get("name") or "", "areas": list(s.get("areas") or [])} for s in d["_cut_subs"] if s.get("areas")]
    out, plain = [], []
    for ln in str(d.get("caption") or "").split("\n"):
        if "|" in ln or ln.strip().startswith("#"):
            continue
        mt = TIME_LIST.match(ln)
        if mt and "," in mt.group(2):      # owner 21 Dec (Coimbatore RN-1374: '🕘 <time>: a, b' lines were not read - the writer's voice stayed)
            a = split_areas(mt.group(2))
            if a:
                out.append({"name": "", "time": mt.group(1).strip(), "areas": a})
            continue
        m = SUB_LINE.match(ln) or BAT_LINE.match(ln)
        if m:
            a = split_areas(m.group(2))
            if a:
                out.append({"name": re.sub(r"\s+", " ", m.group(1)).strip(" ."), "areas": a})
            continue
        m = LIST_LINE.match(ln)
        if m:
            plain += split_areas(m.group(1))
    if out:
        return out
    plain = plain or list(areas or [])
    return [{"name": "", "areas": list(dict.fromkeys(plain))}] if plain else []


def spoken_area(a):
    """owner 21 Dec: a bracket in an area name is not spoken - 'ஆர்.எஸ்.புரம்(ஒரு பகுதி)' -> 'ஆர்.எஸ்.புரம்', 'சம்பந்தம் ரோடு(கிழக்கு' -> 'சம்பந்தம் ரோடு'"""
    a = str(a or "")
    if ")" in a and "(" not in a:      # the tail of a bracket the list split at its comma ('மேற்கு)')
        return ""
    a = re.sub(r"\s*\([^)]*\)?", "", a)
    a = re.sub(r"\s+ஒரு\s*பகுதி$", "", a)
    a = re.sub(r"(?<![A-Za-z])E\.?\s?B\.?(?![A-Za-z])", "இ.பி.", a)      # owner 21 Dec (RN-1335 held for 'EB' in its voice): no English letters spoken
    return a.strip(" .,;")


def owner_voice(district, vword, reason, groups, follow="", main="", day=None, time_long=""):
    """owner 14 Dec (Karur 15 Dec example) - the WHOLE voice of a power cut, nothing else spoken (no count, no time):
    '<district> மாவட்டத்தில் நாளை மின்தடை.' / the reason line / per substation '<name> துணை மின் நிலையம்.' then its areas
    'a, b, c.' (the follow line the posting adds to every reel stays last)"""
    # owner 21 Dec: the main area and the date first, then the time ('கவுந்தப்பாடி பகுதியில் நாளை, டிசம்பர் 22 அன்று, காலை 9 மணி முதல்
    # மாலை 5 மணி வரை மின்தடை.'), the reason, then substation by substation its areas - no bracket part spoken
    lbl = main_label(district, main) if (main and district and main != district) else ""
    lbl = spoken_area(re.split(r"\s*,\s*|\s+மற்றும்\s+", lbl)[0]) if lbl and lbl != "மாநகரப்" else lbl      # a substation named after several towns opens with the first
    lead = (f"{district} மாநகரப் பகுதிகளில்" if lbl == "மாநகரப்" else f"{district} {lbl} பகுதியில்") if lbl else f"{district} மாவட்டத்தில்"      # owner 21 Dec 09:00: 'கோவை கணபதி பகுதியில்'
    n_ = len({x for g in groups for x in (spoken_area(a) for a in g["areas"]) if x})

    date_ = f"{MONTHS[day.month - 1]} {day.day}" if day else ""
    near_ = vword in ("இன்று", "நாளை", "நாளை மறுநாள்") and bool(date_)
    when_ = vword if near_ else f"{vword} அன்று," if vword else ""      # a near day is 'நாளை' in the hook (the date follows in sentence 2 and stays on screen); a far day names its date
    # owner 21 Dec (strong hook): sentence 1 holds the WHOLE point - place, number of areas, day, date and time - so the first 3-5 seconds tell it all:
    # 'கோவை கணபதி உட்பட 49 பகுதிகளில் நாளை, டிசம்பர் 22, காலை 9 முதல் மாலை 5 மணி வரை மின்தடை.'
    if n_ >= 3:
        lead = (f"{district} மாநகரம் உட்பட {n_} பகுதிகளில்" if lbl == "மாநகரப்" else f"{district} {lbl} உட்பட {n_} பகுதிகளில்") if lbl else f"{district} மாவட்டத்தில் {n_} பகுதிகளில்"
    said_ = re.sub(r"^(.*?\d)\s*மணி(?=\s+முதல்)", r"\1", time_long or "", count=1) if time_long else ""      # 'காலை 9 மணி முதல் மாலை 5 மணி வரை' -> 'காலை 9 முதல் மாலை 5 மணி வரை' (one word less)
    out = [re.sub(r"\s+", " ", f"{lead} {when_} {said_} மின்தடை.").replace(", மின்தடை.", " மின்தடை.")]
    out.append(f"{date_} அன்று, {reason or REASON}" if near_ else (reason or REASON))      # owner 21 Dec: the exact date right after the hook (kept out of it: 1.5 s)
    for g in groups:
        if g.get("time"):
            out.append(f"{g['time']}.")
        if g.get("name"):
            out.append(f"{spoken_area(g['name'])} துணை மின் நிலையம்.")
        out.append(", ".join(dict.fromkeys(x for x in (spoken_area(a) for a in g["areas"]) if x)) + ".")
    if n_ and SHARE_WORD not in (follow or ""):
        out.append(CTA_VOICE)      # owner 21 Dec: after the last area, before the follow line (under 3 s); a follow line that already asks to share (the power-cut pages) is enough
    if follow:
        out.append(follow)
    return " ".join(out)


def box_line(groups):
    """owner 14 Dec: the small on-screen box (never spoken) - 'X துணை மின் நிலையம், Y துணை மின் நிலையம்'"""
    return ", ".join(f"{g['name']} துணை மின் நிலையம்" for g in groups if g.get("name"))


def _follow_of(script):
    s = [x.strip() for x in re.split(r"(?<=[.!?])\s+", str(script or "")) if "பின்தொடரு" in x]
    return s[-1] if s else ""


def en_time(tm):
    """'10 am to 3 pm' from times() ((10, 0), (15, 0), ...); '' without an end"""
    if not tm or not tm[0] or not tm[1]:
        return ""
    f = lambda h, m: f"{(h % 12) or 12}{':%02d' % m if m else ''} {'pm' if h >= 12 else 'am'}"
    return f"{f(*tm[0])} to {f(*tm[1])}"


def with_time_en(head_en, tm):
    """owner 14 Dec: the English headline carries the cut's time ('..., 10 am to 3 pm') - the Tamil headline has none any more, and the
    posting check (freshness.power_cut_over) reads the end time from the headlines; unchanged when it already gives a time"""
    h = str(head_en or "").strip()
    t = en_time(tm)
    if not h or not t:
        return h
    try:
        import freshness
        if hasattr(freshness, "cut_window") and any(freshness.cut_window(h)):
            return h
    except Exception:
        return h
    return f"{h} ({t})"


def _late(day, tm, now):
    """(skip_reason, ongoing_end): a TODAY cut that started more than an hour ago - '' / the end time when it still runs >= 1 hour"""
    if not day or not tm or day != now.date():
        return "", ""
    (sh, sm), end = tm[0], tm[1]
    start = now.replace(hour=sh, minute=sm, second=0, microsecond=0)
    if now < start + datetime.timedelta(minutes=60):
        return "", ""
    if end:
        e = now.replace(hour=end[0], minute=end[1], second=0, microsecond=0)
        if now <= e - datetime.timedelta(minutes=60):
            return "", tm[2].split(" முதல் ")[-1].replace(" வரை", "").strip()
    return f"the cut started today at {sh:02d}:{sm:02d} - too late to post", ""


def _script_share(script):
    s = str(script or "").strip()
    if not s or "ஷேர்" in s or "பகிர" in s[-200:]:
        return s
    parts = re.split(r"(?<=[.!?])\s+", s)
    for i in range(len(parts) - 1, -1, -1):
        if "பின்தொடரு" in parts[i]:
            return " ".join(parts[:i] + [SHARE_VOICE] + parts[i:])
    return f"{s} {SHARE_VOICE}"


def with_cta(script):
    """the spoken share call before the follow sentence (or at the end) - never inside an area list; unchanged when already there"""
    s = str(script or "").strip()
    if not s or SHARE_WORD in s:
        return s
    parts = re.split(r"(?<=[.!?])\s+", s)
    for i in range(len(parts) - 1, -1, -1):
        if "பின்தொடரு" in parts[i]:
            return " ".join(parts[:i] + [CTA_VOICE] + parts[i:])
    return f"{s} {CTA_VOICE}"


def tags5(lead_area=""):
    """the page's 5 power-cut tags from poster/config.json (reach.hashtag_profiles): page, city, city power cut, the lead town's own
    tag (reach.place_tags) else the page's fallback, the Tamil city tag. [] when the page has no profile."""
    try:
        cfg = json.loads((HERE.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("reach") or {}
        profs = cfg.get("hashtag_profiles") or {}
        prof = next(iter(profs.values()), None) if profs else None
        if not prof:
            return []
        place = ""
        if lead_area:
            hits = [(len(k), t) for k, t in (cfg.get("place_tags") or {}).items() if lead_area.startswith(k) or k.startswith(lead_area)]
            place = max(hits)[1] if hits else ""
        topic = (prof.get("topic") or {}).get("power_cut") or (prof.get("area", "") + "PowerCut")
        out, seen = [], set()
        for t in (prof.get("page"), prof.get("area"), topic, place or prof.get("fallback"), prof.get("tamil"), prof.get("news")):
            if t and t.lower() not in seen and len(out) < 5:
                seen.add(t.lower()); out.append(t)
        return out
    except Exception:
        return []


def _caption(cap, head, lead_area):
    lines = str(cap or "").split("\n")
    if head:
        for i, ln in enumerate(lines):
            if ln.strip():
                lines[i] = "⚡ " + head
                break
    body = "\n".join(lines)
    add = [x for x in (TIP if "🔋" not in body else "", SHARE_CAPTION if "ஷேர் பண்ணுங்க" not in body else "") if x]
    if add:
        at = next((i for i, ln in enumerate(lines) if "Follow" in ln or "பின்தொடர" in ln), None)
        if at is None:
            at = next((i for i, ln in enumerate(lines) if ln.strip().startswith("#")), len(lines))
        lines = lines[:at] + add + ([""] if at < len(lines) and lines[at].strip() else []) + lines[at:]
    body = "\n".join(lines).rstrip()
    five = tags5(lead_area)
    if five:      # owner 13 Dec: exactly the 5 tags posting uses - #Page360 #City #CityPowerCut #<lead town> #<Tamil city>
        ls = [ln for ln in body.split("\n") if not re.fullmatch(r"\s*(?:#[^\s#]+\s*)+", ln)]
        while ls and not ls[-1].strip():
            ls.pop()
        body = "\n".join(ls + ["", " ".join(five)])
        return DMY.sub(lambda m: f"{MONTHS[int(m.group(2)) - 1]} {int(m.group(1))}" if 1 <= int(m.group(2)) <= 12 else m.group(0), body)
    city = CITY_EN.get(_page(), "")
    want = [t for t in ([f"#{city}PowerCut"] if city else []) +
            ([f"#{re.sub(r'[^0-9A-Za-z஀-௿]', '', lead_area)}"] if lead_area else []) if len(t) > 2 and t.lower() not in body.lower()]
    if want:
        ls = body.split("\n")
        if ls and ls[-1].strip().startswith("#"):
            ls[-1] = ls[-1].rstrip() + " " + " ".join(want)
        else:
            ls += ["", " ".join(want)]
        body = "\n".join(ls)
    return DMY.sub(lambda m: f"{MONTHS[int(m.group(2)) - 1]} {int(m.group(1))}" if 1 <= int(m.group(2)) <= 12 else m.group(0), body)


# owner 22 Dec (power-cut hook): the hook / headline / first spoken sentence / caption line 1 / cover name the well-known TOWN the affected areas
# belong to ('ராசிபுரம் பகுதியில் நாளை மின்தடை'), never only the district or a substation nobody knows (research_free/cuttown.py + towns.json)
def _fame_pick(areas):
    """the best-known areas first - the page's own town ranks, then how often our news named them (validate.fame_order, as the cut writer uses)"""
    import validate as V
    import cut_template as T
    return V.fame_order(list(areas), counts=T._area_counts())


def _is_known_town(area):
    """True when the area is itself a town of the page's place lists (validate rank 2 / 3) - a single word, 'ஆனைமலை'"""
    import validate as V
    r = V._lead_rank(str(area).strip(), V._place_rank() or {})
    return bool(r and r[1] >= 2)


def _town_voice(script, district, town_ld):
    """the first spoken sentence led by the town ('ராசிபுரம் உட்பட 49 பகுதிகளில் நாளை ... மின்தடை.'); the script as it was when no town is known"""
    try:
        if town_ld and town_ld.get("voice"):
            import cuttown
            return cuttown.reword_voice(script, [district] + (["கோயம்புத்தூர்"] if district == "கோவை" else []), town_ld["voice"])
    except Exception as e:
        log("town voice skipped:", str(e)[:80])
    return script


def town_leads(district, groups, areas=(), text=""):
    """(resolution dict, {'hook', 'voice'}) of a power cut's town: the places the notice names (every area + substation) matched with
    research_free/towns.json; ({}, {}) when nothing better than the bare district is known. Never raises."""
    try:
        import cuttown
        flat = [a for g in groups for a in g.get("areas") or []] or list(areas or [])
        lead_ = lead_areas(flat) if district == _district() else flat      # the power-cut-only pages (Madurai ...) call this for another district
        subs = [g["name"] for g in groups if g.get("name")]
        res = cuttown.resolve(district, lead_, subs, pick=_fame_pick, known=_is_known_town, district_ta=district, text=text)
        if res.get("why") == "district only":
            return {}, {}
        n_ = len({x for x in (spoken_area(a) for a in flat) if x})      # the same count the voice says ('N பகுதிகளில்')
        return res, cuttown.leads(res, n_)
    except Exception as e:
        log("town not resolved:", str(e)[:100])
        return {}, {}


def apply(d, recent=None, now=None, source=""):
    """make a power-cut story share-ready in place. Returns a list of what changed ([] = not a power cut / nothing to do).
    A late TODAY cut gets d['_late'] = reason (the caller does not file / post it)."""
    try:
        if not isinstance(d, dict) or not is_cut(d):
            return []
        try:      # owner 13 Dec 21:53: never an officer's name, a contact line or a pointer to contact numbers in a power cut
            import cutsplit
            for k_, sent_ in (("caption", False), ("reel_script", True)):
                if d.get(k_):
                    d[k_] = cutsplit.strip_officers(d[k_], sentences=sent_)
            sp_, as_t_ = _spec(d)
            if sp_:
                for sl_ in sp_.get("slides") or []:
                    if isinstance(sl_, dict) and sl_.get("lines"):
                        sl_["lines"] = [x for x in sl_["lines"] if not cutsplit.STRIP_LINE.search(str(x))] or sl_["lines"][:1]
                d["slides_spec"] = json.dumps(sp_, ensure_ascii=False) if as_t_ else sp_
        except Exception as e:
            log("officer lines not removed:", str(e)[:100])
        now = now or datetime.datetime.now(IST)
        district = _district()
        areas = areas_of(d)
        lead_as = lead_areas(areas)      # owner 25 Dec: a village with the name of another district's town never opens the story
        namesakes = set(areas) - set(lead_as)
        day, word = cut_date(d, now.date())
        text = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script"))
        tm = times(text) or times("\n".join(str(d.get("caption") or "").split("\n")[1:]))      # owner 14 Dec: the voice says no time - the caption's ⏰ line keeps it
        cap_t = [x for x in (times(t) for t in re.findall(r"(?:⏰|🕘|🕙|🕐)[^\n]*", str(d.get("caption") or ""))) if x]
        multi_t = len({x[2] for x in cap_t}) > 1      # owner 21 Dec (Coimbatore RN-1368: 22 areas 10-3, 6 areas 9-2 - the headline said only 'காலை 9 மணி முதல்')
        if cap_t and not multi_t:
            tm = cap_t[0]      # the caption's own time line beats a writer's headline
        tm_h = None if (multi_t or (tm and tm[1] is None)) else tm      # the headline never shows a half or a wrong time
        city = city_in(areas, text)
        days = cut_days(d, day)
        groups0 = groups_of(d, areas) or ([{"name": "", "areas": list(areas)}] if areas else [])
        town_res, town_ld = town_leads(district, groups0, areas, d.get("tamil_headline") or "")      # owner 22 Dec: the town the areas belong to (the hook names it, not the district)
        try:      # owner 22 Dec: no gazetteer town, but the story / headline itself names a big town of the page's place lists - that town leads
            if town_res.get("kind") == "district":
                import cuttown as _CT
                big_ = next((t_ for t_ in [lead_town(d.get("tamil_headline"))] + towns_named(d, areas) if t_ and t_ not in namesakes), "")
                if big_ and not (district and big_.startswith(district)):
                    town_res = {"kind": "area", "names": [big_], "literal": [True], "n": town_res.get("n", len(areas)), "towns": [], "why": "town named in the story"}
                    town_ld = _CT.leads(town_res, len({x for g in groups0 for x in (spoken_area(a) for a in g["areas"]) if x}))
        except Exception as e:
            log("named town skipped:", str(e)[:80])
        late, ongoing = _late(day, tm, now)
        if late and len(days) > 1:      # owner 13 Dec: a cut of several days is never late on its first day - the next days still come
            late, ongoing = "", ""
        if late:
            d["_late"] = late
            return ["late: " + late]
        extra = bool(earlier_posted(day, recent, source)) if recent else False
        done = []
        town = "" if city or extra else next((t_ for t_ in [lead_town(d.get("tamil_headline"))] if t_ not in namesakes), "")      # owner 13 Dec: 'கூடுதல்' keeps the district first (headline = cover)
        keep = bool(d.get("_from_notice"))      # owner 13 Dec 22:00: a story built from the notice keeps its own headline and cover
        tn_ = [t_ for t_ in towns_named(d, areas) if t_ not in namesakes]
        main = d.get("_main") or town or (tn_[0] if tn_ and not city else "") or (lead_as[0] if lead_as else "")
        if keep and not d.get("_main") and areas:      # owner 18 Dec: the headline names the most popular area (as the caption's cover does), not just the first one listed
            try:
                import validate as _V
                import cut_template as _T
                main = _V.fame_order(lead_as, counts=_T._area_counts())[0]
            except Exception:
                pass
        if not main and areas:      # owner 21 Dec 09:00 (Coimbatore RN-1374 opened 'கோவை மாவட்டத்தில்' with no area): the best-known area of the list
            try:
                import validate as _V
                import cut_template as _T
                main = _V.fame_order(list(lead_as), counts=_T._area_counts())[0]
            except Exception:
                main = lead_as[0]
        head = headline(district, word, day, len(areas), city, tm_h, extra=extra, ongoing_end=ongoing, town=town, days=days, main=main)
        if keep and (not (main and main != district and not ongoing) or (": " in str(d.get("tamil_headline") or "") and "மணி" in str(d.get("tamil_headline") or ""))):      # the draft already has the owner 18 Dec form      # a notice story keeps its own headline unless a main area is known
            head = ""
        old = str(d.get("tamil_headline") or "")
        if COUNT_LINE.search(old):      # owner 21 Dec: never a '📌 N பகுதிகளில் மின்தடை' count in the title
            d["tamil_headline"] = old = no_count(old)
            done.append("count out of the headline")
        new = old if (keep and not head) else head or DMY.sub(lambda m: f"{MONTHS[int(m.group(2)) - 1]} {int(m.group(1))}" if 1 <= int(m.group(2)) <= 12 else m.group(0), old)
        if town_ld.get("hook") and new:      # owner 22 Dec: '<town> பகுதியில் நாளை (டிசம்பர் 19) மின்தடை: ...' - a notice story's own headline too
            try:
                import cuttown
                new = cuttown.retitle(new, town_ld["hook"]) or new
                for nm_ in (town_res.get("names") or []):      # the town is now first: 'ராசிபுரம் பகுதியில் ...: ராசிபுரம் உள்ளிட்ட பகுதிகளில் ...' says it twice
                    new = re.sub(r": " + re.escape(nm_.split(" ")[-1]) + r" (?:உள்ளிட்ட பகுதிகளில்|பகுதியில்)(?: |$)", ": ", new).rstrip(": ")
            except Exception as e:
                log("town headline skipped:", str(e)[:80])
        if new and new != old:
            d["tamil_headline"] = new
            done.append("headline")
        en_ = with_time_en(d.get("english_headline"), tm)
        if en_ and en_ != str(d.get("english_headline") or "").strip():
            d["english_headline"] = en_
            done.append("English headline time")
        multi = len(days) > 1
        vword = "இன்று" if ongoing else (_dated("", day, days=days) if multi else word or (f"{MONTHS[day.month - 1]} {day.day}" if day else ""))      # owner 14 Dec: a far day says its date, several days 'டிசம்பர் 15, 16'
        groups = groups_of(d, areas) or ([{"name": "", "areas": list(areas)}] if areas else [])
        if district and vword and groups:      # owner 14 Dec: the owner's power-cut voice, whole - opening, reason, substation by substation
            v_ = owner_voice(district, vword, reason_line(d), groups, _follow_of(d.get("reel_script")), main=next((g["name"] for g in groups if g.get("name")), main), day=None if multi else day,      # owner 21 Dec: the (first) substation town opens the voice
                             time_long=(tm_h[2] if tm_h and not ongoing else ""))
            v_ = _town_voice(v_, district, town_ld)
            if v_ != str(d.get("reel_script") or "").strip():
                d["reel_script"] = v_
                done.append("voice (owner form)")
        elif not keep and district and vword:
            v_ = _town_voice(voice_open(d.get("reel_script"), district, main, vword), district, town_ld)
            if v_ != str(d.get("reel_script") or "").strip():
                d["reel_script"] = v_
                done.append("voice opening")
        if town_ld.get("voice") and d.get("reel_script"):      # owner 22 Dec: whatever form the voice has, its first sentence leads with the town
            v_ = _town_voice(str(d["reel_script"]), district, town_ld)
            if v_ != str(d["reel_script"]):
                d["reel_script"] = v_
                done.append("voice town")
        s = re.sub(r"\s*" + re.escape(SHARE_VOICE), "", str(d.get("reel_script") or "")).strip()      # owner 14 Dec: nothing else is spoken
        if s != str(d.get("reel_script") or "").strip():
            d["reel_script"] = s
            done.append("voice share line out")
        try:      # owner 13 Dec 22:32 (hard rule): a substation's areas are read one after another - nothing inside the list (the share / tip / follow
            import cutsplit   # line comes after it); an AI script that cut a list in two gets the extra sentence moved behind the list
            g_ = cutsplit.caption_groups(d.get("caption"))
            if g_ and d.get("reel_script") and not cutsplit.voice_ok(d["reel_script"], g_):
                fixed_ = cutsplit.move_gaps_after(d["reel_script"], g_)
                if fixed_ != d["reel_script"]:
                    d["reel_script"] = fixed_
                    done.append("voice list kept in one piece")
                else:
                    log("voice list is interrupted and could not be moved:", d.get("tamil_headline", "")[:60])
        except Exception as e:
            log("voice list check skipped:", str(e)[:80])
        if d.get("reel_script") and SHARE_WORD not in str(d["reel_script"]):      # owner 21 Dec: the spoken share call (after the areas, before the follow line)
            v_ = with_cta(d["reel_script"])
            if v_ != str(d["reel_script"]).strip():
                d["reel_script"] = v_
                done.append("voice share call")
        if COUNT_LINE.search(str(d.get("caption") or "")):
            d["caption"] = no_count(d["caption"])
        if LEGACY_SHARE_CAPTION in str(d.get("caption") or ""):      # the older share line becomes the new two-line share call
            d["caption"] = str(d["caption"]).replace(LEGACY_SHARE_CAPTION, SHARE_CAPTION)
        tn = [t_ for t_ in towns_named(d, areas) if t_ not in namesakes]
        cap = _caption(d.get("caption"), d["tamil_headline"] if head or new != old else "", (tn or areas or [""])[0])
        if cap != str(d.get("caption") or ""):
            d["caption"] = cap
            done.append("caption")
        sp, as_text = _spec(d)
        if sp is not None and district and not keep:
            # owner 14 Dec (the power-cut format): big headline = the headline itself, below it the TIME (hl2, on screen only), and the
            # small box of the substations (spec 'box', on screen only - reel/reel4.py also reads it from the voice)
            w = "இன்று" if ongoing else word
            hl1 = (_fit(str(d.get("tamil_headline") or "").split(": ")[0], 64) or _fit(f"{district} மாவட்டத்தில் {_dated(w, day, True, days)} மின்தடை".replace("  ", " "), 64)
                   or _fit(f"{district}: {_dated(w, day, True, days)} மின்தடை", 64))
            hl2 = _fit(f"{ongoing} வரை நீடிக்கும்", 40) if ongoing else "பகுதி வாரியாக நேரம் மாறுபடும்" if multi_t else (_fit(tm[2], 44) or tm[3] if tm else "")
            ch = {}
            if box_line(groups) and sp.get("box") != box_line(groups):
                ch["box"] = box_line(groups)
            if hl1 and sp.get("hl1") != hl1 and not town_ld.get("hook"):      # owner 22 Dec: with a town the cover line is written below (hook-bar length)
                ch["hl1"] = hl1
            if hl2 and sp.get("hl2") != hl2:
                ch["hl2"] = hl2
            if sp.get("cat") != "மின் தடை":
                ch["cat"] = "மின் தடை"
            loc = f"{district} மாநகரம்" if city else (f"{main}, {district}" if main else f"{district} மாவட்டம்")
            if sp.get("loc") != loc and not (town_ld.get("hook") and town_res.get("kind") == "town" and len(town_res.get("names") or []) == 1 and not city):      # owner 22 Dec: a single town writes the place chip below
                ch["loc"] = loc
            if ch:
                sp.update(ch)
                d["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
                done.append("cover " + "/".join(ch))
        if sp is not None and town_ld.get("hook"):      # owner 22 Dec: the cover / on-screen hook line 1 names the town too (fits the 44-46 character hook bar)
            try:
                import cuttown
                sp, as_text = _spec(d)
                h1_ = cuttown.retitle(str(d.get("tamil_headline") or "").partition(": ")[0], town_ld["hook"], limit=46)
                ch = {}
                if h1_ and sp.get("hl1") != h1_:
                    ch["hl1"] = h1_
                if town_res.get("kind") == "town" and len(town_res.get("names") or []) == 1 and not city:
                    nm_ = town_res["names"][0]
                    loc_ = nm_ if nm_.startswith(district) else f"{nm_}, {district}"
                    if sp.get("loc") != loc_:
                        ch["loc"] = loc_
                if ch:
                    sp.update(ch)
                    d["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
                    done.append("cover town " + "/".join(ch))
            except Exception as e:
                log("town cover skipped:", str(e)[:80])
        if done:
            log(", ".join(done), "-", d.get("tamil_headline", "")[:90])
        return done
    except Exception as e:
        log("not applied (story kept as it was):", str(e)[:150])
        return []


SHARE_STRIP = re.compile(r"\s*(?:" + re.escape(SHARE_VOICE) + r"|" + re.escape(SHARE_CAPTION) + r"|" + re.escape(LEGACY_SHARE_CAPTION) + r"|" + re.escape(CTA_VOICE) + r"|" + re.escape(TIP) + r")")


def for_check(d):
    """a copy of the story for a fact check against the article: the share / tip lines (not claims) are left out, and the area count
    ("11 பகுதிகளில்" - counted from the story's own list) is read as "பல பகுதிகளில்" """
    out = dict(d or {})
    for k in ("tamil_headline", "reel_script", "caption"):
        if out.get(k):
            t = SHARE_STRIP.sub("", str(out[k]))
            out[k] = re.sub(r"(?:கூடுதல்\s+)?\d{1,3}\s+பகுதிகளில்", "பல பகுதிகளில்", t)
    return out
