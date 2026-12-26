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
    """'நாளை (டிசம்பர் 14)' / '(டிசம்பர் 15) நாளை மறுநாள்' / 'இன்று (டிசம்பர் 13)' / 'டிசம்பர் 17' (owner 14 Dec: the day after
    tomorrow puts its date first)"""
    w = when_word(day, today)
    d = f"{MONTHS[day.month - 1]} {day.day}"
    if w == "நாளை மறுநாள்":
        return f"({d}) {w}"
    return f"{w} ({d})" if w else d


def instruction(day, all_days, district="", today=None):
    """the writer's instruction for the story of ONE cut day of a several-day notice"""
    others = ", ".join(f"{MONTHS[x.month - 1]} {x.day}" for x in all_days if x != day)
    head = f"{district or '<district>'} மாவட்டத்தில் {dated(day, today)} மின்தடை"      # owner 14 Dec: no count, no time in the headline
    return (
        "OWNER INSTRUCTION FOR THIS STORY (power cut of SEVERAL days - one story per day): this article lists power cuts on "
        f"{len(all_days)} days. Write ONLY the cut of {MONTHS[day.month - 1]} {day.day}. Use ONLY the substations (துணை மின் நிலையம்), "
        f"areas and time window the article gives for {MONTHS[day.month - 1]} {day.day}; leave out everything of {others} completely "
        "(not one area, not one substation, not the other date).\n"
        f"- tamil_headline: exactly \"{head}\" (no count, no time). Use the date exactly as written here.\n"
        f"- reel_script: \"{district or '<district>'} மாவட்டத்தில் {when_word(day, today) or MONTHS[day.month - 1] + ' ' + str(day.day)} மின்தடை.\" then the "
        "reason (\"பராமரிப்பு பணி காரணமாக இந்த மின்தடை.\" unless the article gives another), then SUBSTATION BY SUBSTATION: "
        "\"<substation> துணை மின் நிலையம்.\" followed by every area of it \"a, b, c.\" Name EVERY substation of this day. Never say the "
        "time or a count in the voice (the time is on screen). End with the usual follow line.\n"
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
            out.append({"day": day, "time": tm, "subs": subs, "reason": _reason(sec[:1500]) or _reason(t[:1500])})
    return out


def _reason(text):
    """owner 14 Dec: the notice's own reason line ('மின் பாதை மாற்றும் பணி காரணமாக இந்த மின்தடை.'), '' when it names none (the
    voice then says 'பராமரிப்பு பணி காரணமாக இந்த மின்தடை.')"""
    try:
        import cutshare
        r = cutshare.reason_line({"caption": text})
        return "" if r == cutshare.REASON else r
    except Exception:
        return ""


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


def _voice(op, w, say, t_long, subs, follow, n, reason=""):
    """the voice script: opening, date + time, the count, then SUBSTATION BY SUBSTATION - '<name> துணை மின் நிலையம் – N இடங்கள்.' and
    then ALL its areas one after another. owner 13 Dec 22:32 (hard rule): nothing sits inside a list; any extra sentence (the follow
    line, the share line) comes only after the last substation"""
    # owner 14 Dec: no total, no count, the time is on screen only; the reason is the notice's own one when it gives one
    script = [f"{op} {w} மின்தடை.", reason or "பராமரிப்பு பணி காரணமாக இந்த மின்தடை."]
    for s in subs:
        if s["name"]:
            script.append(f"{s['name']} துணை மின் நிலையம்.")
        script.append(f"{', '.join(s['areas'])}.")
    if follow:
        script.append(follow)
    return script


def _words(script):
    return sum(len(x.split()) for x in script)


def script_word_limit():
    """the power-cut reel's script limit (poster/config.json power_cut.script_max_words, 160) with a small margin for the share line"""
    try:
        import json
        from pathlib import Path
        cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8"))
        pc = cfg.get("power_cut") or {}      # owner 22 Dec: the reel trims its voice and pages every area on screen - one notice is ONE reel
        return max(60, int(pc.get("split_words") or pc.get("script_max_words") or 160) - 8)      # (split only past split_words: ~180+ areas)
    except Exception:
        return 150


def pack_subs(block, subs, today=None, limit=None):
    """owner 13 Dec 22:32: a day whose lists are too long for ONE reel is split BY SUBSTATION into several stories of the same date -
    never inside one substation's list (a substation that alone is longer stays whole). Returns [[sub, ...], ...] in the notice's order"""
    limit = limit or script_word_limit()
    follow = _follow_line()
    day, (t_long, _) = block["day"], block["time"]
    say = f"{MONTHS[day.month - 1]} {day.day}ஆம் தேதி"
    groups, cur = [], []
    for s in subs:
        trial = cur + [s]
        if cur and _words(_voice("கோவை கோமங்கலம் பகுதியில்", "நாளை மறுநாள்", say, t_long, trial, follow, sum(len(x["areas"]) for x in trial))) > limit:
            groups.append(cur)
            cur = [s]
        else:
            cur = trial
    if cur:
        groups.append(cur)
    return groups


def story_text(block, subs, district, follow, today=None, lead_town=""):
    """the story of ONE cut day of this page (its own substations only, one part of a split day), every fact from the notice; never an
    officer's name. owner 13 Dec 21:58: headline and voice open "<district> <main area> பகுதியில் நாளை மின்தடை" (cutshare.opening); the
    date and the time follow in sentence 2; then substation by substation with every area (22:32: never cut, never interrupted)"""
    import cutshare
    day, (t_long, t_short) = block["day"], block["time"]
    n = sum(len(s["areas"]) for s in subs)
    when = dated(day, today)
    w = when_word(day, today) or f"{MONTHS[day.month - 1]} {day.day}"
    op = f"{district} மாவட்டத்தில்"      # owner 14 Dec: '<district> மாவட்டத்தில் <day> மின்தடை', no area in the opening
    main_ = cutshare.main_label(district, lead_town) if lead_town else (subs[0]["areas"][0] if subs and subs[0]["areas"] else "")
    tail_ = (f"{main_} உள்ளிட்ட பகுதிகளில் " if n > 1 else f"{main_} பகுதியில் ") if main_ else ""
    head = f"{op} {when} மின்தடை: {tail_}{t_long}"      # owner 18 Dec (Kovai Minnal pattern): the area and the time in the headline
    say = f"{MONTHS[day.month - 1]} {day.day}ஆம் தேதி"
    script = _voice(op, w, say, t_long, subs, follow, n, block.get("reason") or "")
    try:      # owner 21 Dec: the one voice form of every power cut (cutshare.owner_voice) - main area + date, time, reason, substation by substation
        v_ = cutshare.owner_voice(district, w, block.get("reason") or "", subs, follow,
                                  main=next((x["name"] for x in subs if x.get("name")), main_), day=day, time_long=t_long)
        script = re.split(r"(?<=[.!?])\s+", v_.strip())
    except Exception:
        pass
    caption = "\n".join([f"⚡ {head}", "", f"🗓️ நாள்: {day.day} {MONTHS[day.month - 1]} {day.year}", f"⏰ நேரம்: {t_long}", ""]
                        + [(f"🏘️ {o['name']} துணை மின் நிலையம்: " if o["name"] else "📍 பகுதிகள்: ") + f"{', '.join(o['areas'])}." for o in subs]
                        + ["", "உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏"])
    return head, " ".join(script), caption, n


# ---------------------------------------------------------------- owner 13 Dec 22:32 (hard rule): the voice reads a substation's areas ONE
# AFTER ANOTHER. No other sentence (tip, share line, follow line, a second date ...) may sit between its first and its last area.
_JOIN = re.compile(r"[\s,.;:–\-]+|மற்றும்|உள்ளிட்ட|ஆகிய|பகுதிகள்|பகுதிகளில்|இடங்கள்")


def _squash(t):
    return re.sub(r"[\s.]+", "", _fix(str(t or "")))


def _opening_end(s):
    """where the hook ends: the end of the 2nd sentence (the area named in 'கோவை X பகுதியில் நாளை மின்தடை.' is no part of a list)"""
    n = 0
    for m in re.finditer(r"[.!?](?=\s|$)", s):
        n += 1
        if n == 2:
            return m.end()
    return 0


def list_gaps(script, groups):
    """[(substation, the text sitting inside its list)] - [] when every list is read in one piece. A list is a run of its area names
    separated only by commas / 'மற்றும்'; two runs of the same substation with other words between them = the list was cut in two.
    A single area named in the hook (first two sentences) is not a list. groups = [{'name', 'areas'}]"""
    s = _fix(str(script or ""))
    hook = _opening_end(s)
    bad = []
    for g in groups:
        areas = sorted({a.strip() for a in g.get("areas") or [] if a and a.strip()}, key=len, reverse=True)
        if len(areas) < 2:
            continue
        taken, pos = [False] * (len(s) + 1), []
        hdr = f"{g['name']} துணை மின் நிலையம்" if g.get("name") else ""
        sc = s.replace(hdr, " " * len(hdr)) if hdr else s      # the substation's own header (its name may hold area names) is no list
        for a in areas:
            for m in re.finditer(re.escape(a), sc):
                if not any(taken[m.start():m.end()]):
                    for i in range(m.start(), m.end()):
                        taken[i] = True
                    pos.append((m.start(), m.end()))
        pos.sort()
        runs, gaps = [], []
        for st, en in pos:
            if runs:
                between = s[runs[-1][-1][1]:st]
                rest = re.sub(r"\d+", " ", _JOIN.sub(" ", between.replace(f"{g.get('name', '')} துணை மின் நிலையம்", " "))).strip()
                if not rest:
                    runs[-1].append((st, en))
                    continue
                gaps.append(re.sub(r"\s+", " ", between).strip(" ,.;:–-")[:80])
            runs.append([(st, en)])
        runs = [r for r in runs if not (len(r) == 1 and r[0][1] <= hook)]      # the hook's own area
        if len(runs) > 1:
            bad.append((g.get("name", ""), gaps[0] if gaps else ""))
    return bad


def caption_groups(caption):
    """[{'name', 'areas'}] from a power-cut caption's list lines ('🏘️ <name> துணை மின் நிலையம்: a, b, c.' / '📍 பகுதிகள்: a, b.')"""
    out = []
    for line in str(caption or "").split("\n"):
        m = re.match(r"^\s*(?:🏘️?|📍)\s*([^:\n]{0,70}?)\s*:\s*(.+)$", line)
        if not m:
            continue
        areas = [a.strip(" .;") for a in re.split(r"\s*,\s*", re.sub(r"\s*(?:ஆகிய|உள்ளிட்ட)?\s*(?:பகுதிகள்|இடங்கள்)?\s*\.?\s*$", "", m.group(2)))]
        areas = [a for a in areas if a and len(a) <= 40]
        if len(areas) >= 2:
            out.append({"name": re.sub(r"\s*துணை\s*மின்\s*நிலைய(?:ம்)?.*$", "", m.group(1)).strip(), "areas": areas})
    return out


def voice_ok(script, groups):
    return not list_gaps(script, groups)


def move_gaps_after(script, groups):
    """the AI writer's script with every sentence that sits INSIDE a substation's list moved behind the list (hard rule 22:32).
    Returns the script (unchanged when it is fine or cannot be fixed safely)."""
    if voice_ok(script, groups):
        return script
    sents = re.split(r"(?<=[.!?])\s+", str(script or "").strip())
    for _ in range(6):
        moved = False
        for g in groups:
            areas = [a for a in g.get("areas") or [] if a]
            idx = [i for i, x in enumerate(sents) if i > 0 and any(a in x for a in areas)]      # owner 21 Dec: the opening names the main area - it is no list
            if len(idx) < 2:
                continue
            lo, hi = idx[0], idx[-1]
            inside = [i for i in range(lo, hi + 1) if i not in idx and not (g.get("name") and g["name"] in sents[i])]
            if inside:
                extra = [sents[i] for i in inside]
                sents = [x for i, x in enumerate(sents) if i not in inside]
                hi -= len(inside)
                sents[hi + 1:hi + 1] = extra
                moved = True
        if not moved:
            break
    out = " ".join(sents)
    return out if voice_ok(out, groups) else str(script or "")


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


# ---------------------------------------------------------------- owner 13 Dec 22:32 (duplicate rule): judged per AREA and per cut DAY,
# never per source or per page. A substation whose areas are already filed (any paper) for that day is not written again; another
# substation of the same day (another paper, another page of the notice) is.
def _filed_rows(recent, today=None):
    """[(set of cut days, normalised text)] of the filed power-cut stories (headline + script + caption + areas)"""
    out = []
    try:
        import freshness as fr_
    except Exception:
        return out
    today = today or datetime.datetime.now(IST).date()
    for r in recent or []:
        h = str(r.get("headline_ta") or r.get("tamil_headline") or "")
        try:
            if not fr_._cutdate().is_cut(h):
                continue
        except Exception:
            continue
        script = str(r.get("reel_script") or "")
        if not script:
            try:
                import collect
                script = collect._filed_script(r) or ""
            except Exception:
                script = ""
        text = " ".join([h, script, str(r.get("caption") or ""), str(r.get("areas") or "")])
        days = set()
        try:
            d, _ = fr_.cut_day(h, r.get("published") or r.get("researched") or "")
            if d:
                days.add(d)
        except Exception:
            pass
        try:
            days |= set(cut_dates(text, "", today))
        except Exception:
            pass
        if days:
            out.append((days, _squash(text), _squash(h)))
    return out


def sub_covered(day, sub, rows):
    """True when this substation's cut of `day` is already filed: most of its areas (at least 2, or the one it has) are in a filed story
    of that day, or the substation's own name stands in the filed headline"""
    areas = [a for a in sub.get("areas") or [] if a]
    if not areas:
        return False
    name = _squash(sub.get("name") or "")
    texts = []
    for row in rows:
        days, text, head = (tuple(row) + ("",))[:3]
        if day not in days:
            continue
        if len(name) >= 5 and name in head:      # a filed headline names this very substation ('உடுமலை இந்திரா நகர் பகுதியில் ...' - no script on file)
            return True
        texts.append(text)
    # owner 14 Dec (duplicates per AREA + DAY): covered only when every area is filed (1 in 10 may be spelt differently by another
    # paper) - a substation that adds areas to a filed cut is written again with its whole list. The areas of EVERY filed cut of that
    # day count together (areas spread over two posted cuts of one day are not written a third time)
    text = " ".join(texts)
    hit = sum(1 for a in areas if _squash(a) and _squash(a) in text)
    return bool(texts) and hit >= min(2, len(areas)) and hit >= len(areas) - len(areas) // 10


def fresh_subs(day, subs, recent, today=None):
    """the substations of `day` that are not filed yet (any paper, any source)"""
    if not recent:
        return list(subs)
    rows = _filed_rows(recent, today)
    return [s for s in subs if not sub_covered(day, s, rows)]


def all_filed(draft, recent, today=None):
    """True when EVERY substation of this story's day is already filed - the story is a duplicate (judged by area + day only)"""
    subs, day = draft.get("_cut_subs") or [], draft.get("_cut_day")
    if not subs or not day or not recent:
        return False
    try:
        d = datetime.date.fromisoformat(day)
    except Exception:
        return False
    return not fresh_subs(d, subs, recent, today)


LAST = {"why": ""}


def build_drafts(art, allnews, district, today=None, recent=None, force=False):
    """the notice's stories for THIS page, built from the notice itself: [(cut day, draft dict)] - one per cut day (and, when a day's
    lists are too long for one reel, one per group of substations - never inside a substation) that has a substation of this
    district. None when the notice is not laid out by day / substation (the AI writer writes it as before); [] when none of its
    substations is this district's, or all are filed already (LAST['why'] says which)."""
    import cutshare
    LAST["why"] = ""
    blocks = parse_notice(f"{art.get('title') or ''}\n{art.get('text') or ''}", today)      # the first day is often only in the title
    by_district = False
    if not blocks:      # owner 13 Dec 22:21: an article laid out by DISTRICT - only this page's own section
        secs = parse_districts(art.get("text") or "", art.get("title") or "", today)
        if not secs:
            return None
        blocks = [dict(b, own=True) for b in secs if own_district(b["district"], allnews)]
        if not blocks:
            LAST["why"] = "other district"
            return []
        by_district = True
    own_any, other_any, filed_any, split_any = False, False, False, False
    out = []
    follow = _follow_line()
    for b in blocks:
        mine = list(b["subs"]) if b.get("own") else [s for s in b["subs"] if own_sub(s, allnews)]
        other_any = other_any or len(mine) < len(b["subs"])
        if not mine:
            continue
        own_any = True
        fresh = fresh_subs(b["day"], mine, recent, today)
        if len(fresh) < len(mine):
            filed_any = True
        if not fresh:
            continue
        groups = pack_subs(b, fresh, today)
        split_any = split_any or len(groups) > 1
        for mine in groups:
            out.append((b["day"], _draft(b, mine, district, follow, today, cutshare)))
    if not own_any:
        LAST["why"] = "other district"
        return []
    if not out:
        LAST["why"] = "already filed"
        return []
    if len(blocks) == 1 and not other_any and not by_district and not filed_any and not split_any and not force:
        return None      # one day, all ours: the usual writer (force: the notice's own draft - when the writer left an area out)
    return out


def _draft(b, mine, district, follow, today, cutshare):
    areas = [a for s in mine for a in s["areas"]]
    lead = lead_of(mine, _override(b["day"]))
    head, script, caption, n = story_text(b, mine, district, follow, today, lead)
    day, (t_long, t_short) = b["day"], b["time"]
    short = f"{dated(day, today)}".replace("டிசம்பர் ", "டிச.")
    slides = [{"title": "எப்போது?", "lines": [f"<b>{day.day} {MONTHS[day.month - 1]}</b>", t_long]}]
    for s in mine[:3]:
        slides.append({"title": f"{s['name']} துணை மின் நிலையம்" if s["name"] else "பகுதிகள்", "lines": [", ".join(s["areas"][i:i + 3]) for i in range(0, len(s["areas"]), 3)][:4]})
    d = {"tamil_headline": head, "english_headline": f"{district} power cut on {day:%d %b}: {n} areas ({t_short})",
         "category": "மின் தடை", "location": f"{lead + ', ' if lead else ''}{district} மாவட்டம்", "importance": "High", "scope": "district",
         "_from_notice": True, "_cut_day": day.isoformat(), "_cut_subs": [{"name": s["name"], "areas": list(s["areas"])} for s in mine],
         "slides_spec": {"v": 3, "cat": "மின் தடை", "loc": f"{lead}, {district}" if lead else f"{district} மாவட்டம்",
                         # owner 14 Dec (the power-cut format): big headline, the time below it, the small box of the substations
                         "hl1": head.split(": ")[0] if len(head.split(": ")[0]) <= 64 else f"{district} மாவட்டத்தில் {short} மின்தடை",
                         "hl2": t_long if len(t_long) <= 44 else t_short,
                         "box": cutshare.box_line(mine),
                         "slides": slides},
         "reel_script": script, "caption": caption,
         "scenes": ["A TNEB lineman working on an electric pole during a scheduled maintenance shutdown, shops with lights off."]}
    assert voice_ok(script, d["_cut_subs"]), list_gaps(script, d["_cut_subs"])      # hard rule: every substation's list is read in one piece
    return d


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
            out.append({"district": m.group(1), "day": days[0], "time": tm, "reason": _reason(sec[:600]) or _reason(t[:ms[0].start()][-1500:]),
                        "subs": [{"name": (note.group(1).strip() if note else ""), "areas": list(dict.fromkeys(areas)), "office": ""}]})
    return out


def own_district(name, allnews):
    return any(name.startswith(n) or n.startswith(name) for n in (getattr(allnews, "SECTION_NAMES", ()) or ()) if n)


# ---------------------------------------------------------------- owner 13 Dec 22:32 (cross-page routing, no cross-repo token): EVERY page runs its own
# power-cut collection and also reads the state-wide / neighbouring-district listings; a multi-district article (a Coimbatore-filed
# Dinamalar notice with an Udumalai substation, a Samayam list of 4 districts) is taken for the part of OUR district only.
DINAMALAR_PAGES = {"coimbatore": "tamil-nadu-district-news-coimbatore", "salem": "tamil-nadu-district-news-salem",
                   "erode": "tamil-nadu-district-news-erode", "karur": "tamil-nadu-district-news-karur",
                   "tiruppur": "tamil-nadu-district-news-tiruppur", "trichy": "tamil-nadu-district-news-trichirappalli",
                   "namakkal": "tamil-nadu-district-news-namakkal"}
EXTRA_PAGES = {"coimbatore": ("nilgiris",), "salem": ("dharmapuri", "kallakurichi"), "erode": ("nilgiris",), "karur": ("dindigul",),
               "tiruppur": ("dindigul",), "trichy": ("perambalur", "pudukottai", "ariyalur"), "namakkal": ("dharmapuri",)}      # owner 26 Dec: Dinamalar spells it pudukottai (the double-k address is a 404)
POWER_SLUG = re.compile(r"power|shut|current|electric|maint|tneb|tangedco|outage|substation|transformer|min-?t[ah]+[dt]ai|mintadai|eb-", re.I)


def neighbour_pages(own_slug):
    """[(name, Dinamalar listing url)] of the other districts' pages to scan for notices that also name OUR district. Our 7 pages first;
    a district that is not one of our pages is scanned too (its articles can carry our district's section) but never written for."""
    own = next((k for k, v in DINAMALAR_PAGES.items() if v.split("news-")[-1] in str(own_slug or "")), "")
    out = [(k, f"https://www.dinamalar.com/news/{v}") for k, v in DINAMALAR_PAGES.items() if k != own]
    out += [(x, f"https://www.dinamalar.com/news/tamil-nadu-district-news-{x}") for x in EXTRA_PAGES.get(own, ())]
    return out


def power_slug(url):
    """a Dinamalar link whose English slug is about a power cut / shutdown (the listing gives no titles)"""
    return bool(POWER_SLUG.search(str(url or "").split("/news/")[-1]))


def own_part(art, allnews, district, today=None, recent=None):
    """(drafts, why): the stories of THIS page's part of any article - one laid out by day / substation (Dinamalar) or by district
    (Samayam). drafts = [] with why 'other district' / 'already filed'; None = the article is not laid out that way"""
    try:
        d = build_drafts(art, allnews, district, today, recent)
    except Exception:
        return None, ""
    return d, LAST["why"]


def notice_fresh(n, others):
    """True when a notice's own substations (n['subs'] = [{name, areas, day}]) are not all filed / written already. others = dicts with
    title, areas, days / cut_day. Judged per area + cut day only (owner 22:32)"""
    rows = []
    for o in others:
        days = set()
        for x in list(o.get("days") or []) + [o.get("cut_day")]:
            try:
                days.add(datetime.date.fromisoformat(str(x)))
            except Exception:
                pass
        if days:
            rows.append((days, _squash(" ".join([str(o.get("title") or "")] + [str(a) for a in o.get("areas") or []])), _squash(str(o.get("title") or ""))))
    for sub in n.get("subs") or []:
        try:
            day = datetime.date.fromisoformat(sub.get("day"))
        except Exception:
            return True
        if not sub_covered(day, sub, rows):
            return True
    return not (n.get("subs"))


# owner 20 Dec ("Power cut news list all area do not Miss"): a one-day notice is written by the AI writer; when its voice or its caption
# leaves out even ONE area of the notice, the notice's own draft (every substation, every area - built above) is posted instead.
def _area_in(area, text_sq):
    a = _squash(area)
    if not a:
        return True
    if a in text_sq:
        return True
    import difflib      # a spelling the writer evened out ("பள்ளிபாளையம்" / "பள்ளிப்பாளையம்")
    n = len(a)
    if n < 4:
        return False
    for i in range(0, max(1, len(text_sq) - n + 2)):
        if text_sq[i] == a[0] and max(difflib.SequenceMatcher(None, a, text_sq[i:i + k]).ratio() for k in (n - 2, n - 1, n, n + 1, n + 2)) >= 0.88:
            return True
    return False


def missing_areas(story, subs):
    """{'voice': [...], 'caption': [...]} - the notice's areas (subs = [{'name', 'areas'}]) the written story does not name"""
    voice = _squash((story or {}).get("reel_script"))
    cap = _squash((story or {}).get("caption"))
    areas = list(dict.fromkeys(a for s in subs or [] for a in s.get("areas") or [] if str(a).strip()))
    return {"voice": [a for a in areas if not _area_in(a, voice)], "caption": [a for a in areas if not _area_in(a, cap)]}


def complete_story(art, story, allnews, district, today=None, recent=None):
    """(the story to file, note). The writer's story when it names every area of the notice (or the notice has no day / substation
    layout); else the notice's own draft with every area, and a note of what the writer left out"""
    try:
        drafts = build_drafts(art, allnews, district, today, recent, force=True)
    except Exception as e:
        return story, f"area check skipped: {str(e)[:80]}"
    if not drafts or len(drafts) != 1:
        return story, ""
    d = drafts[0][1]
    miss = missing_areas(story, d.get("_cut_subs"))
    if not miss["voice"] and not miss["caption"]:
        return story, ""
    gone = list(dict.fromkeys(miss["voice"] + miss["caption"]))
    return d, f"the writer left out {len(gone)} area(s) ({', '.join(gone[:6])}) - the notice's own draft with every area is filed instead"
