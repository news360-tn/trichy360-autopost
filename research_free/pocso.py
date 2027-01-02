"""owner 29 Nov ("pocso news related do not mention name, mention the area city ... only safe to use"): news about a sexual offence
against a child names NOBODY and tells the place only as its town / city.

The law (POCSO Act, section 23) forbids anything that can show who the child is: the name, the address, the family, the school, the
neighbourhood. So in such a news: no name of the child, the family, the accused (often a relative or a neighbour - the name points
at the child) or a witness; people by their role only (சிறுமி, மாணவி, உறவினர், ஆசிரியர், இளைஞர்); the place only as the town / city or
the police station's town - never the village, street, colony, school, hostel or home.

  is_pocso(*texts)       is this such a news
  kind_of(text, ...)     POCSO / adult sexual-offence (BNS s.72) / child in a crime news (JJ Act s.74) - owner 16 Dec
  minors_named(...)      owner 29 Dec: people under 18 named in any crime / accident / death / missing news (good news may name a child)
  problems(d, article)   what the written story still gives away ([] = safe); research_free/validate.py adds these to its own list, so
                         the writer models rewrite the story, and a story that still has them is held, not posted
The writer's own rule is in research_free/rules.md (POCSO)."""
import json
import re
from pathlib import Path

_TA = "஀-௿"
SEXUAL = re.compile(r"பாலியல்|பலாத்கார|கற்பழி|வன்கொடுமை|வன்புணர்|\b(?:sexual(?:ly)?|rape[ds]?|molest\w*|abus\w+)\b", re.I)
CHILD = re.compile(rf"சிறுமி|சிறுவன்|சிறுவர்|மாணவி|மாணவன்(?![{_TA}])|மாணவர்|குழந்தை|மைனர்|பள்ளி\s*மாணவ|"
                   r"\b(?:minor|girl|boy|child(?:ren)?|student|schoolgirl|schoolboy)\b", re.I)
LAW = re.compile(r"போக்சோ|போக்ஸோ|\bpocso\b", re.I)
# "ராஜா (35)", "(வயது 35)" and the naming words "என்பவர் / என்பவரை / என்ற சிறுமி"
AGE_TAG = re.compile(rf"([{_TA}][{_TA}.]*(?:\s[{_TA}][{_TA}.]*)?)(?:\s*\(\s*(?:வயது\s*)?\d{{1,2}}\s*\)|\s*,\s*(?:வயது\s*)?\d{{2}}(?=\s*[,.]))")      # owner 14 Dec: Dinamalar's "பெயர், 32," too (Salem RN-740/762/765, Erode RN-726)
NAMING = re.compile(r"என்பவ(?:ர்|ரை|ரின்|ரது|ருக்கு|ன்|ள்)|என்ற\s+(?:சிறுமி|சிறுவன்|மாணவி|மாணவன்|பெண்|இளைஞர்|வாலிபர்|நபர்|ஆசிரியர்|தொழிலாளி)")
DETAIL = re.compile(rf"கிராம|தெரு(?![{_TA}])|தெருவ|வீதி|காலனி|குடியிருப்பு|அங்கன்வாடி|விடுதி|காப்பக|"
                    r"\b(?:village|street|colony|hostel|school|anganwadi|home)\b", re.I)
# owner 14 Dec: a NAMED school ("X பள்ளியில்") is told nowhere - the role words "பள்ளி மாணவி / அரசுப் பள்ளி" stay
SCHOOL = re.compile(rf"(?<![{_TA}])(?!(?:அரசு|அரசுப்|தனியார்|அரசினர்|ஒரு|அந்த|இந்த|உள்ள|உயர்நிலை|மேல்நிலை|நடுநிலை|தொடக்க|ஆரம்ப)(?![{_TA}]))[{_TA}]{{3,}}\s+(?:(?:அரசு|அரசுப்|தனியார்)\s+)?(?:(?:உயர்நிலை|மேல்நிலை|நடுநிலை|தொடக்க|ஆரம்ப)(?:ப்)?\s*)?பள்ளி(?!\s*(?:மாணவ|ஆசிரிய))(?:யில்|யின்|யை|க்கு)?(?![{_TA}])")
MONTHS = ("ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்")
ROLES = ("சிறுமி", "சிறுவன்", "மாணவி", "மாணவன்", "பெண்", "இளைஞர்", "வாலிபர்", "நபர்", "ஆசிரியர்", "உறவினர்", "தந்தை", "தாய்", "முதியவர்",
         "தொழிலாளி", "ஓட்டுநர்", "போலீசார்", "காவலர்", "நீதிபதி", "ஒருவர்", "அவர்", "குழந்தை")


# owner 16 Dec (legal audit): the same protection for an ADULT victim of a sexual offence (BNS s.72 forbids printing anything that can
# show who she is) and for any CHILD in a crime news - victim, witness or accused (JJ Act 2015 s.74: no name, address, school or other
# particular that can identify the child). Only the written story's own words decide these two (not the article's side columns).
ADULT_SEXUAL = re.compile(r"பாலியல்\s*(?:வன்கொடுமை|வன்முறை|பலாத்கார|அத்துமீற)|பலாத்கார|கற்பழி|வன்புணர்|\b(?:rape[ds]?|sexual(?:ly)?\s+assault\w*)\b", re.I)
JJ_CHILD = re.compile(rf"சிறுமி|சிறுவன்|சிறுவர்|சிறார்|மைனர்|பள்ளி\s*மாணவ|(?<!\d)(?:[1-9]|1[0-7])\s*வயது\s*(?:சிறு|மாணவ|பெண்\s*குழந்தை|ஆண்\s*குழந்தை)|"
                      r"\b(?:minor|juvenile|schoolgirl|schoolboy)\b", re.I)
JJ_CRIME = re.compile(r"கைது|கொலை|கடத்த|தாக்கி|தாக்குதல்|சீர்திருத்த|கூர்நோக்கு|பாலியல்|போக்சோ|\b(?:arrest\w*|murder\w*|kidnap\w*|assault\w*)\b", re.I)


def kind_of(text, category="", article=""):
    """'POCSO news' / 'Sexual-offence news' / 'Child-in-crime news' / '' - which identity protection this story needs"""
    if is_pocso(text, category, str(article or "")[:4000]):
        return "POCSO news"
    if ADULT_SEXUAL.search(text):
        return "Sexual-offence news"
    if JJ_CHILD.search(text) and JJ_CRIME.search(text):
        return "Child-in-crime news"
    return ""


def is_pocso(*texts):
    """a sexual offence against a child: the law is named, or a sexual offence and a child are both in the words"""
    t = " ".join(str(x or "") for x in texts)
    return bool(LAW.search(t) or (SEXUAL.search(t) and CHILD.search(t)))


def _text(d):
    spec = d.get("slides_spec")
    spec_text = " ".join(_strings(spec)) if isinstance(spec, (dict, list)) else str(spec or "")
    return " ".join(str(d.get(k) or "") for k in ("tamil_headline", "english_headline", "reel_script", "caption")) + " " + spec_text


def _strings(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)
    elif isinstance(x, str):
        yield x


def article_names(article):
    """the names the article gives with an age - 'ராஜா (35)' -> ராஜா. A role word before the age is not a name."""
    out = []
    for m in AGE_TAG.finditer(str(article or "")):
        name = m.group(1).strip(" .")
        last = name.split()[-1]
        if len(last) >= 3 and not last.startswith(MONTHS) and not any(last.startswith(r_) or r_.startswith(last) for r_ in ROLES) and last not in out:
            out.append(last)
    return out


# ---- names told without brackets (owner 29 Dec) ----
# given names of people in Tamil Nadu; a longer name that ENDS with one of _NAME_END counts too ('செந்தில்குமார்', 'அஷ்விகாஸ்ரீ'). A word that is
# on neither list is not taken for a name: a missed name is better than a right news held for a common word.
GIVEN = frozenset("""
அகிலன் அகில் அகிலா அசாருதீன் அசோக் அஜய் அஜித் அதிதியன் அனிதா அனீஷ் அனுராதா அன்சாரி அன்பரசன் அன்பழகன் அபர்ணா அபிநயா அபிநந்தன் அபிமன்யு அபிராமி அபிலாஷ் அபிஷேக் அப்துல் அப்பாஸ்
அமீது அம்மாசி அம்பிகா அய்யனார் அய்யப்பன் அரவிந்த் அரவிந்தன் அருணா அருணிகா அருண் அருளப்பன் அர்ஜுன் அர்ஜுனன் அலமேலு அலெக்சாண்டர் அலெக்ஸ் அஷ்விகா அஸ்வின் ஆகாஷ் ஆசிப் ஆசிப்கான் ஆசைத்தம்பி ஆதித்யா ஆனந்தன் ஆனந்தி ஆனந்த்
ஆரிப் ஆறுமுகம் ஆஷிக் இசக்கி இசபெல்லா இந்திராணி இப்ராஹிம் இம்ரான் இருளப்பன் இளங்கோ இளங்கோவன் இளவரசன் இளையபாரதி இளையராஜா இஸ்மாயில் உதயா உமேஷ் உஷா எழிலரசி ஏஞ்சல்மேரி ஐஸ்வர்யா கங்காதரன் கணேசன் கணேஷ்
கண்ணகி கண்ணம்மாள் கதிரவன் கதிரேசன் கதிர்வேல் கந்தன் கபிக்ஷன் கபிலன் கமலா கமலக்கண்ணன் கருணாகரன் கருணாநிதி கருப்பன் கருப்பையா கருப்பாயி கலைச்செல்வி கலைவாணி கல்பனா கல்யாணி கவிதா கவின் கவியரசன் கவியரசு கவியாழினி கவுசல்யா கவுசிக் கவுதம் கவுதமன் கவுரி
கனகராஜ் கஸ்தூரி காஜா காமாட்சி காயத்ரி கார்த்தி கார்த்திகா கார்த்திகேயன் கார்த்திக் காவியா காவ்யா காளியப்பன் காளியம்மாள் காளீஸ்வரன் கிருத்திகா கிருபாகரன் கிருஷ்ணா கிருஷ்ணன் கிருஷ்ணவேணி கிஷோர் கீதா கீர்த்தனா கீர்த்தி கீர்த்திகா குகன்
குணசேகரன் குப்புசாமி குமரேசன் குமரவேல் குமார் குமாரசாமி குருசாமி குருநாதன் கேசவன் கோகிலா கோகுல் கோகுல்நாத் கோதண்டராமன் கோபால் கோபி கோபிகா கோபிநாத் கோவிந்தசாமி கோவிந்தன் கோவிந்தராஜ் கௌசல்யா கௌசிக் கௌதம் கௌரி சகுந்தலா சக்திவேல் சங்கரன் சங்கர் சங்கீதா
சசிகலா சசிகுமார் சச்சின் சஞ்சய் சஞ்சீவ் சண்முகம் சதாசிவம் சதீஷ் சத்தியமூர்த்தி சத்யன் சத்யா சந்தானம் சந்தியா சந்திரசேகர் சந்திரன் சந்திரா சந்தோஷ் சபரி சபரீஷ் சபினா சரண்யா சரவணன் சரஸ்வதி சரோஜா சர்வேஸ்வரன் சலீம் சவிதா
சவுந்தர் சவுந்தர்யா சவுமியா சாகுல் சாதிக் சாந்தி சாரதா சாருலதா சார்லஸ் சிட்டிபாபு சித்தார்த் சித்திக் சித்ரா சிவகுமார் சிவநேசன் சிவராஜ் சிவலிங்கம் சிவா சின்னசாமி சின்னத்தம்பி சின்னையன் சின்ராஜ் சீனிவாசன் சுகந்தி சுகன்யா சுகிதா சுசீலா
சுதாகர் சுந்தரம் சுந்தர் சுபாஷ் சுப்பிரமணி சுப்பிரமணியன் சுப்பிரமணியம் சுப்ரமணியன் சுப்ரமணியம் சுமதி சுமித்ரா சுரேந்திரன் சுரேந்தர் சுரேஷ் சுலோச்சனா சுவாதி சுவேதா சூர்யா செந்தாமரை செந்தில் செல்லத்துரை செல்லம்மாள் செல்வராசு
செல்வி சேட்டு சையது சோமசுந்தரம் சௌந்தர்யா சௌமியா ஜனனி ஜனார்த்தனன் ஜமுனா ஜாகிர் ஜாபர் ஜீவா ஜீவானந்தம் ஜெகதீசன் ஜெகதீஷ் ஜெகன் ஜெயச்சந்திரன் ஜெயபாலன் ஜெயபால் ஜெயராமன் ஜெயராம் ஜெயா
ஜெயந்தி ஜெரின் ஜேம்ஸ் ஜோசப் ஜோதி ஜோதிகா ஜோதிமணி ஞானசேகரன் தக்ஷதா தங்கதுரை தங்கராசு தண்டபாணி தமிழரசன் தமிழரசி தரணீஷ் தரணிதரன் தர்ஷினி தர்ஷன் தனபால் தனுஷ்
தாமஸ் தாமோதரன் தாரணி தாரணிகா தினகரன் தினேஷ் திருநாவுக்கரசு திருமுருகன் தில்கோஸ் திலகவதி திலீப் திவாகர் திவ்யா தீபக் தீபா தீபிகா தீனதயாளன் துர்கா துரைசாமி தேவேந்திரன் நடராஜன் நடராஜ் நதியா நந்தினி நரசிம்மன் நரேஷ்
நரேந்திரன் நல்லசிவம் நல்லம்மாள் நவீன் நாகேந்திரன் நாச்சிமுத்து நாராயணன் நாராயணசாமி நித்தியா நித்யா நிதர்சன் நிதிஷ் நிர்மலா நிவேதா நிஷாந்த் நேகாஸ்ரீ பச்சமுத்து பச்சியப்பன் பரத் பரமசிவம் பரமசிவன் பரமேஸ்வரன்
பரமேஸ்வரி பர்வேஸ் பழனிவேல் பழனியப்பன் பழனியம்மாள் பவித்ரன் பவித்ரா பாக்கியராஜ் பாப்பாத்தி பார்த்தசாரதி பார்த்திபன் பார்வதி பாலகிருஷ்ணன் பாலமுருகன் பாலசுப்பிரமணியன் பாலசுப்பிரமணியம் பாலசுப்ரமணியம் பாலாஜி பாஸ்கரன் பாஸ்கர் பிரகாஷ் பிரசன்னா பிரசாந்த்
பிரசாத் பிரதாப் பிரதீப் பிரபாகரன் பிரபாகர் பிரபாவதி பிரபு பிரவின் பிரவீன் பிரவீண் பிரியங்கா பிரியதர்ஷினி பிரியா பிருத்திவிராஜ் பிரேமா பிரேம் பீட்டர் புவனேஸ்வரி புஷ்பா புஷ்பராஜ் பூங்கொடி பூபதி பூபாலன் பூமிநாதன் பூவரசன் பெரமாயி பெரியசாமி பெருமாள் பொன்னம்மா
பொன்னுசாமி மகாலட்சுமி மகாலிங்கம் மகாஸ்ரீ மகேந்திரன் மகேஷ் மகேஸ்வரன் மகேஸ்வரி மஞ்சுளா மணிகண்டன் மணிமாறன் மணிமேகலை மணிவண்ணன் மதன் மதனகோபால் மதனரஞ்சித் மதியழகன் மனோகரன் மனோகர் மனோஜ் மருதமுத்து மல்லிகா மாதவன் மாதேஷ்
மாதேஸ்வரன் மாரப்பன் மாரிமுத்து மாரியப்பன் மாரியம்மாள் மாரிச்சாமி மாலதி மாலிக் மீனாட்சி முகமது முகம்மது முகேஷ் முத்தையா முரளி முருகன் முருகேசன் முருகேஷ் முருகானந்தம் முருகையன் முனியப்பன் முனியம்மாள் முஸ்தபா மேகலா மேகநாதன் மைதீன்
மோகன் மோகனா மோனிஷா யாசர் யாழினி யாஷிகா யுவராஜ் யுவராணி யோகேஷ் யோகேஸ்வரன் ரகுநாதன் ரகுபதி ரகுமான் ரங்கசாமி ரங்கநாதன் ரங்கம்மாள் ரஞ்சனி ரஞ்சித் ரபீக் ரமணி ரமேஷ் ரமேஸ் ரம்யா ரவிக்குமார் ரவிசந்திரன் ரவிச்சந்திரன் ரவீந்திரன்
ராகவன் ராகவி ராகினி ராகுல் ராகேஷ் ராசாத்தி ராசப்பன் ராதாகிருஷ்ணன் ராதிகா ராமசாமி ராமச்சந்திரன் ராமசந்திரன் ராமமூர்த்தி ராமலிங்கம் ராமன் ராஜகோபால் ராஜசேகர் ராஜசேகரன் ராஜன் ராஜா ராஜு ராஜேந்திரன் ராஜேஷ் ராஜேஸ்வரி ராஜ்குமார்
ரித்திகா ரியாஸ் ருக்மணி ரேணுகா ரேவதி ரோகிணி ரோகித் ரோஷன் லட்சுமணன் லட்சுமி லதா லலிதா லாரன்ஸ் லாவண்யா லோகநாதன் லோகேஷ் லோகேஸ்வரன் வசந்தா வசந்தி வசந்த் வடிவேல் வர்ஷிகா வர்ஷினி வளர்மதி வள்ளியம்மாள் வனிதா வாசுதேவன்
வாசுகி விக்னேஷ் விக்னேஸ்வரன் விக்ரம் விசாலாட்சி விஜயகுமார் விஜயன் விஜயலட்சுமி விஜயா விஜய் வித்யா விமலா விமல் வினிதா வினோத் வினோதினி விவேக் விஷால் விஷ்ணு விஸ்வநாதன் வீராசாமி வெங்கடாசலம் வெங்கடேசன் வெங்கடேஷ் வெங்கடேஸ்வரன் வெள்ளையன் வேலாயுதம்
வேலுசாமி வேலுச்சாமி ஷகிலா ஷர்மிளா ஷாலினி ஷாஜகான் ஷியாம் ஷீலா ஸ்டீபன் ஸ்ரீகாந்த் ஸ்ரீதரன் ஸ்ரீதர் ஸ்ரீநிதி ஸ்ரீனிவாசன் ஸ்ரீராம் ஸ்ரீவர்ஷன் ஸ்ருதி ஸ்வாதி ஸ்வேதா ஹரிகரன் ஹரிணி ஹரிதாஸ் ஹரிஷ் ஹரிஹரன் ஹர்ஷித் ஹர்ஷினி ஹேமலதா ஹேமா
உமா கண்ணன் கோமதி சசி சரண் சின்னதுரை சினேகா சுதா சுந்தரி சுப்ரமணி சுஜய் செல்வம் சேகர் தங்கமணி தாட்சாயிணி பக்ருதீன் பழனியாண்டி பாண்டியன் பாலசுப்பிரமணி பானு மாணிக்கம் மூர்த்தி மைக்கேல் யஸ்வந்த் ராஜமாணிக்கம் வடிவேலு வினீத் வெண்பா ஸ்ரீதேவி இந்துமதி அருள்மணி
""".split())
_NAME_END = re.compile(r".{2,}(?:குமார்|குமாரி|குமரன்|ராஜ்|ராஜா|ராஜன்|ராஜு|சாமி|கண்டன்|கண்ணன்|செல்வன்|செல்வி|நாதன்|வேல்|முத்து|மூர்த்தி|தர்ஷினி|தர்ஷன்|வர்ஷன்|லட்சுமி|லக்ஷ்மி|லெட்சுமி|ஸ்ரீ|ஸ்வரன்|ஸ்வரி|பாண்டியன்|பாண்டி|"
                       r"ராணி|ரஞ்சித்|நந்தன்|பிரகாஷ்|பிரசாத்|கிருஷ்ணன்|சேகரன்|சேகர்|சங்கர்|லிங்கம்|சுந்தரம்|பிரியா|சந்திரன்|முருகன்|யம்மாள்|த்தாள்|மேரி)$")
_NO_NAME = re.compile(r"^(?:ஆசாமி|.*ஆசாமி|.*சாமியா.*|மகாராஜா|மகாராணி|.*கோவில்|.*கோயில்|குலசாமி|கருப்பசாமி|அய்யனார்சாமி|பழமுத்து|நல்முத்து|சிவபெருமாள்|.*தாள்|சாம்பிராணி|பிரயாக்ராஜ்|திருமூர்த்தி|வைத்தீஸ்வரன்|பத்மஸ்ரீ|குமரலிங்கம்)$")
_CASES = [(re.compile(p + r"(?:[கசதப]்)?$"), r) for p, r in (
    ("த்தை", "ம்"), ("(?:வை|யை)", ""), ("ை", "்"), ("த்துக்கு", "ம்"), ("(?:வுக்கு|விற்கு|யுக்கு|க்கு)", ""), ("ுக்கு", "்"), ("த்தின்", "ம்"), ("(?:வின்|யின்)", ""), ("ின்", "்"),
    ("த்திடம்", "ம்"), ("(?:விடம்|யிடம்)", ""), ("ிடம்", "்"), ("(?:வுடன்|யுடன்)", ""), ("ுடன்", "்"), ("(?:வும்|யும்)", ""), ("ும்", "்"), ("(?:வால்|யால்)", ""), ("ால்", "்"))]


def given_name(word):
    """the given name in this word, without its case ending ('ராஜ்குமாரை' -> 'ராஜ்குமார்'); '' = not a name we know"""
    for b in [word] + [rx.sub(r, word) for rx, r in _CASES if rx.search(word)]:
        if (b in GIVEN or _NAME_END.match(b)) and not _NO_NAME.match(b):
            return b
    return ""



def _plain(s):
    """the text without the invisible joiners some sites put inside a Tamil word ('சு\u200cரேஷ்')"""
    return re.sub("[\u200b-\u200d\ufeff]", "", str(s or ""))


# the words that may stand between 'N வயது' / '... சேர்ந்த' and the name: what the person is, never the person
_WHO = re.compile(r"^(?:வயது|வயதான|வயதுடைய|பெண்|ஆண்|இளம்|இளைஞ|வாலிப|முதியவ|மூதாட்டி|நபர்|நபரான|சிறுமி|சிறுவ|சிறார்|குழந்தை|மாணவ|பள்ளி|கல்லூரி|மகன்|மகள்|மகளான|மகனான|தாய்|தாயார்|தந்தை|கணவ|மனைவி|சகோதர|உறவின|நண்ப|"
                  r"காதல|கள்ளக்காதல|தாத்தா|பாட்டி|மாமா|மாமனார்|சித்தப்பா|பெரியப்பா|வளர்ப்பு|தம்பதி|தொழிலாளி|தொழிலாளர்|தொழிலாளியான|கூலி|விவசாயி|விவசாய|ஓட்டுந|டிரைவ|நடத்துந|ஆட்டோ|லாரி|வேன்|கார்|பஸ்|டாக்சி|டீ|மாஸ்ட|பெயிண்ட|பெயின்ட|"
                  r"எலக்ட்ரீ|மெக்கானிக்|தையல்|கட்டட|கட்டிட|மேஸ்திரி|கொத்தனா|தச்ச|பனியன்|நெசவ|விசைத்தறி|வியாபாரி|உரிமையாள|ஊழிய|பணியாள|காவலாளி|வாட்ச்மேன்|ஆசிரிய|தலைமை|பேராசிரிய|பயிற்சி|பூசாரி|ஓய்வு|ஓய்வுபெற்ற|முன்னாள்|"
                  r"மாற்றுத்திறனாளி|தனியார்|நிறுவன|திருமணமான|ரவுடி|பிரபல)")
_AGE_BEFORE = re.compile(r"(?<!\d)(\d{1,2})\s*வயது(?:டைய|ள்ள|ான)?\s+")
_FROM_BEFORE = re.compile(r"சேர்ந்த\s+")
_KIN_BEFORE = re.compile(rf"(?<![{_TA}])(?:தாய்|தாயார்|தந்தை|கணவர்|கணவன்|மனைவி|மகன்|மகள்|(?:கள்ளக்)?காதலன்|(?:கள்ளக்)?காதலி|சிறுமி|சிறுவன்|மாணவி|மாணவன்|குழந்தை)\s+")
_PARENT_BEFORE = re.compile(rf"(?<![{_TA}])(?:தாய்|தாயார்|தந்தை|தந்தையார்)\s+")
_PARENT_OF = re.compile(rf"([{_TA}]{{3,}})\s+என்பவர(?:து|ின்)\s+(?:\S+\s+){{0,2}}?(?:மகள்|மகன்|குழந்தை)")
_ARRESTED = re.compile(rf"([{_TA}]{{3,}}ை)(?:[கசதப]்)?\s+(?:போலீசார்\s+)?கைது|([{_TA}]{{3,}})\s+(?:மீது\s+(?:\S+\s+){{0,4}}?வழக்கு|கைது(?!\s*செய்(?:தார்|தனர்|து)))")
# an officer, a judge or a leader is told by name - the word that stands before the name says so
_OFFICE = re.compile(r"(?:நீதிபதி|இன்ஸ்பெக்டர்|சப்-இன்ஸ்பெக்டர்|ஆய்வாளர்|எஸ்\.?\s?ஐ\.?|எஸ்\.?\s?பி\.?|டி\.?எஸ்\.?பி\.?|கண்காணிப்பாளர்|கமிஷனர்|ஆணையர்|கலெக்டர்|ஆட்சியர்|அமைச்சர்|முதல்வர்|தலைவர்|வழக்கறிஞர்|வக்கீல்|டாக்டர்|மருத்துவர்|போலீசார்|காவலர்|எம்\.?எல்\.?ஏ\.?|உறுப்பினர்|செயலாளர்)\s+(?:\S+\s+)?$")


def _name_after(text, at, skip):
    """the given name that stands at `at`, after at most `skip` words that say what the person is ('' = none)"""
    for m in list(re.finditer(rf"\s*([{_TA}]+)([,.;:()]*)", text[at:at + 90].split("\n")[0]))[:skip + 1]:
        n = given_name(m.group(1))
        if n:
            return "" if _OFFICE.search(text[max(0, at + m.start(1) - 30):at + m.start(1)]) else n
        if not _WHO.match(m.group(1)) or re.search(r"[.;:]", m.group(2)):
            return ""
    return ""


def bare_names(text):
    """the people named without brackets: '60 வயது முத்துசாமி', '... சேர்ந்த சுரேஷ்', 'தாய் மாலதி', 'சுரேஷைக் கைது'"""
    out = []
    for rx, skip in ((_AGE_BEFORE, 3), (_FROM_BEFORE, 4), (_KIN_BEFORE, 0)):
        for m in rx.finditer(text):
            out.append(_name_after(text, m.end(), skip))
    for m in _ARRESTED.finditer(text):
        n = given_name(m.group(1) or m.group(2))
        out.append("" if _OFFICE.search(text[max(0, m.start() - 30):m.start()]) else n)
    return [n for n in dict.fromkeys(out) if n]


# owner 29 Dec: the name of anyone under 18 never appears in crime, accident, death, missing, abuse and other sensitive news - victim, accused,
# witness or relative. In good news (achievement, prize, sport, exam result, appreciation) a child IS named.
_SAD_HARD = r"உயிரிழ|பலி(?=\W|$|யா|யி)|சடல|மரணம்|இறந்த|இறப்பு|மாயம்|காணவில்லை|காணாமல்|கைது|கொலை|கடத்த|தற்கொலை|பாலியல்|போக்சோ|வழக்குப்\s*பதி|மீது\s*வழக்கு|\b(?:dies|dead|killed|death|missing|arrest\w*|murder\w*|drown\w*|suicide|kidnap\w*)\b"
SAD_HARD = re.compile(_SAD_HARD, re.I)
SAD = re.compile(_SAD_HARD + r"|விபத்து|தூக்கி|மூழ்கி|தாக்கி|தாக்குதல்|வெட்டி|குத்தி|காயம|மோதி|மோதல்|தீயில்|தீக்காய|கடித்து|கடித்த|பாம்பு\s*கடி|விஷ[ம வ]|களைக்கொல்லி|மயக்கம்|மருத்துவமனையில்\s*அனுமதி|துன்புறுத்த|கொடுமை|மிரட்டி|மிரட்டல்|மீட்பு|\b(?:accident|injur\w*)\b", re.I)
PRAISE = re.compile(r"சாதனை|பரிசு|விருது|பதக்க|வெற்றி|முதலிடம்|சிறப்பிடம்|பாராட்டு|சாம்பியன்|தேர்ச்சி|மதிப்பெண்|தங்கம்\s*வென்|கின்னஸ்|\b(?:wins?|won|medals?|awards?|prizes?|records?|champion\w*|felicitat\w*)\b", re.I)
GOOD = re.compile(PRAISE.pattern + r"|போட்டி|சாகசம்|தேர்வு\s*செய்ய|தேசிய\s*அணி|அணிக்கு", re.I)
_CHILD_WORD = rf"(?:சிறுமி|சிறுவன்|சிறுவர்|பெண்\s*குழந்தை|ஆண்\s*குழந்தை|குழந்தை|பள்ளி\s*மாணவி|பள்ளி\s*மாணவன்|பள்ளி\s*மாணவர்|மாணவி|மாணவன்)(?![{_TA}])"
_ADULT_STUDENT = re.compile(r"கல்லூரி|பல்கலை|பொறியியல்|பாலிடெக்னிக்|நர்சிங்|பட்டப்படிப்பு|முதலாமாண்டு|\d\s*-?\s*ம்\s*ஆண்டு|(?<!\d)(?:1[89]|[2-9]\d)\s*வயது")
_AGED = re.compile(rf"([{_TA}]{{3,}})(?:\s*[-–]\s*|\s*,\s*|\s*)(?:\(\s*(?:வயது\s*)?(\d{{1,2}})\s*(?:வயது\s*|மாத[{_TA}]*\s*)?\)|வயது\s*(\d{{1,2}})(?!\d)|(?<=[,–-])\s*(\d{{1,2}})\s*வயது)")
_CALLED = re.compile(rf"([{_TA}]{{3,}})\s+(?:என்ற|என்கிற|எனும்|என்னும்)\s+(?:(\d{{1,2}})\s*வயது\s*(?:மதிக்கத்தக்க\s*)?)?(?:\S+\s+){{0,2}}?({_CHILD_WORD})")
_CHILD_BEFORE = re.compile(rf"(?<![{_TA}]){_CHILD_WORD}[,]?\s+")
_NOT_PERSON = re.compile(r"^(?:வார்டு|பிரிவு|எண்|வகுப்பு|பிளஸ்|தேதி|மணி|பேர்|கிலோ|மீட்டர்|பக்கம்|வயது|வயதுடைய|சுமார்|மொத்தம்|ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்|டிச|நவ|சிறுமி|சிறுவ|குழந்தை|மாணவ|மகன்|மகள்|"
                         r"பள்ளி|பெண்|இளைஞ|வாலிப|தங்கை|தம்பி|அக்கா|அண்ணன்|சிறார்|இவர்|அவர்|ஆகிய|மற்றும்|போலீ|ஒருவ|நபர்)")


# owner 30 Dec: Dinamalar writes the age bare: 'தேவேந்திரன் மகள் நஷ்மிதா, 20; கடந்த ...' - never a list of numbers ('12, 14') or an amount ('12.5', '5 லட்சம்')
_AGED_BARE = re.compile(rf"([{_TA}]{{3,}})\s*,\s*(\d{{1,2}})(?=\s*[;,.)]|\s+(?:ஆகிய|என்ற|என்ப|என்கிற|இவர|எனத் தெரிய))(?!\s*[,.]\s*\d)")
_CHILD_OF = re.compile(r"(?:மகன்|மகள்|பேரன்|பேத்தி|தம்பி|தங்கை|மாணவன்|மாணவி|மாணவர்|சிறுவன்|சிறுமி)\s+$")


def _bare_ages(text):
    """the names with a bare age under 18: 'சேகர் மகன் அருண், 16;'"""
    out = []
    for m in _AGED_BARE.finditer(text):
        known = given_name(m.group(1))
        if 0 < int(m.group(2)) < 18 and not _NOT_PERSON.match(m.group(1)) and (known or _CHILD_OF.search(text[max(0, m.start() - 25):m.start()])):
            out.append(known or m.group(1))
    return out


def _listed_or_adult(name, text, end):
    """'சுரேஷ், 17 வயது சிறுவன் ஆகிய இருவர்' is a list of two people; and a name that has an age of 18 or more elsewhere in the text is an adult"""
    return bool(re.match(r"\s*சிறு(?:வன்|மி)\s+(?:ஆகிய|மற்றும்|உட்பட|உள்பட|என)", text[end:]) or
                re.search(rf"(?<![{_TA}]){re.escape(re.sub('்$', '', name))}[{_TA}]*\s*[,(]\s*(?:வயது\s*)?(?:1[89]|[2-9]\d)(?!\d)", text))


def child_names(text):
    """the people under 18 whom the text names: the age in brackets, 'N வயது சிறுமி <name>', '<name> என்ற சிறுவன்', 'சிறுமி <name>'. No age and no school
    word (a college student) = not a child."""
    out = []
    for m in _AGED.finditer(text):      # the age decides
        age = int(m.group(2) or m.group(3) or m.group(4))
        if m.group(4) and _listed_or_adult(m.group(1), text, m.end()):
            continue      # a list of people: 'சுரேஷ், 17 வயது சிறுவன் ஆகியோர்'
        if 0 < age < 18 and not _NOT_PERSON.match(m.group(1)):
            before, near = text[max(0, m.start() - 25):m.start()], text[max(0, m.start() - 60):m.end() + 60]
            if given_name(m.group(1)) or (re.search(rf"(?:{_CHILD_WORD}|மகன்|மகள்|குழந்தைகள்)\s+$", before) if m.group(4) else
                                          re.search(_CHILD_WORD + r"|மகன்|மகள்|வகுப்பு|பள்ளி", near)):
                out.append(given_name(m.group(1)) or m.group(1))
    out += _bare_ages(text)
    for m in _CALLED.finditer(text):
        if _NOT_PERSON.match(m.group(1)) or (m.group(2) and int(m.group(2)) >= 18) or _ADULT_STUDENT.search(text[max(0, m.start() - 50):m.end() + 10]):
            continue
        out.append(given_name(m.group(1)) or m.group(1))
    for m in _AGE_BEFORE.finditer(text):
        if 0 < int(m.group(1)) < 18:
            out.append(_name_after(text, m.end(), 3))
    for m in _CHILD_BEFORE.finditer(text):
        if not _ADULT_STUDENT.search(text[max(0, m.start() - 50):m.end()]):
            n = _name_after(text, m.end(), 0)
            if n and not re.search(rf"{re.escape(n)}[{_TA}]*\s*(?:\(\s*|,\s*)(?:1[89]|[2-9]\d)(?!\d)", text):
                out.append(n)
    return [n for n in dict.fromkeys(out) if n]


def article_children(article):
    """the names the article gives with an age under 18: 'அருண் (15)', 'மகன் அருண், 15 வயது'"""
    out, text = [], _plain(article)
    for m in _AGED.finditer(text):
        n = given_name(m.group(1)) or m.group(1)
        if m.group(4) and _listed_or_adult(n, text, m.end()):      # 29 Dec: an adult listed before 'a boy of 17' was taken for the boy
            continue
        if 0 < int(m.group(2) or m.group(3) or m.group(4)) < 18 and len(n) >= 3 and not _NOT_PERSON.match(n):
            out.append(n)
    return list(dict.fromkeys(out + _bare_ages(text)))


def minors_named(headline, text, article=""):
    """the under-18s named in a sensitive news. [] in good news (a prize, a result, a sport) and where nobody is hurt, missing, accused or dead"""
    head, text = _plain(headline), _plain(text)
    if PRAISE.search(head) and not SAD_HARD.search(head):
        return []
    if not SAD.search(head) and (GOOD.search(head) or not SAD.search(text)):
        return []
    told = [n for n in article_children(article) if re.search(rf"(?<![{_TA}]){re.escape(re.sub('்$', '', n))}", text)]
    return list(dict.fromkeys(told + child_names(text)))


# a talk, a camp, a new court or a job notice about child safety: nobody is hurt in it, so its school and its speakers may be told
_EVENT = re.compile(r"விழிப்புணர்வு|முகாம்|கருத்தரங்க|பயிலரங்க|உறுதிமொழி|பேரணி|பயிற்சி|திறப்பு|திறந்து|பணியிட|காலிப்\s*பணி|வேலை|விண்ணப்ப|ஆலோசனைக்?\s*கூட்ட")
_INCIDENT = re.compile(r"கைது|வழக்கு|தொல்லை|தொந்தரவு|வன்கொடுமை|பலாத்கார|கர்ப்ப|சிறை|தண்டனை|புகார்|கொலை|பாதிக்கப்பட்ட|சில்மிஷ|அத்துமீற|மாயம்|கடத்த|ஆயுள்")


# owner 31 Dec: the accused's tie to the child (a parent who complained, 'பெற்றோர் புகார்', is none)
RELATION = re.compile(rf"(?<![{_TA}])(?:சித்தப்பா|பெரியப்பா|தாய்\s*மாம[{_TA}]*|மாமா|தாத்தா|வளர்ப்பு\s*(?:தந்தை|தாய்|மகள்)[{_TA}]*|உறவினர்(?!கள்\s*(?:புகார்|போராட்ட|மறியல்))[{_TA}]*|"
                      rf"(?:தலைமை\s*)?ஆசிரிய(?:ர்|ை|ருக்கு|ரை|ரின்|ர்கள்)|பக்கத்து\s*வீட்ட?[{_TA}]*|அண்டை\s*வீட்ட?[{_TA}]*|டியூஷன்[{_TA}]*|(?:பெற்ற\s*)?மகளை|மகளிடம்|பேத்தி[{_TA}]*|"
                      rf"தந்தை(?:யே|க்கு|யை)?\s*(?:கைது|மீது|சிறை|\d+\s*ஆண்டு|ஆயுள்))")


# owner 2 Jan 2027 (Erode RN-1217: a missing girl of 17 with her father's name and their hamlet passed every word check; only a model saw it): a child who is missing, was
# hurt or taken in a crime, or is accused can be known by more than the own name: a parent's name, the hamlet, the school
KID = re.compile(rf"சிறுமி|சிறுவ(?:ன்|ர்|னை|னின்|னுக்கு|னிட)|சிறார்|மைனர்|பள்ளி\s*(?:\S+\s+)?மாணவ|(?:பிளஸ்|ப்ளஸ்|பிளஸ்-|\+)\s*-?\s*(?:[12]|ஒன்|டூ|டு)\s*(?:\S+\s+){{0,2}}?மாணவ|வகுப்பு\s*(?:\S+\s+){{0,2}}?மாணவ|"
                 rf"(?<![\d.])(?:[1-9]|1[0-7])\s*வயது(?:டைய|ள்ள|ான)?\s*(?:\S+\s+)?(?:சிறு|மாணவ|மகள|மகன|பெண்|குழந்தை|பேத்தி|பேரன|வாலிப|இளம்)|\b(?:minor|schoolgirl|schoolboy|(?:[1-9]|1[0-7])[- ]year[- ]old)\b", re.I)
_KID_INCIDENT = re.compile(r"மாயம்|மாயமா|காணவில்லை|காணாமல்|கடத்த|கைது|கொலை|தற்கொலை|தாக்க|தாக்கி|வழக்கு|அடித்து|மிரட்ட|குழந்தை(?:த்)?\s*திருமண|சிறுமிக்கு\s*திருமண|வெட்டி|குத்தி|துன்புறுத்த|சித்ரவதை|சித்திரவதை|ராகிங்|பாலியல்|போக்சோ|அத்துமீற|சில்மிஷ|"
                           r"\b(?:missing|kidnap\w*|arrest\w*|murder\w*|assault\w*)\b", re.I)
_KID_NOT = re.compile(r"சிறுத்தை|யானை|நாய்|பாம்பு|விலங்கு|மரண\s*தண்டனை|எம்\.?எல்\.?ஏ")
_KIN_WORD = r"(?:மகள்|மகளை|மகளான|மகன்|மகனை|மகனான|பேத்தி|பேரன்|சிறுமி|சிறுவ|மாணவி|மாணவன்)"
_KIN_NAME = (re.compile(rf"சேர்ந்தவர்\s+([{_TA}.]{{3,}}(?:\s+[{_TA}.]{{3,}})?)\s*(?:\(\s*\d+\s*\)|,\s*\d+)?\s*[.,;:–-]\s*(?:கூலி\S*\s+(?:\S+\s+)?)?(?:இவரது|இவருடைய|இவரின்|இவருக்கு|அவரது)[^.\n]{{0,60}}?{_KIN_WORD}"),
             re.compile(rf"([{_TA}]{{3,}})\s+என்பவர(?:து|ின்)\s+[^.\n]{{0,40}}?{_KIN_WORD}"), re.compile(rf"(?<![{_TA}])([{_TA}]{{3,}})(?:\s*\(\s*\d+\s*\))?(?:,\s*)?\s+(?:மகள்|மகன்)(?![{_TA}])"))
_HOME_OF = re.compile(rf"((?:[{_TA}.]+[, ]+){{0,4}}?[{_TA}.]+)(?<=ை)(?:ச்)?\s+சேர்ந்த(?:வர்)?(?P<w>[^.\n]{{0,70}}(?:[.]\s*(?:இவரது|இவருடைய|இவரின்)[^.\n]{{0,60}})?)")


def child_known(head, text):
    """'' or what lets people know a child that is missing, harmed or accused: a parent's name, the hamlet or area of the home, the school"""
    head, text = _plain(head), _plain(text)
    if not _KID_INCIDENT.search(head) or _KID_NOT.search(head) or PRAISE.search(head) or (_EVENT.search(head) and not _INCIDENT.search(head)):
        return ""
    first = next((x for x in [head + " " + text[len(head):][:350]] if KID.search(x)), "")
    if not first or (not KID.search(head) and _ADULT_STUDENT.search(head)):
        return ""
    towns = _near_towns()[1]
    for i, rx in enumerate(_KIN_NAME):
        for m in rx.finditer(text):
            n = given_name(m.group(1).split()[-1]) or given_name(m.group(1).split()[0]) or ("" if i == 2 or _WHO.match(m.group(1)) else m.group(1))
            if n and n not in towns and not _OFFICE.search(text[max(0, m.start(1) - 30):m.start(1)]):
                return "a parent's or relative's name"
    for m in _PARENT_BEFORE.finditer(text):
        n = _name_after(text, m.end(), 0)
        if n and n not in towns:
            return "a parent's or relative's name"
    try:
        import accused
        for m in _HOME_OF.finditer(text):
            if not re.search(KID.pattern + rf"|{_KIN_WORD}|தம்பதி|சகோதரி|சகோதர", m.group("w"), re.I) or re.match(r"(?:வர்கள்|\s*(?:\S+\s+){0,3}?(?:வாலிபர்|இளைஞர்|முதியவர்|போலீ))", m.group("w")):
                continue
            fine, _ = accused._town_of(m.group(1), text)
            if not fine:
                return "the hamlet or area of the home"
    except Exception as e:
        print("child protection: home not checked:", str(e)[:100], flush=True)
    return "the school" if SCHOOL.search(text) else ""


def problems(d, article=""):
    """what a written story still gives away ([] = safe): in any sensitive news the name of a person under 18; in a POCSO / sexual-offence news every
    name and the exact place; in a crime news with a child in it the child's parents and the exact place (an adult accused may be named there)"""
    if not isinstance(d, dict):
        return []
    text = _plain(_text(d))
    p = []
    head = str(d.get("tamil_headline") or "")
    kids = minors_named(head, text, article)
    if kids:
        p.append("Child named: a person under 18 is named (" + ", ".join(kids[:4]) + ") in a crime / accident / death / missing news - never tell the name of a "
                 "child in such a news (victim, accused, witness or relative); say only சிறுவன், சிறுமி, மாணவர், மாணவி, குழந்தை")
    known = child_known(head, text)
    kind = kind_of(text, d.get("category"), article)
    if known:
        known = (f"{kind}: the child" if kind and kind != "Child-in-crime news" else "Child") + f" can be known: {known} is told in a news about a missing, harmed or accused child - " \
                "tell only the town and the age or the role (சிறுமி, சிறுவன், மாணவர்); no name of a parent or a relative, no village, street or colony of the home, no school"
    if not kind or (_EVENT.search(head) and not _INCIDENT.search(head)):
        return p + ([known] if known else [])
    if kind == "Child-in-crime news":      # owner 29 Dec: the name of an ADULT accused may be told; the child's family may not
        kin = [n for n in (_name_after(text, m.end(), 0) for m in _PARENT_BEFORE.finditer(text)) if n]
        if re.search(_CHILD_WORD + r"|சிறுமி|சிறுவ", head):      # the news is about the child: 'மாலதி என்பவரது மகள்' tells who it is
            kin += [m.group(1) for m in _PARENT_OF.finditer(text)]
        if kin:
            p.append(f"{kind}: the child's family is named (" + ", ".join(dict.fromkeys(kin)) + ") - never name the child or its family; say only தாய், தந்தை, உறவினர்")
    else:
        named = [n for n in article_names(article) if re.search(rf"(?<![{_TA}]){re.escape(n)}", text)]
        named = list(dict.fromkeys(named + bare_names(text)))
        if named:
            p.append(f"{kind}: a person is named (" + ", ".join(named[:4]) + ") - name NOBODY (not the child, the family, the accused or a "
                     "witness); say only the role: சிறுமி, சிறுவன், and for the accused ஒருவர் / இளைஞர் ஒருவர்")
        elif AGE_TAG.search(text) or NAMING.search(text):
            p.append(f"{kind}: a person is named or given with an age in brackets - name NOBODY; say only the role (சிறுமி, சிறுவன், ஒருவர்)")
    if kind != "Child-in-crime news":
        m = RELATION.search(text)
        if m:      # owner 31 Dec
            p.append(f"{kind}: what the accused is to the child is told ({m.group(0).strip()}) - it shows who the child is (POCSO Act s.23): say only 'ஒருவர்'; no father, uncle, "
                     "neighbour, teacher or relative, no school, not how or where it happened")
        if CLASS.search(text):      # owner 2 Jan 2027
            p.append(f"{kind}: the class of the child is told - town, age and class together show who it is (POCSO Act s.23): say only சிறுமி / சிறுவன் / மாணவி")
    loc = str(d.get("location") or "")
    where = " ".join([loc] + [s for s in _strings(d.get("slides_spec")) if s == loc])
    if DETAIL.search(text) or DETAIL.search(where) or SCHOOL.search(text) or loc.count(",") >= 2:
        p.append(f"{kind}: the place is told in detail (village / street / colony / school / hostel) - tell ONLY the town or city "
                 "(or the police station's town), also in \"location\"")
    return p + ([known] if known else [])


_AREAS = None


def _small_areas():
    """the neighbourhoods and villages of towns.json that belong to a town (never a town itself)"""
    global _AREAS
    if _AREAS is None:
        import json
        from pathlib import Path
        near, towns = set(), set()
        try:
            for dist in json.loads((Path(__file__).resolve().parent / "towns.json").read_text(encoding="utf-8"))["districts"].values():
                for t in dist["towns"]:
                    towns |= {t["ta"], *t.get("alias", [])}
                    near |= set(t.get("near", []))
        except Exception as e:
            print("towns.json not read for the child-protection rule:", str(e)[:100])
        _AREAS = near - towns
    return _AREAS


_AREA_OF = re.compile(rf"(?<![{_TA}])([{_TA}.]{{3,}})\s+பகுதி(?:யில்\s+உள்ள|யில்|யைச்\s+சேர்ந்த)\s+")


def hide_areas(d):
    """owner 30 Dec (Coimbatore RN-1652 'குறிச்சி பகுதியில் உள்ள உறவினர் வீட்டில்'): in a sexual-offence news the neighbourhood goes out of the script, the
    caption and the cards; the town and the police station's town stay. Changes the draft in place, True when something went."""
    if not isinstance(d, dict) or kind_of(_text(d), d.get("category")) not in ("POCSO news", "Sexual-offence news"):
        return False
    whole, areas, gone = _text(d), _small_areas(), []

    def cut(m):
        a = m.group(1)
        if a not in areas or re.search(re.escape(re.sub("்$", "", a)) + rf"[{_TA}]*\s+(?:அனைத்து\s+மகளிர்\s+)?(?:காவல்|போலீ)", whole):
            return m.group(0)
        gone.append(a)
        return ""

    def walk(x):
        if isinstance(x, str):
            return _AREA_OF.sub(cut, x)
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        return x
    for k in ("reel_script", "caption", "slides_spec"):
        if d.get(k):
            d[k] = walk(d[k])
    if gone:
        print("child protection: neighbourhood left out:", ", ".join(dict.fromkeys(gone)))
    new = town_only(d)      # owner 31 Dec: the areas said in any other way, also in the headline
    if new != d:
        d.update(new)
        return True
    return bool(gone)


# ---- the town only (owner 31 Dec: a sexual offence is told with the district or big town, never the area) ----
_NEAR = None
_VILLAGE = r"(?:ூர்|பட்டி|பாளையம்|நகர்|நகரம்|புரம்|சத்திரம்|பேட்டை|குடி|மங்கலம்|குளம்|காடு|மேடு|குறிச்சி|பள்ளி|வலசு|கோட்டை|பாடி|சமுத்திரம்|நல்லூர்)"
_FACILITY = re.compile(r"ஸ்டாண்ட்|நிலையம்|ரோடு|கல்லூரி|பல்கலை|பூங்கா|ஜங்ஷன்|சிப்காட்|தொழிற்பேட்டை|^(?:குகை|கணபதி|சிந்தாமணி)$")      # not a neighbourhood's own name, or a common word / a person's name too
_STATION = r"(?=(?:அனைத்து\s+)?(?:மகளிர்\s+)?(?:காவல்|போலீ))"


def _near_towns():
    """area -> (its town, the districts where the same name is a town); and the names of all towns"""
    global _NEAR
    if _NEAR is None:
        import json
        from pathlib import Path
        areas, towns, city = {}, {}, {}
        try:
            for key, dist in json.loads((Path(__file__).resolve().parent / "towns.json").read_text(encoding="utf-8"))["districts"].items():
                city[key] = dist["towns"][0]["ta"]
                for t in dist["towns"]:
                    for n in [t["ta"], *t.get("alias", [])]:
                        towns.setdefault(n, []).append(key)
                    for n in t.get("near", []):
                        areas.setdefault(n, []).append(t["ta"])
        except Exception as e:
            print("towns.json not read for the child-protection rule:", str(e)[:100])
        _NEAR = areas, towns, city
    return _NEAR


def _stem(name):
    """a regex for the name with any Tamil case ending: சூரமங்கலம் -> சூரமங்கலம் / சூரமங்கலத்தில்"""
    n = re.escape(name)
    if name.endswith("ம்"):
        return re.escape(name[:-2]) + rf"(?:ம்|த்[{_TA}]+)"
    if name.endswith("டு"):
        return re.escape(name[:-1]) + rf"(?:ு|்ட[{_TA}]+)"
    if name.endswith("்"):
        return re.escape(name[:-1]) + rf"(?:்|[ா-ௌ][{_TA}]*)"
    return n + rf"[{_TA}]*"


def town_in(town):
    """சேலம் -> சேலத்தில், ஈரோடு -> ஈரோட்டில், கோவை -> கோவையில், நாமக்கல் -> நாமக்கல்லில், கரூர் -> கரூரில்"""
    if town.endswith("ம்"):
        return town[:-2] + "த்தில்"
    if town.endswith("டு"):
        return town[:-1] + "்டில்"
    if town.endswith("ல்"):
        return town + "லில்"
    if town.endswith("்"):
        return town[:-1] + "ில்"
    return town + "யில்"


def _told_areas(text):
    """[(area, its town)] of the small areas a text tells; a name that is a town elsewhere counts only when its city is told and not the other one"""
    areas, towns, city = _near_towns()
    out = []
    for n, of in areas.items():
        if _FACILITY.search(n) or n.split()[0][:3] not in text or not re.search(rf"(?<![{_TA}.]){_stem(n)}", text):
            continue
        told = [t for t in of if not t.startswith(n) and re.search(rf"(?<![{_TA}]){_stem(t)}", text)]
        if not told:      # the same village name exists in several districts: only next to its own town
            continue
        if n in towns and (any(city[k] in text and city[k] not in told for k in towns[n])):
            continue
        out.append((n, told[0]))
    return sorted(out, key=lambda x: -len(x[0]))


# owner 2 Jan 2027 (Erode RN-1205 'ஈரோடு பழைய பாளையத்தில் பெண் குளிப்பதை மொபைலில் படம் எடுத்த டிரைவர் கைது'): filming or watching a woman secretly is a sexual offence too (BNS s.77)
VOYEUR = re.compile(r"(?:குளிப்ப|குளிக்க|குளித்த|உடை\s*மாற்ற)\S*[^.!?\n]{0,60}(?:படம்|வீடியோ|எட்டிப்\s*பார்)|ஆபாச(?:மாக|ப்)?\s*(?:படம்|வீடியோ|புகைப்பட)|நிர்வாண|அந்தரங்க\s*(?:படம்|வீடியோ|புகைப்பட)|ரகசிய\s*கேமரா")
_WOMAN = re.compile(r"பெண்|மாணவி|சிறுமி|இளம்பெண்|மனைவி|நர்ஸ்|ஆசிரியை")


def _sexual_story(d):
    """the story itself is about a sexual offence (not a speech or a yearly count that names one)"""
    head = " ".join(str(d.get(k) or "") for k in ("tamil_headline", "headline_ta"))
    if _EVENT.search(head) and not _INCIDENT.search(head):
        return False
    first = head + " " + str(d.get("reel_script") or "")[:220]
    return bool(LAW.search(first) or (VOYEUR.search(first) and _WOMAN.search(first)) or (SEXUAL.search(first) and (CHILD.search(first) or ADULT_SEXUAL.search(first))))


_PART = r"(?:பழைய|புதிய|பெரிய|சின்ன|மேல்|கீழ்|வடக்கு|தெற்கு|கிழக்கு|மேற்கு)"


_CITY_EN = r"(?:Erode|Salem|Karur|Namakkal|Trichy|Tiruchirappalli|Coimbatore|Kovai|Tiruppur|Tirupur|Madurai|Rasipuram)"
_AREA_EN = r"(?:[A-Z][a-z]+ ?){0,2}(?:[a-z]|[A-Z])[a-z]*?(?:alayam|atti|agar|uram|attai|udi|angalam|ulam|urichi|alli|alasu|attiram)\b"


def _english(s):
    """the English lines of the caption: 'Erode Palaiya Palayam', 'Palaiya Palayam, Erode', '#PalaiyaPalayam' tell only the city; a town keeps its name"""
    try:
        towns = json.loads((Path(__file__).resolve().parent / "towns.json").read_text(encoding="utf-8"))["districts"].values()
        towns = {re.sub(r"[^a-z]", "", str(x.get("en") or "").lower()) for d in towns for x in d.get("towns") or []} - {""}
    except Exception:
        return s
    is_town = lambda a: re.sub(r"[^a-z]", "", a.lower()) in towns or bool(re.fullmatch(_CITY_EN, a.strip()))      # noqa: E731
    s = re.sub(rf"\b({_CITY_EN}) ({_AREA_EN})", lambda m: m.group(0) if is_town(m.group(2)) else m.group(1), s)
    s = re.sub(rf"\b({_AREA_EN}), ({_CITY_EN})\b", lambda m: m.group(0) if is_town(m.group(1)) else m.group(2), s)
    return re.sub(rf"#({_AREA_EN})\s*", lambda m: m.group(0) if is_town(m.group(1)) else "", s)


def _town_text(s, areas):
    """one text with every small area told as its town"""
    cities = {t for _, t in areas} | set(_near_towns()[2].values())
    any_city = "|".join(sorted(map(re.escape, cities), key=len, reverse=True))
    known = _near_towns()[1]

    def village(m):      # "சேலம் கருப்பூரில்": an area that is on no list, told right after its city
        return m.group(0) if m.group(2) + m.group(3) in known or m.group(2) + "்" in known else town_in(m.group(1)) + m.group(4)
    s = re.sub(rf"(?<![{_TA}])({any_city})\s+{_PART}\s+(?=[{_TA}]*{_VILLAGE[:-1]}|த்தில்))", r"\1 ", s)      # owner 2 Jan 2027 (RN-1205): 'ஈரோடு பழைய பாளையத்தில்' - the area has two words
    s = re.sub(rf"(?<![{_TA}])((?:{_PART}\s+)?[{_TA}.]*{_VILLAGE})(?:\s+பகுதி)?\s*,\s*({any_city})(?![{_TA}])", lambda m: m.group(0) if m.group(1) in known else m.group(2), s)
    s = re.sub(rf"(?<![{_TA}])({any_city})\s+(?!மாவட்ட|மாநகர|அருகே)([{_TA}.]{{2,}}?)()ில்((?=\s))", lambda m: (
        village(m) if re.search(_VILLAGE + "$", m.group(2) + "்") or re.search(_VILLAGE + "$", re.sub("த்த$", "ம்", m.group(2))) else m.group(0)), s)
    s = re.sub(rf"(?<![{_TA}])({any_city})\s+[{_TA}.]*{_VILLAGE}(?=\s*:)", lambda m: m.group(1), s)
    for a, town in areas:
        w, t = rf"(?<![{_TA}.#]){_stem(a)}", re.escape(town)
        s = re.sub(rf"#{re.escape(a)}(?![{_TA}])\s*", "", s)
        s = re.sub(rf"{w}\s+{_STATION}", "", s)
        s = re.sub(rf"(?<![{_TA}])({t}|{_stem(town)})[\s,]+{w}\s+(?:பகுதியில்\s+உள்ள|பகுதியில்|பகுதியைச்\s+சேர்ந்த)", town_in(town), s)
        s = re.sub(rf"(^|[\n\"]\s*|[.!?]\s+){w}\s+பகுதியில்(?:\s+உள்ள)?(?=\s)", lambda m: m.group(1) + town_in(town), s)
        s = re.sub(rf"{w}\s+(?:பகுதி(?:யில்\s+உள்ள|யில்|யைச்\s+சேர்ந்த)|(?:என்ற\s+)?இடத்தில்(?:\s+உள்ள)?)\s+", "", s)
        s = re.sub(rf"(?<![{_TA}])(?:{t}\s+)?{w}(?=\s+(?:அருகே|அருகில்))", town, s)
        s = re.sub(rf"(?<![{_TA}])(?:{t}\s+)?(?<![{_TA}.#]){_stem(a)}(?:ச்)?\s+சேர்ந்த\s+", "", s)
        s = re.sub(rf"(?<![{_TA}])(?:{t}|{_stem(town)})[\s,]+{w}(?<=ில்)", town_in(town), s)
        s = re.sub(rf"{w}(?<=ில்)", town_in(town), s)
        s = re.sub(rf"(?<![{_TA}])({t})[\s,]+(?<![{_TA}.#]){re.escape(a)}(?![{_TA}])", r"\1", s)
        s = re.sub(rf"(?<![{_TA}.#]){re.escape(a)}(?![{_TA}])", town, s)
    for c in cities:      # the town once, not twice in a row
        s = re.sub(rf"(?<![{_TA}]){re.escape(c)}\s*,\s*(?={re.escape(c)}(?![{_TA}]))", "", s)
        s = re.sub(rf"(?<![{_TA}]){re.escape(c)}\s+(?:மா)?நகரம்\s+(?={re.escape(town_in(c))})", "", s)
        s = re.sub(rf"{re.escape(town_in(c))}(\s+{re.escape(town_in(c))})+", town_in(c), s)
        s = re.sub(rf"(?<![{_TA}]){re.escape(c)}\s+{re.escape(town_in(c))}", town_in(c), s)
    return s


# owner 2 Jan 2027: in a sexual-offence news about a child the class is not told (town + age + class shows who it is); every other news about a person
# under 18 may tell the age, the class and the town, never the name
_NTH = (r"(?:\d{1,2}\s*-?\s*(?:ஆம்|ம்|வது|ஆவது)?|(?:முதலாம்|இரண்டாம்|மூன்றாம்|நான்காம்|ஐந்தாம்|ஆறாம்|ஏழாம்|எட்டாம்|ஒன்பதாம்|பத்தாம்|பதினொன்றாம்|பதினோராம்|பன்னிரெண்டாம்|பன்னிரண்டாம்))"
        r"\s*வகுப்பு|(?:பிளஸ்|ப்ளஸ்)[\s-]*(?:1|2|ஒன்|டூ|ஒன்று|இரண்டு)(?!\d)")
_STUDIES = r"(?:படிக்கும்|படித்து\s*வரும்|படித்து\s*வந்த|படித்த|பயிலும்|பயின்று\s*வரும்|பயின்று\s*வந்த)"
CLASS = re.compile(rf"(?<![\d{_TA}])(?:{_NTH})\s+(?:{_STUDIES}|படிக்கிறார்|படித்து\s*வருகிறார்|பயில்கிறார்|பயின்று\s*வருகிறார்|(?:பள்ளி\s*)?மாணவ)|"
                   r"\b(?:class\s*(?:\d{1,2}|[IVX]+)|\d{1,2}(?:st|nd|rd|th)[\s-]*(?:class|std|standard|grade)|plus[\s-]*(?:one|two|[12]))\s+(?:school\s*)?(?:girl|boy|student)", re.I)


def no_class(s):
    """the class of the child, and the college of an accused person under 18, go out of one text; the rest of the sentence stays"""
    now = r"(?=படிக்கிறார்|படித்து\s*வருகிறார்|பயில்கிறார்|பயின்று\s*வருகிறார்)"
    s = re.sub(rf"(பள்ளியில்\s+)(?:{_NTH})\s+{now}", r"\1", s)
    s = re.sub(rf"(?<![\d{_TA}])(?:{_NTH})\s+{now}", "பள்ளியில் ", s)
    s = re.sub(rf"(?<![\d{_TA}])(?:{_NTH})\s+{_STUDIES}\s+", "", s)
    s = re.sub(rf"(?<![\d{_TA}])(?:{_NTH})\s+(?=(?:பள்ளி\s*)?மாணவ)", "", s)
    s = re.sub(r"((?<!\d)1[0-7]\s*வயது\s+)(?:(?:அரசு|தனியார்|கலை|பொறியியல்)\s+)*(?:கல்லூரி|பாலிடெக்னிக்|ஐடிஐ|ஐ\.டி\.ஐ\.?)\s+(?:\S*(?:ஆண்டு|மாண்டு)\s+)?(?=மாணவ)", r"\1", s)
    return re.sub(r"\b(?:class\s*(?:\d{1,2}|[IVX]+)|\d{1,2}(?:st|nd|rd|th)[\s-]*(?:class|std|standard|grade)|plus[\s-]*(?:one|two|[12]))\s+(?=(?:school\s*)?(?:girl|boy|student))", "", s, flags=re.I)


def town_only(story):
    """a copy of a sexual-offence story that tells only the town: the areas of the city, the area of the women's police station and an unlisted
    area said right after the city go out of the headline, the voice, the caption and the cards; any other story comes back as it is"""
    try:
        if not _sexual_story(story):
            return story
        spec = story.get("slides_spec")
        whole = " ".join(str(story.get(k) or "") for k in ("tamil_headline", "headline_ta", "reel_script", "caption")) + " " + (
            " ".join(_strings(spec)) if isinstance(spec, (dict, list)) else str(spec or ""))
        areas = _told_areas(whole)

        def walk(x):
            if isinstance(x, str):
                return no_class(_english(_town_text(x, areas)))
            if isinstance(x, list):
                return [walk(v) for v in x]
            if isinstance(x, dict):
                return {k: walk(v) for k, v in x.items()}
            return x
        out = dict(story)
        for k in ("tamil_headline", "headline_ta", "reel_script", "caption", "slides_spec"):
            if out.get(k):
                out[k] = walk(out[k])
        return out
    except Exception as e:
        print("town-only repair skipped:", str(e)[:100])
        return story
