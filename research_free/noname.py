"""owner 31 Dec ("the accused person's details are not told in the script, the voice, everywhere - tell that news in general"; viewers write every day):
in a crime or suicide news no private person is named - not the accused, not the victim, not a relative or a witness. The accused is 'ஒருவர்' or what the
person does ('ஆம்புலன்ஸ் டிரைவர் ஒருவர்'), from a town, never the exact area. What happened, where it happened and what the police did is told as before;
who wants more comments LINK and gets the paper's own report as a private message (poster/linkdm.py).

Named as before: a politician, a government officer or another holder of a public office (also when accused: a bribe, a scam), the police and the court, a
person the police ask the public to look for. An accident's dead, a missing person, an honoured person are no crime news.

  named(t)      known_issues check: the private people a crime news names
  repair(story) one person in simple forms is put right by code ('ராஜா என்பவரை' -> 'ஒருவரை', later 'ராஜாவை' -> 'அவரை'); a news with more people, or a
                form not known here, stays as it is and is written again (autofix.py)
Same file on all 7 pages."""
import json
import re

try:
    import pocso as _p
except ImportError:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
    import pocso as _p

_TA = "஀-௿"
CRIME = re.compile(r"கைது|(?<!தற்)கொலை|கொன்ற|திருட்டு|திருடி|திருட\s*முய|பூட்டை\s*உடை|முறைகேடு|ஊழல்(?!\s*(?:ஒழிப்பு|தடுப்பு))|கள்ளச்ச|கொள்ளை|வழிப்பறி|பறித்த|பறிப்பு|மோசடி|(?<![஀-௿])கடத்த(?!ூர)|பதுக்கி|பறிமுதல்|கஞ்சா|போதைப்?\s*(?:பொருள்|மாத்திரை)|குட்கா|லாட்டரி\s*வி|தாக்கி|தாக்குதல்|தாக்கப்பட்ட|"
                   r"கத்தி(?:யால்|க்குத்து)|(?<![஀-௿])(?:குத்தி|வெட்டி|வெட்டு(?!க்கிளி))|மிரட்ட|கொலை\s*முயற்சி|குண்டர்|குண்டாஸ்|ரவுடி|தலைமறைவ|வழக்குப்?\s*(?:பதிவு|ப்பதிவு)|மீது\s*வழக்கு|போலீசில்\s*புகார்|சிறை(?:யில்|\s*தண்டனை)|(?:ஆண்டு|மாதம்|மாத)(?:கள்)?\s*சிறை|ஆயுள்\s*தண்டனை|தீ\s*வைத்த|"
                   r"தற்கொலை|உயிரை\s*மாய்|விபரீத\s*முடிவு|கள்ளக்காத|தகராறு|அடிதடி|கைகலப்பு|வரதட்சணை|பாலியல்|போக்சோ|போக்ஸோ|தொந்தரவு|சில்மிஷ|ஏமாற்றி|சூதாட்ட|சூதாடி|மது\s*விற்|விபச்சார|விபசார|பாலியல்\s*தொழில்")
# these words, but no crime: an animal, lightning or current that struck, trees that were cut, a protest or a memorial
NO_CRIME = re.compile(r"(?:யானை|[஀-௿]*[ெஎ]ருமை|சிறுத்தை|புலி|கரடி|நாய்|மாடு|காளை|குரங்கு|தேனீ|குளவி|பாம்பு|முதலை|மின்னல்|மின்சாரம்|இடி|புயல்|கனமழை|வெயில்|நோய்|வைரஸ்)[஀-௿]*\s+(?:கூட்டம்\s+)?தாக்கி|(?:பூச்சி|புழு|நோய்|வைரஸ்|சைபர்)[஀-௿]*\s*தாக்குதல்|மரங்கள்?\s*வெட்ட|(?:கேக்|ரிப்பன்|மரம்|குழி|ஏரி)\s*வெட்டி|அலகு\s*குத்தி|"
                      r"ஆர்ப்பாட்ட|போராட்ட|மறியல்|உருவ\s*பொம்மை|நினைவு\s*தின|நினைவேந்தல்|விழிப்புணர்வு|ஆலோசனைக்\s*கூட்ட|பாராட்டு")
_HARD = re.compile(r"கைது|(?<!தற்)கொலை|கொள்ளை|கொன்ற|திருட்டு|மோசடி")
# owner 2 Jan 2027 (Coimbatore RN-1733 'கோவை கொடூரம்: சுவாதியின் ஆண் நண்பரிடம் போலீசார் தீவிர விசாரணை', a murder case without the word): a cruelty, or the police question
# somebody. An accident, a body that was found or a fire with "the police investigate" is no crime news
QUESTIONED = re.compile(r"(?:நண்பர்?|நபர்?|கணவர்?|கணவன்|மனைவி|உறவினர்?|காதலன்|காதலி|தோழி|வாலிபர்?|இளைஞர்?|பெண்|ஊழியர்?)(?:இ?டம்|ிடம்|யிடம்|களிடம்)\s+(?:போலீசார்?|போலீஸ்|காவல்\s*துறை\S*)?\s*(?:தீவிர\s*|தொடர்\s*)?விசாரணை")
ASKED = re.compile(r"கொடூர(?!\s*விபத்)|" + QUESTIONED.pattern)
NO_CASE = re.compile(r"விபத்|மோதி|கவிழ்ந்|தீப்பிடி|மின்சாரம்|மூழ்கி|சிறுத்தை|யானை|புலி|நாய்")
# a leader or an officer, an organisation's own news, a public appeal: names stay
PUBLIC = (r"அமைச்சர்|முதல்வர்|முதலமைச்சர்|எம்\.?\s?எல்\.?\s?ஏ\.?|எம்\.?\s?பி\.?|மேயர்|கவுன்சிலர்|வார்டு\s*உறுப்பினர்|ஊராட்சி\s*(?:மன்ற\s*)?(?:தலைவர்|செயலர்|செயலாளர்)|நகராட்சி\s*தலைவர்|பேரூராட்சி\s*தலைவர்|ஒன்றிய(?:ச்)?\s*(?:செயலாளர்|தலைவர்)|"
          r"மாவட்ட(?:ச்)?\s*(?:செயலாளர்|தலைவர்|பொருளாளர்)|நகர(?:ச்)?\s*செயலாளர்|கிளை(?:ச்)?\s*செயலாளர்|பொதுச்?\s*செயலாளர்|வேட்பாளர்|கட்சி|திமுக|அதிமுக|பாஜக|தவெக|பாமக|தேமுதிக|மதிமுக|விசிக|அமமுக|காங்கிரஸ்|நாதக|நாம்\s*தமிழர்|"
          r"தாசில்தார்|வட்டாட்சியர்|கிராம\s*நிர்வாக\s*அலுவலர்|வி\.?\s?ஏ\.?\s?ஓ\.?|ஆர்\.?\s?டி\.?\s?ஓ\.?|சார்பதிவாளர்|வருவாய்\s*ஆய்வாளர்|சர்வேயர்|நில\s*அளவையர்|ஆணையர்|கமிஷனர்|கமிஷ்னர்|கலெக்டர்|ஆட்சியர்|அதிகாரி|அலுவலர்|பொறியாளர்|புவியியலாளர்|செயல்\s*அலுவலர்|"
          r"இன்ஸ்பெக்டர்|ஆய்வாளர்|எஸ்\.?\s?ஐ\.?|எஸ்\.?\s?எஸ்\.?\s?ஐ\.?|எஸ்\.?\s?பி\.?|டி\.?\s?எஸ்\.?\s?பி\.?|டி\.?\s?ஐ\.?\s?ஜி\.?|ஐ\.?\s?ஜி\.?|கண்காணிப்பாளர்|ஏட்டு|காவலர்|போலீஸ்காரர்|தலைமைக்\s*காவலர்|நீதிபதி|மாஜிஸ்திரேட்|வழக்கறிஞர்|வக்கீல்|"
          r"டாக்டர்|மருத்துவர்|இயக்குநர்|இயக்குனர்|நடிகர்|நடிகை|பாடகர்|பாடகி|பேராசிரியர்|துணைவேந்தர்|தலைமை\s*ஆசிரியர்|சங்க(?:த்|ச்)?\s*(?:தலைவர்|செயலாளர்|நிர்வாகி)|நிர்வாகி|வனச்சரகர்|வனவர்|தலைமையில்|தலைமையிலான")
_BEFORE = re.compile(rf"(?:{PUBLIC})[{_TA}.]*,?\s+(?:[{_TA}.]+\s+)?(?:[{_TA}]{{1,3}}\.\s*)?$")
_AFTER = re.compile(rf"^[{_TA}]*\s*(?:\([^)]*\)\s*)?,?\s*(?:மற்றும்\s+[{_TA}.]+\s+)?(?:தலைமையில|{PUBLIC})")
APPEAL = re.compile(r"காணவில்லை|மாயம்|காணாமல்\s*போன|அடையாளம்\s*தெரிந்தால்|தகவல்\s*(?:தெரிந்தால்|தருபவர்)|லுக்\s*அவுட்")
_WHO = "|".join(("சிறுமி", "சிறுவன்", "மாணவி", "மாணவன்", "மாணவர்", "பெண்", "இளைஞர்", "வாலிபர்", "நபர்", "ஆசிரியர்", "முதியவர்", "மூதாட்டி", "தொழிலாளி", "விவசாயி", "வியாபாரி", "ஓட்டுநர்", "டிரைவர்", "ரவுடி", "ஆசாமி", "ஆண்"))
_CALLED = re.compile(rf"(?<![{_TA}])([{_TA}.]{{3,}}),?\s*(?:\(\s*(?:வயது\s*)?\d{{1,2}}(?:\s*வயது)?\s*\)\s*)?,?\s+(?:என்ப(?:வர|வன|வள)[{_TA}]*|என்பது|(?:என்ற|என்கிற)\s+(?:{_WHO})[{_TA}]*)")
# a street, a temple, a shop or a school with a person's name is no person
_THING = re.compile(r"^\s*(?:நகர|நகரி|காலனி|தெரு|வீதி|சாலை|ரோடு|பாளைய|புரம்|பட்டி|கோவில|கோயில|சுவாமி|சாமி|அம்மன்|ஆலய|மண்டப|மஹால்|பள்ளி|கல்லூரி|மருத்துவமனை|ஆஸ்பத்திரி|மில்|டெக்ஸ்|ஸ்டோர|டிராவல்|பேக்கரி|ஹோட்டல்|தியேட்டர|சிலை|படத்த|திரைப்பட|அணை|பஸ்|பேருந்து|விரைவு|எக்ஸ்பிரஸ்|நட்சத்திர|ஜெயந்தி|லே[- ]?அவுட்|கார்டன்|அவென்யூ|ஜுவல்ல|நகைக்கடை|பைனான்ஸ்|டிரஸ்ட்|அறக்கட்டளை|வனப்பகுதி|மலை)")
_LIST = re.compile(rf"(?<![{_TA}])((?:[{_TA}.]{{3,}}(?:\s*\(\s*\d{{1,2}}[^)]*\))?\s*,\s*){{0,6}}[{_TA}.]{{3,}}(?:\s*\(\s*\d{{1,2}}[^)]*\))?\s*,?\s*(?:மற்றும்\s+)?(?:[{_TA}.]{{3,}}(?:\s*\(\s*\d{{1,2}}[^)]*\))?\s+)?)ஆகிய(?:ோர|\s)")
_COMMON = re.compile(rf"^(?:{_WHO}|என்|இவர|அவர|ஒருவர|இருவர|மூவர|நால்வர|ஐவர|மர்ம|அடையாளம்|உறவினர|உரிமையாளர|மேலாளர|ஊழியர|காவலாளி|பணியாள|தம்பதி|தாய்|தந்தை|மகன்|மகள்|மனைவி|கணவர|கணவன்|சகோதர|நண்பர|காதல|மாமனார|மருமக|கடை|வீடு|பணம்|நகை|"
                     r"பகுதி|போலீ|அரசு|தனியார்|நிறுவன|வங்கி|கோவில்|பள்ளி|கல்லூரி|மற்றும்|உள்ளிட்ட|சேர்ந்த|வசிக்கும்|வயது|கூறி|தெரிய|வந்த|இருப்ப|என்ன|யார்|காரணம்|தகவல்|புகார்|வழக்கு|கைது|சேலம்|கோவை|ஈரோடு|கரூர்|திருச்சி|மதுரை|நாமக்கல்)")

# more given names, from our own stories of December (pocso.GIVEN has the usual ones); read in crime news only
MORE = frozenset(("வீரமணி மஞ்சு ரூபன் அகமது பாஷா செல்லப்பன் செல்வன் மார்ட்டின் ராஜ்மோகன் சுகுணா பாவாயி உசேன் வாசு குணா அழகேசன் ரஹ்மான் அக்பர் யசோதரன் ஹரிவிக்னேஷ் பன்னீர்செல்வம் ஆபித் ஷாபான் வாகீசன் பூங்கோதை பாபு சிவராமன் அஜ்மல் இளந்தமிழன் மலையாண்டி பிரிட்டோ மகாமணி யாகூப் சனூப் "
                  "அபுதாஹிர் சிவசுப்பிரமணியம் சாந்தா யூசப் யூசுப் ஜானகிராமன் ஜாவித்கான் செபாஸ்டின் முபாரக் மன்சூர் கிரிதரன் பொன்னையன் சண்முகவேலு மயில்வேனு முத்துச்செல்வம் ஆல்வின் நிதிகா மணியன் குமரப்பன் யாசிர் ராஜாராம் வினோவிஷால் மோனிகா புனிதா பவதாரணி புவனேஷ்வரி பூமிகா வைசாலி "
                  "நிவேதிகா சிவசஞ்சய் மனோன்மணி புஷ்பலதா ராமு குப்பாயி தீபனா நந்து பிரகாசம் ராதா ஹரினி விஷ்வா கனிஷ்கா சந்திரபோஸ் லோகு அங்கம்மாள் நிரஞ்சன் லெனின் சாரதி கெனிவினிஷ் அர்ஜூனன் ராஜகுமாரன் செல்லதுரை அமுதரங்கன் ஷாபி பஞ்சவர்ணம் சாஹித் பாசித் அம்சவேணி துருவ் பிரபுதாஸ் "
                  "நாசர் பூங்கோடி பாரசேத் ரீட்டா அப்துல்ஹாலிக் தமிழரசு பூர்வி குழந்தைவேலு புருஷோத்தமன் காஞ்சனா மாயா ஷோபா இனியவன் ஆதவ் யோகேஷ்வரன் சின்னதம்பி தியாகு ரிதீஷ் ரத்னா சுஹைல் பாசில் சர்தார் சர்புத்தீன் அம்சவள்ளி காஜாமொய்தீன் ரபீந்தர் கோகிலம் நடேசன் சிவசுப்பிரமணி "
                  "புருசோத்தமன் சிவானந்தம் சுபா கர்ணன் காளிதாஸ் புஷ்பவள்ளி வேதாந்த் அய்யணன் ஹம்சவர்த்தினி ரிதன்யா நாகவேணி மோகித் ரேஷ்மிகா ஷண்மிகா வெங்கடேஸ்வர் வினித் மணிமாது மலர்கொடி யோகானந்த் நந்தகோபால் சங்கவி கிறிஸ்டோபர் ஸ்ரீநாத் நிகில் லட்சிதா சஞ்சனா தேன்மொழி ஹரீஷ் மனீஷ் "
                  "உத்தமன் அப்துல் அப்துல்லா சோம்நாத் சாந்திலால் முகில் பத்மாவதி விஜி கதிர்வேலன் மோகன்பாபு நிர்மல் தவமணி சின்னம்மாள் நவ்ஷாத் ஆதிகேசவன் நந்தவிக்னேஷ் கோபிகிருஷ்ணா பூர்ணிமா வின்சென்ட் மருதையா ஷாகிரா லோகவாணி நவீன்பிரபு நிக்கோலஸ் லீலாவதி பொற்கொடி பரதன் மகாமுனி "
                  "ஷோபியா ராஜதுரை லெட்சுமி சோபியா சிரஞ்சீவி சுமங்களா அத்வைத் சிவஞானம் ஸ்ரீவிஜய் தேவகி சூர்யபிரசாந்த் சுதர்சன் நஜ்புதீன் மாசிலாமணி மீனாட்சிதேவி எபினேசர் பன்னீர் நாகார்ஜுன் கிளிண்டன் சாய்கிருஷ்ணா தேசப்பன் சுரேஷா ஹக்கீம் அக்ஷரா சுதாகரன் ரம்யாபாரதி முகுந்தன் "
                  # 2 Jan 2027 (Trichy RN-808 'தென்னூர் பகுதியைச் சேர்ந்த இப்ராம்சா', and the names our own crime news had after 'சேர்ந்த' that were not known here)
                  "இப்ராம்சா வளன் வேலுமணி சுந்தரவல்லி முத்துபாலன் அஸ்லான்பாபு பாவாசா நிஜாமுதீன் சங்கீதப்ரியா பொன்னாத்தாள் துரை ராசு அன்னக்கொடி அபிமன்னன் ஹரிதாசன் மீரான் விஸ்வநாத் பொன்னரசு நாகப்பன் வீரய்யா தேவராசு கலைமணி கஜேந்திரன் வேலு ஜான்சன் தெய்வசிகாமணி வேணுகோபால் "
                  "பிரனேஷ் சுரேகா மரகதமணி திலீபன் அசாரூதீன் சூரஜ் லோகேஷ்வரன் சபாபதி ரியாசூதீன் ஷாருக்கான் மகாதேவன் தமிழ்வாணன் சம்பூர்ணம் விக்னேஷ்வரன் தேவசூர்யா சிலம்பரசன் வெண்ணிலா அர்ஜூன் அப்சல் மாருதிராமன் சந்ரூ கோவிந்தம்மாள் சதீஷ்வரன் சூர்யகாந்த் முரளிதரன் மலையரசன் ஜியாவுதீன் "
                  "சோமு வல்லரசு சுசீந்திரன் லோகுமணி தாஸ் சுரேந்திர ஹனுமன் "
                  "பாதுஷா பிரபா ரமேஷ்பாபு ரோகினி காளியண்ணன் தினேஷ்பிரபு விமலன் சுஜித் ராமாயி அய்யாவு பரணிதரன் அஸ்வந்த் கலையரசி எட்வர்டு தாயம்மை கமலிகா அருளானந்தன் நரேந்தர் பாரூக் ரகுராம் குப்பம்மா ஜீவிதா சுவாதி ஸ்வாதி தீபா அஸ்கர் சல்மான் இம்ரான் ரியாஸ் ஆசிப் சாதிக் ஷேக்").split())

# a place, a paper, a deity or a usual word that is also a name
_NEVER = re.compile(r"(?:ரூபா|வீரபாண்டி|காந்தி|தினகரன்|கனி|மதி|அபி|தேவி|ராணி|அரசன்|விசாரணை.*|.*மங்கலம்|.*பட்டி|.*பாளையம்|.*புரம்|.*நகர்)$")


# a name of two words, the second a usual or a family word ('வளன் அரசு', 'சுரேந்திர சிங்'): found here, written again by autofix.py - code would leave half of it
_HALF = frozenset(("வளன்", "சுரேந்திர", "ஹனுமன்"))


def _known(word):
    """the given name in this word without its case ending, '' = none known"""
    n = _p.given_name(word)
    return n or next((b for b in [word] + [rx.sub(r, word) for rx, r in _p._CASES if rx.search(word)] if b in MORE), "")


def _is_public(text, a, b):
    return bool(_BEFORE.search(text[max(0, a - 60):a]) or _AFTER.match(text[b:b + 60]))


def _stem(n):
    return re.sub(r"[்ுாிீைெேொோூ]+$", "", n)


def _places():
    """names of places of ours are never people"""
    try:
        import allnews
        return allnews.has_place
    except Exception:
        return lambda t: False


def people(text, head=""):
    """[name] - the private people named in this crime news"""
    out, public = [], set()

    def add(n, a, b):
        n = n.strip(" .,")
        n = re.sub(rf"^(?:[{_TA}]{{1,3}}\.)+", "", n)      # 'ச.தமிழரசன்'
        if len(n) < 3 or _COMMON.match(n) or _NEVER.match(_known(n) or n):
            return
        (public.add if _is_public(text, a, b) else out.append)(_known(n) or n)
    for m in _CALLED.finditer(text):
        if re.search(r"என்பது$", m.group(0)) and not _p.given_name(m.group(1)):
            continue      # '... இருப்பது என்பது தெரியவந்தது'
        add(m.group(1), m.start(1), m.end(1))
    for m in _LIST.finditer(text):
        words = [(w.group(0), m.start(1) + w.start(), m.start(1) + w.end()) for w in re.finditer(rf"[{_TA}.]{{3,}}(?=\s*(?:,|மற்றும்|\(|$))", m.group(1))]
        if any(_known(w) for w, _, _ in words):      # one known name in 'சாஹித், அப்துல், பாசித் ஆகியோர்': the others are names too
            for w in words:
                add(*w)
    for m in re.finditer(rf"(?<![{_TA}.])[{_TA}]{{3,}}", text):
        if _known(m.group(0)) and not _THING.match(text[m.end():m.end() + 40]) and not _p._NO_NAME.match(m.group(0)):
            add(m.group(0), m.start(), m.end())
    for n in _p.article_names(text) + _p.bare_names(text):
        for m in list(re.finditer(rf"(?<![{_TA}]){re.escape(_stem(n))}", text))[:1]:
            if _p.given_name(n):
                add(n, m.start(), m.end())
    place = _places()
    return [n for n in dict.fromkeys(out) if n not in public and not place(n)]


def is_crime(head):
    if APPEAL.search(head) and not re.search(r"கைது|கொலை", head):
        return False
    if NO_CRIME.search(head) and not _HARD.search(head):
        return False
    return bool(CRIME.search(head) or (ASKED.search(head) and not NO_CASE.search(head)))


def _fields(t):
    return [t.get("headline") or "", t.get("script") or "", t.get("caption") or "", "\n".join([*(t.get("cards") or []), *(t.get("hook") or [])])]


def _text(t):
    return _p._plain(re.sub(r"</?b>", "", "\n".join(_fields(t))))


def named(t):
    """known_issues check"""
    if not is_crime(t.get("headline") or ""):
        return ""
    who = people(_text(t))
    if not who:
        return ""
    return ("a private person is named in a crime news (" + ", ".join(who[:4]) + ") - name nobody but officers and politicians: say 'ஒருவர்', '2 பேர்' or what "
            "the person does ('ஆம்புலன்ஸ் டிரைவர் ஒருவர்') from the town or district, for the victim 'பாதிக்கப்பட்டவர்'; no age, no family, no exact area of the person")


# ---------------------------------------------------------------- the simple repair
_CASE = ((r"[வய]?ை", "ை"), (r"[வய]?(?:ின்|ினுடைய|ுடைய)", "து"), (r"[வய]?(?:ுக்கு|க்கு)", "ுக்கு"), (r"[வய]?ிடமிருந்து", "ிடமிருந்து"), (r"[வய]?ிடம்", "ிடம்"), (r"[வய]?ால்", "ால்"),
         (r"[வய]?ுடன்", "ுடன்"), (r"[வய]?ும்", "ும்"), (r"[வய]?து", "து"), (r"", "்"))
_KIN = re.compile(r"(?:மகன்|மகள்|மனைவி|கணவர்|கணவன்|தந்தை|தாய்|தாயார்|தம்பி|அண்ணன்|அக்கா|தங்கை|சகோதரர்|சகோதரி|நண்பர்|நண்பன்|காதலன்|காதலி|மாமனார்|மருமகன்|என்ற|என்கிற)\s*$")
_AGE = r"(?:\s*,?\s*\(\s*(?:வயது\s*)?\d{1,2}(?:\s*வயது)?\s*\)|\s*,\s*\d{2}(?=\s*,|\s+என்ப))?"


def _forms(name):
    """[(pattern of the name in this case, the ending of 'ஒருவர' / 'அவர' in it)]"""
    base = name[:-1] if name.endswith("்") else name
    return [(re.escape(base) + (c or ("்" if name.endswith("்") else "")), e) for c, e in _CASE]


def _general(text, name, always_one):
    """the text without this one person's name; None = a form this code does not know"""
    said, bad = [False], []
    forms = _forms(name)
    alts = "|".join(f"(?P<c{i}>{f})" for i, (f, _) in enumerate(forms))
    text = re.sub(rf"(?<![{_TA}.])(?:[{_TA}]{{1,3}}\.\s*)*{re.escape(name)}{_AGE},?\s+(?:என்ற|என்கிற)\s+(?=(?:\d{{2}}\s*வயது\s*)?(?:{_WHO}))", "", text)      # 'ராஜா என்ற வாலிபர்' -> 'வாலிபர்'
    rx = re.compile(rf"(?<![{_TA}.])(?:\d{{2}}\s*வயது(?:டைய|ள்ள|ான|\s*மதிக்கத்தக்க)?\s+)?(?:[{_TA}]{{1,3}}\.\s*)*(?:{alts})(?P<h>(?:க்|ச்|த்|ப்))?(?![{_TA}]){_AGE}(?:,?\s+என்ப(?:வர|வன|வள)(?P<r>[{_TA}]+))?")

    def put(m):
        if _KIN.search(text[:m.start()]):
            bad.append(1)
        end = m.group("r") or next(e for i, (_, e) in enumerate(forms) if m.group(f"c{i}") is not None)
        who = "ஒருவர" if always_one or not said[0] else "அவர"
        said[0] = True
        return who + end + ("" if m.group("r") else m.group("h") or "")
    new = rx.sub(put, text)
    if new != text:
        new = re.sub(r"[ \t]{2,}", " ", new)
    if new != text and re.search(r"கள்\s+ஒருவர|ஒருவர(?:்|ை)?\s*,|ஒருவர\S*\s+(?:மற்றும்|ஆகிய)|மற்றும்\s+ஒருவர", new):
        bad.append(1)      # one of several people
    return None if bad or re.search(rf"(?<![{_TA}]){re.escape(_stem(name))}", new) else new


def general(story, name):
    """a copy of the story without this one person's name; ValueError = a form not known here"""
    if name in _HALF:
        raise ValueError("half of a name")
    out = dict(story)

    def fix(s, one=False):
        new = _general(str(s), name, one)
        if new is None:
            raise ValueError("a form not known here")
        return new
    for k in ("headline_ta", "tamil_headline"):
        if isinstance(out.get(k), str):
            out[k] = fix(out[k], True)
    if isinstance(out.get("reel_script"), str):
        out["reel_script"] = fix(out["reel_script"])
    if isinstance(out.get("caption"), str):
        first, nl, rest = out["caption"].partition("\n")
        out["caption"] = fix(first) + nl + fix(rest)
    sp = out.get("slides_spec")
    as_text = isinstance(sp, str)
    sp = json.loads(sp if as_text else json.dumps(sp, ensure_ascii=False)) if sp else None
    if isinstance(sp, dict):
        for d in [sp, *(sp.get("slides") or [])]:
            for k, v in list(d.items()):
                if isinstance(v, str):
                    d[k] = fix(v, True)
                elif k == "lines" and isinstance(v, list):
                    d[k] = [fix(x, True) if isinstance(x, str) else x for x in v]
        out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
    return out


def repair(story):
    """a copy of the story told in general when code can do it (one private person, forms known here), else the story itself"""
    try:
        import known_issues
        t = known_issues.texts(story)
        who = people(_text(t)) if is_crime(t["headline"]) else []
        if len(who) != 1:
            return story
        out = general(story, who[0])
        return story if named(known_issues.texts(out)) else out
    except Exception:
        return story
