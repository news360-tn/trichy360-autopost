"""owner 13 Dec 21:43 (Coimbatore RN-1181: ONE Dinamalar notice with TWO cut days - 14 Dec and 15 Dec, each with its own substations and
areas - went out as one reel): a POWER-CUT notice that lists several cut dates is written as ONE STORY PER CUT DAY. Each story carries only
that day's substations and areas and its own time window; each is its own Sheet row (own story id), with the same source link.

  cut_dates(text, ...)   the coming cut days the notice names (today .. today + 7) - two or more = split
  instruction(day, ...)  the writer's extra instruction for one day's story (only that day's substations / areas, every one of them,
                         substation by substation in the voice, the best-known area first, the district-first headline)
  when_word(day, today)  இன்று / நாளை / நாளை மறுநாள் / '' (a later day: the date alone)

Different cut days of one notice are never duplicates of each other (collect.is_dup): a split story is a duplicate only of a filed story
of the SAME source and the SAME cut day. CUT_SPLIT_FORCE=1 (a one-time run by the owner) skips the duplicate checks for split stories.
The same file on all 7 pages."""
import datetime
import os
import re

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
SHORT = {"ஜன": 1, "பிப்": 2, "மார்": 3, "ஏப்": 4, "ஜூன்": 6, "ஜூலை": 7, "ஆக": 8, "செப்": 9, "அக்": 10, "நவ": 11, "டிச": 12}
CUT = re.compile(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்த|மின்\s*வெட்டு|power\s*(?:cut|shut|outage)", re.I)
_MON = "|".join(sorted(MONTHS + list(SHORT), key=len, reverse=True))
MON_DAY = re.compile(r"(" + _MON + r")\.?\s*(\d{1,2})(?!\d)")
DAY_MON = re.compile(r"(?<!\d)(\d{1,2})\s*(?:-?ஆம்|ம்)?\s*(?:தேதி\s*)?(" + _MON + r")")
NUM = re.compile(r"(?<![\d.])(\d{1,2})[./-](\d{1,2})[./-](20\d\d|\d\d)(?![\d.])")
DAY_ONLY = re.compile(r"(?<![\d.])(\d{1,2})\s*(?:-?ஆம்|ம்|ந்)\s*(?:தேதி|நாள்)")
FORCE = "CUT_SPLIT_FORCE"


def _mon(word):
    if word in MONTHS:
        return MONTHS.index(word) + 1
    return SHORT.get(word.rstrip("."))


def _near(day, today, ahead=7):
    return today <= day <= today + datetime.timedelta(days=ahead)


def cut_dates(text, title="", today=None):
    """the coming cut days the notice names (sorted). [] or one day = no split."""
    today = today or datetime.datetime.now(IST).date()
    t = f"{title or ''}\n{text or ''}"
    if not CUT.search(t):
        return []
    days = set()

    def add(y, m, d):
        try:
            x = datetime.date(y, m, d)
        except (ValueError, TypeError):
            return
        if _near(x, today):
            days.add(x)
    for m in MON_DAY.finditer(t):
        mo = _mon(m.group(1))
        if mo:
            add(today.year + (1 if mo < today.month - 6 else 0), mo, int(m.group(2)))
    for m in DAY_MON.finditer(t):
        mo = _mon(m.group(2))
        if mo:
            add(today.year + (1 if mo < today.month - 6 else 0), mo, int(m.group(1)))
    for d_, m_, y_ in NUM.findall(t):
        add(int(y_) + (2000 if len(y_) == 2 else 0), int(m_), int(d_))
    for m in DAY_ONLY.finditer(t):      # '14ம் தேதி' with no month: the next such day
        d = int(m.group(1))
        for k in range(0, 8):
            x = today + datetime.timedelta(days=k)
            if x.day == d:
                days.add(x)
                break
    return sorted(days)


def when_word(day, today=None):
    today = today or datetime.datetime.now(IST).date()
    k = (day - today).days
    return {0: "இன்று", 1: "நாளை", 2: "நாளை மறுநாள்"}.get(k, "")


def dated(day, today=None):
    """'நாளை (டிசம்பர் 14)' / 'நாளை மறுநாள் (டிசம்பர் 15)' / 'டிசம்பர் 17'"""
    w = when_word(day, today)
    d = f"{MONTHS[day.month - 1]} {day.day}"
    return f"{w} ({d})" if w else d


def instruction(day, all_days, district="", today=None):
    """the writer's instruction for the story of ONE cut day of a several-day notice"""
    others = ", ".join(f"{MONTHS[x.month - 1]} {x.day}" for x in all_days if x != day)
    head = f"{district} மாவட்டத்தில் {dated(day, today)} <N> பகுதிகளில் மின்தடை" if district else f"<district> மாவட்டத்தில் {dated(day, today)} <N> பகுதிகளில் மின்தடை"
    return (
        "OWNER INSTRUCTION FOR THIS STORY (power cut of SEVERAL days - one story per day): this article lists power cuts on "
        f"{len(all_days)} days. Write ONLY the cut of {MONTHS[day.month - 1]} {day.day}. Use ONLY the substations (துணை மின் நிலையம்), "
        f"areas and time window the article gives for {MONTHS[day.month - 1]} {day.day}; leave out everything of {others} completely "
        "(not one area, not one substation, not the other date).\n"
        f"- tamil_headline: \"{head}: <time window>\" - <N> = the real number of AREAS of this day (count the areas, never the "
        "substations). Use the date exactly as written here.\n"
        "- reel_script: start with the day, the time and the best-known area of this day, then go SUBSTATION BY SUBSTATION: "
        "\"<substation> துணை மின் நிலையம்: <every area of it>.\" Name EVERY substation of this day. Name every area when it fits the "
        "power-cut length (up to 160 words); if the list is too long, keep every substation name and as many areas as fit - the caption "
        "has the full list. End with the usual follow line.\n"
        "- caption: the headline, the day and time, then one line per substation: \"🏘️ <substation> துணை மின் நிலையம்: <every area>.\" - "
        "the COMPLETE list of this day, nothing left out.\n"
        f"- slides_spec: hl1 \"{district or '<district>'} மாவட்டத்தில் {dated(day, today).replace('டிசம்பர் ', 'டிச.')} மின்தடை\" (short), hl2 the 1-2 "
        "best-known areas of this day (never the hl1 place again).")


def forced():
    return os.environ.get(FORCE, "") == "1"


def same_day_story(row, art, fr_):
    """True when a filed row is the story of the SAME cut day as this split story (same source): the only duplicate of a split story"""
    day = art.get("cut_day")
    if not day:
        return True
    h = str(row.get("headline_ta") or "")
    try:
        rd, _ = fr_.cut_day(h, row.get("published") or row.get("researched") or "")
    except Exception:      # Namakkal's freshness.py has no cut_day: the date printed in the headline
        m = MON_DAY.search(h)
        if not m or not _mon(m.group(1)):
            return True
        try:
            rd = datetime.date(day.year, _mon(m.group(1)), int(m.group(2)))
        except ValueError:
            return True
    return rd == day


# ---------------------------------------------------------------- owner 13 Dec 21:51 / 21:53: split by DISTRICT too, built from the notice
# itself (no AI text), and never an officer's name. A notice laid out as
#   'நாளைய மின்தடை (14ம் தேதி): காலை 10:00 முதல் மாலை 3:00 மணி வரை  1) <X> துணை மின்நிலையம்: a, b, c. தகவல்: <name>, செயற்பொறியாளர், <office>.'
# is read substation by substation; each substation goes to the page of its district (by its office town, else its areas) and each page
# writes one story per cut day with its own substations only. Where the district is unclear the substation stays out of this page.
SUBST = re.compile(r"(?:^|\n)[ \t]*(?:\d{1,2}\s*[).]\s*)?((?:[\u0B80-\u0BFF.]+[ \t]*){1,4}?)[ \t]*துணை\s*மின்\s*நிலைய(?:ம்|த்தில்)[ \t]*[:：]?\s*")
DAY_HDR = re.compile(r"(?:மின்\s*தடை|மின்தடை)\s*\(?\s*(\d{1,2})\s*(?:ம்|-?ஆம்|ந்)?\s*தேதி\s*\)?|\((\d{1,2})\s*(?:ம்|-?ஆம்)\s*தேதி\)")
TIME_RX = re.compile(r"(காலை|முற்பகல்|மதியம்|பிற்பகல்|மாலை|இரவு)?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி)?\s*முதல்\s*"
                     r"(காலை|முற்பகல்|மதியம்|பிற்பகல்|மாலை|இரவு)?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(?:மணி)?\s*வரை")
CONTACT = re.compile(r"(?:தகவல்|தொடர்புக்கு|தொடர்பு)\s*[:：]\s*([^\n]*?)(?:\.\s|\.?\n|\.?\s*$)")
OFFICER = re.compile(r"செயற்\s*பொறியாளர்|உதவி\s*பொறியாளர்|மேற்பார்வை\s*பொறியாளர்|செயற்பொறியாளர்")


def _fix(s):
    s = str(s or "").replace("ுா", "ூ")      # புதுார் -> புதூர்
    return re.sub(r"(?<=[஀-௿])\.\s*,\s*(?=[஀-௿])", ".", s)      # 'கே.கே.,புதூர்' -> 'கே.கே.புதூர்'


def _time_of(t):
    m = TIME_RX.search(t or "")
    if not m:
        return None
    p1, h1, m1, p2, h2, m2 = m.groups()
    lab = lambda p, h, mi: f"{p + ' ' if p else ''}{int(h)}{'.' + mi if mi and mi != '00' else ''}"
    return f"{lab(p1, h1, m1)} மணி முதல் {lab(p2, h2, m2)} மணி வரை", f"{lab(p1, h1, m1)} – {lab(p2, h2, m2)}"


def parse_notice(text, today=None):
    """[{day, time: (long, short), subs: [{name, areas, office}]}] of a notice laid out by day and substation; [] when it is not"""
    today = today or datetime.datetime.now(IST).date()
    t = "\n".join(l for l in _fix(text).split("\n") if not l.strip().startswith("{"))      # a page's 'read also' card ({'title': ...}) is not the notice
    heads = []
    for m in DAY_HDR.finditer(t):
        d = int(m.group(1) or m.group(2))
        day = next((today + datetime.timedelta(days=k) for k in range(0, 8) if (today + datetime.timedelta(days=k)).day == d), None)
        if day and (not heads or heads[-1][1] != day):
            heads.append((m.start(), day))
    if not heads:
        return []
    out = []
    for i, (pos, day) in enumerate(heads):
        sec = t[pos:heads[i + 1][0] if i + 1 < len(heads) else len(t)]
        subs = []
        ms = list(SUBST.finditer(sec))
        for j, m in enumerate(ms):
            body = sec[m.end():ms[j + 1].start() if j + 1 < len(ms) else len(sec)]
            office = ""
            c = CONTACT.search(body)
            if c:
                parts = [x.strip(" .") for x in c.group(1).split(",") if x.strip(" .")]
                office = parts[-1] if parts and not OFFICER.search(parts[-1]) else ""
                body = body[:c.start()]
            body = re.split(r"நாளைய\s*மின்\s*தடை|மின்தடை\s*\(", body)[0]
            areas = [a.strip(" .;:") for a in re.split(r"\s*,\s*", body.strip()) if a.strip(" .;:")]
            areas = [a for a in areas if len(a) <= 40 and re.search(r"[஀-௿]", a) and not OFFICER.search(a)]
            name = re.sub(r"^\W+", "", m.group(1)).strip()
            if name and areas:
                subs.append({"name": name, "areas": list(dict.fromkeys(areas)), "office": office})
        tm = _time_of(sec)
        if subs and tm:
            out.append({"day": day, "time": tm, "subs": subs})
    return out


def own_sub(sub, allnews):
    """True when the substation is this page's district: its office town is ours, else (no office) one of its areas is ours and none
    is another district's. Unclear -> False (left out; the page of its district posts it)."""
    office = sub.get("office") or ""
    if office:
        return bool(allnews.has_place(office)) and not allnews.other_district(f"{office} பகுதியில் மின்தடை")
    names = [sub.get("name", "")] + list(sub.get("areas") or [])
    if any(allnews.other_district(f"{a} பகுதியில் மின்தடை") for a in names):
        return False
    return any(allnews.has_place(a) for a in names)


def story_text(block, subs, district, follow, today=None, lead_town=""):
    """the story of ONE cut day of this page (its own substations only), every fact from the notice; never an officer's name.
    owner 13 Dec 21:58: headline and voice open "<district> <main area> பகுதியில் நாளை மின்தடை" (cutshare.opening); the date and the
    time follow in sentence 2; then substation by substation with every area"""
    import cutshare
    day, (t_long, t_short) = block["day"], block["time"]
    n = sum(len(s["areas"]) for s in subs)
    when = dated(day, today)
    w = when_word(day, today) or f"{MONTHS[day.month - 1]} {day.day}"
    op = cutshare.opening(district, lead_town) if lead_town else f"{district} மாவட்டத்தில்"
    head = f"{op} {when} மின்தடை: {t_short}"
    if len(head) > 110:
        head = head.split(": ")[0]
    say = f"{MONTHS[day.month - 1]} {day.day}ஆம் தேதி"
    script = [f"{op} {w} மின்தடை.", f"{say} {t_long} மின் விநியோகம் இருக்காது.", f"மொத்தம் {n} பகுதிகளில் மின்தடை."]
    words = lambda xs: sum(len(x.split()) for x in xs)
    for s in subs:
        script.append(f"{s['name']} துணை மின் நிலையம்: {', '.join(s['areas'])}." if s["name"] else f"பகுதிகள்: {', '.join(s['areas'])}.")
    while words(script) > 150 and any(len(s["areas"]) > 3 for s in subs):      # too long to read: every substation stays, fewer areas
        k = max(range(len(subs)), key=lambda i: len(subs[i]["areas"]))
        cut = subs[k]["areas"][:max(3, len(subs[k]["areas"]) - 2)]
        subs = [dict(x, areas=cut) if i == k else x for i, x in enumerate(subs)]
        script = script[:3] + [f"{s['name']} துணை மின் நிலையம்: {', '.join(s['areas'])} உள்ளிட்ட பகுதிகள்."
                               if s["areas"] != next(o for o in block["subs"] if o["name"] == s["name"])["areas"]
                               else f"{s['name']} துணை மின் நிலையம்: {', '.join(s['areas'])}." for s in subs]
    if follow:
        script.append(follow)
    full = [o for o in block["subs"] if o["name"] in {s["name"] for s in subs}]
    caption = "\n".join([f"⚡ {head}", cutshare.count_line(n), "", f"🗓️ நாள்: {day.day} {MONTHS[day.month - 1]} {day.year}", f"⏰ நேரம்: {t_long}", ""]
                        + [(f"🏘️ {o['name']} துணை மின் நிலையம்: " if o["name"] else "📍 பகுதிகள்: ") + f"{', '.join(o['areas'])}." for o in full]
                        + ["", "உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏"])
    return head, " ".join(script), caption, n


STRIP_LINE = re.compile(r"^\s*(?:📞|👮|☎️?)|^\s*(?:தகவல்|தொடர்புக்கு|தொடர்பு)\s*[:：]|செயற்\s*பொறியாளர்|உதவி\s*பொறியாளர்|செயற்பொறியாளர்|தொடர்பு\s*எண்")


def strip_officers(text, sentences=False):
    """owner 13 Dec 21:53 ("athigari name do not mention"): a power cut never names an officer / engineer, never has a contact line, and
    never points to contact numbers - lines (caption) or sentences (voice) that do are left out"""
    t = str(text or "")
    if sentences:
        parts = re.split(r"(?<=[.!?])\s+", t)
        return " ".join(p for p in parts if not STRIP_LINE.search(p) and not re.search(r"தொடர்பு\s*(?:எண்|கொள்ள)", p)).strip()
    return "\n".join(l for l in t.split("\n") if not STRIP_LINE.search(l))


def _follow_line():
    try:
        from pathlib import Path
        t = (Path(__file__).resolve().parent / "rules.md").read_text(encoding="utf-8")
        m = re.search(r"The LAST sentence is exactly:\s*(.+?\.)\s*$", t, re.M)
        return m.group(1).strip() if m else ""
    except Exception:
        return ""


def _lead_town(areas):
    """an own big TOWN that one of the areas starts with ('உடுமலை மின் நகர்' -> 'உடுமலை'), else ''"""
    try:
        import validate as V
        rank = V._place_rank() or {}
        for a in areas:
            r = V._lead_rank(a.split()[0], rank)
            if r and r[1] == 2:
                return r[0]
    except Exception:
        pass
    return ""


def lead_of(subs, override=""):
    """owner 13 Dec 22:00: the area a cut day's story opens with - a big TOWN of ours an area starts with (உடுமலை), else the area the
    substation is named after (கோமங்கலம்புதூர் -> கோமங்கலம்), else the two best-known areas by the page's place lists"""
    areas = [a for s in subs for a in s["areas"]]
    if override and all(x.strip() in areas for x in override.split(",")):      # only areas of THIS story
        return override
    t = _lead_town(areas)
    if t:
        return t
    for s in subs:
        own = [a for a in s["areas"] if s["name"].startswith(a) and a != s["name"]] or [a for a in s["areas"] if a == s["name"]]
        if own:
            return own[0]
    try:
        import validate as V
        import cut_template as T
        best = V.fame_order(areas, counts=T._area_counts())
    except Exception:
        best = areas
    try:      # an area of the page's own place lists first (துடியலூர், ஒண்டிப்புதூர் before a village)
        import allnews
        known = [a for a in best if allnews.places_in(a) and not allnews.other_district(f"{a} பகுதியில் மின்தடை")]
        if known:
            return known[0]
    except Exception:
        pass
    return best[0] if best else ""


def _override(day):
    """CUT_LEAD="2026-12-14=a, b;2026-12-15=c" - the owner's chosen lead area for a one-time run"""
    for part in os.environ.get("CUT_LEAD", "").split(";"):
        k, _, v = part.partition("=")
        if k.strip() == day.isoformat() and v.strip():
            return v.strip()
    return ""


def build_drafts(art, allnews, district, today=None):
    """the notice's stories for THIS page, built from the notice itself: [(cut day, draft dict)] - one per cut day that has a substation
    of this district. None when the notice is not laid out by day / substation (the AI writer writes it as before); [] when none of its
    substations is this district's."""
    import cutshare
    blocks = parse_notice(f"{art.get('title') or ''}\n{art.get('text') or ''}", today)      # the first day is often only in the title
    by_district = False
    if not blocks:      # owner 13 Dec 22:21: an article laid out by DISTRICT - only this page's own section
        secs = parse_districts(art.get("text") or "", art.get("title") or "", today)
        if not secs:
            return None
        blocks = [dict(b, own=True) for b in secs if own_district(b["district"], allnews)]
        if not blocks:
            return []
        by_district = True
    own_any, other_any = False, False
    out = []
    follow = _follow_line()
    for b in blocks:
        mine = list(b["subs"]) if b.get("own") else [s for s in b["subs"] if own_sub(s, allnews)]
        other_any = other_any or len(mine) < len(b["subs"])
        if not mine:
            continue
        own_any = True
        areas = [a for s in mine for a in s["areas"]]
        town = _lead_town(areas)
        lead = lead_of(mine, _override(b["day"]))
        head, script, caption, n = story_text(b, mine, district, follow, today, lead)
        day, (t_long, t_short) = b["day"], b["time"]
        short = f"{dated(day, today)}".replace("டிசம்பர் ", "டிச.")
        slides = [{"title": "எப்போது?", "lines": [f"<b>{day.day} {MONTHS[day.month - 1]}</b>", t_long]}]
        for s in mine[:3]:
            slides.append({"title": f"{s['name']} துணை மின் நிலையம்" if s["name"] else "பகுதிகள்", "lines": [", ".join(s["areas"][i:i + 3]) for i in range(0, len(s["areas"]), 3)][:4]})
        d = {"tamil_headline": head, "english_headline": f"{district} power cut on {day:%d %b}: {n} areas ({t_short})",
             "category": "மின் தடை", "location": f"{lead + ', ' if lead else ''}{district} மாவட்டம்", "importance": "High", "scope": "district",
             "_from_notice": True,
             "slides_spec": {"v": 3, "cat": "மின் தடை", "loc": f"{lead}, {district}" if lead else f"{district} மாவட்டம்",
                             "hl1": next((t for t, mx in ((f"{cutshare.opening(district, lead)} {short} மின்தடை", 44),
                                                          (f"{cutshare.opening(district, lead)} {when_word(b['day'], today)} மின்தடை", 48),
                                                          (f"{lead} பகுதியில் {short} மின்தடை", 44), (f"{district}: {short} மின்தடை", 44))
                                          if len(t.replace("  ", " ")) <= mx), f"{short} மின்தடை").replace("  ", " "),
                             "hl2": next((t for t in [" + ".join(f"{s_['name']} துணை மின் நிலையம்" for s_ in mine),
                                                      ", ".join(s_["name"] for s_ in mine) + " துணை மின் நிலையம்",
                                                      ", ".join(a for a in areas if a != lead)[:0] or ", ".join([a for a in areas if a != lead][:2]),
                                                      ] if t and len(t) <= 34), ""),
                             "slides": slides},
             "reel_script": script, "caption": caption,
             "scenes": ["A TNEB lineman working on an electric pole during a scheduled maintenance shutdown, shops with lights off."]}
        out.append((day, d))
    if not own_any:
        return []
    if len(blocks) == 1 and not other_any and not by_district:
        return None      # one day, all ours: the usual writer
    return out


# owner 13 Dec 22:21 (Samayam 136694710: ONE article, the 14 Dec cuts of சேலம், கோவை, திருப்பூர், புதுக்கோட்டை, each in its own section
# "<district> மின் தடை பகுதிகள்:- (time) a, b, c. (<substations> துணை மின்நிலையப் பகுதிகள்)."): each page takes ONLY its own district's
# section; a page whose district has no section writes nothing from it.
DIST_SEC = re.compile(r"([஀-௿]+)\s*மின்\s*தடை\s*பகுதிகள்\s*[:：]\s*-?\s*")
SUB_NOTE = re.compile(r"\(\s*([^()]*?)\s*துணை\s*மின்\s*நிலைய[^()]*\)")
EN_PAREN = re.compile(r"\s*\([A-Za-z0-9 .,'&/-]+\)")


def parse_districts(text, title="", today=None):
    """[{district, day, time, subs: [{name, areas, office}]}] of an article laid out by district; [] when it is not"""
    today = today or datetime.datetime.now(IST).date()
    t = EN_PAREN.sub("", _fix(f"{title}\n{text}"))
    ms = list(DIST_SEC.finditer(t))
    if len(ms) < 2:
        return []
    days = cut_dates(t[:ms[0].start()] or t, "", today)
    if not days:
        return []
    out = []
    for i, m in enumerate(ms):
        sec = t[m.end():ms[i + 1].start() if i + 1 < len(ms) else len(t)]
        tm = _time_of(sec[:200])
        note = SUB_NOTE.search(sec)
        body = sec[:note.start()] if note else sec.split(".")[0]
        body = re.sub(r"^\s*\([^)]*\)\s*", "", body)      # the time in brackets
        areas = [a.strip(" .;:") for a in re.split(r"\s*,\s*", body) if a.strip(" .;:")]
        areas = [a for a in areas if len(a) <= 40 and re.search(r"[஀-௿]", a)]
        if areas and tm:
            out.append({"district": m.group(1), "day": days[0], "time": tm,
                        "subs": [{"name": (note.group(1).strip() if note else ""), "areas": list(dict.fromkeys(areas)), "office": ""}]})
    return out


def own_district(name, allnews):
    return any(name.startswith(n) or n.startswith(name) for n in (getattr(allnews, "SECTION_NAMES", ()) or ()) if n)
