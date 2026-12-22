"""owner 22 Dec: a power cut's hook names the well-known TOWN its areas belong to ('ராசிபுரம் பகுதியில் நாளை மின்தடை'), never only the district or a
substation nobody knows (research_free/cuttown.py + research_free/towns.json, used by cutshare.apply, reel/reel4.py town_hook and pcpages).
The cases below are real power-cut notices of the pages (the area lists as the stories carried them); the full area list stays in the story."""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("research_free", "poster", "reel"):
    sys.path.insert(0, str(ROOT / _d))

import cuttown as T  # noqa: E402
import cutshare as C  # noqa: E402

NOW = datetime.datetime(2026, 12, 22, 20, 0, tzinfo=C.IST)

# district key -> [(substations, areas, expected town names)] - real notices of 14 Nov - 22 Dec
REAL = {
    "namakkal": [
        ([],
         ["கபிலர்மலை", "சிறுகிணத்துபாளையம்", "அய்யம்பாளையம்", "பாண்டமங்கலம்", "வெங்கரை", "பிலிக்கல்பாளையம்", "இருக்கூர்", "மாணிக்கநத்தம்", "பஞ்சப்பாளையம்", "சேளூர்-செல்லப்பம்பாளையம்", "பெரியமருதூர்", "சின்னமருதூர்", "பாகம்பாளையம்", "பெரியசோளிபாளையம்"],
         ["பரமத்தி வேலூர்"]),      # RN-1308_namakkal_text.json
        ([],
         ["சமயசங்கிலி", "சீராம்பாளையம்", "செங்குட்டைபாளையம்", "குப்பாண்டபாளையம்", "குள்ளநாயக்கன்பாளையம்", "கலியனூர்", "கோட்டைமேடு", "எம்ஜிஆர் நகர்", "சில்லாங்காடு", "ஆவத்திபாளையம்", "பள்ளிபாளையம் அக்ரஹாரம்", "ஓட்டமெத்தை", "சத்தியமங்கலம் சாலை", "பவானி சாலை"],
         ["பள்ளிபாளையம்"]),      # RN-1139_namakkal_text.json
        ([],
         ["ராசிபுரம்", "முத்துக்காளிப்பட்டி", "மசக்காளிப்பட்டி", "புதுப்பாளையம்", "பட்டணம் முனியப்பம்பாளையம்", "வடுகம்", "கவுண்டம்பாளையம்", "முருங்கப்பட்டி", "போடிநாயக்கன்பட்டி", "மோளப்பாளையம்", "அரசப்பாளையம்", "வேலம்பாளையம்", "வெள்ளாளப்பட்டி", "கூனவேலம்பட்டிபுதூர்"],
         ["ராசிபுரம்"]),      # RN-1261_namakkal_text.json
        ([],
         ["நாமக்கல் நகரம்", "நல்லிபாளையம்", "அய்யம்பாளையம்", "உத்தமபாளையம்", "கொண்டிச்செட்டிப்பட்டி", "வகுரம்பட்டி", "வசந்தபுரம்", "வேப்பநத்தம்", "பெரியப்பட்டி", "கொசவம்பட்டி", "முதலைப்பட்டி", "போதுப்பட்டி", "என்ஜிஓ காலனி", "வீசாணம்"],
         ["நாமக்கல்"]),      # RN-1269_namakkal_text.json
    ],
    "salem": [
        ([],
         ["சேலம் மாநகரம்", "அஸ்தம்பட்டி", "சூரமங்கலம்", "அழகாபுரம்", "கொண்டலாம்பட்டி", "அம்மாபேட்டை", "ஆத்தூர்", "மேட்டூர்", "எடப்பாடி", "ஓமலூர்", "சங்ககிரி", "வாழப்பாடி", "ஏற்காடு", "தாரமங்கலம்"],
         ["சேலம் அஸ்தம்பட்டி"]),      # RN-608_salem_text.json
        ([],
         ["சத்திரப்பட்டி", "நரசிங்கபுரம்", "சாணிப்பட்டி", "சேர்வைக்காரன்பட்டி", "பூசாரிப்பட்டி", "கோவிலூர்", "வரதராஜபுரம்", "குண்டம்பாடி", "வடுகம்பாடி", "ஆர்.கொம்பை", "நெட்டோப்பட்டி"],
         ["நரசிங்கபுரம்"]),      # RN-300_salem_text.json
        ([],
         ["சங்ககிரி நகர்", "சங்ககிரி ரயில் நிலையம்", "தேவண்ணகவுண்டனூர்", "சுண்ணாம்புகுட்டை", "ஐவேலி", "ஒலக்கசின்னானூர்", "தங்காயூர்", "அக்கமாபேட்டை", "வடுகப்பட்டி", "இடையப்பட்டி", "வளையசெட்டிப்பாளையம்", "ஆவரங்கம்பாளையம்", "வைகுந்தம்", "இருகாலூர்"],
         ["சங்ககிரி"]),      # RN-830_salem_text.json
        ([],
         ["ஜலகண்டாபுரம்", "மலையம்பாளையம்", "சௌரியூர்", "செலவடை", "பன்னிக்கனூர்", "கட்டிநாயக்கன்பட்டி", "கட்டம்பட்டி", "அரூர்பட்டி", "புளியம்பட்டி", "பூசாரியூர்"],
         ["ஜலகண்டாபுரம்"]),      # RN-609_salem_text.json
    ],
    "erode": [
        (["கஸ்பாபேட்டை", "எழுமாத்தூர்", "கொடுமுடி"],
         ["கஸ்பாபேட்டை", "வீரப்பம்பாளையம்", "முள்ளாம்பரப்பு", "செட்டிபாளையம்", "பாரதிபாளையம்", "சிட்கோ", "ஆணைக்கல்பாளையம்", "சின்னியம்பாளையம்", "கொலாங்காட்டுவலசு", "பெரிய சடையம்பாளையம்", "எழுமாத்தூர்", "மண்கரடு", "செல்லாத்தாபாளையம்", "பாண்டிபாளையம்", "அவலூர்", "மொடக்குறிச்சி", "மணியம்பாளையம்", "வெப்பிலி", "பூந்துறை", "சேமூர்", "கொடுமுடி", "சாலைப்புதூர்", "குப்பம்பாளையம்", "பிலிக்கல்பாளையம்", "தளுவம்பாளையம்", "அரசம்பாளையம்", "நாகமநாயக்கன்பாளையம்"],
         ["கொடுமுடி", "மொடக்குறிச்சி"]),      # RN-499_erode_text.json
        ([],
         ["பவானிசாகர்", "கொத்தமங்கலம்", "வெள்ளியம்பாளையம்", "புதூர்", "கணபதி நகர்", "சாத்தரக்கோம்பை", "ராமபைனூர்", "புதுப்பீர்கடவு", "பண்ணாரி", "ராஜன் நகர்", "திம்பம்", "ஆசனூர்", "கேர்மாளம்", "ரெட்டடூர்", "பகுத்தம்பாளையம்", "புளியம்பட்டி", "ஆம்போதி", "ஆலத்தூர்", "காராப்பாடி", "கணுவக்கரை", "நல்லூர்", "செல்லம்பாளையம்", "ஆலம்பாளையம்", "ராமநாதபுரம்", "கள்ளிபாளையம்", "மாதம்பாளையம்", "பொன்னம்பாளையம்", "வெங்கநாயக்கன்பாளையம்"],
         ["புஞ்சை புளியம்பட்டி", "பவானிசாகர்"]),      # RN-87_erode_text.json
        (["சிப்காட்", "பெரியாண்டிபாளையம்", "ஈங்கூர்", "அறச்சலூர்", "கஸ்தூரிபா கிராமம்"],
         ["சிப்காட் வளாகம் தெற்கு பகுதி", "கம்புளியம்பட்டி", "சரளை", "வரப்பாளையம்", "புளியம்பாளையம்", "காசிபில்லாம்பாளையம்", "ஊத்துக்குளி சாலை", "மேலப்பாளையம்", "மு.புதூர்", "பனியம்பள்ளி", "தொட்டம்பட்டி", "வாய்பாடிபுதூர்", "முத்துராண்டிபாளையம்", "கிழக்குதோட்டம்"],
         ["அறச்சலூர்", "பெருந்துறை"]),      # RN-881_erode_text.json
        (["கஸ்தூரிபா கிராமம்", "அறச்சலூர்"],
         ["தொட்டி கிணத்துப்புதூர்", "தம்பிரான்வலசு", "நல்லுத்தூப்பாளையம்", "எடக்காட்டுவலசு", "காந்தி நகர்", "வாழைத்தோட்டவலசு", "கொல்லன்வலசு", "குமாரபாளையம்", "சகாயபுரம்", "காசிபாளையம்", "கந்தசாமிபாளையம்", "தண்டாம்பாளையம்", "சத்திரகாட்டுவலசு", "பெரிச்சிபாளையம்"],
         ["அறச்சலூர்"]),      # RN-39_erode_text.json
    ],
    "karur": [
        ([],
         ["நொய்யல்", "குப்பம்", "அத்திப்பாளையம்", "மரவாபாளையம்", "புங்கோடை", "உப்புப்பாளையம்", "குளத்துப்பாளையம்", "காளிபாளையம்", "நத்தமேடு", "புதூர்", "வலையாபாளையம்", "இந்திரா நகர் காலனி", "வடக்கு நொய்யல்"],
         ["புகழூர்"]),      # RN-662_karur_text.json
        (["நாச்சலூர்", "பணிக்கம்பட்டி", "மாயனூர்"],
         ["நாச்சலூர்", "நல்லூர்", "அர்த்தம்பட்டி", "இனுங்கூர்", "கலிங்கப்பட்டி", "புதுப்பட்டி", "கீழப்பட்டி", "பணிக்கம்பட்டி", "வலையபட்டி", "எரமநாயக்கன்பட்டி", "மேட்டுப்பட்டி", "மருதூர்", "நடுப்பட்டி", "குப்புரெட்டிப்பட்டி", "வேலங்காட்டுப்பட்டி", "செம்மேட்டுப்பட்டி", "மாயனூர்", "மகாதானபுரம்", "கிருஷ்ணராயபுரம்", "பிச்சம்பட்டி", "கோவக்குளம்", "திருக்காம்புலியூர்", "மலைப்பட்டி", "செங்கல்", "பழையஜெயங்கொண்டம்"],
         ["கிருஷ்ணராயபுரம்", "குளித்தலை"]),      # RN-196_karur_text.json
        ([],
         ["தாந்தோணிமலை", "சுங்ககேட்", "மணவாடி", "காந்திகிராமம்", "கத்தாலப்பட்டி", "கன்னிமார்பாளையம்", "பசுபதிபாளையம்", "ஆமூர்", "மின்நகர்", "ஆச்சிமங்கலம்", "ராயனூர்", "கொறவபட்டி", "பாகநத்தம்", "பத்தம்பட்டி"],
         ["கரூர் தாந்தோணிமலை"]),      # RN-73_karur_text.json
        ([],
         ["காமராஜபுரம்", "கே.வி.பி.நகர்", "செங்குந்தபுரம்", "பெரியார் நகர்", "ஜவஹர் பஜார்", "திருமாநிலையூர்", "அக்ரஹாரம்", "காந்தி நகர்", "ரத்தினம் சாலை", "கோவை ரோடு", "வடிவேல் நகர்", "ராமானுஜம் நகர்", "திருக்காம்புலியூர்", "ஆண்டன்கோயில்"],
         ["கரூர் ஜவஹர் பஜார்"]),      # RN-704_karur_text.json
    ],
    "tirupur": [
        ([],
         ["முத்தூர்", "வள்ளியரச்சல்", "ஊடையம்", "பாப்பினி", "சின்னமுத்தூர்", "மணிவாசகபுரம்", "வேலம்பாளையம்", "தண்ணீர்பந்தல்", "மேட்டுக்கடை", "மலையத்தாபாளையம்", "வேலாயுதம்பாளையம்", "செங்கோடம்பாளையம்", "கணேசபுரம்", "ஆலாம்பாளையம்"],
         ["முத்தூர்"]),      # RN-170_tirupur_text.json
        (["முதலிபாளையம்", "நல்லூர்", "பலவஞ்சிபாளையம்"],
         ["சிட்கோ", "பொன்னாபுரம்", "முதலிபாளையம்", "மண்ணரை", "புதுப்பாளையம்", "பாரப்பாளையம்", "வி.ஜி. பாளையம்", "கோல்டன் நகர்", "கூலிபாளையம்", "காசிபாளையம்", "தாட்கோ", "கெங்கநாயக்கன்பாளையம்", "சர்க்கார் பெரியபாளையம்", "சென்னிமலைப்பாளையம்"],
         ["திருப்பூர் நல்லூர்"]),      # RN-947_tirupur_text.json
        (["ஆலாமரத்தூர்"],
         ["சோமவாரப்பட்டி", "ருத்தரப்பநகர்", "லிங்கமநாயக்கனூர்", "கொங்கல்நகம்", "கொங்கல்நகரம்புதூர்", "எஸ்.அம்மாபட்டி", "நஞ்சேகவுண்டன்புதூர்", "மூலனூர்", "விருகல்பட்டிபுதூர்", "பழையூர்", "அனிக்கடவு", "ராமச்சந்திராபுரம்", "மரிக்கந்தை", "செங்கோடகவுண்டன்புதூர்"],
         ["மூலனூர்"]),      # RN-945_tirupur_text.json
        (["காடையூ", "பழையகோட்டை"],
         ["காடையூ", "கவுண்டம்பாளையம்", "இல்லியம்புதூர்", "பசுவமூப்பன் வலசு", "சடையபாளையம்", "சம்பந்தம்பாளையம்", "மேட்டுப்பாறை", "பொன்னாங்காளிவலசு", "பழையகோட்டை", "நத்தக்காடையூர்", "மருதுறை", "முள்ளிப்புரம்", "குட்டப்பாளையம்", "கொல்லன்வலசு"],
         ["காங்கேயம்"]),      # RN-922_tirupur_text.json
    ],
    "coimbatore": [
        ([],
         ["நீலாம்பூர்", "முதலிபாளையம்", "செரயாம்பாளையம்", "வெள்ளானைப்பட்டி", "பவுண்டரி அசோசியேஷன்"],
         ["கோவை மாநகரம்"]),      # RN-282_coimbatore_text.json
        (["வெள்ளக்கோவில்", "ராசாத்தாவலசு", "தாசவநாயக்கன்பட்டி", "மேட்டுப்பாளையம்"],
         ["வெள்ளக்கோவில்", "நடேசன் நகர்", "ராஜீவ் நகர்", "கொங்கு நகர்", "டி.ஆர். நகர்", "கரூர் சாலை", "கோவை சாலை", "குருக்கத்தி", "சேனாபதிபாளையம்", "ஆத்திபாளையம்", "பாப்பம்பாளையம்", "குமாரவலசு", "எல்.கே.சி. நகர்", "கே.பி.சி. நகர்"],
         ["மேட்டுப்பாளையம்"]),      # RN-410_coimbatore_text.json
        ([],
         ["மதுக்கரை துணை மின் நிலையம் – அறிவொளிநகர்", "சீராபாளையம்", "மதுக்கரை", "பாலத்துறை", "ஏ.ஜி.பதி"],
         ["மதுக்கரை"]),      # RN-792_coimbatore_text.json
        (["சோமனூர்", "கருமத்தம்பட்டி", "காளிபாளையம்"],
         ["சோமனூர்", "கிருஷ்ணாபுரம்", "சாமளாபுரம்", "ராமாட்சியம் பாளையம்", "தொட்டிபாளையம்", "செந்தில் நகர்", "பரமசிவன் பாளையம்", "கணியூர் ஒரு பகுதி", "ராயர்பாளையம்", "கருமத்தம்பட்டி நால்ரோடு", "தண்ணீர் பந்தல்", "காளிபாளையம் ஒரு பகுதி", "அய்யம்பாளையம் ஒரு பகுதி"],
         ["கருமத்தம்பட்டி"]),      # RN-313_coimbatore_text.json
        ([],
         ["சரவணம்பட்டி", "அம்மன் கோயில்", "சின்னவேடம்பட்டி", "கிருஷ்ணாபுரம்", "சிவானந்தபுரம்", "வெள்ளகிணறு", "உருமாண்டம்பாளையம்", "கவுண்டர்மில்", "சுப்பிரமணியம்பாளையம்", "கே.என்.ஜி.புதுர்", "மணியகாரம்பாளையம் (பகுதி)", "லட்சுமி நகர்", "நாச்சிமுத்து நகர்", "ஜெயபிரகாஷ் நகர்"],
         ["கோவை சரவணம்பட்டி"]),      # RN-911_coimbatore_text.json
        ([],
         ["அய்யர்பாடி", "ரொட்டிக்கடை", "அட்டகட்டி", "வாட்டர்பால்ஸ்", "குரங்குமுடி", "தாய்முடி", "ஷேக்கல்முடி", "சின்னக்கல்லாறு", "பெரியகல்லாறு", "ஹைஃபாரஸ்ட்", "சோலையாறு நகர்", "முடீஸ்", "உருளிக்கல்", "வால்பாறை"],
         ["வால்பாறை"]),      # RN-383_coimbatore_text.json
        (["சுல்தான்பேட்டை"],
         ["சுல்தான்பேட்டை", "காமநாயக்கன்பாளையம்", "வதம்பசேரி", "நல்லூர்பாளையம்", "பச்சார்பாளையம்", "செஞ்சேரிபிரிவு", "பூராண்டாம்பாளையம்", "தாசநாயக்கன்பாளையம்", "வாரப்பட்டி", "குளத்துபாளையம்", "கந்தம்பளையம்", "நல்லிகவுண்டன்பாளையம்"],
         ["சுல்தான்பேட்டை"]),      # RN-1208_coimbatore_text.json
    ],
    "trichy": [
        ([],
         ["கிருஷ்ணாபுரம்", "நரசிங்கபுரம்", "கோவிந்தபுரம்", "து. ரெங்கநாதபுரம்", "மருவத்தூர்", "செல்லிப்பாளையம்", "செங்காட்டுப்பட்டி", "வேங்கடத்தானூர்", "பெருமாள்பாளையம்", "பச்சமலை", "கொப்பம்பட்டி", "உப்பிலியபுரம்", "வைரிச்செட்டிப்பாளையம்", "பி. மேட்டூர்"],
         ["உப்பிலியபுரம்"]),      # RN-288_trichy_text.json
        ([],
         ["துவரங்குறிச்சி", "அழகாபுரி", "அக்கியம்பட்டி", "நாட்டார்பட்டி", "அதிகாரம்", "சடவேலாம்பட்டி", "உசிலம்பட்டி", "ஆலம்பட்டி", "இக்கரைக்கோசிக்குறிச்சி", "செவந்தாம்பட்டி", "தெத்தூர்", "செவல்பட்டி", "பிடாரப்பட்டி", "வெங்கட்நாயக்கன்பட்டி"],
         ["துவரங்குறிச்சி"]),      # RN-355_trichy_text.json
        (["அதவத்தூர்", "துவாக்குடி", "புதுநத்தம்"],
         ["இனியனூர்", "அல்லிதுரை", "சரவணபுரம்", "சாந்தபுரம்", "சுபதம் அவென்யூ", "நாச்சி குறிச்சி", "வாசன் நகரம் வன்னியம்மன் கோவில்", "அல்லிதுரை சிவன் கோவில்", "மல்லிகை மலர் தெரு", "வீரங்கிநல்லூர்", "மல்லியம்பத்து", "ஐஸ்வர்யா ஜோதி", "இண்டஸ்ட்ரியல் கம்பெனி", "சிட்கோ சிந்து டெவலப் எஸ்டேட்"],
         ["துவாக்குடி"]),      # RN-351_trichy_text.json
        (["திருவெறும்பூர்", "எல். அபிஷேகபுரம்"],
         ["போலீஸ் காலனி", "பெரிய சூரியூர்", "அண்ணா நகர்", "கும்பக்குடி", "அரசு காலனி", "வெங்கூர்", "செல்வபுரம்", "குண்டூர்", "ஐயம்பட்டி", "ஆர்எஸ்கே நகர்", "சோலமாதேவி", "காந்தளூர்", "சூரியூர்", "பாரதி புரம்"],
         ["திருவெறும்பூர்"]),      # RN-185_trichy_text.json
    ],
    "madurai": [
        ([],
         ["பழங்காநத்தம் அக்ரகாரம்", "பசும்பொன்நகர்", "பத்திர ஆபிஸ்", "பஸ் ஸ்டாண்ட்", "நகர்   6 தெரு", "நேரு நகர்", "மாடக்குளம் மெயின் ரோடு", "கந்தன் சேர்வை நகர்", "தேவி நகர்", "கிருஷ்ணா நகர்", "நமச்சிவாய நகர்", "ஐஸ்வர்யா நகர்", "சொரூப் நகர்", "பெரியார் நகர்", "மல்லிகை கார்டன்", "அய்யனார் கோவில்", "அருண் நகர்", "அவர்லேடி பள்ளி", "காயத்ரி தெரு", "பிரீத்தம் தெரு", "உதயா டவர்", "துரைசாமி நகர்", "கோவலன் நகர்", "ஒய்.எம்.சி.ஏ. நகர்", "இ.பி.காலனி", "அழகப்பன் நகர்", "திருவள்ளுவர் நகர்", "டி.பி.கே.ரோடு", "யோகியார் நகர்", "விஸ்வநாதபுரம்", "தார்க்காடு", "மகாத்மா காந்தி நகர்", "கலைநகர்", "முல்லை நகர்", "எஸ்.ஆலங்குளம்", "கோசாகுளம்", "எஸ்.வி.பி.நகர்", "சிவக்காடு", "கிருஷ்ணாபுரம் காலனி", "ஆனையூர்", "பனங்காடி", "மீனாட்சிபுரம்", "மீனாம்பாள்புரம்"],
         ["மதுரை ஆனையூர்"]),      # madurai.json
        ([],
         ["மறவர்பட்டி", "சத்திரவெள்ளாளப்பட்டி", "வலையப்பட்டி", "ராமகவுண்டன்பட்டி", "தெத்தூர்", "டி.மேட்டுப் பட்டி", "கரடிக்கல்", "சின்னபாலமேடு", "சுக்காம்பட்டி", "கோணம்பட்டி", "சாத்தையாறு அணை", "எர்ரம்பட்டி", "தேவசேரி", "மாணிக்கம்பட்டி", "வெள்ளையம்பட்டி", "சரந்தாங்கி", "கோடாங்கிப்பட்டி", "பொந்துகம்பட்டி", "சேந்தமங்கலம்", "உசிலம்பட்டி", "முடுவார்பட்டி", "குறவன்குளம்", "ஆதனூர்", "மேட்டுப்பட்டி", "அச்சம்பட்டி", "மாலைப்பட்டி", "பாலமேடு"],
         ["உசிலம்பட்டி"]),      # madurai.json
    ],
    "kallakurichi": [
        (["பெத்தாசமுத்திரம்"],
         ["நைனார்பாளையம்", "வி.அலம்பலம்", "வி.கிருஷ்ணாபுரம்", "பாத்திமாபாளையம்", "கீழ்குப்பம்", "அனுமனந்தல்", "செம்பாக்குறிச்சி", "கருந்தலாக்குறிச்சி", "வி.மாமாந்தூர்", "பெத்தாசமுத்திரம்", "தோட்டப்பாடி", "பூண்டி", "தத்தாதிரிபுரம்", "குரால்"],
         ["கள்ளக்குறிச்சி"]),      # kallakurichi.json
    ],
}
# the districts with too little real history in the repos (a notice each at most): one case written from the district's own towns
SYNTH = {
    "ranipet": [([], ["சிப்காட்", "ராணிப்பேட்டை நகர்", "எடப்பாளையம்", "காவனூர்"], ["ராணிப்பேட்டை"]),
                ([], ["அரக்கோணம் நகர்", "தக்கோலம்", "ஓச்சேரி", "நெமிலி", "பனப்பாக்கம்", "கீழ்வீராணம்"], ["அரக்கோணம்", "தக்கோலம்"])],
    "kallakurichi": [(["உளுந்தூர்பேட்டை"], ["உளுந்தூர்பேட்டை நகர்", "எலவனாசூர்கோட்டை", "திருநாவலூர்"], ["உளுந்தூர்பேட்டை"]),
                     ([], ["சங்கராபுரம் நகர்", "வடபொன்பரப்பி", "பூட்டை"], ["சங்கராபுரம்"])],
    "madurai": [(["மேலூர்"], ["மேலூர் நகர்", "கொட்டாம்பட்டி", "அரிட்டாபட்டி", "நாவினிப்பட்டி"], ["மேலூர்"])],
}
KEYS = ["namakkal", "salem", "erode", "karur", "tirupur", "coimbatore", "trichy", "madurai", "ranipet", "kallakurichi"]
DISTRICT = {"namakkal": "நாமக்கல்", "salem": "சேலம்", "erode": "ஈரோடு", "karur": "கரூர்", "tirupur": "திருப்பூர்", "coimbatore": "கோவை",
            "trichy": "திருச்சி", "madurai": "மதுரை", "ranipet": "ராணிப்பேட்டை", "kallakurichi": "கள்ளக்குறிச்சி"}


def _cases():
    for key, rows in list(REAL.items()) + list(SYNTH.items()):
        for subs, areas, expect in rows:
            yield key, subs, areas, expect


def test_gazetteer_has_every_district_with_names_and_villages():
    d = T.data()["districts"]
    assert set(d) == set(KEYS)
    for key in KEYS:
        towns = d[key]["towns"]
        assert len(towns) >= 9, key
        assert all(t.get("ta") and t.get("en") and t.get("type") for t in towns), key
        assert len({T.norm(t["ta"]) for t in towns}) == len(towns), f"{key}: a town twice"
        assert any(t.get("near") for t in towns), key
        assert d[key]["ta"] == DISTRICT[key]


def test_real_notices_resolve_to_the_known_town():
    n = 0
    for key, subs, areas, expect in _cases():
        r = T.resolve(key, areas, subs)
        assert r["kind"] == "town" and r["names"] == expect, (key, r["names"], expect, r["why"])
        n += 1
    assert n >= 30
    for key in KEYS:      # at least 3 cases per district where data exists (the three small pages: what the notices gave)
        have = len([1 for k, *_ in _cases() if k == key])
        assert have >= (3 if key not in ("madurai", "ranipet", "kallakurichi") else 2), (key, have)


def test_spellings_and_the_town_named_in_a_longer_name():
    assert T.resolve("namakkal", ["இராசிபுரம்", "வடுகம்", "முருங்கப்பட்டி"])["names"] == ["ராசிபுரம்"]
    assert T.resolve("namakkal", ["பள்ளிப்பாளையம்", "ஆவத்திபாளையம்", "சமயசங்கிலி"])["names"] == ["பள்ளிபாளையம்"]
    assert T.resolve("namakkal", ["பரமத்திவேலூர்", "பொத்தனூர்", "கபிலர்மலை"])["names"] == ["பரமத்தி வேலூர்"]
    assert T.resolve("namakkal", ["நாமக்கல் நகரம்", "நல்லிபாளையம்"])["names"] == ["நாமக்கல்"]
    assert T.resolve("salem", ["சங்ககிரி நகர்", "சங்ககிரி ரயில் நிலையம்", "ஐவேலி"])["names"] == ["சங்ககிரி"]
    # 'சத்தியமங்கலம் சாலை' is a road to another town, never the town itself
    assert T.resolve("namakkal", ["சத்தியமங்கலம் சாலை", "பவானி சாலை"])["kind"] != "town"


def test_district_name_is_found_by_any_spelling_and_the_key_stays():
    assert T.district_key("கோயம்புத்தூர்") == "coimbatore" and T.district_key("கோவை") == "coimbatore"
    assert T.district_key("திருச்சிராப்பள்ளி") == "trichy" and T.district_key("Tiruppur") == "tirupur" and T.district_key("மதுரை") == "madurai"
    assert T.district_key("சென்னை") == ""


def test_a_town_beats_the_substation_village_and_two_towns_are_named_when_both_own_areas():
    r = T.resolve("namakkal", ["ராசிபுரம்", "வடுகம்", "முருங்கப்பட்டி", "வெண்ணந்தூர்", "ஓ.சௌதாபுரம்", "மின்னக்கல்"], ["மின்னக்கல்"])
    assert r["names"][0] in ("ராசிபுரம்", "வெண்ணந்தூர்") and len(r["names"]) == 2
    assert T.leads(r)["hook"] == f"{r['names'][0]}, {r['names'][1]} பகுதிகளில்"
    assert T.resolve("trichy", ["மாயனூர்", "இனுங்கூர்", "காட்டுப்பட்டி"], ["மாயனூர்"])["kind"] in ("town", "district")


def test_city_names_its_neighbourhood_never_only_the_district():
    r = T.resolve("coimbatore", ["சரவணம்பட்டி", "சின்னவேடம்பட்டி", "கணபதி"])
    assert r["names"] == ["கோவை சரவணம்பட்டி"] and T.leads(r, 3)["hook"] == "கோவை சரவணம்பட்டி பகுதியில்"
    r = T.resolve("salem", ["சேலம் மாநகரம்"])
    assert r["names"] == ["சேலம் மாநகரம்"] and T.leads(r)["hook"] == "சேலம் மாநகரப் பகுதிகளில்"
    assert T.leads(r, 12)["voice"] == "சேலம் மாநகரம் உட்பட 12 பகுதிகளில்"


def test_fallback_is_the_district_plus_the_biggest_area_never_the_bare_district_or_a_substation():
    r = T.resolve("namakkal", ["கோடங்கிபாளையம்", "சுள்ளிப்பாளையம்", "சத்திபாளையம்"], ["கோடங்கிபாளையம் துணை"], district_ta="நாமக்கல்")
    assert r["kind"] == "district" and r["names"][0].startswith("நாமக்கல் ") and r["names"][0] != "நாமக்கல்"
    # the page's own ranking decides the biggest area; a known town of the page's lists is named alone
    r = T.resolve("namakkal", ["அ", "சிறுகனூர்", "கோடங்கிபாளையம்"], pick=lambda a: [x for x in a if x != "அ"], known=lambda a: a == "சிறுகனூர்")
    assert r["names"] in (["சிறுகனூர்"], ["நாமக்கல் சிறுகனூர்"])
    # junk lines (a time, a reason) are never an area
    r = T.resolve("karur", ["காலை 10 மணி முதல் பிற்பகல் 3 மணி வரை", "குடிநீர்", "மாதாந்திர பராமரிப்புப் பணி"])
    assert r["why"] == "district only"
    assert T.resolve("unknown-district", ["சேலம் நகர்"], district_ta="X")["kind"] == "district"


def test_leads_voice_and_hook_forms():
    r = T.resolve("namakkal", ["ராசிபுரம்", "வடுகம்", "முருங்கப்பட்டி"])
    assert T.leads(r, 49) == {"hook": "ராசிபுரம் பகுதியில்", "voice": "ராசிபுரம் உட்பட 49 பகுதிகளில்"}
    r = T.resolve("namakkal", ["கபிலர்மலை", "பாண்டமங்கலம்", "வெங்கரை"])      # the areas only belong to the town
    assert T.leads(r, 24) == {"hook": "பரமத்தி வேலூர் பகுதியில்", "voice": "பரமத்தி வேலூர் அருகே 24 பகுதிகளில்"}
    assert T.leads(r, 2)["voice"] == "பரமத்தி வேலூர் பகுதியில்"


def test_retitle_every_headline_form_keeps_the_day_the_date_and_the_tail():
    lead = "ராசிபுரம் பகுதியில்"
    forms = {
        "நாமக்கல் மாவட்டத்தில் நாளை (டிசம்பர் 19) மின்தடை": "ராசிபுரம் பகுதியில் நாளை (டிசம்பர் 19) மின்தடை",
        "நாமக்கல் மாவட்டத்தில் நாளை (டிசம்பர் 19) மின்தடை: காலை 10 மணி முதல் பிற்பகல் 3 மணி வரை":
            "ராசிபுரம் பகுதியில் நாளை (டிசம்பர் 19) மின்தடை: காலை 10 மணி முதல் பிற்பகல் 3 மணி வரை",
        "நாமக்கல் நாளை (டிசம்பர் 22) மின்தடை: காலை 9 மணி": "ராசிபுரம் பகுதியில் நாளை (டிசம்பர் 22) மின்தடை: காலை 9 மணி",
        "சமயசங்கிலியில் இன்று மின்தடை": "ராசிபுரம் பகுதியில் இன்று மின்தடை",
        "நாளை சோழசிராமணியில் மின்தடை: காலை 10 முதல்": "ராசிபுரம் பகுதியில் நாளை மின்தடை: காலை 10 முதல்",
        "நாமக்கல் மாவட்டத்தில் (டிசம்பர் 17) நாளை மறுநாள் மின்தடை": "ராசிபுரம் பகுதியில் (டிசம்பர் 17) நாளை மறுநாள் மின்தடை",
        "நாமக்கல் மாவட்டத்தில் இன்று 3 மணி வரை மின்தடை நீடிக்கும்": "ராசிபுரம் பகுதியில் இன்று 3 மணி வரை மின்தடை நீடிக்கும்",
    }
    for old, new in forms.items():
        assert T.retitle(old, lead) == new, (old, T.retitle(old, lead))
    assert T.retitle("நாமக்கல்லில் முட்டை விலை உயர்வு", lead) == ""      # a news that is no power cut is never touched
    # the hook bar: the date gets short, then goes, until the line fits
    two = "பள்ளிபாளையம், குமாரபாளையம் பகுதிகளில்"
    assert T.retitle("நாமக்கல் மாவட்டத்தில் நாளை (டிசம்பர் 19) மின்தடை", lead, limit=30) == "ராசிபுரம் பகுதியில் நாளை மின்தடை"
    assert T.retitle("நாமக்கல் மாவட்டத்தில் நாளை (டிசம்பர் 19) மின்தடை", lead, limit=46) == "ராசிபுரம் பகுதியில் நாளை (டிச.19) மின்தடை" or \
        T.retitle("நாமக்கல் மாவட்டத்தில் நாளை (டிசம்பர் 19) மின்தடை", lead, limit=46) == "ராசிபுரம் பகுதியில் நாளை (டிசம்பர் 19) மின்தடை"
    assert len(T.retitle("நாமக்கல் மாவட்டத்தில் நாளை (டிசம்பர் 19) மின்தடை", two, limit=46)) <= 64


def test_reword_voice_changes_only_the_opening():
    s = "நாமக்கல் மாவட்டத்தில் 49 பகுதிகளில் நாளை, டிசம்பர் 22, காலை 9 முதல் மாலை 5 மணி வரை மின்தடை. பராமரிப்பு பணி காரணமாக இந்த மின்தடை. a, b, c."
    out = T.reword_voice(s, ["நாமக்கல்"], "ராசிபுரம் உட்பட 49 பகுதிகளில்")
    assert out.startswith("ராசிபுரம் உட்பட 49 பகுதிகளில் நாளை, டிசம்பர் 22, காலை 9 முதல் மாலை 5 மணி வரை மின்தடை.") and out.endswith("a, b, c.")
    for old in ("கோவை மைலம்பட்டி உட்பட 29 பகுதிகளில் நாளை காலை 10 மணி மின்தடை. x.", "கோவை மாநகரம் உட்பட 12 பகுதிகளில் நாளை மின்தடை. x.",
                "கோவை கணபதி பகுதியில் நாளை மின்தடை. x.", "கோவை மாவட்டத்தில் நாளை மின்தடை. x."):
        new = T.reword_voice(old, ["கோவை", "கோயம்புத்தூர்"], "பொள்ளாச்சி அருகே 12 பகுதிகளில்")
        assert new.startswith("பொள்ளாச்சி அருகே 12 பகுதிகளில் ") and new.endswith(" x."), new
    town_led = "ராசிபுரம் உட்பட 49 பகுதிகளில் நாளை மின்தடை. x."
    assert T.reword_voice(town_led, ["நாமக்கல்"], "வெண்ணந்தூர் பகுதியில்") == town_led      # already town-led: untouched


def test_district_lead_only_for_a_hook_that_starts_with_the_bare_district():
    assert T.district_lead("கோவை மாவட்டத்தில் நாளை (டிசம்பர் 16) மின்தடை") == "coimbatore"
    assert T.district_lead("கோவையில் நாளை மின்தடை") == "coimbatore"
    assert T.district_lead("மதுரை நாளை (டிசம்பர் 22) மின்தடை") == "madurai"
    assert T.district_lead("ராசிபுரம் பகுதியில் நாளை மின்தடை") == ""
    assert T.district_lead("கோவை சரவணம்பட்டி பகுதியில் நாளை மின்தடை") == ""


# ---- the whole story through cutshare.apply (the page's own district), the way the writer / file_story / cut_template call it
def _story(district, areas, subs=()):
    lines = [f"🏘️ {s} துணை மின் நிலையம்: {', '.join(areas)}." for s in subs] or [f"📍 பகுதிகள்: {', '.join(areas)}"]
    head = f"{district} மாவட்டத்தில் நாளை (டிசம்பர் 23) மின்தடை"
    return {"tamil_headline": head, "english_headline": "Power cut", "category": "மின் தடை",
            "reel_script": f"{district} மாவட்டத்தில் நாளை மின்தடை. பராமரிப்பு பணி காரணமாக இந்த மின்தடை. {', '.join(areas)}. மேலும் செய்திகளுக்கு எங்கள் பக்கத்தை பின்தொடருங்கள்.",
            "caption": "\n".join([f"⚡ {head}", "", "🗓️ நாள்: 23 டிசம்பர் 2026", "⏰ நேரம்: காலை 9 மணி முதல் மாலை 5 மணி வரை"] + lines + ["", "உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏", "", "#News"]),
            "slides_spec": {"v": 3, "cat": "மின் தடை", "loc": (areas or ["x"])[0], "hl1": head, "hl2": "காலை 9 – மாலை 5", "slides": []}}


def _my_key():
    return T.district_key(C._district())


def test_apply_puts_the_town_in_headline_voice_caption_and_cover():
    key = _my_key()
    assert key in KEYS
    district = C._district()
    n = 0
    for subs, areas, expect in REAL.get(key, []) + SYNTH.get(key, []):
        d = _story(district, areas, subs)
        done = C.apply(d, now=NOW)
        assert done, (key, expect)
        head = d["tamil_headline"]
        place = head.split(" நாளை")[0].split(" (")[0]
        assert all(e.replace(" மாநகரம்", "") in place for e in expect), (place, expect)      # every expected town is named (the order follows the page's own counts)
        town = re.split(r",| பகுதி| மாநகரப்", place)[0].strip()      # the town the hook names first
        assert head.startswith(town) and " மின்தடை" in head and head.split(":")[0] != f"{district} மாவட்டத்தில் நாளை (டிசம்பர் 23) மின்தடை", head
        first = re.split(r"(?<=[.!?])\s+", d["reel_script"])[0]
        assert first.startswith(town) and "மாவட்டத்தில்" not in first, first      # the spoken first sentence leads with the town
        assert d["caption"].split("\n")[0] == f"⚡ {head}"
        sp = d["slides_spec"] if isinstance(d["slides_spec"], dict) else json.loads(d["slides_spec"])
        assert sp["hl1"].startswith(town) and len(sp["hl1"]) <= 64 and sp["hl1"] != district and not sp["hl1"].startswith(f"{district} மாவட்டத்தில்"), sp["hl1"]
        for a in areas:      # the body keeps EVERY area: the caption list and the voice
            a = a.replace(" ஒரு பகுதி", "")      # the writer already drops this filler from the lists
            assert a in d["caption"] and (T.norm(a) in T.norm(d["reel_script"])), a
        C.apply(d, now=NOW)      # runs again safely on its own result: the town stays first, the day and the time stay
        assert d["tamil_headline"].startswith(town) and head.split(":")[0].split(" மின்தடை")[0] == d["tamil_headline"].split(":")[0].split(" மின்தடை")[0]
        assert d["caption"].split("\n")[0] == f"⚡ {d['tamil_headline']}"
        n += 1
    assert n >= 2


def test_apply_with_no_known_place_keeps_the_district_headline():
    d = _story(C._district(), [])
    d["caption"] = d["caption"].replace("📍 பகுதிகள்: ", "📍 பகுதிகள்: ")
    before = d["tamil_headline"]
    C.apply(d, now=NOW)
    assert d["tamil_headline"].startswith(C._district())      # nothing better is known: the district stays (the old behaviour)
    assert before


def test_apply_a_village_only_story_names_district_plus_the_biggest_area():
    district = C._district()
    d = _story(district, ["மஞ்சக்கல்பட்டி", "வேலம்மாவலசு", "அய்யங்காட்டூர்"])
    C.apply(d, now=NOW)
    first = re.split(r"(?<=[.!?])\s+", d["reel_script"])[0]
    h1 = d["tamil_headline"].split(":")[0]
    assert h1 != f"{district} மாவட்டத்தில் நாளை (டிசம்பர் 23) மின்தடை" and "பகுதியில்" in h1, h1
    assert any(a in h1 for a in ("மஞ்சக்கல்பட்டி", "வேலம்மாவலசு", "அய்யங்காட்டூர்")) and any(a in first for a in ("மஞ்சக்கல்பட்டி", "வேலம்மாவலசு", "அய்யங்காட்டூர்"))


def test_reel_hook_of_a_story_written_before_the_town_rule_gets_the_town(monkeypatch):
    """reel/reel4.py town_hook: a queued power cut whose hook still opens with the bare district opens with the town (hook line 1 + the
    first spoken sentence); the count of areas under it stays (cut_hook)"""
    try:
        import reel4
    except Exception as e:      # the renderer needs its own packages
        import unittest
        raise unittest.SkipTest(f"reel4 not importable here: {e}")
    monkeypatch.setattr(reel4, "is_cut_news", lambda spec: True)
    key, district = _my_key(), C._district()
    for subs, areas, expect in (REAL.get(key) or []) + SYNTH.get(key, []):      # the renderer sees the spoken areas only (no substation names)
        areas = areas[:14]
        r = T.resolve(key, areas, [])
        if r.get("names") and r.get("kind") == "town":
            break
    subs = []
    n = len(areas)
    sents = [{"say": f"{district} மாவட்டத்தில் {n} பகுதிகளில் நாளை காலை 9 முதல் மாலை 5 மணி வரை மின்தடை.", "caption": ""},
             {"say": "பராமரிப்பு பணி காரணமாக இந்த மின்தடை."}, {"say": ", ".join(areas) + "."}]
    spec = {"hook": [f"{district} மாவட்டத்தில் நாளை (டிசம்பர் 23) மின்தடை", "காலை 9 – மாலை 5"]}
    got = reel4.cut_hook(spec, sents)
    town = T.resolve(key, areas, subs)["names"][0]
    assert got[0].startswith(town.split(" ")[0]) and "மாவட்டத்தில்" not in got[0] and got[0] != district, got
    assert got[1] == f"காலை 9 – மாலை 5 • {n} பகுதிகள்"
    assert sents[0]["say"].startswith(town) and f"{n} பகுதிகளில் நாளை" in sents[0]["say"] and sents[0]["caption"] == sents[0]["say"]
    again = reel4.cut_hook({"hook": list(got)}, sents)      # a hook that already names the town is left as it is
    assert again[0] == got[0]
    # a news that is no power cut, and a hook that is already town-led, are never touched
    monkeypatch.setattr(reel4, "is_cut_news", lambda spec: False)
    assert reel4.cut_hook({"hook": ["x மாவட்டத்தில் நாளை மின்தடை", "y"]}, sents)[0] == "x மாவட்டத்தில் நாளை மின்தடை"


def test_power_cut_only_pages_lead_with_the_town_too():
    """poster/pcpages.py (Madurai / Ranipet / Kallakurichi, run from the Trichy repository): title, cover line, voice and caption line 1"""
    import unittest
    if not (ROOT / "poster" / "pcpages.py").exists():
        raise unittest.SkipTest("only the Trichy repository runs the power-cut-only pages")
    import pcpages as P
    cfg = json.loads((ROOT / "poster" / "pcpages.json").read_text(encoding="utf-8"))
    day = datetime.date(2026, 12, 23)
    block = {"day": day, "time": ("காலை 9 மணி முதல் மாலை 5 மணி வரை", "9 AM - 5 PM"), "reason": ""}
    n = 0
    for key in ("madurai", "ranipet", "kallakurichi"):
        p = cfg["pages"][key]
        for subs, areas, expect in (REAL.get(key) or []) + SYNTH[key]:
            mine = [{"name": subs[0] if subs else "", "areas": list(areas), "office": ""}]
            rows = P.stories(key, p, day, block, mine, {"url": "https://www.dinamalar.com/x", "source": "தினமலர்"}, datetime.date(2026, 12, 22))
            r = rows[0]
            town = expect[0].split(" ")[0]
            assert r["headline_ta"].startswith(town) and f"{p['district_ta']} நாளை" not in r["headline_ta"], r["headline_ta"]
            assert r["slides_spec"]["hl1"].startswith(town) and not any(ch.isdigit() for ch in r["slides_spec"]["hl1"]), r["slides_spec"]["hl1"]
            assert re.split(r"(?<=[.!?])\s+", r["reel_script"])[0].startswith(town), r["reel_script"][:100]
            assert r["caption"].split("\n")[0] == f"⚡ {r['headline_ta']}"
            for a in areas:      # every area stays in the voice and the caption
                assert a in r["reel_script"] and a in r["caption"]
            n += 1
    assert n >= 4


# owner 22 Dec (resolver fix): a town the headline / substation / list literally names is never swapped for a smaller or another place; the highest tier
# present wins (corporation 3, municipality 2, town panchayat 1); only without a named town the areas' majority decides (the bigger town wins within 30 %)
FAME_CASES = [
    # (district, headline text, substations, areas, expected names that must be in the hook)
    ("tirupur", "நாளை காலை 9 முதல் மாலை 4 வரை அவிநாசியில் மின் தடை", [],
     ["பச்சாம்பாளையம்", "பரமசிவம்பாளையம்", "பள்ளிபாளையம்", "பெரியாயிபாளையம்", "காளம்பாளையம்", "பொங்குபாளையம்", "பழைய ஊஞ்சப்பாளையம்", "புது ஊஞ்சபாளையம்",
      "குப்பாண்டம்பாளையம்", "துலுக்கமுத்தூர்", "நல்லாத்துப்பாளையம்", "வ.அய்யம்பாளையம்", "ஆயிக்கவுண்டம்பாளையம்", "வேலூர்"], ["அவிநாசி"]),
    ("tirupur", "உடுமலை அருகே நாளை மின்தடை: காலை 9 முதல் மாலை 5 மணி வரை", [],
     ["பொன்னேரி", "வெள்ளியம்பாளையம்", "கோட்டமங்கலம்", "அய்யம்பாளையம்புதூர்", "குமாரபாளையம்", "வரதராஜபுரம்", "முருங்கப்பட்டி", "சுங்காரமுடக்கு", "குடிமங்கலம்"], ["உடுமலை"]),
    ("tirupur", "திருப்பூர் வெள்ளக்கோவில் பகுதியில் நாளை (டிசம்பர் 19) மின்தடை", [],
     ["முத்தூர்", "வள்ளியரச்சல்", "ஊடையம்", "பாப்பினி", "சின்னமுத்தூர்", "மணிவாசகபுரம்", "வேலம்பாளையம்", "தண்ணீர்ப்பந்தல்", "மேட்டுக்கடை", "மலையத்தாபாளையம்"], ["வெள்ளக்கோவில்"]),
    ("coimbatore", "நாளை உடுமலை மற்றும் பொள்ளாச்சி பகுதிகளில் மின் தடை", [],
     ["உடுமலை மின் நகர்", "இந்திரா நகர்", "சின்னப்பன்புதூர்", "ராஜாவூர்", "ஆவல்குட்டை", "சேரன் நகர்", "குமாரமங்கலம்", "தாந்தோணி", "சமத்தூர்", "தளவாய்பாளையம்", "பொன்னாச்சியூர்"],
     ["உடுமலை", "பொள்ளாச்சி"]),
    ("erode", "ஈரோடு சத்தியமங்கலம் பகுதியில் நாளை (டிசம்பர் 18) மின்தடை", [],
     ["காவிலிபாளையம்", "கொண்டையம்பாளையம்", "கூடக்கரை", "காரப்பாடி", "தொப்பம்பாளையம்", "வடுகம்பாளையம்", "குப்பன்துறை", "மாதம்பாளையம்", "லாகம்பாளையம்", "இருகாலூர்"], ["சத்தியமங்கலம்"]),
    ("namakkal", "நாளை சோழசிராமணியில் மின்தடை: காலை 10 முதல் பிற்பகல் 3 மணி வரை", [],
     ["சோழசிராமணி", "சுள்ளிப்பாளையம்", "சத்திபாளையம்", "சின்னாம்பாளையம்", "ஜமீன் இளம்பிள்ளி", "சித்தம்பூண்டி", "மாரப்பம்பாளையம்", "இ.நல்லாக்கவுண்டம் பாளையம்", "பி.ஜி.வலசு"], ["பரமத்தி வேலூர்"]),
]


def test_a_town_the_story_names_is_never_swapped_for_a_smaller_place():
    for key, text, subs, areas, expect in FAME_CASES:
        r = T.resolve(key, areas, subs, text=text)
        got = " ".join(r["names"])
        assert r["kind"] == "town" and all(e in got for e in expect), (key, text, r)
        # without the headline the list alone must still not give a village prefixed by the district
        r2 = T.resolve(key, areas, subs)
        assert r2["kind"] == "town" or key in ("tirupur", "erode"), (key, r2)


def test_tiers_and_the_highest_tier_named_wins():
    assert [T.tier({"type": x}) for x in ("city", "corp", "mun", "tp", "town")] == [3, 3, 2, 1, 1]
    # a municipality named in the list beats a town panchayat named too (and a village list that only belongs to the smaller one)
    r = T.resolve("erode", ["சத்தியமங்கலம்", "தாளவாடி", "தாளவாடி", "பவானிசாகர்"], [], text="")
    assert r["names"][0].startswith("சத்தியமங்கலம்"), r
    # the district's own name in front is only the district
    r = T.resolve("tirupur", ["அவிநாசி", "சூரிபாளையம்"], [], text="திருப்பூர் அவிநாசி பகுதியில் நாளை மின்தடை")
    assert r["names"][0] == "அவிநாசி", r
    r = T.resolve("tirupur", ["அவிநாசி", "சூரிபாளையம்"], [], text="திருப்பூர் மாவட்டத்தில் நாளை மின்தடை")
    assert r["names"][0] == "அவிநாசி", r
    # 'பவானிசாகர்' is not 'பவானி'
    r = T.resolve("erode", ["x1"], [], text="பவானிசாகர் பகுதியில் நாளை மின்தடை")
    assert r["names"][0] == "பவானிசாகர்", r
    # the Udumalai / Pollachi names stay as people say them
    r = T.resolve("coimbatore", [], [], text="உடுமலை அருகே நாளை மின்தடை")
    assert r["names"][0] == "உடுமலை", r


def test_short_alias_of_another_district_is_not_matched():
    """'வேலூர்' is a Tirupur village here, not Namakkal's 'பரமத்தி வேலூர்' (its short alias)"""
    res = T.resolve("tirupur", ["வேலூர்", "புளியம்பட்டி", "பள்ளிபாளையம்", "முதலிபாளையம்"], text="திருப்பூர் வேலூர் பகுதியில் நாளை (டிசம்பர் 15) மின்தடை")
    assert res["kind"] == "town" and res["towns"]
    assert set(res["towns"]) <= {t["ta"] for t in T.data()["districts"]["tirupur"]["towns"]}
    assert "பரமத்தி வேலூர்" not in res["towns"]


def test_short_alias_of_the_own_district_still_matches():
    res = T.resolve("namakkal", ["வேலூர்"], text="வேலூர் பகுதியில் நாளை மின்தடை")
    assert res["towns"] == ["பரமத்தி வேலூர்"]



# owner 22 Dec: the district HQ city is a tier-3 town - it stays in the hook when 30 % or more of the areas (or the substation) belong to it
HQ_CASES = [
        ("கோயம்புத்தூர் மாவட்டத்தில் நாளை மின்தடை: காந்திபுரம், பீளமேடு, பொள்ளாச்சி உள்ளிட்ட பகுதிகளில் மின்சாரம் இல்லை",
         [],
         ["பொள்ளாச்சி", "மேட்டுப்பாளையம்", "சூலூர்", "பீளமேடு", "சரவணம்பட்டி", "காந்திபுரம்", "நீலாம்பூர்"],
         ["கோவை", "பொள்ளாச்சி"]),
        ("கோவை வேடப்பட்டி பகுதியில் நாளை (டிசம்பர் 17) மின்தடை",
         ["எஸ்.என்.பாளையம்", "கிணத்துக்கடவு", "சிட்கோ"],
         ["எஸ்.என்.பாளையம்", "பாப்பநாயக்கன்புதூர்", "வடவள்ளி", "வேடப்பட்டி", "வீரகேரளம்", "தெலுங்குபாளையம்", "வேலாண்டிபாளையம்", "சாய்பாபா காலனி", "செல்வபுரம்", "காந்திநகர்", "அண்ணாநகர்", "லட்சுமி நகர்", "சூலக்கல்", "தாமரைக்குளம்", "ஓ.கே.மண்டபத்தின் ஒரு பகுதி", "மந்திரம்பாளையம்", "கொண்டம்பட்டி", "சிட்கோ", "சுந்தராபுரம் ஒரு பகுதி", "போத்தனூர் ஒரு பகுதி", "எல்ஐசி காலனி", "காமராஜ் நகர்"],
         ["கோவை", "கிணத்துக்கடவு"]),
        ("கோவை மாவட்டத்தில் நாளை மின்தடை: ரேஸ் கோர்ஸ், பதுவம்பள்ளி, அரசூர் பகுதிகளில் காலை 9 மணி முதல்",
         ["ரேஸ் கோர்ஸ்", "பதுவம்பள்ளி", "அரசூர்"],
         ["காமராஜர் சாலை", "ரேஸ்கோர்ஸ்", "கஞ்சப்பள்ளி", "காக்காபாளையம்", "சொக்கம்பாளையம்", "செல்லப்பம்பாளையம்", "வாகராயம்பாளையம்", "நீலம்பூர் பகுதி", "குரும்பபாளையம்", "ராசிபாளையம்", "ஊத்துப்பாளையம்"],
         ["அரசூர்"]),
]      # the last: only 1 of 11 areas is the city's


def test_hq_city_is_kept_when_its_areas_qualify():
    for text, subs, areas, expect in HQ_CASES:
        r = T.resolve("coimbatore", areas, subs, text=text)
        assert r["names"] == expect, (r["names"], expect, r["why"])


def test_hq_city_is_second_without_the_most_areas():
    r = T.resolve("coimbatore", ["அரசூர்", "சரவணம்பட்டி"])
    assert r["names"] == ["அரசூர்", "கோவை"]
    assert T.leads(r)["hook"] == "அரசூர், கோவை பகுதிகளில்"
