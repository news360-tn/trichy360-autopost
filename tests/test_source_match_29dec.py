"""29 Dec 2026: one week of posts (1,068) compared with their articles. Every case here is a real post of that week (research_free/sourcematch.py,
daynote.base, viral.TOPICS)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import daynote  # noqa: E402
import run  # noqa: E402
import sourcematch as S  # noqa: E402
import validate as V  # noqa: E402
import viral  # noqa: E402

FILL = " இந்தச் சம்பவம் குறித்து அப்பகுதி மக்கள் அதிகாரிகளிடம் தகவல் தெரிவித்தனர். சம்பவ இடத்திற்கு அதிகாரிகள் நேரில் வந்து பார்வையிட்டு, பொதுமக்களிடம் விவரங்களைக் கேட்டறிந்தனர். அங்கு கூடியிருந்தவர்களை அமைதிப்படுத்தி அனுப்பி வைத்தனர்."
DML = "https://www.dinamalar.com/news/tamil-nadu-district-news-salem/x/1"


def draft(head="", voice="", caption="", **spec):
    return {"tamil_headline": head, "reel_script": voice, "caption": caption, "slides_spec": spec, "category": ""}


# ---- the day the paper's day words are counted from
@pytest.mark.parametrize("published,text,day", [
    ("2026-12-28T19:02:00+05:30", "நேற்று கலெக்டர் அலுவலகத்தில் நடந்த குறைதீர் கூட்டத்தில் மனு அளித்தனர்.", "2026-12-29"),      # the Monday meeting of the 28th
    ("2026-12-24T23:38:00+05:30", "இன்று கிறிஸ்துமஸ். நாளை மற்றும் நாளை மறுதினம் விடுமுறை.", "2026-12-25"),
    ("2026-12-28T20:52:00+05:30", "பொது மேலாளர் நேற்று ஆய்வு செய்தார். இன்று (டிச.,28) பணிகள் நடந்தன.", "2026-12-29"),
    ("2026-12-23T18:16:00+05:30", "இன்று (டிச.,23) குழாய் உடைந்தது. இன்று காலை 10:30 மணிக்கு சரி செய்யப்பட்டது.", "2026-12-23"),
    ("2026-12-25T07:11:00+05:30", "ஆருத்ரா தரிசன விழா நேற்று நடந்தது.", "2026-12-25"),
    ("2026-12-24T20:28:00+05:30", "நேற்று (டிச.,23) மாலை இந்த சம்பவம் நடந்தது.", "2026-12-24"),
    ("2026-12-28T17:14:00+05:30", "இதனை கண்டித்து நேற்று மக்கள் ஆர்ப்பாட்டம் நடத்தினர்.", None)])
def test_an_evening_upload_is_tomorrows_paper(published, text, day):
    b = daynote.base({"url": DML, "title": "", "text": text, "published": published})
    assert (str(V._pub(b)) if b else None) == day


def test_other_sites_and_power_cuts_keep_their_day():
    p = "2026-12-28T20:34:00+05:30"
    assert daynote.base({"url": "https://www.maalaimalar.com/a", "text": "நேற்று மாலை நடந்தது.", "published": p}) == p
    assert daynote.base({"url": DML, "title": "நாளை மின் தடை", "text": "நாளை மின் தடை.", "published": p}) == p


def test_the_writer_is_told_the_dates():
    a = {"url": DML, "title": "", "text": "ரவி, நேற்று உயிரிழந்தார்.", "published": "2026-12-28T20:34:00+05:30"}
    assert "நேற்று = டிசம்பர் 28" in daynote.day_lines(a)
    assert "never guess" in daynote.day_lines(dict(a, published="2026-12-28T17:20:00+05:30"))
    assert daynote.day_lines(dict(a, text="ரவி உயிரிழந்தார்.")) == ""
    assert "டிசம்பர் 28" in run.prompt(dict(a, title="x"), "Monday")


def test_a_date_one_day_early_is_put_right():      # Salem RN-1117
    a = {"url": DML, "title": "", "text": "சிகிச்சை பெற்று வந்த ரவி, நேற்று உயிரிழந்தார்." + FILL, "published": "2026-12-28T20:34:00+05:30"}
    d = S.put_right(draft("தலைவாசல் அருகே மகன் கைது", "ரவி டிசம்பர் 27ஆம் தேதி உயிரிழந்தார்.", "டிசம்பர் 27 காலை"), a)
    assert d["reel_script"] == "ரவி டிசம்பர் 28ஆம் தேதி உயிரிழந்தார்." and d["caption"] == "டிசம்பர் 28 காலை"
    b = dict(a, text="கடந்த 27ம் தேதி மோதல் நடந்தது. ரவி, நேற்று உயிரிழந்தார்." + FILL)      # the article prints the 27th itself
    assert "27ஆம்" in S.put_right(draft("x", "டிசம்பர் 27ஆம் தேதி மோதல் நடந்தது."), b)["reel_script"]


def test_an_evening_date_is_not_called_invented():
    text = "ரவி, நேற்று உயிரிழந்தார்."
    assert daynote.date_number("28", "ரவி டிசம்பர் 28ஆம் தேதி உயிரிழந்தார்.", text, "2026-12-28T20:34:00+05:30")


# ---- day words and doubled dates
def test_day_words_never_stay():
    d = S.repair(draft("x", "அய்யர்மலையில் விழா நேற்று நடைபெற்றது. அவர் நேற்றைய அதிகாலை சென்றார்.", "🕘 நேரம்: நேற்று முன்தினம் இரவு 11 மணி"), published="2026-12-25T07:11:00+05:30")
    assert d["reel_script"] == "அய்யர்மலையில் விழா டிசம்பர் 24ஆம் தேதி நடைபெற்றது. அவர் டிசம்பர் 24ஆம் தேதி அதிகாலை சென்றார்."
    assert d["caption"] == "🕘 நேரம்: டிசம்பர் 23 இரவு 11 மணி"
    d = S.repair(draft("x", "இந்நிகழ்ச்சி நேற்று நடந்தது.", "🗓️ நாள்: நேற்று\nவிவரம்"), published="")      # the day is not known: no date is guessed
    assert d["reel_script"] == "இந்நிகழ்ச்சி நடந்தது." and "நேற்று" not in d["caption"] and "டிசம்பர்" not in d["caption"]


@pytest.mark.parametrize("bad,good", [
    ("டிசம்பர் 25ஆம் தேதி டிசம்பர் 25ஆம் தேதி அதிகாரிகள் அகற்றினர்.", "டிசம்பர் 25ஆம் தேதி அதிகாரிகள் அகற்றினர்."),
    ("டிசம்பர் 28ஆம் தேதி (டிசம்பர் 28) காலை", "டிசம்பர் 28ஆம் தேதி காலை"),
    ("டிசம்பர் 23ஆம் தேதி, டிசம்பர் 23ஆம் தேதி காலை", "டிசம்பர் 23ஆம் தேதி காலை"),
    ("டிசம்பர் 25 முதல் டிசம்பர் 27 வரை", "டிசம்பர் 25 முதல் டிசம்பர் 27 வரை"),
    ("டிசம்பர் 2, டிசம்பர் 25 ஆகிய நாட்கள்", "டிசம்பர் 2, டிசம்பர் 25 ஆகிய நாட்கள்")])
def test_the_same_date_is_said_once(bad, good):
    assert S.one_date(bad) == good


def test_a_printed_date_is_not_doubled():      # 'இன்று (டிச.,25)' became 'டிசம்பர் 25 (டிசம்பர் 25)'
    d = draft("x", "இன்று (டிச.,25) கொண்டாடப்பட்டது.")
    V.repair_day_words(d, "2026-12-25T18:32:00+05:30")
    assert d["reel_script"].count("25") == 1


# ---- sentences and words the article does not have
def test_a_police_case_the_article_does_not_tell():      # Namakkal RN-1557
    a = "பள்ளிப்பாளையம் அருகே சுவரில் டூவீலர் மோதி இளைஞர் உயிரிழந்தார். போலீசார் விசாரிக்கின்றனர்." + FILL
    d = S.repair(draft("x", "பள்ளிப்பாளையம் போலீசார் வழக்குப்பதிவு செய்து விசாரணை நடத்தி வருகின்றனர்."), a)
    assert d["reel_script"] == "பள்ளிப்பாளையம் போலீசார் விசாரணை நடத்தி வருகின்றனர்."
    d = S.repair(draft("x", "போலீசார் வழக்குப்பதிவு செய்து விசாரிக்கின்றனர்."), a.replace("விசாரிக்கின்றனர்", "வழக்கு பதிந்து விசாரிக்கின்றனர்"))
    assert "வழக்குப்பதிவு" in d["reel_script"]


def test_closing_sentences_without_a_fact():
    a = "மாடு கிணற்றில் விழுந்தது. தீயணைப்பு வீரர்கள் மீட்டனர்." + FILL
    v = "மாடு மீட்கப்பட்டது. இந்த வழக்கில் மேலும் விவரங்கள் வெளியாகும்போது தெரிவிக்கப்படும். இந்த சம்பவம் அப்பகுதியில் பெரும் பரபரப்பை ஏற்படுத்தியுள்ளது. மேலும் செய்திகளுக்கு பக்கத்தை பின்தொடருங்கள்."
    assert S.repair(draft("x", v), a)["reel_script"] == "மாடு மீட்கப்பட்டது. மேலும் செய்திகளுக்கு பக்கத்தை பின்தொடருங்கள்."
    keep = "சக மாணவிகள் அதைக் கண்டு அதிர்ச்சியடைந்தனர்."      # tells who found it
    assert S.no_filler(keep, a) == keep
    assert S.no_filler("இச்சம்பவம் பரபரப்பை ஏற்படுத்தியது.", a + " பரபரப்பு ஏற்பட்டது.")      # the article says it
    head = "பயணியர் அதிர்ச்சி: சிறப்பு ரயில் அறிவிப்பு வெளியாகவில்லை"
    assert S.repair(draft(head, "x"), a)["tamil_headline"] == head      # never a headline


@pytest.mark.parametrize("bad,good", [
    ("மேம்பால பணிகள் மீண்டும் துவங்கியது.", "மேம்பால பணிகள் மீண்டும் துவங்கியது"),
    ("காங்கயம் அருகே கடை உரிமையாளர் உயிரிழப்பு: இளைஞர் பலி", "காங்கயம் அருகே கடை உரிமையாளர் உயிரிழப்பு"),
    ("பஸ் மோதி 2 பேர் பலி: டிரைவர் கைது", "பஸ் மோதி 2 பேர் பலி: டிரைவர் கைது"), ("கோவை புதிய எஸ்.பி.", "கோவை புதிய எஸ்.பி.")])
def test_headline(bad, good):
    assert S.headline(bad) == good


def test_the_city_is_spelt_right():      # Madurai 5232, 5052
    assert S.repair(draft("மதுரியில் கஞ்சா பறிமுதல்", "மதுரியில் கஞ்சா"))["tamil_headline"] == "மதுரையில் கஞ்சா பறிமுதல்"


# ---- claims the article does not make: back to the writer
def probs(d, art, title=""):
    return " | ".join(S.problems(d, art, title))


def test_a_release_that_was_none():      # Coimbatore RN-1532
    art = ("கோவை ஐடி பெண் கொலை: கோவா சிறையில் இருந்து சஞ்சய் வெளியேறினார். Sanjay calmly walks out of Goa prison. கைகட்டி சாதுவாக கோவா சிறையில் இருந்து "
           "வெளியே வந்த கொடூரன் சஞ்சய். கோவை போலீசார் அவரை அழைத்துச் சென்றனர்.")
    assert "release" in probs(draft("கொலை வழக்கில் சஞ்சய் கோவா சிறையில் இருந்து விடுதலை", "சஞ்சய் விடுதலை செய்யப்பட்டார்."), art)
    assert not probs(draft("சஞ்சய் கோவா சிறையில் இருந்து கோவைக்கு அழைத்து வரப்பட்டார்", "சஞ்சய் கோவா சிறையில் இருந்து அழைத்து வரப்பட்டார்."), art)
    assert not probs(draft("விடுதலைச் சிறுத்தைகள் கட்சி ஆர்ப்பாட்டம்", "விடுதலைச் சிறுத்தைகள் கட்சி ஆர்ப்பாட்டம் நடத்தியது."), "விடுதலைச் சிறுத்தைகள் கட்சி சார்பில் ஆர்ப்பாட்டம் நடந்தது." + FILL)


def test_offices_are_the_articles_own():      # Karur RN-835, Coimbatore RN-1588
    art = "பொங்கல் விழாவுக்கு கர்நாடக முதல்வர் சிவக்குமாரை அழைப்பதை எதிர்த்து அய்யாக்கண்ணு மனு அளித்தார்." + FILL
    assert "துணை முதல்வர்" in probs(draft("கரூரில் அய்யாக்கண்ணு மனு", "கர்நாடக துணை முதல்வர் சிவக்குமாரை அழைப்பதை எதிர்த்து அய்யாக்கண்ணு மனு அளித்தார்."), art)
    assert not probs(draft("கரூரில் அய்யாக்கண்ணு மனு", "கர்நாடக முதல்வர் சிவக்குமாரை அழைப்பதை எதிர்த்து அய்யாக்கண்ணு மனு அளித்தார்."), art)
    art = "ஐடி ஊழியர் கொலை வழக்கை தேசிய மகளிர் ஆணையம் விசாரிக்கிறது. மாநில அரசிடம் அறிக்கை கேட்டுள்ளது." + FILL
    assert "எடப்பாடி" in probs(draft("ஐடி ஊழியர் கொலை வழக்கு", "மகளிர் ஆணையம் கொலை வழக்கை விசாரிக்கிறது.", "முதலமைச்சர் எடப்பாடி பழனிசாமி தெளிவாக கூறினார்."), art)
    art = "அரசு கல்லூரி முதல்வர் ரமேஷ் தலைமை வகித்தார். மாணவர்கள் பங்கேற்றனர்." + FILL
    assert not probs(draft("அரசு கல்லூரி விழா", "கல்லூரி முதல்வர் ரமேஷ் தலைமை வகித்தார்."), art)


def test_a_recommendation_is_no_decision():      # Namakkal RN-1489
    art = "24 மாவட்டங்களில் வறட்சி ஏற்பட்டுள்ளதாக அரசு அறிவித்துள்ளது. விடுபட்ட மாவட்டங்களையும் சேர்க்க வேளாண்துறை பரிந்துரை செய்துள்ளது." + FILL
    title = "விடுபட்ட மாவட்டங்களை வறட்சி பட்டியலில் சேர்க்க வேளாண் துறை பரிந்துரை"
    v = "அனைத்து மாவட்டங்களும் வறட்சிப் பகுதியாக அறிவிக்கப்பட உள்ளன. வேளாண் துறை பரிந்துரைத்துள்ளது."
    assert "decision" in probs(draft("நாமக்கல் உட்பட அனைத்து மாவட்டங்களும் வறட்சிப் பகுதியாக அறிவிப்பு: கலெக்டர்களுக்கு கடிதம்", v), art, title)
    assert not probs(draft("நாமக்கல் உட்பட அனைத்து மாவட்டங்களையும் வறட்சிப் பட்டியலில் சேர்க்க பரிந்துரை", v), art, title)


def test_the_dead_man_is_not_arrested():      # Madurai 6272 (the paper's page has invisible marks inside its words)
    art = ("மதுரை: மடப்\u200bபுரம் கோயில் காவலாளி அஜித்\u200bகுமார் காவல் மரண வழக்\u200bகில் டிஎஸ்பி சண்\u200bமுகசுந்\u200bதரம், ஆய்வாளர் ரமேஷ்குமார், காவலர் இளை\u200bயராஜா "
           "ஆகியோர் கைது செய்\u200bயப்\u200bபட்டனர். சண்முகசுந்தரம் ஜாமீன் கோரி மனு தாக்கல் செய்தார். மனு தள்ளுபடி செய்யப்பட்டது." + FILL)
    bad = "காவலாளி அஜித் குமார், முன்னாள் டிஎஸ்பி சண்முகசுந்தரம், ரமேஷ் குமார், இளையராஜா ஆகியோர் மரண வழக்கில் கைது செய்யப்பட்டனர்."
    assert "the person who died" in probs(draft("காவலாளி மரண வழக்கில் டிஎஸ்பி ஜாமீன் மனு தள்ளுபடி", bad), art)
    good = "காவலாளி அஜித்குமார் மரண வழக்கில் டிஎஸ்பி சண்முகசுந்தரம், ரமேஷ்குமார், இளையராஜா ஆகியோர் கைது செய்யப்பட்டனர்."
    assert not probs(draft("காவலாளி மரண வழக்கில் டிஎஸ்பி ஜாமீன் மனு தள்ளுபடி", good), art)


def test_a_line_that_lost_a_word():      # Trichy RN-750, RN-725, Tirupur RN-1109
    art = "அவிநாசி, பல்லடம் கிளைச் சிறைகளை மூட பரிந்துரை செய்யப்பட்டுள்ளது. பைக் மோதி ஒருவர் காயமடைந்தார். பைக் ஓட்டியவர் தப்பினார்." + FILL
    head = "அவிநாசி, பல்லடம் கிளைச் சிறைகளை மூட பரிந்துரை"
    assert "broken" in probs(draft(head, "கிளைச் சிறைகளை மூட பரிந்துரை.", hl1="பல்லடம் கிளைச் மூட பரிந்துரை"), art)
    assert not probs(draft("பல்லடத்தில் பைக் மோதி ஒருவர் காயம்", "பல்லடத்தில் பைக் மோதி ஒருவர் காயமடைந்தார்.", hl1="பல்லடத்தில் பைக் மோதி காயம்"), art)
    d = S.put_right(draft(head, "கிளைச் சிறைகளை மூட பரிந்துரை.", hl1="பல்லடம் கிளைச் மூட பரிந்துரை"), {"text": art})
    assert d["slides_spec"]["hl1"] == head


def test_an_unreadable_article_is_no_fault():
    assert S.problems(draft("கொலை வழக்கில் 2 பேர் கைது", "2 பேர் கைது செய்யப்பட்டனர்."), "", "") == []


def test_the_text_that_is_posted_is_checked_again(monkeypatch):
    monkeypatch.setattr(S, "elsewhere", lambda *a: [])      # the district of the article has its own test (test_own_district_only_30dec.py)
    row = {"headline_ta": "அய்யர்மலையில் விழா", "reel_script": "அய்யர்மலையில் விழா நேற்று நடைபெற்றது.", "caption": "விழா நேற்று நடைபெற்றது.",
           "slides_spec": json.dumps({"hl1": "அய்யர்மலையில் விழா"}, ensure_ascii=False), "source": "https://x/y", "published": "2026-12-25T07:11:00+05:30"}
    a = {"url": "https://x/y", "title": "ஆருத்ரா தரிசன விழா", "text": "அய்யர்மலையில் விழா நேற்று நடைபெற்றது." + FILL, "published": "2026-12-25T07:11:00+05:30"}
    assert S.last(row, lambda *x: None, article=a) == []
    assert "டிசம்பர் 24ஆம் தேதி" in row["reel_script"] and "நேற்று" not in row["caption"]
    row["reel_script"] = "அய்யர்மலையில் 2 பேர் கைது செய்யப்பட்டனர்."
    assert "arrest" in S.last(row, lambda *x: None, article=a)[0]


def test_the_checks_are_used_at_every_step():
    src = lambda p: (ROOT / p).read_text(encoding="utf-8")
    assert "sourcematch.problems(d, article)" in src("research_free/validate.py")
    assert "sourcematch.put_right(d, art)" in src("research_free/collect.py")
    assert "sourcematch.last(row, log)" in src("poster/post.py")
    assert "_day_of(art)" in src("research_free/run.py") and "day_lines" in src("poster/factgate.py")
    assert "AS THE ARTICLE SAYS IT" in src("research_free/rules.md")


@pytest.mark.parametrize("head,rule", [("சேலத்தில் ரவி உயிரிழப்பு", True), ("சேலத்தில் நாளை (டிசம்பர் 30) மின்தடை", False)])
def test_the_last_rewrite_is_told_the_days(monkeypatch, head, rule):
    import allnews
    import factgate
    import llm
    asked = []
    art = {"url": DML, "title": head, "text": "ரவி, நேற்று உயிரிழந்தார்." + FILL, "published": "2026-12-28T20:34:00+05:30"}
    monkeypatch.setattr(allnews, "article_any", lambda u: dict(art))
    monkeypatch.setattr(factgate, "cut_note", lambda *a, **k: "")
    monkeypatch.setattr(llm, "ask_json", lambda system, user, **k: asked.append(user) or ({"reel_script": "x", "slides_spec": {"hl1": "x"}}, "m"))
    monkeypatch.setattr(run, "factcheck", lambda *a, **k: [])
    row = {"headline_ta": head, "reel_script": "x", "caption": "x", "slides_spec": "{}", "source": DML, "published": art["published"]}
    assert factgate.fix(row, ["p"])
    assert ("never write நேற்று" in asked[0]) is rule
    if rule:
        assert "நேற்று = டிசம்பர் 28" in asked[0]


# ---- the send line fits the news
@pytest.mark.parametrize("head,topic", [
    ("ஈரோடு: ஜனவரி 1 கொப்பரை ஏலத்துக்கு விடுமுறை", ""), ("திருப்பூர்: கோர்ட்களுக்கு 12 நாள் விடுமுறை, ஜனவரி 4 முதல் மீண்டும் செயல்படும்", ""),
    ("நாமக்கல் மாவட்டத்தில் 189 டன் ரேஷன் அரிசி கடத்தல்: 421 பேர் கைது, 120 வாகனங்கள் பறிமுதல்", ""), ("திருப்பூரில் 'மார்கழி அருள்மழை' சொற்பொழிவு", ""),
    ("குமாரபாளையத்தில் தீ விபத்து: வீட்டில் ரூ.2 லட்சம் பொருட்கள் சேதம்", ""), ("மேட்டுப்பாளையம் அரசு மருத்துவமனையில் ஆட்சியர் ஆய்வு", ""),
    ("ஈரோடு பஸ் ஸ்டாண்டில் பயணிகள் கூட்டம் அலைமோதியது", ""), ("கள்ளக்குறிச்சி அரசு மருத்துவமனையில் சுகாதார சீர்கேடு", ""),
    ("பல்லடம் அருகே டூவீலர் விபத்து: இளைஞர் உயிர் தப்பினார்", "accident"), ("கரூரில் பள்ளி மாணவர்களுக்கு கல்வி உதவித்தொகை: டிசம்பர் 31க்குள் விண்ணப்பிக்கலாம்", "school"),
    ("ஈரோடு: 108 ஆம்புலன்ஸ் பணிக்கு டிசம்பர் 26ல் வேலைவாய்ப்பு முகாம்", "jobs"), ("சேலத்தில் கனமழை எச்சரிக்கை", "weather"),
    ("ஈரோட்டில் பெண்ணிடம் 3 பவுன் நெக்லஸ் வழிப்பறி", "theft"), ("திருப்பூர் போயம்பாளையத்தில் இலவச மருத்துவ முகாம்: டிசம்பர் 31 வரை ஆலோசனை", "health")])
def test_send_line_topic(head, topic):
    assert viral.topic({"tamil_headline": head, "category": "", "reel_script": ""}) == topic
