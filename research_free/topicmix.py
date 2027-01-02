"""owner 21 Dec (insights of all 7 pages, ~6,400 posts - median views by topic: crime 2,153, power cut 2,114, accident 1,669, civic 1,273,
weather 1,093 against politics 671, other 688, poultry / agri 728, sports / culture 733, education 791, temple 810, jobs 822):

 0. owner 2 Jan 2027: Instagram blocked six of our posts in India under its IT Rules check (an MP with the finance minister, a by-election, a leader at
    a temple of another state, ...) and may restrict an account that goes on. config topic_mix.drop is ["politics"] again and barred() closes its gaps: a headline
    with the name of a party or of a national or state leader is out whatever else it tells (a port, a road, a temple), also a minister's or an MP's statement
    or visit, and news of another state or the country. The same for a link given by hand and for the ready news (poster/post.py). A crime or an accident stays
    what it is, told without the party's name (no_party). Schemes and the Collector's, corporation's and district offices' news stay. What is left out goes to
    the 4 PM mail with a warning (WARN).
 1. POLITICS (29 Dec to 2 Jan it was posted). With "politics" in drop a political story (party news, a leader's statement, a party event, an election campaign, a politician's
    controversy) is not collected, not written and not posted - decided on the HEADLINE (is_politics / dropped), at the earliest point,
    so no AI call is spent on it. Government schemes, Collector notices, civic and welfare news are NOT politics.
    The rule (first match wins):
      a. a power cut                                   -> never politics
      b. HARD real topic: a death / accident, a violent or property crime, an arrest (unless it is the arrest of protesters), a
         weather event -> judged by that topic ('DMK functionary murdered' = crime, 'MLA hurt in a road accident' = accident)
      c. a party / election word (DMK, AIADMK, TVK, BJP ..., தேர்தல், வேட்பாளர், கூட்டணி, சட்டசபை ...) -> politics
         (an electoral-roll / voter-list notice without a party name is a government notice, not politics)
      d. a leader title or name (minister, CM, MLA, MP, Stalin, Edappadi ...) together with a statement / controversy word
         (condemns, alleges, hits back, challenges ...) and NO civic / scheme / welfare word -> politics
         ('Minister inaugurates a bridge', 'MLA inspects the water works', 'CM launches a scheme' stay: civic / scheme news)
      e. anything else -> not politics
 2. BOOST crime, accident, civic, weather and REDUCE the weak topics (other, poultry / agri, education, temple, jobs, sports / culture):
    poster/config.json "topic_mix" - shares to aim for, a soft ceiling, a minimum for the weak topics, and a small weight added to the
    insight weight of a topic (learned.mix_adj). arrange() orders a round's ranked news so the day's mix moves to the shares while the
    news allows; the round's COUNT is never changed (total posts a day stay as they are).
 Power cuts are outside the mix (never counted, never held back). Nothing here relaxes a legal / fact check."""
import json
import os
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent

DEFAULTS = {
    "on": True,
    "drop": ["politics"],      # owner 2 Jan 2027 (Instagram blocks political posts in India); 29 Dec to 2 Jan it was []
    "boost": {"crime": 0.25, "accident": 0.10, "civic": 0.15, "weather": 0.07},
    "ceiling_x": 1.3,
    "weak": ["other", "poultry_agri", "education", "temple", "jobs", "sports_culture"],
    "weak_min": 2,
    "weak_age_gap_h": 8,
    "weight_adj": {"crime": 0.3, "accident": 0.3, "civic": 0.9, "weather": 0.9, "other": -0.3, "poultry_agri": -0.6, "education": -0.6,
                   "temple": -0.6, "jobs": -0.6, "sports_culture": -0.6},
    "day_total": 21,
}


_CACHE = {}


def cfg():
    """config.json "topic_mix" over DEFAULTS (read again only when the file changes)"""
    p = HERE.parent / "poster" / "config.json"
    try:
        mt = p.stat().st_mtime_ns
        if _CACHE.get("mt") != mt:
            _CACHE["mt"] = mt
            full = json.loads(p.read_text(encoding="utf-8"))
            _CACHE["c"] = dict(full.get("topic_mix") or {})
            np_ = full.get("news_poster") or {}
            if (os.environ.get("NEWS_POSTER") or str(int(np_.get("on") is True))) == "1" and _CACHE["c"]:      # owner 28 Dec: the poster day (30 news) - config.json news_poster
                _CACHE["c"]["day_total"] = int(np_.get("day_max", 30))
        c = _CACHE["c"]
    except Exception:
        c = {}
    out = dict(DEFAULTS)
    out.update({k: v for k, v in c.items() if k in DEFAULTS})
    return out


def on():
    return bool(cfg().get("on"))


# ------------------------------------------------------------------------------------------------ politics
# (words are stems: a word that ends in the Tamil virama is written without it, so its inflected forms match too - தேர்தலில், காங்கிரசுக்கு)
PARTY = re.compile(r"திமுக|அதிமுக|தவெக|பாஜக|பாமக|நாதக|விசிக|மதிமுக|தேமுதிக|அமமுக|காங்கிரஸ|கம்யூனிஸ்ட|மார்க்சிஸ்ட|முஸ்லிம் லீக்|நாம் தமிழர்|"
                   r"தி\.?மு\.?க|அ\.?தி\.?மு\.?க|பா\.?ஜ\.?க|பா\.ஜ|பாஜ |பா\.?ம\.?க|த\.?வெ\.?க|ம\.?தி\.?மு\.?க|தே\.?மு\.?தி\.?க|கட்சி|"
                   r"தேர்தல|வேட்பாளர|பிரசாரம|பிரச்சாரம|தொகுதிப் பங்கீடு|கூட்டணி|பொதுக்குழு|செயற்குழு|"
                   r"சட்டசபை|சட்டப்பேரவை|சட்டமன்றத்தில்|நாடாளுமன்ற|மக்களவை|மாநிலங்களவை|எதிர்க்கட்சி|"
                   r"\bDMK\b|\bADMK\b|\bAIADMK\b|\bBJP\b|\bTVK\b|\bPMK\b|\bNTK\b|\bVCK\b|\bMDMK\b|\bDMDK\b|\bAMMK\b|\bCongress\b", re.I)
NAMED_PARTY = re.compile(r"திமுக|அதிமுக|தவெக|பாஜக|பாமக|நாதக|காங்கிரஸ|வேட்பாளர|பிரசார|பிரச்சார|கூட்டணி|தி\.?மு\.?க|அ\.?தி\.?மு\.?க|த\.?வெ\.?க|பா\.?ஜ")
# a voter-list / electoral-roll notice or a polling-booth camp is a government notice (no party named)
ELECTORAL_ROLL = re.compile(r"வாக்காளர் (பட்டியல்|அடையாள|சேர்க்கை|சிறப்பு|திருத்த|இறுதி)|வாக்குச்சாவடி மைய|\bSIR\b|ஆதார் இணை")
# a party / opposition / national leader's NAME (the ruling CM and the ministers are OFFICE below: their government work is not politics)
LEADER_NAME = re.compile(r"ஸ்டாலின்|உதயநிதி|கனிமொழி|எடப்பாடி பழனிசாமி|பழனிசாமி|இபிஎஸ்|அண்ணாமலை|சீமான்|அன்புமணி|ராமதாஸ்|திருமாவளவன்|வைகோ|பிரேமலதா|டிடிவி தினகரன்|டி\.டி\.வி|"
                         r"பன்னீர்செல்வம்|செங்கோட்டையன்|ராகுல்|மோடி|அமித் ?ஷா|சோனியா|பிரியங்கா|நட்டா|சரத் ?பவார")
OFFICE = re.compile(r"முதல்வர்|முதலமைச்சர்|துணை முதல்வர்|அமைச்சர்|எம்எல்ஏ|எம்\.எல்\.ஏ|எம்பி\b|எம்\.பி|சட்டமன்ற உறுப்பினர்|ஆளுநர்|கவுன்சிலர்|மேயர்|பிரதமர்")
STATEMENT = re.compile(r"கண்டன|குற்றச்சாட்டு|குற்றம்சாட்டி|குற்றம் சாட்டி|விமர்சி|விமர்சன|பதிலடி|பேட்டி|சவால்|அறிக்கை|கருத்து|ராஜினாமா|பதவி விலக|"
                       r"புகழாரம்|வெளிநடப்பு|சர்ச்சை|ஆதரவு தெரிவ|எதிர்ப்பு தெரிவ|பேச்சு|பேசிய|சூளுரை|கேள்வி|குமுறல்|ஆவேசம்|தாக்கு\b|தாக்கி பேச|தாக்கிப் பேச")
CASE = re.compile(r"ரெய்டு|சோதனை|வழக்கு|நோட்டீஸ்|விசாரணை|ஊழல்|லஞ்ச|சொத்துக்குவிப்பு|விடுவிப்பு")
# something that is civic / a scheme / a welfare or government notice: beats a leader's name (but never a party / election word)
SOFT = re.compile(r"குடிநீர்|சாலை|பாலம்|மேம்பாலம்|பேருந்து|குப்பை|கழிவுநீர்|சாக்கடை|தெருவிளக்கு|நகராட்சி|மாநகராட்சி|பஞ்சாயத்து|ரேஷன்|குடும்ப அட்டை|"
                  r"திட்டம்|திட்டங்கள|உதவித்தொகை|மானியம்|நலத்திட்ட|முகாம்|ஆட்சியர்|கலெக்டர்|மருத்துவமனை|பள்ளி|கல்லூரி|மாணவ|வேலைவாய்ப்பு|"
                  r"விவசாய|அடிக்கல்|திறந்து வைத்|திறப்பு|தொடங்கி வைத்|தொடங்கிவைத்|வழங்கினார்|ஆய்வு|பணிகள|கட்டடம்|பூங்கா|மேம்பாடு|விருது|ஊக்கத்தொகை|நிவாரண")
PROTEST = re.compile(r"ஆர்ப்பாட்ட|போராட்ட|மறியல|முற்றுகை|உண்ணாவிரத|பேரணி|ஊர்வல")
PARTY_PEOPLE = re.compile(r"கட்சியினர்|தொண்டர்கள்|நிர்வாகிகள்|கட்சி நிர்வாகிகள்")
# HARD real topics (a death / accident, a crime, a missing person, weather) - judged by that topic, never politics
HARD = re.compile(r"விபத்து|விபத்தில்|பலி|உயிரிழ|சாவு|இறந்|சடலம|மரணம|நீரில் மூழ்கி|மின்சாரம் தாக்கி|தீ விபத்து|தீப்பிடி|தீப்பற்றி|கவிழ்ந்|மோதி|"
                  r"கொலை|வெட்டி|கொள்ளை|திருட்டு|திருடி|திருடிய|மோசடி|பாலியல்|போக்சோ|கடத்த|கஞ்சா|வழிப்பறி|துப்பாக்கி|வெடிகுண்டு|தாக்குதல்|தற்கொலை|"
                  r"குண்டர் சட்ட|என்கவுன்ட்டர்|ரவுடி|ரௌடி|தீக்குளி|மாயம|காணாமல்|காணவில்லை")
WEATHER = re.compile(r"மழை|வெள்ளம்|வெள்ளப்|புயல்|வெயில்|வெப்பம்|வானிலை|நிலச்சரிவு|அலர்ட்|சூறாவளி|இடி மின்னல்")
# money or a woman threatened, a house or a vehicle set on fire: a crime, also when the man belongs to a party (then told without the party's name)
THREAT = re.compile(r"(?:பணம்|மாமூல்|பெண்|வியாபாரி|வணிக|உரிமையாளர|தொழிலதிபர)[^.!?|]{0,40}மிரட்டி?(?:ய|யத|யவ)[\u0B80-\u0BFF]*.*(?:வழக்கு|கைது|புகார்|போலீ)|தீ\s?வைத்")
ARREST = re.compile(r"கைது|வழக்குப்பதிவு|வழக்கு பதிவு|போலீசார்|போலீஸ்|லஞ்சம்")
POWER_CUT = re.compile(r"மின்தடை|மின் தடை|மின் நிறுத்த|மின்நிறுத்த|மின் விநியோகம் நிறுத்த|power (cut|shutdown)", re.I)


def _has_hard(t):
    """a death / accident / crime / weather word; an arrest counts only when it is not the arrest of protesters / party people"""
    if HARD.search(t) or THREAT.search(t):
        return True
    if WEATHER.search(t) and not (PARTY.search(t) and (LEADER_NAME.search(t) or STATEMENT.search(t))):      # 'rain' in a party's jibe is not weather news
        return True
    if not ARREST.search(t):
        return False
    return not (PROTEST.search(t) or (PARTY_PEOPLE.search(t) and NAMED_PARTY.search(t)))


GOSSIP = re.compile(r"உள்குத்து\s*உளவாளி")      # owner 29 Dec: a paper's political gossip column was picked as Trichy civic news (RN-748)


# owner 2 Jan 2027: a service for everybody (temple passes, a form, a holiday, a road) told by an unnamed minister is no politics, as long as it is no quarrel and no visit
PUBLIC = re.compile(r"அனுமதி(?:ச்)?\s?சீட்டு|தரிசன|ஏகாதசி|சொர்க்கவாசல்|விண்ணப்ப|உதவித்\s?தொகை|மானிய|காப்பீ|விடுமுறை|சிறப்பு\s?(?:பஸ்|பேருந்து|ரயில|முகாம)|ரேஷன்|பொங்கல்\s?(?:பரிசு|தொகுப்பு)|காலிப்\s?பணி|"
                    r"குடிநீர்|சாலை|பாலம்|(?:பேருந்து|பஸ்)\s?(?:நிலைய|முனைய|ஸ்டாண்ட)|மருத்துவமனை|தடுப்பணை|பாசன|தேர்வு\s?(?:தேதி|முடிவு|அட்டவணை)|பட்டா(?!சு)|டிக்கெட்|கட்டண")
_QUARREL = re.compile(r"கண்டன|கண்டித்|குற்றச்\s?சாட்|குற்றம்\s?சாட்|விமர்ச|பதிலடி|சவால்|ராஜினாமா|பதவி\s?விலக|வெளிநடப்பு|சர்ச்சை|ஆவேச|சூளுரை|கேள்வி|ஊழல்|முறைகேடு|மோசடி|போலி|ஆதரவு|எதிர்|வாக்குறுதி|மவுனம்|வெற்றி|தோல்வி|"
                       r"வருகை|வருகிறா|சுற்றுப்பயண|வரவேற்ப|சந்தி|பிறந்த|இரங்கல்|ஆறுதல்|நிகழ்ச்சி|ரோடு\s?ஷோ|முற்றுகை|மறித்|உதகை|வழக்கு")


def _a_place(w):
    try:
        import allnews
        return allnews.has_place(w) or any(w[:5] == x[:5] for x in allnews.TN_DISTRICTS)
    except Exception:
        return True


def public_service(t):
    """a service for everybody, without a leader's or a party's name and without a quarrel"""
    return bool(PUBLIC.search(t)) and not _QUARREL.search(t) and not LEADER_NAME.search(t) and not PARTY.search(t)


_UNION_VOTE = re.compile(r"(?:சங்க|வழக்கறிஞர|பார்\s?கவுன்சில|கூட்டுறவு|வணிகர|மாணவர்\s?பேரவை)[\u0B80-\u0BFF]*[^.|]{0,20}தேர்தல[\u0B80-\u0BFF]*")
_CAMPAIGN = re.compile(r"பிரசார\S*|பிரச்சார\S*|பொதுக்குழு\S*|செயற்குழு\S*")


def is_politics(title, lead=""):
    """True when the story's main subject is politics (see the module rule). `lead` = the article's first lines (optional): it is read only when
    the headline itself names nothing (no leader, nothing civic, no real topic) and only for a party / election word."""
    t = str(title or "")
    if not t.strip():
        return False
    if GOSSIP.search(t):
        return True
    if POWER_CUT.search(t) or _has_hard(t):
        return False
    if PARTY.search(t):
        if ELECTORAL_ROLL.search(t) and not NAMED_PARTY.search(t):
            return False      # a voter-list notice is a government notice
        if not PARTY.search(_UNION_VOTE.sub(" ", _CAMPAIGN.sub(" ", t))) and not LEADER_NAME.search(t) and not OFFICE.search(t):
            return False      # owner 2 Jan 2027: a campaign against drugs, the yearly meeting of a union, the vote of a lawyers' or traders' union
        return True
    if SOFT.search(t):
        return False
    if LEADER_NAME.search(t):
        return True
    if OFFICE.search(t) and (STATEMENT.search(t) or CASE.search(t)) and not public_service(t):
        return True
    lead = str(lead or "")[:220]
    if lead and not OFFICE.search(t) and not _has_hard(lead) and PARTY.search(lead):
        return not ELECTORAL_ROLL.search(lead)
    return False


# ---- owner 2 Jan 2027: what Instagram's check for India blocks
WARN = "அரசியல் / தலைவர் பெயர் உள்ள செய்தி: Instagram இந்தியாவில் இதை முடக்கலாம், page-க்கும் ஆபத்து"
FLAG_WARN = "தேசியக் கொடி / கீதம் அவமதிப்பு செய்தி: படம் காட்டுவதும் 1971 சட்டப்படி குற்றமாகலாம்; படம் இல்லாமல் போடலாமா என்று நீங்களே முடிவு செய்யவும்"
_A = r"(?<![\u0B80-\u0BFF])"
PARTY_NAME = re.compile(r"திமுக|அதிமுக|தவெக|பாஜக|பாமக|நாதக|விசிக|மதிமுக|தேமுதிக|அமமுக|கொமதேக|மநீம|தமாகா|எஸ்டிபிஐ|சிபிஎம்|காங்கிரஸ|காங்\.|கம்யூனிஸ்ட|மார்க்சிஸ்ட|கம்யூ\.|முஸ்லிம்\s*லீக்|"
                        r"இடதுசாரி|நாம்\s*தமிழர்|தமிழக\s*வெற்றிக்\s*கழக|இந்து\s*முன்னணி|ஆர்\.?\s?எஸ்\.?\s?எஸ்(?=[\s.,]|$)|ஆர்\.?ஜே\.?டி|சமாஜ்வாதி|ஆம்\s?ஆத்மி|பகுஜன்|சிவசேனா|தி\.\s?மு\.\s?க|அ\.\s?தி\.\s?மு\.\s?க|பா\.\s?ஜ|" + _A + r"பாஜ(?:வ[ாிுை][\u0B80-\u0BFF]*)?(?![\u0B80-\u0BFF])|பா\.\s?ம\.\s?க|த\.\s?வெ\.\s?க|நா\.\s?த\.\s?க|"
                        r"வி\.\s?சி\.\s?க|ம\.\s?தி\.\s?மு\.\s?க|தே\.\s?மு\.\s?தி\.\s?க|அ\.\s?ம\.\s?மு\.\s?க|கொ\.\s?ம\.\s?தே\.\s?க|\b(?:DMK|ADMK|AIADMK|BJP|TVK|PMK|NTK|VCK|MDMK|DMDK|AMMK|CPI|CPI\(?M\)?|Congress)\b")
# a leader's full name (barred in any news) / a name that other people have too (barred unless the news is a crime, an accident or the weather)
LEADER_SURE = re.compile(r"மு\.?\s?க\.?\s?ஸ்டாலின்|உதயநிதி|கனிமொழி|எடப்பாடி\s*பழனி|இ\.?பி\.?எஸ்|ஓ\.?பி\.?எஸ்|அன்புமணி|திருமாவளவன்|வைகோ|பிரேமலதா|டி\.?டி\.?வி|சீமான்|செங்கோட்டையன்|ஓ\.?\s?பன்னீர்|"
                         r"நயினார்\s*நாகேந்திரன்|ராகுல்\s*காந்தி|பிரியங்கா\s*காந்தி|சோனியா|மோடி(?![\u0B80-\u0BFF]*(?:\s*மஸ்தான்|\s*வித்தை))|அமித்\s?ஷா|நிர்மலா\s*சீதா|ராஜ்நாத்|கார்கே|கெஜ்ரிவால்|மம்தா|சந்திரபாபு|பினராயி|"
                         r"சித்தராமையா|ரங்கசாமி\s*(?:முதல்|அறிவி)|துரை\s*வைகோ|செந்தில்\s*பாலாஜி|கே\.?என்\.?\s?நேரு|அன்பில்\s*மகேஷ்|(?<![\u0B80-\u0BFF])மா\.?\s?சுப்பிரமணிய|எஸ்\.?பி\.?\s?வேலுமணி|எல்\.?\s?முருகன்|ஜோதிமணி|தமிழிசை|வானதி\s*சீனிவாசன்|"
                         r"ராகுல்,?\s*(?:மற்றும்\s*)?பிரியங்கா|நரேந்திர\s*மோடி|அஸ்வினி\s*வைஷ்ணவ|நிதின்\s*கட்கரி|பியூஷ்\s*கோயல|தர்மேந்திர\s*பிரதான|சிவராஜ்\s*சிங்|கிரண்\s*ரிஜிஜு|மன்சுக்\s*மாண்டவியா|தேஜஸ்வி|அகிலேஷ்|லாலு\s*பிரசாத்|நிதிஷ்\s*குமார்|சரத்\s*பவார்|"
                         r"(?:எம்\.?\s?ஜி\.?\s?ஆர்|ஜெயலலிதா|கருணாநிதி|விஜயகாந்த்)[^:|]{0,30}(?:நினைவு|பிறந்த|குரு\s?பூஜை|நூற்றாண்டு|படத்துக்கு|சிலைக்கு)|(?<![A-Za-z])(?:CM|TVK)\s*[Vv]ijay|[Vv]ijay\s*(?:Govt|letter)|\b(?:Stalin|Udhayanidhi|Palaniswami|Annamalai|Seeman|Modi|Amit Shah|Rahul Gandhi|Priyanka Gandhi|Vaiko)\b")
LEADER_MAYBE = re.compile(_A + r"(?:ஸ்டாலின்|ராகுல்|பிரியங்கா|அண்ணாமலை(?!யார்|\s*(?:பல்கலை|நகர்|தீப))|ராமதாஸ்|பன்னீர்செல்வம்)(?![\u0B80-\u0BFF]*\s*\()")
_TITLE = (r"(?<!கல்லூரி\s)(?<!பள்ளி\s)(?<!துறை\s)(?:முதல்வர்|முதலமைச்சர்)|அமைச்சர்|மந்திரி|எம்எல்ஏ|எம்\.\s?எல்\.\s?ஏ|" + _A + r"எம்பி|" + _A + r"எம்\.\s?பி(?!\.\s?[ஏபசடத])|ஆளுநர்|கவர்னர்|பிரதமர்|ஜனாதிபதி|குடியரசுத்\s*தலைவர்|"
          r"எதிர்க்கட்சித்\s*தலைவர்|துணை\s*முதல்வர்")
HIGH_OFFICE = re.compile(_TITLE)
_NOT_A_NAME = (r"ஆய்வ|தகவல்|உறுதி|மீது|மீதான|மீதே|குற்றச்|திறப்|திறந்|பங்கேற்|கைது|வழங்கி|கோரிக்கை|அலுவலக|வருகை|பேட்டி|பிறந்த|அறிவுர|அறிவுறு|பேச்ச|பேசி|பேசமாட்ட|வழக்கு|தொடங்கி|தொடக்கி|கடும்|என்ற|கடித|"
               r"வலியுறு|பெயர|கோப்பை|எந்த|பதில|அழைப்ப|பணியிட|பூமி|காட்டி|பொறுப்ப|கலெக்டர|ஆட்சியர|வெற்று|மாவட்ட|இசைவு|கேள்வி|இல்லை|உத்தரவ|ஆபீஸ்|குறித்து|விருது|உள்பட|உட்பட|சந்தி|காணொலி|திடீர்|தாக்கு|"
               r"அதிர்ச்சி|கையை|மருமகன்|மகன்|மகள்|அமைச்சர|மருத்துவமனை|கொதிப்பு|நேரில்|கேட்க|ஒப்புதல்|ஆரூடம்|முடிவ|தீர்மான|ஆறுதல்|சுங்க|தரப்பு|தலைமை|தலையீ|சொன்ன|கவனத்து|சொத்து|இரங்கல்|மழுப்பல்|ஆலோசனை|"
               r"செயல்படு|தனிப்பிரிவு|நாற்காலி|மவுனம்|நில|கண்டன|சபதம்|மனு|போல்|பிரசார|அறிவி|நீக்க|கார|பெருமித|விமர்சன|நிவாரண|காப்பீட்|மருந்தக|படைப்பக|திட்ட|கிசான்|ஆவாஸ்|வீட்டு|வீடு|உதவி|பயிர்|அடிக்கல்|"
               r"[\u0B80-\u0BFF]*(?:வைத்த|ஏற்றிய|சொன்ன|கூறிய|அறிவித்த|பேசிய|பங்கேற்ற|கலந்துகொண்ட)(?![\u0B80-\u0BFF])|"
               r"துவக்க|துவங்கி|நாளை|இன்று|நேற்று|முன்னிலை|சார்பில்|பணிகள|கொடியசை|உத்தி|சாலை|பாலம்|குடிநீர்|புதிய|பொதுமக்க|மக்க|அரசு|காலை|தொகுதி|மற்றும்|அல்லது|பள்ளி|கல்லூரி|விழா|ரூ|எச்சரி|\d")
_NAMED_OFFICE = re.compile(r"(?:" + _TITLE + r")[.,]{0,2}\s+(?!" + _NOT_A_NAME + r")(?![\u0B80-\u0BFF]*ில்(?![\u0B80-\u0BFF]))(?P<n>[\u0B80-\u0BFF.]{3,})")
# '... Karuppaiah MLA inspects': the name stands before the title
_OFFICE_AFTER = re.compile(_A + r"(?P<n>[\u0B80-\u0BFF]{3,}(?:யா|ன்|ஜா|தி|ணி|ஷ்|த்|ர்|ல்|ம்|பு|வி|ரா|மி))\s+(?:எம்\.?\s?எல்\.?\s?ஏ|எம்\.?\s?பி)(?=[\s.,:;]|$)")
# the flag or the anthem treated wrongly: a picture of it counts too (Prevention of Insults to National Honour Act 1971, section 2), so the owner decides, not the code
FLAG = re.compile(r"(?:தேசிய(?:க்)?\s?கொடி|மூவர்ண(?:க்)?\s?கொடி|தேசிய\s?கீத)[\u0B80-\u0BFF]*[^.|]{0,40}(?:தலைகீழ|அவமதி|அவமரியாதை|எரித்|கிழித்|மிதித்)|தலைகீழ[^.|]{0,25}(?:தேசிய(?:க்)?\s?கொடி|மூவர்ண)")
SCHEME_NAME = re.compile(r"(?:முதல்வர்|முதலமைச்சர்|முதல்வரின்|முதலமைச்சரின்|பிரதமர்|பிரதமரின்)\s*(?:கோப்பை|மருந்தக|படைப்பக|காலை\s*உணவு|காப்பீட்|விரிவான|கிசான்|ஆவாஸ்|வீடு|பயிர்|திறனறி|தனிப்பிரிவு|[\u0B80-\u0BFF]*\s*திட்ட)")
_VISIT = re.compile(r"வருகை|வருகிறார்|வருகிறா|சந்தி(?:ப்பு|த்த)|சுற்றுப்பயண|பயண\s*திட்ட|வரவேற்ப|நேரில்|தரிசன|புறப்ப|அறிவிப்பு|உறுதி|தகவல்|கண்டன|ஆவேச|பிறந்த\s*நாள்|பிறந்தநாள்|இரங்கல்|ஆறுதல்")
_AGAINST = re.compile(r"கண்டித்த?ு|கண்டன|வலியுறுத்தி|ஆர்ப்பாட்ட|போராட்ட|மறியல|முற்றுகை|உண்ணாவிரத|மகளிரணி|இளைஞரணி|பொதுக்கூட்ட")
# another state, a far city or another country told as the place of the news (அங்கே நடந்தது); 'கேரள லாட்டரி', 'பெங்களூருவில் இருந்து கடத்தல்' are not meant
_FAR = re.compile(_A + r"(?:காஷ்மீர|டெல்லி|டில்லி|புதுடெல்லி|மும்பை|கொல்கத்தா|ஹைதராபாத்?|ஐதராபாத்?|ஆந்திரா?|தெலங்கானா?|தெலுங்கானா?|கேரளா?|கேரளத்|கர்நாடகா?|பெங்களூரு?|குஜராத்?|மகாராஷ்டிரா?|உத்தர\s?பிரதேச\S*|பீகார?|பீஹார?|ராஜஸ்தான?|"
                  r"மத்திய\s*பிரதேச\S*|ஒடிசா|அசாம?|பஞ்சாப?|மணிப்பூர?|மேற்கு\s*வங்க\S*|கோவாவ|அயோத்தி(?!யாப்)|வாரணாசி|இலங்கை|நேபாள\S*|சீனா|அமெரிக்கா|பாகிஸ்தான?|குவைத்?|துபாய?|சவுதி|மலேசியா|சிங்கப்பூர?)"
                  r"(?:வில்|யில்|த்தில்|தில்|ில்)(?!\s*(?:இருந்து|உள்ள|வேலை|படி|சுற்றுலா))(?![\u0B80-\u0BFF])")


_FAR_CM = re.compile(_A + r"(?:மே\.?\s?வங்க|மேற்கு\s?வங்க|கேரள|கர்நாடக|ஆந்திர|தெலங்கானா|தெலுங்கானா|டெல்லி|டில்லி|பீகார்|பீஹார்|பஞ்சாப்|உ\.?\s?பி\.?|மஹா\.?|மகாராஷ்டிர|ஒடிசா|அசாம்|குஜராத்|ராஜஸ்தான்|புதுச்சேரி)[,\s]+(?:மாநில\s)?(?:துணை\s)?(?:முதல்வர்|முதலமைச்சர்|அமைச்சர்)")


_POLITICS_WORD = re.compile(_A + r"அரசியல(?!மைப்ப|்\s?(?:அமைப்ப|அறிவியல|சாசன|சட்ட|நிர்ணய|பாட))|முதல்வர்[^.|]{0,40}விளக்கம்\s?(?:அளிக்க|தர|சொல்ல)|விளக்கம்\s?(?:அளிக்க|தர|சொல்ல)[^.|]{0,20}முதல்வர்")


def _ours(title):
    try:
        import allnews
        return allnews.has_place(title)
    except Exception:
        return True


def elsewhere(title):
    """the news of another state, the country or abroad: such a place is where it happened, and no place of ours is named. An arrest or a seizure is judged by the district checks"""
    t = str(title or "")
    return bool(_FAR.search(t)) and not ARREST.search(t) and not _ours(t)


def barred(title, ours=False):
    """owner 2 Jan 2027: '' or why Instagram may block this headline in India. ours = our own headline just before posting: then a party's or a leader's name is out in a
    crime or an accident too (it must be told without it, no_party)"""
    t = re.sub(r"\s+", " ", str(title or "").replace("\u0bbe\u0bcd", "ர்")).strip()
    if not t or POWER_CUT.search(t):
        return ""
    bare = SCHEME_NAME.sub(" திட்டம் ", t)
    hard = _has_hard(t) and not STATEMENT.search(t) and not _AGAINST.search(t)
    if LEADER_SURE.search(t):
        return "a leader's name"
    if LEADER_MAYBE.search(t) and not hard:
        return "a leader's name"
    if FLAG.search(t):
        return "the national flag or anthem treated wrongly (Act of 1971)"
    if PARTY_NAME.search(t) and (ours or not hard):
        return "a party's name"
    m = _NAMED_OFFICE.search(bare)
    if m and not _ours(m.group("n")):
        return "a minister / MP / MLA by name"
    m = _OFFICE_AFTER.search(t)
    if m and not hard and not _a_place(m.group("n")) and not re.search(r"(?:யில்|ளில்|டில்|வில்|ரில்|னில்|த்தில்|மாவட்ட\S*|தொகுதி|அவர்|முன்னாள்|மற்றும்|பெண்)$", m.group("n")):
        return "a minister / MP / MLA by name"
    if HIGH_OFFICE.search(bare) and (_VISIT.search(bare) or STATEMENT.search(bare)) and not hard and not public_service(bare):
        return "a leader's statement or visit"
    if elsewhere(t) or _FAR_CM.search(t):
        return "news of another state or the country"
    if _POLITICS_WORD.search(t) and not hard:
        return "politics by its own word"
    return ""


_PARTY_TA = (r"(?:அதிமுக|திமுக|தவெக|பாஜக|பாமக|நாதக|விசிக|மதிமுக|தேமுதிக|அமமுக|கொமதேக|மநீம|தமாகா|எஸ்டிபிஐ|சிபிஎம்|நாம்\s*தமிழர்\s*கட்சி|தமிழக\s*வெற்றிக்\s*கழக(?:ம்|த்)|காங்கிரஸ்?(?:\s*கட்சி)?|"
             r"(?:இந்திய\s*|மார்க்சிஸ்ட்\s*)?கம்யூனிஸ்ட்?(?:\s*கட்சி)?)")
_PARTY_END = (("வினர்", "யினர்"), ("யினர்", "யினர்"), ("காரர்", "க்காரர்"), ("வைச்", "யைச்"), ("யைச்", "யைச்"), ("வை", "யை"), ("யை", "யை"), ("வின்", "யின்"), ("யின்", "யின்"), ("வில்", "யில்"),
              ("யில்", "யில்"), ("வுக்கு", "க்கு"), ("க்கு", "க்கு"), ("வும்", "யும்"), ("", ""))


def no_party(story):
    """owner 2 Jan 2027: a crime, an accident or a death is told without the party's name: 'அதிமுக நிர்வாகி' -> 'அரசியல் கட்சி நிர்வாகி'. story = the written news (changed in place)
    or a text; any other news is not touched (political news is not written at all)"""
    if isinstance(story, str):
        for a, b in _PARTY_END:
            story = re.sub(_A + _PARTY_TA + a + (r"(?![\u0B80-\u0BFF])" if a == "" else r"(?=[\u0B80-\u0BFF]*)"), "அரசியல் கட்சி" + b, story)
        return re.sub(r"(அரசியல்\s+)+(?=அரசியல் கட்சி)", "", story)
    head = str(story.get("tamil_headline") or story.get("headline_ta") or "")
    if not _has_hard(head) or is_politics(head):
        return story

    def walk(x):
        if isinstance(x, str):
            return no_party(x)
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        return x
    for k in ("tamil_headline", "headline_ta", "reel_script", "caption", "slides_spec"):
        if story.get(k):
            story[k] = walk(story[k])
    return story


def dropped(title, lead=""):
    """True when this story must not be collected / written / posted (config topic_mix.on and 'politics' in topic_mix.drop); a gossip column never is"""
    if GOSSIP.search(str(title or "")):
        return True
    try:
        c = cfg()
        return bool(c.get("on")) and "politics" in (c.get("drop") or []) and bool(is_politics(title, lead) or barred(title))
    except Exception:
        return False


# ------------------------------------------------------------------------------------------------ the mix
# words the page keyword lists (learned.TOPICS) miss - found in the pages' own archives (a house break-in with a chain snatch was 'other'): they only
# add to a topic's count in learned.topic when the mix is on, so boost-topic news is recognised as such
EXTRA = {
    "crime": ("பறிப்பு", "வீடு புகுந்து", "மிரட்டல்", "தாக்கிய", "தாக்குதல்", "வழக்குப்பதிவு", "வழக்கு பதிவு", "சிக்கினர்", "சிக்கினார்", "அடித்துக் ", "ஏமாற்றி"),
    "accident": ("விபத்தில்", "விபத்த", "படுகாயம்", "இடிந்து", "வெடித்து", "மூழ்கி", "தீ விபத்"),
    "civic": ("ரேஷன்", "மின்கம்பம்", "தெருவிளக்கு", "கழிவுநீர்", "சாக்கடை", "நெரிசல்", "ஆக்கிரமிப்பு", "சீரமைப்", "குடிநீர்", "மேம்பாலம்"),
    "weather": ("பனி", "குளிர்", "வெப்ப", "கனமழை", "அலர்ட்", "சூறாவளி", "நிலச்சரிவு"),
}


def weight_adj(topic):
    """added to a topic's insight weight (learned.reach_weight / boost): boost topics up, weak topics down; 0 when the mix is off"""
    c = cfg()
    if not c.get("on"):
        return 0.0
    try:
        return float((c.get("weight_adj") or {}).get(topic, 0.0))
    except (TypeError, ValueError):
        return 0.0


def shares(counter):
    n = sum(counter.values()) or 1
    return {k: round(v / n, 3) for k, v in sorted(counter.items(), key=lambda kv: -kv[1])}


def arrange(ranked, n, done, topic_of, pub_of=None, day_left=None):
    """Order the first `n` places of `ranked` (best first, power cuts NOT in it) so the day's mix moves to config topic_mix.boost.
    done = Counter of the topics already taken today (power cuts left out); day_left = places still to fill today including these n
    (default: the rest of day_total). Returns (list: the n chosen first, then the rest in their old order, [why per chosen]).
      1. the weak topics keep a minimum (weak_min a day): in the last places of the day a weak news is taken first when the minimum is not met;
      2. a boost topic still below its share of the day takes the place - the topic furthest below its share first, its best-ranked news -
         unless that news is more than weak_age_gap_h older than the best weak news (the places go to the freshest news);
      3. then the best of the rest in the given order, a boost topic never above its ceiling (ceiling_x x its share) while another news waits.
    The count n is never changed."""
    ranked = list(ranked)
    c = cfg()
    if not c.get("on") or n <= 0 or not ranked:
        return ranked, []
    boost = {k: float(v) for k, v in (c.get("boost") or {}).items()}
    weak = set(c.get("weak") or [])
    cnt = Counter({k: v for k, v in (done or {}).items() if k != "power_cut"})
    day_left = int(day_left) if day_left else max(n, int(c.get("day_total") or 21) - sum(cnt.values()))
    day_n = sum(cnt.values()) + day_left
    tgt = {k: s * day_n for k, s in boost.items()}
    ceil_ = {k: max(1, round(s * day_n * float(c.get("ceiling_x") or 1.3))) for k, s in boost.items()}
    wmin = int(c.get("weak_min") or 0)
    gap_h = float(c.get("weak_age_gap_h") or 0)
    rem, out, why = list(ranked), [], []

    def fresh_ok(x, w):
        if not (pub_of and w is not None and gap_h):
            return True
        a, b = pub_of(x), pub_of(w)
        return not (a and b and (b - a).total_seconds() / 3600 > gap_h)

    for i in range(min(n, len(rem))):
        left = day_left - i
        weak_c = [x for x in rem if topic_of(x) in weak]
        weak_done = sum(v for k, v in cnt.items() if k in weak)
        pick, reason = None, ""
        if wmin and weak_c and weak_done < wmin and left <= wmin - weak_done:
            pick, reason = weak_c[0], "weak minimum"
        if pick is None:
            best = None
            for t in boost:
                if cnt[t] >= tgt[t]:
                    continue
                x = next((y for y in rem if topic_of(y) == t), None)
                if x is None or not fresh_ok(x, weak_c[0] if weak_c else None):
                    continue
                key = (cnt[t] / tgt[t] if tgt[t] else 9, rem.index(x))
                if best is None or key < best[0]:
                    best = (key, x, t)
            if best:
                pick, reason = best[1], f"{best[2]} below its share"
        if pick is None:
            pick = next((x for x in rem if not (topic_of(x) in boost and cnt[topic_of(x)] >= ceil_[topic_of(x)])), rem[0])
            reason = "best of the rest"
        rem.remove(pick)
        out.append(pick)
        why.append(f"{topic_of(pick)}: {reason}")
        cnt[topic_of(pick)] += 1
    return out + rem, why


def day_topics_from_rounds(rounds, today, topic_key="topics"):
    """pick.py: the topics chosen by today's rounds (rounds[rid]['decided'][topic_key] = {id: topic}); round ids start with the IST date"""
    cnt = Counter()
    for rid, r in (rounds or {}).items():
        if not str(rid).startswith(today):
            continue
        for _, t in (((r or {}).get("decided") or {}).get(topic_key) or {}).items():
            if t != "power_cut":
                cnt[t] += 1
    return cnt
