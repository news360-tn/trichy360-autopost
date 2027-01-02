"""owner 13 Dec ("viral Instagram reels news pattern" - content, caption and hashtags, not the reel look; the same file on all 7 pages).

Instagram pushes a reel to non-followers by watch time and SENDS PER REACH (a DM share counts several times a like). Our own 3,594
final reels of the 7 pages (reach 200+, 13 Dec) say the same: shares/reach correlates 0.65 with views; a digit in the first line
1.26 vs 0.79 per 1,000 reached (median), a share prompt in the caption 1.38 vs 1.03, a first line of 8+ words 1.09 vs 0.52;
crime 6.6, accident 2.9, power cut 2.7, jobs 1.9 per 1,000 against 0.0 for politics / weather / temples. Kovai / Salem Minnal's
most shared reels carry the specific number ("250 கிராம் கஞ்சா", "11 பகுதிகளில்") and tell people who to send it to.

  * headline_problems(): a SOFT writer check - the headline uses a vague word (பல்வேறு, பலர், ஆயுதங்கள், பொருட்கள் ...) while the
    article names the specifics (a number with its unit, the items). The writer gets one more try; it never holds a story.
  * apply(): after the writer (and again when the story is filed) - a TARGETED send line naming who to send the news to, by topic,
    before the follow sentence of the voice (only when it still fits the 40-60 s) and as the 📢 line of the caption; a 🔖 save line
    when the caption holds contact numbers / deadlines / eligibility; a 🔔 follow-up line only for a story that is still going on
    (accused absconding, search on, decision awaited, victim in treatment); the caption's key lines moved to the top
    (headline, 📌 what it means for you, 🗓️ 🕘 📍 📞 facts, 💡 tip, 🔖, 📢, 🔔) with the full 📰 block and the footer after them.
    Power cuts are left to research_free/cutshare.py. Death / suicide / murder / sexual-offence news gets no send line.
  * for_check(): the story without these lines (they are not claims) for the fact checks.

Nothing here adds a fact: every line is a fixed sentence chosen by the topic words already in the story. Never raises."""
import datetime
import hashlib
import json
import re

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
PREFIX = "headline specifics:"      # a SOFT writer problem: counted on the first free try only (run.py), never holds a story
SOFT_TRIES = 1

VAGUE = ("பல்வேறு", "பலர்", "சிலர்", "ஆயுதங்கள்", "பொருட்கள்", "பல பொருட்கள்", "போதைப்பொருட்கள்")
UNIT = (r"கிராம்|கிலோ|கி\.கி|டன்|லிட்டர்|பவுன்|சவரன்|பேர்|பேரை|பேருக்கு|பேரிடம்|நபர்|மாணவ\S*|யானை\S*|மாடு\S*|ஆடு\S*|கடை\S*|வீடு\S*|வீடுகள்|"
        r"வாகன\S*|பைக்\S*|லாரி\S*|பாட்டில்\S*|மூட்டை\S*|செல்போன்\S*|கார்\S*|பணியிட\S*|காலிப்பணி\S*|கோடி|லட்சம்|ஆயிரம்")
SPECIFIC_NUM = re.compile(r"(?:ரூ\.?\s?\d[\d,.]*\s*(?:கோடி|லட்சம்|ஆயிரம்)?|\d[\d,.]*\s*(?:" + UNIT + r"))")
ITEMS = ("அரிவாள்", "கத்தி", "துப்பாக்கி", "கஞ்சா", "குட்கா", "புகையிலை", "மது பாட்டில்", "நகை", "தங்க நகை", "வெள்ளி", "செல்போன்",
         "லேப்டாப்", "பைக்", "கார்", "லாரி", "மணல்", "ரேஷன் அரிசி", "போதை மாத்திரை", "கள்ளச்சாராயம்")

DEATH = re.compile(r"உயிரிழ|பலி|கொலை|தற்கொலை|சடலம்|மரணம்|இறந்|காலமான|போக்சோ|பாலியல்|பலாத்கார|சிறுமி")
_FAR = r"(?:\s+\S+){0,2}?\s+"      # the two words may stand up to two words apart
# owner 29 Dec (one week read, 141 send lines, about a quarter did not fit their news: "பெற்றோருக்கு அனுப்புங்கள்" under a copra auction's holiday,
# "முதியவர்கள் ... குடும்பத்தினருக்கு" under a nurses' protest, "வெளியூர் செல்லும்" under the lecture 'அருள்மழை', "பயன்பெறக்கூடிய" under a ration-rice
# arrest): one word is no topic. The words must say what the reader can DO with the news, and NOT holds what the topic is never about.
ARREST = re.compile(r"கைது|பறிமுதல்|கடத்தல்|கடத்திய|தாக்கு|தாக்கி|வெட்டி|வெட்டு|கத்தி|மோதல்|வழக்கு|லஞ்ச|சிறை|தகராறு|மிரட்ட|குண்டர்|பதுக்க|மாயம்|போக்சோ")
DEMAND_ = re.compile(r"ஆர்ப்பாட்ட|போராட்ட|மறியல்|முற்றுகை|கோரிக்கை|கோரி(?=\W|$)|வலியுறுத்|மனு(?=\W|$)|மனுக்கள்|தர்ணா|உண்ணாவிரத|கண்டன|கண்டித்து|புகார்|அவதி|எதிர்ப்பு|புறக்கணி|குற்றச்சாட்டு|எதிர்பார்ப்பு|சம்பளம்\s+(?:\S+\s+)?(?:வழங்க|இல்ல|கிடைக்க|தர)")
_ROAD = r"பைக்|லாரி|கார்|பஸ்|பேருந்து|வேன்|ஆட்டோ|டூ\s*வீலர்|டூவீலர்|இருசக்கர|வாகன|மொபட்|மொபெட்|டிராக்டர்|சாலை|ரோடு|நெடுஞ்சாலை|டிப்பர்|ஸ்கூட்டர்|பாதயாத்திரை|ஆம்புலன்ஸ்"
_CALM = (ARREST, DEMAND_)
TOPICS = (      # (topic, words, what it is never about) - the first match wins; a death story gets no line unless it is a road accident
    ("scam", re.compile(r"மோசடி|ஏமாற்|போலி(?=\s*(?:வேலை|இணைய|செயலி|நிறுவன|அழைப்பு|டாக்டர்|மருத்துவ|ஆவண|பத்திர|நகை|ரூபாய்|நோட்டு))|சைபர்|ஆன்லைன் லாட்டரி|லாட்டரி|ஓடிபி|OTP|டிஜிட்டல் (?:கைது|அரெஸ்ட்)"),
     (re.compile(r"கொலை|ஆர்ப்பாட்ட|போராட்ட|எம்\.?எல்\.?ஏ|தேர்தல்|மருத்துவமனை வளாக|கிரானைட்|டைல்ஸ்|நிர்வாகி|சொத்து"),)),
    ("jobs", re.compile(r"வேலைவாய்ப்பு|வேலை வாய்ப்பு|காலிப்பணி|ஆட்சேர்ப்பு|நேர்முகத் தேர்வு|நேர்காணல்|(?:பணிக்கு|பணிகளுக்கு|பணியிடங்களுக்கு|பணியிடத்திற்கு)" + _FAR + r"?விண்ணப்ப"), _CALM + (re.compile(r"பங்கேற்பு|நிறைவு|நடைபெற்றது|நடந்தது"),)),
    ("exam", re.compile(r"தேர்வு முடிவு|பொதுத்தேர்வு|தேர்வு அட்டவணை|ஹால் டிக்கெட்|நுழைவுத் தேர்வு|தேர்வுக்கு|தேர்வு எழுத"), _CALM),
    ("accident", re.compile(rf"(?:{_ROAD}).*(?:விபத்|(?<![\u0B80-\u0BFF])மோத|கவிழ்ந்)|(?:விபத்|(?<![\u0B80-\u0BFF])மோத|கவிழ்ந்).*(?:{_ROAD})|சாலை விபத்"),
     (re.compile(r"தீ\s*விபத்|தீப்பிடி|தீப்பற்றி|ரேக்ளா|பந்தய|போட்டி|பட்டாசு|வெடி|கட்டட|கட்டிட|இருதரப்ப|கோஷ்டி|கும்பல்|ரயில்|விமான|வழக்கு|தீர்ப்பு|இழப்பீடு|நிவாரண|யானை"),)),
    ("wildlife", re.compile(r"காட்டு யானை|ஊருக்குள் புகுந்த|(?:சிறுத்தை|புலி|கரடி|யானை|யானைகள்)" + r"(?:\s+\S+){0,2}?\s+(?:நடமாட்ட|உலா|பீதி|அச்ச|தாக்க)"), (re.compile(r"வழக்கு|கணக்கெடுப்பு|முகாம்"),)),
    ("train", re.compile(r"(?:ரயில்|ரெயில்|வந்தே பாரத்|எக்ஸ்பிரஸ்)\S*(?:\s+\S+){0,6}?\s+(?:ரத்து|இயக்க|நின்று|நிற்கும்|நிறுத்தம்|நேர மாற்ற|நேரம் மாற்ற|நீட்டிப்பு|சேவை|தாமத|முன்பதிவு|மாற்று வழி|வழித்தட)|சிறப்பு (?:ரயில்|ரெயில்)"),      # 2 Jan: a train has no road
     _CALM + (re.compile(r"விபத்|(?<![\u0B80-\u0BFF])மோதி|தண்டவாள|கோரிக்கை|வலியுறுத்த|பலி(?=\W|$)|உயிரிழ"),)),
    ("traffic", re.compile(r"போக்குவரத்து மாற்ற|மாற்றுப்பாதை|மாற்றுப் பாதை|சாலை மூடல்|சிறப்பு (?:பஸ்|பேருந்து)|பேருந்து சேவை|பஸ் சேவை"), _CALM + (re.compile(r"ரயில்|ரெயில்"),)),
    ("weather", re.compile(r"கனமழை|வானிலை|புயல்|பனிமூட்ட|வெள்ளப்பெருக்|வெள்ள (?:அபாய|எச்சரிக்கை)|மழை(?:க்கு)?(?:\s+\S+)?\s+(?:எச்சரிக்கை|வாய்ப்பு|பெய்|நீடி|தொடர|கொட்டி|வெளுத்து)"),
     _CALM + (re.compile(r"அருள்\s*மழை|சொற்பொழிவு|விழா|யாக|வேண்டி|பூஜை|வழிபாடு|நிதி|நிவாரண|பாசன|சாகுபடி|பயிர்"),)),
    ("health", re.compile(r"மருத்துவ முகாம்|டெங்கு|காய்ச்சல்|தடுப்பூசி|சொட்டு மருந்து|இலவச (?:\S+\s+)?(?:சிகிச்சை|பரிசோதனை)|கண் (?:பரிசோதனை|சிகிச்சை)|(?:புற்றுநோய்|ரத்த|இருதய)\S* பரிசோதனை"), _CALM + (re.compile(r"நடைபெற்றது|நடந்தது"),)),
    ("school", re.compile(r"(?:பள்ளி|கல்லூரி|மாணவ)\S*(?:\s+\S+){0,4}?\s+(?:விடுமுறை|சேர்க்கை|உதவித்தொகை|கட்டண|பயிற்சி|அறிவிப்பு)|பள்ளிகள்\S* திறப்பு|அரையாண்டு\S*(?:\s+\S+){0,5}?\s+விடுமுறை|(?:விடுமுறை|சேர்க்கை|உதவித்தொகை|கட்டண)\S*(?:\s+\S+){0,4}?\s+(?:பள்ளி|கல்லூரி|மாணவ)"),
     _CALM + (re.compile(r"விவசாயி|கருத்தரங்க|கட்டட|கட்டிட|பூமி\s*பூஜை|முன்னாள் மாணவ|கொண்டாட்ட|விழா|பயணிகள்|ஸ்டாண்ட"),)),
    ("theft", re.compile(r"(?:வீடு|வீட்டி|வீட்டு|நகை|செயின்|சங்கிலி|பூட்டை|பைக்|மொபைல்|செல்போன்|டூவீலர்|பவுன்|சவரன்)\S*(?:\s+\S+){0,5}?\s+(?:திருட்|திருடி|திருடு|கொள்ளை|வழிப்பறி|பறிப்பு|பறித்த|கைவரிசை)|செயின் பறி|நகை பறி|வழிப்பறி"),
     (DEMAND_, re.compile(r"கோயில்|கோவில்|உண்டியல்|ஆடு|மாடு|தேங்காய்|மணல்|மண்|மின்சார|கேபிள்|வயர்|நிறுவன|மில்|தீர்ப்பு|ஆண்டு சிறை"))),
    ("scheme", re.compile(r"சிறப்பு முகாம்|குறைதீர்\S* (?:கூட்டம்|முகாம்|நாள்)|ஆதார் முகாம்|மானியம்|மானிய\S* (?:பெற|விண்ணப்ப)|உதவித்தொகை|கடனுதவி|கடன் (?:மேளா|முகாம்)|விண்ணப்பிக்க|விண்ணப்பங்கள் வரவேற்|விண்ணப்பிக்கலாம்|கடைசி நாள்|விண்ணப்ப\S*(?:\s+\S+){0,3}?\s+அவகாசம்|பட்டா (?:மாறுதல்|முகாம்)|இலவச (?:\S+\s+)?பயிற்சி"),
     _CALM + (re.compile(r"மனுக்கள்|பெறப்பட்ட|நடந்தது|நடைபெற்றது|ஜல்லிக்கட்டு|ஏலம்|பார்(?=\W|$)|டாஸ்மாக்|தூக்கி"),)),
    ("water", re.compile(r"(?:குடிநீர்|தண்ணீர்)\s+(?:\S+\s+){0,2}?(?:விநியோக|நிறுத்த|வராது|வழங்கப்படாது|ரத்து|தட்டுப்பாடு\s+தீர)"), _CALM),
)
SEND = {      # owner 13 Dec: who to send it to - several wordings per topic, turned by the day so they are never the same day after day
    "scam": ["இந்த மோசடி பற்றி உங்கள் குடும்பத்தினர் அனைவருக்கும் எச்சரிக்கையாக அனுப்புங்கள்.",
             "உங்கள் பெற்றோர், நண்பர்கள் ஏமாறாமல் இருக்க இந்த தகவலை அவர்களுக்கு அனுப்புங்கள்.",
             "இப்படி ஏமாறக்கூடாது என்று உங்கள் வீட்டில் உள்ள அனைவருக்கும் இதை அனுப்புங்கள்."],
    "jobs": ["வேலை தேடும் உங்கள் நண்பர்களுக்கு இந்த தகவலை அனுப்புங்கள்.",
             "வேலை தேடிக்கொண்டிருக்கும் உங்கள் உறவினர்களுக்கு இதை உடனே அனுப்புங்கள்.",
             "இந்த வாய்ப்பு தேவைப்படும் இளைஞர்களுக்கு இந்த தகவலை அனுப்புங்கள்."],
    "exam": ["தேர்வு எழுதும் உங்கள் நண்பர்களுக்கு இந்த தகவலை அனுப்புங்கள்.",
             "தேர்வுக்குத் தயாராகும் மாணவர்களுக்கு இந்த தகவலை அனுப்புங்கள்.",
             "தேர்வு எழுதும் பிள்ளைகளின் பெற்றோருக்கு இந்த தகவலை அனுப்புங்கள்."],
    "accident": ["அந்த வழியாகச் செல்லும் உங்கள் நண்பர்கள் கவனமாகச் செல்ல இந்த தகவலை அனுப்புங்கள்.",
                 "தினமும் அந்தச் சாலையில் பயணிப்பவர்களுக்கு, கவனமாக இருக்க இதை அனுப்புங்கள்.",
                 "அந்தப் பகுதியில் வாகனம் ஓட்டும் உங்கள் உறவினர்களுக்கு இந்த தகவலை அனுப்புங்கள்."],
    "traffic": ["அந்த வழியாகப் பயணம் செய்யும் உங்கள் நண்பர்களுக்கு இந்த தகவலை அனுப்புங்கள்.",
                "தினமும் அந்தச் சாலையில் பயணிப்பவர்களுக்கு இதை முன்கூட்டியே அனுப்புங்கள்.",
                "அந்த வழியில் வேலைக்குச் செல்லும் உங்கள் உறவினர்களுக்கு இந்த தகவலை அனுப்புங்கள்."],
    "train": ["ரயிலில் வெளியூர் செல்லும் உங்கள் நண்பர்களுக்கு இந்த தகவலை அனுப்புங்கள்.",
              "இந்த ரயில் தேவைப்படும் உங்கள் உறவினர்களுக்கு இதை முன்கூட்டியே அனுப்புங்கள்.",
              "ரயில் பயணம் திட்டமிட்டுள்ள உங்கள் குடும்பத்தினருக்கு இந்த தகவலை அனுப்புங்கள்."],
    "weather": ["வெளியூர் செல்லும் உங்கள் குடும்பத்தினருக்கு இந்த தகவலை அனுப்புங்கள்.",
                "பயணம் திட்டமிட்டுள்ள உங்கள் நண்பர்களுக்கு இதை முன்கூட்டியே அனுப்புங்கள்.",
                "விவசாயிகள், வெளியூர் பயணிகளுக்கு இந்த தகவலை அனுப்புங்கள்."],
    "health": ["முதியவர்கள் உள்ள உங்கள் குடும்பத்தினருக்கு இந்த தகவலை அனுப்புங்கள்.",
               "இந்த தகவல் தேவைப்படும் உங்கள் உறவினர்களுக்கு இதை அனுப்புங்கள்.",
               "உங்கள் வீட்டுப் பெரியவர்களுக்கு இந்த தகவலை அனுப்புங்கள்."],
    "school": ["பள்ளி, கல்லூரி செல்லும் பிள்ளைகளின் பெற்றோருக்கு இந்த தகவலை அனுப்புங்கள்.",
               "உங்கள் பகுதி பெற்றோர் குழுவில் இந்த தகவலை அனுப்புங்கள்.",
               "மாணவர்களின் பெற்றோருக்கு இந்த தகவலை அனுப்புங்கள்."],
    "theft": ["உங்கள் பகுதி மக்கள் கவனமாக இருக்க இந்த தகவலை அவர்களுக்கு அனுப்புங்கள்.",
              "உங்கள் தெரு, குடியிருப்பு குழுவில் எச்சரிக்கையாக இதை அனுப்புங்கள்.",
              "வீட்டில் உள்ள அனைவரும் கவனமாக இருக்க இந்த தகவலை அனுப்புங்கள்."],
    "scheme": ["இந்த தகவல் தேவைப்படும் உங்கள் பகுதி மக்களுக்கு அனுப்புங்கள்.",
               "பயன்பெறக்கூடிய உங்கள் உறவினர்களுக்கு இந்த தகவலை அனுப்புங்கள்.",
               "இந்த வாய்ப்பு தேவைப்படுவோருக்கு இந்த தகவலை அனுப்புங்கள்."],
    "wildlife": ["அந்த வழியாகச் செல்பவர்கள் கவனமாக இருக்க இந்த தகவலை அவர்களுக்கு அனுப்புங்கள்.",
                 "அந்தப் பகுதியில் வசிக்கும் உங்கள் உறவினர்களுக்கு எச்சரிக்கையாக இதை அனுப்புங்கள்.",
                 "இரவில் அந்த வழியில் பயணிப்பவர்களுக்கு இந்த தகவலை அனுப்புங்கள்."],
    "water": ["உங்கள் பகுதி குடும்பத்தினருக்கு இந்த தகவலை அனுப்புங்கள்.",
              "அந்தப் பகுதியில் வசிக்கும் உங்கள் உறவினர்களுக்கு இதை அனுப்புங்கள்.",
              "உங்கள் குடியிருப்பு குழுவில் இந்த தகவலை அனுப்புங்கள்."],
}
ALL_SEND = {s for v in SEND.values() for s in v}
SAVE = "🔖 இந்த விவரங்களை Save செய்து வைத்துக்கொள்ளுங்கள்."
SAVE_IF = re.compile(r"📞|கடைசி நாள்|விண்ணப்பிக்க|தகுதி|ஆவணங்கள்|சான்றிதழ்|உதவி எண்|கட்டணமில்லா")
FOLLOW_UP = "🔔 இந்த செய்தியின் அடுத்த தகவல் கிடைத்ததும் பதிவிடுவோம்."
ONGOING = re.compile(r"தேடி வருகின்றனர்|தேடுதல் பணி|தேடும் பணி|தலைமறைவான|தலைமறைவாக|மீட்புப் பணி தொடர்|சிகிச்சை பெற்று வருகி|"
                     r"முடிவு எடுக்கப்படும்|பரிசீலனையில்|விரைவில் அறிவிக்கப்படும்|தேடப்பட்டு வருகி")
OLD_SHARE = re.compile(r"^\s*(?:📢\s*)?[^\n]{0,60}(?:Share|ஷேர்|பகிருங்கள்|பகிர்ந்து)[^\n]{0,40}செய்யுங்கள்[^\n]*$|^\s*(?:📢\s*)?தேவைப்படுவோருக்கு[^\n]*$")
FACT_EMO = ("🗓", "📅", "🕘", "⏰", "🕒", "📞", "👮", "🏥", "🎓", "💰", "📦")
TIP_EMO = ("💡", "ℹ️", "ℹ", "⚠")
FOLLOW_LINE = "பின்தொடரு"


def log(*a):
    print("viral:", *a, flush=True)


def _is_cut(d):
    try:
        import cutshare
        return cutshare.is_cut(d)
    except Exception:
        return bool(re.search(r"மின்\s*தடை|மின்\s*நிறுத்த", str((d or {}).get("tamil_headline") or "")))


def topic(d):
    """the send-line topic of a story ('' = no send line)"""
    t = " ".join(str((d or {}).get(k) or "") for k in ("tamil_headline", "category"))
    full = t + " " + str((d or {}).get("reel_script") or "")[:400]
    for name, rx, never in TOPICS:
        road = name == "accident" and re.search(r"(?<![\u0B80-\u0BFF])விபத்", t) and re.search(rf"{_ROAD}", full) and not re.search(r"தீ\s*விபத்|வெடி", full)
        if (rx.search(t) or road) and not any(n.search(t) for n in never):
            if DEATH.search(full) and name not in ("accident", "scam", "weather"):
                return ""
            return name
    return ""


def _pick(options, key, day=None):
    day = day or datetime.datetime.now(IST).date()
    h = int(hashlib.md5(str(key).encode("utf-8")).hexdigest()[:6], 16)
    return options[(day.toordinal() + h) % len(options)]


def send_line(d, day=None):
    t = topic(d)
    return _pick(SEND[t], d.get("tamil_headline") or "", day) if t else ""


def headline_problems(d, article):
    """SOFT: the headline / cover uses a vague word while the article names the specifics -> one more writer try"""
    try:
        if not isinstance(d, dict) or _is_cut(d):
            return []
        sp = d.get("slides_spec") if isinstance(d.get("slides_spec"), dict) else {}
        head = " ".join([str(d.get("tamil_headline") or ""), str(sp.get("hl1") or "")])
        vague = [w for w in VAGUE if re.search(r"(?<![஀-௿])" + re.escape(w), head)]
        if not vague:
            return []
        art = str(article or "")
        found = [m.group(0).strip() for m in SPECIFIC_NUM.finditer(art)][:3]
        found += [w for w in ITEMS if w in art and w not in head][:3]
        found = [f for f in dict.fromkeys(found) if f not in head]
        if not found:
            return []
        return [f"{PREFIX} the headline uses the vague word '{vague[0]}' but the article names the specifics ({', '.join(found[:4])}) - "
                "put the most striking one or two in tamil_headline (e.g. '250 கிராம் கஞ்சா, அரிவாள் பறிமுதல்', '26 யானைகள்', 'பொள்ளாச்சி "
                "பெண்கள் உட்பட 8 பேர் கைது'); for a scheme / civic work lead with what people gain ('குடிநீர் தட்டுப்பாடு தீரும்')"]
    except Exception:
        return []


def hard(errs):
    """the writer problems without the soft ones (headline specifics, copied sentences, a child's name, how to apply)"""
    return [e for e in (errs or []) if not str(e).startswith((PREFIX, COPY_PREFIX, CHILD_PREFIX, APPLY_PREFIX, SCREEN_PREFIX))]


COPY_PREFIX = "copied sentences:"      # owner 26 Dec: SOFT - facts are free, a paper's own sentences are not
CHILD_PREFIX = "child's name:"      # owner 26 Dec: SOFT - pocso.py holds the clear cases, this asks once about 'சிறுவன் <name>' without an age
COPY_RUN, COPY_SHARE = 12, 0.30      # 12 words in one run, or 30% of the caption in runs of 8 words
_CHILD = re.compile(r"(?:சிறுவன்|சிறுமி|மாணவன்|மாணவி)\s+([\u0B80-\u0BFF]{4,})")


def copy_problems(d, article):
    """SOFT: the caption repeats the article's own sentences -> one more writer try"""
    try:
        if not isinstance(d, dict) or _is_cut(d):
            return []
        w = lambda t: re.findall(r"[\w\u0B80-\u0BFF]+", str(t or ""))
        cap = w("\n".join(l for l in str(d.get("caption") or "").split("\n") if not l.strip().startswith(("#", "\U0001F4CD"))))
        art = " " + " ".join(w(article)) + " "
        hit, longest, i = set(), 0, 0
        while i + 8 <= len(cap):
            n = 8
            if " " + " ".join(cap[i:i + n]) + " " not in art:
                i += 1
                continue
            while i + n < len(cap) and " " + " ".join(cap[i:i + n + 1]) + " " in art:
                n += 1
            hit.update(range(i, i + n))
            longest = max(longest, n)
            i += n
        if longest >= COPY_RUN or (cap and len(hit) / len(cap) >= COPY_SHARE):
            return [f"{COPY_PREFIX} the caption repeats {longest} words in a row of the article - tell the same facts in your own short sentences"]
    except Exception:
        pass
    return []


def child_problems(d, article):
    """SOFT: in a crime news a word that the article uses as a name stands right after 'சிறுவன் / சிறுமி / மாணவி'"""
    try:
        import pocso
        text = pocso._text(d)
        if not isinstance(d, dict) or not (pocso.JJ_CRIME.search(text) and pocso.JJ_CHILD.search(text)):
            return []
        for m in _CHILD.finditer(text):
            n = m.group(1)
            if re.search(re.escape(n) + r"\s*(?:\(|என்ற|என்பவ|,\s*\d)", str(article or "")):
                return [f"{CHILD_PREFIX} '{n}' looks like the name of a child in a crime news - never name the child, say only சிறுவன் / சிறுமி / மாணவி"]
    except Exception:
        pass
    return []


OFFICIAL = re.compile(r"(?:https?://)?(?:[a-z0-9-]+\.)+(?:gov\.in|nic\.in|ac\.in|edu\.in|res\.in)(?:/[A-Za-z0-9_./?=&%-]*)?", re.I)
APPLY = re.compile(r"விண்ணப்ப|பதிவு\s*செய்|ஆன்லைன்|ஹால்\s*டிக்கெட்|நுழைவுச்\s*சீட்டு|தேர்வு\s*முடிவு")
# owner 29 Dec: a job / training / scheme / admission / exam news tells how to apply - the portal, the last date, the office, the documents, the
# official number and e-mail, whenever the article gives them. They are not personal details. Nothing is guessed: only what stands in the article.
APPLY_NEWS = re.compile(r"விண்ணப்பி|விண்ணப்பங்கள்|வேலை\s*வாய்ப்பு|ஆட்சேர்ப்பு|காலிப்\s*பணி|பணியிடங்க|மாணவர்\s*சேர்க்கை|சேர்க்கை\s*(?:தொடக்கம்|தொடங்|நடை)|இலவச\s*(?:\S+\s+)?பயிற்சி|பயிற்சி\s*(?:வகுப்பு|முகாம்)|"
                        r"மானியம்|உதவித்தொகை|கடனுதவி|ஹால்\s*டிக்கெட்|நுழைவுச்\s*சீட்டு|தேர்வு\s*முடிவு")
_CRIME = re.compile(r"கைது|மோசடி|கொலை|உயிரிழ|விபத்து|பலி(?=\W|$)|லஞ்ச|போலி|பாலியல்|போக்சோ|தற்கொலை|பறிமுதல்|திருட்ட|மாயம்|வெட்டி|தாக்கு|குத்தி|தகராறு")
_DEMAND = re.compile(r"கோரி|கோரிக்கை|ஆர்ப்பாட்ட|போராட்ட|மறியல்|எதிர்ப்பு|தர்ணா|முறைகேடு|மனுக்கள்")
_CAN_APPLY = re.compile(r"விண்ணப்பிக்க(?:லாம்|\s*வேண்டும்|வும்)|விண்ணப்பங்கள்\s*வரவேற்|பதிவு\s*செய்ய(?:லாம்|\s*வேண்டும்|வும்)")
_PORTAL_WORD = re.compile(r"இணையதள|இணைய\s*முகவரி|இணைய\s*வழி|ஆன்லைன்|விண்ணப்பி|\b(?:website|portal|apply|online)\b", re.I)
_ANY_SITE = re.compile(r"(?<![@\w.-])(?:https?://)?(?:[a-z0-9-]+\.)+(?:in|org|com)(?![\w@])(?:/[A-Za-z0-9_./?=&%-]*)?", re.I)
_NOT_PORTAL = re.compile(r"dinamalar|dinamani|thanthi|maalaimalar|dinakaran|hindu|news|vikatan|oneindia|polimer|samayam|abplive|google|goo\.gl|facebook|instagram|youtu|whatsapp|twitter|telegram|blogspot|wordpress|gmail|yahoo|namakkal360", re.I)
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
_CONTACT = re.compile(r"தொடர்பு|அழைக்க|அழைத்து|தொலைபேசி|கைபேசி|கைப்பேசி|அலைபேசி|செல்போன்|மொபைல்|உதவி\s*எண்|எண்களில்|எண்ணில்|விவரங்களுக்கு|\b(?:phone|contact|call|helpline)\b", re.I)
_LAST_DAY = re.compile(r"தேதிக்குள்|\d\s*-?\s*(?:ஆம்|ம்)?\s*தேதி\s*வரை|கடைசி\s*(?:நாள்|தேதி)|இறுதி\s*(?:நாள்|தேதி)|வரை\s*விண்ணப்பி|க்குள்\s*(?:\S+\s+){0,3}?விண்ணப்பி")
APPLY_PREFIX = "how to apply:"      # SOFT: asked once, never a held story
SCREEN_PREFIX = "first screen:"      # SOFT (owner 2 Jan): the words of the first screen, hooktext.py


def _bare(u):
    return re.sub(r"^https?://", "", str(u), flags=re.I).rstrip("./")


def portals(article):
    """the official addresses the article itself gives: government / college sites, and any other site it names as the portal to apply on
    (never a newspaper, a search or a social site)"""
    a = _EMAIL.sub(" ", str(article or ""))      # the site part of an e-mail address is not a portal
    out = [_bare(m.group(0)) for m in OFFICIAL.finditer(a)]
    for m in _ANY_SITE.finditer(a):
        if not _NOT_PORTAL.search(m.group(0)) and _PORTAL_WORD.search(a[max(0, m.start() - 60):m.end() + 60]):
            out.append(_bare(m.group(0)))
    return list(dict.fromkeys(out))


def without_portals(text, article):
    """the text without the official addresses of its article - what is left may not have a link (research_free/validate.py)"""
    for u in sorted(portals(article), key=len, reverse=True):
        for v in (u, re.sub(r"^www\.", "", u, flags=re.I)):
            text = re.sub(r"(?:https?://)?(?:www\.)?" + re.escape(v) + r"/?", " ", text, flags=re.I)
    return text


def is_apply_news(d):
    """a news people act on: a job, a training, a scheme, an admission, an exam - not a crime with those words in it"""
    head = str(d.get("tamil_headline") or "")
    if _is_cut(d) or _CRIME.search(head):
        return False
    return bool(_CAN_APPLY.search(str(d.get("reel_script") or "") + " " + head) or (APPLY_NEWS.search(head) and not _DEMAND.search(head)))


def contacts(article):
    """(phone numbers, e-mail addresses) that the article gives as the contact"""
    a = str(article or "")
    phones = []
    try:
        import validate
        for n in validate.phone_numbers(a):
            i = a.find(n)
            if _CONTACT.search(a[max(0, i - 90):i + len(n) + 40]):
                phones.append(n)
    except Exception:
        pass
    return list(dict.fromkeys(phones))[:3], [e for e in dict.fromkeys(_EMAIL.findall(a))][:1]


def _into_block(cap, new):
    """the lines at the end of the '📰 முழு விவரம்' block (the website shows that block too), else before the place line / the hashtags"""
    lines = cap.split("\n")
    i = next((k for k, ln in enumerate(lines) if ln.strip().startswith("📰")), None)
    stop = re.compile(r"^\s*(?:📍|📢|🔖|📝|⚖|#)|Follow")
    if i is None:
        at = next((k for k, ln in enumerate(lines) if k and stop.search(ln)), len(lines))
    else:
        at = next((k for k in range(i + 1, len(lines)) if stop.search(lines[k]) or not lines[k].strip() and k > i + 1), len(lines))
    return "\n".join(lines[:at] + new + lines[at:])


def apply_link(d, article):
    """owner 26 Dec: an exam / job / scheme news whose article gives the official site -> '📝 Apply: <link>' in the caption (post.with_source
    puts it above the source). owner 29 Dec: the portal, the official number and the e-mail also stand in the full-details block, which the website
    shows. Only an address / number that stands in the article itself."""
    cap = str(d.get("caption") or "")
    if _is_cut(d) or not cap:
        return
    sites = portals(article)
    if is_apply_news(d):
        cap = d["caption"] = re.sub(r"(?m)^(\s*🌐[^\n]*?)https?://", r"\1", cap)      # the website leaves out a detail line with a link in it
        phones, mails = contacts(article)
        digits = re.sub(r"\D", "", cap)
        phones = [n for n in phones if re.sub(r"\D", "", n)[-10:] not in digits]
        new = [f"🌐 இணையதளம்: {', '.join(sites[:2])}"] if sites and not any(s.lower() in cap.lower() for s in sites) else []
        new += [f"📞 தொடர்புக்கு: {', '.join(phones)}"] if phones else []
        new += [f"✉️ மின்னஞ்சல்: {mails[0]}"] if mails and mails[0].lower() not in cap.lower() else []
        if new:
            cap = d["caption"] = _into_block(cap, new)
    if "📝 Apply:" in cap or not APPLY.search(cap + " " + str(d.get("tamil_headline") or "")) or _CRIME.search(str(d.get("tamil_headline") or "")):
        return
    if sites:
        d["caption"] = cap.rstrip() + "\n\n📝 Apply: https://" + sites[0]


def apply_problems(d, article):
    """SOFT: a job / training / scheme / admission / exam news that leaves out how to apply although the article tells it -> one more writer try"""
    try:
        if not isinstance(d, dict) or not is_apply_news(d):
            return []
        a, cap, voice = str(article or ""), str(d.get("caption") or ""), str(d.get("reel_script") or "")
        miss = []
        if _LAST_DAY.search(a) and not re.search(r"க்குள்|கடைசி|இறுதி|வரை", cap):
            miss.append("the last date")
        if re.search(r"சான்றிதழ்|ஆவணங்கள்|கல்வித்\s*தகுதி|வயது\s*வரம்பு", a) and not re.search(r"சான்றிதழ்|ஆவண|தகுதி|வயது|படித்த|தேர்ச்சி", cap):
            miss.append("the documents / qualification")
        if re.search(r"அலுவலக(?:த்தில்|த்தை|த்துக்கு|த்திற்கு)", a) and "அலுவலக" not in cap and "மைய" not in cap:
            miss.append("the office to go to")
        if portals(a) and not re.search(r"இணைய|ஆன்லைன்", voice):
            miss.append("that people apply on the official website (in the voice by its Tamil name, no English letters)")
        if miss:
            return [f"{APPLY_PREFIX} the article tells how to apply but the story leaves out " + ", ".join(miss) + " - add it, only as the article says it"]
    except Exception:
        pass
    return []


def _words(s):
    return len(str(s or "").split())


def _max_words():
    try:
        import validate
        return int(validate._reach().get("script_max_words") or 103)
    except Exception:
        return 103


def _voice(script, line):
    s = str(script or "").strip()
    if not s or not line or line in s or "அனுப்புங்கள்" in s or "ஷேர்" in s:
        return s
    if _words(s) + _words(line) > _max_words() + 5:      # owner 12 Dec: 40-60 s - the caption still carries the line
        return s
    parts = re.split(r"(?<=[.!?])\s+", s)
    for i in range(len(parts) - 1, -1, -1):
        if FOLLOW_LINE in parts[i]:
            return " ".join(parts[:i] + [line] + parts[i:])
    return f"{s} {line}"


def caption(cap, line="", save=False, follow=False, keep_block=False):
    """the caption with its key lines first; idempotent. keep_block (how-to-apply news, owner 29 Dec): the portal, number and date lines stay in the
    full-details block, the part of the caption that the website shows"""
    lines = [ln.rstrip() for ln in str(cap or "").split("\n")]
    if not any(ln.strip() for ln in lines):
        return str(cap or "")
    i0 = next(i for i, ln in enumerate(lines) if ln.strip())
    head = lines[i0]
    rest = lines[i0 + 1:]
    tags = [ln for ln in rest if ln.strip().startswith("#")]
    rest = [ln for ln in rest if not ln.strip().startswith("#")]
    mean, facts, tips, block, tail = [], [], [], [], []
    in_block, under = False, None
    for ln in rest:
        t = ln.strip()
        if not t:
            in_block, under = False, None
            continue
        if under is not None and not t.startswith(FACT_EMO + TIP_EMO + ("📍", "📌", "📰", "📢", "🔔", "🔖", "🔋", "📝")) and "Follow" not in t:
            under.append(t); continue      # 2 Jan (Trichy RN-819, Karur RN-849): the lines under 'நேரம்:' stay under it
        under = None
        if t in (SAVE, FOLLOW_UP) or t.lstrip("📢 ").strip() in ALL_SEND or OLD_SHARE.match(t):
            continue      # written again below (the writer's general share prompt gives way to the targeted line)
        if t.startswith("📌"):
            mean.append(t); in_block = False; continue
        if t.startswith("📰"):
            block.append(t); in_block = True; continue
        if keep_block and in_block and not t.startswith(("📍", "🔋", "📢", "🔖", "📝")) and "Follow" not in t:
            block.append(t); continue
        if t.startswith(TIP_EMO):
            tips.append(t); in_block = False; under = tips if t.endswith(":") else None; continue
        if t.startswith(FACT_EMO) or (t.startswith("📍") and ":" in t[:12]):
            facts.append(t); in_block = False; under = facts if t.endswith(":") else None; continue
        if in_block and not t.startswith(("📍", "🔋")) and "Follow" not in t:
            block.append(t); continue
        tail.append(t)
    top = [head] + mean + facts + tips
    if save and SAVE not in top:
        top.append(SAVE)
    if line:
        top.append("📢 " + line)
    if follow:
        top.append(FOLLOW_UP)
    out = top
    if block:
        out = out + [""] + block
    if tail:
        out = out + [""] + tail
    if tags:
        out = out + [""] + tags
    return "\n".join(out).strip()


def apply(d, day=None):
    """make a (non power-cut) story share-ready in place; returns what changed ([] = nothing). Never raises."""
    try:
        if not isinstance(d, dict) or _is_cut(d) or not str(d.get("caption") or "").strip():
            return []
        done = []
        line = send_line(d, day)
        s = _voice(d.get("reel_script"), line)
        if s != str(d.get("reel_script") or "").strip():
            d["reel_script"] = s
            done.append("voice send line")
        cap0 = str(d.get("caption") or "")
        text = cap0 + " " + str(d.get("reel_script") or "")
        cap = caption(cap0, line, save=bool(SAVE_IF.search(cap0)), follow=bool(ONGOING.search(text)), keep_block=is_apply_news(d))
        if cap != cap0:
            d["caption"] = cap
            done.append("caption")
        if done:
            log(", ".join(done), "-", str(d.get("tamil_headline") or "")[:80])
        return done
    except Exception as e:
        log("not applied (story kept as it was):", str(e)[:150])
        return []


STRIP = re.compile(r"\s*(?:" + "|".join(re.escape(s) for s in sorted(ALL_SEND, key=len, reverse=True)) + r"|"
                   + re.escape(SAVE) + "|" + re.escape(FOLLOW_UP) + r")")


def for_check(d):
    """a copy for a fact check: the send / save / follow-up lines are not claims"""
    out = dict(d or {})
    for k in ("reel_script", "caption"):
        if out.get(k):
            out[k] = re.sub(r"📢\s*(?=\n|$)", "", STRIP.sub("", str(out[k])))
    return out


def spr(row):
    """sends (shares) per reach of an insights row, or None"""
    try:
        r = int(row.get("reach") or 0)
        return (int(row.get("shares") or 0) / r) if r > 0 else None
    except Exception:
        return None
