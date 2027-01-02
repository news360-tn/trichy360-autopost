"""owner 2 Jan 2027: as long as no court has proved it, a news never says that a person did it. The event is told as it happened ('2 கல்லூரிகளில் கொள்ளை', 'நகை பறிப்பு');
that THIS person (arrested, booked, a son, a worker, a driver) did it is always said as an allegation: 'கஞ்சா செடி வளர்த்த தொழிலாளி கைது' ->
'கஞ்சா செடி வளர்த்ததாகத் தொழிலாளி கைது', 'தந்தையை வெட்டிய மகன் மீது வழக்கு' -> 'தந்தையை வெட்டியதாக மகன் மீது வழக்கு'. The words குற்றவாளி and
குற்றம் சாட்டப்பட்டவர் are not put on the person either; the legal line at the end of the caption stays as it is.

  repair(story)  puts the headline, the two hook lines, the voice, the cards and the caption right, by the forms of the words (no AI)
  told(t)        known_issues check: something of it is still there (the writer is told; before posting repair() comes first, so a news is held only when it failed)
  line(s)        one line of a poster

Not changed: a sentence a court has spoken, unknown persons (மர்ம நபர்கள்), what happened to a victim, an accident, a protest, a demand ('கைது செய்யக் கோரி').
Same file on all 7 pages."""
import json
import re

_TA = "஀-௿"
_W = rf"(?<![{_TA}])"
_E = rf"(?![{_TA}])"

# ---- who may not be told as the one who did it
_PEOPLE = (r"நபர்|ஆசாமி|வாலிபர்|இளைஞர்|இளம்பெண்|பெண்|முதியவர்|மூதாட்டி|தொழிலாளி|டிரைவர்|ஓட்டுநர்|ஓட்டுனர்|கண்டக்டர்|நடத்துநர்|ஊழியர்|பணியாளர்|மகன்|மகள்|மனைவி|கணவர்|கணவன்|கும்பல்|பேர்|ஒருவர்|இருவர்|மூவர்|"
           r"நால்வர்|ஐவர்|அறுவர்|எழுவர்|சிலர்|ஆசிரியர்|ஆசிரியை|மாணவர்|மாணவி|மாணவன்|விவசாயி|தந்தை|தாய்|நண்பர்|தோழி|வியாபாரி|ரவுடி|உரிமையாளர்|தம்பதி|அதிகாரி|அலுவலர்|ஆய்வாளர்|எழுத்தர்|உதவியாளர்|மேலாளர்|"
           r"மருமகன்|மருமகள்|மாமனார்|மாமியார்|சகோதரர்|சகோதரி|தம்பி|அண்ணன்|அக்கா|தங்கை|பேரன்|சிறுவர்|சிறுவன்|சிறுமி|காதலன்|காதலி|நிர்வாகி|பிரமுகர்|மெக்கானிக்|பெயிண்டர்|மேஸ்திரி|கட்டடத்தொழிலாளி|"
           r"காவலர்|காவலாளி|செவிலியர்|டாக்டர்|மருத்துவர்|பூசாரி|சாமியார்|இயக்குநர்|இயக்குனர்|ஏஜென்ட்|புரோக்கர்|தரகர்|திருநங்கை|என்பவர்|மேற்பட்டோர்|தொழிலதிபர்|பட்டதாரி|என்ஜினீயர்|பொறியாளர்|வக்கீல்|எஸ்\.?ஐ")
_TAIL = rf"(?:களையும்|களை|களைப்|களைக்|களிடம்|கள்|களும்|ையும்|யையும்|ைப்|ைக்|ைச்|ைத்|யைப்|யைக்|யைச்|யைத்|ை|யை|ும்|யும்|ளை|ளைப்|ளைக்|னை|னைப்|னைக்|னையும்|ரை|ரைப்|ரைக்|ரையும்|ரும்|ரிடம்)?"
# the form of a word of _PEOPLE inside a sentence: the last letter changes before an ending (வாலிபர் -> வாலிபரை, மகன் -> மகனை, கும்பல் -> கும்பலை)
_PERSON = "|".join(sorted({x if x.endswith((")", "ி", "ை", "ா", "ய்")) else x[:-1] + "(?:்|ின்|ை[கசதப]?்?|ையும்|ும்|ுக்கு|ிடம்|(?:்)?கள்|(?:்)?கள(?:ை[கசதப]?்?|ையும்|ும்)|)" for x in _PEOPLE.split("|")}, key=len, reverse=True))
_WHO = rf"(?:(?:{_PERSON})(?:யை[கசதப]?்?|யையும்|யும்|கள்|கள(?:ை[கசதப]?்?|ையும்|ும்)|ை[கசதப]?்?)?){_E}"
_UNKNOWN = re.compile(r"மர்ம|அடையாளம்\s*(?:தெரியாத|காண)|யார்\s*என்(?:று|ப)|முகமூடி")
# what may stand between the deed and the person: 'சேலத்தைச் சேர்ந்த', '24 வயது', 'தனியார் பஸ்', 'பீகார்' - never the end of another part of the sentence
_STEP = rf"(?:[{_TA}A-Za-z]+(?:யைச்|ைச்|ை|யை)\s+(?:சேர்ந்த|சார்ந்த)|(?!(?:வழக்க|புகார|சம்பவ|கார்{_E}|பைக்{_E}|பணம்|நகை|லாரி{_E}(?!\s*(?:டிரைவ|ஓட்டு|உரிமை))))[{_TA}A-Za-z0-9.'’‘-]*(?<!ில்)(?<!ால்)(?<!க்கு)(?<!ுடன்)(?<!ாக)(?<!து)(?<!ில)(?<!ை)(?<!ும்))"
_GAP = rf"(?:{_STEP},?\s+){{0,6}}?"

# ---- the deeds. A plain word (செய்த, வந்த, அளித்த ...) counts only with a word of the deed before it
_ACT = (r"திருடிய|திருடிச்\s*சென்ற|கொள்ளையடித்த|பறித்த|பறித்துச்\s*சென்ற|அபகரித்த|சுருட்டிய|ஏமாற்றிய|கையாடிய|கடத்திய|கடத்திச்\s*சென்ற|தாக்கிய|வெட்டிய|குத்திய|அடித்த|உதைத்த|கொன்ற|கொன்று\s*புதைத்த|வெட்டிக்கொன்ற|"
        r"அடித்துக்கொன்ற|மிரட்டிய|அச்சுறுத்திய|திட்டிய|எரித்த|அத்துமீறிய|அத்துமீறி\s*நடந்த|சீண்டிய|கடித்த|பதுக்கிய|சூதாடிய|சேதப்படுத்திய|சூறையாடிய|நொறுக்கிய|காய்ச்சிய|வேட்டையாடிய|பயிரிட்ட|வளர்த்த|விற்ற|விற்க\s*முயன்ற|"
        r"விற்பனை\s*செய்த|மோதிக்கொண்ட|மோதிக்\s*கொண்ட|பரப்பிய|சுட்ட|வன்கொடுமை\s*செய்த|துன்புறுத்திய|ஆபாசமாகப்?\s*பேசிய|உடைத்த")
_DEED = (r"(?:திருட|திருடி|கொள்ளை|கொள்ளையடி|பறி|வழிப்பறி|கடத்த|தாக்கு|தாக்க|வெட்ட|வெட்டி|குத்த|கொலை|கொல்ல|மோசடி|ஏமாற்ற|அபகரி|கையாடல்|முறைகேடு|கள்ளநோட்டு|போலி|விற்க|விற்பனை|சூதாட|சூதாட்ட|சேவல்\s*(?:சண்டை|சூதாட்ட)|சீட்டு|லாட்டரி|"
         r"பாலியல்|சில்மிஷ|தொல்லை|தொந்தரவு|வன்கொடுமை|பலாத்கார|அத்துமீற|ஆபாச|ஈவ்டீசிங்|தகராறு|தகராறில்|ரகளை|அடிதடி|மிரட்டல்|மிரட்டி|கத்தி|அரிவாள்|ஆயுத|வாள்|துப்பாக்கி|லஞ்ச|கஞ்சா|போதை|மது|சாராயம்|குட்கா|புகையிலை|"
         r"மெத்தம்பெட்டமைன்|ரேஷன்\s*அரிசி|மணல்|மண்\s|தீ\s|கல்\s|வீடு\s*புகுந்து|புகுந்து|விபசார|விபச்சார|பதுக்கி|உண்டியல்|அவதூறு|குழந்தைத்?\s*திருமண|அனுமதியின்றி|சட்டவிரோத|உரிமமின்றி|லைசென்ஸ்|குடிபோதை|படம்|வீடியோ|"
         r"மான்\s|யானை|தந்தம்|வேட்டை|ரீல்ஸ்|நாடகம்|ஆக்கிரமி|செயலில்|குற்ற|ரேசில்)")
_PLAIN = (r"செய்த|அளித்த|கொடுத்த|எடுத்த|பிடித்த|வாங்கிய|பெற்ற|கேட்ட|குடித்த|அருந்திய|போட்ட|வைத்த|வைத்திருந்த|மறைத்து\s*வைத்திருந்த|ஆடிய|விளையாடிய|நடத்திய|நடத்தி\s*வந்த|காட்டிய|அனுப்பிய|வீசிய|எறிந்த|அள்ளிய|வெட்டி\s*எடுத்த|"
          r"ஈடுபட்ட|ஈடுபட்டு\s*வந்த|ஈடுபட்டிருந்த|முயன்ற|முயற்சித்த|வந்த|சென்ற|விட்ட|கொண்டிருந்த|திரிந்த|சுற்றிய|சுற்றித்\s*திரிந்த|சுற்றித்திரிந்த|ஓட்டிய|தயாரித்த|பயன்படுத்திய|புகுந்த|பேசிய|புதைத்த|பதிவிட்ட|தள்ளிய|ஊற்றிய|வழங்கிய|எடுத்துச்\s*சென்ற|கொண்டு\s*சென்ற|திட்டமிட்ட|திட்டம்\s*தீட்டிய|இருந்த")
# never a deed someone is charged with in the sense of this rule: a protest, an escape, a crash, the police's own work, a complaint
_NOT = re.compile(r"கேக்|போராட்ட|மறியல|முற்றுகை|ஆர்ப்பாட்ட|தர்ணா|உண்ணாவிரத|பேரணி|ரோந்து|சோதனை|தேடுதல்|விசாரணை|ஆய்வு|புகார்|மனு\s|தலைமறைவ|தப்பி|தப்ப\s|பதுங்கி|மோதிய|மோதி\s|விபத்து|கவிழ்|தீர்ப்ப|பணியில்|பணிபுரி|பாதிக்கப்பட்ட|உயிரிழந்த|காயமடைந்த|"
                  r"சிகிச்சை|மீட்ட|மீட்பு|பறிமுதல்|கைப்பற்ற|கைதான|வழக்கில்\s*(?:கைது|தேட)")
_PRP = rf"(?:{_ACT}|{_PLAIN})"

# ---- what follows: this person is arrested, booked, searched or in custody (in the same part of the sentence)
_STOP = re.compile(r"கொலை|பலி|உயிரிழ|காயம்|படுகாய|சாவு|மரண|தாக்கப்பட்|தாக்குதல்|தற்கொலை")
_TAKEN = r"(?:கைது(?!\s*(?:செய்ய(?:க்|வும்|\s*வேண்டும்|ப்பட\s*வேண்டும்)|செய்திட))|கைதானா|கைதாகி|கைதாகினர்|சிக்கின|சிக்கியுள்|சிக்கிய|பிடிபட்|மடக்கிப்?\s*பிடி|பிடித்து|பிடித்த|சிறையில்|சிறை(?:வாசம்)?(?=\s*$|[.:;,])|குண்டர்|குண்டாஸ்|ஜாமீன|ஜாமின|போலீஸ்\s*காவல|காவலில்|சஸ்பெண்ட்|பணியிடை)"
_CASE = r"மீது[^.:;]{0,60}?(?:வழக்கு|குண்டர்|குண்டாஸ்|நடவடிக்கை)"
_MID = r"[^.:;\n]{0,90}?"
_AFTER = re.compile(rf"(?P<mid>{_MID})(?:{_TAKEN}|{_CASE})")
_SEARCH = re.compile(r"[^.:;\n]{0,70}?(?:தேடி|தேடும்|வலைவீசி|வலை\s*வீச)")
_KNOWN = re.compile(r"மகன|மகள|மனைவி|கணவ|தந்தை|தாய|நண்ப|தம்பி|அண்ணன|சகோதர|மருமக|மாம|காதல|டிரைவ|ஓட்டு|ஊழிய|ஆசிரிய|உரிமையாள|என்பவ|ரவுடி")

_PAIR = re.compile(rf"{_W}(?P<act>{_PRP})\s+(?P<gap>{_GAP})(?P<who>{_WHO})")
# 'கஞ்சா செடி வளர்த்தவர் கைது': the deed and the person in one word
_ONE = re.compile(rf"{_W}(?P<act>{_PRP})(?P<end>வர்கள்|வர்களை[கசதப]?்?|வர்களையும்|வர்|வரை[கசதப]?்?|வரையும்|வன்|வனை[கசதப]?்?|ோர்|ோரை[கசதப]?்?|வர்கள்\s*மீது|வர்\s*மீது){_E}")

_VERDICT = re.compile(r"(?:\d+|ஓர்|ஓரா|ஒரு|இரு|இரட்டை|மூன்று)\s*(?:ஆண்டு|ஆண்டுகள்|மாத|மாதம்|மாதங்கள்)\S*\s*(?:கடுங்காவல்\s*|சாதாரண\s*)?(?:சிறை|தண்டனை)|ஓராண்டு\s*(?:சிறை|கடுங்)|ஆயுள்\s*(?:சிறை|தண்டனை)|மரண\s*தண்டனை|தூக்கு\s*தண்டனை|தண்டனை\s*(?:விதி|பெற்ற|வழங்க)|குற்றவாளி\S*\s*(?:என|என்று)\s*(?:\S+\s+)?(?:தீர்ப்ப|நீதி|உறுதி|அறிவி)|"
                      r"குற்றம்\s*நிரூபிக்கப்பட்ட|குற்றச்சாட்டு\s*நிரூபிக்க|\b(?:convicted|sentenced)\b", re.I)
_MAYBE = re.compile(r"விதிக்கப்படும்|விதிக்கலாம்|வழங்கப்படும்|வரை\s*(?:சிறை|தண்டனை)|கிடைக்கும்|எச்சரி|வேண்டும்|நிரூபிக்கப்படும்\s*வரை")
_LEGAL_LINE = re.compile(r"⚖|நிரூபிக்கப்படும்\s*வரை|நிரூபிக்கப்பட்டால்")


def _hard(word):
    """the sound that joins: 'வளர்த்ததாக' + 'தொழிலாளி' -> 'வளர்த்ததாகத் தொழிலாளி'"""
    w = word.lstrip("'‘“\"(")
    return w[0] + "்" if w and w[0] in "கசதப" else ""


def _as_said(act):
    return re.sub(r"\s+", " ", act) + "தாக"


# what is sold, kept or broken without any fault: 'நிலத்தை விற்க முயன்றார்', 'ஆடு வளர்த்த வாலிபர்'
_HARMLESS = re.compile(r"(?:நில|வீட்டை|வீடு|மனை|சொத்து|தோட்ட|விவசாய|பயிர்|காய்கறி|பழ|பூ|ஆடு|ஆட்டை|மாடு|மாட்டை|கோழி|நாய்|தேங்காய்|கல்|சாதனை)\S*\s+(?:\S+\s+)?$")
_WEAK = r"விற்ற|விற்க\s*முயன்ற|விற்பனை\s*செய்த|வளர்த்த|உடைத்த|அடித்த|பரப்பிய|சுட்ட"


def _is_deed(act, before, charged=False):
    """does a person stand charged with this, or is it an ordinary verb; charged = this very person is arrested or booked in the same sentence"""
    near = " ".join(re.split(r"[.:;\n]", before)[-1].split()[-5:])
    if _NOT.search(act) or _NOT.search(" ".join(near.split()[-2:])):
        return False
    if re.fullmatch(_ACT, act):
        if not re.fullmatch(_WEAK, act) or re.search(_W + _DEED, " " + re.split(r"[.\n]", before)[-1] + " "):
            return True
        return charged and not _HARMLESS.search(before)
    return bool(re.search(_W + _DEED, " " + near + " "))


def _taken(rest, who):
    """is this person arrested, booked or searched for in the rest of the sentence"""
    m = _AFTER.match(rest)
    if m and not _STOP.search(m.group("mid")) and not re.search(r"கோரி|வலியுறுத்|வேண்டும்", rest[:m.end() + 25]):
        return True
    m = _SEARCH.match(rest)
    return bool(m and _KNOWN.search(who) and not _STOP.search(m.group(0)))


def _people(story_text):
    """'2 பேர்' when the news says one number of arrested people, else 'சிலர்'"""
    n = set(re.findall(r"(\d+)\s*பேர்?\S*\s+(?:\S+\s+){0,3}?கைது", story_text))
    return f"{n.pop()} பேர்" if len(n) == 1 else "சிலர்"


def _someone(end, whole):
    """(the person in general in the same case) for the ending of 'வளர்த்தவர்', 'வளர்த்தவரைப்', 'திருடியவர்கள்'"""
    many = "கள்" in end or "களை" in end or end.startswith("ோ")
    who = _people(whole) if many else "ஒருவர்"
    tail = re.search(r"ையும்$|ை[கசதப]்$|ை$|\s*மீது$", end)
    tail = tail.group(0) if tail else ""
    if tail.strip() == "மீது":
        return who + " மீது"
    return (who[:-1] + tail) if tail else who


# ---- a whole sentence that says the deed as a fact, after somebody is arrested or booked in the same news
_DONE = re.compile(rf"(?P<stem>[{_TA}]*?)(?P<end>ியுள்ளார்|ியுள்ளனர்|ியிருந்தார்|ியிருந்தனர்|ியிருக்கிறார்|ினார்|ினர்|ினான்|ினாள்|த்தார்|த்தனர்|த்துள்ளார்|த்துள்ளனர்|த்திருந்தார்|த்திருந்தனர்|த்தான்|ட்டார்|ட்டனர்|ட்டுள்ளார்|ட்டுள்ளனர்|ட்டிருந்தார்|"
                   r"ற்றார்|ற்றனர்|ற்றுள்ளார்|ற்றுள்ளனர்|ன்றார்|ன்றனர்|ன்றுள்ளார்|ன்றுள்ளனர்|ந்தார்|ந்தனர்|ந்துள்ளார்|ந்துள்ளனர்|ய்தார்|ய்தனர்|ய்துள்ளார்|ய்துள்ளனர்|ண்டார்|ண்டனர்|ண்டுள்ளார்|ண்டுள்ளனர்)(?P<dot>[.!]?\s*)$")
_JOIN = ((r"^ியிருந்தா|^ியிருந்தன", "ியிருந்த"), (r"^த்திருந்தா|^த்திருந்தன", "த்திருந்த"), (r"^ட்டிருந்தா", "ட்டிருந்த"), (r"^ி", "ிய"), (r"^த்", "த்த"), (r"^ட்", "ட்ட"), (r"^ற்", "ற்ற"), (r"^ன்", "ன்ற"), (r"^ந்", "ந்த"), (r"^ய்", "ய்த"), (r"^ண்", "ண்ட"))
_SAY = ("தாகக் கூறப்படுகிறது", "தாகத் தெரிகிறது", "தாகச் சொல்லப்படுகிறது")
_SAID = re.compile(r"தாக(?:க்|ச்|த்|ப்)?(?![஀-௿])|தாகவும்|ததாக|வதாக|என்று|கூறப்படு|தெரிகிறது|சொல்லப்படு|குற்றச்சாட்டு|குற்றம்\s*சாட்ட|சந்தேக|புகார்|புகாரில்|தகவல்")
_POLICE = re.compile(r"போலீசார்(?![஀-௿])|காவல்\s*துறையினர்(?![஀-௿])|காவல்துறையினர்(?![஀-௿])|அதிகாரிகள்(?![஀-௿])|தனிப்படையினர்|வனத்துறையினர்|நீதிமன்ற|நீதிபதி|மாஜிஸ்திரேட்|பொதுமக்கள்|அக்கம்\s*பக்கத்தினர்|உறவினர்கள்(?![஀-௿])")
_FLED = re.compile(r"தப்பி|தப்பிச்|ஓடி|ஓட்டம்")


def _sentence(s, n):
    """the sentence with its deed as an allegation; n = how many were already put this way (the words change)"""
    m = _DONE.search(s)
    if not m or _SAID.search(s) or _UNKNOWN.search(s) or _POLICE.search(s) or _VERDICT.search(s):
        return s
    join = next(to for rx, to in _JOIN if re.search(rx, m.group("end")))
    last = m.group("stem") + join
    before = s[:m.start()]
    tail = " ".join(before.split()[-6:])
    act = next((a for a in (" ".join((before.split()[-1:] + [last])), last) if re.fullmatch(_PRP, a)), "")
    deed = bool(act) and _is_deed(act, before[:len(before) - (len(act) - len(last))] if act != last else before)
    if not deed and re.search(r"(?:தப்பி|தப்பிச்|ஓடி|சென்ற|விட்ட|கொண்ட|வந்த)", tail.split()[-1] + " " + last if tail else last):
        deed = bool(re.search(_W + r"(?:திருடி|பறித்து|கொள்ளையடித்து|வெட்டி|குத்தி|தாக்கி|அடித்து|கொன்று|மிரட்டி|கடத்தி|ஏமாற்றி|உடைத்து|எரித்து|தீ\s*வைத்து|அத்துமீறி|சூறையாடி)\S*", tail)) and not _NOT.search(re.sub(r"தப்பி\S*|தப்ப\s", "", tail))
    if not deed:
        return s
    return before + last + _SAY[n % len(_SAY)] + (m.group("dot") or "")


# ---- labels of guilt. The ending goes over to the new word: 'குற்றவாளியை' -> 'சம்பந்தப்பட்டவரை', 'குற்றவாளிகளுக்கு' -> 'சம்பந்தப்பட்டவர்களுக்கு'
_OFFENDER = re.compile(rf"(?:(?P<fled>{_W}தலைமறைவு|{_W}தலைமறைவான|{_W}தலைமறைவாக\s+(?:இருந்த|உள்ள))\s+|(?P<main>{_W}முக்கிய\s+|{_W}முதல்\s+))?{_W}(?:பழங்)?குற்றவாளி(?P<end>[{_TA}]*)")
_ACCUSED = re.compile(rf"{_W}(?:முக்கிய\s+|முதல்\s+)?குற்ற(?:ம்\s*|ஞ்\s*)சாட்டப்பட்ட(?:(?P<end>(?:வர|ோர)[{_TA}]*)|(?=\s+(?:{_PERSON}|[{_TA}]+\s+என்ப)))")
_NOT_LABEL = re.compile(r"அல்ல|இல்லை|(?:கருத|கருதப்ப)")
_THIEF = re.compile(rf"{_W}(?P<what>திருட|கொள்ளைய|மோசடிக்கார|கொலைகார)(?P<who>ன்|ர்|ர்கள்|ன(?:ை[கசதப]?்?)|ர(?:ை[கசதப]?்?)|ர்கள(?:ை[கசதப]?்?)){_E}(?=(?P<then>[^.:;\n]{{0,45}}?(?:கைது(?!\s*செய்ய)|தேடி|தேடும்|தேடுகின்ற)))")
_IN_CASE = {"திருட": "திருட்டு வழக்கில்", "கொள்ளைய": "கொள்ளை வழக்கில்", "மோசடிக்கார": "மோசடி வழக்கில்", "கொலைகார": "கொலை வழக்கில்"}
_DEALER = re.compile(rf"{_W}(?P<what>கஞ்சா|போதை\s*மாத்திரை|போதைப்?பொருள்|சாராய|லாட்டரி|குட்கா|மது)\s*வியாபாரி(?P<end>கள்|யை[கசதப]?்?|களை[கசதப]?்?|){_E}(?=[^.:;\n]{{0,45}}?கைது(?!\s*செய்ய))")


def _ending(stem, end):
    """'குற்றவாளி' + end put on a word in -ர்: ('நபர', 'யை') -> 'நபரை', ('நபர', 'களுக்கு') -> 'நபர்களுக்கு'"""
    if not end:
        return stem + "்"
    if end.startswith("கள"):
        return stem + "்" + end
    if end.startswith("க்"):
        return stem + "ு" + end
    return stem + end[1:] if end.startswith("ய") else stem + "் " + end


def _label(s, whole, arrested):
    """no label of guilt on the person: 'குற்றம் சாட்டப்பட்டவர்' -> 'கைதானவர்' (somebody is arrested) or 'சம்பந்தப்பட்டவர்', 'திருடன் கைது' -> 'திருட்டு வழக்கில் ஒருவர் கைது'"""
    def accused(m):
        if re.match(r"\s*(?:மட்டுமே|மட்டும்|தான்)(?![஀-௿])", s[m.end():]):
            return m.group(0)      # 'கைதானவர் குற்றம் சாட்டப்பட்டவர் மட்டுமே' is the legal sentence itself
        to = "கைதான" if arrested and not re.search(r"கைது|தேடி|தேடும்|பிடிக்க|வேண்டும்|வலியுறுத்|கோரி", s) else "சம்பந்தப்பட்ட"
        return to + re.sub(r"^ோர", "வர்கள", m.group("end") or "")

    def offender(m):
        end, rest = m.group("end"), s[m.end():m.end() + 30]
        if _NOT_LABEL.search(rest) or re.match(r"\s*(?:என|என்று)(?![஀-௿])", rest):
            return m.group(0)
        if m.group("fled"):
            return "தலைமறைவாக இருந்த " + _ending("நபர", end)
        if m.group("main"):
            return m.group("main") + _ending("நபர", end)
        before = s[:m.start()].split()[-1:] or [""]
        if re.search(r"(?:ந்த|ட்ட|டும்|கும்|ிய|த்த|ற்ற|ான|ுள்ள|க்கு)$", before[0]):
            return _ending("நபர", end)
        if not end and re.match(r"\s*கைது", rest):
            return "ஒருவர்"
        if end.startswith("கள") and not arrested and not re.search(r"கைது|தேடி|தேடும்|பிடி|பிடிபட|தண்டனை|கண்டுபிடி", s):
            return "குற்றங்களில் ஈடுபடுவோர" + {"கள்": "்", "களுக்கு": "ுக்கு"}.get(end, end[2:])
        return _ending("சம்பந்தப்பட்டவர", end)

    def thief(m):
        end = m.group("who")
        if "கைது" in m.group("then"):
            return _IN_CASE[m.group("what")] + " " + _someone("வ" + end.replace("ன", "ர"), whole)
        return ("" if "மர்ம" in s[:m.start()] else "மர்ம ") + "நப" + end.replace("ன", "ர")

    def dealer(m):
        before = s[:m.start()].rstrip()
        if before.endswith((",", "மற்றும்")) or re.search(r"(?:ான|ிய|ந்த)$", before):      # one of a list, or 'தலைமறைவான கஞ்சா வியாபாரி'
            return m.group(0).replace("வியாபாரி", "வழக்கு நபர்" if m.group("end") in ("", "கள்") else "வியாபாரி")
        who = _someone("வர" + {"": "்"}.get(m.group("end"), "்" + m.group("end") if m.group("end").startswith("கள") else m.group("end")[1:]), whole)
        return re.sub(r"சாராய$", "சாராயம்", m.group("what")) + " விற்றதாக" + _hard(who) + " " + who

    return _DEALER.sub(dealer, _THIEF.sub(thief, _OFFENDER.sub(offender, _ACCUSED.sub(accused, s))))


def _phrase(s, whole):
    """'கஞ்சா விற்ற 2 பேர் கைது' -> 'கஞ்சா விற்றதாக 2 பேர் கைது' in one line or sentence"""
    for _ in range(4):
        hit = None
        for m in _PAIR.finditer(s):
            if _UNKNOWN.search(m.group("gap") + m.group("who")) or re.search(r"போலீசா|போலீஸார்", m.group("gap")):
                continue
            if _is_deed(m.group("act"), s[:m.start()], True) and _taken(s[m.end():], m.group("who")):
                new, end = _as_said(m.group("act")), m.end("act")
                bare = re.match(rf"\s+(?:நபர்\s+(?=ஒருவ|இருவ)|நபர்(?P<many>கள்|களை[கசதப]?்?|களையும்)?{_E}|நபர(?P<one>ை[கசதப]?்?|ையும்){_E})", s[end:]) if not m.group("gap") else None
                if bare:      # 'மோசடி செய்த நபர் கைது' -> 'மோசடி செய்ததாக ஒருவர் கைது'
                    who = "" if s[end:].split()[0] == "நபர்" and re.match(r"ஒருவ|இருவ", s[end + bare.end():]) else _someone("வர" + (bare.group("one") or "்" + (bare.group("many") or "")), whole)
                    new, end = new + _hard(who) + (" " + who).rstrip() + (" " if not who else ""), end + bare.end()
                else:
                    new += _hard(s[end:].lstrip())
                hit = (m.start(), end, new)
                break
        if not hit:
            for m in _ONE.finditer(s):
                rest = s[m.end():]
                if m.group("end").strip().endswith("மீது"):
                    rest = "மீது" + rest
                if re.search(r"ரை|னை|ோரை", m.group("end")) and re.match(rf"\s+(?:\S+\s+){{0,4}}?(?:{_PRP})(?:\s|தாக|வர|வன|ோர)", rest):
                    continue      # 'திட்டியவரைக் கொன்ற மகன் கைது': he is the victim, not the arrested one
                if _is_deed(m.group("act"), s[:m.start()], True) and _AFTER.match(rest) and _taken(rest, ""):
                    who = _someone(m.group("end"), whole)
                    hit = (m.start(), m.end(), _as_said(m.group("act")) + _hard(who) + " " + who)
                    break
        if not hit:
            return s
        s = re.sub(r"(?<=ஒருவர்) சிறை(?=\s*[.!]?\s*$)", " கைது", s[:hit[0]] + hit[2] + s[hit[1]:])      # 'செய்தவர் சிறை': no court has sent him there
    return s


# ---- what the police found out is what they say: 'கஞ்சா விற்றது தெரியவந்தது' -> 'கஞ்சா விற்றதாகப் போலீஸ் தரப்பில் கூறப்படுகிறது'
_FOUND = re.compile(rf"{_W}(?P<act>{_PRP})(?:து|தும்)\s+(?:(?:போலீஸ்\s+|போலீசார்\s+|போலீசாரின்\s+)?விசாரணையில்\s+)?(?P<how>(?:தெரிய\s*வந்(?:தது|துள்ளது)|கண்டு\s*பிடிக்கப்பட்(?:டது|டுள்ளது)|உறுதி(?:யானது|யாகியுள்ளது|\s*செய்யப்பட்டது)|அம்பலம்?(?:ானது|ாகியுள்ளது|\s*ஆனது)?|வெளிச்சத்துக்கு\s*வந்தது)(?P<dot>\s*[.!]?\s*)$"
                    r"|(?P<then>தெரிய\s*வந்த(?:தை|தால்|தையடுத்து|தைத்)))")
# 'கடத்தலில் ஈடுபட்டு வந்ததால் ... குண்டர் சட்டத்தில் கைது' -> 'ஈடுபட்டு வந்ததாகக் கூறி ...'
_BECAUSE = re.compile(rf"{_W}(?P<act>{_PRP})(?:தால்|தற்காக|தையடுத்து|தை\s+அடுத்து)(?P<mark>,?)(?={_MID}(?:{_TAKEN}|நடவடிக்கை|{_CASE}))")
_MAN_LINE = re.compile(rf"{_W}(?P<act>{_PRP})(?:வர்கள்|வர்|வன்|ோர்|\s+(?P<who>நபர்கள்|நபர்|வாலிபர்|இளைஞர்|கும்பல்|மகன்|மகள்|கணவர்|கணவன்|மனைவி|டிரைவர்|ஓட்டுநர்|ஊழியர்|தொழிலாளி|ஆசிரியர்|(?P<many>\d+)\s*பேர்))\s*$")


def _found(s, short):
    m = _FOUND.search(s)
    if not m or _UNKNOWN.search(s) or not _is_deed(m.group("act"), s[:m.start()]):
        return s
    if m.group("then"):
        return s[:m.start()] + _as_said(m.group("act")) + "த் " + s[m.start("then"):]
    return s[:m.start()] + _as_said(m.group("act")) + ("த் தகவல்" if short else "ப் போலீஸ் தரப்பில் கூறப்படுகிறது") + (m.group("dot") or "")


def _because(s):
    m = _BECAUSE.search(s)
    if not m or _UNKNOWN.search(s) or _STOP.search(s[m.end():]) or not _is_deed(m.group("act"), s[:m.start()], True):
        return s
    return s[:m.start()] + _as_said(m.group("act")) + "க் கூறி" + s[m.end("mark"):]


def _parts(story):
    sp = story.get("slides_spec") or {}
    try:
        sp = json.loads(sp) if isinstance(sp, str) else sp
    except Exception:
        sp = {}
    sp = sp if isinstance(sp, dict) else {}
    cards = [re.sub(r"<[^>]+>", "", str(x)) for sl in sp.get("slides") or [] if isinstance(sl, dict) for x in [sl.get("title") or ""] + list(sl.get("lines") or [])]
    return [str(story.get("headline_ta") or story.get("tamil_headline") or ""), str(sp.get("hl1") or ""), str(sp.get("hl2") or ""), str(story.get("reel_script") or ""), *cards, str(story.get("caption") or "")]


def _proved(text):
    """a court has spoken: then the fact is told as a fact"""
    return any(_VERDICT.search(x) and not _MAYBE.search(x) for x in re.split(r"(?<=[.!?])\s+|\n", text))


_SOMEONE_TAKEN = re.compile(rf"(?:{_WHO}|அவரை|அவர்களை|இவரை)[^.:;\n]{{0,60}}?(?:கைது(?!\s*செய்ய(?:க்|வும்|\s*வேண்டும்))|சிறையில்)|{_WHO}\s*மீது[^.:;\n]{{0,50}}?வழக்கு|கைது\s*செய்யப்பட்ட(?:வர|ார|ன)|கைதான(?:வர|ார)")


def _someone_taken(text):
    """somebody in this news is arrested or booked (not only unknown persons)"""
    return any(not _UNKNOWN.search(m.group(0)) and not re.search(r"கோரி|வலியுறுத்", text[m.start():m.end() + 30]) for m in _SOMEONE_TAKEN.finditer(text))


_SPLIT = re.compile(r"((?<=[^.\s][^.\s][^.\s][.!?])\s+|\n)")


def _text(s, whole, taken, count, sentences):
    """every sentence of a text"""
    out = []
    for x in _SPLIT.split(s):
        if not x or _SPLIT.fullmatch(x) or _LEGAL_LINE.search(x) or x.lstrip().startswith("#"):
            out.append(x)
            continue
        y = _label(_phrase(x, whole), whole, taken)
        if taken and y == x:
            y = _because(_found(y, not sentences))
        if sentences and taken and y == x:
            z = _sentence(y, count[0])
            count[0] += z != y
            y = z
        out.append(y)
    return "".join(out)


def _card(x, whole, taken):
    """a card is short: 'நகையைப் பறித்தார்' -> 'நகையைப் பறித்ததாகப் புகார்'"""
    bold = re.findall(r"<b>([^<]*)</b>", x)
    plain = re.sub(r"</?b>", "", x)
    if "<" in plain:
        return x
    y = _text(plain, whole, taken, [0], False)
    if y == plain and taken and not _UNKNOWN.search(plain):
        said = "தாகப் புகார்" if "புகார" in whole else "தாகத் தகவல்"
        z = _sentence(plain, 0)
        y = z.replace(_SAY[0], said) if z != plain else plain
        m = _MAN_LINE.search(plain) if y == plain else None
        if m and _is_deed(m.group("act"), plain[:m.start()], True) and not _SAID.search(plain):      # only a man and his deed: 'தந்தையை வெட்டிய மகன்', 'கஞ்சா விற்ற 27 பேர்'
            y = plain[:m.start()] + re.sub(r"\s+", " ", m.group("act")) + (f"தாக {m.group('who')}" if m.group("many") else said)
    if y == plain:
        return x
    for b in bold:      # the yellow words stay yellow
        if b and y.count(b) == 1:
            y = y.replace(b, f"<b>{b}</b>")
    return y


def repair(story):
    """a copy of the story told as an allegation, or the story itself"""
    try:
        whole = "\n".join(_parts(story))
        if not re.search(r"கைது|வழக்கு|சிறை|தேடி|பிடிபட்|சிக்கின|சிக்கிய|குண்ட|குற்றவாளி|குற்றம்\s*சாட்ட|குற்றஞ்சாட்ட|சஸ்பெண்ட்", whole) or _proved(whole):
            return story
        taken = _someone_taken(whole)
        out = dict(story)
        for k in ("headline_ta", "tamil_headline"):
            if isinstance(out.get(k), str):
                out[k] = _text(out[k], whole, taken, [0], False)
        for k in ("reel_script", "caption"):
            if isinstance(out.get(k), str):
                out[k] = _text(out[k], whole, taken, [0], True)
        sp = out.get("slides_spec")
        as_text = isinstance(sp, str)
        sp = json.loads(sp if as_text else json.dumps(sp, ensure_ascii=False)) if sp else None
        if isinstance(sp, dict):
            was = json.dumps(sp, ensure_ascii=False)
            one, two = str(sp.get("hl1") or ""), str(sp.get("hl2") or "")
            for k in ("hl1", "hl2"):
                if isinstance(sp.get(k), str) and sp[k]:
                    sp[k] = _card(sp[k], whole, taken)
            both = _phrase(f"{one} {two}", whole) if one and two and not re.search(r"[.:;]\s*$", one) else ""
            if both and both != f"{one} {two}" and both.endswith(two) and _phrase(two, whole) == two and _phrase(one, whole) == one:      # the two lines are one sentence: 'கஞ்சா விற்ற வாலிபர்' / 'போலீசாரால் கைது'
                sp["hl1"], sp["hl2"] = both[:-len(two)].rstrip(), two
            for sl in sp.get("slides") or []:
                if not isinstance(sl, dict):
                    continue
                if isinstance(sl.get("title"), str):
                    sl["title"] = _card(sl["title"], whole, taken)
                if isinstance(sl.get("lines"), list):
                    sl["lines"] = [_card(x, whole, taken) if isinstance(x, str) else x for x in sl["lines"]]
            if json.dumps(sp, ensure_ascii=False) != was:
                out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
        return out
    except Exception as e:
        print("what a person is said to have done was not put as an allegation:", str(e)[:100], flush=True)
        return story


def line(s, whole=""):
    """one line of a poster, made from the caption"""
    try:
        whole = whole or s
        return s if _proved(whole) else _card(s, whole, _someone_taken(whole))
    except Exception:
        return s


WHY = ("says as a fact that an arrested or booked person did it ('{}') - nothing is proved yet: write '... செய்ததாக <person> கைது', '... தாக்கியதாக ... மீது வழக்கு', or end with "
       "'... செய்ததாகக் கூறப்படுகிறது'; never குற்றவாளி or குற்றம் சாட்டப்பட்டவர் for the person")


def told(t):
    """known_issues check; a fault in the check itself never stops a news"""
    try:
        story = {"headline_ta": t.get("headline") or "", "reel_script": t.get("script") or "", "caption": t.get("caption") or "",
                 "slides_spec": {**dict(zip(("hl1", "hl2"), list(t.get("hook") or []) + ["", ""])), "slides": [{"lines": list(t.get("cards") or [])}]}}
        new = repair(story)
        for k in ("headline_ta", "reel_script", "caption"):
            if new[k] != story[k]:
                a, b = _SPLIT.split(story[k]), _SPLIT.split(new[k])
                return f"{dict(headline_ta='headline', reel_script='script').get(k, k)} " + WHY.format(next((x for x, y in zip(a, b) if x != y), story[k])[:90])
        if new["slides_spec"] != story["slides_spec"]:
            a, b = ([d["hl1"], d["hl2"], *d["slides"][0]["lines"]] for d in (story["slides_spec"], new["slides_spec"]))
            return "screen text " + WHY.format(next((x for x, y in zip(a, b) if x != y), "")[:90])
    except Exception as e:
        print("allegations not checked:", str(e)[:100], flush=True)
    return ""
