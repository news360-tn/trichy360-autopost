"""owner 11 Dec (source audit: Tirupur RN-609 was a Tenkasi camp, Erode RN-640 an Ulundurpet crash): the last district check before
posting, also for picked / manual-link news. The same file on all 7 pages.

  1. the paper filed the article under ANOTHER district (dinakaran.com/district/tirunelveli-...) and the headline / location names none of
     our places as a whole word ('கடையநல்லூர்' contains 'நல்லூர்', a Tirupur town - that is not our place) -> held
  2. the article is not on our district's own page, the headline names none of our places, and the caption's first line / the location
     names a town of another district -> held (the story's main place is elsewhere)

Only a SPECIFIC other district holds a story: news with no place at all (state-wide news the owner picks) is not held here."""
import re
import sys
from pathlib import Path

TAMIL = re.compile(r"[஀-௿]")


def _allnews():
    p = str(Path(__file__).resolve().parent.parent / "research_free")
    if p not in sys.path:
        sys.path.insert(0, p)
    import allnews
    return allnews


PREFIX = re.compile(r"(?:கீழ்|மேல்|கீழ|மேல|புது|பழைய|தென்|வட|மில்)\s*$")      # கீழ்பவானி (Lower Bhavani) is still Bhavani's; owner 14 Dec: சின்ன / பெரிய are NOT here - சின்னதாராபுரம் is not Dharapuram


def _whole(p, t):
    for m in re.finditer(re.escape(p), t):
        if m.start() == 0 or not TAMIL.match(t[m.start() - 1]) or PREFIX.search(t[max(0, m.start() - 6):m.start()]):
            return True
    return False


def own_place(t, A=None):
    """the text names one of OUR district's places as a whole word (or the district / city name itself)"""
    A = A or _allnews()
    t = str(t or "")
    if not t or not A.has_place(t):
        return False
    ps = list(A.places_in(t))
    if not ps:
        return True      # the district / city name itself
    return any(_whole(p, t) or p not in t for p in ps)      # a short form (ப.வேலூர்) is trusted


# owner 30 Dec (Karur RN-863 'எடப்பாடி பழனிசாமி' was read as the town Edappadi): a leader's name is no place
LEADERS = re.compile(r"எடப்பாடி\s*(?:கே\s*\.?\s*)?பழனி\s*(?:ச்)?சாமி[\u0B80-\u0BFF]*|எடப்பாடியார[\u0B80-\u0BFF]*|பழனி\s*(?:ச்)?சாமி[\u0B80-\u0BFF]*|திருச்சி\s*சிவா(?![\u0B80-\u0BFF])")


def no_leaders(t):
    return LEADERS.sub(" ", str(t or ""))


# owner 30 Dec (Salem RN-1149, a theft in a bus at ராஜபாளையம்): towns of far districts that no page's own list had. Only names no village of our
# districts shares; a town a page has as its own (ஆற்காடு on Ranipet 360) stays its own.
FAR_TOWNS = ("ராஜபாளையம்", "அருப்புக்கோட்டை", "ஸ்ரீவில்லிபுத்தூர்", "ஸ்ரீவைகுண்டம்", "சங்கரன்கோவில்", "கடையநல்லூர்", "அம்பாசமுத்திரம்", "குளச்சல்", "மார்த்தாண்டம்",
             "பரமக்குடி", "ராமேசுவரம்", "ராமேஸ்வரம்", "தேவகோட்டை", "உசிலம்பட்டி", "மன்னார்குடி", "பட்டுக்கோட்டை", "அறந்தாங்கி", "வேதாரண்யம்", "சீர்காழி", "செய்யாறு",
             "குடியாத்தம்", "காட்பாடி", "ஆற்காடு", "அரக்கோணம்", "ஜோலார்பேட்டை", "ஸ்ரீபெரும்புதூர்", "பொன்னேரி", "ஆவடி", "உளுந்தூர்பேட்டை", "திருக்கோவிலூர்",
             "ஒட்டன்சத்திரம்", "காரிமங்கலம்", "பாலக்கோடு", "பென்னாகரம்", "ஜெயங்கொண்டம்", "கோத்தகிரி")


def far_town(t, A):
    """the text names a FAR_TOWNS town (whole word start) that is not one of the page's own places"""
    t = str(t or "").replace("ா்", "ர்")
    return any(f in t and _whole(f, t) for w in FAR_TOWNS if not A.has_place(w) for f in A._forms(w))


# owner 30 Dec (Erode RN-1143 'கள்ளக்குறிச்சிக்கு அனுப்பப்பட்ட 93 ஆயிரம் பழைய சேலைகள்' of the paper's own Erode page): where goods or people were sent to is not
# the event place
SENT_TO = re.compile(r"([஀-௿]+க்கு[க்ச்த்ப்]*)\s+(?:அனுப்ப|அனுப்பி|கொண்டு|கடத்த|கடத்தி|ஏற்றுமதி)[஀-௿]*")


def event_head(head, url, ours, A=None):
    """the headline; on our own page of the paper without the place something was sent to"""
    A = A or _allnews()
    head = str(head or "")
    if (A.url_district(str(url or "")) or "").lower() not in ours:
        return head
    return SENT_TO.sub(lambda m: m.group(0) if A.has_place(m.group(1)) else " ", head)


def other_place(t, A=None):
    """the text names a town / district of ANOTHER district (state-wide words alone are not enough)"""
    A = A or _allnews()
    t = str(t or "")
    if not t:
        return False
    t = A._no_city_roads(t) if hasattr(A, "_no_city_roads") else t
    t = no_leaders(t)
    t = re.sub(r"(?:சென்னை|மதுரை)\s*(?:உயர்\s*நீதிமன்ற|ஐகோர்ட்|ஐகோர்டு)[஀-௿]*|\b(?:chennai|madurai)\s+high\s*court", " ", t, flags=re.I)      # the court's seat is not the event place
    if any(f in t for w in getattr(A, "OTHER_PLACES", ()) for f in A._forms(w)) or far_town(t, A):
        return True
    low = t.lower()
    return any(re.search(r"(?<![a-z])" + re.escape(w.lower()) + r"(?![a-z])", low)
               for w in getattr(A, "OTHER_EN", ()))


# owner 14 Dec (audit: Karur / Villupuram / Arani / Chennai / Mumbai / Bihar / Sabarimala / Pudukkottai / Puducherry / Sivaganga stories on wrong
# pages): the article's own words decide, not the paper's section or a road name ('கரூர் - கோவை சாலை' is a Karur road, 'மேட்டுப்பாளையம்' of Puducherry
# is not ours)
OUT_OF_STATE = ("மும்பை", "மகாராஷ்டிர", "மஹாராஷ்டிர", "பீஹார்", "பீகார்", "பாட்னா", "சபரிமலை", "கேரள", "திருவனந்தபுரம்", "கொச்சி", "எர்ணாகுளம்", "ஹைதராபாத்",
                "தெலங்கான", "ஆந்திர", "கர்நாடக", "பெங்களூரு", "டெல்லி", "உத்தரப்", "குஜராத்", "ராஜஸ்தான்", "கொல்கத்தா", "மேற்கு வங்க", "புதுச்சேரி", "காரைக்கால்")
STATE_SECTION = re.compile(r"/(?:news/)?(?:puducherry|pondicherry|kerala|karnataka|andhra-?pradesh|telangana|maharashtra)(?:-news)?/", re.I)
COMPLAINT_URL = re.compile(r"pukaarpetti\.dailythanthi\.com|dailythanthi\.com/(?:water|sewage|garbage|road|transportation|others|electricity|street-?light)/(?:news|repair)", re.I)
ROAD = re.compile(r"[஀-௿]+(?:\s*[-–]\s*[஀-௿]+)*(?:\s+(?:பிரிவு|பிரதான|மெயின்|சர்வீஸ்|புறவழி|இணைப்பு|ரிங்|பழைய|புதிய))?\s*(?:[஀-௿]*வழிச்சாலை|(?<![஀-௿])(?:நெடுஞ்சாலை|சாலை|ரோடு|பைபாஸ்))[஀-௿]*")
NEAR = re.compile(r"([஀-௿.]+)\s+(?:அருகே|அருகில்|அடுத்த)\s+([஀-௿.]{3,})")
DATELINE = re.compile(r"^\s*[஀-௿ .]{2,30}\s*:\s*")
# where a person comes from ("ராணிப்பேட்டை மாவட்டம், அரக்கோணம் பழனிப்பேட்டையைச் சேர்ந்தவர்") is not where the news happened
HOME = re.compile(r"(?:(?![஀-௿]*(?:ில்|அருகே|அருகில்)[\s,])[஀-௿.]+[,\s]+){0,4}[஀-௿]+(?:ைச்|ைத்|ை)\s*(?:சேர்|ச\u0bcb்)ந்த[஀-௿]*"
                  # owner 29 Dec: where somebody was driving to or came from is no event place either ('கோயம்புத்தூர் நோக்கி சென்ற லாரி', Coimbatore RN-1496)
                  r"|[஀-௿]+\s+நோக்கி|[஀-௿]+(?:லிருந்து|ில்\s+இருந்து|வில்\s+இருந்து)")
# 'மதுரை வாலிபர் கைது' of the Theni page: the city is where the man lives (Madurai 360 told the Theni seizure as Madurai's)
PERSON_OF = re.compile(r"[஀-௿]+\s+(?:வாலிபர்|இளைஞர்|பெண்|ஆண்|தம்பதி|வியாபாரி|முதியவர்|மூதாட்டி|மாணவர்|மாணவி|தொழிலாளி|டிரைவர்|ஓட்டுநர்|விவசாயி|நபர்|ரவுடி|பக்தர்)[஀-௿]*")


def bare_lead(text):
    """the first sentences without road names, people's homes and where somebody was driving to"""
    t = lead_of(text).replace("\u0bc7\u0bbe", "\u0bcb")      # one way to write ோ
    t = re.sub(r"[஀-௿]+\s+ரோட்ட[஀-௿]*", " ", ROAD.sub(" ", t))
    return HOME.sub(" ", t)


def dateline_elsewhere(url_district, title, text, ours, A=None):
    """'' or the place another district's event is reported from. Owner 29 Dec (Ranipet reel: 'திருத்தணி: ...' of the paper's Tiruvallur page, taken
    because the injured man comes from Arakkonam): the headline names no place of ours, the report opens with the name of a place that is not
    ours, and its first lines name ours only as somebody's home or not at all - then it is another district's event when the paper filed it
    there, or when that place is known to be elsewhere"""
    A = A or _allnews()
    m = DATELINE.search(str(text or ""))
    if not m or own_place(ROAD.sub(" ", str(title or "")), A):
        return ""
    place = m.group(0).strip(" :\n")
    if len(place.split()) > 3 or own_place(place, A) or own_place(bare_lead(str(text)[m.end():]), A):
        return ""
    if (url_district and url_district not in ours) or other_place(place, A) or outside_state(place):
        return place
    # a town we do not know, with only other districts' places around it ('உளுந்தூர்பேட்டை: ... சென்னை ...', Coimbatore RN-1496)
    return place if other_place(bare_lead(str(text)[m.end():]), A) else ""


def outside_state(t):
    return any(w in str(t or "") for w in OUT_OF_STATE)


def lead_of(text, n=3):
    """the first sentences of an article / script without the hand-off lines of TV sites"""
    body = re.sub(r"மேலும் செய்திகளுக்கு.*$", "", str(text or ""), flags=re.S).strip()
    return " ".join(re.split(r"(?<=[.!?])\s+|\n+", body)[:n])


def other_district_named(lead, A=None):
    """a sentence of the lead places the event in 'X மாவட்டம்' of another district and names no place of ours (a person's home district
    'X மாவட்டத்தைச் சேர்ந்த' is not the event place)"""
    A = A or _allnews()
    for sent in re.split(r"(?<=[.!?])\s+|\n+", str(lead or ""))[:1]:      # only the first (event) sentence: later ones tell where a person is from
        body = DATELINE.sub("", sent, count=1)
        if own_place(ROAD.sub(" ", body), A):
            continue
        for w in getattr(A, "OTHER_PLACES", ()):
            for f in A._forms(w):
                if re.search(re.escape(f) + r"\s*மாவட்ட(?:ம்|த்தில்)(?![஀-௿])", body):
                    return f
    return ""


def article_problem(url, title, text, ours, A=None):
    """'' or why this ARTICLE (not the paper's section) is not our district's news. Used by the collectors and by wrong_district."""
    A = A or _allnews()
    url, title = str(url or ""), str(title or "")
    lead = lead_of(text)
    d = (A.url_district(url) or "").lower() if url.startswith("http") else ""
    body = str(text or "")[:1500]
    if COMPLAINT_URL.search(url):      # a reader complaint carries no district: its body must name a place of ours
        if not own_place(ROAD.sub(" ", body), A):
            return "reader complaint (pukaarpetti) names no place of ours in its body"
    if STATE_SECTION.search(url):
        return "filed under another state's section (not this district's news)"
    try:      # owner 29 Dec: a town name two districts share (Narasingapuram, Puduchatram, Kolathur) - the first lines say whose it is
        import samename
        shared = samename.elsewhere(title, text)
        if shared:
            return f"not this district's news: {shared}"
    except Exception:
        pass
    named = other_district_named(lead, A)
    if named:
        return f"the article places the event in {named} district"
    away = "" if d in ours else dateline_elsewhere(d, title, text, ours, A)
    if away:
        return f"not this district's news (it happened at {away}; the headline names no place of ours)"
    if d and d not in ours:
        if not own_place(ROAD.sub(" ", title), A) and not own_place(bare_lead(text), A):
            return f"not this district's news (the source is filed under {d})"
    elif d in ours:
        dl = (DATELINE.search(lead) or [""])[0]
        if dl and outside_state(dl) and not own_place(dl, A):
            return f"not this district's news (dateline outside the state: {dl.strip(' :')})"
    return ""


_TO_FROM = re.compile(r"(?:க்கு|க்கான|க்குச்|க்குக்|க்குத்|க்குப்|லிருந்து|வின்|யின்|ரின்|தின்)$")
_THEN_FROM = re.compile(r"\s*(?:இருந்து|வழியாக|எல்லை)")


def wrong_district(row, ours):
    """'' or why this story is another district's news.

    The article's actual dateline/location outranks a newspaper section and a road name
    in the headline. A city road named after another town is not the event location.
    """
    try:
        A = _allnews()
        src = str(row.get("source") or "").strip()
        head, loc = event_head(row.get("headline_ta") or "", src, ours, A), str(row.get("location") or "")
        cap0 = next((l for l in str(row.get("caption") or "").split("\n") if l.strip()), "")
        d = (A.url_district(src) or "").lower() if src.startswith("http") else ""

        spec_loc = ""
        try:
            import json
            spec_loc = str((json.loads(row.get("slides_spec") or "{}") or {}).get("loc") or "")
        except Exception:
            pass

        # Only treat explicit event-location fields as authoritative when a headline
        # also names our district. The generic row.location can be a source/default
        # location (for example "Chennai") and is not enough by itself.
        cap_lines = [x.strip() for x in str(row.get("caption") or "").splitlines() if x.strip()]
        caption_loc = next((re.sub(r"^\W*(?:📍\s*)?(?:இடம்|location)\s*:\s*", "", x, flags=re.I)
                            for x in cap_lines if re.match(r"^\W*(?:📍\s*)?(?:இடம்|location)\s*:", x, re.I)), "")

        # The reel's own location (slides_spec.loc) and an explicit caption location
        # outrank a district label or a road name in the headline.
        for t in (spec_loc, caption_loc):
            if t and other_place(t, A) and not own_place(t, A):
                return f"not this district's news (its place is in another district: {t.strip()[:50]})"

        script = str(row.get("reel_script") or "")
        try:      # owner 30 Dec (Salem RN-1173): the town of ours in the headline is the one of a far district when the place line says so
            import samename
            far = samename.place_elsewhere(str(row.get("headline_ta") or ""), script + "\n" + str(row.get("caption") or ""), (spec_loc, caption_loc))
        except Exception:
            far = ""
        if far:
            return f"not this district's news: {far}"
        ap = article_problem(src, head, script, ours, A) if (src.startswith("http") and (script or STATE_SECTION.search(src))) else ""
        if ap:
            return ap
        if d and d not in ours and not own_place(ROAD.sub(" ", head), A) and not own_place(ROAD.sub(" ", loc), A):
            return f"not this district's news (the source is filed under {d})"
        if d and d not in ours and own_place(head, A) and not own_place(ROAD.sub(" ", head), A):
            return f"not this district's news (our place in the headline is only a road name; the source is filed under {d})"
        for t in (head, lead_of(script, 1)):      # 'அரவக்குறிச்சி அருகே மூலனூரில்': our town only says where it is near, the event is in the other district
            t = ROAD.sub(" ", t)
            for m in NEAR.finditer(t):
                if _TO_FROM.search(m.group(2)) or _THEN_FROM.match(t[m.end(2):]):
                    continue      # owner 30 Dec (Coimbatore RN-1647 'பொள்ளாச்சி அருகே கேரளாவுக்கு அதிக நீர் திறப்பு'): to / from there, it happened here
                if other_place(m.group(2), A) and not own_place(m.group(2), A):
                    return f"not this district's news (the event is at {m.group(2)[:30]}, in another district)"
        if not own_place(head, A):
            # our own section is not trusted for a story whose headline / place is outside the state or in another district
            for t in (head, loc, spec_loc, caption_loc):
                if t and (outside_state(t) or other_place(t, A)) and not own_place(t, A):
                    return f"not this district's news (its place is in another district / state: {t.strip()[:50]})"

        if d in ours or own_place(head, A) or own_place(loc, A):
            # If the headline itself does not name our district, the generic location
            # field remains a useful fallback; otherwise rely on explicit event fields.
            if d in ours and not own_place(head, A):
                for t in (loc, spec_loc, caption_loc):
                    if t and not own_place(t, A) and other_place(t, A):
                        return f"not this district's news (its place is in another district: {t.strip()[:50]})"
            return ""

        cap0 = re.sub(r"^\W*[\u0B80-\u0BFF]+\s*:\s*", "", cap0)
        for t in (cap0, loc, spec_loc):
            if not t:
                continue
            if own_place(t, A):
                return ""
            if other_place(t, A):
                return f"not this district's news (its place is in another district: {t.strip()[:50]})"
    except Exception as e:
        # Fail closed: a validation failure must not silently allow a potentially
        # wrong-district story through to Instagram.
        return f"held: district validation could not complete ({type(e).__name__})"
    return ""
