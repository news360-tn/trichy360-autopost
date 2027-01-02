"""owner 29 Dec: a review of a book, a novel, a film or a short story is not news. A novel's review (தினமணி, நூல் அரங்கம்) was written as a real
event and its two characters became real people of the district. why() is asked before anything is written: with the headline and the address when the
news is listed, and with the text when the article is open. A real local event around a book (a book fair, a release function, a prize) stays news."""
import re
from urllib.parse import unquote

URL = re.compile(r"/nool-?a?ra(?:ngam|gam)|/(?:book|movie|film|cinema|novel|web-?series)-?reviews?(?:/|-|$)|-(?:book|movie|film|novel|web-?series)-review(?:/|-|$|\d)|/(?:short-?stor(?:y|ies)|"
                 r"siru-?kathai(?:gal)?|thodar-?kathai|kavithai(?:gal)?|poems?)/|vimarsanam", re.I)
TITLE = re.compile(r"(?:நூல்|புத்தக(?:ம்)?)\s*(?:அரங்கம்|அறிமுகம்|விமர்சனம்|மதிப்புரை|நயம்)|(?:திரை(?:ப்பட)?|சினிமா|பட|படத்தின்|நாவல்|வெப்\s*சீரிஸ்|சீரிஸ்)\s*விமர்சனம்|"
                   r"(?:நாவல்|நூல்|புத்தக)\s*வாசிப்பு\s*அனுபவம்|^\s*(?:சிறுகதை|தொடர்கதை|குறுநாவல்)\s*[:\-–|]|[\-–—:|(]\s*(?:நாவல்|குறுநாவல்|சிறுகதை|சிறுகதைகள்|கவிதைகள்|நூல்)\s*\)?\s*$|"
                   r"\b(?:book|movie|film|novel)\s+review\b", re.I)
EVENT = re.compile(r"வெளியீ|வெளியிட|விழா|கண்காட்சி|திருவிழா|போட்டி|கூட்டம்|கருத்தரங்க|விருது|பரிசு|ஊழல்|முறைகேடு|கைது|வழக்கு|மனு|மோசடி|பறிமுதல்|திறப்பு|நன்கொடை|book\s*(?:fair|release|launch)", re.I)
# the line at the top of a review: 'காள-நாவல்; <author>; பக். 270; ரூ. 320; <publisher>'
_PAGES = re.compile(r"பக்\s*\.\s*:?\s*\d{2,4}|பக்கங்கள்\s*[:\-–]\s*\d{2,4}|(?<!\d)\d{2,4}\s*பக்கங்கள்")
_PRICE = re.compile(r"(?:விலை\s*[:\-–]?\s*)?(?:ரூ\s*\.?|₹)\s*\d{2,4}(?!\s*(?:லட்ச|கோடி|ஆயிர))")
_BOOK = re.compile(r"நாவல(?:ில்|ாசிரிய|ாக|்(?!\s*(?:மர|பழ|கன்ற|விதை)))|நூலாசிரிய|இந்நூல்|இந்த\s*நூல்|கதாபாத்திர|கதைக்கள|சிறுகதை|கதாநாயக")
REASON = "feature / review of a book, a film or a story - not news"
# owner 29 Dec (Erode RN-1138, '2026-ல் திருமணம் செய்துகொண்ட பிரபலங்கள்!'): a photo story or a list of film / sports stars is no district news - unless its
# headline names a place of the district
LIST_URL = re.compile(r"/amp-?stories/|/photo-?stor(?:y|ies)/", re.I)
LIST = re.compile(r"20\d\d\D{0,45}பிரபலங்கள்|(?:VIP|விஐபி|நட்சத்திர)\s*ஜோடி|(?:rewind|ரீவைண்ட்|flashback)\s*20\d\d|புகைப்பட(?:த்)?\s*தொகுப்பு|photo\s*gallery|"
                  r"(?:டாப்|top)\s*-?\s*\d+\s*(?:நடிக|படங்கள்|திரைப்பட|பாடல்|வீரர்|ஹீரோ)|பாக்ஸ்\s*ஆபிஸ்|ஓடிடி\s*(?:ரிலீஸ்|வெளியீடு)", re.I)
LIST_REASON = "feature / list or photo story of film and sports stars - not this district's news"

# owner 30 Dec (Trichy RN-754, Karur RN-836): Dinamalar's readers' question-and-answer column 'அந்துமணி பதில்கள்' was written as news, because a reader
# from the district asked a question ('பா.முகில், திருச்சி:'). Known by its address, its title, or two or more 'name, town:' lines in the text
COLUMN_URL = re.compile(r"/the-answers?-of-the-hour(?:/|$)|an(?:t|th|dh)umani|dinamalar\.com/news/(?:tamil-nadu-news|premium-news)/[^/]*-answers/\d", re.I)
COLUMN = re.compile(r"அந்துமணி|வாசகர்(?:கள்)?\s*கேள்வி")
_READER = re.compile(r"^[ \t]*[^\n:,]{2,40},[ \t]*[^\n:,\d]{2,30}:[ \t]*$", re.M)
COLUMN_REASON = "feature / readers' question and answer column - not news"
SERIAL = re.compile(r"\|\s*[^|]{3,60}\s[-–—]\s*\d{1,3}\s*$|(?:தொடர்|பாகம்|அத்தியாயம்)\s*[-–—:]?\s*\d{1,3}\s*$")
SERIAL_REASON = "feature / part of a serial column - not news"

# owner 2 Jan 2027 (Coimbatore RN-1752, 'damp walls and black fungus: an engineer's advice'; before it RN-86 seven signs of a stroke, RN-91 a recipe, RN-389 tips for old age, RN-967 wall
# plaster, RN-1750 a white tongue): an article that only gives advice has no event, no day and no office behind it - it is no news. What an office, a camp, a
# scheme, a job or a warning tells the people is a service and stays
ADVICE = re.compile(r"(?:தயாரிப்பது|செய்வது|சமைப்பது|தயாரிக்கும்\s*முறை|செய்முறை)\s*(?:எப்படி|விளக்கம்|[?!.]|$)|ரெசிபி|சமையல்\s*குறிப்பு|கவனிக்க\s*வேண்டிய\s*(?:\d+\s*)?(?:அறிகுறி|விஷய)|(?:\d+|முக்கிய)\s*அறிகுறிகள்|அலட்சியப்படுத்தா|அலட்சியம்\s*வேண்டாம்|"
                    r"காரணங்கள்\s*(?:மற்றும்|,|&)\s*(?:தீர்வு|சிகிச்சை|தடுக்கும்)|(?:வீட்டு|பாட்டி|கை)\s*வைத்தியம்|முகப்பொலிவு|உடல்\s*எடை(?:யை)?\s*(?:குறை|கூட)|இளமை\s*திரும்ப|(?:சாப்பிட்டால்|குடித்தால்|சாப்பிடுவதால்|குடிப்பதால்)\S*\s*(?:என்ன|கிடைக்கும்|நன்மை|ஏற்படும்)|"
                    r"(?:தொல்லையா|பிரச்[னச]ை?னை?யா|கவலையா|அவதியா|சிரமமா|வேண்டுமா|படலமா|வலியா)\s*\?.{0,80}(?:தீர்வு|இதோ|டிப்ஸ்|வழிகள்|ஆலோசனை|காரணங்கள்|இப்படி|இதை\s*செய்)|(?<![஀-௿])டிப்ஸ்(?![஀-௿])|எளிய\s*(?:வழிகள்|குறிப்புகள்|வழிமுறைகள்)|"
                    r"(?:தவிர்க்க|பராமரிக்க|பாதுகாக்க|சேமிக்க|குறைக்க)\s*(?:எளிய\s*|சில\s*|\d+\s*)(?:வழிகள்|யோசனைகள்|ஆலோசனைகள்)|ஓய்வுக்கால\s*ஆலோசனை|கட்டுவோர்\s*கவனத்திற்கு|"
                    r"எப்படி\s*\?\s*[:\-–]?\s*(?:\S+\s+){0,3}(?:விளக்கம்|ஆலோசனை|அட்வைஸ்)|(?:பொறியாளர்|இன்ஜினியர்|டாக்டர்|மருத்துவர்|நிபுணர்|வல்லுநர்)(?:கள்)?\s+(?:ஆலோசனை|அட்வைஸ்)(?![஀-௿])(?!\s*கூட்ட)")      # the last line: Coimbatore RN-1757 (2 Jan)
SERVICE = re.compile(r"அரசு|துறை|கலெக்டர்|ஆட்சியர்|போலீ|காவல்|நகராட்சி|மாநகராட்சி|ஊராட்சி|பேரூராட்சி|அமைச்சர்|அதிகாரி|விண்ணப்ப|மானிய|திட்டம்|திட்டத்த|முகாம்|வேலைவாய்ப்பு|வேலை\s*வாய்ப்பு|தேர்வு|பதிவு|சேர்க்கை|உதவித்தொகை|மின்\s*(?:தடை|வாரிய|கட்டண)|"
                     r"பஸ்|பேருந்து|ரயில்|எச்சரிக்கை|ஆதார்|ரேஷன்|பட்டா|வாக்காளர்|காப்பீடு|கண்காட்சி|நாளை|இன்று|தேதி|பயிர்|விவசாயி|விவசாய|கைது|மோசடி|புகார்|உயிரிழ|பலி|விபத்து|டாஸ்மாக்|கோ[யவ]ில்|விழா")
ADVICE_REASON = "feature / advice or how-to article - not news"
# the text of an article that only gives advice: most sentences say what one can, must or should do, and no sentence tells of a day, an office or something that happened
_GENERAL = re.compile(r"(?:லாம்|வேண்டும்|கூடாது|அவசியம்|நல்லது|சிறந்தது|ஏற்படும்|இருக்கும்|முடியும்|உதவும்|தரும்|குறையும்|அதிகரிக்கும்|செய்யவும்|தவிர்க்கவும்|ஏற்படுகிறது|உள்ளது|ஆகும்)(?:\s+என\S*\s*.{0,90})?\s*[.!?]*$")
_HAPPENED = re.compile(r"நேற்று|இன்று|நாளை|தேதி|கிழமை|கலெக்டர்|ஆட்சியர்|அமைச்சர்|போலீ|அதிகாரி|நகராட்சி|அலுவலர்|அலுவலக|நடந்தது|நடைபெற|நடந்த|கைது|தெரிவித்த(?:ார்|னர்|ுள்ள)|வழங்கின|அறிவித்த|அறிவிப்ப|முகாம்|விண்ணப்ப|கூட்டம்|உயிரிழ|கோரிக்கை|புகார்|"
                       r"ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்|அரசு|துறை|மானிய|திட்டத்த|பல்கலை|ஆணைய|ஒப்புதல்|நியமன|ஊழியர்|வலியுறுத்த|திறப்ப|கோடி")


def advice(title, text=""):
    """the article only gives advice (health, house, kitchen, money); a service notice never counts"""
    t, x = str(title or ""), str(text or "")
    if SERVICE.search(t):
        return False
    if ADVICE.search(t):
        return True
    s = [y for y in re.split(r"(?<=[^.\s][^.\s][.!?])\s+|\n", x[:3500]) if len(y.strip()) > 25]
    return len(s) >= 6 and sum(bool(_GENERAL.search(y.strip())) for y in s) >= 0.5 * len(s) and sum(bool(_HAPPENED.search(y)) for y in s) <= 0.1 * len(s)


def _ours(title):
    try:
        import allnews
        return bool(allnews.has_place(title))
    except Exception:
        return False


def _rule(title):
    """owner 2 Jan 2027: a subject Instagram hides in India or a law forbids (religion against religion, terrorism, an exit poll, a judge accused ...): not written at all"""
    try:
        import sys
        from pathlib import Path
        p = str(Path(__file__).resolve().parent.parent / "poster")
        if p not in sys.path:
            sys.path.append(p)
        import rulegate
        return rulegate.title(title)
    except Exception:
        return ""


def why(title, url="", text=""):
    """'' = news; else why it is not written"""
    t, u, x = str(title or ""), unquote(str(url or "")), str(text or "")
    if _rule(t):
        return _rule(t)
    if URL.search(u):
        return REASON
    if COLUMN_URL.search(u) or COLUMN.search(t) or len(_READER.findall(x)) >= 2:
        return COLUMN_REASON
    if SERIAL.search(t) and not _ours(t.split("|")[0]):
        return SERIAL_REASON
    if advice(t, x):
        return ADVICE_REASON
    if (LIST_URL.search(u) or LIST.search(t)) and not _ours(t):
        return LIST_REASON
    if EVENT.search(t):
        return ""
    if TITLE.search(t):
        return REASON
    head = x[:400]
    if _PAGES.search(head) and _PRICE.search(head) and _BOOK.search(x) and not EVENT.search(head):
        return REASON
    return ""
