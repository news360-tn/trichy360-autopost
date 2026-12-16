"""owner 16 Dec (legal compliance audit, compliance-audit/ in the owner's folder): every news is written and posted within the law.

  guilt(t)            a person not convicted is called guilty (குற்றவாளி, கொலையாளி, திருடன் ...) - presumption of innocence, defamation
                      (BNS s.356). Allowed only when the text itself says a court convicted / sentenced someone, and in the
                      presumption sentence itself.
  private_phone(t)    a private mobile number in a crime / accident / death / sexual-offence / suicide story (privacy)
  suicide_method(t)   a suicide story tells HOW (method) - Press Council of India / WHO suicide-reporting guidance
  caption_lines(row, kind)  the legal lines the caption carries: presumption of innocence (crime), appeal note (court verdict),
                      the Tele-MANAS helpline (suicide; 14416, PIB release 10 Oct 2022)

The checks take known_issues.texts(story): {"headline", "script", "caption", "cards"}; known_issues.ISSUES runs them when a story is
written (the writer rewrites it) and right before posting (the story is held, not posted). Same file on all 7 pages."""
import re

_TA = "஀-௿"

# words that call a person guilty: before a court verdict nobody is a குற்றவாளி / கொலையாளி / திருடன்
GUILT = re.compile(rf"(?<![{_TA}])(?:பழங்குற்றவாளி|குற்றவாளி|கொலையாளி|கொலைகார|திருடன்|திருடர்|கொள்ளையன்|கொள்ளையர்|மோசடிக்கார)[{_TA}]*")
# the presumption sentence itself ('... குற்றவாளிகள் அல்ல') and 'do not treat anyone as guilty' are allowed
_NOT_GUILTY = re.compile(rf"(?:பழங்குற்றவாளி|குற்றவாளி)[{_TA}]*\s*(?:அல்ல|இல்லை)|குற்றவாளியாகக்?\s*கருத")
# a court convicted / sentenced someone: then 'குற்றவாளி' is the court's word
CONVICTED = re.compile(r"\d+\s*(?:ஆண்டு|ஆண்டுகள்|மாதம்|மாத)\s*(?:கடுங்காவல்\s*)?(?:சிறை|தண்டனை)|ஆயுள்\s*(?:சிறை|தண்டனை)|மரண\s*தண்டனை|"
                       r"தண்டனை\s*விதி|அபராதம்\s*விதி|குற்றவாளி\s*(?:என|என்று)\s*(?:நீதிமன்ற|நீதிபதி|தீர்ப்ப)|"
                       r"\b(?:convicted|sentenced|life\s+imprisonment)\b", re.I)

# a story where a private number exposes people: crime, accident, death, sexual offence, suicide (a missing-person appeal is not)
SENSITIVE = re.compile(r"கைது|கொலை|விபத்து|உயிரிழ|பலி|சடலம்|தற்கொலை|பாலியல்|போக்சோ|பலாத்கார|மோசடி|திருட்டு|கொள்ளை|தாக்கு|வழக்குப்\s*பதி")
MISSING = re.compile(r"காணவில்லை|மாயம்|காணாமல்\s*போன")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")

SUICIDE = re.compile(r"தற்கொலை|உயிரை\s*மாய்த்|\bsuicide\b", re.I)
# HOW a person died by suicide - never told (a protest 'தீக்குளிக்க முயற்சி' is not a method line)
METHOD = re.compile(r"தூக்கிட்டு|தூக்கில்\s*தொங்கி|தூக்குப்\s*போட்டு|தூக்கு\s*மாட்டி|தூக்கில்\s*தொங்கிய|விஷம்\s*(?:குடித்து|அருந்தி|குடித்த)|"
                    r"பூச்சிக்\s*கொல்லி|பூச்சிக்கொல்லி|எலி\s*(?:மருந்து|பேஸ்ட்)|களைக்கொல்லி|தீக்குளித்து|"
                    r"(?:ரயில்|ரெயில்)\s*முன்\s*பாய்ந்து|(?:கிணற்றில்|ஆற்றில்|மாடியில்\s*இருந்து|மாடியிலிருந்து|பாலத்தில்\s*இருந்து)\s*குதித்து|"
                    r"மின்விசிறியில்|சேலையால்|கயிற்றால்|துப்பட்டாவால்|\b(?:hanged|hanging|poison(?:ed)?|consumed\s+pesticide)\b", re.I)

PRESUMPTION_TA = "⚖️ குற்றம் சாட்டப்பட்டவர்கள், நீதிமன்றத்தில் குற்றம் நிரூபிக்கப்படும் வரை குற்றவாளிகள் அல்ல."
COURT_TA = "⚖️ இந்தத் தீர்ப்பு மேல்முறையீட்டுக்கு உட்பட்டது."
SUICIDE_HELP_TA = "💙 மன அழுத்தத்தில் இருந்தால் Tele-MANAS இலவச உதவி எண் 14416-ஐ அழையுங்கள் (24 மணி நேரமும்)."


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
    s = _all(t)
    if not SENSITIVE.search(t.get("headline", "") + " " + t.get("script", "")[:300]) or MISSING.search(s):
        return ""
    for k in ("caption", "script", "headline", "cards"):
        v = "\n".join(t.get(k) or []) if k == "cards" else str(t.get(k) or "")
        m = PHONE.search(v)
        if m:
            return f"{k} gives a private phone number ({m.group(0)[:4]}...) in a crime / accident / death news - leave every phone number out"
    return ""


def suicide_method(t):
    """known_issues check: a suicide news that tells the method"""
    s = _all(t)
    if not SUICIDE.search(s):
        return ""
    m = METHOD.search(s)
    return (f"suicide news tells the method ('{m.group(0)}') - say only that the person died (உயிரிழந்தார்), never how, "
            "with no details of the place or a note") if m else ""


def caption_lines(row, kind):
    """the legal lines for this story's caption ([] = none). kind = post.comment_kind(row)"""
    text = " ".join(str(row.get(k) or "") for k in ("headline_ta", "headline_en", "reel_script", "caption"))
    out = []
    k = (kind or {}).get("kind", "")
    if k == "court" or CONVICTED.search(text):      # a verdict (a murder verdict is 'death' in comment_kind - the words decide)
        out.append(COURT_TA)
    elif k == "crime" or (kind or {}).get("not_guilty"):
        out.append(PRESUMPTION_TA)
    if SUICIDE.search(text):
        out.append(SUICIDE_HELP_TA)
    return out
