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
