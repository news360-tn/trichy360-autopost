"""owner 16 Dec (legal compliance audit, compliance-audit/ in the owner's folder): every news is written and posted within the law.

  guilt(t)            a person not convicted is called guilty (குற்றவாளி, கொலையாளி, திருடன் ...) - presumption of innocence, defamation
                      (BNS s.356). Allowed only when the text itself says a court convicted / sentenced someone, and in the
                      presumption sentence itself.
  private_phone(t)    a private mobile number in a crime / accident / death / sexual-offence / suicide story (privacy)
  suicide_method(t)   a suicide story tells HOW (method) - Press Council of India / WHO suicide-reporting guidance
  is_suicide(text) / suicide_article(title, text, url)   29 Dec: a suicide news also when the word தற்கொலை is not used
  police_told(text) / neutral_suicide(d)   owner 2 Jan 2027: a suicide news is written only when the article tells of the police (a case, an information, an inquiry),
                      its headline says உயிரிழப்பு
  accused_street(t)   owner 29 Dec: the home street of an ACCUSED person - only the town is told (2 Jan: accused.py) (the name of an adult accused may be)
  caption_lines(row, kind)  the legal lines the caption carries: presumption of innocence (crime), appeal note (court verdict),
                      the Tele-MANAS helpline (suicide; 14416, PIB release 10 Oct 2022)

The checks take known_issues.texts(story): {"headline", "script", "caption", "cards"}; known_issues.ISSUES runs them when a story is
written (the writer rewrites it) and right before posting (the story is held, not posted). Same file on all 7 pages."""
import re

_TA = "஀-௿"

# words that call a person guilty: before a court verdict nobody is a குற்றவாளி / கொலையாளி / திருடன்
GUILT = re.compile(rf"(?<![{_TA}])(?:பழங்குற்றவாளி|குற்றவாளி|கொலையாளி|கொலைகார|திருடன்|திருடர்|கொள்ளையன்|கொள்ளையர்|மோசடிக்கார)[{_TA}]*")
# the presumption sentence itself ('... குற்றவாளிகள் அல்ல') and 'do not treat anyone as guilty' are allowed
_NOT_GUILTY = re.compile(rf"(?:பழங்குற்றவாளி|குற்றவாளி)[{_TA}]*\s*(?:அல்ல|இல்லை)|குற்றவாளியாக(?:க்)?\s*கருத")
# a court convicted / sentenced someone: then 'குற்றவாளி' is the court's word
CONVICTED = re.compile(r"\d+\s*(?:ஆண்டு|ஆண்டுகள்|மாதம்|மாத)\s*(?:கடுங்காவல்\s*)?(?:சிறை|தண்டனை)|ஆயுள்\s*(?:சிறை|தண்டனை)|மரண\s*தண்டனை|"
                       r"தண்டனை\s*விதி|(?:நீதிமன்ற|நீதிபதி|கோர்ட்)(?:[^.\n]|\.(?=\d)){0,120}அபராதம்\s*விதி|அபராதம்\s*விதி[^.\n]{0,60}(?:நீதிமன்ற|நீதிபதி|கோர்ட்)|குற்றவாளி\s*(?:என|என்று)\s*(?:நீதிமன்ற|நீதிபதி|தீர்ப்ப)|"
                       r"\b(?:convicted|sentenced|life\s+imprisonment)\b", re.I)

# a story where a private number exposes people: crime, accident, death, sexual offence, suicide (a missing-person appeal is not)
SENSITIVE = re.compile(r"கைது|கொலை|விபத்து|உயிரிழ|பலி|சடலம்|தற்கொலை|பாலியல்|போக்சோ|பலாத்கார|மோசடி|திருட்டு|கொள்ளை|தாக்கு|வழக்குப்\s*பதி")
MISSING = re.compile(r"காணவில்லை|மாயம்|காணாமல்\s*போன")
APPLY_NEWS = re.compile(r"விண்ணப்ப|வேலை\s*வாய்ப்பு|ஆட்சேர்ப்பு|காலிப்\s*பணி|பணியிட|சேர்க்கை|பயிற்சி|மானியம்|உதவித்தொகை|திட்ட|முகாம்|தேர்வு")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")

SUICIDE = re.compile(r"தற்கொ(?:லை|\S{0,2}\*)|உயிரை\s*மாய்த்|விபரீத\s*முடிவு|\bsuicide\b", re.I)      # some papers print தற்கொ**
# HOW a person died by suicide - never told (a protest 'தீக்குளிக்க முயற்சி' is not a method line)
METHOD = re.compile(r"தூக்கிட்டு|தூக்கில்\s*தொங்கி|தூக்குப்\s*போட்டு|தூக்கு\s*மாட்டி|தூக்கில்\s*தொங்கிய|விஷம்\s*(?:குடித்து|அருந்தி|குடித்த)|"
                    r"பூச்சிக்\s*கொல்லி|பூச்சிக்கொல்லி|எலி\s*(?:மருந்து|பேஸ்ட்)|களைக்கொல்லி|தீக்குளித்து|"
                    r"(?:ரயில்|ரெயில்)\s*முன்\s*பாய்ந்து|(?:கிணற்றில்|ஆற்றில்|மாடியில்\s*இருந்து|மாடியிலிருந்து|பாலத்தில்\s*இருந்து)\s*குதித்து|"
                    r"மின்விசிறியில்|சேலையால்|கயிற்றால்|துப்பட்டாவால்|\b(?:hanged|hanging|poison(?:ed)?|consumed\s+pesticide)\b", re.I)

PRESUMPTION_TA = "⚖️ குற்றம் சாட்டப்பட்டவர்கள், நீதிமன்றத்தில் குற்றம் நிரூபிக்கப்படும் வரை குற்றவாளிகள் அல்ல."
COURT_TA = "⚖️ இந்தத் தீர்ப்பு மேல்முறையீட்டுக்கு உட்பட்டது."
SUICIDE_HELP_TA = "💙 மன அழுத்தத்தில் இருந்தால் Tele-MANAS இலவச உதவி எண் 14416-ஐ அழையுங்கள் (24 மணி நேரமும்)."


# ---- a suicide told without the word (29 Dec: 'மின்விசிறியில் தூக்கிட்டு தொங்கியதை' went out in a news that only said உயிரிழப்பு) ----
_DRINK = r"(?:குடித்|குடிக்க|அருந்தி|அருந்திய|உட்கொண்ட|சாப்பிட்டு|சாப்பிட்ட|தின்று|தின்ற)"
_POISON = (r"(?:விஷ(?:ம்|த்தை(?:க்|ப்|ச்)?|\s*மருந்(?:து|தை)(?:க்|ப்|ச்)?|\s*மாத்திரை\S*)|(?:பூச்சி\s*(?:க்)?\s*(?:கொல்லி|மருந்)|களைக்\s*கொல்லி|எலி\s*(?:மருந்|பேஸ்ட்|விஷ)|"
           rf"குருணை\s*மருந்|சாணி(?:ப்)?\s*பவுடர|ஆசிட்|அமில)[{_TA}]*)")
OWN_ACT = re.compile(
    rf"தூக்கிட்டு(?!\s*(?:கொலை|கொன்ற))|தூக்கில்\s*(?:தொங்கி|பிணமா|சடலமா)|தூக்கு(?:ப்)?\s*(?:போட்டு|மாட்டி)|(?:மின்\s*விசிறி|ஃபேன்|பேன்|உத்தரத்த|விட்டத்த)[{_TA}]*\s+(?:\S+\s+){{0,3}}?தொங்கி|"
    + _POISON + r"\s+(?:\S+\s+){0,2}?" + _DRINK + r"|(?:ரயில்|ரெயில்)\s*முன்\s*(?:பாய்ந்|குதித்)|தண்டவாளத்தில்\s+(?:\S+\s+){0,2}?தலை\s*வைத்|தீக்குளித்|(?:ஊற்றி|தனக்கு(?:த்)?\s*தானே|உடலில்|உடலுக்கு)[^.]{0,25}?தீ\s*வைத்துக்\s*கொண்ட(?!ி)|"
    r"\b(?:hang(?:ed|ing|s)?|hung)\s+(?:him|her|them)sel(?:f|ves)\b|\bd(?:ied|ies|eath)\s+by\s+hanging\b|\b(?:drank|drinking|consum(?:ed|ing))\s+(?:poison|pesticide|weed\s*-?killer|herbicide)\b", re.I)
_JUMP = re.compile(r"(?:கிணற்றில்|ஆற்றில்|ஏரியில்|அணையில்|மாடியில்\s*இருந்து|மாடியிலிருந்து|பாலத்தில்\s*இருந்து|பாலத்திலிருந்து)\s*(?:கீழே\s*)?குதித்து", re.I)
DIED = re.compile(r"உயிரிழ|இறந்|இறப்பு|பலியா|பலி(?=\W|$)|சடலம|பிணம|சாவு|மரண|\bdie[ds]?\b|\bdead\b|\bdeath\b", re.I)
_TRIED = re.compile(r"முயற்சி|முயன்ற|மருத்துவமனை|சிகிச்சை", re.I)
# not the person's own act: a mistake, a murder, a rescue, a bath, an escape, an animal
_NOT_OWN = re.compile(r"(?:என|என்று|எனக்)\s*(?:நினைத்து|கருதி)|தவறுதலா|தெரியாமல்|விளையாட்டாக|(?<!தற்)கொலை|கொன்ற|கொன்று|கொல்லப்பட்ட|(?:கொடுத்து|வைத்து)\s*கொ(?:லை|ன்)|கலந்து\s*(?:கொடு|வைத்)|"
                      r"(?:காப்பாற்ற|மீட்க)\s*(?:முயன்|குதி|சென்ற|போன)|(?<!தீக்)குளிக்க|நீச்சல்|தப்பி|தப்ப\s*முய|நாய்|ஆடுகள்|மாடுகள்|பசு|மயில்|பறவை|மீன்கள்|குரங்கு|by\s*mistake|mistak|murder", re.I)
# owner 24 Nov: a protest with a can of kerosene at an office is news, not a suicide
_PROTEST = re.compile(r"தீக்குளி\S*\s+முய")
_OFFICE = re.compile(r"கலெக்டர்|ஆட்சியர்|அலுவலக|ஆபீஸ்|ஆபீசில்|காவல்\s*நிலைய|போலீஸ்\s*ஸ்டேஷன்|போராட்ட|மனு")
_NOT_ABOUT = re.compile(r"(?<!தற்)கொலை|கைது|வழக்கு|நாடகம்|தடுப்பு|விழிப்புணர்வு|ஆலோசனை|ஆர்ப்பாட்ட|போராட்ட|நிவாரண|நிதி|மிரட்டல்|ஜாமீன்|தண்டனை|தீர்ப்பு|கோரிக்கை|மனு")
_SLUG = re.compile(r"suicid|hang(?:s|ed|ing)-(?:him|her)self|by-hanging|poison(?:ed|s)?-to-death|consum(?:es|ed|ing)-pois", re.I)


def is_suicide(text):
    """the text tells a suicide or an attempt: the word itself, or a clear method (hanging, drinking poison, a jump before a train) with a death or a
    hospital. Farm news about pesticide, a mistake, a murder and a protest at an office are not one. In doubt: no."""
    s = str(text or "")
    if SUICIDE.search(s):
        return True
    if _NOT_OWN.search(s) or (_PROTEST.search(s) and _OFFICE.search(s) and not DIED.search(s)):
        return False
    return bool((OWN_ACT.search(s) and (DIED.search(s) or _TRIED.search(s))) or (_JUMP.search(s) and DIED.search(s)))


def suicide_article(title, text="", url=""):
    """an ARTICLE is about a suicide although its headline may not say so: the headline, the address or the opening lines tell it. A crime, a court case, a
    help or a protest that only mentions one is not."""
    t = str(title or "")
    lead = str(text or "")[:900 if DIED.search(t) else 400]      # a neutral headline: only what the article opens with
    if (_PROTEST.search(t) and not DIED.search(t)) or "நாடகம்" in t:      # an attempt where nobody died is news (owner 24 Nov); a staged one is a crime
        return False
    if is_suicide(t):
        return True
    if _NOT_ABOUT.search(t):
        return False
    if _SLUG.search(str(url or "")):
        return True
    return is_suicide(lead) and bool(DIED.search(t) or OWN_ACT.search(lead) or re.search(r"தற்கொ\S*\s+செய்து", lead))


_POLICE = r"(?:போலீஸ|போலீச|காவல்\s*(?:நிலைய|துறை|ஆய்வாளர்|உதவி)|காவலர்|இன்ஸ்பெக்டர்|எஸ்\.?\s?ஐ\.?(?![\u0B80-\u0BFF])|டி\.?எஸ்\.?பி)"
_CASE_WORD = r"(?:வழக்கு|விசாரணை|விசாரி|தகவல்|புகார்|உடலை|சடலத்தை|சடலம்|பிரேத|கைப்பற்றி|மீட்டு)"
_POLICE_TOLD = re.compile(f"{_POLICE}[^.!?\n]{{0,160}}{_CASE_WORD}|{_CASE_WORD}[^.!?\n]{{0,160}}{_POLICE}")


def police_told(text):
    """owner 2 Jan 2027: the article itself says that the police registered a case, were informed or are inquiring - only then a suicide news is written"""
    return bool(_POLICE_TOLD.search(re.sub(r"\s+", " ", str(text or "").replace("\u0bbe\u0bcd", "ர்")).replace("எஸ். ", "எஸ்.")))


def neutral_suicide(d):
    """the headline of a suicide news is neutral: 'இளம்பெண் தற்கொலை' -> 'இளம்பெண் உயிரிழப்பு'. An attempt, a case for driving somebody to it and a campaign keep the word"""
    for k in ("tamil_headline", "headline_ta"):
        h = str(d.get(k) or "")
        if "தற்கொலை" not in h or re.search(r"முயற்சி|முயன்ற|தூண்டி|தடுப்பு|விழிப்புணர்வு|மிரட்டல்|கைது|வழக்கில்", h):
            continue
        for a, b in ((r"தற்கொலை\s*செய்து\s*கொண்டார்", "உயிரிழந்தார்"), (r"தற்கொலை\s*செய்து\s*கொண்ட", "உயிரிழந்த"), (r"தற்கொலை\s*செய்த", "உயிரிழந்த"), (r"தற்கொலையால்", "உயிரிழப்பால்"),
                     (r"தற்கொலை", "உயிரிழப்பு")):
            h = re.sub(a, b, h)
        d[k] = h
    return d


def add_helpline(d, title="", text="", url=""):
    """the Tele-MANAS line in the caption of a news whose ARTICLE is a suicide - the story itself may only say உயிரிழந்தார் (as it should)"""
    cap = str(d.get("caption") or "")
    if cap and SUICIDE_HELP_TA not in cap and (is_suicide(f"{d.get('tamil_headline') or ''}\n{d.get('reel_script') or ''}\n{cap}") or suicide_article(title, text, url)):
        d["caption"] = cap.rstrip() + "\n\n" + SUICIDE_HELP_TA


def _all(t):
    return "\n".join([t.get("headline", ""), t.get("script", ""), t.get("caption", "")] + list(t.get("cards") or []))


def guilt(t):
    """known_issues check: a guilt word for a person no court has convicted ('' = fine)"""
    s = _all(t)
    if CONVICTED.search(s):
        return ""
    for k in ("headline", "script", "caption", "cards"):
        v = "\n".join(t.get(k) or []) if k == "cards" else str(t.get(k) or "")
        m = GUILT.search(_NOT_GUILTY.sub(" ", v))
        if m:
            return (f"{k} calls a person guilty before any court verdict ('{m.group(0)}') - write கைது செய்யப்பட்டவர் / குற்றம் சாட்டப்பட்டவர் "
                    "/ மர்ம நபர்கள், and say who says it (போலீசார் தெரிவித்தனர்)")
    return ""


def private_phone(t):
    """known_issues check: a private mobile number in a crime / accident / death / sexual-offence / suicide story"""
    s, head = _all(t), t.get("headline", "")
    if not SENSITIVE.search(head + " " + t.get("script", "")[:300]) or MISSING.search(s):
        return ""
    if APPLY_NEWS.search(head) and not SENSITIVE.search(head):      # owner 29 Dec: the office number of a job / scheme / training news is not private
        return ""
    for k in ("caption", "script", "headline", "cards"):
        v = "\n".join(t.get(k) or []) if k == "cards" else str(t.get(k) or "")
        m = PHONE.search(v)
        if m:
            return f"{k} gives a private phone number ({m.group(0)[:4]}...) in a crime / accident / death news - leave every phone number out"
    return ""


def suicide_method(t):
    """known_issues check: a suicide news that tells the method - also when it only says உயிரிழப்பு and never the word தற்கொலை (29 Dec)"""
    s = _all(t)
    if not is_suicide(s):
        return ""
    m = METHOD.search(s) or OWN_ACT.search(s)
    return (f"suicide news tells the method ('{m.group(0)}') - say only that the person died (உயிரிழந்தார்) or is in hospital, never how, "
            "with no details of the place or a note") if m else ""


# ---- the home street of an accused person (owner 29 Dec) ----
# Only the ACCUSED person's own street (தெரு / வீதி / சந்து) and door number stay out; the town or the area is told. The street where it happened, a
# victim's or complainant's address, festivals and every other news may name streets. In doubt the news passes.
HOME_STREET = re.compile(rf"(?:[{_TA}\d.\-]+\s+)?[{_TA}]*(?:(?:தெரு|வீதி|சந்து)\s+பகுதியை(?:ச்)?\s+சேர்ந்த|(?:தெருவை|வீதியை|சந்தை)(?:ச்)?\s+சேர்ந்த|"
                         rf"(?:தெருவில்|வீதியில்|சந்தில்)\s+(?:[{_TA}]+\s+){{0,2}}?வசி(?:க்கும்|த்து|த்த|ப்பவர்))[{_TA}]*")
_UNNAMED_STREET = re.compile(r"^(?:(?:அதே|இதே|அந்த|இந்த|ஒரே)\s+)?(?:தெரு|வீதி|சந்)")
_ACT = re.compile(r"கைது|பிடிபட்ட|சிறையில்|தலைமறைவ|குண்டர்|குற்றச்சாட்ட|குற்றம்\s*சாட்ட|திருடி|விற்ற(?:தாக|\s|து|னர்|ார்)|விற்பதாக|விற்பனைக்காக|(?:கஞ்சா|மது|குட்கா|லாட்டரி|புகையிலை|போதை)\S*\s+(?:\S+\s+){0,2}?விற்பனை|"
                  r"பதுக்கி|கடத்தி|கொலை\s*செய்த|பறித்த|மோசடி\s*செய்|மிரட்டி|மிரட்டல்|தாக்கிய|தாக்கின|வெட்டிய|குத்திய|(?:தொந்தரவு|தொல்லை)\s*(?:கொடுத்த|அளித்த|செய்த)|மீது\s+(?:\S+\s+){0,5}?வழக்கு")
_IS_ACCUSED = re.compile(r"(?:கைது\s*செய்யப்பட்டவர்|கைதானவர்|பிடிபட்டவர்|பிடிபட்ட|ஈடுபட்டவர்|விடுத்தவர்|திருடியவர்|குற்றம்\s*சாட்டப்பட்டவர்|தாக்கியவர்)")
_FOUND_OUT = re.compile(r"விசாரணையில்|விசாரித்த")
_DEAD = re.compile(r"இறந்த|உயிரிழந்த|சடலம|மாயம|காணவில்லை")
# what is said of the person it happened to
_HARMED = re.compile(r"\sஇடம்\s|என்பவரை|என்பவரிடம்|வீட்டில்(?!\s+(?:\S+\s+){0,6}?(?:பறிமுதல்|பதுக்கி))|வீட்டின்|வீட்டுக்குள்|வீட்டு\s*முன்|புகார்\s*(?:அளி|கொடு|செய்த|மனு)|அளித்த\s+புகார|"
                     r"உயிரிழ|பலியா|இறந்|காயம|மாயம|காணவில்லை|சடலம|இழந்த|நடத்தி\s*வரு|கடை\s*வைத்த|கடையில்\s+(?:\S+\s+){0,3}?(?:திரு|பறி|புகுந்)")
_ATTACKED = re.compile(rf"^[^,.;]{{0,45}}?[{_TA}]+ை(?:[கசதப]்)?\s+(?:[{_TA}]+\s+){{0,3}}?(?:தாக்கி|வெட்டி|குத்தி|அடித்து|மிரட்டி|கொலை|கடத்தி|ஏமாற்றி)")
_DOER = re.compile(rf"^[^,.;]*?[{_TA}](?:ன்|ர்|ஜ்|ஷ்|ல்),?\s+\S*(?:ை|ைக்|ைச்|ைப்|ைத்)\s")
_WHO = re.compile(r"^(?:வயது|வயதான|இளைஞ|வாலிப|தொழிலாளி|கூலி|கூலித்|ஓட்டுந|டிரைவ|மகன்|மற்றும்|ஆகிய|என்ப|என்ற|முதியவ|மூதாட்டி|பெண்|நபர|மாணவ|ஆசிரிய|ஒருவ|இவர்|அவர|இருவ|மூவ|தனியார்|விவசாயி|வியாபாரி|ஆட்டோ|லாரி|வேன்|பெயிண்டர்|மருத்துவர்)")
CRIME_NEWS = re.compile(r"கைது|கொலை|திருட்ட|திருடி|கொள்ளை|வழிப்பறி|பறித்|பறிப்பு|மோசடி|கடத்த|பதுக்கி|தாக்கி|தாக்குதல்|குத்தி|வெட்டி|பாலியல்|போக்சோ|கஞ்சா|பறிமுதல்|மிரட்டல்|வழக்குப்\s*பதி")


def _sentences(v):
    out = []
    for x in re.split(r"(?<=[.!?])\s+|\n", v):
        if out and re.search(rf"(?:^|[\s.])[{_TA}]{{1,3}}\.$", out[-1]) and not re.search(rf"[{_TA}]{{4,}}\.$", out[-1]):      # 'வ.உ.சி. வீதி': an initial, not a sentence end
            out[-1] += " " + x
        elif x.strip():
            out.append(x)
    return out


def _accused_home_street(v):
    """the home street of an accused person in this text ('' = none, or not sure whose it is)"""
    for s in _sentences(v):
        for m in HOME_STREET.finditer(s):
            if _UNNAMED_STREET.match(m.group(0)):
                continue
            head, tail = s[:m.start()], s[m.end():]
            act = _ACT.search(tail)
            until = tail[:act.start()] if act else tail
            if act and act.group(0) == "கைது":      # 'ராஜா என்பவரை போலீசார் கைது செய்தனர்': the one arrested, not the one it happened to
                until = re.sub(r"என்பவரை\s+(?:\S+\s+){0,3}$", "", until)
            words = re.findall(rf"[{_TA}]{{3,}}", tail)
            name = next((w for w in words[:7] if not _WHO.match(w)), "")
            if _HARMED.search(until) or name.endswith("ிடம்") or (_ATTACKED.search(tail) and not _DOER.search(tail)):
                continue
            if act or _IS_ACCUSED.search(head) or (_FOUND_OUT.search(head) and re.search(r"தெரிய\s*வந்த", tail) and not _DEAD.search(s)):
                return m.group(0).strip()
            stem = re.escape(re.sub(r"[்ுாிீைெேொோூ]+$", "", name))      # the name is told here, the arrest in another sentence
            if len(name) >= 4 and re.search(rf"(?<![{_TA}]){stem}[{_TA}]*\s+(?:(?!\S*(?:தாக்கி|வெட்டி|குத்தி|கொன்ற|கொலை|பறித்|மிரட்டி|புகார))\S+\s+){{0,2}}?கைது", v):
                return m.group(0).strip()
    return ""


def accused_street(t):
    """known_issues check: the home street of an accused person in a crime news"""
    if not CRIME_NEWS.search(t.get("headline", "") + " " + t.get("script", "")):
        return ""
    for k in ("script", "caption", "headline", "cards"):
        v = "\n".join(t.get(k) or []) if k == "cards" else str(t.get(k) or "")
        m = _accused_home_street(re.sub(r"</?b>", "", v))
        if m:
            return (f"{k} tells the home street of an accused person ('{m[:60]}') - tell only the town the person is from (<ஊர்>-ஐச் சேர்ந்த), "
                    "never the street or door number; the street where it happened may stay")
    return ""


def caption_lines(row, kind):
    """the legal lines for this story's caption ([] = none). kind = post.comment_kind(row)"""
    text = " ".join(str(row.get(k) or "") for k in ("headline_ta", "headline_en", "reel_script", "caption"))
    out = []
    k = (kind or {}).get("kind", "")
    if k == "court" or CONVICTED.search(text):      # a verdict (a murder verdict is 'death' in comment_kind - the words decide)
        out.append(COURT_TA)
    elif k == "crime" or (kind or {}).get("not_guilty"):
        out.append(PRESUMPTION_TA)
    try:
        import norms      # owner 31 Dec: Press Council norms 2026, 39 e - the three facts every news of an abandoned baby carries
        if norms.abandoned(text):
            out.append(norms.ABANDONED_TA)
    except Exception:
        pass
    if is_suicide(text) or SUICIDE_HELP_TA in text:      # the writer's step added it when the article is a suicide news (add_helpline)
        out.append(SUICIDE_HELP_TA)
    return out


# ---- owner 30 Dec (news360.tn, Group-4 news): the paper misprinted 15,00,394 as 11,00,394 and the poster's headline repeated it, though the men, women
# and third gender it gives add up to 15,00,394
_MEN = re.compile(r"(\d[\d,]*)\s*(?:பேர்\s*)?ஆண்")
_WOMEN = re.compile(r"(\d[\d,]*)\s*(?:பேர்\s*)?பெண்")
_THIRD = re.compile(r"(\d[\d,]*)\s*(?:பேர்\s*)?(?:மூன்றாம்\s*பாலின|திருநங்கை)")


def total_misprint(x):
    """known_issues check: a total that differs in one or two digits from the sum of the men and women given beside it ('' = fine)"""
    n = lambda s: int(re.sub(r"\D", "", s) or 0)
    for t in (x["script"], x["caption"]):
        t = str(t or "").replace("ா்", "ர்")
        m, w, o = (r.findall(t) for r in (_MEN, _WOMEN, _THIRD))
        if len(m) != 1 or len(w) != 1 or len(o) > 1 or min(n(m[0]), n(w[0])) < 100:
            continue
        total = n(m[0]) + n(w[0]) + (n(o[0]) if o else 0)
        nums = {n(v) for v in re.findall(r"\d[\d,]*", " ".join([x["headline"], t]))}
        for v in nums - {total}:
            a, b = str(v), str(total)
            if total not in nums and len(a) == len(b) and len(b) >= 4 and sum(p != q for p, q in zip(a, b)) <= 2:
                return (f"the total {v} does not add up: men + women given in the text make {total} (a misprint of the paper) - write the round figure of the "
                        "article's headline or leave the exact total out")
    return ""
