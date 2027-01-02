"""owner 2 Jan 2027: a crime news tells the event in full (what, where with the street of the crime, when, how much, how the police found them), but the
person who is said to have done it in general: 'ராசிபுரத்தைச் சேர்ந்த ஒருவர்'. The town may be told, never the area, village, colony or street the person is from,
and never the age (the name: noname.py). The person it happened to and the place of the crime are told as before.

  told(t)        known_issues check: an accused person's area or age in the headline, the voice, the cards or the caption
  repair(story)  'கோகுல் நகர் பகுதியைச் சேர்ந்த 35 வயது வாலிபர்' -> 'வாலிபர்'; a town said with the area stays ('சேலம் அருகே வலசையூர் பகுதியைச் சேர்ந்த வாலிபர்' ->
                 'சேலம் பகுதியைச் சேர்ந்த வாலிபர்'). Whose home it is, is read from the sentence; in doubt nothing is changed
  driver(t)      known_issues check: the driver or conductor of an accident news is not named (unless he died: the dead are named as before)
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
import noname as _n

_TA = "஀-௿"
# the towns of the other districts (towns.json has those of our ten): a taluk's or district's main town may be told
TOWNS = frozenset(("சென்னை கோயம்புத்தூர் திருநெல்வேலி நெல்லை தூத்துக்குடி நாகர்கோவில் கன்னியாகுமரி தென்காசி விருதுநகர் சிவகாசி ராஜபாளையம் அருப்புக்கோட்டை ஸ்ரீவில்லிபுத்தூர் சாத்தூர் திருச்சுழி காரியாபட்டி ராமநாதபுரம் பரமக்குடி ராமேஸ்வரம் கீழக்கரை முதுகுளத்தூர் கமுதி திருவாடானை "
                   "சிவகங்கை காரைக்குடி தேவகோட்டை மானாமதுரை திருப்பத்தூர் இளையான்குடி திண்டுக்கல் பழனி ஒட்டன்சத்திரம் கொடைக்கானல் நத்தம் வேடசந்தூர் நிலக்கோட்டை வத்தலக்குண்டு தேனி பெரியகுளம் போடிநாயக்கனூர் போடி கம்பம் உத்தமபாளையம் சின்னமனூர் ஆண்டிப்பட்டி புதுக்கோட்டை அறந்தாங்கி இலுப்பூர் "
                   "விராலிமலை ஆலங்குடி திருமயம் பொன்னமராவதி கந்தர்வக்கோட்டை தஞ்சாவூர் தஞ்சை கும்பகோணம் பட்டுக்கோட்டை பேராவூரணி பாபநாசம் ஒரத்தநாடு திருவையாறு திருவாரூர் மன்னார்குடி நன்னிலம் திருத்துறைப்பூண்டி நாகப்பட்டினம் வேதாரண்யம் மயிலாடுதுறை சீர்காழி தரங்கம்பாடி அரியலூர் ஜெயங்கொண்டம் செந்துறை "
                   "பெரம்பலூர் குன்னம் வேப்பந்தட்டை கடலூர் சிதம்பரம் விருத்தாசலம் பண்ருட்டி நெய்வேலி திட்டக்குடி காட்டுமன்னார்கோவில் விழுப்புரம் திண்டிவனம் செஞ்சி வானூர் திருவண்ணாமலை ஆரணி செய்யாறு வந்தவாசி போளூர் செங்கம் வேலூர் காட்பாடி குடியாத்தம் ஆம்பூர் வாணியம்பாடி நாட்றம்பள்ளி ஜோலார்பேட்டை "
                   "காஞ்சிபுரம் ஸ்ரீபெரும்புதூர் உத்திரமேரூர் செங்கல்பட்டு தாம்பரம் மதுராந்தகம் மாமல்லபுரம் திருக்கழுக்குன்றம் திருவள்ளூர் பொன்னேரி திருத்தணி ஆவடி பூந்தமல்லி கும்மிடிப்பூண்டி தருமபுரி தர்மபுரி அரூர் பாலக்கோடு பென்னாகரம் பாப்பிரெட்டிப்பட்டி காரிமங்கலம் கிருஷ்ணகிரி ஓசூர் தேன்கனிக்கோட்டை "
                   "ஊத்தங்கரை போச்சம்பள்ளி பர்கூர் ஊட்டி உதகை உதகமண்டலம் குன்னூர் கோத்தகிரி கூடலூர் பந்தலூர் நீலகிரி சங்கரன்கோவில் கடையநல்லூர் செங்கோட்டை அம்பாசமுத்திரம் வள்ளியூர் நாங்குநேரி கோவில்பட்டி திருச்செந்தூர் ஸ்ரீவைகுண்டம் எட்டயபுரம் விளாத்திகுளம் தக்கலை மார்த்தாண்டம் குளச்சல் உடுமலை "
                   "புதுச்சேரி காரைக்கால் பெங்களூரு பெங்களூர் மைசூரு மைசூர் ஹைதராபாத் திருப்பதி சித்தூர் மும்பை டெல்லி புதுடெல்லி கொல்கத்தா பாலக்காடு திருவனந்தபுரம் கொச்சி எர்ணாகுளம் திருச்சூர் கோழிக்கோடு மலப்புரம் இடுக்கி மூணாறு பாட்னா").split())
# a state or a country; what somebody belongs to that is no home
WIDE = re.compile(r"மாநில|(?<!\S)மாவட்ட[஀-௿]*$|நாட்டை|கேரளா?|ஆந்திர|கர்நாடக|தெலங்கான|தெலுங்கான|பீகார|பீஹார|ஒடிசா|ஒரிசா|ஒடிஷா|ஜார்(?:க்|கண்)|அசாம|அஸ்ஸாம|மேற்கு\s*வங்க|வங்காள|வங்கதேச|வங்காளதேச|பங்களாதேஷ|உத்தர\s*பிரதேச|உ\.?பி|மத்திய\s*பிரதேச|ராஜஸ்தான|குஜராத|மகாராஷ்டிர|மஹாராஷ்டிர|"
                  r"பஞ்சாப|சத்தீஸ்கர|திரிபுரா|பிரதேச|மணிப்பூர|நாகாலாந்த|மிசோரம|நேபாள|இலங்கை|நைஜீரிய|தமிழ்?நா|தமிழக|வட\s*மாநில|வெளி\s*(?:மாநில|மாவட்ட|ஊர|யூர)")
NO_HOME = re.compile(r"(?:கட்சி|அமைப்பு|சங்க|நிறுவன|கம்பெனி|குழு|கும்பல|கேங்|சமூக|சமுதாய|சாதி|ஜாதி|இன(?:த்|ம)|பிரிவ|வகுப்ப|மத(?:த்|ம)|குடும்ப|துறை|கல்லூரி|பள்ளி|அணி|திமுக|அதிமுக|தி\.?மு\.?க|பாஜக|பா\.?ஜ|தவெக|த\.?வெ\.?க|விசிக|பாமக|வங்கி|அலுவலக|ஸ்டேஷன்|நிலைய|தரப்ப|இயக்க|முன்னணி|பேரவை|படை|"
                    r"கோஷ்டி|தொழில|வயத|ரகத்|வகை|இவர்கள|அவர்கள|அவர|இவர|ஒருவர|நபர|பெண்|கணவ|மனைவ|தாயா?ை|மகனை|நாட்ட|மன்ற|மடத்|கோவிலை|கோயிலை|மில்லை|டிரஸ்ட்|அறக்கட்டளை|நீதிமன்ற|ஆண்ட|தேதி|நாளை|கழக|பேரை|மருத்துவமனை|போலீ|ஏஜென்சி|டிராவல்|பைனான்ஸ்|லாரியை|பஸ்சை|காரை)[஀-௿]*$")
_ONLY = re.compile(r"^(?:பகுதி|பகுதிகள்|பகுதியில்|ஏரியா|கிராமம்|கிராம|ஊர்|காலனி|நகர்|நகரம்|தெரு|வீதி|ரோடு|சாலை|சந்து|தோட்டம்|ஏரி|குளம்|மேடு|காடு|லேஅவுட்|லே|அவுட்|கார்டன்|அவென்யூ|குடியிருப்பு|புரம்|பாளையம்|பட்டி|கோட்டை|வட்டம்|தாலுகா|ஊராட்சி|பேரூராட்சி|நகராட்சி|மாநகர்|மாவட்டம்|மாவட்டத்தில்|மாவட்ட|பஸ்|ஸ்டாப்|ஸ்டாண்ட்|மெயின்|குறுக்கு|முதல்|கிராஸ்|வார்டு|"
                   r"கோவில்|கோயில்|பஞ்சாயத்து|ஸ்டேஷன்|சந்திப்பு|காம்பவுண்ட்|நாடார்|கவுண்டர்|செட்டியார்|முதலியார்|நாயக்கர்|நாயக்கன்|பிள்ளை|ஐயர்|அய்யர்|தேவர்|கோனார்|உடையார்|ராவுத்தர்)$")      # a word that needs the name before it
# streets and colonies with these names need nothing before them
_FAMOUS = re.compile(r"^(?:மாரியம்மன்|காளியம்மன்|விநாயகர்|முருகன்|அம்மன்|கே\.கே\.?|எம்\.ஜி\.ஆர்\.?|எம்ஜிஆர்|அண்ணா|காந்தி|நேரு|பெரியார்|அம்பேத்கர்|காமராஜர்|காமராஜ்|பாரதி|பாரதியார்|இந்திரா|ராஜீவ்|திருவள்ளுவர்|வள்ளுவர்|கலைஞர்|ஜீவா|வ\.உ\.சி\.?|விஓசி|ஜெ\.ஜெ\.?|சாஸ்திரி|நேதாஜி|பாரதிதாசன்|ஆசிரியர்)$")
_TITLE = re.compile(r"^(?:மகாத்மா|டாக்டர்|தந்தை|அறிஞர்|பேரறிஞர்|தியாகி|வீர|கர்மவீரர்|ஜவஹர்லால்)$")
_PART = re.compile(r"^(?:கிழக்கு|மேற்கு|வடக்கு|தெற்கு|வட|தென்|கீழ்|மேல்|கீழ|மேல|நடு|பழைய|புதிய|புது|சின்ன|பெரிய|சின்னக்|அக்ரஹாரம்|அக்ராகரம்|\d+(?:வது|ஆவது|-வது|ம்|ஆம்)?)$")
_JOIN = re.compile(r"^(?:மற்றும்|அருகே|அருகில்|அருகேயுள்ள|அருகிலுள்ள|அருகில்உள்ள|உள்ள|அடுத்த|அடுத்துள்ள|அடுத்தடுத்த|பக்கமுள்ள|பக்கம்|எல்லைக்குட்பட்ட|எல்லைக்கு|உட்பட்ட|ஒன்றியம்|தொகுதி|காவல்|போலீஸ்|ஆகிய|உள்ளிட்ட|(?:மா)?நகராட்சிக்கு(?:ட்பட்ட)?|பேரூராட்சிக்கு(?:ட்பட்ட)?|ஊராட்சிக்கு(?:ட்பட்ட)?)$")
_SUFFIX = re.compile(r"(?:பாளையம்|பட்டி|பட்டினம்|புரம்|நகர்|நகரம்|காலனி|தெரு|வீதி|ூர்|ஊர்|குளம்|பேட்டை|கோட்டை|சாவடி|குறிச்சி|மங்கலம்|நல்லூர்|வலசு|மேடு|காடு|பள்ளம்|பள்ளி|தோட்டம்|சத்திரம்|சந்தை|ஏரி|மலை|கரை|துறை|வாடி|கோவில்|கோயில்|கல்|குடி|பாடி|பாறை|கிராமம்|ரோடு|சாலை|தோப்பு|வளவு|திட்டு|குப்பம்|குழி|சேரி|மடை|அணை|மந்தை|தொட்டி|பண்ணை|கவுண்டனூர்|கொட்டாய்|விளை|வயல்|கிணறு|பாக்கம்)$")
# a word that cannot belong to a place's name: a verb form, a case ending, a clock time
_STOP = re.compile(r"(?:ில்|ல்|ந்த|ட்ட|ற்ற|த்த|ன்ற|ிய|ுள்ள|ும்|ாக|ால்|ுக்கு|க்கு|ின்|டன்|ிடம்|து|னர்|ார்|ார்கள்|வர்|வர்கள்|வரும்|ை|ை[கசதப]்|ோது|போது|ென|என|பின்|பின்னர்|முன்|தான்|ே|கள்|தாக|ாவது|ன்|ஒரு|அதன்படி|படி|எனவே|மேலும்|இதில்|அதில்)$")
# a place's name may end in ை (குகை), a person in the accusative too (வாலிபரை)
_STOP_NAME = re.compile(_STOP.pattern.replace("|ை|", "|[ரனளவய]ை|த்தை|ட்டை|ற்றை|களை|"))
_SAME = re.compile(r"^(?:அதே|இதே|அப்|இப்|அந்த|இந்த|ஒரே)$")
_LAST = r"(?P<last>[஀-௿A-Za-z0-9.\-]*ை)(?:[சத]்)?"
HOME = re.compile(rf"(?<![{_TA}.]){_LAST}\s+சேர்ந்த(?P<p>வர்கள்|வர்|வன்|வள்|வரை|வர்களை)?(?![{_TA}])\s*|"
                  rf"(?<![{_TA}.])(?P<in>[஀-௿A-Za-z0-9.\-]*(?:ில்|ல்))\s+(?:வசிக்கும்|வசித்து\s+வரும்|வசித்து\s+வந்த|வசித்த)(?![{_TA}])\s+")
AGE = re.compile(rf"(?<![\d.,/-])(?:\d{{2}}(?:\s*வயது)?\s*(?:,|மற்றும்|முதல்|-)\s*)*\d{{2}}\s*வய(?:துடைய|துள்ள|தான|து\s*மதிக்கத்தக்க|துக்கு\s*உட்பட்ட|துக்குட்பட்ட|து\s*வரை\s*உள்ள|து\s*வரையிலான|து)(?![{_TA}])\s*,?\s*|(?<=[{_TA}])\s*\(\s*(?:வயது\s*)?\d{{2}}(?:\s*வயது)?\s*\)")

_NOUN = (r"(?:என்பவர்?|ஆகியோர்?|ஒருவர்?|மற்றொருவர்?|இருவர்?|மூவர்?|நால்வர்?|ஐவர்?|சிலர்?|நபர்?|நபர்கள்?|பேர்?|வாலிபர்?|வாலிபர்கள்?|இளைஞர்?|இளைஞர்கள்?|ஆசாமி|பெண்|பெண்கள்?|ஆண்|முதியவர்?|மூதாட்டி|தொழிலாளி|தொழிலாளர்?|விவசாயி|வியாபாரி|டிரைவர்?|ஓட்டுநர்?|ஊழியர்?|நிர்வாகி|ரவுடி|மாணவர்?|மாணவன்?|மாணவி|தம்பதி|உரிமையாளர்?|"
         r"கணவர்?|மனைவி|காவலாளி|ஆசிரியர்?|பெயிண்டர்?|மெக்கானிக்|டைலர்?|எலக்ட்ரீஷியன்|சகோதரர்?|சகோதரர்கள்?|அதிபர்?|மேலாளர்?|கண்டக்டர்?|நடத்துநர்?|வக்கீல்|பிரமுகர்?|ஆசாமிகள்?|கொத்தனார்|மேஸ்திரி|சாமியார்|இன்ஜினியர்|பொறியாளர்?|சிறுவர்?|சிறுவன்?|சிறுமி|புரோக்கர்?|தரகர்?|முதலாளி|அலுவலர்?|ஜோதிடர்?)")
# the noun's case
_CASE = re.compile(rf"(?<![{_TA}]){_NOUN}(?P<c>(?:கள|ர|வர|ப|ட|ண|ய|வ)?(?:ை(?:[கசதப]்)?|(?:ு|ிற்)?க்கு(?:[கசதப]்)?(?:ம்)?|ுக்கு(?:ம்)?|ி?(?:ன்|னுடைய|டைய)|து|ி?டம்(?:\s*இருந்து)?|ி?டமிருந்து|ால்|ும்)?)(?:\s+(?P<m>மீது|மேல்|தரப்பில்|வீட்டில்|வீட்டின்|வீட்டை|வீட்டுக்கு))?(?![{_TA}])")
ARREST = re.compile(r"கைது|பிடித்(?:த|து)|பிடிபட்ட|சிறையில்|சிறைக்கு|தேடி\s*வரு|தேடுகின்ற|குண்டர்|குண்டாஸ்|ஜாமீன்|ரிமாண்ட|ஆஜர்|காவலில்|சரணடை|தண்டனை|அபராத|விசாரித்து|விசாரணை|மடக்கி|சுற்றி\s*வளை|எச்சரி")
DID = re.compile(r"திருடி|திருடுவ|திருட\s*முய|பறித்(?:து|த|ததாக)|பறிக்க|கொள்ளையடி|கடத்தி|கடத்த\s*முய|பதுக்கி|விற்ற|விற்பனை(?:யில்|க்காக|க்கு|\s*செய்)|விற்பதாக|விற்று|மோசடி\s*செய்|ஏமாற்றி|மிரட்டி|மிரட்டல்\s*விடு|தாக்கி(?:ய|னர்|னார்|யதாக|யதில்|விட்டு)|வெட்டி(?!க்?\s*கொ(?:ல்லப்|லை\s*செய்யப்))|குத்தி(?!க்?\s*கொ(?:ல்லப்|லை\s*செய்யப்))|கொலை\s*செய்(?:த|து|ய(?!ப்ப))|கொன்ற|கொன்று|"
                 r"(?:தொந்தரவு|தொல்லை)\s*(?:கொடு|அளி|செய்)|ஈடுபட்ட|ஈடுபட்டு|அத்துமீறி|தப்பி|தலைமறைவ|உடைத்து|புகுந்து|தீ\s*வைத்த|வைத்திருந்த|பயன்படுத்தி|சூதாடி|தகராறில்\s*ஈடு|அடித்து|அடித்த|கஞ்சா|போதை|குட்கா|லாட்டரி|மது\s*(?:பாட்டில்|விற்)")
# it happened to this person
SUFFERED = re.compile(r"^(?:\S+\s+){0,3}?(?:கொலை(?!\s*செய்(?:த|து(?!\s*கொ)|ய(?!ப்ப)))|கொல்லப்பட்ட|தாக்கப்பட்ட|உயிரிழ|இறந்|பலி|படுகாயம|காயம|சடலம|மாயம|தற்கொலை|பாதிக்கப்பட்ட|ஏமாந்|இழந்|புகார்|அளித்த|கொடுத்த\s*புகார|மீட்க|வீடு|வீட்டி|கடை\s*(?:நட|வை)|கடையில்|நிலத்|தோட்டத்)")
# what somebody does before a thing happens to him - or before he does it
WENT = re.compile(r"^(?:\S+\s+){0,5}?(?:சென்ற|சென்று|நடந்து|நின்ற|நின்று|தூங்கி|வந்தபோது|இருந்தபோது)")
COMPLAINT = re.compile(r"ஆளான|தாக்குதலுக்கு|(?:குத்தி|வெட்டி|அடித்து|தாக்கி|எரித்து|நெரித்து|சுட்டு)(?:க்)?\s*கொ(?:லை\s*செய்யப்|ல்லப்)|புகார்\s*(?:அளி|கொடு|செய்|மனு|தெரி)|அளித்த\s*புகார|கொடுத்த\s*புகார|புகாரி|உயிரிழ|இறந்|பலியா|படுகாயம|காயமடை|சடலம|இழந்த|பறிகொடு|ஏமாந்|மாயம|காணவில்லை|தற்கொலை|பாதிக்கப்பட்ட|கொல்லப்பட்ட|தாக்கப்பட்ட|கொலை\s*செய்யப்பட்ட|கொலை\s*வழக்க|மீட்கப்பட்ட")
FOUND = re.compile(r"(?:கைது\s*செய்யப்பட்ட(?:வர்|வர்கள்|து)|கைதான(?:வர்|வர்கள்)|பிடிபட்ட(?:வர்|வர்கள்)?|ஈடுபட்ட(?:வர்|வர்கள்|து)|திருடிய(?:வர்|வர்கள்|து)|தாக்கிய(?:வர்|வர்கள்)|குற்றம்\s*சாட்டப்பட்ட(?:வர்|வர்கள்)|மர்ம\s*(?:நபர்|நபர்கள்)|விசாரணையில்,?\s*(?:அவர்|இவர்|அவர்கள்|இவர்கள்))")
_DEAD = re.compile(r"இறந்த|உயிரிழந்த|சடலம|மாயமான|காணவில்லை|பலியான")
# right before the home or the age: what this person is said to have done
_DOER = re.compile(r"(?:(?:ஈடுபட்ட(?:தாக)?|திருடியதாக|விற்றதாக|விற்பனை\s*செய்ததாக|தாக்கியதாக|பறித்ததாக|மிரட்டியதாக|கொலை\s*செய்ததாக|மோசடி\s*செய்ததாக|கடத்தியதாக|பதுக்கியதாக|ஈடுபட்டிருந்த|ஈடுபட்டு\s*வந்த|ஈடுபட\s*முயன்ற|திருடிய|விற்ற|விற்பனை\s*செய்த|விற்பனைக்கு\s*வைத்திருந்த|வைத்திருந்த|பறித்த|தாக்கிய|கைதான|கைதாகிய|கைது\s*செய்யப்பட்ட|தலைமறைவாக\s*இருந்த|தலைமறைவான|தேடப்பட்ட|தேடப்பட்டு\s*வந்த|கொன்ற|கொலை\s*செய்த|அத்துமீறிய|வெட்டிய|குத்திய|"
                   r"மிரட்டிய|கடத்திய|கடத்தி\s*வந்த|பதுக்கிய|பதுக்கி\s*வைத்திருந்த|மோசடி\s*செய்த|ஏமாற்றிய|உடைத்த|அடித்த|தீ\s*வைத்த|தொல்லை\s*கொடுத்த|தொந்தரவு\s*(?:செய்த|கொடுத்த)|கொள்ளையடித்த|சந்தேகப்படும்படி\s*(?:நின்ற|நின்றிருந்த|சுற்றித்திரிந்த|திரிந்த)|பிடிபட்ட|சிக்கிய|கொளுத்திய|சூதாடிய|செய்ய\s*முயன்ற|திருட\s*முயன்ற|"
                   r"சீண்டலில்\s*ஈடுபட்ட|குற்றம்\s*சாட்டப்பட்ட))\s*,?\s*$")
_MORE = re.compile(rf"^\s*(?:(?:\d+\s+|மற்றும்\s+|ஆகிய\s+)*){_CASE.pattern}")
_OTHER = re.compile(rf"(?<![{_TA}])(?:மர்ம\s*(?:நபர்|நபர்கள்|ஆசாமி|ஆசாமிகள்|கும்பல்)|(?:\d+|இரண்டு|மூன்று|நான்கு)\s*பேர்|ஒருவர்|இருவர்|மூவர்|வாலிபர்|வாலிபர்கள்|இளைஞர்|இளைஞர்கள்|நபர்|நபர்கள்|கும்பல்|கணவர்|மனைவி|மகன்|சிலர்|ரவுடி)(?![{_TA}])")
_TAG = re.compile(r"</?b>")
_SENT = re.compile(r"(?<=[.!?])\s+|\n")


def _sentences(v):
    """[(start, text)]; an initial or a short form ('ஓ. ராஜபாளையம்', 'ரூ.') ends no sentence"""
    out, at = [], 0
    for m in _SENT.finditer(v):
        if v[m.start()] != "\n" and re.search(rf"(?:^|[\s.])[{_TA}A-Za-z]{{1,3}}\.$", v[at:m.start()]) and not re.search(r"(?:து|ார்)\.$", v[at:m.start()]):
            continue
        out.append((at, v[at:m.start()]))
        at = m.end()
    return out + [(at, v[at:])]


_ALL = None


def _known_towns():
    global _ALL
    if _ALL is None:
        _ALL = TOWNS | set(_p._near_towns()[1]) | {"சேலம்", "ஈரோடு", "கரூர்", "நாமக்கல்", "திருப்பூர்", "கோவை", "திருச்சி", "மதுரை", "ராணிப்பேட்டை", "கள்ளக்குறிச்சி"}
    return _ALL


def _base(word):
    """the name without its case ending: 'ராசிபுரத்தை' -> 'ராசிபுரம்', 'ஈரோட்டை' -> 'ஈரோடு', 'கரூரை' -> 'கரூர்', 'கோவையை' -> 'கோவை'"""
    w = re.sub(r"ை[சதகப]்$", "ை", word.strip(" .,"))
    w = re.sub(r"(?:யில்|யிலுள்ள)$", "யை", re.sub(r"(?<!ய)ில்$", "ை", w))
    for a, b in (("த்தை", "ம்"), ("ட்டை", "ட்டு"), ("ட்டை", "டு"), ("ற்றை", "று"), ("ல்லை", "ல்"), ("யை", ""), ("வை", ""), ("ை", "்"), ("ை", "ு")):
        if w.endswith(a) and w[:-len(a)] + b in _known_towns():
            return w[:-len(a)] + b
    for a, b in (("த்தை", "ம்"), ("ல்லை", "ல்"), ("யை", ""), ("வை", ""), ("ை", "்")):
        if w.endswith(a) and len(w) > len(a) + 1:
            return w[:-len(a)] + b
    return w


def _acc(town):
    """'ராசிபுரம்' -> 'ராசிபுரத்தை'"""
    for a, b in (("ம்", "த்தை"), ("ட்டு", "ட்டை"), ("டு", "ட்டை"), ("று", "ற்றை"), ("கல்", "கல்லை"), ("ு", "ை"), ("ா", "ாவை"), ("்", "ை")):
        if town.endswith(a):
            return town[:-len(a)] + b
    return town + "யை"


# before 'வீதி', 'நகர்': the name of a street may be a person's ('செங்குட்டுவன் வீதி', 'அண்ணாமலையார் நகர்'), never one of these
_NOT_NAME = re.compile(rf"^(?:தேதி|மணி|நாள்|ஆண்டு|மாதம்|நேற்று|இன்று|காலை|மாலை|இரவு|அவர்|இவர்|அவர்கள்|இவர்கள்|அவரை|போலீசார்|போலீஸ்|அங்கு|இங்கு|இந்த|அந்த|ஒரு|மேலும்|அதில்|இதில்|{_NOUN})$|(?:ில்|ந்த|ட்ட|ற்ற|த்த|ன்ற|ுள்ள|ும்|ாக|ுக்கு|க்கு|ிடம்|ுடன்|னர்|ார்கள்|வர்கள்|வரும்|[ரனளவய]ை|ட்டை|ற்றை|களை|ை[கசதப]்|போது|பின்னர்|தாக|டி|த்து|ந்து|ட்டு|ற்று)$")


def _like_place(w):
    """a word that is a place's name or the kind of a place"""
    return bool(w and (w in _known_towns() or w in _p._near_towns()[0] or _SUFFIX.search(w) or _PART.match(w) or re.match(r"^(?:மாவட்டம்?|மாநிலம்|தாலுகா|வட்டம்)$", w)))


def _place_start(s, at):
    """where the place's name begins that ends before `at` (the word with the case ending starts there)"""
    words = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\S+", s[:at])][::-1][:16]
    clean = [w.strip("(),:;📍🔸•-") for _, _, w in words] + [""]
    start, need = at, bool(_ONLY.match(_base(re.match(r"\S*", s[at:]).group(0))) or re.match(r"பகுதி", s[at:]))
    for i, (a, b, w) in enumerate(words):
        bare, comma = clean[i], w.endswith(",")
        if not bare or (re.search(r"[.!?:;]$", w) and not re.search(r"(?:^|[.])[^.]{1,3}\.$", w)) or (comma and not _like_place(bare) and not _FAMOUS.match(bare) and not (_like_place(clean[i + 1]) or _JOIN.match(clean[i + 1]))):
            break
        if _SAME.match(bare) or _like_place(bare) or _JOIN.match(bare):
            start = a
            need = (not comma or bare in ("மாவட்டம்", "மாநிலம்")) and bool(_ONLY.match(bare) or re.match(r"^(?:\S*ராட்சிக்கு\S*|ஆகிய|உள்ளிட்ட|அருகே|அருகில்|அருகேயுள்ள|அருகிலுள்ள|அடுத்த|அடுத்துள்ள|மாவட்டம்?|மாநிலம்)$", bare))
        elif _FAMOUS.match(bare) or (i and _TITLE.match(bare) and _FAMOUS.match(clean[i - 1])):
            start, need = a, False
        elif _ONLY.match(bare) and not comma:
            start, need = a, True
        elif need and not comma and not _NOT_NAME.search(bare) and re.search(rf"^[{_TA}A-Z.]+$", bare):
            start, need = a, False
        elif not _STOP_NAME.search(bare) and not _n._known(bare) and re.search(rf"^[{_TA}.]+$", bare) and not _NOT_NAME.search(bare) and (_like_place(clean[i + 1]) or _JOIN.match(clean[i + 1]) and clean[i + 1] != "மற்றும்") and (comma or not words[min(i + 1, len(words) - 1)][2].endswith(",") or clean[i + 1] in ("மாவட்டம்", "மாநிலம்")):
            start, need = a, False      # a name between two places ('செட்டிபாளையம் நடராஜா நாடார் வீதி')
        else:
            break
    while True:      # a joining word cannot begin it
        m = re.match(r"\s*(?:மற்றும்|ஆகிய|உள்ளிட்ட|உள்ள|உட்பட்ட|அருகே|அருகில்|அருகேயுள்ள|அடுத்த|காவல்|போலீஸ்|எல்லைக்குட்பட்ட|,)\s+", s[start:at])
        if not m:
            return start
        start += m.end()


def _town_of(place, story=""):
    """(the place may be told as it is, the town to tell instead '' = none) for 'சேலம் அருகே வலசையூர் பகுதியை' """
    words = [x.strip(" ,.") for x in place.split()]
    last = _base(words[-1])
    core = [w for w in words[:-1] if w] + [last]
    if last in ("பகுதி", "பகுதிகள்", "ஏரியா", "ஊர்", "கிராமம்", "நகரம்", "நகராட்சி", "பேரூராட்சி", "ஊராட்சி", "தாலுகா", "வட்டம்") and len(core) > 1:
        core = core[:-1]
    if re.match(r"^மாவட்ட", last) or WIDE.search(last) or NO_HOME.search(words[-1]) or (len(core) == 1 and WIDE.search(core[0])):
        return True, ""
    towns, joined = _known_towns(), re.search(r"மற்றும்|,\s*\S+\s*,", place)
    names, i = [], 0
    while i < len(core):      # two-word towns too ('பரமத்தி வேலூர்')
        two = " ".join(core[i:i + 2])
        k = 2 if two in towns else 1
        names.append(two if k == 2 else core[i])
        i += k
    rest = [n for n in names if not _JOIN.match(n)]
    if all(n in towns or re.match(r"^மாவட்ட", n) for n in rest):
        return True, ""
    if joined:
        return False, ""
    found = [n for i, n in enumerate(names) if n in towns and not (i + 1 < len(names) and re.match(r"^மாவட்ட|^தாலுகா|^வட்டம்", names[i + 1])) and not (i and _PART.match(names[i - 1]))]
    if found:
        return False, found[-1]
    near = [t for t in dict.fromkeys(_p._near_towns()[0].get(" ".join(n for n in names if not _JOIN.match(n)), [])) if re.search(_p._stem(t), story)]
    if len(near) == 1:
        return False, near[0]
    return False, next((f"{names[i]} " + ("மாநிலம்" if names[i + 1].startswith("மாநில") else "மாவட்டம்") for i in range(len(names) - 1) if re.match(r"^(?:மாவட்ட|மாநில)", names[i + 1]) and names[i] not in ("வட", "வெளி", "பிற")), "")


def _lemma(noun):
    return re.sub(r"(?:்|கள்?|களை?)$", "", noun)[:6]


def _accused_nouns(head):
    """the words the headline uses for the person who did it ('விற்பனை செய்த வாலிபர் கைது' -> வாலிபர)"""
    out, all_ = set(), [(_lemma(m.group(0)), m) for m in _CASE.finditer(head)]
    for lem, m in all_:
        if [x for x, _ in all_].count(lem) == 1 and (_DOER.search(head[:m.start()].rstrip()) or _DOER.search(re.sub(r"\s*\d+\s*$", "", head[:m.start()])) or
                                                    (not m.group("c") and re.match(rf"\s*(?:(?!கொலை|பலி|உயிர|இறந்|தற்கொ|{_NOUN}(?![{_TA}]))[^\s:;,]+\s+){{0,2}}?(?:கைது|குண்டாஸ்|சிறை)", head[m.end():])) or
                                                    (m.group("m") == "மீது" and re.match(r"\s*(?:\S+\s+){0,3}?(?:வழக்கு|புகார்|குண்டர்)", head[m.end():]))):
            out.add(lem)
    return out


def _named_at(text):
    """(the case, where it ends, மீது ...) of a person's name that begins this text, None = no name there"""
    m = re.match(r"\s*(?:அவர்|இவர்|அவர்கள்|இவர்கள்)(?![஀-௿])", text)
    if m:
        return "", m.end(), ""
    m = re.match(rf"\s*,?\s*(?:[{_TA}]{{1,3}}\.\s*)*([{_TA}]{{3,}})(?:\s+([{_TA}]{{3,}}))?", text)
    if not m or not (_n._known(m.group(1)) or (m.group(2) and _n._known(m.group(2)) and not re.match(rf"^{_NOUN}$", m.group(1)))):
        return None
    last = 2 if m.group(2) and _n._known(m.group(2)) else 1
    c = re.search(r"(?:ை(?:[கசதப]்)?|ுக்கு(?:ம்)?|க்கு|ிடம்|ின்|ால்)$", m.group(last))
    end, called = m.end(last), re.match(r"\s*(?:\(\s*\d+[^)]*\)\s*)?,?\s*(?:\d{2}\s*,?\s*)?என்ப(?:வர|வன|வள)([஀-௿]*)", text[m.end(last):])
    case = c.group(0) if c else ""
    if called:
        end, case = end + called.end(), re.sub(r"^்$", "", called.group(1))
    over = re.match(r"\s*(மீது|மேல்|வீட்டில்|வீட்டின்|வீட்டை|வீட்டுக்கு)(?![஀-௿])", text[end:])
    return case, end + (over.end() if over else 0), over.group(1) if over else ""


def _role(s, a, b, nouns=(), nxt=""):
    """whose home or age this is: 1 = the one who is said to have done it, -1 = somebody else, 0 = not sure. s = the sentence, [a:b) = the home or the age in it"""
    head, tail = s[:a], s[b:]
    doer = bool(_DOER.search(head))
    found = bool(FOUND.search(head) and not _DEAD.search(s))
    one = re.search(r"சேர்ந்த(வர்கள்|வர்|வன்|வள்|வரை|வர்களை)\s*$", s[a:b])
    case = where = lem = ""
    at, m = 0, None
    if one:
        case = "ை" if one.group(1).endswith("ை") else ""
        more = re.match(rf"\s*(?:{_NOUN})(?![{_TA}])", tail)
        at = more.end() if more else 0
    else:
        if not _named_at(tail):
            m = _CASE.search(tail[:110])
            if m and not doer and re.search(r"[.!?]|சேர்ந்த", tail[:m.start()]):
                m = None
            if not m:
                return int(doer or (found and bool(re.search(r"(?:என|என்று|என்பது|என்பதும்)\s+(?:\S+\s+)?தெரிய", tail))))
            lem, at, end = _lemma(m.group(0)), m.end(), m
            while not end.group("c") or end.group("c") == "ும்":      # 'வாலிபர் ஒருவர் மீது', 'வாலிபர் மற்றும் 4 சிறுவர்களுடன்'
                more = _MORE.match(tail[at:])
                if not more or end.group("m"):
                    break
                at += more.end()
                end = more
            case, where = end.group("c") or "", end.group("m") or ""
            if case.endswith("ும்") and "க்கு" not in case:
                case = ""
        if not case and not where and _named_at(tail[at:]):      # 'தொழிலாளி சதீஷ்குமாரிடம்': the name has the case
            case, more, where = _named_at(tail[at:])
            at += more
        both = re.match(r"[^.!?]{0,140}?(?=ஆகிய)", tail[at:])      # 'கீர்த்தி, நவீன் ஆகிய இரண்டு இளைஞர்களைத் தாக்கினர்': the case comes after the list
        last = _CASE.search(tail[at + both.end():at + both.end() + 60]) if both and not case and not where else None
        if last and "சேர்ந்த" not in both.group(0):
            case, where = last.group("c") or "", last.group("m") or ""
            at += both.end() + last.end()
            if case.endswith("ும்") and "க்கு" not in case:
                case = ""
    rest = tail[at:]
    if doer and not (case.startswith("ை") and re.match(r"\s*,?\s*(?:\S+\s+){0,3}?(?:தாக்கி|வெட்டி|குத்தி|கொலை|மிரட்டி)", rest)):
        return 1
    did, got = DID.search(rest), ARREST.search(rest)
    if where in ("மீது", "மேல்"):
        m = re.search(r"வழக்கு|புகார்|குண்டர்|குற்றச்சாட்டு|குற்றப்பத்திரிகை|நடவடிக்கை|குற்றம்", rest)
        return 1 if m and not re.search(r"தாக்குதல்|மோதி|மோதிய|ஏறி|வீசி|ஊற்றி|தாக்கி", rest[:m.start()]) else -1
    if where:
        return 1 if re.match(r"\s*(?:\S+\s+){0,6}?(?:பறிமுதல்|பதுக்கி|சோதனை|விற்பனை)", rest) else -1
    if re.search(r"டம்|டமிருந்து", case):
        m = re.search(r"விசாரணை|விசாரி|பறிமுதல்|கைப்பற்ற|போலீசார்|சோதனை", rest)
        return 1 if m and not re.search(r"பறித்|பறிக்|மோசடி|திருடி|ஏமாற்றி|வாங்கி|தகராறு|தொல்லை|அத்துமீற|பழகி|கூறி|பேசி|சேர்ந்த|சீண்ட|சில்மிஷ", rest[:m.start()]) else -1
    if "க்கு" in case:
        if re.search(r"சிறை|தண்டனை|அபராத|ஆயுள்|சம்மன்", rest[:120]) and not re.search(r"சேர்ந்த", rest[:120]):
            return 1
        return 1 if lem and lem in nouns else 0
    if "ை" in case:
        m = re.search(ARREST.pattern + r"|போலீசார்\s+(?:\S+\s+){0,3}?(?:விசாரி|பிடி|தேடி)", rest)
        return 1 if m and not re.search(DID.pattern + r"|சேர்ந்த|கைவிட|கேலி|கிண்டல்", rest[:m.start()]) else -1
    if re.search(r"(?:ன்|டைய|து|ால்)$", case):
        return 1 if re.match(r"\s*(?:\S+\s+){0,3}?(?:ஜாமீன்|முன்ஜாமீன்)", rest) else 0
    if SUFFERED.search(rest.lstrip(" ,")) and not re.match(r"\s*,?\s*(?:\S+\s+){0,3}?(?:புகார்)\s*(?:கூற|எழ)", rest):
        return -1
    first = min((m.start() for m in (did, got) if m), default=None)
    sad = COMPLAINT.search(rest)
    if sad and (first is None or sad.start() <= first):
        return -1
    if first is not None:
        if _OTHER.search(rest[:first]) or "சேர்ந்த" in rest[:first]:
            return 0
        return 0 if WENT.search(rest[:first + 1].lstrip(" ,")) and lem not in nouns else 1
    if found and re.search(r"தெரிய\s*வந்த|தெரிந்த|என\s|என்ப|^\s*\.?\s*$", rest):
        return 1
    if lem and lem in nouns:
        return 1
    did = DID.search(nxt) or re.search(r"(?:தாக|என)க்?\s*கூறி", nxt)
    if re.match(r"\s*(?:இவர்|அவர்|இவர்கள்|அவர்கள்)(?![஀-௿])", nxt) and did and not COMPLAINT.search(nxt[:did.start()]) and not _OTHER.search(nxt[:did.start()]):
        return 1      # '... ஒருவர் காட்டேஜில் பணிபுரிந்து வருகிறார். இவர் பெண்ணை ஏமாற்றி ...'
    return 0


def _marks(v, nouns, story):
    """[(a, b, role, kind, the place, its p)] of every home and age in this text"""
    out = []
    parts = _sentences(v)
    for (at, s), nxt in zip(parts, [x for _, x in parts[1:]] + [""]):
        for m in HOME.finditer(s):
            word = m.group("last") or m.group("in")
            if NO_HOME.search(word) or WIDE.search(word) or re.match(r"^(?:\S*ுடன்|அனை|ஒன்)", word):
                continue
            a = _place_start(s, m.start())
            place = s[a:m.end("last") if m.group("last") else m.end("in")]
            if len(re.sub(r"\s", "", place)) < 4 or (m.group("in") and not (_SUFFIX.search(_base(word)) or _ONLY.match(_base(word)) or _base(word) in _known_towns())):
                continue
            out.append((at + a, at + m.end(), _role(s, a, m.end(), nouns, nxt), "home", place, m.group("p") or ""))
        for m in AGE.finditer(s):
            out.append((at + m.start(), at + m.end(), _role(s, m.start(), m.end(), nouns, nxt), "age", m.group(0), ""))
    return out


def _key(place):
    words = [w.strip(" ,.") for w in place.split()]
    last = _base(words[-1])
    return last if last not in ("பகுதி", "பகுதிகள்", "ஏரியா", "ஊர்", "கிராமம்") or len(words) < 2 else words[-2]


_GOES = object()      # the line or sentence cannot be told without the area: it goes


def _instead(place, p, after, story):
    """what is said instead of '<place> சேர்ந்த...': None = it may stay"""
    here = place.split()[-1]
    fine, town = _town_of(place, story)
    same = re.match(r"^(?:அதே|இதே|அப்பகுதி|இப்பகுதி|அந்த|இந்த|ஒரே)", place)
    if fine and not same:
        return None
    home = not re.search(r"(?:ில்|ல்)$", here)
    if town and not same:
        if re.search(r"(?:மாவட்ட|மாநில)ம்$", town):
            town = town[:-2] + ("த்தை" if home else "த்தில்")
        elif "பகுதி" in place or "அருகே" in place or "அடுத்த" in place or not home:
            town += " பகுதியை" if home else " பகுதியில்"
        else:
            town = _acc(town)
        return f"{town}ச் சேர்ந்த{p} " if home else f"{town} வசிக்கும் "
    if not p:
        return ""
    if re.match(r"\s*(?:(?:அவர்|இவர்|ஒருவர்|அவர்கள்|இவர்கள்)\s*)?(?:$|[.]|என(?:\s|$|த்|ப்|க்|ச்|்ற|்பது))", after) or re.match(rf"\s*[{_TA}.]+(?:\s+[{_TA}.]+)?\s*\.?\s*$", after.split("\n")[0]):
        return _GOES
    if re.match(rf"\s*(?:\d+\s+பேர்|{_NOUN}(?![{_TA}]))", after) or _n._known((after.split() or [""])[0].strip(",.()")):
        return ""
    return {"வர்கள்": "அவர்கள் ", "வர்களை": "அவர்களை ", "வரை": "அவரை "}.get(p, "அவர் ")


def _plain_map(v):
    """(the text without <b>, the place of every letter in the text with it)"""
    keep, idx, at = [], [], 0
    for m in re.finditer(r"</?b>|$", v):
        keep.append(v[at:m.start()])
        idx += range(at, m.start())
        at = m.end()
    return "".join(keep), idx + [len(v)]


def _general(v, nouns, story, sure):
    for _ in range(5):      # in a list ('அ-வைச் சேர்ந்த ..., ஆ-வைச் சேர்ந்த ... ஆகிய 3 பேர் கைது') the last one is understood first
        new, left = _once(v, nouns, story, sure)
        if new == v:
            break
        v = new
    return v, left


def _once(v, nouns, story, sure):
    """(the text with every accused person told in general, a line that cannot be told so is left)"""
    plain, idx = _plain_map(v)
    edits, left = [], False
    for a, b, role, kind, place, p in _marks(plain, nouns, story):
        if role < 0 or (role == 0 and (_key(place) if kind == "home" else re.sub(r"\D+", " ", place).strip()) not in sure):
            continue
        new = "" if kind == "age" else _instead(place, p, plain[b:], story)
        if new is _GOES:
            left = True
        elif new is not None:
            edits.append((a, b, new))
    for a, b, new in edits[::-1]:
        raw = [i for i in range(idx[a], idx[b]) if i in set(idx[a:b])]
        keep = "".join(v[i] for i in range(idx[a], idx[b]) if i not in set(raw))
        v = v[:idx[a]] + new + keep + v[idx[b]:]
    if edits:
        v = re.sub(r"<b>(\s*)</b>", r"\1", v)
        v = re.sub(r"[ \t]{2,}", " ", v)
        v = re.sub(r"[ \t]+([,.])", r"\1", v)
        v = re.sub(r"(?m)^[ \t]*,[ \t]*", "", v)
    return v, left


def _sure(texts, nouns, story):
    """the areas and ages that some sentence of this news ties to the accused person"""
    out, others = set(), set()
    for v in texts:
        for _, _, role, kind, place, _ in _marks(_TAG.sub("", v), nouns, story):
            k = _key(place) if kind == "home" else re.sub(r"\D+", " ", place).strip()
            (out if role > 0 else others if role < 0 else set()).add(k)
    return out - others - {"அதே", "அப்பகுதி", "இப்பகுதி"}


def _crime(head):
    return _n.is_crime(head)


def told(t):
    """known_issues check; a fault in the check itself never stops a news"""
    try:
        return _told(t)
    except Exception as e:
        print("the accused person's home was not checked:", str(e)[:100], flush=True)
        return ""


def _told(t):
    head = str(t.get("headline") or "")
    if not _crime(head):
        return ""
    texts = [head, str(t.get("script") or ""), str(t.get("caption") or ""), *(str(x) for x in [*(t.get("cards") or []), *(t.get("hook") or [])])]
    nouns, story = _accused_nouns(head), "\n".join(texts)
    sure = _sure(texts, nouns, story)
    for v in texts:
        new, left = _general(v, nouns, story, sure)
        if new != v or left:
            was = next((place for _, _, role, kind, place, p in _marks(_TAG.sub("", v), nouns, story) if role >= 0 and (kind == "age" or _instead(place, p, "", story) is not None)), "")
            return (f"the area, street or age of an accused person is told ('{was.strip()[:60]}') - tell only the town ('ராசிபுரத்தைச் சேர்ந்த ஒருவர்') or nothing of the home, never the "
                    "area, village, colony or street and never the age; the place of the crime and the person it happened to may stay")
    return ""


def repair(story):
    """a copy of the story with the accused person told in general, or the story itself"""
    try:
        import known_issues
        head = str(story.get("headline_ta") or story.get("tamil_headline") or "")
        if not _crime(head):
            return story
        t = known_issues.texts(story)
        texts = [head, str(t.get("script") or ""), str(t.get("caption") or ""), *(str(x) for x in (t.get("cards") or []))]
        nouns, whole = _accused_nouns(head), "\n".join(texts)
        sure, out = _sure(texts, nouns, whole), dict(story)

        def fix(v):
            new, left = _general(v, nouns, whole, sure)
            if left:      # the sentence goes when the text has enough others
                parts = _sentences(new)
                good = [x for _, x in parts if not _general(x, nouns, whole, sure)[1]]
                if len(good) >= 2 and len(good) < len(parts):
                    new = " ".join(good) if "\n" not in new else "\n".join(" ".join(x for _, x in _sentences(line) if x in good) if line.strip() else line for line in new.split("\n"))
            return new
        for k in ("headline_ta", "tamil_headline", "reel_script", "caption"):
            if isinstance(out.get(k), str):
                out[k] = fix(out[k])
        sp = out.get("slides_spec")
        as_text = isinstance(sp, str)
        sp = json.loads(sp if as_text else json.dumps(sp, ensure_ascii=False)) if sp else None
        if isinstance(sp, dict):
            for d in [sp, *(sp.get("slides") or [])]:
                for k, v in list(d.items()):
                    if isinstance(v, str) and k not in ("loc", "cat"):
                        d[k] = fix(v)
                    elif k == "lines" and isinstance(v, list):
                        new = [fix(x) if isinstance(x, str) else x for x in v]
                        good = [x for x in new if not isinstance(x, str) or not _general(x, nouns, whole, sure)[1]]
                        d[k] = good if len(good) >= 2 else new
            out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
        return out
    except Exception as e:
        print("the accused person's home was not checked:", str(e)[:100], flush=True)
        return story


# ---------------------------------------------------------------- accident news: no name of the driver or the conductor
ACCIDENT = re.compile(r"விபத்|மோதி|மோதல்|மோதிய|கவிழ்ந்|உரசி|தடம்\s*புர|பள்ளத்தில்\s*(?:பாய்ந்|கவிழ்)|சக்கரத்தில்|டயர்\s*வெடி|தீப்பிடி")
_GOOD = re.compile(_p.PRAISE.pattern + r"|நேர்மை|பாராட்ட|சமயோசித|உயிரைக்?\s*காப்பாற்றிய")
_WHEEL = r"(?:டிரைவர்|ஓட்டுநர்|ஓட்டுனர்|கண்டக்டர்|நடத்துநர்|நடத்துனர்|கிளீனர்)"
_ONE = rf"(?:[{_TA}A-Z]{{1,3}}\.?[ \t]+|[{_TA}]{{1,3}}\.[ \t]*)?[{_TA}]{{3,}}(?:[ \t]+[{_TA}]{{3,}})?"
_ENDS = (r"(?:ய|வ)?(?P<a>ை(?:[கசதப]்)?|ின்|ிடம்|ால்)", r"(?P<b>வ?ுக்கு(?:ம்)?|ும்)", "்", "")
_YEARS = r"(?:\s*,?\s*\(\s*(?:வயது\s*)?\d{2}(?:\s*வயது)?\s*\)|\s*,\s*\d{2}(?:\s*வயது)?(?=\s*,|\s+(?:மீது|என்ப|ஆகிய|மற்றும்)|\s*\.))?"
_WHEEL_NAME = re.compile(rf"(?P<w>{_WHEEL[:-1]}))(?P<j>(?:ான|ரான)?[ \t]+)(?P<n>{_ONE})(?P<y>{_YEARS})(?:,?\s+என்ப(?:வர|வன|வள)(?P<r>[{_TA}]+))?")


def _driver_cut(text):
    """[(a, b, what stands there instead, the name)] for 'பஸ் டிரைவர் முருகன் (45) என்பவரை' -> 'பஸ் டிரைவரை'"""
    out = []
    for m in _WHEEL_NAME.finditer(text):
        words = re.sub(rf"^(?:[{_TA}A-Z]{{1,3}}\.?\s+|[{_TA}]{{1,3}}\.\s*)", "", m.group("n")).split()
        known = [bool(_n._known(w)) for w in words]
        if not any(known) or re.match(r"\s*(?:சேர்ந்த|பகுதி)", text[m.end("n"):]) or words[-1].startswith("சேர்ந்த") or _n._NEVER.match(words[0]) or (not known[0] and _n._COMMON.match(words[0])):
            continue
        last = len(words) if known[-1] else 1
        if not known[0] and re.search(_STOP_NAME.pattern.replace("|ார்|", "|").replace("|ன்|", "|"), words[0]):
            continue      # 'டிரைவர் அவரை ராஜா ...'
        if last < len(words):      # the second word belongs to the sentence
            b = m.start("n") + m.group("n").index(words[0]) + len(words[0])
            years = re.match(_YEARS, text[b:])
            called = re.match(rf",?\s+என்ப(?:வர|வன|வள)([{_TA}]+)", text[b + years.end():])
            b += years.end() + (called.end() if called else 0)
            end = called.group(1) if called else None
        else:
            b, end = m.end(), m.group("r")
        if end is None:
            c = re.search(r"[வய]?(ை(?:[கசதப]்)?|ுக்கு(?:ம்)?|ிடம்|ின்|ால்|ும்)$", words[last - 1])
            end = c.group(1) if c and _n._known(words[last - 1][:c.start()] + "்") or c and _n._known(words[last - 1]) != words[last - 1] else "்"
        out.append((m.start("w"), b, m.group("w")[:-1] + end, " ".join(words[:last])))
    return out


def _dead(text, name):
    """this driver died in the accident: he is named as before"""
    st = re.escape(_n._stem(name.split()[-1]))
    return any(re.search(rf"{st}(?:(?!மோதி|மோதல்|கவிழ்|உரசி|மீது).)*(?:உயிரிழ|பலியா|பலி(?![{_TA}])|இறந்|சடலம|உடல்)", s) for _, s in _sentences(text))


def _names_of_drivers(head, text):
    if not ACCIDENT.search(head) or _GOOD.search(head) or re.search(rf"{_WHEEL}[{_TA}]*\s+(?:\S+\s+){{0,2}}?(?:பலி|உயிரிழ|இறந்)", head):
        return []
    return [n for n in dict.fromkeys(n for _, _, _, n in _driver_cut(text)) if not _dead(text, n)]


def driver(t):
    """known_issues check"""
    text = _n._text(t)
    who = _names_of_drivers(str(t.get("headline") or ""), text)
    return f"the driver or conductor is named in an accident news ({', '.join(who[:3])}) - say only 'தனியார் பஸ்', 'லாரி டிரைவர்', never the name" if who else ""


def repair_driver(story):
    """a copy of the story without the name of a driver or conductor, or the story itself"""
    try:
        import known_issues
        t = known_issues.texts(story)
        who = _names_of_drivers(str(t.get("headline") or ""), _n._text(t))
        if not who:
            return story
        stems = [re.escape(_n._stem(w)) for n in who for w in n.split()]

        def fix(v):
            for a, b, new, n in _driver_cut(v)[::-1]:
                if n in who:
                    v = v[:a] + new + v[b:]
            # the same person again, later in the text
            v = re.sub(rf"(?<![{_TA}.])(?:{'|'.join(stems)})(?:{'|'.join(_ENDS)})(?![{_TA}])(?:\s*\(\s*\d\d(?:\s*வயது)?\s*\))?(?:,?\s+என்ப(?:வர|வன|வள)(?P<r>[{_TA}]+))?",
                       lambda m: "டிரைவர" + (m.group("r") or next((e for e in map(m.group, ("a", "b")) if e), "்")), v)
            v = re.sub(r"(?:டிரைவர்\s+)+(?=டிரைவர)", "", v)
            v = re.sub(rf"({_WHEEL})\s*(?:\(\s*\d\d(?:\s*வயது)?\s*\))", r"\1", v)
            return re.sub(rf"({_WHEEL}),\s+(?=மீது|மேல்)", r"\1 ", v)
        return _each_text(story, fix)
    except Exception as e:
        print("the driver's name was not checked:", str(e)[:100], flush=True)
        return story


def _each_text(story, fix):
    """a copy of the story with every text the viewer sees or hears changed by `fix`"""
    out = dict(story)
    for k in ("headline_ta", "tamil_headline", "reel_script", "caption"):
        if isinstance(out.get(k), str):
            out[k] = fix(out[k])
    sp = out.get("slides_spec")
    as_text = isinstance(sp, str)
    sp = json.loads(sp if as_text else json.dumps(sp, ensure_ascii=False)) if sp else None
    if isinstance(sp, dict):
        for d in [sp, *(sp.get("slides") or [])]:
            for k, v in list(d.items()):
                if isinstance(v, str) and k not in ("loc", "cat"):
                    d[k] = fix(v)
                elif k == "lines" and isinstance(v, list):
                    d[k] = [fix(x) if isinstance(x, str) else x for x in v]
        out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
    return out
