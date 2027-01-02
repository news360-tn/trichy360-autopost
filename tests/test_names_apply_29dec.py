"""owner 29 Dec: who may be named, whose street may be told, and how to apply. The people here are invented.

- an ADULT accused may be named, with the town / area only - never the home street; the street where it happened and a victim's address may be told
- a person UNDER 18 is never named in a sensitive news, but is named in good news; in a POCSO / sexual-offence news nobody is named
- a job / training / scheme / admission / exam news tells the portal, the last date, the office, the documents and the official contact"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import autofix      # noqa: E402
import known_issues      # noqa: E402
import legal      # noqa: E402
import pocso      # noqa: E402
import post      # noqa: E402
import run      # noqa: E402
import validate      # noqa: E402
import viral      # noqa: E402

RULES = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")


def ids(head, voice, caption=""):
    return [i for i, _ in known_issues.problems({"headline_ta": head, "reel_script": voice, "caption": caption})]


def gate(head, voice, article="", caption=""):
    return pocso.problems({"tamil_headline": head, "reel_script": voice, "caption": caption}, article)


# ---- the accused person's street
@pytest.mark.parametrize("voice", [
    "நகரில் பேட்டரி திருடிய வழக்கில் காந்தி தெருவைச் சேர்ந்த ராஜா என்பவரை போலீசார் கைது செய்தனர்.",
    "நேரு வீதியை சேர்ந்த குமார் என்பவரை போலீசார் கைது செய்தனர்.",
    "கைது செய்யப்பட்டவர் பெரியார் வீதி பகுதியைச் சேர்ந்த மணிகண்டன் எனத் தெரியவந்தது.",
    "கஞ்சா பதுக்கியதாக வ.உ.சி. வீதியில் வசிக்கும் முருகன் கைது செய்யப்பட்டார்.",
    "காந்தி தெருவைச் சேர்ந்த முருகன் கடையில் வேலை செய்தார். போலீசார் முருகனை கைது செய்தனர்."])
def test_the_home_street_of_an_accused_person_is_caught(voice):
    assert "accused_home_street" in ids("நகரில் திருட்டு: ஒருவர் கைது", voice)


@pytest.mark.parametrize("head, voice", [
    ("நகரில் திருட்டு: ஒருவர் கைது", "நேரு வீதியில் நின்ற காரில் பேட்டரி திருடியதாக காந்திநகரைச் சேர்ந்த ராஜா என்பவரை போலீசார் கைது செய்தனர்."),      # where it happened; the area
    ("நகரில் நகை பறிப்பு", "காந்தி தெருவைச் சேர்ந்த மூதாட்டி லட்சுமியிடம் மர்ம நபர்கள் நகை பறித்துச் சென்றனர்."),      # the person it happened to
    ("நகரில் வீடு புகுந்து திருட்டு", "பெரியார் தெருவைச் சேர்ந்த குமார் என்பவர் போலீசில் புகார் அளித்தார். மர்ம நபர்களை போலீசார் தேடி வருகின்றனர்."),
    ("நகரில் கடையில் திருட்டு: இருவர் கைது", "காந்தி தெருவைச் சேர்ந்த கோபால் ஜவுளி விற்பனை கடை நடத்தி வருகிறார்."),
    ("கோவில் திருவிழா", "மேல வீதியைச் சேர்ந்த பக்தர்கள் தேர் இழுத்தனர்."),
    ("நகரில் தெருவிளக்கு எரியவில்லை", "காந்தி தெருவைச் சேர்ந்த மக்கள் மனு அளித்தனர்.")])
def test_every_other_street_is_told(head, voice):
    assert "accused_home_street" not in ids(head, voice)


def test_an_adult_accused_is_told_in_general():
    """31 Dec: crime news names no private person (until then the name and the town were allowed)."""
    head = "நகரில் நகை திருட்டு: இளைஞர் கைது"
    assert ids(head, "நகரில் நகை திருடியதாக காந்திநகரைச் சேர்ந்த ராஜா என்பவரை போலீசார் கைது செய்தனர்.") == ["accused_person_area", "person_named_in_crime"]      # 2 Jan: the area neither
    assert ids(head, "நகரில் நகை திருடியதாக வாலிபர் ஒருவரை போலீசார் கைது செய்தனர்.") == []
    assert gate("நகரில் பைக் திருட்டு: சிறுவன் உள்பட 2 பேர் கைது", "பைக் திருடியதாக வாலிபர் ஒருவர் மற்றும் 17 வயது சிறுவன் ஆகியோரை போலீசார் கைது செய்தனர்.") == []
    assert "guilt_word_before_verdict" in ids("நகரில் நகை திருட்டு: திருடன் ராஜா கைது", "நகை திருட்டில் ஒருவர் கைது செய்யப்பட்டார்.")


# ---- under 18
@pytest.mark.parametrize("head, voice", [
    ("நகரில் லாரி மோதி மாணவர் பலி", "பைக்கில் சென்ற அருண் (15) உயிரிழந்தார். இவர் 10ஆம் வகுப்பு படித்து வந்தார்."),
    ("ஏரியில் மூழ்கி சிறுவன் உயிரிழப்பு", "ஏரியில் குளித்த 12 வயது சிறுவன் கவின் நீரில் மூழ்கி உயிரிழந்தான்."),
    ("நகரில் சிறுமி மாயம்", "குமார் என்பவரின் மகள் யாழினி, 14 வயது. பள்ளிக்குச் சென்றவர் வீடு திரும்பவில்லை."),
    ("மாணவி தற்கொலை", "பள்ளி மாணவி திவ்யா வீட்டில் உயிரிழந்தார்."),
    ("நாய் கடித்து குழந்தை காயம்", "வீட்டின் முன் விளையாடிய தரணிகா என்ற குழந்தை காயமடைந்தது."),
    ("நகரில் திருட்டு: 3 பேர் கைது", "திருட்டு வழக்கில் சிறுவன் விக்னேஷ் கைது செய்யப்பட்டான்.")])
def test_a_child_in_sad_news_is_not_named(head, voice):
    p = gate(head, voice)
    assert p and p[0].startswith("Child named"), p


def test_an_adult_listed_before_a_boy_is_not_the_boy():
    article = "விசாரணையில், குமார் மகன் சுரேஷ், 20; மற்றும் 17 வயது சிறுவன் என தெரிந்தது. சுரேஷ், 17 வயது சிறுவன் ஆகிய இருவரையும் கைது செய்தனர்."
    voice = "கஞ்சா கடத்திய சுரேஷ் மற்றும் 17 வயது சிறுவனை போலீசார் கைது செய்தனர்."
    assert gate("நகரில் கஞ்சா கடத்திய 2 பேர் கைது", voice, article) == []
    assert gate("நகரில் பைக் விபத்து: சிறுவன் பலி", "பைக்கில் சென்ற சுரேஷ் உயிரிழந்தார்.", "குமார் மகன் சுரேஷ், 17 வயது சிறுவன். இவர் உயிரிழந்தார்.")


def test_the_article_knows_who_is_a_child():
    voice = "பைக்கில் சென்ற ஹர்ஷவர் உயிரிழந்தார்."
    assert gate("நகரில் லாரி மோதி ஒருவர் பலி", voice) == []
    assert gate("நகரில் லாரி மோதி ஒருவர் பலி", voice, "மகன் ஹர்ஷவர் (16) உயிரிழந்தார்")[0].startswith("Child named")
    assert gate("நகரில் லாரி மோதி ஒருவர் பலி", voice, "மகன் ஹர்ஷவர் (26) உயிரிழந்தார்") == []


@pytest.mark.parametrize("head, voice", [
    ("மாநில ஓட்டப் போட்டியில் பள்ளி மாணவி வர்ஷினி முதலிடம்", "9ஆம் வகுப்பு மாணவி வர்ஷினி (14) தங்கப் பதக்கம் வென்றார்."),
    ("கபடி அணியில் பள்ளி மாணவர் தேர்வு", "பள்ளி மாணவன் கவின் (15) தேசிய அணிக்கு தேர்வு செய்யப்பட்டார்."),
    ("நீரில் மூழ்கியவரை மீட்ட சிறுவனுக்கு விருது", "12 வயது சிறுவன் அருண் விருது பெற்றார்."),
    ("கல்லூரி மாணவர் விபத்தில் பலி", "லாரி மோதியதில் கல்லூரி மாணவர் அருண் (19) உயிரிழந்தார்."),
    ("கல்லூரி மாணவி மாயம்", "இரண்டாம் ஆண்டு படிக்கும் கல்லூரி மாணவி திவ்யா வீடு திரும்பவில்லை."),
    ("நகரில் கார் மோதி முதியவர் பலி", "முதியவர் பெரியசாமி (71) உயிரிழந்தார். 12 வயது சிறுமி காயமடைந்தார்."),
    ("பள்ளியில் ஆண்டு விழா", "மாணவி திவ்யா வரவேற்றார்.")])
def test_good_news_and_adults_may_be_named(head, voice):
    assert gate(head, voice) == []


# ---- nobody is named in a sexual-offence news
@pytest.mark.parametrize("voice", [
    "சிறுமிக்கு பாலியல் தொல்லை அளித்த 60 வயது முத்துசாமி போக்சோ சட்டத்தில் கைது செய்யப்பட்டார்.",
    "சிறுமிக்கு பாலியல் தொல்லை அளித்த வழக்கில் 70 வயது பழனிவேலுக்கு 20 ஆண்டு சிறை விதிக்கப்பட்டது.",
    "சிறுமிக்கு பாலியல் தொல்லை அளித்ததாக காந்திநகரைச் சேர்ந்த கூலித் தொழிலாளி சுரேஷ் மீது போக்சோ வழக்கு பதிவு.",
    "சிறுமிக்கு பாலியல் தொல்லை அளித்த செல்வகுமாரை போலீசார் கைது செய்தனர்."])
def test_a_name_without_brackets_is_caught(voice):
    p = gate("போக்சோ வழக்கில் ஒருவர் கைது", voice)
    assert p and "name NOBODY" in p[0]


def test_officers_and_awareness_events_are_not_held():
    assert gate("போக்சோ வழக்கில் முதியவருக்கு 20 ஆண்டு சிறை", "சிறுமிக்கு பாலியல் தொல்லை அளித்த முதியவருக்கு நீதிபதி சுந்தரராஜன் 20 ஆண்டு சிறை விதித்தார். "
                "இன்ஸ்பெக்டர் கவிதா விசாரணை நடத்தினார்.") == []
    assert gate("அரசுப் பள்ளியில் போக்சோ சட்ட விழிப்புணர்வு முகாம்", "காந்தி நினைவுப் பள்ளியில் மாணவிகளுக்கு பாலியல் குற்றங்கள் குறித்து விளக்கப்பட்டது.") == []


def test_a_killed_childs_family_is_not_named():
    p = gate("சிறுமி கொலை: தாய் கைது", "12 வயது சிறுமி கொலை வழக்கில் தாய் மாலதி கைது செய்யப்பட்டார்.")
    assert p and "family is named" in p[0]


def test_held_stories_are_written_again():
    for why in ("known issue accused_home_street", "held: Child named: x"):
        assert why.startswith(autofix.FIXABLE_HOLDS) and autofix.advice_of(why), why
    # a sexual-offence news that is held stays held (rule of 21 Dec): the writer already had its chance in validate.py
    assert not "held: POCSO news: x".startswith(autofix.FIXABLE_HOLDS)


# ---- how to apply
ARTICLE = ("நகரில் சுகாதாரத் துறையில் காலிப் பணியிடங்களுக்கு விண்ணப்பங்கள் வரவேற்கப்படுகின்றன. விண்ணப்பங்களை https://www.example.nic.in/jobs இணையதளத்தில் பெறலாம். "
           "கூடுதல் விவரங்களுக்கு 0427-2450000 என்ற எண்ணில் தொடர்பு கொள்ளலாம். மின்னஞ்சல்: office@example.tn.gov.in. ஜனவரி 5ஆம் தேதிக்குள் விண்ணப்பிக்க வேண்டும். கல்விச் சான்றிதழ் தேவை.")


def job(**kw):
    return dict({"tamil_headline": "நகரில் சுகாதாரத் துறை பணியிடங்களுக்கு விண்ணப்பிக்கலாம்", "reel_script": "நகரில் பணியிடங்களுக்கு விண்ணப்பிக்கலாம்.",
                 "caption": "நகரில் பணியிடங்கள்\n\n📰 முழு விவரம்:\nவிண்ணப்பங்கள் வரவேற்கப்படுகின்றன.\n\n📍 நகர் | 29-12-2026\n\n#News"}, **kw)


def test_the_portal_number_and_mail_of_the_article_reach_the_posted_caption():
    d = job()
    viral.apply(d)
    viral.apply_link(d, ARTICLE)
    viral.apply(d)      # collect.file_story does it again
    row = {"story_id": "RN-1", "headline_ta": d["tamil_headline"], "headline_en": "Jobs", "source": "https://www.dinamalar.com/news/x", "caption": d["caption"], "reel_script": d["reel_script"]}
    post.clean_caption(row)
    cap = post.final_caption(row)
    block = cap[cap.index("📰 முழு விவரம்"):cap.index("📍")]      # the website shows this block; it leaves out a line with http
    for x in ("🌐 இணையதளம்: www.example.nic.in/jobs", "📞 தொடர்புக்கு: 0427-2450000", "✉️ மின்னஞ்சல்: office@example.tn.gov.in"):
        assert x in block, cap
    assert "http" not in block and "📝 Apply: https://www.example.nic.in/jobs" in cap
    assert ids(d["tamil_headline"], d["reel_script"], cap) == []


def test_a_link_that_is_not_the_portal_is_still_cut():
    row = {"story_id": "RN-1", "headline_ta": "செய்தி", "caption": "செய்தி https://www.example.com/x\n📝 Apply:\n📝 Apply: https://example.gov.in\n#News"}
    post.clean_caption(row)
    assert "example.com" not in row["caption"] and re.findall(r"📝.*", row["caption"]) == ["📝 Apply: https://example.gov.in"]


def test_the_writer_may_write_the_portal_and_nothing_else():
    assert viral.portals(ARTICLE) == ["www.example.nic.in/jobs"]
    assert viral.portals("செய்தி www.dinamalar.com இணையதளத்தில். t.me/x facebook.com/x a@b.gov.in") == []
    assert viral.portals("பயிற்சிக்கு www.example-trust.org இணையதளத்தில் விண்ணப்பிக்கலாம்") == ["www.example-trust.org"]
    link = lambda d: [e for e in validate.validate(dict(d, english_headline="Jobs", category="Jobs", location="Town", importance="High", post_to="x", scenes=["a"],
                                                        slides_spec={"v": 3, "cat": "a", "loc": "b", "hl1": "c", "hl2": "d", "slides": []}), ARTICLE) if "link appears" in str(e)]
    assert link(job(caption=job()["caption"].replace("வரவேற்கப்படுகின்றன.", "வரவேற்கப்படுகின்றன.\n🌐 இணையதளம்: www.example.nic.in/jobs"))) == []
    assert link(job(caption=job()["caption"].replace("வரவேற்கப்படுகின்றன.", "வரவேற்கப்படுகின்றன.\n🌐 இணையதளம்: www.guessed.nic.in")))


def test_nothing_is_added_to_other_news_or_guessed():
    for d in (job(tamil_headline="வேலை வாங்கித் தருவதாக மோசடி: ஒருவர் கைது"), job(tamil_headline="பேருந்து நிலையத்தில் புதிய நிழற்குடை", reel_script="நிழற்குடை திறக்கப்பட்டது.", caption="புதிய நிழற்குடை\n#News")):
        before = d["caption"]
        viral.apply_link(d, ARTICLE)
        assert d["caption"] == before
    d = job()
    viral.apply_link(d, "விண்ணப்பிக்கலாம். இணையதள முகவரி அறிவிக்கப்படும்.")
    assert d["caption"] == job()["caption"]


def test_a_missing_last_date_is_asked_once_and_never_holds():
    p = viral.apply_problems(job(), ARTICLE)
    assert len(p) == 1 and "last date" in p[0] and "website" in p[0] and viral.hard(p) == []
    ok = job(caption="ஜனவரி 5ஆம் தேதிக்குள் விண்ணப்பிக்கலாம். சான்றிதழ் தேவை.", reel_script="இணையதளத்தில் விண்ணப்பிக்கலாம்.")
    assert viral.apply_problems(ok, ARTICLE) == []


def test_the_office_number_of_a_scheme_news_is_not_private():
    assert "private_phone_in_crime" not in ids("விபத்தில்லா பயண பயிற்சி முகாம்: விண்ணப்பிக்கலாம்".replace("விபத்தில்லா ", ""), "விபத்து தவிர்ப்பு பயிற்சி.", "தொடர்புக்கு 9876543210")
    assert "private_phone_in_crime" in ids("நகரில் விபத்து: இருவர் பலி", "விபத்து.", "தொடர்புக்கு 9876543210")


def test_the_rules_the_checker_and_the_checks_agree():
    for x in ("CRIME NEWS IS TOLD IN GENERAL", "(never the area, village, colony or street)", "UNDER 18: in crime, accident, death, missing", "In GOOD news", "HOW TO APPLY (owner 29 Dec)", "NEVER invent, guess"):
        assert x in RULES, x
    for old in ("minors or accused persons", "a minor or an accused person", "Minors and sexual-offence victims are never named"):
        assert old not in RULES, old
    for x in ("home street or door number of an ACCUSED person told in the draft", "the name of a private person (accused, victim, complainant, relative, witness) told in a crime or suicide news", "the official website, phone number or e-mail"):
        assert x in run.CHECK, x
    assert legal.accused_street({"headline": "", "script": "", "caption": "", "cards": []}) == ""
