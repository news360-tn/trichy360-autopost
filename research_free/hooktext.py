"""owner 2 Jan 2027: the first screen and the first line of a news (1,042 news reels of 6 pages, 21 Dec - 2 Jan, each compared only with reels of
its own kind: how many people swipe away at once; about 51% on average).

  1. the small place where it happened comes first ("X அருகே")              4.4 points fewer swipe away   (226 reels)
  2. a vehicle of the news in the first picture                              3.8 fewer                     (209)
  3. a meeting, a stage or a table as the first picture                      5.6 MORE                      (75)
  4. the first line on screen holds the whole matter in 5-6 words            2.3 fewer                     (327)
  5. crime / accident: how many people, at once in the headline              2.8 fewer                     (77)
  6. sentence 1 that ends with an empty word ('... ஏற்பட்டுள்ளது', '... நடைபெற்றது') instead of the event: 5.7 points MORE swipe away, and a
     fifth to a third less watch time (3,827 reels of 5 weeks; in both halves of the time)

problems() is a SOFT check of the words: run.judge asks it once, on the first draft, and only the free models repair it. It never holds a news,
never costs a paid call, and stands below every check of facts, places, names and law: a repair that brings a real mistake is not taken
(mend.weight). Never the home place of a person (validate._HOME_RE); in a sexual offence or a suicide nothing more exact is asked for.
picture() does the same for the wording of the cover picture's request (collect.image_scenes).
Text only - nothing here touches the design. The same file on all 7 pages."""
import re

PREFIX = "first screen:"
_TA = "஀-௿"

HYPE = re.compile(r"அதிர்ச்சி|பரபரப்ப|ஷாக்|பகீர்|திடுக்|பயங்கர|கொடூர")
QUESTION = re.compile(r"(?:எந்தெந்த|எந்த|என்ன|ஏன்|எப்படி|எப்போது|யார்|எங்கே|எங்கு|தெரியுமா|எத்தனை|எவ்வளவு)[^?]{0,40}\?")      # 'முறைகேடு?' is no bait: it says that nothing is proved
ACCIDENT = re.compile(r"விபத்|(?<![஀-௿])மோதி|மோதிய|மோதல்|கவிழ்|படுகாயம|காயம|உயிரிழ|பலி(?=\W|$)|தீப்பிடி|தீ\s*விபத்")
SEXUAL = re.compile(r"பாலியல்|போக்சோ|போக்ஸோ|பலாத்கார|வன்கொடுமை|சில்மிஷ|ஆபாச|நிர்வாண")
COUNT = re.compile(rf"(?<![\d.,])(\d{{1,3}})\s*(?:[{_TA}]+\s+)?பேர்[{_TA}]*\s+(?:[{_TA}]+\s+){{0,3}}?(கைது|காயம|படுகாயம|உயிரிழ|பலி|மீட்பு|மீட்க)")
EMPTY_END = re.compile(r"(?:ஏற்பட்டுள்ளது|ஏற்பட்டது|நடைபெற்றது|நடைபெற்றுள்ளது|நடந்தது|நடந்துள்ளது|நிகழ்ந்தது|நிகழ்ந்துள்ளது|அரங்கேறியுள்ளது|வெளியாகியுள்ளது|தெரிவிக்கப்பட்டுள்ளது)$")
WORDS = {"2": "இருவர|இரண்டு|2", "3": "மூவர|மூன்று|3", "4": "நால்வர|நான்கு|4", "5": "ஐவர|ஐந்து|5"}
# a meeting of people who decide - never 'பக்தர்கள் கூட்டம்' (a crowd)
MEETING = re.compile(r"(?:குறைதீர்|குறைதீர்க்கும்|நகராட்சி|மாநகராட்சி|பேரூராட்சி|ஊராட்சி|ஒன்றிய|ஒன்றியக்குழு|மன்ற|மாமன்ற|நகர்மன்ற|கவுன்சில்|கவுன்சிலர்கள்|சாதாரண|அவசர|"
                     r"ஆலோசனை|ஆய்வு|ஆய்வுக்|நிர்வாகிகள்|செயற்குழு|பொதுக்குழு|பேரவை|சங்க|கிராம\s*சபை|கிராமசபை)\s*(?:நாள்\s*)?கூட்டம்\s*(?:நடைபெற்றது|நடந்தது|நடத்தப்பட்டது)?\s*(?:$|[:,-])")
AHEAD = re.compile(r"நாளை|நாளைய|நடைபெற\s*(?:உள்ள|இருக்)|நடைபெறும்|நடக்கும்|நடக்கிறது|நடைபெறுகிறது|அறிவிப்பு")
HALL = re.compile(r"\b(?:meeting|conference|council|assembly|seminar)\s+(?:hall|room|table|chamber)\b|\bauditorium\b|\bpodium\b|\bdais\b|"
                  r"\b(?:on|decorated|large|main)\s+(?:a\s+|the\s+)?stage\b|\blong\s+(?:wooden\s+)?table\b|\b(?:around|at)\s+(?:a|the)\s+(?:\w+\s+)?table\b|\bseated\s+(?:around|at)\b|\bsitting\s+around\b", re.I)
VEHICLES = ((r"லாரி|டிப்பர்", r"lorry|truck|tipper", "the lorry"), (r"பஸ்|பேருந்து", r"\bbus(?:es)?\b", "the bus"),
            (r"(?<![஀-௿])கார்(?![஀-௿])|காரில்|கார்கள்|காரை|கார்\s", r"\bcars?\b|\bSUV\b|sedan|hatchback", "the car"), (r"ஆட்டோ", r"auto[- ]?rickshaw|\bauto\b", "the autorickshaw"),
            (r"பைக்|மொபட்|மொபெட்|ஸ்கூட்டர்|இருசக்கர|டூவீலர்", r"bike|motorcycle|two[- ]wheeler|scooter|moped", "the motorcycle"), (r"(?<![஀-௿])வேன்", r"\bvan\b", "the van"),
            (r"டிராக்டர்", r"tractor", "the tractor"), (r"ரயில்|ரெயில்", r"train|railway|locomotive", "the train"), (r"ஆம்புலன்ஸ்", r"ambulance", "the ambulance"))


def _spec(d):
    s = (d or {}).get("slides_spec")
    return s if isinstance(s, dict) else {}


def _lines(d):
    """(tamil_headline, hl1, hl2) as written"""
    s = _spec(d)
    return tuple(re.sub(r"<[^>]+>", "", str(x or "")).strip() for x in ((d or {}).get("tamil_headline"), s.get("hl1"), s.get("hl2")))


def _skip(d):
    try:
        import viral
        if viral._is_cut(d):
            return True
    except Exception:
        pass
    return bool(re.search(r"ராசி\s*பலன்|ராசிபலன்|தங்கம்\s*விலை|தங்கம்,\s*வெள்ளி", _lines(d)[0]))


def _private(d, article):
    """a sexual offence or a suicide: nothing more exact is asked for"""
    t = " ".join(_lines(d)) + " " + str((d or {}).get("reel_script") or "")
    if SEXUAL.search(t) or SEXUAL.search(str(article or "")[:1500]):
        return True
    try:
        import legal
        return bool(legal.is_suicide(t) or legal.is_suicide(str(article or "")[:1500]))
    except Exception:
        return bool(re.search(r"தற்கொலை", t))


def event_places(article, rank=None):
    """the small places the article gives for the event, in its order: 'X அருகே' in a sentence about the event, or the village after
    '<district town> அருகே (உள்ள)'. Never a person's home, never a street, a temple or a shop, never the district itself."""
    import validate as V
    rank = V._place_rank() if rank is None else rank
    known = {V._old_print(k): v for k, v in (rank or {}).items()}
    out = []
    for s in re.split(r"(?<=[.!?])\s+|\n", V._old_print(str(article or "")[:900])):      # the news itself stands at the beginning
        if not V._EVENT_SENT.search(s):
            continue
        s = V._HOME_RE.sub(" ", s)
        for m in re.finditer(rf"([{_TA}]{{4,}})\s+(?:அருகே|அருகில்)(?:\s+உள்ள)?(?:\s+([{_TA}]{{4,}}))?", s):
            for w in (m.group(1), m.group(2) or ""):
                r = V._lead_rank(w, known) if w else None
                if not w or (r is not None and r[1] == 3) or V._is_place(w, V._AREA_NOUN + V._STREET_NOUN + V._NOT_HOME):
                    continue
                if r is None and not V._PLACE_LIKE.search(w):
                    continue
                name = r[0] if r is not None else w
                if name not in out:
                    out.append(name)
    return out


def _has_small_place(text, places, rank):
    import validate as V
    known = {V._old_print(k): v for k, v in (rank or {}).items()}
    for w in re.findall(rf"[{_TA}]{{3,}}", V._old_print(text)):
        if any(w[:5] == V._old_print(p)[:5] for p in places):
            return True
        r = V._lead_rank(w, known)
        if r is not None and r[1] < 3:
            return True
    return False


def _names_district(text, rank):
    import validate as V
    known = {V._old_print(k): v for k, v in (rank or {}).items()}
    return any((V._lead_rank(w, known) or ("", 0))[1] == 3 for w in re.findall(rf"[{_TA}]{{3,}}", V._old_print(text)))


def _headline_place(head, rank):
    """the small place the headline itself has before 'அருகே / பகுதியில் / பேருந்து நிலையத்தில் ...'; '' when it has none"""
    import validate as V
    known = {V._old_print(k): v for k, v in (rank or {}).items()}
    lead = V._HOME_RE.sub(" ", str(head or "").split(":")[0])
    m = re.search(rf"([{_TA}]{{4,}})\s+(?:அருகே|அருகில்|பகுதியில்|பேருந்து\s+நிலையத்தில்|பஸ்\s+ஸ்டாண்டில்|மேம்பாலத்தில்|சந்திப்பில்|சாலையில்)", lead)
    if not m:
        return ""
    w = m.group(1)
    r = V._lead_rank(V._old_print(w), known)
    if (r is not None and r[1] == 3) or V._is_place(w, V._AREA_NOUN + V._STREET_NOUN + V._NOT_HOME):
        return ""
    return w


def place_problem(d, article, rank=None):
    import validate as V
    rank = V._place_rank() if rank is None else rank
    places = event_places(article, rank)
    head, hl1, _ = _lines(d)
    own = _headline_place(head, rank)
    if own and hl1 and _names_district(hl1, rank) and not _has_small_place(hl1, [own], rank):
        return f"hl1 names only the big town although tamil_headline has the place '{own}' - hl1 names '{own}' too (the big town before it only when there is room)"
    if not places or re.search(r"மாவட்டம்\s+முழுவதும்|மாவட்டத்தில்", head):      # a news of the whole district
        return ""
    near = [w for w in re.findall(rf"[{_TA}]{{5,}}", V._HOME_RE.sub(" ", str(article or "")[:900])) if V._PLACE_LIKE.search(w) and not _names_district(w, rank)]
    bad = [n for n, t in (("tamil_headline", head), ("hl1", hl1)) if t and not _has_small_place(t, places + near, rank)]      # another village of it is right too
    if not bad:
        return ""
    return (f"{' and '.join(bad)} names only the big town; the article says '{places[0]} அருகே' - when that is where the event happened, open with "
            f"it ('{places[0]} அருகே ...'); never the home place of a person in the news")


def count_problem(d, article):
    """crime and accident: how many people were arrested / hurt / died, when the beginning of the article says it"""
    head, hl1, hl2 = _lines(d)
    t = " ".join((head, hl1, hl2))
    try:
        import noname
        crime = noname.is_crime(head)
    except Exception:
        crime = bool(re.search(r"கைது|கொள்ளை|திருட்டு|மோசடி", head))
    if not (crime or ACCIDENT.search(head)):
        return ""
    m = COUNT.search(str(article or "")[:900])
    if not m or int(m.group(1)) < 2:
        return ""
    n = m.group(1)
    if re.search(rf"(?<!\d)(?:{WORDS.get(n, n)})", t) or re.search(rf"\d+\s*(?:[{_TA}]+\s+)?(?:பேர்|பெண்|மாணவ|தொழிலாள)|இருவர|மூவர|நால்வர", head + " " + hl1):
        return ""
    return (f"the article says '{m.group(0).strip()}' - when that is this news, the number of people stands in tamil_headline and in hl1 or hl2 "
            f"('{n} பேர் {m.group(2)}...')")


def matter_problem(d, article):
    """a meeting is no news for the viewer: what was decided or complained about is"""
    head, hl1, _ = _lines(d)
    for t in (head, hl1):
        if t and not AHEAD.search(t) and (re.search(r"\d+\s*தீர்மான", t) or MEETING.search(t)):
            return ("the headline tells of a meeting / the number of resolutions; lead with the ONE matter of it that touches the people most, as the "
                    "article tells it ('X-இல் 800 தெருவிளக்குகள் எரியவில்லை என புகார்', not 'X நகராட்சி கூட்டம்: 65 தீர்மானங்கள்')")
    return ""


def whole_problem(d):
    """hl1 of 2-4 short words is only the subject"""
    hl1 = _lines(d)[1]
    w = hl1.split()
    bare = bool(re.search(r"விபத்து\s*$", hl1)) and not re.search(r"\d", hl1)      # 'X அருகே கார் விபத்து': who was hurt is the news
    if hl1 and ((len(w) <= 4 and len(hl1) <= 30) or bare):
        return (f"hl1 '{hl1}' is only the subject; tell the whole matter in 5-6 short words, at most 40 characters: the place of "
                "the event + who or what + what exactly happened, only as the article says it (not 'X அருகே பஸ் விபத்து' but 'X அருகே பஸ் மோதி 9 பேர் காயம்')")
    return ""


def hype_problem(d, article):
    t = " ".join(_lines(d)) + " " + re.split(r"(?<=[.!?])\s+", str((d or {}).get("reel_script") or "").strip())[0]
    m = HYPE.search(t)
    if m and not re.search(re.escape(m.group(0)[:5]), str(article or "")):
        return f"'{m.group(0)}' is not in the article - take it out of the headline, hl1, hl2 and sentence 1 and tell the fact itself"
    if any(QUESTION.search(x) for x in _lines(d)):
        return "the headline / hl1 asks a question - tell the fact itself"
    return ""


def ending_problem(d):
    """the first spoken sentence ends with what happened, not with 'it took place'"""
    one = re.split(r"(?<=[.!?])\s+", str((d or {}).get("reel_script") or "").strip())[0].strip(" .!?")
    m = EMPTY_END.search(one)
    if m:
        return (f"sentence 1 of reel_script ends with the empty word '{m.group(0)}'; end it with the event itself, only as the article says it "
                "(not 'X அருகே விபத்து ஏற்பட்டுள்ளது' but 'X அருகே பஸ் மோதி 9 பேர் காயமடைந்தனர்')")
    return ""


def picture(scene, d):
    """what the request of the cover picture should show instead; '' when it is right. Words only: the look of the pictures stays as it is"""
    try:
        one, head = str(scene or ""), " ".join(_lines(d))
        if SEXUAL.search(head):
            return ""
        m = HALL.search(one)
        if m and not re.search(r"தேர்வு|திருமண|கல்யாண|ஆடிட்டோரிய|அரங்க", head):
            return (f"SCENE 1 SHOWS '{m.group(0)}'. Show the matter of this news itself in its own place (the dark street, the broken road, the water tank, "
                    "the crop, the goods) - never a meeting, a hall, a stage or people at a table.")
        for ta, en, name in VEHICLES:
            if re.search(ta, head) and not re.search(en, one, re.I):
                return (f"SCENE 1 LEAVES OUT {name} of this news. Put it large in the picture; in an accident or a crime only as it stands there afterwards "
                        "(no victim, no number plate).")
    except Exception as e:
        print("picture request check skipped:", str(e)[:100])
    return ""


def problems(d, article, rank=None):
    """the soft problems of a first draft; [] when nothing is wrong, or when anything here fails"""
    try:
        if not isinstance(d, dict) or _skip(d):
            return []
        private = _private(d, article)
        found = []
        for f in (() if private else (lambda: place_problem(d, article, rank), lambda: count_problem(d, article), lambda: whole_problem(d))) + (
                lambda: matter_problem(d, article), lambda: hype_problem(d, article), lambda: ending_problem(d)):
            try:
                found.append(f())
            except Exception as e:
                print("first screen check skipped:", str(e)[:100])
        return [f"{PREFIX} {x}" for x in found if x]
    except Exception:
        return []


def soft_only(errs):
    """True when nothing but these soft problems is left"""
    return bool(errs) and all(str(e).startswith(PREFIX) for e in errs)
