"""2 Jan 2027 (owner: "make many news types from our own insights, give each a score; the best score is chosen, made and posted first, then the next; the
score must change by itself when the views change; a power cut is always 100; every district page has its own scoring"). THE NEWS SCORE OF A PAGE - the same file
in all 7 repositories, but every page learns from its own posts and has its own table.

  kind(headline)      one of 110 fine news types (house burglary, chain snatching, ganja, family murder, drowning, job fair, temple festival ...), decided by the
                      headline's words; the first type of KINDS that fits wins
  type score 1-99     how far this page's posts of that type go: views / the page's usual views (the median of the 61 posts around it) -> logarithm. 50 = a usual
                      news of the page, +25 = 2.7 times the views, -25 = a third. THIS PAGE'S OWN POSTS DECIDE: four fresh posts of a type weigh more than half,
                      the rest is the page's own group (theft, violence, road accident ...). A type with fewer than 3 posts here has no score of its own, it takes
                      the score of its group on this page and is shown as "start value". The other active pages are only a weak part of such a start, gone at 30
                      posts. The newest posts weigh most (half after 21 days and after 8 newer posts of the type): a type that goes 2.7 times as far gains about 11
                      points with its third strong post and 16 with the sixth; one viral post alone about 5. Views of a young post are brought to its seventh day
                      (76 % are there after a day, 88 % after two); a poster reaches 0.59 of a reel
  new types           grow(): news no type fits is kept with its words; a word that keeps coming back becomes a type of its own, and a big type is split where its
                      posts are watched clearly differently. By rule, no AI, with limits; marked NEW in the table
  headline part       at most 15 points up or down: the words of the headline (and of the article's first lines) that went far or not on this page (same fading start)
  power cut           always 100 and always first
  bar                 a news below it is not posted, it goes to the 4 PM mail: the 18th best news on a rather quiet day of the last 14. Only in the last round of the
                      day the next best ones fill the places of the 15 that are still free

Backtest (each day of 28 Nov - 31 Dec: learned from the older posts, 1,023 news of 6 pages ranked by the PAPERS' headlines, as the pick does it): rank match with the
real views 0.44 before, 0.46 now; views of the best third 7,025 before, 8,101 now; of the better half 6,177 before, 6,708 now. Namakkal (512 posts, our own headlines):
rank match 0.50 before, 0.51 now, views of the better half 4,580 before, 4,449 now. With more weight for the other pages the match was 0.49, but then the tables of
all pages were nearly the same; the owner wants every page's own viewers to decide. Skip rate, watch time and shares per reach did not rank better, so they are left out.

poster/insights.py calls update() at every insights run: the page's own part is counted new every time, the start values from the other pages' public repositories at
most every 12 hours. Saved for every page: poster/insights/type_score_<page>.json, and type_score_<page>.md as a table to read. Off: config type_score.on false (the
earlier score is used then, also while the file is missing or older than 10 days)."""
import datetime
import functools
import json
import math
import os
import pathlib
import re
import statistics

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DIR = ROOT / "poster" / "insights"      # type_score_<page>.json (what the code reads) and type_score_<page>.md (the table to read by hand)
OWN = DIR / "history.json"
FOUND = HERE / "archive" / "day_list.json"
RAW = "https://raw.githubusercontent.com/news360-tn/{}-autopost/main/poster/insights/history.json"
REPOS = {"news360": "namakkal", "salem360": "salem", "erode360": "erode", "karur360": "karur", "trichy360": "trichy",
         "tirupur360": "tirupur", "coimbatore360": "coimbatore"}
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
HALF_LIFE_D = 21
K_GROUP, K_KIND, K_OWN = 6, 8, 3      # how many posts a start value weighs (the other pages' group's and type's; on this page: four fresh posts of a type weigh more than half)
MIN_TYPE, WEAK, NEWER, CAP = 3, .5, 8, 1.0      # fewer posts of a type here: it takes the score of its group on this page; the other pages' part of a start value;
# every 8 newer posts of the type halve a post's weight (so a type that starts to go far moves from its third strong post on); one post counts at most 2.7 times the next best one
FADE_N, WORD_LAM = 30, 30      # from so many posts of this page on the other pages count nothing any more for a type or a word; how carefully this page's words are learned
PER_LOG, HEAD_MAX = 25, 15      # points for 2.7 times the views; the most the headline itself can add or take
MIN_AGE_H, GROWN = 20, ((20, .76), (45, .88), (168, 1.0))      # share of the seventh day's views a post has after so many hours (r24 / r48 of 4,100 posts)
POSTER = .59      # a poster reaches this part of what a reel of the same news reaches
WORD_DAYS, OWN_WORD_DAYS, REFRESH_H, STALE_D, MIN_POSTS, MIN_OWN = 35, 90, 12, 10, 800, 20
BAR_NTH, BAR_DAYS, BAR_LOW, BAR_HIGH = 18, 14, 30, 55
GROW_DAYS, NEW_MIN, NEW_POSTS, NEW_DAYS, NEW_MAX = 120, 8, 4, 5, 10      # a type found by the page itself: so many news and posts of it, on so many days, so many types
SPLIT_MIN, SPLIT_DIFF, SPLIT_T, SPLIT_MAX = 10, .4, 3.0, 10
FILLER = re.compile(r"^(?:மாவட்|அருகே|நாளை|இன்று|நேற்று|பேர்|பெரும்|முதல்|வரை|புதிய|கோரி|குறித்|இல்லை|வேண்டு|செய்த|மேலும்|சேர்ந்|என்று|ரூபாய|லட்சம்|கோடி|மற்றும்|ஆண்டு|தேதி|ஒரே|நடந்த|நடைபெ|நடந்து|அதிர்ச|பரபரப|"
                    r"இருந்|உள்ளி|போலீஸ|போலீச|விசாரண|ஒருவர|கடும்|தீவிர|திடீர|மக்கள|பொதுமக|நடவடி|ஏற்பாட|தொடங்|தகவல்|செய்தி|சேவை|திறக்க|திறப்ப|எதிர்ப|எச்சரி|தேவை|தடுக்க)")
NOT_NEWS = re.compile(r"ராசி\s?பலன்|தங்கம்?,? (?:விலை|வெள்ளி)|தங்க விலை|டாப்\s?5|Top 5|GoldRate|Rasipalan|நம்ம ஊர் வரலாறு", re.I)
_DATA = {}

# ---------------------------------------------------------------- the types ("~" = the word starts here)
_DEAD = r"பலி(?!ஜ)|உயிரிழ|உயிர்\s?இழ|~சாவு|மரணம்|இறந்த|உயிர்\s?பறி|உடல்\s?நசுங்கி|மர்மச்சாவு|உயிரைப்?\s?பறி"
_BIKE = r"பைக்|இருசக்கர|மோட்டார்\s?சைக்கிள|ஸ்கூட்டர|ஸ்கூட்டி|மொபட்|டூவீலர|டூ\s?வீலர|புல்லட்"
_BUS = r"~பஸ்|பேருந்து|ஆம்னி"
_TRUCK = r"லாரி|டிப்பர|டேங்கர|கன்டெய்னர|கண்டெய்னர|டிராக்டர|~வேன்|பொக்லைன்|சரக்கு\s?வாக"
_CAR = r"~கார்(?![஀-௿]*த்தி)(?=[\s,:;-]|ில்|ின்|ை|ும்|கள்|$)|~காரில்|~காரை|~கார\b|~ஆட்டோ|~ஜீப்"
_CRASH = r"விபத்து|மோதி|மோதல்|மோதிய|கவிழ்|மோதிக்"
_KID = r"குழந்தை|சிறுவ|சிறுமி|மாணவ|பச்சிளம்|சிசு|~மகன்|~மகள்"
_FAM = r"மனைவி|கணவ|~மகன்|~மகள்|~மகனை|~மகளை|தந்தை|~தாய்|~தாயை|~தாயார்|அண்ணன|அண்ணனை|~தம்பி(?!துரை)|மாமியார்|மாமனார்|மருமக|~பேரன்|சகோதர|குடும்பத் தகராறு|தம்பதி"
_STEAL = r"திருட|திருடி|திருட்டு|கொள்ளை|களவு|அபேஸ்|கைவரிசை|ஆட்டை"
_ARREST = r"கைது|சிறை|வழக்கு|போலீஸ்|போலீசார்|பறிமுதல்"

# (kind, parent, Tamil name, words that must all be found in the headline, words that rule it out) - the first one that fits wins
_PRO = r"ஆர்ப்பாட்ட|மறியல்|போராட்ட|முற்றுகை|தர்ணா|உண்ணாவிரத|கடையடைப்பு|விழிப்புணர்வு|உறுதிமொழி"
KINDS = [
 ("power_cut", "power_cut", "மின்தடை", (r"மின்\s?தடை|மின்\s?நிறுத்த|மின்சார\s?நிறுத்த|மின்\s?விநியோகம்\s?நிறுத்த|மின்வெட்டு|power cut|power shutdown",), r"கோரிக்கை|கண்டித்து|மறியல்|முற்றுகை|அவதி|தவிப்பு"),
 ("gold_price", "market", "தங்கம், வெள்ளி விலை", (r"தங்க(?:ம்|த்தின்)?,?\s?(?:விலை|வெள்ளி)|வெள்ளி\s?விலை",), None),
 ("awareness", "event", "விழிப்புணர்வு, உறுதிமொழி", (r"விழிப்புணர்வு|உறுதிமொழி|மனித\s?சங்கிலி|கருத்தரங்க|எதிர்ப்பு\s?தின",), r"இல்லாத|இல்லாமல்"),
 ("suicide", "death", "தற்கொலை", (r"தற்கொலை|தூக்கிட்டு|தூக்குப்?\s?போட்டு|தூக்கில்\s?தொங்கி|தீக்குளி|விஷம்\s?குடி|உயிரை\s?மாய்|பூச்சி(?:க்)?\s?மருந்து\s?குடி|தன்னுயிர்",), r"தடுப்பு"),
 ("sexual_offence", "crime_person", "போக்சோ, பாலியல் குற்றம்", (r"போக்சோ|போக்ஸோ|பாலியல்|சில்மிஷ|பலாத்கார|வன்கொடுமை|சீண்டல்|ஆபாச|நிர்வாண|(?:மாணவி|சிறுமி|பெண்|பெண்கள்|இளம்பெண்|மாணவியர்)[஀-௿]*\s(?:[஀-௿]+\s)?(?:தொல்லை|தொந்தரவு)|கர்ப்ப[஀-௿]*.*(?:கைது|சிறை)",), r"தீண்டாமை|விழிப்புணர்வு|நடன"),
 ("online_fraud", "crime_fraud", "ஆன்லைன் மோசடி", (r"ஆன்லைன்|சைபர்|இணைய|டிஜிட்டல்\s?(?:அரெஸ்ட்|கைது)|வாட்ஸ்\s?அ|டெலிகிராம்|ஏ\.?பி\.?கே|ஓடிபி|யுபிஐ|பார்ட் டைம்|பகுதி நேர", r"மோசடி|ஏமாற்ற|ஏமாந்|இழந்|பறிப்பு|சுருட்ட|அபேஸ்|குற்ற"), _PRO + r"|விழிப்புணர்வு"),
 ("job_fraud", "crime_fraud", "வேலை மோசடி", (r"வேலை|விசா|வெளிநாட்டு|வெளிநாடு", r"மோசடி|ஏமாற்ற|சுருட்ட"), None),
 ("chit_fraud", "crime_fraud", "சீட்டு, நிதி மோசடி", (r"சீட்டு|நிதி\s?நிறுவன|முதலீ|ஏலச்சீட்டு|அடகு|வட்டி|கடன்|நகைக்?\s?கடை|டெபாசிட்|வங்கி", r"மோசடி|ஏமாற்ற|சுருட்ட|கையாடல்|தலைமறைவு|கந்துவட்டி"), None),
 ("fraud", "crime_fraud", "பிற மோசடி", (r"மோசடி|ஏமாற்றி|நூதன\s?(?:முறை|திருட்)|போலி(?!யோ)|கையாடல்|முறைகேடு|சுருட்டல்|நில\s?அபகரிப்பு",), _PRO + r"|விழிப்புணர்வு|எச்சரிக்கை|பருவமழை"),
 ("bribe", "crime_fraud", "லஞ்சம்", (r"லஞ்ச",), _PRO),
 ("bomb_threat", "crime_person", "வெடிகுண்டு மிரட்டல்", (r"வெடிகுண்டு|குண்டு\s?மிரட்டல்|வெடி\s?குண்டு",), None),
 ("temple_theft", "crime_theft", "கோவில் திருட்டு", (r"கோவில்|கோயில்|உண்டியல்|~சிலை|கோவிலில்|ஆலய", _STEAL + r"|உடைத்து|உடைப்பு"), None),
 ("vehicle_theft", "crime_theft", "வாகனத் திருட்டு", (_BIKE + "|" + _BUS + "|" + _TRUCK + "|" + _CAR + r"|வாகன|~பைக்", _STEAL), r"வீட்டில்|நகை|பவுன்|சவரன்|பயணி"),
 ("livestock_theft", "crime_theft", "ஆடு, மாடு திருட்டு", (r"~ஆடு|~ஆட்டு|~மாடு|~மாட்டு|~பசு|~கோழி|~சேவல்|~நாய்", _STEAL), None),
 ("robbery", "crime_theft", "வழிப்பறி", (r"வழிப்பறி|பறித்த|பறிப்பு|பறிக்க|பறித்து|பறிமுயற்சி|மிளகாய்\s?பொடி|கத்தி\s?முனை|கத்தியைக்?\s?காட்டி|கட்டிப்?\s?போட்டு|முகமூடி",), r"உயிர்|உயிரை|உரிமம்|வேலை\s?பறி"),
 ("house_burglary", "crime_theft", "வீட்டில் திருட்டு", (r"வீட்டில்|வீட்டின்|வீடு|வீடுகள|பூட்டிய|பூட்டை|பவுன்|சவரன்|நகை|பீரோ", _STEAL + r"|உடைத்து"), r"கடையில்|கடைகளில்|பஸ்ஸில்|பேருந்தில்|ரயிலில்"),
 ("shop_theft", "crime_theft", "கடை, நிறுவனத் திருட்டு", (r"~கடை|கடையில்|பேக்கரி|குடோன்|ஏ\.?டி\.?எம்|வங்கி|நிறுவன|ஆலை|~மில்|பள்ளி|கல்லூரி|அலுவலக|ஹோட்டல்|ஓட்டல்|சூப்பர்|பட்டறை|மதுக்கடை|டாஸ்மாக்", _STEAL), None),
 ("theft", "crime_theft", "பிற திருட்டு", (_STEAL,), r"பகல்\s?கொள்ளை|கொள்ளையடிக்கும்|மின்\s?திருட்டு|கட்டண\s?கொள்ளை"),
 ("attempt_murder", "crime_violence", "கொலை முயற்சி, வெட்டு", (r"கொலை\s?முயற்சி|கொல்ல\s?முயன்ற|கத்தி(?:யால்|க்குத்து|க்\s?குத்து)|அரிவாள|~வெட்டு(?!க்கிளி)|~குத்தி|வெட்டிய",), r"~கட்டிங்|மரங்|மரம்|மரத்தை|மரக்கிளை|பாறையை|~கேக்|ரிப்பன்|கால்வாய்|கரும்பு|கிணறு\s?வெட்டு|கல்வெட்டு"),
 ("family_murder", "crime_violence", "குடும்பக் கொலை", (_FAM, r"(?<!தற்)கொலை(?!\s?மிரட்டல்)|கொன்ற|கொன்று|அடித்துக்\s?கொ|கொல்லப்பட்ட|தீர்த்துக்கட்டி"), None),
 ("murder", "crime_violence", "கொலை", (r"(?<!தற்)கொலை(?!\s?மிரட்டல்)|கொன்ற|கொன்று|அடித்துக்\s?கொ|கொல்லப்பட்ட|தீர்த்துக்கட்டி|எரித்துக்",), r"புலி|யானை|சிறுத்தை|நாய்"),
 ("kidnap", "crime_person", "ஆள் கடத்தல்", (r"கடத்தி|கடத்தல்|கடத்திய|கடத்தப்பட்ட", _KID + r"|பெண்|வாலிபர்|இளைஞர்|தொழிலதிபர்|காதல்|~ஆள்|உரிமையாளர்|வியாபாரி"), r"கஞ்சா|மணல்|அரிசி|குட்கா|மது|புகையிலை|போதை|கனிம|கிராவல்|மான்|தங்க"),
 ("ganja", "crime_vice", "கஞ்சா, போதைப்பொருள்", (r"கஞ்சா|போதைப்?\s?(?:பொருள்|மாத்திரை|ஊசி|காளான்)|போதைப்பொருள்|மெத்தாம்|ஹெராயின்|அபின்|போதை\s?சாக்லேட்",), _PRO + r"|விழிப்புணர்வு|உறுதிமொழி|தடுப்பு\s?(?:பேரணி|குழு|கூட்டம்|மன்ற)|தடுப்புக்கு|எதிர்ப்பு\s?தின"),
 ("gutka", "crime_vice", "குட்கா, புகையிலை", (r"குட்கா|புகையிலை|ஹான்ஸ்",), _PRO + r"|விழிப்புணர்வு|விவசாயி|சாகுபடி"),
 ("liquor", "crime_vice", "மது, சாராயம்", (r"~மது(?![஀-௿]*ரை)|மதுபான|மதுபாட்டில்|சாராய|டாஸ்மாக்|~கள்\s|கள்ளச்",), _PRO + r"|விழிப்புணர்வு|மதுமதி|மதுபால|விபத்து|மோதி"),
 ("gambling", "crime_vice", "சூதாட்டம், லாட்டரி", (r"சூதாட்ட|சூதாடி|லாட்டரி|சேவல்\s?சண்டை|சேவல்\s?(?:சூது|கட்டு)|சீட்டாட்ட",), None),
 ("ration_smuggling", "crime_vice", "ரேஷன் அரிசி கடத்தல்", (r"ரேஷன்|அரிசி", r"கடத்த|பறிமுதல்|பதுக்க"), None),
 ("sand_smuggling", "crime_vice", "மணல், கனிமக் கடத்தல்", (r"மணல்|கிராவல்|கனிம|~மண்\s|~மண்|கற்கள்|குவாரி", r"கடத்த|பறிமுதல்|கைது|திருட்டு|வழக்கு"), None),
 ("goondas", "crime_other", "குண்டர் சட்டம், ரவுடி", (r"குண்டர்|குண்டாஸ்|ரவுடி",), _PRO),
 ("threat", "crime_person", "மிரட்டல்", (r"மிரட்ட",), r"யானை"),
 ("dowry_family", "crime_person", "குடும்பத் தகராறு, வரதட்சணை", (r"வரதட்சணை|குடும்பத்\s?தகராறு|கள்ளக்காத|கள்ளத்தொடர்பு|குழந்தைத்?\s?திருமண|இரண்டாவது\s?திருமண|காதல்",), None),
 # animals before the deaths: "elephant kills a farmer" is watched as animal news
 ("elephant", "animal", "யானை", (r"(?<!கரை)யானை",), r"கோவில்\s?யானை|கோயில்\s?யானை"),
 ("leopard_tiger", "animal", "சிறுத்தை, புலி, கரடி", (r"சிறுத்தை|~புலி(?!யூர்|யம்|வலம்|வல|யங்)|~புலிகள்|கரடி|செந்நாய்|முதலை|காட்டெருமை|காட்டுப்?பன்றி|காட்டு\s?பன்றி|வனவிலங்கு|~மான்(?=[\s,:]|கள்|ை)",), r"சிறுத்தைகள்\s?கட்சி|விடுதலை"),
 ("snake", "animal", "பாம்பு", (r"பாம்பு|பாம்பை|பாம்பின்|நாகம்",), r"கோவில்|கோயில்"),
 ("dog", "animal", "நாய்", (r"~நாய்|தெருநாய்|வெறிநாய்|ரேபிஸ்|நாய்கள்",), None),
 ("bees", "animal", "தேனீ, குளவி", (r"தேனீ|குளவி|கதண்டு",), None),
 ("train_death", "accident_death", "ரயிலில் அடிபட்டு உயிரிழப்பு", (r"ரயில்|ரெயில்|தண்டவாள", _DEAD + r"|அடிபட்டு|சடலம்|பிணம்"), r"ரயில்வே\s?(?:ஊழியர|காலனி)"),
 ("electrocution", "accident_death", "மின்சாரம், மின்னல் தாக்கி", (r"மின்சார|மின்னல்|மின்கம்பி|மின்வேலி|ஷாக்|~இடி\s",  _DEAD + r"|தாக்கி|காயம்|படுகாய"), None),
 ("drowning", "accident_death", "நீரில் மூழ்கி", (r"மூழ்கி|நீரில்|கிணற்றில்|கிணறு|ஆற்றில்|குளத்தில்|ஏரியில்|வாய்க்கா|தடுப்பணை|அணையில்|குட்டையில்|குளிக்க|வெள்ளத்தில்|தொட்டியில்|தண்ணீர்", _DEAD + r"|மூழ்கி|சடலம்|அடித்துச்\s?செல்ல|மாயம்"), r"இருளில்|இருட்டில்|கடனில்|பயிர்|நெற்|வீசாதீர்"),
 ("bus_accident", "accident_road", "பஸ் விபத்து", (_BUS, _CRASH + "|" + _DEAD + r"|காயம்|படுகாய"), r"நிறுத்தம்|நிலையத்தில்"),
 ("truck_accident", "accident_road", "லாரி, வேன் விபத்து", (_TRUCK, _CRASH + "|" + _DEAD + r"|காயம்|படுகாய|சிக்கி"), None),
 ("bike_accident", "accident_road", "பைக் விபத்து", (_BIKE, _CRASH + "|" + _DEAD + r"|காயம்|படுகாய|விழுந்த"), None),
 ("car_accident", "accident_road", "கார், ஆட்டோ விபத்து", (_CAR, _CRASH + "|" + _DEAD + r"|காயம்|படுகாய"), None),
 ("road_death", "accident_road", "சாலை விபத்தில் உயிரிழப்பு", (r"விபத்த|மோதி|மோதிய|மோதல்|வாகனம்", _DEAD), r"தீ\s?விபத்த|பட்டாசு|எரிந்து"),
 ("fire", "accident_other", "தீ விபத்து", (r"தீ\s?விபத்த|தீப்பிடி|தீப்பற்றி|தீயில்|எரிந்து|~தீ\s|கருகி(?!\s?வரும்)|சிலிண்டர்|தீக்கிரை|பற்றி\s?எரி",), r"தீ\s?மிதி|தீ\s?தடுப்பு|தீ\s?பாதுகாப்பு|ஒத்திகை|சிலிண்டர்[^,.!?;:]{0,12}விலை|விலை[^,.!?;:]{0,12}சிலிண்டர்"),
 ("explosion", "accident_other", "வெடிவிபத்து, பட்டாசு", (r"வெடித்து|வெடி\s?விபத்த|வெடிவிபத்த|பட்டாசு\s?(?:ஆலை|குடோன்|விபத்த|வெடி)|நாட்டு\s?வெடி",), None),
 ("collapse", "accident_other", "கட்டடம், சுவர் இடிவு", (r"இடிந்து|இடிந்த|சரிந்து|மண்\s?சரிவு|நிலச்சரிவு|மரம்\s?(?:விழுந்|முறிந்)|சாய்ந்து",), None),
 ("road_accident", "accident_road", "சாலை விபத்து, காயம்", (r"விபத்த",), r"இல்லா|தடுக்க|தவிர்க்க|விழிப்புணர்வு|அபாயம்|கோரிக்கை|காப்பீடு|தடுப்பு|நிவாரண"),
 ("child_death", "death", "குழந்தை, மாணவர் உயிரிழப்பு", (_KID, _DEAD + r"|சடலம்"), r"~மகன்\s?பலிக்கு"),
 ("heart_attack", "death", "மாரடைப்பு, திடீர் மரணம்", (r"மாரடைப்பு|மயங்கி\s?விழுந்து|நெஞ்சுவலி|திடீர்\s?மரண",), None),
 ("fall_death", "accident_other", "தவறி விழுந்து, பணியில் உயிரிழப்பு", (r"தவறி|விழுந்து|மாடியில்|பணியின்\s?போது|இயந்திரத்தில்|எந்திரத்தில்|~மிஷின்|விஷவாயு", _DEAD + r"|படுகாய|காயம்"), None),
 ("body_found", "death", "சடலம் மீட்பு, மர்மச் சாவு", (r"சடல|பிணம்|எலும்புக்கூடு|மர்மச்?\s?சாவு|மர்ம\s?மரண|அழுகிய",), None),
 ("death", "death", "பிற உயிரிழப்பு", (_DEAD,), None),
 ("missing", "death", "காணவில்லை, மாயம்", (r"மாயம்|காணவில்லை|காணாமல்|~மாயமான",), r"நிதி|பணம்|கோப்பு"),
 ("obituary", "death", "மறைவு, அஞ்சலி", (r"காலமானார்|காலமான|மறைவு|இரங்கல்|அஞ்சலி|நினைவு\s?(?:நாள்|தின|ஞ்சலி)|நினைவேந்தல்",), None),
 ("sentence", "crime_other", "தண்டனை, தீர்ப்பு", (r"தண்டனை|ஆண்டுகள்?\s?சிறை|ஆண்டு\s?சிறை|மாதம்?\s?சிறை|தீர்ப்பு|விடுதலை\s?செய்|தூக்கு\s?தண்டனை|ஆயுள்",), None),
 ("assault", "crime_violence", "தாக்குதல், தகராறு", (r"தாக்கி|தாக்கிய|தாக்குதல்|தாக்கப்பட்ட|அடித்த|அடிதடி|தகராறு|கைகலப்பு|~மோதல்|சூறை|சரமாரி|உடைத்த|கல்\s?வீச்சு|கல்வீச்சு|~சண்டை|தர்ம\s?அடி|அடி\s?உதை",), r"பூச்சி|நோய்|படைப்புழு|வெயில்|அடித்தள|அடித்தட்|இணைய|சைபர்|அமெரிக்|ஈரான்|இஸ்ரேல்"),
 ("prison", "crime_other", "சிறை, கைதி", (r"~சிறை|~கைதி|தப்பி\s?ஓட|தப்பியோட",), None),
 ("arrest", "crime_other", "பிற கைது, வழக்கு", (r"கைது|வழக்குப்?\s?பதிவு|மீது\s?வழக்கு|பறிமுதல்|தலைமறைவு|தேடி\s?வரும்|சிக்கின|சிக்கினா|பிடிபட்ட|ரெய்டு|அதிரடி\s?சோதனை",), r"ஆர்ப்பாட்ட|மறியல்|போராட்ட|முற்றுகை"),
 ("mystery", "crime_other", "மர்ம நபர்கள், பரபரப்பு", (r"மர்ம\s?(?:நபர்|ஆசாமி|கும்பல்|நபர்கள்)|பீதி|பரபரப்பு|பட்டப்பகல|அதிர்ச்சி",), None),
 ("police_news", "crime_other", "காவல்துறை செய்தி", (r"போலீஸ்|போலீசார்|காவல்|எஸ்\.?பி\.?\s|டிஎஸ்பி|டி\.எஸ்\.பி|இன்ஸ்பெக்டர்|கமிஷனர்|குற்ற|ரோந்து|கண்காணிப்பு\s?கேமரா|சிசிடிவி",), _PRO + r"|காவல்\s?தெய்வ|தேர்வு|விளையாட்டு|போட்டி|கூட்டம்|மாரத்தான்|பேரணி|பாராட்டு|விழா"),
 ("rescue", "human", "மீட்பு, காப்பாற்றல்", (r"உயிருடன்|பத்திரமாக\s?மீட்|காப்பாற்ற|மீட்கப்பட்ட|உயிர்\s?தப்பி|தப்பிய|மீட்பு|மீட்ட",), r"நிலம்|நிலங்|ஆக்கிரமிப்பு|ஏக்கர்"),
 ("organ_donation", "human", "உறுப்பு தானம்", (r"உறுப்பு.*தானம்|உறுப்புகள்\s?தானம்|மூளைச்சாவு|கண்\s?தானம்",), None),
 ("school_holiday", "weather", "பள்ளி விடுமுறை", (r"விடுமுறை",), r"விடுமுறையை|விடுமுறை\s?தின|விடுமுறையில்|கூட்டம்|குவிந்த"),
 ("dam_river", "weather", "அணை, ஆறு நீர்மட்டம்", (r"~அணை(?!க்கட்டு)|நீர்வரத்து|ஒகேனக்கல்|காவிரி|நீர்மட்ட|வெள்ள\s?அபாய|உபரிநீர்|பவானிசாகர்|மேட்டூர்\s?அணை|தண்ணீர்\s?திறப்பு|பாசன",), r"மின்|கூட்டுக்\s?குடிநீர்"),
 ("rain", "weather", "மழை, வானிலை", (r"~மழை|கனமழை|புயல்|வானிலை|வெள்ள(?!ி)|அலர்ட்|பனிமூட்ட|பனிப்பொழிவு|கடும்\s?பனி|கடும்\s?குளிர்|வெயில்|சூறாவளி|சூறைக்காற்று|ஆலங்கட்டி",), r"மழைநீர்\s?சேகரிப்பு|மழைநீர்\s?வடிகால்"),
 ("water_supply", "civic", "குடிநீர்", (r"குடிநீர்|தண்ணீர்",), None),
 ("train_service", "transport", "ரயில் சேவை", (r"ரயில்|ரெயில்|வந்தே\s?பாரத்|எக்ஸ்பிரஸ்|மெட்ரோ",), None),
 ("bus_service", "transport", "பஸ் சேவை", (_BUS + r"|போக்குவரத்துக்?\s?கழக",), None),
 ("traffic", "transport", "போக்குவரத்து மாற்றம், அபராதம்", (r"போக்குவரத்து|வாகன\s?சோதனை|ஹெல்மெட்|தலைக்கவச|அபராதம்|டோல்|சுங்கச்சாவடி|சுங்க\s?கட்டண|பார்க்கிங்|வாகன\s?ஓட்டி|சிக்னல்|உரிமம்",), None),
 ("airport", "transport", "விமானம்", (r"விமான",), None),
 ("encroachment", "civic", "ஆக்கிரமிப்பு அகற்றம்", (r"ஆக்கிரமிப்பு|ஆக்கிரமித்து|இடித்து\s?அகற்ற|அகற்றம்",), None),
 ("road_bridge", "civic", "சாலை, பாலம்", (r"பாலம்|மேம்பால|சாலை|~ரோடு|சர்வீஸ்|சுரங்கப்பாதை|தார்ச்",), None),
 ("garbage_drain", "civic", "குப்பை, சாக்கடை", (r"குப்பை|கழிவு|சாக்கடை|கால்வாய்|வடிகால்|சுகாதாரமற்ற|துர்நாற்ற|தூய்மை|கொசு",), None),
 ("patta_house", "welfare", "பட்டா, வீட்டுமனை, வீடு", (r"பட்டா(?!சு)|வீட்டுமனை|வீடு\s?கட்ட|கனவு\s?இல்ல|குடியிருப்பு|பத்திர[஀-௿]*\s?பதிவு|நில\s?அளவை",), None),
 ("ration", "welfare", "ரேஷன்", (r"ரேஷன்|குடும்ப\s?அட்டை|நியாய\s?விலை|பொங்கல்\s?(?:பரிசு|தொகுப்பு)",), None),
 ("gov_job", "jobs", "அரசு வேலை", (r"காலிப்?\s?பணி|பணியிட|ஆட்சேர்ப்பு|டி\.?என்\.?பி\.?எஸ்|டிஎன்பிஎஸ்சி|குரூப்\s?\d|அக்னிவீர்|ராணுவத்தில்|பணிக்கு\s?(?:விண்ணப்ப|நேர்)|தேர்வாணைய|டி\.?ஆர்\.?பி",), r"நிரப்ப\s?(?:கோரி|வலியுறுத்)"),
 ("job_fair", "jobs", "வேலைவாய்ப்பு முகாம்", (r"வேலை\s?வாய்ப்பு|வேலைவாய்ப்பு|வேலை\s?முகாம்",), None),
 ("training", "jobs", "இலவசப் பயிற்சி", (r"பயிற்சி", r"இலவச|விண்ணப்பி|தொழில்|சேர|சேர்க்கை|உதவித்தொகையுடன்|அழைப்பு|தொடக்கம்"), None),
 ("scholarship_aid", "welfare", "உதவித்தொகை, மானியம், கடன்", (r"உதவித்தொகை|மானிய|நிதியுதவி|கடனுதவி|நிதி\s?உதவி|ஊக்கத்தொகை|நிவாரண|உரிமைத்?\s?தொகை|ஓய்வூதிய|காப்பீடு|~கடன்",), None),
 ("free_scheme", "welfare", "இலவசத் திட்டம், நலத்திட்டம்", (r"இலவச|நலத்திட்ட|நலத்\s?திட்ட|விண்ணப்பி|திட்ட[஀-௿]*.*பயன்|நலவாரிய",), None),
 ("exam", "education", "தேர்வு, முடிவு, சேர்க்கை", (r"~தேர்வு(?!\s?செய்)|தேர்ச்சி|மதிப்பெண்|ஹால்\s?டிக்கெட்|நீட்|மாணவர்\s?சேர்க்கை|சேர்க்கை",), None),
 ("disease", "health", "நோய், காய்ச்சல்", (r"காய்ச்சல்|டெங்கு|நோய்|தொற்று|வாந்தி|மயக்கம்|ஒவ்வாமை|உணவு\s?விஷ|தடுப்பூசி|கெட்டுப்போன|கலப்பட|உணவு\s?பாதுகாப்பு",), r"பயிர்|கால்நடை|மாடு|பன்றி|தென்னை|வாழை|நெல்"),
 ("medical_camp", "health", "மருத்துவ முகாம்", (r"மருத்துவ\s?முகாம்|ரத்த\s?தான|ரத்ததான|கண்\s?(?:சிகிச்சை|பரிசோதனை)|பரிசோதனை\s?முகாம்|சிறப்பு\s?முகாம்",), None),
 ("hospital", "health", "அரசு மருத்துவமனை", (r"மருத்துவமனை|ஆஸ்பத்திரி|மருத்துவர்|டாக்டர்|சிகிச்சை|ஆம்புலன்ஸ்|மருத்துவ",), None),
 ("voter_roll", "government", "வாக்காளர் பட்டியல்", (r"வாக்காளர்|எஸ்\.?ஐ\.?ஆர்|வாக்குச்சாவடி",), None),
 ("protest", "protest", "போராட்டம், மறியல்", (r"போராட்ட|மறியல்|ஆர்ப்பாட்ட|முற்றுகை|தர்ணா|உண்ணாவிரத|கடையடைப்பு|வேலைநிறுத்த|ஸ்டிரைக்|ஸ்டிரைக்|காத்திருப்பு|எதிர்ப்பு|மனு\s?கொடு",), None),
 ("jallikattu", "event", "ஜல்லிக்கட்டு", (r"ஜல்லிக்கட்டு|எருது\s?விடு|மாட்டு\s?வண்டி|ரேக்ளா|காளை",), None),
 ("sabarimala_palani", "temple", "சபரிமலை, பழனி பக்தர்", (r"சபரிமலை|ஐயப்ப|அய்யப்ப|பழனி|பாதயாத்திரை",), r"பழனிசாமி|பழனிச்சாமி|பழனிவேல்|பழனியப்ப"),
 ("temple_festival", "temple", "கோவில் திருவிழா", (r"கோவில்|கோயில்|கோவிலில்|ஆலய|சுவாமி|அம்மன்|தேவாலய|மசூதி|தர்கா", r"திருவிழா|தேரோட்ட|தேர்த்திருவிழா|குண்டம்|தீ\s?மிதி|கும்பாபிஷேக|குடமுழுக்கு|உற்சவ|சொர்க்கவாசல்|விழா|கொடியேற்ற"), None),
 ("temple", "temple", "கோவில், வழிபாடு", (r"கோவில்|கோயில்|ஆலய|பூஜை|வழிபாடு|அபிஷேக|தரிசன|பக்தர்|சுவாமி|அம்மன்|சஷ்டி|ஏகாதசி|பவுர்ணமி|அமாவாசை|பிரதோஷ|ஜெயந்தி|கும்பாபிஷேக|குடமுழுக்கு|தேவாலய|கிறிஸ்துமஸ்|மார்கழி|திருவிழா|தேரோட்ட|சொர்க்கவாசல்|உற்சவ|தீபம்",), None),
 ("market_price", "market", "விலை, ஏலம், சந்தை", (r"விலை|ஏலம்|சந்தை|உழவர்|கொள்முதல்|வரத்து|டன்\s|கிலோ",), None),
 ("crop", "agri", "விவசாயம், பயிர்", (r"விவசாய|பயிர்|நெல்|சாகுபடி|வாழை|தென்னை|மஞ்சள்|கரும்பு|மரவள்ளி|வேளாண்|உழவ|விதை|அறுவடை|தோட்டக்கலை|~மா\s|பருத்தி|மக்காச்சோள|உரம்",), None),
 ("livestock", "agri", "கால்நடை, கோழி, பால்", (r"கால்நடை|~மாடு|~பசு|~ஆடு|~கோழி|முட்டை|~பால்\s|ஆவின்|பன்றி|~மீன்",), None),
 ("fee", "civic", "கட்டணம், வரி உயர்வு", (r"கட்டண|வரி\s?(?:உயர்வு|பாக்கி|வசூல்)|சொத்து\s?வரி|மின்\s?கட்டண",), None),
 ("politics", "politics", "அரசியல்", (r"திமுக|அதிமுக|தவெக|பாஜக|பாமக|நாதக|விசிக|மதிமுக|தேமுதிக|அமமுக|காங்கிரஸ|கம்யூனிஸ்ட|மார்க்சிஸ்ட|தி\.?மு\.?க|பா\.?ஜ\.?க|பாஜ|~கட்சி|தேர்தல|வேட்பாளர|பிரசார|பிரச்சார|கூட்டணி|பொதுக்குழு|பொதுக்கூட்டம்|சட்டசபை|சட்டப்பேரவை|எதிர்க்கட்சி|ஸ்டாலின்|உதயநிதி|எடப்பாடி\s?பழனி|பழனிசாமி|அண்ணாமலை(?!யார்)|சீமான்|மோடி|அமித்",), None),
 ("minister", "government", "முதல்வர், அமைச்சர்", (r"முதல்வர்|முதல்-அமைச்சர்|முதலமைச்சர்|அமைச்சர்|எம்\.?எல்\.?ஏ|எம்\.?பி\b|எம்பி|மேயர்|கவர்னர்|ஆளுநர்",), None),
 ("school_college", "education", "பள்ளி, கல்லூரி", (r"பள்ளி(?![஀-௿]*பாளைய)|கல்லூரி|மாணவ|ஆசிரியர்|பல்கலை",), None),
 ("sports", "event", "விளையாட்டு", (r"விளையாட்டு|கிரிக்கெட்|கபடி|வாலிபால்|கால்பந்து|தடகள|சாம்பியன்|பதக்கம்|மாரத்தான்|சிலம்ப|கராத்தே|செஸ்|சதுரங்க|கோப்பை|போட்டி",), None),
 ("achievement", "event", "சாதனை, விருது, பாராட்டு", (r"சாதனை|விருது|பாராட்டு|பரிசு|அசத்தல்|கவுரவ|கௌரவ|நேர்மை|ஒப்படைத்த|முதலிடம்|முதல் இடம்",), None),
 ("collector", "government", "கலெக்டர், குறைதீர் கூட்டம்", (r"கலெக்டர்|ஆட்சியர்|குறைதீர்|மனுக்கள்|ஜமாபந்தி|நிர்வாக|கிராம\s?சபை|ஆய்வு",), None),
 ("local_body", "civic", "மாநகராட்சி, நகராட்சி", (r"மாநகராட்சி|நகராட்சி|பேரூராட்சி|ஊராட்சி|பஞ்சாயத்து|சொத்து\s?வரி|~வரி|கவுன்சில|மின்வாரிய|மின்கட்டண|மின்\s?|தெருவிளக்கு",), None),
 ("court_notice", "government", "நீதிமன்றம், வழக்கறிஞர்", (r"நீதிமன்ற|ஐகோர்ட்|கோர்ட்|வக்கீல்|வழக்கறிஞர்|அதாலத்|வழக்கு",), None),
 ("transfer", "government", "நியமனம், இடமாற்றம்", (r"நியமன|பொறுப்பேற்|இடமாற்ற|இடம்\s?மாற்ற|பணி\s?மாறுதல்",), None),
 ("demand", "civic", "மக்கள் கோரிக்கை, அவதி", (r"கோரிக்கை|அவதி|வேண்டுகோள்|புகார்|அபாயம்|வலியுறுத்த|தவிப்பு|சிரமம்|அச்சம்",), None),
 ("heritage", "human", "வரலாறு, தொல்லியல்", (r"வரலாறு|பழமை|கல்வெட்டு|கண்டெடு|தொல்லியல்|நடுகல்|அகழ்",), None),
 ("nature", "human", "பறவை, மரம், வனம்", (r"பறவை|மரக்கன்று|வனத்துறை|~மரம்|~மரங்|~வன",), None),
 ("wedding", "human", "திருமணம், குடும்பம்", (r"திருமண|கல்யாண|ஜோடி|கரம்\s?பிடி",), None),
 ("tourism", "human", "சுற்றுலா, பூங்கா", (r"சுற்றுலா|பூங்கா|அருவி|கண்காட்சி|பயணிகள்|ஏற்காடு|வால்பாறை|கொல்லிமலை|ஊட்டி",), None),
 ("festival_trade", "market", "பண்டிகை விற்பனை, தொழில்", (r"விற்பனை|வியாபார|தொழில்|உற்பத்தி|ஏற்றுமதி|ஜவுளி|பின்னலாடை|நெசவ|விசைத்தறி|ஜி\.?எஸ்\.?டி|வங்கி|முதலீட|ஆர்டர்|நிறுவன|வர்த்தக|தீபாவளி|பொங்கல்|புத்தாண்டு",), None),
 ("meeting", "event", "கூட்டம், மாநாடு", (r"கூட்டம்|மாநாடு|ஆலோசனை|பேரணி",), r"மக்கள்\s?கூட்டம்|கூட்டம்\s?அலைமோ"),
 ("culture", "event", "விழா, நிகழ்ச்சி, சினிமா", (r"விழா|நிகழ்ச்சி|கலை|சினிமா|நடிகர்|நடிகை|படம்|இசை|நாடக|புத்தக|நூல்|கூட்டம்|மாநாடு|விழிப்புணர்வு|பேரணி|கருத்தரங்க|பயிற்சி|முகாம்",), None),
]
GROUPS = {"power_cut": "மின்தடை", "crime_theft": "திருட்டு", "crime_violence": "கொலை, தாக்குதல்", "crime_fraud": "மோசடி", "crime_vice": "போதை, மது, சூது, கடத்தல்",
          "crime_person": "பாலியல், மிரட்டல்", "crime_other": "பிற குற்றம்", "accident_road": "சாலை விபத்து", "accident_death": "நீர், மின்சாரம், ரயில்",
          "accident_other": "தீ, இடிவு, விழுதல்", "death": "உயிரிழப்பு", "animal": "விலங்குகள்", "weather": "வானிலை", "civic": "மக்கள் பிரச்சனை",
          "transport": "போக்குவரத்து", "welfare": "நலத்திட்டம்", "jobs": "வேலைவாய்ப்பு", "education": "கல்வி", "health": "சுகாதாரம்", "agri": "விவசாயம்",
          "market": "விலை, தொழில்", "temple": "கோவில்", "event": "நிகழ்ச்சி", "protest": "போராட்டம்", "politics": "அரசியல்", "government": "அரசு", "human": "பொது", "other": "பொது"}


def _re(p):      # "போதைப்?" = with or without the whole letter ப், not only its dot
    return re.compile(re.sub("([\u0b95-\u0bb9])\u0bcd\\?", "(?:\\1\u0bcd)?", p.replace("~", r"(?<![\u0b80-\u0bff])")), re.I) if p else None


_KINDS = [(k, tuple(_re(x) for x in need), _re(no)) for k, _, _, need, no in KINDS]
GROUP = {**{k: g for k, g, *_ in KINDS}, "other": "other"}
NAME = {**{k: n for k, _, n, *_ in KINDS}, "other": "பிற செய்தி"}


def norm(t):
    """one spelling: Dinamani types ர் as ா் and splits ொ / ோ"""
    s = str(t or "").replace("\u0bbe\u0bcd", "ர்").replace("\u0bc6\u0bbe", "\u0bca").replace("\u0bc7\u0bbe", "\u0bcb").replace("\u200c", "")
    return re.sub(r"\s+", " ", s).strip()


@functools.lru_cache(maxsize=40000)
def _kind(h):
    for k, need, no in _KINDS:
        if all(x.search(h) for x in need) and not (no and no.search(h)):
            return k
    return "other"


def kind(head, more=()):
    """the fine news type of a headline; more = the types this page has found by itself (see grow)"""
    h = norm(str(head or "").strip().split("\n")[0])
    k = _kind(h)
    if more and k != "power_cut":
        w = set(words(h))
        for m in more:
            if m["of"] == k and m["word"] in w:
                return m["id"]
    return k


def name(k, more=()):
    return next((m["name"] for m in more or () if m["id"] == k), NAME.get(k, k))


def words(t):
    """6-letter stems of the Tamil words, once each (as sharedscore.words); a cake or a ribbon that is cut is no stabbing"""
    return sorted({w[:6] for w in re.findall(r"[\u0b80-\u0bff]{3,}", re.sub(r"(கேக்|ரிப்பன்)\s?வெட்[\u0b80-\u0bff]*", r"\1", norm(t)))})


# ---------------------------------------------------------------- learning
def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def _when(t):
    d = datetime.datetime.fromisoformat(str(t).replace("Z", "+00:00").replace("+0000", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def _read(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:
        return {}


def grown(age_h):
    """the share of its seventh day's views a post has at this age"""
    if age_h >= GROWN[-1][0]:
        return 1.0
    for (a, x), (b, y) in zip(GROWN, GROWN[1:]):
        if age_h <= b:
            return x + (y - x) * max(0.0, age_h - a) / (b - a)
    return 1.0


def posts(hist, page, now):
    """the page's measured news, oldest first: [{t, head, kind, v (views on the seventh day, as a reel), y (log of v / the usual views around it)}]"""
    out = []
    for r in (hist or {}).values():
        try:
            head, v = str(r.get("caption") or "").split("\n")[0].strip(), float(r.get("views") or 0)
            if r.get("page") != page or v <= 0 or not head or NOT_NEWS.search(head):
                continue
            t = _when(r["t"])
            age = ((_when(r["read"]) if r.get("read") else now) - t).total_seconds() / 3600
            if t > now or age < MIN_AGE_H:
                continue
            out.append({"t": t, "head": head, "kind": kind(head), "v": v / grown(age) / (POSTER if r.get("type") == "FEED" else 1.0)})
        except Exception:
            continue
    out.sort(key=lambda p: p["t"])
    for i, p in enumerate(out):
        near = [q["v"] for q in out[max(0, i - 30):i + 31]]
        p["y"] = max(-2.0, min(3.5, math.log(p["v"] / statistics.median(near))))
    return out


def sums(rows, now):
    """{type: [weight, weight x y, number of posts]}; a post's weight halves in HALF_LIFE_D days"""
    out = {}
    for p in rows:
        w, s = .5 ** ((now - p["t"]).total_seconds() / 86400 / HALF_LIFE_D), out.setdefault(p["kind"], [0.0, 0.0, 0])
        s[0] += w
        s[1] += w * p["y"]
        s[2] += 1
    return {k: [round(a, 4), round(b, 4), n] for k, (a, b, n) in out.items()}


def _lean(s, to, k):
    return (s[1] + to * k) / (s[0] + k)


def _groups(kinds):
    """(the average of all, {group: [weight, weight x y, posts]})"""
    grp = {}
    for k, s in kinds.items():
        g = grp.setdefault(GROUP.get(k, "other"), [0.0, 0.0, 0])
        for i in range(3):
            g[i] += s[i]
    return sum(s[1] for s in kinds.values()) / (sum(s[0] for s in kinds.values()) or 1), grp


def fade(n):
    """what the other pages still count for a type (or a word) this page has n posts of: 1 with none, 0 from FADE_N posts on"""
    return max(0.0, 1 - n / FADE_N)


def own_sums(rows, now, key):
    """{type or group: [weight, weight x y, posts]} of this page's posts: the newest weigh most (by days and by the newer posts of the same type), and one viral post
    counts at most 2.7 times the next best one of its type"""
    by, out = {}, {}
    for p in rows:
        by.setdefault(key(p), []).append(((now - p["t"]).total_seconds() / 86400, p["y"]))
    for k, v in by.items():
        v.sort()
        best = sorted((y for _, y in v), reverse=True)
        most = max(.2, (best[1] if len(best) > 1 else 0.0) + CAP)
        w = [.5 ** (age / HALF_LIFE_D) * .5 ** (i / NEWER) for i, (age, _) in enumerate(v)]
        out[k] = [round(sum(w), 4), round(sum(a * min(y, most) for a, (_, y) in zip(w, v)), 4), len(v)]
    return out


def group_of(k, more=()):
    return GROUP.get(next((m["of"] for m in more or () if m["id"] == k), k), "other")


def effects(rows, others, now, more=()):
    """{type: (how much more (+) or less (-) than usual it is watched on THIS page, as a logarithm; its posts here; the part of this that the page's own posts of the type
    and of its group decide)}. Owner 2 Jan 2027: every page has its own scoring. Four fresh posts of a type weigh more than half. They lean on the page's own group (theft, violence, road accident ...); a type with fewer than MIN_TYPE posts here takes the score of that group. The other pages are only a weak start
    value (half of what they say, gone at FADE_N posts)"""
    kinds, groups = own_sums(rows, now, lambda p: p["kind"]), own_sums(rows, now, lambda p: group_of(p["kind"], more))
    total = sums([dict(p, kind="all") for p in rows], now).get("all") or [0.0, 0.0, 0]
    mu = total[1] / (total[0] or 1)
    mu2, grp2 = _groups(others)
    far = {g: _lean(grp2.get(g, (0, 0, 0)), mu2, K_GROUP) if others else 0.0 for g in set(GROUP.values())}
    near = {g: _lean(groups.get(g, (0, 0, 0)), mu + (WEAK * fade(groups.get(g, (0, 0, 0))[2]) * (far[g] - mu2) if others else 0.0), K_OWN) for g in far}

    def of(k, start, g):
        s, w = kinds.get(k, (0, 0, 0)), groups.get(g, (0, 0, 0))[0]
        here = w / (w + K_OWN)
        return (_lean(s, start, K_OWN), s[2], 1 - (1 - here) * K_OWN / (s[0] + K_OWN)) if s[2] >= MIN_TYPE else (start, s[2], here)
    out = {}
    for k, g in GROUP.items():
        start = near[g]
        if k in others:
            start += WEAK * fade(kinds.get(k, (0, 0, 0))[2]) * (_lean(others[k], far[g], K_KIND) - far[g])
        out[k] = of(k, start, g)
    for m in more or ():      # a type found by the page itself leans on the type it came from
        out[m["id"]] = of(m["id"], out[m["of"]][0], GROUP.get(m["of"], "other"))
    return out


# ---------------------------------------------------------------- new types by themselves
def _place(w):
    try:
        import allnews
        return allnews.has_place(w) or any(w[:5] == x[:5] for x in allnews.TN_DISTRICTS)
    except Exception:
        return False


def _forms(heads, stem):
    """the commonest full word of a 6-letter stem"""
    n = {}
    for h in heads:
        for w in re.findall(r"[\u0b80-\u0bff]{3,}", h):
            if w[:6] == stem:
                n[w] = n.get(w, 0) + 1
    return max(sorted(n), key=n.get) if n else stem


def grow(rows, now, last=(), loose=()):
    """new types from the page's own news (by rule, no AI), [{"id", "of", "word", "name", "since", "n"}]:
      1. a word that comes back in the news no type fits (NEW_MIN news on NEW_DAYS different days in 120 days, at least NEW_POSTS of them posted) and is not at home
         in the other types becomes a type of its own, at most NEW_MAX on the page. loose = [(day, headline)] of such news that was found but not posted;
      2. a type with many posts is split by a word when its posts with and without that word are watched clearly differently (SPLIT_MIN posts on both sides,
         SPLIT_DIFF apart and far outside chance), at most SPLIT_MAX on the page.
    A type found earlier stays as long as it has nearly the posts for it, so the table does not jump. Place names and filler words never make a type."""
    rows = [dict(r, base=kind(r["head"]), w=set(words(r["head"]))) for r in rows if (now - r["t"]).days < GROW_DAYS]
    had = {(m["of"], m["word"]): m for m in last or ()}
    total = {}
    for r in rows:
        for w in r["w"]:
            total[w] = total.get(w, 0) + 1
    today, out = now.astimezone(IST).date().isoformat(), []

    def add(of, w, heads, n):
        label = _forms([norm(h) for h in heads], w)
        out.append({"id": ("new" if of == "other" else of) + ":" + w, "of": of, "word": w, "name": label if of == "other" else f"{NAME[of]}: {label}",
                    "since": (had.get((of, w)) or {}).get("since") or today, "n": n})

    left = [(r["t"].astimezone(IST).date().isoformat(), r["head"], r["w"], True) for r in rows if r["base"] == "other"]
    known = {norm(h) for _, h, _, _ in left}
    left += [(d, h, set(words(h)), False) for d, h in loose or () if norm(h) not in known]
    while len(out) < NEW_MAX:
        best = None
        for w in {w for x in left for w in x[2]}:
            rs, old = [x for x in left if w in x[2]], ("other", w) in had
            mine = sum(x[3] for x in rs)
            if len(rs) < NEW_MIN - 2 * old or mine < NEW_POSTS - old or len({x[0] for x in rs}) < NEW_DAYS - old or mine < .5 * total.get(w, 0):
                continue
            if FILLER.search(w) or _place(_forms([norm(x[1]) for x in rs], w)):
                continue
            key = (len(rs) + 3 * old, w)
            if best is None or key > best[0]:
                best = (key, w, rs)
        if not best:
            break
        add("other", best[1], [x[1] for x in best[2]], sum(x[3] for x in best[2]))
        left = [x for x in left if best[1] not in x[2]]
    splits = []
    for k in sorted({r["base"] for r in rows} - {"other", "power_cut"}):
        rs = [r for r in rows if r["base"] == k]
        if len(rs) < 2 * SPLIT_MIN:
            continue
        best = None
        for w in {w for r in rs for w in r["w"]}:
            a, b = [r["y"] for r in rs if w in r["w"]], [r["y"] for r in rs if w not in r["w"]]
            old = (k, w) in had
            if min(len(a), len(b)) < SPLIT_MIN - 2 * old or FILLER.search(w):
                continue
            d = statistics.mean(a) - statistics.mean(b)
            sd = math.sqrt((statistics.pvariance(a) * len(a) + statistics.pvariance(b) * len(b)) / (len(a) + len(b) - 2)) or 1e-6
            t = abs(d) / (sd * math.sqrt(1 / len(a) + 1 / len(b)))
            if abs(d) < SPLIT_DIFF - .1 * old or t < SPLIT_T - old or _place(_forms([norm(r["head"]) for r in rs], w)):
                continue
            if best is None or (t + old, w) > best[:2]:
                best = (t + old, w, k, [r["head"] for r in rs if w in r["w"]])
        if best:
            splits.append(best)
    for _, w, k, heads in sorted(splits, reverse=True)[:SPLIT_MAX]:
        add(k, w, heads, len(heads))
    return out


def own_words(rows, now, start):
    """{word: what it adds on this page}: learned from the page's own headlines; the value of the other pages is only the start of a word with few posts here"""
    import sharedscore
    rs = [(norm(x["head"]), min(3.0, x["y"]), x["kind"]) for x in rows if (now - x["t"]).days < OWN_WORD_DAYS]
    n = {}
    for h, _, _ in rs:
        for w in words(h):
            n[w] = n.get(w, 0) + 1
    first = {w: v * fade(n.get(w, 0)) for w, v in (start or {}).items()}
    kinds_ = {h: k for h, _, k in rs}
    fit = sharedscore.fit([(h, y - sum(first.get(w, 0.0) for w in words(h))) for h, y, _ in rs], lambda h: kinds_.get(h, "other"), lam=WORD_LAM) if len(rs) >= 100 else {"words": {}}
    out = {w: first.get(w, 0.0) + fit["words"].get(w, 0.0) for w in {*first, *fit["words"]}}
    return {w: round(v, 3) for w, v in sorted(out.items()) if abs(v) >= .01}


def points(effect):
    return int(max(1, min(99, round(50 + PER_LOG * effect))))


def _off():
    return {str(p) for p in (_read(ROOT / "poster" / "pages_off.json") or {})} if (ROOT / "poster" / "pages_off.json").exists() else set()


def _bar(days, today):
    """the score of the BAR_NTH best news on a rather quiet day of the last two weeks (three days of ten had fewer good news), so that a page still reaches about 15 posts"""
    tops = sorted((t[BAR_NTH - 1] if len(t) >= BAR_NTH else BAR_LOW) for t in [v for d, v in sorted(days.items()) if d < today][-BAR_DAYS:])
    return int(max(BAR_LOW, min(BAR_HIGH, tops[int(.3 * len(tops))]))) if len(tops) >= 3 else BAR_LOW


def build(page, hist, others, now, last=None, found=None):
    """the block of one page that is saved, None with too little data. others = {"at", "pages": {page: {"n", "kinds"}}, "words"} (see wider)"""
    mine, old = posts(hist, page, now), last or {}
    rest = {p: v for p, v in (others.get("pages") or {}).items() if p != page}
    if len(mine) < MIN_OWN or len(mine) + sum(v["n"] for v in rest.values()) < MIN_POSTS:
        return None
    far = {}
    for v in rest.values():
        for k, s in v["kinds"].items():
            t = far.setdefault(k, [0.0, 0.0, 0])
            far[k] = [round(a + b, 4) for a, b in zip(t, s)]
    loose = dict(old.get("loose") or {})
    for v in (found or {}).values():
        if kind(v.get("t")) == "other":
            loose[norm(v["t"])[:160]] = str(v.get("at") or "")[:10]
    day = now.astimezone(IST).date()
    loose = dict(sorted(((h, d) for h, d in loose.items() if d >= (day - datetime.timedelta(days=45)).isoformat()), key=lambda x: (x[1], x[0]))[-300:])
    more = grow(mine, now, old.get("more"), [(d, h) for h, d in loose.items()])
    for p in mine:
        p["kind"] = kind(p["head"], more)
    found_ = effects(mine, far, now, more)
    eff = {k: v[0] for k, v in found_.items()}
    usual = statistics.median([p["v"] for p in mine if (now - p["t"]).days < 30] or [p["v"] for p in mine])
    kinds = {k: {"score": points(e), "views": round(usual * math.exp(e)), "n": n, "own": round(100 * part)} for k, (e, n, part) in found_.items()}
    kinds["power_cut"]["score"] = 100
    for i, k in enumerate(sorted((k for k, v in kinds.items() if v["n"] >= MIN_TYPE or k == "power_cut"), key=lambda k: (k != "power_cut", -eff[k], k)), 1):
        kinds[k]["rank"] = i      # a type without a rank has only a start value: its group on this page
    today, log_ = day.isoformat(), dict(old.get("log") or {})
    log_[today] = {k: v["score"] for k, v in kinds.items()}
    unsorted = {}
    for h in [p["head"] for p in mine if p["kind"] == "other" and (now - p["t"]).days < GROW_DAYS] + list(loose):
        for w in words(h):
            if not FILLER.search(w):
                unsorted.setdefault(w, set()).add(norm(h))
    top = [(n, w) for n, w in sorted(((len(v), w) for w, v in unsorted.items() if len(v) >= 2), reverse=True) if not _place(_forms(sorted(unsorted[w]), w))][:12]
    d = {"updated": now.isoformat(timespec="minutes"), "page": page, "usual": round(usual), "posts": len(mine), "kinds": kinds, "more": more, "loose": loose,
         "unsorted": {_forms(sorted(unsorted[w]), w): n for n, w in top}, "words": own_words(mine, now, others.get("words")), "log": dict(sorted(log_.items())[-BAR_DAYS:])}
    days = dict(old.get("days") or {})
    for dd, v in found_days(found, d).items():
        if dd >= today or dd not in days or len(v) > len(days[dd]):
            days[dd] = v
    d["days"] = dict(sorted(days.items())[-BAR_DAYS - 1:])
    d["bar"] = _bar(d["days"], today)
    return d


def found_days(found, data):
    """{day: the 25 best scores of the news found that day} from research_free/archive/day_list.json: one event counts once (several papers tell it), power cuts
    and what is never posted left out"""
    import samenews
    out, seen = {}, {}
    for v in (found or {}).values():
        try:
            day, w, r, e = str(v["at"])[:10], set(words(v.get("t"))), rate(v.get("t"), "", data), {"t": v["t"], "e": v.get("e") or {}}
            if r["kind"] == "power_cut" or blocked(v.get("t")):
                continue
            if any((len(w & x) >= 3 and len(w & x) >= .5 * min(len(w), len(x))) or samenews.same(y, e) for x, y in seen.setdefault(day, [])):
                continue
            seen[day].append((w, e))
            out.setdefault(day, []).append(r["score"])
        except Exception:
            continue
    return {d: sorted(v, reverse=True)[:25] for d, v in out.items()}


def blocked(head):
    """political news: never posted by itself (topicmix, Instagram's check for India)"""
    try:
        import topicmix
        return topicmix.dropped(head)
    except Exception:
        return False


def wider(main, hist, now, get):
    """the start values of a page with few posts of its own: what each active page's posts say of every type, and the headline words of all of them"""
    import sharedscore
    pages, rows, off = {}, [], _off()
    for repo, page in REPOS.items():
        if page != main and page in off:
            continue
        try:
            p = posts(hist if page == main else get(repo), page, now)
        except Exception as e:
            print("news score:", repo, "not read:", type(e).__name__, flush=True)
            continue
        rows += [(norm(x["head"]), min(3.0, x["y"])) for x in p if (now - x["t"]).days < WORD_DAYS]
        pages[page] = {"n": len(p), "kinds": sums(p, now)}
    fit = sharedscore.fit(rows, kind) if len(rows) >= 300 else {"words": {}}
    return {"at": now.isoformat(timespec="minutes"), "pages": pages, "words": {k: v for k, v in sorted(fit["words"].items()) if abs(v) >= .01}}


def _fetch(repo):
    import requests
    from sys import path as _path      # noqa: E402
    _path.append(str(ROOT / "poster"))
    import safeerr      # noqa: E402,F401 - errors without the token (public logs)
    r = requests.get(RAW.format(repo), timeout=40)
    r.raise_for_status()
    return r.json()


def file_of(page, ext="json"):
    return DIR / f"type_score_{page}.{ext}"


GROUP_TA = {"crime_theft": "திருட்டு", "crime_violence": "கொலை, தாக்குதல்", "crime_person": "நபருக்கு எதிரான குற்றம்", "crime_fraud": "மோசடி", "crime_vice": "போதை, மது, கடத்தல்", "crime_other": "பிற குற்றம்",
            "accident_road": "சாலை விபத்து", "accident_death": "விபத்து மரணம்", "accident_other": "பிற விபத்து", "death": "உயிரிழப்பு", "animal": "விலங்கு", "weather": "வானிலை", "civic": "ஊர்ப் பிரச்சினை",
            "transport": "போக்குவரத்து", "welfare": "நலத்திட்டம்", "jobs": "வேலை, பயிற்சி", "education": "கல்வி", "health": "மருத்துவம்", "market": "விலை, சந்தை", "event": "கூட்டம், நிகழ்ச்சி",
            "human": "மனிதநேயம்", "other": "பிற", "power_cut": "மின்தடை",
            "protest": "போராட்டம்", "agri": "விவசாயம்", "politics": "அரசியல்", "temple": "கோவில்", "government": "அரசு அலுவலகம்"}


def table(d):
    """one page's scores as a table to read by hand, best first"""
    past = [v for k, v in sorted((d.get("log") or {}).items()) if k < str(d["updated"])[:10]]
    week = past[-7] if len(past) >= 7 else (past[0] if past else {})
    more = {m["id"]: m for m in d.get("more") or ()}
    title = lambda k: name(k, d.get("more")) + (f" (NEW, found {more[k]['since']})" if k in more else "")      # noqa: E731
    out = [f"# News score: {d['page']}", "", f"Updated {d['updated'][:16]} (UTC). Learned from {d['posts']:,} posts of this page. Usual views of a news here: {d['usual']:,}.",
           f"A news needs {d['bar']} points to be posted by itself; in the last round of the day the next best ones fill the places that are still free, the others go to the 4 PM mail.",
           "The score changes by itself with the views of this page (research_free/typescore.py). Political news is scored too, but never posted by itself (Instagram may block it in India).", "",
           "| Rank | News type | Score | A week ago | Typical views | Posts here | Decided by this page's own posts |", "|---:|---|---:|---:|---:|---:|---:|"]
    for k, v in sorted(((k, v) for k, v in d["kinds"].items() if v.get("rank")), key=lambda x: x[1]["rank"]):
        out.append(f"| {v['rank']} | {title(k)} | {v['score']} | {week.get(k, '')} | {v['views']:,} | {v['n']} | {'fixed' if k == 'power_cut' else str(v['own']) + ' %'} |")
    rest = sorted((-v["score"], k) for k, v in d["kinds"].items() if not v.get("rank"))
    if rest:
        out += ["", f"Start values: fewer than {MIN_TYPE} posts of the type on this page, so it takes the score of its group here until the page has its own posts.", "",
                "| News type | Start value | Group | Posts here | Decided by this page's own posts |", "|---|---:|---|---:|---:|"]
        out += [f"| {title(k)} | {-s} | {GROUP_TA.get(group_of(k, d.get('more')), '')} | {d['kinds'][k]['n']} | {d['kinds'][k]['own']} % |" for s, k in rest]
    if d.get("unsorted"):
        out += ["", "News that fits no type yet, its commonest words (a word that keeps coming becomes a type of its own): " + ", ".join(f"{w} {n}" for w, n in d["unsorted"].items())]
    return "\n".join(out) + "\n"


def _save(d):
    f = file_of(d["page"])
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    os.replace(tmp, f)
    file_of(d["page"], "md").write_text(table(d), encoding="utf-8")


def update(now=None, get=None, found=None):
    """called by poster/insights.py after the history is saved: every page of this repository gets its own scores. Never raises; on any fault the last file stays."""
    if os.environ.get("SHARED_SCORE_OFF") == "1":      # the tests: no download and no change to the real file
        return False
    try:
        import sharedscore
        now, hist = now or _now(), _read(OWN)
        main = sharedscore.own_page(hist)
        if not main:
            return False
        last = _read(file_of(main))
        others, got = last.get("others") or {}, None
        try:
            fresh = bool(others.get("words")) and (now - _when(others["at"])).total_seconds() < REFRESH_H * 3600
        except Exception:
            fresh = False
        if not fresh:
            got = wider(main, hist, now, get or _fetch)
            count = lambda o: sum(v["n"] for v in (o.get("pages") or {}).values())      # noqa: E731
            others = got if count(got) >= .5 * count(others) or not others.get("words") else others      # most pages could not be read: the last ones stay
        found = _read(FOUND) if found is None else found
        counts = {}
        for r in hist.values():
            counts[r.get("page")] = counts.get(r.get("page"), 0) + 1
        done = False
        for page in [main] + sorted(p for p, n in counts.items() if p and p != main and n >= MIN_OWN):
            d = build(page, hist, others, now, last if page == main else _read(file_of(page)), found if page == main else None)
            if not d:
                print(f"news score {page}: too little data, the last file stays", flush=True)
                continue
            if page == main:
                d["others"], done = others, True
            else:      # the news is chosen for the main page only: a small file and a table for the others
                d.pop("words")
            _save(d)
            best = sorted(((k, v) for k, v in d["kinds"].items() if v.get("rank")), key=lambda x: x[1]["rank"])[:6]
            print(f"news score {page}: {d['posts']} posts, bar {d['bar']}, {len(d['more'])} types of its own; best " + ", ".join(f"{k} {v['score']}" for k, v in best), flush=True)
        _DATA.clear()
        return done
    except Exception as e:
        print("news score not updated, the last file stays:", type(e).__name__, str(e)[:120], flush=True)
        return False


# ---------------------------------------------------------------- use
def usable(d, now=None):
    try:
        return bool(d.get("kinds")) and ((now or _now()) - _when(d["updated"])).total_seconds() < STALE_D * 86400
    except Exception:
        return False


def load():
    """the saved scores of this repository's main page, {} when switched off, missing or too old (then the earlier score is used)"""
    if os.environ.get("SHARED_SCORE_OFF") == "1":
        return {}
    if "d" not in _DATA:
        c = (_read(ROOT / "poster" / "config.json").get("type_score") or {})
        d = next((x for x in (_read(file_of(p)) for p in REPOS.values() if file_of(p).exists()) if x), {}) if c.get("on") is True else {}
        _DATA["d"] = d if usable(d) else {}
    return _DATA["d"]


def on():
    return bool(load())


def rate(head, text="", data=None):
    """{"kind", "name", "type" (1-100), "head" (points of the headline), "score" (1-100), "order" (the exact value to sort by)} of a news; None while there is no
    usable score. text = the first lines of the article, when known"""
    d = load() if data is None else data
    if not d or not str(head or "").strip():
        return None
    k = kind(head, d.get("more") or ())
    if k == "power_cut":
        return {"kind": k, "name": name(k), "type": 100, "head": 0, "score": 100, "order": 1000.0}
    w = d.get("words") or {}
    own = sum(w.get(x, 0.0) for x in words(str(head).strip().split("\n")[0]))
    body = str(text or "").strip()[:220]
    extra = .6 * own + .3 * sum(w.get(x, 0.0) for x in words(body)) if body else own
    h = max(-HEAD_MAX, min(HEAD_MAX, PER_LOG * extra))
    t = (d["kinds"].get(k) or d["kinds"].get("other") or {}).get("score", 50)
    return {"kind": k, "name": name(k, d.get("more")), "type": t, "head": round(h), "score": int(max(1, min(99, round(t + h)))), "order": round(t + h, 2)}


def bar(data=None):
    d = load() if data is None else data
    return int(d.get("bar") or BAR_LOW) if d else 0


def note(items, file=None):
    """writes beside the news of research_free/archive/day_list.json what the 4 PM mail shows: k (type), sc (score) and w (why it was not written or posted).
    items = [{"url", "title", "why" (may be missing)}]. Never raises"""
    try:
        import daylist
        f = pathlib.Path(file or FOUND)
        d = _read(f)
        for it in items or []:
            v = d.get(daylist.key_of(it.get("url")))
            if not v:
                continue
            r = rate(it.get("title") or v.get("t"), it.get("summary") or "")
            if r:
                v.update(k=r["kind"], n=r["name"], sc=r["score"])
            if it.get("why") is not None:
                v["w"] = str(it["why"])[:120]
                if not it["why"]:
                    v.pop("w")
        f.write_text(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        return True
    except Exception as e:
        print("the reasons were not saved in the day's list:", str(e)[:120], flush=True)
        return False
