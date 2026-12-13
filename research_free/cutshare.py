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
SHARE_CAPTION = "📢 உங்கள் பகுதி குடும்பத்தினர், நண்பர்களுக்கு இந்த தகவலை Share செய்யுங்கள்."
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


def areas_of(d):
    """the story's areas, best-known first (the caption's 📍 list when there is one, else every known place the text names)"""
    cap = str(d.get("caption") or "")
    district = _district()
    m = re.search(r"📍\s*(?:பகுதிகள்|மின்தடை பகுதிகள்|இடங்கள்)\s*:\s*(.+)", cap)
    if m:
        areas = [a.strip(" .") for a in re.split(r"[,،]", m.group(1)) if a.strip(" .")]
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


def city_in(areas, text=""):
    stems = _city_stems()
    if any(a.startswith(stems) for a in areas if stems):
        return True
    return bool(re.search(r"மாநகர(?:ம்|த்தில்|ப்\s*பகுதி)", text or ""))


def cut_date(d, today=None):
    """(date or None, 'நாளை' / 'இன்று' / '') of the cut, from the story's own words"""
    today = today or datetime.datetime.now(IST).date()
    text = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script"))[:1500]
    word = "நாளை" if "நாளை" in str(d.get("tamil_headline") or "") else "இன்று" if "இன்று" in str(d.get("tamil_headline") or "") else ""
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
            if not word:
                word = "நாளை" if day == today + datetime.timedelta(days=1) else "இன்று" if day == today else ""
            return day, word
        except Exception:
            continue
    if word == "நாளை":
        return today + datetime.timedelta(days=1), word
    if word == "இன்று":
        return today, word
    return None, ""


def _dated(word, day, short=False):
    if not day:
        return word
    when = f"{SHORT[day.month - 1]}{day.day}".replace("  ", " ") if short else f"{MONTHS[day.month - 1]} {day.day}"
    return f"{word} ({when})" if word else when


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


def headline(district, word, day, n, city, tm, extra=False, ongoing_end="", town=""):
    """the share headline (or '' when the facts are not enough)"""
    if not district:
        return ""
    when = _dated(word, day)
    if ongoing_end:
        tail = f": {n} பகுதிகள்" if n >= 3 else ""
        return f"{district} மாவட்டத்தில் இன்று {ongoing_end} வரை மின்தடை நீடிக்கும்{tail}"
    if extra:
        cnt = f"கூடுதல் {n} பகுதிகளில்" if n >= 2 else "கூடுதல் பகுதிகளில்"
        base = f"{district} மாவட்டத்தில் {when} {cnt} மின்தடை".replace("  ", " ")
    elif town and n >= 3:
        base = f"{town} உட்பட {n} பகுதிகளில் {when} மின்தடை".replace("  ", " ")
    elif city and n >= 3:
        base = f"{district} மாநகரம் உட்பட {n} பகுதிகளில் {when} மின்தடை".replace("  ", " ")
    elif n >= 3:
        base = f"{district} மாவட்டத்தில் {when} {n} பகுதிகளில் மின்தடை".replace("  ", " ")
    else:
        return ""
    if tm and tm[1] and len(base) + len(tm[3]) + 2 <= 110:
        return f"{base}: {tm[3]}"
    return base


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


def _caption(cap, head, lead_area):
    lines = str(cap or "").split("\n")
    if head:
        for i, ln in enumerate(lines):
            if ln.strip():
                lines[i] = "⚡ " + head
                break
    body = "\n".join(lines)
    add = [x for x in (TIP if "🔋" not in body else "", SHARE_CAPTION if "Share செய்யுங்கள்" not in body and "📢" not in body else "") if x]
    if add:
        at = next((i for i, ln in enumerate(lines) if "Follow" in ln or "பின்தொடர" in ln), None)
        if at is None:
            at = next((i for i, ln in enumerate(lines) if ln.strip().startswith("#")), len(lines))
        lines = lines[:at] + add + ([""] if at < len(lines) and lines[at].strip() else []) + lines[at:]
    body = "\n".join(lines).rstrip()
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


def apply(d, recent=None, now=None, source=""):
    """make a power-cut story share-ready in place. Returns a list of what changed ([] = not a power cut / nothing to do).
    A late TODAY cut gets d['_late'] = reason (the caller does not file / post it)."""
    try:
        if not isinstance(d, dict) or not is_cut(d):
            return []
        now = now or datetime.datetime.now(IST)
        district = _district()
        areas = areas_of(d)
        day, word = cut_date(d, now.date())
        text = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "reel_script"))
        tm = times(text)
        city = city_in(areas, text)
        late, ongoing = _late(day, tm, now)
        if late:
            d["_late"] = late
            return ["late: " + late]
        extra = bool(earlier_posted(day, recent, source)) if recent else False
        done = []
        town = "" if city else lead_town(d.get("tamil_headline"))
        head = headline(district, word, day, len(areas), city, tm, extra=extra, ongoing_end=ongoing, town=town)
        old = str(d.get("tamil_headline") or "")
        new = head or DMY.sub(lambda m: f"{MONTHS[int(m.group(2)) - 1]} {int(m.group(1))}" if 1 <= int(m.group(2)) <= 12 else m.group(0), old)
        if new and new != old:
            d["tamil_headline"] = new
            done.append("headline")
        s = _script_share(d.get("reel_script"))
        if s != str(d.get("reel_script") or "").strip():
            d["reel_script"] = s
            done.append("voice share line")
        cap = _caption(d.get("caption"), d["tamil_headline"] if head or new != old else "", areas[0] if areas else "")
        if cap != str(d.get("caption") or ""):
            d["caption"] = cap
            done.append("caption")
        sp, as_text = _spec(d)
        if sp is not None and district:
            w = "இன்று" if ongoing else word
            hl1 = ((_fit(f"{town} உட்பட பல பகுதிகளில் {_dated(w, day, True)}".replace("  ", " "), 40)
                    or _fit(f"{town}: {_dated(w, day, True)} மின்தடை".replace("  ", " "), 40) if town and not ongoing else "")
                   or _fit(f"{district} மாவட்டத்தில் {_dated(w, day, True)} மின்தடை".replace("  ", " "), 40)
                   or _fit(f"{district} மாவட்டத்தில் {w or _dated('', day, True)} மின்தடை".replace("  ", " "), 40)
                   or _fit(f"{district}: {_dated(w, day, True)} மின்தடை", 40))
            if ongoing:
                hl2 = _fit(f"{ongoing} வரை நீடிக்கும்", 28)
            else:
                best = list(areas)
                lead = "கூடுதல்: " if extra else ("மாநகரம், " if city else "")
                hl2 = ""
                for k in ((1,) if city and not extra else (2, 1)):
                    t = lead + ", ".join(best[:k])
                    if best[:k] and len(t) <= 28:
                        hl2 = t
                        break
                hl2 = hl2 or _fit(lead.rstrip(", :") or "", 28)
            ch = {}
            if hl1 and sp.get("hl1") != hl1:
                ch["hl1"] = hl1
            if hl2 and sp.get("hl2") != hl2:
                ch["hl2"] = hl2
            if sp.get("cat") != "மின் தடை":
                ch["cat"] = "மின் தடை"
            loc = f"{district} மாநகரம்" if city else (f"{town}, {district}" if town else f"{district} மாவட்டம்")
            if sp.get("loc") != loc:
                ch["loc"] = loc
            if ch:
                sp.update(ch)
                d["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
                done.append("cover " + "/".join(ch))
        if done:
            log(", ".join(done), "-", d.get("tamil_headline", "")[:90])
        return done
    except Exception as e:
        log("not applied (story kept as it was):", str(e)[:150])
        return []


SHARE_STRIP = re.compile(r"\s*(?:" + re.escape(SHARE_VOICE) + r"|" + re.escape(SHARE_CAPTION) + r"|" + re.escape(TIP) + r")")


def for_check(d):
    """a copy of the story for a fact check against the article: the share / tip lines (not claims) are left out, and the area count
    ("11 பகுதிகளில்" - counted from the story's own list) is read as "பல பகுதிகளில்" """
    out = dict(d or {})
    for k in ("tamil_headline", "reel_script", "caption"):
        if out.get(k):
            t = SHARE_STRIP.sub("", str(out[k]))
            out[k] = re.sub(r"(?:கூடுதல்\s+)?\d{1,3}\s+பகுதிகளில்", "பல பகுதிகளில்", t)
    return out
