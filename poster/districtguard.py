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


# owner 30 Dec (Salem 360 told what he said in Chennai, Madurai and Coimbatore as Salem news): in a text about the party the bare 'எடப்பாடி' is the man too,
# the town only with an ending or a word of a place ('எடப்பாடியில்', 'எடப்பாடி அருகே', 'எடப்பாடி நகராட்சி')
PARTY = re.compile(r"அ\.?தி\.?மு\.?க|பொது\s?ச்?\s?செயலாளர்|பொதுச்\s?செயலர்|வேலுமணி|எதிர்க்கட்சி\s?த்?\s?தலைவர்|இ\.?பி\.?எஸ்")
BARE_LEADER = re.compile(r"(?<![\u0B80-\u0BFF])எடப்பாடி(?:யின்|யிடம்|யுடன்|யை|க்கு|யும்|யே)?(?![\u0B80-\u0BFF])(?!\s*(?:அருகே|அருகில்|அடுத்த|பகுதி|தொகுதி|நகர|நகராட்சி|பஸ்|பேருந்து|அரசு|காவல்|போலீ|ஒன்றிய|வட்ட|தாலுகா|சாலை|"
                         r"சந்தை|உழவர்|ரோடு|[,:\-–]))")


# owner 31 Dec (Salem RN-1209 'பெருந்துறை வேட்பாளர் யார்? எடப்பாடி ஆலோசனை', Erode's news): a town does not hold talks, speak or accuse
LEADER_DOES = re.compile(r"(?<![\u0B80-\u0BFF])எடப்பாடி(?=\s+(?:தீவிர\s+|அவசர\s+|முக்கிய\s+)?(?:ஆலோசனை|பேச்சு|பேட்டி|அறிக்கை|கண்டனம்|கேள்வி|குற்றச்சாட்டு|விமர்சனம்|வலியுறுத்தல்|பிரசாரம்|பிரச்சாரம்|தாக்கு|சவால்|வாக்குறுதி|"
                         r"உறுதி|ஆவேசம்|காட்டம்|பதிலடி|தலைமையில்)(?![\u0B80-\u0BFF]))")


def no_leaders(t):
    t = LEADER_DOES.sub(" ", str(t or ""))
    out = LEADERS.sub(" ", t)
    return BARE_LEADER.sub(" ", out) if out != t or PARTY.search(t) else out


# owner 30 Dec (Salem RN-1149, a theft in a bus at ராஜபாளையம்): towns of far districts that no page's own list had. Only names no village of our
# districts shares; a town a page has as its own (ஆற்காடு on Ranipet 360) stays its own.
FAR_TOWNS = ("ராஜபாளையம்", "அருப்புக்கோட்டை", "ஸ்ரீவில்லிபுத்தூர்", "ஸ்ரீவைகுண்டம்", "சங்கரன்கோவில்", "கடையநல்லூர்", "அம்பாசமுத்திரம்", "குளச்சல்", "மார்த்தாண்டம்",
             "பரமக்குடி", "ராமேசுவரம்", "ராமேஸ்வரம்", "தேவகோட்டை", "உசிலம்பட்டி", "மன்னார்குடி", "பட்டுக்கோட்டை", "அறந்தாங்கி", "வேதாரண்யம்", "சீர்காழி", "செய்யாறு",
             "குடியாத்தம்", "காட்பாடி", "ஆற்காடு", "அரக்கோணம்", "ஜோலார்பேட்டை", "ஸ்ரீபெரும்புதூர்", "பொன்னேரி", "ஆவடி", "உளுந்தூர்பேட்டை", "திருக்கோவிலூர்",
             "ஒட்டன்சத்திரம்", "காரிமங்கலம்", "பாலக்கோடு", "பென்னாகரம்", "ஜெயங்கொண்டம்", "கோத்தகிரி")
# owner 30 Dec ("that district's news only on its own page"; Karur RN-843 told the auction of கபிலர்மலை, Namakkal district, from the paper's Karur page):
# towns of each page's district that the other pages did not know. Only names one district alone has (no நல்லூர், முத்தூர், வீரபாண்டி, கொளத்தூர்).
PAGE_TOWNS = {
    "namakkal": ("கபிலர்மலை", "கபிலக்குறிச்சி", "ப.வேலூர்", "பரமத்தி வேலூர்", "பரமத்திவேலூர்", "பாண்டமங்கலம்", "ஜேடர்பாளையம்", "வேலகவுண்டம்பட்டி", "சீராப்பள்ளி", "பேளுக்குறிச்சி",
                 "முள்ளுக்குறிச்சி", "மெட்டாலா", "சிங்களாந்தபுரம்", "பிள்ளாநல்லூர்", "முத்துக்காளிப்பட்டி", "எலச்சிபாளையம்", "மல்லசமுத்திரம்", "வெண்ணந்தூர்", "நாமகிரிப்பேட்டை"),
    "salem": ("அயோத்தியாப்பட்டணம்", "அஸ்தம்பட்டி", "கன்னங்குறிச்சி", "காடையாம்பட்டி", "கொங்கணாபுரம்", "கொண்டலாம்பட்டி", "சீலநாயக்கன்பட்டி", "தாதகாப்பட்டி", "தீவட்டிப்பட்டி", "நங்கவள்ளி",
              "பெத்தநாயக்கன்பாளையம்", "மகுடஞ்சாவடி", "வீரகனூர்", "ஜலகண்டாபுரம்", "கிச்சிப்பாளையம்", "அன்னதானப்பட்டி"),
    "erode": ("அறச்சலூர்", "ஆப்பக்கூடல்", "ஊஞ்சலூர்", "கவுந்தப்பாடி", "காஞ்சிக்கோவில்", "கொடிவேரி", "சித்தோடு", "நம்பியூர்", "புஞ்சைபுளியம்பட்டி", "கருங்கல்பாளையம்", "வீரப்பன்சத்திரம்"),
    "karur": ("சின்னதாராபுரம்", "தாந்தோன்றிமலை", "பசுபதிபாளையம்", "உப்பிடமங்கலம்", "மண்மங்கலம்", "மாயனூர்", "தோகைமலை"),
    "trichy": ("உப்பிலியபுரம்", "அந்தநல்லூர்", "அரியமங்கலம்", "அல்லித்துறை", "இனாம்குளத்தூர்", "திருவானைக்காவல்", "சோமரசம்பேட்டை", "புள்ளம்பாடி", "தாத்தையங்கார்பேட்டை", "பெட்டவாய்த்தலை", "துவரங்குறிச்சி"),
    "tirupur": ("அனுப்பர்பாளையம்", "உடுமலைப்பேட்டை", "குடிமங்கலம்", "குண்டடம்", "திருமூர்த்திமலை", "நெருப்பெரிச்சல்", "பெருமாநல்லூர்", "பொங்கலூர்", "மூலனூர்", "வெள்ளகோவில்", "வெள்ளக்கோவில்"),
    "coimbatore": ("தொண்டாமுத்தூர்", "துடியலூர்", "சிங்காநல்லூர்", "குனியமுத்தூர்", "போத்தனூர்", "பீளமேடு", "சரவணம்பட்டி", "பெரியநாயக்கன்பாளையம்", "மருதமலை", "ஆலாந்துறை", "சோமனூர்", "நெகமம்",
                   "ஆழியாறு", "டாப்சிலிப்", "ஒண்டிப்புதூர்", "உக்கடம்", "கருமத்தம்பட்டி", "சிறுமுகை"),
    "madurai": ("திருப்பரங்குன்றம்", "அலங்காநல்லூர்", "சோழவந்தான்", "அவனியாபுரம்", "பாலமேடு", "செக்கானூரணி", "டி.கல்லுப்பட்டி"),
    "ranipet": ("ராணிப்பேட்டை", "சோளிங்கர்", "வாலாஜாபேட்டை", "காவேரிப்பாக்கம்", "பனப்பாக்கம்", "தக்கோலம்"),
    "kallakurichi": ("சின்னசேலம்", "தியாகதுருகம்", "ரிஷிவந்தியம்", "கச்சிராயபாளையம்", "திருநாவலூர்", "மணலூர்பேட்டை"),
    "": ("திருவெண்ணெய்நல்லூர்", "அரகண்டநல்லூர்"),      # Viluppuram district, next to Kallakurichi
}
TRAIN = re.compile(r"ரயில்|ரெயில்")      # 'சம்பல்பூர் - போத்தனூர் சிறப்பு ரயில்' stops in our district too: the end of a train's way is no event place


def page_towns(me=None):
    """(the towns of PAGE_TOWNS of this page's own district, those of all the others)"""
    if me is None:
        try:
            import samename
            me = samename.own()
        except Exception:
            me = ""
    mine = PAGE_TOWNS.get(me, ()) if me else ()
    return mine, tuple(w for ws in PAGE_TOWNS.values() for w in ws if w not in mine)


def far_town(t, A):
    """the text names a FAR_TOWNS town (whole word start) that is not one of the page's own places"""
    t = str(t or "").replace("ா்", "ர்").replace("ுா", "ூ")
    return any(f in t and _whole(f, t) for w in FAR_TOWNS + (() if TRAIN.search(t) else page_towns()[1]) if not A.has_place(w) for f in A._forms(w))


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


# owner 2 Jan 2027 (Karur RN-910): 'நத்தம்' is a town of Dindigul, but many villages of every district END in it (ஈசநத்தம், அலங்காநத்தம், குரால்நத்தம், புத்தாநத்தம், கீரநத்தம்)
_NATHAM = re.compile(r"(?<=[஀-௿])நத்த[஀-௿]*")


def other_place(t, A=None):
    """the text names a town / district of ANOTHER district (state-wide words alone are not enough)"""
    A = A or _allnews()
    t = str(t or "")
    if not t:
        return False
    t = A._no_city_roads(t) if hasattr(A, "_no_city_roads") else t
    t = no_leaders(t)
    t = re.sub(r"(?:சென்னை|மதுரை)\s*(?:உயர்\s*நீதிமன்ற|ஐகோர்ட்|ஐகோர்டு)[஀-௿]*|\b(?:chennai|madurai)\s+high\s*court", " ", t, flags=re.I)      # the court's seat is not the event place
    t = _NATHAM.sub(" ", t)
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
# owner 31 Dec (Madurai 360 told a theft at Sembatti, Dindigul): Dinakaran writes the day into the dateline ('நிலக்கோட்டை, டிச. 31: ...'), so it was not seen as one
DATED = re.compile(r"^\s*([஀-௿ .]{2,30}?)\s*,\s*(?:ஜன|பிப்|மார்ச்|ஏப்|மே|ஜூன்|ஜூலை|ஆக|செப்|அக்|நவ|டிச)[஀-௿]*\s*\.?\s*\d{1,2}\s*[:;–-]\s*")
# where a person comes from ("ராணிப்பேட்டை மாவட்டம், அரக்கோணம் பழனிப்பேட்டையைச் சேர்ந்தவர்") is not where the news happened
HOME = re.compile(r"(?:(?![஀-௿]*(?:ில்|அருகே|அருகில்)[\s,])[஀-௿.]+[,\s]+){0,4}[஀-௿]+(?:ைச்|ைத்|ை)\s*(?:சேர்|ச\u0bcb்)ந்த[஀-௿]*"
                  # owner 29 Dec: where somebody was driving to or came from is no event place either ('கோயம்புத்தூர் நோக்கி சென்ற லாரி', Coimbatore RN-1496)
                  r"|[஀-௿]+\s+நோக்கி|[஀-௿]+(?:லிருந்து|ில்\s+இருந்து|வில்\s+இருந்து)")
# 'மதுரை வாலிபர் கைது' of the Theni page: the city is where the man lives (Madurai 360 told the Theni seizure as Madurai's)
PERSON_OF = re.compile(r"[஀-௿]+\s+(?:வாலிபர்|இளைஞர்|பெண்|ஆண்|தம்பதி|வியாபாரி|முதியவர்|மூதாட்டி|மாணவர்|மாணவி|தொழிலாளி|டிரைவர்|ஓட்டுநர்|விவசாயி|நபர்|ரவுடி|பக்தர்)[஀-௿]*")


def undated(text):
    """'நிலக்கோட்டை, டிச. 31: ...' -> 'நிலக்கோட்டை: ...'"""
    return DATED.sub(r"\1: ", str(text or ""), count=1)


# owner 31 Dec (Salem RN of 30 Dec, a chain snatched at Rajapalayam: 'ராஜபாளையத்தில் பஸ்சில் நகை பறித்த சேலம் பெண் கைது'): the home of a thief does not make it our news
CULPRIT = re.compile(r"கைது|பறிமுதல்|சிக்கி|பிடிபட்ட|திருட்டு|திருடி|பறித்த|பறிப்பு|கொள்ளை|மோசடி|கடத்த|கடத்தி|சிறையில்")


def event_title(title):
    """the headline without road names and, in the news of an arrest or a theft, without the place somebody comes from"""
    t = ROAD.sub(" ", str(title or ""))
    return PERSON_OF.sub(" ", HOME.sub(" ", t)) if CULPRIT.search(t) else t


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
    A, text = A or _allnews(), undated(text)
    m = DATELINE.search(text)
    if not m or own_place(event_title(title), A):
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
    body = undated(re.sub(r"மேலும் செய்திகளுக்கு.*$", "", str(text or ""), flags=re.S).strip())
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


# owner 30 Dec (Trichy RN-719, the crowd at Tirupati "as at Srirangam in Trichy"): a place something is compared with is not the event place
LIKE = re.compile(r"(?:[\u0B80-\u0BFF.]+\s+)?[\u0B80-\u0BFF.]+ை(?:ப்)?\s*போ(?:ல்|ல|ன்ற|ன்று)[\u0B80-\u0BFF]*")
PAGE_LINES = re.compile(r"#\S+|https?://\S+|மேலும் செய்திகளுக்கு[^\n]*|[^\n]*(?:360|த்ரீ சிக்ஸ்டி)[^\n]*")
POWER = re.compile(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்த|power\s*(?:cut|shut)", re.I)


# owner 2 Jan 2027 (Salem RN-1220, a Tirupur notice: 'நாளைய மின்தடை: வீரபாண்டி, சி.ஜி.புதூர்'): villages and areas that several districts have. Alone they
# do not prove that a power cut is ours
SHARED = frozenset("வீரபாண்டி நல்லூர் முத்தூர் கொளத்தூர் அம்மாபேட்டை சிப்காட் சுப்பிரமணியபுரம் ஆண்டிபாளையம் புதூர் காட்டூர் கருப்பூர் தேவூர் நாராயணபுரம் ராமநாதபுரம்".split()) | {"ஐந்து ரோடு"}
CITY = {"tiruppur": "திருப்பூர்", "tirupur": "திருப்பூர்", "coimbatore": "கோவை|கோயம்புத்தூர்|கோயமுத்தூர்", "kovai": "கோவை|கோயம்புத்தூர்|கோயமுத்தூர்", "erode": "ஈரோடு", "salem": "சேலம்",
        "namakkal": "நாமக்கல்", "karur": "கரூர்", "trichy": "திருச்சி", "tiruchy": "திருச்சி", "tiruchi": "திருச்சி", "tiruchirappalli": "திருச்சி", "trichirappalli": "திருச்சி",
        "dindigul": "திண்டுக்கல்", "madurai": "மதுரை", "dharmapuri": "தருமபுரி|தர்மபுரி", "krishnagiri": "கிருஷ்ணகிரி", "perambalur": "பெரம்பலூர்", "ariyalur": "அரியலூர்",
        "thanjavur": "தஞ்சாவூர்|தஞ்சை", "pudukkottai": "புதுக்கோட்டை", "nilgiris": "நீலகிரி|ஊட்டி|உதகை", "theni": "தேனி", "kallakurichi": "கள்ளக்குறிச்சி", "vellore": "வேலூர்",
        "ranipet": "ராணிப்பேட்டை", "villupuram": "விழுப்புரம்", "cuddalore": "கடலூர்", "sivaganga": "சிவகங்கை", "virudhunagar": "விருதுநகர்"}


def _city_told(slug, t):
    """the text names the city / district of this slug, in any case form"""
    return any(re.search(r"(?<![\u0B80-\u0BFF])" + re.escape(c[:-2] if c.endswith("ம்") else c.rstrip("்ு")), t) for c in CITY.get(slug, "").split("|") if c)


def cut_elsewhere(url, head, text, ours, A=None):
    """'' or why this power cut is another district's: the paper files it under another district and names that city, never ours, and the only place
    of ours in it is a name that several districts have. A notice with one sure place of ours (உடுமலை in a Coimbatore list) stays ours"""
    A = A or _allnews()
    d = (A.url_district(str(url or "")) or "").lower()
    if not d or d in ours or d not in CITY:
        return ""
    head, text = (str(x or "").replace("ா்", "ர்") for x in (head, text))
    top = head + "\n" + text[:600]
    if not _city_told(d, top) or any(_city_told(o, top) for o in ours):
        return ""
    if [p for p in A.places_in(head + "\n" + text[:3000]) if p not in SHARED]:
        return ""
    return f"not this district's news (a power cut filed under {d}; no sure place of ours in it)"


def no_place_of_ours(url, texts, ours, A=None):
    """True when the texts of a news name no place of our district and the paper does not file it on our page either ('stars who married in 2026' on
    Erode 360). The page's own name, hashtags and places of a comparison do not count"""
    A = A or _allnews()
    url = str(url or "")
    if not url.startswith("http") or (A.url_district(url) or "").lower() in ours:
        return False
    texts = [LIKE.sub(" ", no_leaders(PAGE_LINES.sub(" ", str(t or "")))) for t in texts]
    try:      # owner 30 Dec: Coonoor's கொல்லிமலை, Kerala's சிவகிரி, the Chennai seat கொளத்தூர்
        import samename
        texts = samename.without_doubles(texts)
    except Exception:
        pass
    return not any(A.has_place(t) or any(f in t for w in page_towns()[0] for f in A._forms(w)) for t in texts)


def bare_page_place(loc):
    """'Erode district', 'Trichy city, Trichy': the page's own name filled in when the news gave no place"""
    return not re.search(r"[\u0B80-\u0BFF]", str(loc or "")) and len(set(re.sub(r"district|region|city|town|tamil ?nadu|\b(?:and|state|across|various|all|parts|of|the)\b|[^a-z ]", " ", str(loc or "").lower()).split())) <= 1


# owner 30 Dec (Coimbatore RN-1686: a film union leader's wage deal in Chennai with one question about "the Coimbatore case"; Erode RN-1138: the film weddings of the year): the
# cinema pages of the papers name our towns in passing. Their news is ours only when it tells that something happens IN a place of ours (கோவையில், in Coimbatore)
CINEMA_URL = re.compile(r"//cinema\.(?!vikatan\.com/arts/)|/(?:tamil-)?cinema/|/kollywood/|/entertainment/", re.I)
_IN_PLACE = re.compile(r"(?<![\u0b80-\u0bff])[\u0b80-\u0bff]{2,}\u0bbf\u0bb2\u0bcd(?![\u0b80-\u0bff])|\b(?:in|at|near)\s+[A-Z][a-z]{3,}")


def happens_here(text, A):
    """one of the 'in <place>' words of the text is a place of ours"""
    return any(own_place(m.group(0), A) for m in _IN_PLACE.finditer(str(text or "")))


def article_problem(url, title, text, ours, A=None, script=False):
    """'' or why this ARTICLE (not the paper's section) is not our district's news. Used by the collectors and by wrong_district (script=True: the
    text is our own short script, which wrong_district reads together with the place lines)."""
    A = A or _allnews()
    url, title, text = str(url or ""), str(title or ""), undated(text)
    lead = lead_of(text)
    d = (A.url_district(url) or "").lower() if url.startswith("http") else ""
    body = str(text or "")[:1500]
    if COMPLAINT_URL.search(url):      # a reader complaint carries no district: its body must name a place of ours
        if not own_place(ROAD.sub(" ", body), A):
            return "reader complaint (pukaarpetti) names no place of ours in its body"
    if STATE_SECTION.search(url):
        return "filed under another state's section (not this district's news)"
    if not script and len(body) >= 200 and CINEMA_URL.search(url) and not happens_here(f"{title} {body}", A):
        return "cinema news that does not happen in our district"
    if not script and len(body) >= 200 and not POWER.search(title) and no_place_of_ours(url, (title, body), ours, A):
        return "not this district's news (the article names no place of ours)"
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
        if not own_place(event_title(title), A) and not own_place(bare_lead(text), A):
            return f"not this district's news (the source is filed under {d})"
    elif d in ours:
        dl = (DATELINE.search(lead) or [""])[0]
        if dl and outside_state(dl) and not own_place(dl, A):
            return f"not this district's news (dateline outside the state: {dl.strip(' :')})"
        if (far_town(title, A) or far_town(dl, A)) and not own_place(event_title(title), A) and not own_place(bare_lead(DATELINE.sub("", str(text or ""), count=1)), A):
            return f"not this district's news (on our page of the paper, but it happened at {(dl or title).strip(' :')[:40]})"
    return ""


_TO_FROM = re.compile(r"(?:க்கு|க்கான|க்குச்|க்குக்|க்குத்|க்குப்|லிருந்து|வின்|யின்|ரின்|தின்)$")
_THEN_FROM = re.compile(r"\s*(?:இருந்து|வழியாக|எல்லை)")


# owner 2 Jan 2027 (Coimbatore RN-1750 'காலையில் நாக்கில் வெள்ளைப் படலமா? ...', the column "tidbits" of a district page): a health, beauty or kitchen tip is no news of the
# district, whatever page the paper files it on
TIP_URL = re.compile(r"/(?:tidbits|tit-bits|health-tips?|beauty-tips?|home-remed\w*|recipe)[-/]", re.I)
TIP = re.compile(r"டிட்\s*பிட்ஸ்|வீட்டு\s*வைத்தியம்|பாட்டி\s*வைத்தியம்|மருத்துவ\s*குறிப்பு|அழகு\s*குறிப்பு|சமையல்\s*குறிப்பு|அலட்சியப்\s*படுத்தாதீர்|காரணங்கள்\s*மற்றும்\s*தீர்வு|"
                 r"(?:சாப்பிட்டால்|குடித்தால்|சாப்பிடுவதால்|குடிப்பதால்)[^:]{0,40}(?:நன்மை|என்ன\s*ஆகும்|ஆபத்து)")


def health_tip(url, title, A=None):
    """a tip without a place of ours in its headline"""
    return bool((TIP_URL.search(str(url or "")) or TIP.search(str(title or ""))) and not own_place(title, A))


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
        if health_tip(src, row.get("headline_ta"), A):
            return "not this district's news (a health or household tip)"
        if POWER.search(str(row.get("headline_ta") or "") + " " + str(row.get("headline_en") or "")):      # owner 2 Jan 2027 (Salem RN-1220)
            cut = cut_elsewhere(src, row.get("headline_ta"), script, ours, A)
            if cut:
                return cut
        try:      # owner 30 Dec (Salem RN-1173): the town of ours in the headline is the one of a far district when the place line says so
            import samename
            far = samename.place_elsewhere(str(row.get("headline_ta") or ""), script + "\n" + str(row.get("caption") or ""), (spec_loc, caption_loc, loc))
        except Exception:
            far = ""
        if far:
            return f"not this district's news: {far}"
        ap = article_problem(src, head, script, ours, A, script=True) if (src.startswith("http") and (script or STATE_SECTION.search(src))) else ""
        if ap:
            return ap
        if script and not POWER.search(head + " " + str(row.get("headline_en") or "")) and no_place_of_ours(
                src, (row.get("headline_ta"), spec_loc, caption_loc, "" if bare_page_place(loc) else loc, script), ours, A):
            return "not this district's news (the news names no place of ours)"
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
