"""Known issues that must NEVER repeat (owner 29 Oct: "once an issue is found, the automatic creating and posting must not repeat it").

Every issue found in a posted reel gets ONE entry here: the pattern that catches it, the story it came from, a real bad example and a good
one. The SAME list is checked
  - when a story is written (research_free/validate.py -> the writer rewrites it), and
  - right before posting (poster/post.py skip_reason -> a story written before the fix is not posted).
tests/test_regressions.py runs every entry against its own examples, so an entry that stops catching its issue fails the tests.
To add an issue: add an entry with its bad and good example; nothing else needs changing."""
import json, re, sys

DANGLING = re.compile(r"(க்|ச்|த்|ப்)$")
FOREIGN = re.compile(r"[ঀ-૿ఀ-෿　-鿿가-힯Ѐ-ӿ؀-ۿ]")
META = ["கட்டுரை", "தகவல் இல்லை", "விவரம் இல்லை", "தெரியவந்ததும் பகிரப்படும்", "தொடர்புடையது அல்ல", "செய்தியில் இல்லை",
        "குறிப்பிடப்படவில்லை", "the article", "this article", "not mentioned in", "no information"]
# owner 31 Oct (Namakkal RN-241 "மேலும் விவரங்கள் இன்னும் தெரியவரவில்லை", card "செய்தியில் உள்ள விவரங்கள் இவ்வளவுதான்"): a line saying the details
# are unknown / that is all is a note about the article, never news - in any form (plural, மேலும் / இன்னும்), in the script, cards or caption.
# A fact like "தீ விபத்துக்கான காரணம் தெரியவில்லை" (the police do not know the cause yet) is news and stays.
NO_DETAILS = re.compile(r"(?:விவரம்|விவரங்கள்|விவரங்களும்|தகவல்|தகவல்கள்)\S*\s+(?:(?:மேலும்|இன்னும்)\s+)*"
                        r"(?:தெரியவரவில்லை|தெரியவில்லை|வெளியாகவில்லை|வெளியிடப்படவில்லை|கிடைக்கவில்லை|தெரியவரும்)|இவ்வளவுதான்|இவ்வளவே")


def texts(story):
    """the words a viewer sees or hears, from a writer draft (tamil_headline, slides_spec dict) or a Sheet row (headline_ta, slides_spec JSON)"""
    sp = story.get("slides_spec") or {}
    if isinstance(sp, str):
        try:
            sp = json.loads(sp)
        except Exception:
            sp = {}
    cards = [re.sub(r"<[^>]+>", "", str(ln)) for sl in (sp.get("slides") or []) for ln in (sl.get("lines") or [])]
    return {"headline": str(story.get("tamil_headline") or story.get("headline_ta") or ""), "script": str(story.get("reel_script") or ""),
            "caption": str(story.get("caption") or ""), "cards": cards, "hook": [str(sp.get(k) or "") for k in ("hl1", "hl2") if isinstance(sp, dict)]}


def _meta(t):
    for k in ("headline", "script", "caption", "cards"):      # 31 Oct: the cards too (RN-241 card 'செய்தியில் உள்ள விவரங்கள் இவ்வளவுதான்')
        s = re.sub(r"கட்டுரைப்?\s*போட்டி", " ", "\n".join(t[k]) if k == "cards" else t[k])      # an essay competition is real school news
        hit = next((w for w in META if w.lower() in s.lower()), "") or (lambda m: m.group(0) if m else "")(NO_DETAILS.search(s))
        if hit:
            return f"{k} talks about the article instead of the news ('{hit}')"
    return ""


def _foreign(t):
    for k in ("headline", "script", "caption"):
        bad = FOREIGN.findall(t[k])
        if bad:
            return f"{k} has letters of another script ({''.join(bad[:4])})"
    return next((f"card has letters of another script ({''.join(FOREIGN.findall(c)[:4])})" for c in t["cards"] if FOREIGN.search(c)), "")


def _english(t):
    eng = sorted(set(re.findall(r"[A-Za-z]{2,}", t["script"])))
    return f"voice script has English words the voice skips ({', '.join(eng[:4])})" if eng else ""


def _dangling(t):
    bad = next((c for c in t["cards"] if DANGLING.search(c.strip(" .,;:"))), "")
    return f"card cut off mid-phrase ('{bad[-24:]}')" if bad else ""


# normal Tamil doubling ('விடிய விடிய மழை' = rain all night) is not a mistake
REDUP = {"விடிய", "மெல்ல", "மெதுவாக", "சிறிது", "கொஞ்சம்", "ஓடி", "வேகமாக", "அங்கும்", "இங்கும்", "தனித்தனி", "ஒவ்வொன்றாக", "பல", "சில",
         "நாள்", "வீடு", "ஊர்", "தெரு", "கடகட", "பளபள", "மளமள", "சலசல", "திடீர்", "மீண்டும்", "நன்றாக"}


def _repeat(t):
    w = t["script"].split()
    rep = next((a for a, b in zip(w, w[1:]) if a == b and len(a) > 3 and a not in REDUP), "")      # 'எஸ் எஸ்' (a name) is fine
    if rep:
        return f"word said twice in a row ('{rep}')"
    # split only at a real sentence end ('. ' + next word) - 'ரூ.2.50', 'ஹெச்.பி.' and 'கி.மீ.' are not sentence ends (30 Oct RN-200 false alarm)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", t["script"]) if len(s.strip()) > 25]
    return "the same sentence is read twice" if len(sents) != len(set(sents)) else ""


# id, first seen, check, a real bad example, a good example
ISSUES = [
    ("meta_article", "Namakkal RN-189 (29 Oct, deleted by the owner)", _meta,
     {"headline_ta": "முட்டை விலை நிலவரம்", "reel_script": "முட்டை விலை விவரம் இந்தக் கட்டுரையில் வெளியிடப்படவில்லை. தெரியவந்ததும் பகிரப்படும்."},
     {"headline_ta": "முட்டை விலை ரூ.5.70", "reel_script": "நாமக்கல் மண்டலத்தில் முட்டை விலை ரூ.5.70 ஆக நீடிக்கிறது."}),
    ("foreign_script", "Trichy RN-20 (29 Oct)", _foreign,
     {"headline_ta": "ச監獄탈옥: குறைந்த பணியாளர், பயிற்சি பற்றாக்குறை", "reel_script": "சிறைக் காவலர் பற்றாக்குறை."},
     {"headline_ta": "சிறைக் காவலர் பற்றாக்குறை", "reel_script": "சிறைக் காவலர் பற்றாக்குறை."}),
    ("english_in_voice", "Trichy RN-34 (29 Oct)", _english,
     {"reel_script": "ஜெர்மனியில் FBN Global Summit மாநாடு நடந்தது."},
     {"reel_script": "ஜெர்மனியில் எஃப்பிஎன் உலக உச்சி மாநாடு நடந்தது."}),
    ("card_cut_mid_phrase", "Trichy RN-34 (29 Oct)", _dangling,
     {"slides_spec": {"slides": [{"lines": ["குடும்பத் தொழில்முனைவு பிரிவில் உலகளவில் சிறந்த 3 இறுதிப்"]}]}},
     {"slides_spec": {"slides": [{"lines": ["உலகளவில் சிறந்த 3 நிறுவனங்களில் ஒன்று"]}]}}),
    ("repeated_words", "Namakkal RN-158 (28 Oct)", _repeat,
     {"reel_script": "பள்ளிக்குச் செல்லாமல் செல்லாமல் பிறந்த நாள் கொண்டாடினர்."},
     {"reel_script": "பள்ளிக்குச் செல்லாமல் பிறந்த நாள் கொண்டாடினர். விடிய விடிய மழை பெய்தது. எஸ் எஸ் கன்ஸ்ட்ரக்சன் மூலம் பணி. "
                     "5 ஹெச்.பி. மோட்டாருக்கு இணைப்புக் கட்டணம் ரூ.2.50 லட்சம். 15 ஹெச்.பி. மோட்டாருக்கு இணைப்புக் கட்டணம் ரூ.4 லட்சம்."}),
]

# owner 16 Dec (legal compliance audit): the legal checks of research_free/legal.py - the same entries on all 7 pages
try:
    import legal as _legal
except ImportError:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
    import legal as _legal
import accused as _accused
import alleged as _alleged
import crimehome as _crimehome
import noname as _noname
import norms as _norms
import pocso as _pocso      # noqa: E402
import tidy as _tidy
ISSUES += [
    ("guilt_word_before_verdict", "legal audit 16 Dec (14 posts called an arrested person guilty)", _legal.guilt,
     {"headline_ta": "நகரில் கொலை: குற்றவாளி கைது", "reel_script": "நகரில் நடந்த கொலை வழக்கில் குற்றவாளியை போலீசார் கைது செய்தனர்."},
     {"headline_ta": "நகரில் கொலை: ஒருவர் கைது", "reel_script": "நகரில் நடந்த கொலை வழக்கில் ஒருவரை கைது செய்ததாக போலீசார் தெரிவித்தனர்.",
      "caption": "⚖️ குற்றம் சாட்டப்பட்டவர்கள், நீதிமன்றத்தில் குற்றம் நிரூபிக்கப்படும் வரை குற்றவாளிகள் அல்ல."}),
    ("private_phone_in_crime", "legal audit 16 Dec (phone numbers copied from articles into crime captions)", _legal.private_phone,
     {"headline_ta": "நகரில் பைக் திருட்டு: ஒருவர் கைது", "reel_script": "நகரில் பைக் திருடியதாக ஒருவர் கைது செய்யப்பட்டார்.",
      "caption": "நகரில் பைக் திருட்டு. தகவலுக்கு 9876543210 என்ற எண்ணில் தொடர்பு கொள்ளலாம்."},
     {"headline_ta": "நகரில் பைக் திருட்டு: ஒருவர் கைது", "reel_script": "நகரில் பைக் திருடியதாக ஒருவர் கைது செய்யப்பட்டார்.",
      "caption": "நகரில் பைக் திருட்டு. தகவல் தெரிந்தால் அருகிலுள்ள காவல் நிலையத்தைத் தொடர்புகொள்ளுங்கள்."}),
    ("suicide_method", "legal audit 16 Dec (9 suicide stories told the method)", _legal.suicide_method,
     {"headline_ta": "நகரில் இளைஞர் தற்கொலை", "reel_script": "நகரில் இளைஞர் ஒருவர் வீட்டில் தூக்கிட்டு தற்கொலை செய்து கொண்டார்."},
     {"headline_ta": "நகரில் இளைஞர் உயிரிழப்பு", "reel_script": "நகரில் இளைஞர் ஒருவர் உயிரிழந்தார். போலீசார் விசாரணை நடத்தி வருகின்றனர்.",
      "caption": "💙 மன அழுத்தத்தில் இருந்தால் Tele-MANAS இலவச உதவி எண் 14416-ஐ அழையுங்கள் (24 மணி நேரமும்)."}),
    ("accused_home_street", "owner 29 Dec (44 of 5,363 stories told the street an accused person lives in)", _legal.accused_street,
     {"headline_ta": "நகரில் பேட்டரி திருட்டு: இளைஞர் கைது", "reel_script": "நகரில் பேட்டரி திருடிய வழக்கில், காந்தி தெருவைச் சேர்ந்த ராஜா என்பவரை போலீசார் கைது செய்தனர்."},
     {"headline_ta": "நகரில் பேட்டரி திருட்டு: இளைஞர் கைது", "reel_script": "நகரில் நேரு வீதியில் நின்ற காரில் பேட்டரி திருடியதாக, காந்திநகர் பகுதியைச் சேர்ந்த ராஜா என்பவரை போலீசார் கைது செய்தனர்."}),
    ("accused_person_area", "owner 2 Jan 2027 (8 posts of 1 January told the village, street quarter or age of an accused person)", _accused.told,
     {"headline_ta": "நகரில் கத்தியுடன் சுற்றிய வாலிபர் கைது", "reel_script": "கத்தியுடன் சுற்றிய கோகுல் நகர் பகுதியைச் சேர்ந்த 35 வயது வாலிபரை போலீசார் கைது செய்தனர்.", "caption": "x"},
     {"headline_ta": "நகரில் மூதாட்டியிடம் நகை பறிப்பு: ஒருவர் கைது", "reel_script": "காந்தி நகர் 2வது தெருவில், நேரு நகர் பகுதியைச் சேர்ந்த 70 வயது மூதாட்டியிடம் 3 பவுன் நகை பறிக்கப்பட்டது. "
      "சேலத்தைச் சேர்ந்த ஒருவரை போலீசார் கைது செய்தனர்.", "caption": "x"}),
    ("accused_own_house", "owner 2 Jan 2027 (Erode RN-1216, Salem RN-1235 told the village and the colony of the house where the accused person lives)", _crimehome.told,
     {"headline_ta": "நாமக்கல் அருகே வீட்டில் கஞ்சா செடி வளர்த்த வாலிபர் கைது", "reel_script": "நாமக்கல் அருகே பெரியபட்டி காமராஜர் நகரில் ஒரு வீட்டில் கஞ்சா செடி வளர்த்ததாக வாலிபரை போலீசார் கைது செய்தனர்.", "caption": "📍 இடம்: பெரியபட்டி, நாமக்கல்"},
     {"headline_ta": "நாமக்கல் அருகே வீட்டில் கஞ்சா செடி வளர்த்த வாலிபர் கைது", "reel_script": "நாமக்கல் அருகே ஒரு வீட்டில் கஞ்சா செடி வளர்த்ததாக வாலிபரை போலீசார் கைது செய்தனர்.", "caption": "📍 இடம்: நாமக்கல்"}),
    ("accused_as_fact", "owner 2 Jan 2027 (an arrested person was told as the one who did it, before any court proved it)", _alleged.told,
     {"headline_ta": "நகரில் கஞ்சா விற்ற வாலிபர் கைது", "reel_script": "நகரில் கஞ்சா விற்ற வாலிபரை போலீசார் கைது செய்தனர்.", "caption": "x"},
     {"headline_ta": "நகரில் கஞ்சா விற்றதாக வாலிபர் கைது", "reel_script": "நகரில் கஞ்சா விற்றதாக வாலிபரை போலீசார் கைது செய்தனர்.", "caption": "x"}),
    ("text_fault", "owner 2 Jan 2027 (an empty 'நேரம்:' line, the same sentence twice, 'send it to those on that road' in a train news)", _tidy.told,
     {"headline_ta": "நகரில் அனுமதியின்றி மது விற்பனை: 5 பேர் கைது", "reel_script": "நகரில் அனுமதியின்றி மது விற்ற 5 பேர் கைது செய்யப்பட்டனர். போலீசாருக்குத் தகவல் கிடைத்தது. 5 பேர் கைது செய்யப்பட்டனர். 53 பாட்டில்கள் பறிமுதல் செய்யப்பட்டன.", "caption": "x"},
     {"headline_ta": "நகரில் அனுமதியின்றி மது விற்பனை: 5 பேர் கைது", "reel_script": "நகரில் அனுமதியின்றி மது விற்ற 5 பேர் கைது செய்யப்பட்டனர். போலீசாருக்குத் தகவல் கிடைத்தது. 53 பாட்டில்கள் பறிமுதல் செய்யப்பட்டன.", "caption": "x"}),
    ("driver_named", "owner 2 Jan 2027 (35 of 430 accident news named the driver or the conductor)", _accused.driver,
     {"headline_ta": "நாமக்கல் அருகே தனியார் பஸ் மோதி முதியவர் பலி", "reel_script": "நாமக்கல் அருகே தனியார் பஸ் மோதியது. பஸ் டிரைவர் முருகேசன் என்பவர் மீது போலீசார் வழக்குப் பதிவு செய்தனர்.", "caption": "x"},
     {"headline_ta": "நாமக்கல் அருகே தனியார் பஸ் மோதி முதியவர் பலி", "reel_script": "நாமக்கல் அருகே தனியார் பஸ் மோதியது. பஸ் டிரைவர் மீது போலீசார் வழக்குப் பதிவு செய்தனர்.", "caption": "x"}),
    ("person_named_in_crime", "owner 31 Dec (viewers write every day; 45 of 141 crime news of 4 days named a person)", _noname.named,
     {"headline_ta": "நகரில் பைக் திருட்டு: ஒருவர் கைது", "reel_script": "நகரில் பைக் திருடியதாக ராஜேந்திரன் என்பவரை போலீசார் கைது செய்தனர். அவரிடம் விசாரணை நடக்கிறது.", "caption": "நகரில் பைக் திருட்டு."},
     {"headline_ta": "நகரில் பைக் திருட்டு: ஒருவர் கைது", "reel_script": "நகரில் பைக் திருடியதாக ஒருவரை போலீசார் கைது செய்தனர். அவரிடம் விசாரணை நடக்கிறது.", "caption": "நகரில் பைக் திருட்டு."}),
    ("confession_told", "owner 31 Dec, Press Council norms 2026, 39 c (5 posts of 28-30 Dec told what an arrested man said to the police)", _norms.confession,
     {"headline_ta": "கோவை பெண் கொலை வழக்கு: கைதானவர் பரபரப்பு வாக்குமூலம்", "reel_script": "கைதானவர் போலீசாரிடம் வாக்குமூலம் அளித்துள்ளார்.", "caption": "x"},
     {"headline_ta": "கோவை பெண் கொலை வழக்கு: ஒருவர் கைது", "reel_script": "போலீசார் விசாரித்து வருகின்றனர். மாஜிஸ்திரேட் சாட்சிகளிடம் வாக்குமூலம் பெற்றார்.", "caption": "x"}),
    ("cruel_detail", "owner 31 Dec, Press Council norms 2026, 45 (20 of 7,612 posts told how a body was cut or left)", _norms.gore,
     {"headline_ta": "மேட்டுப்பாளையத்தில் தொழிலாளி கொலை", "reel_script": "அவரது கழுத்து அறுக்கப்பட்டு இருந்தது. போலீசார் விசாரிக்கின்றனர்.", "caption": "x"},
     {"headline_ta": "மேட்டுப்பாளையத்தில் தொழிலாளி கொலை", "reel_script": "அவர் கொலை செய்யப்பட்டார். போலீசார் விசாரிக்கின்றனர்.", "caption": "x"}),
    ("mental_person_named", "owner 31 Dec, Press Council norms 2026, 39 a (2 posts of November and December named a person called mentally ill)", _norms.mental_named,
     {"headline_ta": "குட்டையில் உடல் மீட்பு", "reel_script": "மனநலம் பாதிக்கப்பட்ட மயில்சாமி என்பவர் குட்டையில் தவறி விழுந்தார்.", "caption": "x"},
     {"headline_ta": "குட்டையில் உடல் மீட்பு", "reel_script": "மனநலம் பாதிக்கப்பட்ட ஒருவர் குட்டையில் தவறி விழுந்தார்.", "caption": "x"}),
    ("total_misprint", "news360.tn Group-4 news (30 Dec: the paper printed 11,00,394 for 15,00,394)", _legal.total_misprint,
     {"headline_ta": "குரூப்-4 தேர்வு எழுத 11,00,394 பேருக்கு அனுமதி",
      "reel_script": "குரூப்-4 தேர்வை எழுத 11,00,394 பேருக்கு அனுமதி வழங்கப்பட்டுள்ளது. இதில் 5,44,613 ஆண்கள், 9,55,650 பெண்கள் மற்றும் 131 மூன்றாம் பாலினத்தவர் அடங்குவர்."},
     {"headline_ta": "குரூப்-4 தேர்வு எழுத 15 லட்சம் பேருக்கு அனுமதி",
      "reel_script": "குரூப்-4 தேர்வை எழுத 15,00,394 பேருக்கு அனுமதி வழங்கப்பட்டுள்ளது. இதில் 5,44,613 ஆண்கள், 9,55,650 பெண்கள் மற்றும் 131 மூன்றாம் பாலினத்தவர் அடங்குவர்."}),
]



def _gate():
    """owner 2 Jan 2027: the rules of Meta, Instagram and the law that had no check (poster/rulegate.py)"""
    from pathlib import Path
    p = str(Path(__file__).resolve().parent.parent / "poster")
    if p not in sys.path:
        sys.path.append(p)
    import rulegate
    return rulegate


def problems(story):
    """[(issue id, what is wrong)] for every known issue found in this draft or Sheet row"""
    t = texts(story)
    out = []
    for iid, _, check, _, _ in ISSUES:
        why = check(t)
        if why:
            out.append((iid, why))
    return out + _gate().issue(story)


def _sentences(t):
    return [x for x in re.split(r"(?<=[.!?])\s+", t.strip()) if x]


LOOKALIKE = dict(zip("аеорсухкмтіјвнАВЕКМНОРСТХІЈЅοΟαΑεΕτΤνΝ", "aeopcyxkmtijbhABEKMHOPCTXIJSoOaAeEtTvN"))
_LOOKALIKE_IN_WORD = re.compile("(?<=[A-Za-z])[%s]|[%s](?=[A-Za-z])" % ((("".join(LOOKALIKE)),) * 2))


def latin_lookalikes(s):
    """owner 2 Nov (RN-288 'Mahа' with a Russian 'а'): a look-alike letter inside an English word -> the English letter"""
    return _LOOKALIKE_IN_WORD.sub(lambda m: LOOKALIKE[m.group(0)], s) if isinstance(s, str) else s


# owner 17 Dec (Karur RN-610, the 17 Dec power cut never posted: 'பாலம்பாள்புரம் (Balambalpuram)'): English in brackets after the
# Tamil name is only a spelling help - removed from the voice script, so the news is not held for english_in_voice
PAREN_EN = re.compile(r"\s*[(\[]\s*[A-Za-z][A-Za-z0-9 .,'&/-]*[)\]]")


# repair() puts these right in most news: a draft is written again only when it could not
BY_CODE = ("accused_person_area", "driver_named", "accused_own_house", "accused_as_fact", "text_fault")


def _no_party(story):
    """owner 2 Jan 2027: a crime or an accident is told without the party's name (topicmix.no_party)"""
    try:
        import topicmix
        return topicmix.no_party(story)
    except Exception:
        return story


def repair(story):
    """owner 29 Oct: an issue that CAN be fixed is fixed, not a reason to lose the news. Returns a copy with: sentences about 'the article'
    removed, a word or sentence said twice said once, card lines cut mid-phrase trimmed to whole words. What cannot be fixed (letters of
    another script left after verify.clean_text, English words in the voice) is still caught by problems()."""
    out = dict(story)
    for k in ("headline_ta", "headline_en", "tamil_headline", "english_headline", "reel_script", "caption", "slides_spec"):
        if isinstance(out.get(k), str):
            out[k] = latin_lookalikes(out[k])
    if isinstance(out.get("reel_script"), str):
        out["reel_script"] = PAREN_EN.sub("", out["reel_script"])
    for k in ("reel_script", "caption"):
        t = str(out.get(k) or "")
        if not t:
            continue
        lines = []
        for line in t.split("\n"):
            keep, seen = [], set()
            for sent in _sentences(line) or [line]:
                low = re.sub(r"கட்டுரைப்?\s*போட்டி", " ", sent).lower()
                if (any(w.lower() in low for w in META) or NO_DETAILS.search(sent)) and len(_sentences(t)) > 2:
                    continue      # a sentence that only talks about the article
                key = sent.strip()
                if len(key) > 15 and key in seen:
                    continue      # the same sentence again
                seen.add(key)
                w = sent.split()
                sent = " ".join(x for i, x in enumerate(w) if not (i and x == w[i - 1] and len(x) > 3 and x not in REDUP))
                keep.append(sent)
            lines.append(" ".join(keep))
        out[k] = "\n".join(lines)
    sp, as_text = out.get("slides_spec"), False
    if isinstance(sp, str):
        try:
            sp, as_text = json.loads(sp), True
        except Exception:
            sp = None
    if isinstance(sp, dict):
        sp = json.loads(json.dumps(sp, ensure_ascii=False))      # work on a copy - never change the caller's story
        for sl in sp.get("slides") or []:
            new = []
            for ln in sl.get("lines") or []:
                plain = re.sub(r"<[^>]+>", "", str(ln)).strip()
                if (NO_DETAILS.search(plain) or any(w.lower() in plain.lower() for w in META)) and len(sl.get("lines") or []) > 1:
                    continue      # 31 Oct: a card line about missing details is dropped (the slide keeps its real lines)
                if DANGLING.search(plain.strip(" .,;:")):
                    ws = plain.split()
                    while len(ws) > 1 and DANGLING.search(ws[-1].strip(" .,;:")):
                        ws.pop()
                    plain = " ".join(ws).rstrip(" ,;:-")
                    if DANGLING.search(plain) and len(sl.get("lines") or []) > 1:
                        continue      # nothing whole left: drop the line (the slide keeps its other lines)
                    ln = plain
                new.append(ln)
            sl["lines"] = new or sl.get("lines")
        out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
    return _gate().take_out(_tidy.repair(_alleged.repair(_crimehome.repair(_no_party(_accused.repair_driver(_accused.repair(_noname.repair(_norms.repair(_pocso.town_only(out))))))))))      # owner 31 Dec: the Press Council's norms (research_free/norms.py), then: one person named in a crime news is told in general; 2 Jan: the accused person's area and age, a driver's name (research_free/accused.py), the small place when the crime was in that person's own house (crimehome.py), empty field lines and sentences said twice (tidy.py), what no court has proved told as an allegation (alleged.py)

