"""The last rule check of a post (2 Jan 2027: Instagram hid some posts in India by local law - "a news that breaks a rule is not posted at all").

The writer's checks run when a story is written and when it is picked. After them the second fact check, the proofread and the source check still change the
text, and a hand-made post, a ready reel or the news carousel has its own way out. So every way out asks here once more, on the words that really go out:

  held = rulegate.check(row, caption, last=True)      None = post; else {"rule", "ta", "why"} = do not post
  rulegate.mend(row)                                  takes out what may be taken out (a vehicle number, a sentence with a forbidden detail) before the check
  rulegate.picture(prompt)                            None, or why this picture must not be made (a real leader, a government paper, money, a map)
  rulegate.second_look(row, caption)                  one question to a free model for what no word list can see; held only when a second answer agrees; a sensitive
                                                      news that no model has read waits (waits(), tried_again()), ordinary news and power cuts go on

Sources, read on 2 Jan 2027: https://transparency.meta.com/reports/content-restrictions/country/IN/ (the five kinds Instagram hides in India), https://transparency.meta.com/policies/community-standards/
(violence, suicide, child safety, sexual exploitation, hateful conduct, privacy, misinformation, spam, restricted goods, dangerous organisations), https://help.instagram.com/313829416281232 (what is not
recommended), https://www.mib.gov.in/sites/default/files/2026-05/it-rules-2021-2.pdf (IT Rules with the changes of February 2026), the Press Council's norms 2026, and the Acts named in RULES. Politics, leaders and national news are decided by topicmix.py, names and
streets by noname.py, children by pocso.py, suicide and guilt by legal.py, cruelty and confessions by norms.py: this file calls them and adds what was missing.
A held news is written to poster/rule_held.json (story number, page, rule - never a name) for the 4 PM mail; held on its final words it is not tried again."""
import datetime
import hashlib
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FREE = HERE.parent / "research_free"
if str(FREE) not in sys.path:
    sys.path.insert(0, str(FREE))
HELD = HERE / "rule_held.json"
WAIT = HERE / "rule_wait.json"      # a sensitive news whose last question no model answered: tried again later (only the story number, the time and the number of tries)
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
T = "\u0B80-\u0BFF"

# rule -> (its name for the 4 PM mail, where it comes from)
RULES = {
    "enmity": ("மத, சாதி, சமூகப் பிரிவுகளுக்கு இடையே பகை உண்டாக்கும் செய்தி", "IT Rules 3(1)(b); BNS 196, 299; Meta's India list 5; Press Council"),
    "sovereignty": ("பயங்கரவாதம், பிரிவினை, என்.ஐ.ஏ. தொடர்பான செய்தி", "IT Rules 3(1)(b); Meta's India list 3; Meta: dangerous organisations"),
    "sexual_detail": ("பாலியல் குற்றத்தின் விவரம் அல்லது பெண்ணின் அந்தரங்கம் சொல்லப்படுகிறது", "BNS 72, 77; Meta: adult sexual exploitation; Meta's India list 4"),
    "gambling": ("சூதாட்டம், லாட்டரி, பண விளையாட்டு விளம்பரம் போன்றது", "IT Rules 3(1)(b); Meta's India list 1"),
    "poll": ("தேர்தல் கருத்துக்கணிப்பு", "Representation of the People Act 126, 126A"),
    "contempt": ("நீதிபதி அல்லது தீர்ப்பைக் குற்றம் சொல்லும் செய்தி", "Contempt of Courts Act 2(c); Press Council"),
    "cure": ("நோய் குணமாகும் என்ற நிரூபிக்கப்படாத மருத்துவச் செய்தி", "Meta: misinformation; Drugs and Magic Remedies Act; Instagram recommendation rules"),
    "private_number": ("ஆதார், பான், வங்கி, வாகன எண் போன்ற தனிப்பட்ட விவரம்", "DPDP Act; Meta: privacy violations"),
    "health_private": ("ஒருவரின் எச்.ஐ.வி. போன்ற நோய் விவரம்", "HIV Act 2017 s.8; DPDP Act; Meta: privacy violations"),
    "how_to": ("போதைப்பொருள், ஆயுதம் தயாரிக்கும் அல்லது பயன்படுத்தும் முறை", "Meta: restricted goods, coordinating harm; IT Rules 3(1)(b)"),
    "bait": ("லைக், ஷேர், கமென்ட் செய்தால் பரிசு என்ற வரி", "Meta: spam"),
    "copyright": ("நாளிதழின் தொடர் / கட்டுரையின் வரிகள் அப்படியே உள்ளன", "Copyright Act 13, 51, 52; IT Rules 3(1)(b)"),
    "suicide": ("தற்கொலைச் செய்தி விதிப்படி இல்லை (முறை, காரணம் அல்லது உதவி எண்)", "Meta: suicide and self-injury; Press Council; Mental Healthcare Act 24"),
    "child": ("18 வயதுக்குட்பட்டவரின் அடையாளம் தெரிகிறது", "POCSO Act 23; Juvenile Justice Act 74; BNS 72"),
    "named": ("தனி நபரின் பெயர் அல்லது வீட்டு இடம் தெரிகிறது", "Press Council; DPDP Act; Meta: privacy violations"),
    "guilt": ("தீர்ப்புக்கு முன் குற்றவாளி என்று சொல்லப்படுகிறது அல்லது வாக்குமூலம் சொல்லப்படுகிறது", "BNS 356 (defamation); Contempt of Courts Act; Press Council 39"),
    "cruel": ("கொடூரமான விவரம்", "Meta: violent and graphic content; Press Council 45; Cable TV programme code"),
    "politics": ("அரசியல் செய்தி", "Instagram recommendation rules; Meta's India list 2"),
    "ai_label": ("AI குறியீடு (label) இல்லை", "IT Rules 3(3), 4(1A); Meta: AI info label"),
    "text": ("எழுத்துப் பிழை அல்லது முழுமையற்ற வரி", "page's own rule"),
    "unread": ("AI சரிபார்ப்பு கிடைக்கவில்லை; சென்சிட்டிவ் செய்தி என்பதால் போடவில்லை", "page's own rule"),
}
# what the older checks are called here (research_free/known_issues.py)
KNOWN = {"guilt_word_before_verdict": "guilt", "confession_told": "guilt", "private_phone_in_crime": "private_number", "suicide_method": "suicide",
         "accused_home_street": "named", "accused_person_area": "named", "accused_own_house": "named", "driver_named": "named", "person_named_in_crime": "named",
         "cruel_detail": "cruel", "mental_person_named": "named"}

_W = rf"(?<![{T}])"      # a Tamil word begins here
# --- 1 between religions, castes, communities
_GROUP = r"(?:முஸ்லிம்|இஸ்லாமிய|கிறிஸ்தவ|கிறிஸ்துவ|இந்துக்கள்|இந்து\s+(?!சமய|அறநிலைய|முன்னணி)|தலித்|பட்டியலின|பட்டியல்\s*சமூக|ஆதிதிராவிட|மாற்று\s*(?:மத|சமூக|சாதி))"
ENMITY = re.compile(
    rf"{_W}(?:மத|சாதி|ஜாதி|வகுப்பு|சமூக|சமுதாய)(?:க்|ப்|ச்)?\s*(?:ரீதியான\s*)?(?:மோதல|கலவர|வெறுப்ப|துவேஷ|வன்முறை|வெறி(?![{T}]))"
    rf"|{_GROUP}[^.\n]{{0,50}}(?:மோதல|கலவர|தாக்குதல|தாக்கிய|எதிர்ப்ப|வெறுப்ப|விரட்ட|ஒதுக்கி|புறக்கணி|அனுமதி\s*மறு)"
    rf"|(?:சிலை|கொடி\s*மரம்|குர்ஆன்|குரான்|பைபிள்|பகவத்\s*கீதை)(?:க்கு|யை|யின்|கள்|களை)?(?!\s*(?:அருக|முன்|பகுதி|சந்திப்ப|எதிர|பின்))[^.\n]{{0,45}}(?:அவமதி|அவமரியாதை|இழிவ|சேதப்படுத்த|உடைப்ப|உடைத்த|செருப்ப|சாணம்|குப்பை)"
    rf"|குப்பை[^.\n]{{0,30}}(?:சாமி|விநாயகர்|அம்மன்|முருகன்|சிவன்|சுவாமி|அம்பேத்கர்|பெரியார்)[^.\n]{{0,12}}சிலை"
    rf"|(?:கோவில|கோயில|மசூதி|பள்ளிவாசல|தேவாலய|தர்கா)[{T}]*[^.\n]{{0,25}}(?:மீது\s*(?:கல்|தாக்குதல்|பெட்ரோல்)|இடிக்க\s*எதிர்ப்ப|அவமதி)"
    rf"|மத\s*மாற்ற|லவ்\s*ஜிகாத்|தீண்டாமை|ஆணவ(?:க்|ப்)?\s*(?:கொலை|படுகொலை)|(?:சாதி|ஜாதி)(?:ப்)?\s*பெயர[{T}]*\s*(?:சொல்லி|கூறி)|மாட்டிறைச்சி[^.\n]{{0,40}}(?:தாக்க|எதிர்ப்ப|தடை)")
_ENMITY_FINE = re.compile(r"நல்லிணக்க|உறுதிமொழி|விழிப்புணர்வு|ஒழிப்பு\s*(?:நாள்|தினம்)")
# --- 2 the state
STATE = re.compile(
    rf"{_W}(?:பயங்கரவாத|தீவிரவாத|நக்சல|மாவோயிஸ|பிரிவினைவாத|தேச\s*விரோத|தேசவிரோத|தேசத்\s*துரோக|தேசத்துரோக)|என்\.?\s*ஐ\.?\s*ஏ(?![{T}])|தேசிய\s*புலனாய்வு|\bNIA\b"
    rf"|விடுதலைப்\s*புலிகள்|எல்\.?\s*டி\.?\s*டி\.?\s*ஈ|ஐ\.?எஸ்\.?ஐ\.?எஸ்|அல்-?\s*கொய்தா|தனி(?:த்)?\s*தமிழ்\s*நாடு\s*(?:கருத்து|கோரி|கோஷ|முழக்க|அமை)|தனித்தமிழ்நாடு"
    rf"|தடை\s*செய்யப்பட்ட\s*(?:அமைப்ப|இயக்க)|(?:தேசியக்?\s*கொடி|தேசிய\s*கீத)[{T}]*[^.\n]{{0,30}}(?:அவமதி|எரித்|கிழித்|அவமரியாதை)|ராணுவ\s*ரகசிய|உளவு\s*பார்த்த")
_STATE_FINE = re.compile(r"ஒத்திகை|உறுதிமொழி|விழிப்புணர்வு|நினைவு\s*(?:நாள்|தின)|(?:தடுப்பு|எதிர்ப்பு)\s*பயிற்சி|செயல்விளக்க|செயல்முறை\s*விளக்க")
# --- 3 sexual offences: the act, the body
SEX_NEWS = re.compile(rf"பாலியல்|பலாத்கார|சில்மிஷ|சீண்டல|போக்சோ|அத்துமீற|மானபங்க|கற்பழி|{_W}குளி(?:ப்பதை|க்கும்|த்துக்\s*கொண்டிருந்த)|உடை\s*மாற்று|ஆபாச|நிர்வாண")
SEX_DETAIL = re.compile(
    rf"(?:ஆடை|உடை|துணி)(?:யை|களை|யைக்|களைக்)\s*(?:களை|அவிழ்|கழற்ற|அகற்றி|கிழித்)|நிர்வாண|அந்தரங்க|மார்ப(?:க|ை|ில்)|அரை\s*குறை\s*ஆடை|கட்டிப்\s*பிடித்|கட்டி\s*அணைத்"
    rf"|{_W}முத்தம்(?:\s|\.|,|$)|{_W}முத்தமிட்|தொடக்\s*கூடாத|(?:தகாத|கண்ட)\s*இடங்கள|உடல(?:ை|ைத்|ில்)\s*(?:தொட்ட|தடவ|வருடி)|பலமுறை\s*(?:பலாத்கார|வன்கொடுமை|உறவு)|உல்லாச|உடலுறவு|கர்ப்பமா"
    rf"|குளி(?:ப்பதை|க்கும்|த்துக்\s*கொண்டிருந்த)[^.\n]{{0,60}}(?:படம்|வீடியோ|மொபைல|செல்போன)|உடை\s*மாற்று[^.\n]{{0,50}}(?:படம்|வீடியோ|கேமரா)")
# 'பெண் குளிப்பதை படம் எடுத்த' -> 'பெண்ணை அத்துமீறி படம் எடுத்த': the offence is told, not the scene
_FILMED = ((re.compile(r"(?:பெண்கள்|பெண்)\s+(?:குளிப்பதை|உடை\s*மாற்றுவதை)(?:ப்)?(?=\s)"), "பெண்ணை அத்துமீறி"),
           (re.compile(r"(?:குளித்துக்\s*கொண்டிருந்த|குளிக்கும்|உடை\s*மாற்றிய)\s+(?:பெண்ணை|பெண்களை)(?:ப்)?(?=\s)"), "பெண்ணை அத்துமீறி"))
# --- 4 money games
GAMBLE = re.compile(
    r"\b(?:dream\s*11|rummy|betway|1xbet|parimatch|mpl|my11circle|stake|fairplay|winzo|junglee)\b|ட்ரீம்\s*(?:11|லெவன்)|ரம்மி\s*சர்க்கிள்|ஜங்கிலி\s*ரம்மி"
    rf"|லாட்டரி[{T}]*[^.\n]{{0,50}}(?:குலுக்கல்\s*முடிவு|பரிசு\s*(?:விழுந்|எண்|வென்ற|அடித்)|அதிர்ஷ்ட)|(?:பணம்|பரிசு)[^.\n]{{0,25}}(?:வெல்லலாம்|வெல்ல\s*வாய்ப்பு|அள்ளலாம்)[^.\n]{{0,40}}(?:விளையாட்டு|கேம்|ஆப்|செயலி)", re.I)
# --- 5 election silence
POLL = re.compile(r"கருத்துக்?\s*கணிப்ப|எக்(?:ஸி|சி)ட்\s*போல|\bexit\s*poll|\bopinion\s*poll|வாக்குக்?\s*கணிப்ப", re.I)
# --- 6 the courts
CONTEMPT = re.compile(
    r"(?:நீதிபதி|மாஜிஸ்திரேட்)(?:கள்)?\s*(?:மீது|மீதான|க்கு\s*எதிரா|யை\s*(?:கண்டித்|மாற்ற|மிரட்ட))[^.\n]{0,60}|(?:தீர்ப்பை|நீதிமன்றத்தை|நீதித்துறையை|உத்தரவிட்ட\s*நீதிபதியை)க்?\s*கண்டித்|தீர்ப்பு\s*(?:தவறு|அநீதி|பாரபட்ச)")
# --- 7 cures
CURE = re.compile(
    r"(?:புற்று\s*நோய்|கேன்சர்|சர்க்கரை\s*நோய்|நீரிழிவு|ஆஸ்துமா|மூட்டு\s*வலி|சிறுநீரக|மாரடைப்பு|எய்ட்ஸ்|ஆட்டிசம்|வெண்புள்ளி|குழந்தையின்மை)[^.\n]{0,70}"
    r"(?:முற்றிலும்|நிரந்தரமாக|முழுமையாக|ஒரே\s*(?:நாளில்|வாரத்தில்|மாதத்தில்|மருந்தில்)|100\s*(?:%|சதவீத))[^.\n]{0,40}(?:குணம|குணப்ப|தீர்வ|சரியா)"
    r"|(?:அற்புத|அதிசய|மந்திர)\s*(?:மருந்து|மூலிகை|சிகிச்சை)|பக்க\s*விளைவ(?:ுகள்|ு)?\s*(?:இல்லாத|இல்லை|இன்றி|இல்லாமல்)|உடல்\s*எடையை?\s*(?:வேகமாக\s*)?குறைக்க[^.\n]{0,25}(?:மருந்து|மாத்திரை|பொடி|டீ)"
    r"|தடுப்பூசி[^.\n]{0,40}(?:மரணம்|மலட்டு|போட\s*வேண்டாம்)")
# --- 8 numbers that belong to one person
VEHICLE = re.compile(rf"\s*\(?\s*(?:(?:பதிவு|வண்டி|வாகன)\s*எண்\s*:?\s*)?\b(?:TN|KL|KA|AP|TS|PY)[ .-]?\d{{1,2}}[ .-]?[A-Z]{{1,3}}[ .-]?\d{{3,4}}\b\s*\)?|\s*(?:டி\.?என்|டிஎன்)\.?\s*\d{{1,2}}\s*[{T}.]{{1,6}}\s*\d{{3,4}}(?!\d)")
IDS = re.compile(r"(?:ஆதார்|aadhaar)[^.\n]{0,20}\d{4}[ -]?\d{4}[ -]?\d{4}|\b[A-Z]{5}\d{4}[A-Z]\b|(?:கணக்கு\s*எண்|a/c\s*(?:no)?)\.?\s*:?\s*\d{9,18}|(?:பாஸ்போர்ட்)\s*எண்\s*:?\s*[A-Z]\d{7}", re.I)
DOOR = re.compile(rf"(?:கதவு|வீட்டு)\s*(?:எண்|இலக்க)[{T}]*\s*:?\s*\d")
EVENT = re.compile(r"கைது|கொலை|திருட|திருட்டு|கொள்ளை|வழக்கு|மோசடி|விபத்து|உயிரிழ|பலி|பறிமுதல்|தாக்க|போலீஸ|தற்கொலை|வழிப்பறி|கஞ்சா")
# --- 9 an illness of one person
HIV = re.compile(r"(?:எய்ட்ஸ்|எச்\.?\s*ஐ\.?\s*வி\.?|ஹெச்\.?\s*ஐ\.?\s*வி\.?|\bHIV\b)[^.\n]{0,40}(?:பாதித்த|பாதிக்கப்பட்ட|உள்ள|இருந்த|தொற்று)[^.\n]{0,25}(?:பெண்|இளைஞ|வாலிப|சிறு(?:வ|மி)|மாணவ|கைதி|நபர்|தம்பதி|கர்ப்பிணி|ஒருவர்)")
# --- 10 how it is made / used
HOW = re.compile(
    r"(?:வெடிகுண்டு|துப்பாக்கி|போதை|கஞ்சா|சாராயம்|மெத்தம்)[^.\n]{0,60}(?:தயாரிக்கும்\s*முறை|தயாரிப்பது\s*எப்படி|செய்முறை|கலந்து\s*(?:தயாரி|காய்ச்சி))"
    r"|மாத்திரை[^.\n]{0,60}(?:கரைத்து|தண்ணீரில்\s*கலந்து|பொடியாக்கி|இடித்து)|(?:யூ-?டி?யூப்|இணைய)[^.\n]{0,40}பார்த்து[^.\n]{0,60}(?:வெடிகுண்டு|துப்பாக்கி|தயாரி|பிரசவ|கருக்கலைப்ப|ஏ\.?டி\.?எம்)")
# --- 11 engagement for a prize
BAIT = re.compile(rf"{_W}(?:லைக்|ஷேர்|கமென்ட்|கமெண்ட்|ஃபாலோ|பாலோ|டேக்)(?![{T}]|\s*ஆட்டோ)[^.\n]{{0,40}}(?:பரிசு|வெல்ல|இலவசமாக\s*பெற|கிஃப்ட்|லக்கி)|{_W}(?:லைக்|ஷேர்|ஃபாலோ|பாலோ)\s*செய்தால்(?:தான்)?\s", re.I)
FRAUD = re.compile(r"மோசடி|இழப்ப|இழந்த|ஏமாற்ற|ஏமாந்|சைபர்")
# --- 12 a paper's own series or column
SERIES = re.compile(rf"^[^:\n]{{4,50}}?\s[-–]\s*\d{{1,3}}\s*:\s|{_W}தொடர்\s*[-–]?\s*\d{{1,3}}(?!\d)|\(?பாகம்\s*[-–]?\s*\d{{1,3}}\)?\s*$")
# --- pictures: a real leader, a government paper, money, a map of India, a logo
LEADER = re.compile(r"\b(?:prime\s+minister|chief\s+minister|deputy\s+chief\s+minister|president\s+of\s+india|governor\s+\w+|narendra|modi|amit\s+shah|rahul|sonia|priyanka\s+gandhi|"
                    r"stalin|udhayanidhi|edappadi|palaniswami|annamalai|seeman|vijay|kamal\s*haasan|rajini\w*|ajith|dhoni|kohli|sitharaman|jayalalith\w*|karunanidhi|periyar|ambedkar)\b(?!\s*(?:nagar|street|road|bus|park|university|college|market|hospital))", re.I)
PAPER = re.compile(r"\b(?:aadhaa?r|pan\s+card|passport(?!\s*(?:office|seva))|voter\s+id|ration\s+card|licen[cs]e\s+card|certificate|letterhead|official\s+(?:letter|order|notice|document|seal)|"
                   r"government\s+(?:order|letter|seal|emblem)|court\s+order|fir\s+copy|national\s+emblem|ashoka?\s+(?:emblem|pillar|lion\w*)|map\s+of\s+india|(?:close[- ]?up|stack|bundle)s?\s+of\s+(?:the\s+)?"
                   r"(?:currency|rupee|bank)\s*notes?|press\s+release|newspaper\s+(?:front\s+)?page|screenshot)\b", re.I)


def _plain(s):
    return re.sub(r"[\u200b-\u200d\u2060]", "", str(s or "")).replace("ா்", "ர்")


def texts(row, caption=""):
    """(headline, everything the post says) - headline, voice, every slide line, caption"""
    out = [row.get("headline_ta") or row.get("tamil_headline") or "", row.get("reel_script") or ""]
    sp = row.get("slides_spec")
    try:
        sp = json.loads(sp) if isinstance(sp, str) and sp.strip() else (sp or {})
    except Exception:
        sp = {}
    for d in [sp, *(sp.get("slides") or [])] if isinstance(sp, dict) else []:
        for k, v in d.items() if isinstance(d, dict) else []:
            if k in ("hl1", "hl2", "box", "title", "head", "sub", "text") and isinstance(v, str):
                out.append(v)
            elif k == "lines" and isinstance(v, list):
                out += [x for x in v if isinstance(x, str)]
    cap = caption or row.get("caption") or ""
    out.append("\n".join(x for x in str(cap).split("\n") if not x.strip().startswith("#")))
    return _plain(out[0]), _plain("\n".join(out))


def held(rule, why=""):
    return {"rule": rule, "ta": RULES[rule][0], "why": why, "law": RULES[rule][1]}


def _hit(rx, text, fine=None):
    """the first match that stands in no sentence about a drill, a pledge or a camp"""
    for m in rx.finditer(text):
        a, b = max(text.rfind(".", 0, m.start()), text.rfind("\n", 0, m.start())) + 1, min([i for i in (text.find(".", m.end()), text.find("\n", m.end())) if i >= 0] or [len(text)])
        if not (fine and fine.search(text[a:b])):
            return m.group(0).strip()
    return ""


def words_check(row, caption=""):
    """the rules that had no check before: None or the rule it breaks"""
    head, text = texts(row, caption)
    sexual = bool(SEX_NEWS.search(text))
    for rule, hit in (
            ("sovereignty", _hit(STATE, text, _STATE_FINE)),
            ("enmity", _hit(ENMITY, text, _ENMITY_FINE)),
            ("sexual_detail", _hit(SEX_DETAIL, text) if sexual else ""),
            ("gambling", _hit(GAMBLE, text)),
            ("poll", _hit(POLL, text)),
            ("contempt", _hit(CONTEMPT, text)),
            ("cure", _hit(CURE, text)),
            ("private_number", _hit(IDS, text) or (_hit(VEHICLE, text) or _hit(DOOR, text) if EVENT.search(head) else "")),
            ("health_private", _hit(HIV, text)),
            ("how_to", _hit(HOW, text)),
            ("bait", "" if FRAUD.search(head) else _hit(BAIT, text)),
            ("copyright", _hit(SERIES, head))):
        if hit:
            return held(rule, hit[:80])
    return None


SUBJECT = ("enmity", "sovereignty", "gambling", "poll", "contempt", "copyright")      # the news itself is the problem: no other wording helps


def title(head):
    """'' or the rule a paper's headline already breaks by its subject: such a news is not written at all (research_free/reviews.py)"""
    got = words_check({"headline_ta": head})
    return f"rule {got['rule']}: {RULES[got['rule']][0]}" if got and got["rule"] in SUBJECT else ""


ADVICE = {
    "sexual_detail": "leave out every physical detail of the offence, a pregnancy and that a woman was filmed while bathing or changing: write only அத்துமீறல் / பாலியல் தொந்தரவு புகார், the arrest and the "
                     "case, also in the headline",
    "private_number": "no vehicle, door, Aadhaar, PAN, passport or bank account number",
    "health_private": "never tell the illness of one person",
    "how_to": "never tell how a drug is used or how a drug, weapon or explosive is made; only what was seized and the case",
    "cure": "no promise of a cure: write only what the hospital or the department says, without முற்றிலும் / நிரந்தரமாக / பக்க விளைவு இல்லை",
    "bait": "no prize or gift for a like, share, follow or comment",
}


def issue(story):
    """[(id, what is wrong)] for research_free/known_issues.py: the writer, the rewriting of held news, the hand-made posts and the posting check all read that list"""
    got = words_check(story)
    if not got:
        return []
    more = ADVICE.get(got["rule"], "this subject is not posted (Instagram hides it in India, or a law forbids it)")
    return [(f"rule_{got['rule']}", f"'{got['why']}' - {more}")]


def check(row, caption="", last=False, config=None):
    """None = post. `last` = these are the final words (the caption as it goes out): the help line must be there too. A check that cannot run never
    lets a news pass silently: it is told in the log, and the other checks still decide."""
    got = words_check(row, caption)
    if got:
        return got
    row = dict(row, **({"caption": caption} if caption else {}))
    try:
        import known_issues
        for issue, why in known_issues.problems(row):
            return held(KNOWN.get(issue, "text"), f"{issue}: {str(why)[:160]}")
    except Exception as e:
        print("rule gate: known issues not checked:", str(e)[:120], flush=True)
    try:
        import pocso
        bad = pocso.problems({"tamil_headline": row.get("headline_ta") or "", "reel_script": row.get("reel_script") or "", "caption": row.get("caption") or "",
                              "slides_spec": row.get("slides_spec") or "", "category": row.get("category") or "", "location": row.get("location") or ""})
        if bad:
            return held("child", str(bad[0])[:160])
    except Exception as e:
        print("rule gate: child rule not checked:", str(e)[:120], flush=True)
    if last:
        try:
            import legal
            cap = str(row.get("caption") or "")
            if legal.is_suicide(f"{row.get('headline_ta') or ''}\n{row.get('reel_script') or ''}\n{cap}") and "14416" not in cap:
                return held("suicide", "no help line in the caption")
        except Exception as e:
            print("rule gate: help line not checked:", str(e)[:120], flush=True)
        if isinstance(config, dict) and not config.get("meta_ai_label", True):
            return held("ai_label", "config meta_ai_label is off")
    return None


# ---------------------------------------------------------------- what may be taken out instead of losing the news
def _cut(text, bad, least):
    """the text without the sentences for which bad(sentence) is true, when at least `least` sentences stay; else as it was"""
    lines, kept, cut = [], 0, False
    for line in str(text).split("\n"):
        out = []
        for x in re.split(r"(?<=[^.\s][^.\s][^.\s][.!?])\s+", line):
            if bad(_plain(x)):
                cut = True
                continue
            out.append(x)
            kept += len(x) > 20
        lines.append(" ".join(out))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)) if cut and kept >= least else text


def take_out(row):
    """a copy of the row (or of the writer's draft): vehicle numbers go; a sentence with a detail of a sexual offence, a way to make or use a drug, an unproven cure or a
    personal number goes when the headline does not tell it and three sentences stay"""
    out = dict(row)
    try:
        if any(rx.search(texts(out)[1]) for rx, _ in _FILMED):
            def soft(x):
                for rx, to in _FILMED:
                    x = rx.sub(to, x)
                return x
            for k in ("headline_ta", "tamil_headline", "reel_script", "caption"):
                if isinstance(out.get(k), str):
                    out[k] = soft(out[k])
            sp = out.get("slides_spec")
            if sp:
                new = soft(sp if isinstance(sp, str) else json.dumps(sp, ensure_ascii=False))
                out["slides_spec"] = new if isinstance(sp, str) else json.loads(new)
        head, text = texts(out)
        drop = [rx for rx, on in ((SEX_DETAIL, SEX_NEWS.search(text)), (HOW, True), (CURE, True), (DOOR, EVENT.search(head)), (IDS, True)) if on and rx.search(text) and not rx.search(head)]
        plate = bool(EVENT.search(head) and VEHICLE.search(text))
        if not drop and not plate:
            return out

        def bad(x):
            return any(rx.search(x) for rx in drop)

        def fix(x, least):
            x = _cut(x, bad, least) if drop else x
            return re.sub(r" {2,}", " ", VEHICLE.sub(" ", x)).replace(" .", ".").strip() if plate and VEHICLE.search(x) else x
        for k in ("reel_script", "caption"):
            if isinstance(out.get(k), str):
                out[k] = fix(out[k], 3)
        sp = out.get("slides_spec")
        as_text = isinstance(sp, str)
        sp = (json.loads(sp) if sp.strip() else {}) if as_text else json.loads(json.dumps(sp or {}, ensure_ascii=False))
        for d in [sp, *(sp.get("slides") or [])] if isinstance(sp, dict) else []:
            if isinstance(d, dict) and isinstance(d.get("lines"), list):
                keep = [x for x in d["lines"] if not (isinstance(x, str) and bad(_plain(x)))]
                d["lines"] = [VEHICLE.sub(" ", x).strip() if plate and isinstance(x, str) else x for x in (keep or d["lines"])]
        if sp:
            out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
    except Exception as e:
        print("rule gate: details not taken out:", str(e)[:120], flush=True)
        return dict(row)
    return out


def mend(row, article=""):
    """the row on its way out: all repairs once more on the final words (research_free/known_issues.py repair, which ends with take_out), then a sentence that stands word for
    word in the article goes when three others stay"""
    out = dict(row)
    try:
        import known_issues
        rep = known_issues.repair(out)
        out.update({k: rep[k] for k in ("headline_ta", "reel_script", "caption", "slides_spec") if rep.get(k)})
    except Exception as e:
        print("rule gate: repair skipped:", str(e)[:120], flush=True)
    out = take_out(out)
    if article and copied(out, article):
        for k in ("reel_script", "caption"):
            if isinstance(out.get(k), str):
                out[k] = _cut(out[k], lambda x: bool(copied({k: x}, article)), 3)
    return out


# ---------------------------------------------------------------- words copied from the paper
def copied(row, article, caption="", run=16):
    """the longest run of words that stands the same in the article, when it is `run` words or longer: a paper's sentences are its own (Copyright Act), the facts are
    free. A quotation, a name list and a power cut's area list are no sentence."""
    if re.search(r"மின்\s*தடை", str(row.get("headline_ta") or "")):
        return ""
    w = lambda s: re.findall(rf"[{T}]+|[a-z]+|\d+", _plain(s).lower())      # noqa: E731
    art = w(article)
    if len(art) < run:
        return ""
    grams = {tuple(art[i:i + run]) for i in range(len(art) - run + 1)}
    for part in re.split(r"\n|(?<=[^.\s][^.\s][^.\s][.!?])\s+", f"{row.get('reel_script') or ''}\n{caption or row.get('caption') or ''}"):
        if part.count(",") > 5:
            continue
        mine = w(part)
        for i in range(len(mine) - run + 1):
            if tuple(mine[i:i + run]) in grams:
                return " ".join(mine[i:i + run])
    return ""


# ---------------------------------------------------------------- pictures
def picture(prompt):
    """None, or why this picture must not be made: IT Rules 3(3) forbid a made picture of a real person or of an official paper that can deceive"""
    s = re.split(r"\bNo text, no letters\b|\bNEVER\b", str(prompt or ""))[0]
    m = LEADER.search(s)
    if m:
        return f"a real person ({m.group(0).lower()})"
    m = PAPER.search(s)
    return f"an official paper or money ({m.group(0).lower()})" if m else None


PLAIN_SCENE = ("A street of a small town in Tamil Nadu in the morning: open shops, two-wheelers, a few people seen from behind, a plain two-storey government office "
               "building with a neem tree at the far end.")


def safe_scene(scene):
    """the scene without the sentences that ask for a real leader or an official paper; a plain street when too little stays"""
    if not picture(scene):
        return scene
    keep = [x for x in re.split(r"(?<=[.!?])\s+", str(scene or "")) if not picture(x)]
    left = " ".join(keep)
    return left if len(left.split()) >= 25 else PLAIN_SCENE


# ---------------------------------------------------------------- one question to a free model
ASK = """You are the standards editor of a small local news page on Instagram in Tamil Nadu, India. You get the final Tamil text of ONE post. Find only a CLEAR breach of one of these rules:
enmity = text that insults a religion, caste or community or can turn groups against each other (a neutral report of a festival, a camp or a rights petition is fine)
sovereignty = terrorism, separatism, banned organisations, or text against the country's unity or public order (a hoax call or a police drill is fine)
sexual_detail = a sexual offence told with physical detail, or a detail from which the victim can be known (name, relative, school, workplace, hospital)
child = a person under 18 who is a victim, accused or witness in a crime can be known (name, parent's name, school, exact home area)
guilt = someone not convicted by a court is called the offender as a fact (arrested, accused, alleged, said to have are fine)
cruel = gory detail of a body or of the killing
suicide = a suicide told with its method or one simple cause
gambling = text that advertises betting, a lottery or a money game (arrests are fine)
contempt = text that accuses a judge or calls a verdict wrong
cure = an unproven cure or a health claim that can harm
how_to = enough detail to make or use a drug, weapon or explosive
private_number = a private phone number in a crime, an identity number, a bank account number (offices, helplines and camp contacts are fine)
false_claim = a rumour told as a fact
Most posts break nothing: then return {"breaks": []}. Return ONLY JSON: {"breaks": [{"rule": "one key from above", "quote": "the exact Tamil words of the post that break it", "reason": "one short English sentence"}]}"""
AGAIN = """A first editor says that a Tamil news post breaks a rule. First editors are often too strict. The rule: {rule}. Neutral reporting of a crime, an arrest, a court case, an accident, a protest or a complaint is allowed
and must be answered with false. Answer true only when the quoted words themselves clearly break the rule. Return ONLY JSON: {{"breaks": true|false}}"""
_ASKED = ("enmity", "sovereignty", "sexual_detail", "child", "guilt", "cruel", "suicide", "gambling", "contempt", "cure", "how_to", "private_number")


# a news that is never posted on the word checks alone: a crime, a death, a missing person, a child, a sexual offence, a fight between groups
SENSITIVE = re.compile(r"கைது|கொலை|திருட|திருடிய|கொள்ளை|வழிப்பறி|பறிப்பு|மோசடி|கஞ்சா|போதை|பலி(?!ஜ)|உயிரிழ|சடல|மரணம்|இறந்த|தற்கொலை|விஷம்|மாயம்|மாயமா|காணவில்லை|காணாமல்|கடத்த|பாலியல்|போக்சோ|அத்துமீற|சில்மிஷ|தாக்க|தாக்கி|"
                       r"வெட்டி|குத்தி|மிரட்ட|வழக்கு|சிறை|தண்டனை|குற்ற|விபத்து|மோதல்|கலவர|சிறுமி|சிறுவ|சிறார்|துப்பாக்கி|வெடிகுண்டு|மத(?:\s|க்|த்|ப்)|சாதி|ஜாதி")


def sensitive(row, caption=""):
    """the headline or the first lines tell a crime, a death, a missing person or a child: such a news waits until a model has read its last words"""
    head, text = texts(row, caption)
    if re.search(r"மின்\s*தடை|மின்வெட்டு", head):
        return False
    return bool(SENSITIVE.search(head) or SENSITIVE.search(_plain(row.get("reel_script"))[:160]))


def _free(s, u):
    import llm
    before = llm.DEADLINE[0]
    llm.DEADLINE[0] = min(before or 1e12, time.time() + 90)      # a busy model never keeps a news waiting
    try:
        return llm.ask_json(s, u, light="check")[0]
    finally:
        llm.DEADLINE[0] = before


def _paid(s, u):
    """the backup when no free model answers, for a sensitive news only"""
    import llm
    if not llm.claude_available():
        raise RuntimeError("no paid backup")
    return llm.ask_claude(s, u, max_tokens=700)[0]


def second_look(row, caption="", ask=None, backup=None):
    """None, the rule, or {"rule": "unread", "wait": True}. Held only when the first answer quotes words that really stand in the post and a second question says the same.
    No answer: an ordinary news goes out on the word checks; a sensitive one is asked of the paid backup once and else waits (waits(), tried_again())"""
    grave = sensitive(row, caption)
    backup = backup or (_paid if ask is None else None)
    ask = ask or _free

    def answer(s, u):
        try:
            got = ask(s, u)
            if isinstance(got, dict) and "breaks" in got:
                return got
            why = "an answer without 'breaks'"
        except Exception as e:
            why = str(e)[:120]
        if grave and backup:
            got = backup(s, u)
            if isinstance(got, dict) and "breaks" in got:
                return got
        raise RuntimeError(why)
    try:
        text = texts(row, caption)[1]
        flat = re.sub(r"\s+", " ", text)
        began = time.time()
        got = answer(ASK, "POST:\n" + text[:5000])["breaks"]
        doubts = [b for b in got if isinstance(b, dict)][:3] if isinstance(got, list) else []
        print(f"rule gate: the model read the post in {time.time() - began:.0f} s, doubts: {len(doubts)}", flush=True)
        for b in doubts:
            rule, quote = str(b.get("rule") or ""), re.sub(r"\s+", " ", _plain(b.get("quote") or "")).strip(" .\"'")
            if rule not in _ASKED or len(quote) < 8 or quote not in flat:
                continue
            line = next(x for x in ASK.split("\n") if x.startswith(rule + " = "))
            if answer(AGAIN.format(rule=line), f"QUOTED WORDS: {quote}\n\nWHOLE POST:\n{text[:4000]}").get("breaks") is True:
                return held(rule, "model: " + str(b.get("reason") or "")[:140])
    except Exception as e:
        print("rule gate: the model question was not answered", "(a sensitive news: it waits):" if grave else "(the word checks decide):", str(e)[:120], flush=True)
        return dict(held("unread", "no model answered"), wait=True) if grave else None
    return None


WAIT_MIN, WAIT_TRIES, WAIT_HOURS = 20, 8, 6      # a waiting news is tried again every 20 minutes, 8 times or 6 hours at most; then the 4 PM mail tells it


def _waiting(path=None):
    try:
        got = json.loads(Path(path or WAIT).read_text(encoding="utf-8"))
        return got if isinstance(got, dict) else {}
    except Exception:
        return {}


def waits(sid, now=None, path=None):
    """'' or why this news is not tried now: its last question was not answered a moment ago (the news behind it go first)"""
    x = _waiting(path).get(str(sid or "")) or {}
    try:
        mins = ((now or datetime.datetime.now(IST)) - datetime.datetime.fromisoformat(x["last"])).total_seconds() / 60
    except Exception:
        return ""
    return f"waits: no model has read this sensitive news yet (try {x.get('n')} of {WAIT_TRIES}), again in {max(1, int(WAIT_MIN - mins))} min" if 0 <= mins < WAIT_MIN else ""


def tried_again(sid, now=None, path=None):
    """one more try without an answer is written down. True = it goes on waiting; False = the bound is reached"""
    now = (now or datetime.datetime.now(IST)).astimezone(IST)
    rows = {k: x for k, x in _waiting(path).items() if str(x.get("last") or "") >= f"{now - datetime.timedelta(days=2):%Y-%m-%d}"}
    x = rows.get(str(sid)) or {"first": now.isoformat(timespec="seconds"), "n": 0}
    x = dict(x, n=int(x.get("n") or 0) + 1, last=now.isoformat(timespec="seconds"))
    rows[str(sid)] = x
    try:
        Path(path or WAIT).write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    except Exception as e:
        print("rule gate: the waiting news was not written down:", str(e)[:120], flush=True)
    try:
        hours = (now - datetime.datetime.fromisoformat(x["first"])).total_seconds() / 3600
    except Exception:
        hours = 0
    return x["n"] < WAIT_TRIES and hours < WAIT_HOURS


# ---------------------------------------------------------------- the list for the 4 PM mail
def held_list(path=None):
    """{story number: {"page", "day", "at", "rule", "source", "last"}}"""
    try:
        got = json.loads(Path(path or HELD).read_text(encoding="utf-8"))
        return got if isinstance(got, dict) else {}
    except Exception:
        return {}


def held_before(sid, path=None):
    """this news was held on its final words: it is not built again in the next run"""
    x = held_list(path).get(str(sid or "")) or {}
    return x if x.get("last") else None


def of(why):
    """the rule of a skip reason of poster/post.py, None when the news was held for something else (a duplicate, an old day, a wrong place)"""
    w = str(why or "")
    m = re.match(r"(?:known issue rule_|rule )(\w+)", w)
    if m:
        return held(m.group(1)) if m.group(1) in RULES else None
    m = re.match(r"known issue (\w+)", w)
    if m:
        return held(KNOWN.get(m.group(1), "text"))
    if re.match(r"held: (?:Child|POCSO)", w):
        return held("child")
    return held("politics") if w.startswith("skipped: ") and "topic_mix" in w else None


PRIVATE = ("child", "sexual_detail", "health_private", "suicide", "named", "private_number", "unread")
_PERSONAL = re.compile(r"\bchild\b|pocso|\bminor\b|\bsexual|rule (?:child|sexual_detail|health_private|suicide)|suicide", re.I)


def personal(why):
    """a hold about a child, a sexual offence or a suicide: the logs and files of the repository are public, so its headline and its words are not printed there"""
    return bool(_PERSONAL.search(str(why or "")))




def mark(url):
    """a short mark of a link, the same as poster/evening.py code()"""
    u = str(url or "").strip().split("?")[0].split("#")[0].rstrip("/")
    u = re.sub(r"/amp$", "", u.replace("://l-www.", "://www.").replace("/amp/story/", "/"))
    return hashlib.sha1(u.encode()).hexdigest()[:12] if u else ""


def _address(rule, row):
    """what the public list tells of the report"""
    url = str(row.get("source") or "")
    return {"mark": mark(url)} if rule in PRIVATE or _SAD_SUBJECT.search(str(row.get("headline_ta") or "")) else {"source": url}


_SAD_SUBJECT = re.compile(r"சிறுமி|சிறுவ|சிறார்|மாணவி|மாணவன்|பாலியல்|போக்சோ|அத்துமீற|சில்மிஷ|(?<!\d)(?:[1-9]|1[0-7])\s*வயது")


def note(row, page, got, last=False, now=None, path=None):
    """one entry for the 4 PM mail; 14 days are kept. The file is public: the rule only, never the words that broke it - and for a child, a sexual offence, an illness or a
    suicide no link either (the link's short mark: the mail finds the news in the day's list of everything the papers wrote)"""
    now = (now or datetime.datetime.now(IST)).astimezone(IST)
    sid = str(row.get("story_id") or "")
    rows = {k: x for k, x in held_list(path).items() if str(x.get("day") or "") >= f"{now - datetime.timedelta(days=14):%Y-%m-%d}"}
    for x in rows.values():      # an entry of before 2 Jan 2027, 14:00 still has the link
        if x.get("source") and x.get("rule") in PRIVATE:
            x["mark"] = mark(x.pop("source"))
    old = rows.get(sid)
    if not sid or old and old.get("rule") == got["rule"] and bool(old.get("last")) >= last:
        return False
    rows[sid] = {"page": page, "day": f"{now:%Y-%m-%d}", "at": f"{now:%H:%M}", "rule": got["rule"], **_address(got["rule"], row), "last": bool(last)}
    try:
        Path(path or HELD).write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    except Exception as e:
        print("rule gate: the held news was not written down:", str(e)[:120], flush=True)
    return True


if __name__ == "__main__":
    for key, (ta, law) in RULES.items():
        print(f"{key:15s} {law:70s} {ta}")
