"""owner 2 Jan 2027: a theft, a murder, ganja and every other crime news tells the event in full (what, where with the street of the crime, when, how much, how the
police found them), but the one who did it only in general: 'ராசிபுரத்தைச் சேர்ந்த ஒருவர்'. The town may be told, never the area, village, colony or street and never
the age. The victim and the place of the crime stay as they are. In an accident news the driver and the conductor are not named.
Cases: Namakkal RN-1639, Karur RN-901 and RN-906, Salem RN-1223, RN-1227 and RN-1231, Trichy RN-814 and RN-808 (1 and 2 January)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import accused      # noqa: E402
import known_issues      # noqa: E402
import noname      # noqa: E402


def story(head, text, lines=(), caption="x"):
    return {"headline_ta": head, "reel_script": text, "caption": caption,
            "slides_spec": json.dumps({"hl1": head, "hl2": "", "loc": "கோகுல் நகர்", "slides": [{"title": "விவரம்", "lines": list(lines)}]}, ensure_ascii=False)}


def ids(s):
    return [i for i, _ in known_issues.problems(s)]


CASES = [
    ("பரமத்தி வேலூரில் மனைவியை கொன்ற நபருக்கு ஆயுள் தண்டனை",
     "நாமக்கல் மாவட்டம் பரமத்தி வேலூர் அருகே அனிச்சம்பாளையம் தெற்கு தெருவைச் சேர்ந்த நபருக்கும், அவரது மனைவிக்கும் இடையே கடந்த 2017ஆம் ஆண்டு தகராறு ஏற்பட்டது.",
     ["அனிச்சம்பாளையம்", "தெற்கு தெரு"], ["பரமத்தி வேலூர்", "நபருக்கும்", "மனைவிக்கும்", "2017ஆம் ஆண்டு"]),
    ("வேலாயுதம்பாளையம் அருகே 50 கிராம் கஞ்சா பறிமுதல்: விற்பனை செய்த வாலிபர் கைது",
     "விசாரணையில் கிழக்கு தவிட்டுப்பாளையம் பகுதியைச் சேர்ந்த வாலிபர் கஞ்சா விற்பனையில் ஈடுபட்டது தெரியவந்தது.",
     ["தவிட்டுப்பாளைய", "கிழக்கு"], ["வாலிபர் கஞ்சா விற்பனையில் ஈடுபட்டதாக"]),
    ("குளித்தலை அருகே காகிதத்தில் எண்கள் எழுதி லாட்டரி விற்ற 2 பேர் கைது",
     "அப்போது லாட்டரி விற்பனையில் ஈடுபட்டிருந்த நெய்தலூர் காலனி மற்றும் பங்களாபுதூரைச் சேர்ந்த 58 மற்றும் 42 வயதுடைய 2 பேரை போலீசார் கைது செய்தனர்.",
     ["நெய்தலூர்", "பங்களாபுதூர", "58", "42", "வயது"], ["ஈடுபட்டிருந்ததாக 2 பேரை போலீசார் கைது செய்தனர்"]),
    ("சேலத்தில் மொபட் திருடிய 2 பேர் கைது", "சேலத்தில் மொபட் திருடப்பட்டது. குகை பகுதியைச் சேர்ந்தவர்கள் மொபட்டை திருடியதாக போலீசார் தெரிவித்தனர்.",
     ["குகை"], ["மொபட்டை திருடியதாக போலீசார் தெரிவித்தனர்"]),
    ("அயோத்தியாப்பட்டினம்: பெண்களை மிரட்டியதாக கட்சி நிர்வாகி மீது பெண் புகார்",
     "சேலம் மாவட்டம் அயோத்தியாப்பட்டினம் அருகே உள்ள அக்ராகரம் பகுதியைச் சேர்ந்த கட்சி நிர்வாகி ஒருவர் மீது ஈரோட்டைச் சேர்ந்த பெண் ஒருவர் புகார் அளித்துள்ளார்.",
     ["அக்ராகரம்"], ["கட்சி நிர்வாகி ஒருவர் மீது ஈரோட்டைச் சேர்ந்த பெண் ஒருவர் புகார்"]),
    ("சேலம் அருகே வழிப்பறி வழக்கில் தலைமறைவாக இருந்த வாலிபர் கைது",
     "சேலம் அருகே வலசையூர் பகுதியைச் சேர்ந்த வாலிபர் ஒருவர் மீது கடந்த 2021ஆம் ஆண்டு வழிப்பறி வழக்கு பதிவு செய்யப்பட்டது.",
     ["வலசையூர்"], ["சேலம் பகுதியைச் சேர்ந்த வாலிபர் ஒருவர் மீது", "2021ஆம் ஆண்டு"]),
    ("திருச்சி புலிவலம் அருகே கொலை முயற்சி வழக்கில் கைதான இளைஞர் மீது குண்டர் தடுப்புச் சட்டம் பாய்ந்தது",
     "குருவிக்காரன்குளம் பகுதியைச் சேர்ந்த முதியவரை, அதே பகுதியைச் சேர்ந்த இருவர் முன்விரோதம் காரணமாக அரிவாளால் வெட்டிக் கொலை செய்ய முயன்றனர்.",
     ["அதே பகுதி"], ["குருவிக்காரன்குளம் பகுதியைச் சேர்ந்த முதியவரை, இருவர் முன்விரோதம்"]),
]


@pytest.mark.parametrize("head,text,gone,stays", CASES)
def test_the_reported_news_are_told_in_general(head, text, gone, stays):
    s = story(head, text, caption=text)
    assert "accused_person_area" in ids(s)
    out = known_issues.repair(s)
    for k in ("reel_script", "caption"):
        assert not [x for x in gone if x in out[k]], out[k]
        assert not [x for x in stays if x not in out[k]], out[k]
    assert "accused_person_area" not in ids(out)
    assert known_issues.repair(out)["reel_script"] == out["reel_script"]


def test_cards_and_headline_too():
    s = story("கோவையில் 35 வயது வாலிபர் கஞ்சா விற்றதாக கைது", "கோவையில் கஞ்சா விற்ற வாலிபரை போலீசார் கைது செய்தனர். அவரிடம் விசாரணை நடக்கிறது.",
              ["கஞ்சா விற்ற <b>35 வயது</b> வாலிபர் கைது", "<b>1.5 கிலோ</b> கஞ்சா பறிமுதல்"])
    out = known_issues.repair(s)
    spec = json.loads(out["slides_spec"])
    assert "35" not in out["headline_ta"] + out["slides_spec"] and "<b></b>" not in out["slides_spec"]
    assert spec["slides"][0]["lines"][1] == "<b>1.5 கிலோ</b> கஞ்சா பறிமுதல்" and spec["loc"] == "கோகுல் நகர்"      # the amount and the place of the event stay


@pytest.mark.parametrize("head,text", [
    # the one it happened to
    ("நகரில் மூதாட்டியிடம் நகை பறிப்பு: ஒருவர் கைது", "நேரு நகர் பகுதியைச் சேர்ந்த 70 வயது மூதாட்டியிடம் 3 பவுன் நகையை பறித்துச் சென்றனர்."),
    ("ஈரோட்டில் பெண்ணிடம் ரூ.5 லட்சம் மோசடி: நபர் கைது", "மூலப்பாளையத்தைச் சேர்ந்த பெண்ணிடம் ஆன்லைன் மூலம் 5 லட்சம் ரூபாய் மோசடி செய்யப்பட்டது."),
    ("நகரில் தொழிலாளி வெட்டிக் கொலை: 3 பேர் கைது", "காந்திபுரம் பகுதியைச் சேர்ந்த 45 வயது தொழிலாளி வெட்டிக் கொலை செய்யப்பட்டார்."),
    # the place of the crime, with its street
    ("நகரில் பூட்டை உடைத்து 5 பவுன் திருட்டு", "கோகுல் நகர் 2வது தெருவில் உள்ள வீட்டின் பூட்டை உடைத்து 5 பவுன் நகையை மர்ம நபர்கள் திருடிச் சென்றனர்."),
    # only the town, the state or the district
    ("ராசிபுரத்தில் பைக் திருட்டு: ஒருவர் கைது", "பைக் திருடியதாக ராசிபுரத்தைச் சேர்ந்த ஒருவரை போலீசார் கைது செய்தனர்."),
    ("கோவையில் கஞ்சா விற்பனை: 2 பேர் கைது", "கஞ்சா விற்றதாக ஒடிசா மாநிலத்தைச் சேர்ந்த 2 பேரை போலீசார் கைது செய்தனர்."),
    # no crime news
    ("நகரில் 80 வயது முதியவர் சாதனை", "கோகுல் நகர் பகுதியைச் சேர்ந்த 80 வயது முதியவர் 10 கிலோ மீட்டர் ஓடி சாதனை படைத்தார்."),
    ("நாமக்கல் அருகே லாரி மோதி மாணவர் பலி", "காந்தி நகர் பகுதியைச் சேர்ந்த 20 வயது மாணவர் லாரி மோதி உயிரிழந்தார்."),
])
def test_victim_place_of_the_crime_and_town_stay(head, text):
    s = story(head, text)
    assert "accused_person_area" not in ids(s)
    assert accused.repair(s)["reel_script"] == text


def test_a_date_is_no_age():
    text = "கஞ்சா விற்றதாக கடந்த 25ஆம் தேதி 2 பேரை போலீசார் கைது செய்தனர். 12 கிலோ கஞ்சா பறிமுதல் செய்யப்பட்டது."
    assert accused.repair(story("நகரில் கஞ்சா விற்பனை: 2 பேர் கைது", text))["reel_script"] == text


BUS = "நாமக்கல் அருகே தனியார் பஸ் மோதி முதியவர் பலி"


@pytest.mark.parametrize("text,wanted", [
    ("பஸ் டிரைவர் முருகேசன் (45) என்பவர் மீது போலீசார் வழக்குப் பதிவு செய்தனர்.", "பஸ் டிரைவர் மீது போலீசார் வழக்குப் பதிவு செய்தனர்."),
    ("பஸ் டிரைவர் முருகேசன் என்பவரை போலீசார் கைது செய்தனர்.", "பஸ் டிரைவரை போலீசார் கைது செய்தனர்."),
    ("பஸ்சின் கண்டக்டர் ராஜேந்திரன் காயமடைந்தார்.", "பஸ்சின் கண்டக்டர் காயமடைந்தார்."),
])
def test_driver_and_conductor_are_not_named(text, wanted):
    s = story(BUS, text)
    assert "driver_named" in ids(s)
    out = known_issues.repair(s)
    assert out["reel_script"] == wanted and "driver_named" not in ids(out)


@pytest.mark.parametrize("head,text", [
    (BUS, "தனியார் பஸ் மோதியதில் முதியவர் உயிரிழந்தார். பஸ் டிரைவர் மீது வழக்குப் பதிவு செய்யப்பட்டது."),
    ("நாமக்கல் அருகே லாரி கவிழ்ந்து டிரைவர் பலி", "லாரி கவிழ்ந்ததில் டிரைவர் முருகேசன் உயிரிழந்தார்."),      # the dead are named as before
    ("பஸ் விபத்தை தவிர்த்து 40 பேரின் உயிரைக் காப்பாற்றிய டிரைவருக்கு பாராட்டு", "பஸ் டிரைவர் முருகேசன் 40 பயணிகளைக் காப்பாற்றினார்."),
    ("நகரில் புதிய பஸ் சேவை தொடக்கம்", "பஸ் டிரைவர் முருகேசன் முதல் பஸ்சை இயக்கினார்."),
])
def test_other_drivers_as_before(head, text):
    s = story(head, text)
    assert "driver_named" not in ids(s) and accused.repair_driver(s)["reel_script"] == text


def test_more_names_known():
    t = known_issues.texts(story("திருச்சியில் என்ஜினீயர் உட்பட 2 பேரிடம் ரூ.50 லட்சம் ஆன்லைன் மோசடி", "தென்னூர் பகுதியைச் சேர்ந்த இப்ராம்சா என்பவரிடம் 30 லட்சம் ரூபாய் மோசடி செய்யப்பட்டது."))
    assert "இப்ராம்சா" in noname.named(t)
    two = story("நகரில் மோசடி: ஒருவர் கைது", "மோசடி செய்ததாக வளன் அரசு என்பவரை போலீசார் கைது செய்தனர்.")
    assert "person_named_in_crime" in ids(two) and " அரசு என்பவரை" in known_issues.repair(two)["reel_script"]      # written again, never half of the name


def test_a_fault_in_the_check_never_stops_a_news(monkeypatch):
    monkeypatch.setattr(accused, "_marks", lambda *a: 1 / 0)
    s = story("நகரில் கஞ்சா விற்பனை: ஒருவர் கைது", "கஞ்சா விற்றதாக ஒருவர் கைது செய்யப்பட்டார்.")
    assert accused.told(known_issues.texts(s)) == "" and accused.repair(s) == s


def test_the_writer_and_the_second_writing_know_it():
    import autofix
    rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
    assert "an accused person's home: only the town)" in rules and "never the driver or the conductor in an accident news" in rules
    for x in ("known issue accused_person_area", "known issue driver_named"):
        assert x in autofix.HOLD_ADVICE and autofix.advice_of(x + ": ...")


def test_the_text_of_an_earlier_run_is_put_right_before_posting():
    import post
    s = story(CASES[1][0], CASES[1][1], ["கிழக்கு தவிட்டுப்பாளையத்தைச் சேர்ந்த வாலிபர் கைது", "50 கிராம் கஞ்சா பறிமுதல்"])
    spec = post.told_in_general(s, dict(json.loads(s["slides_spec"]), date="2 JAN 2027"))
    assert "தவிட்டுப்பாளைய" not in s["reel_script"] + s["slides_spec"] + json.dumps(spec, ensure_ascii=False)
    assert spec["date"] == "2 JAN 2027"
    again = dict(s)
    assert post.told_in_general(s, spec) is spec and s == again      # nothing to change: the files made before are used
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    assert src.count("spec = told_in_general(row, spec)") == 2


def test_a_draft_the_code_puts_right_is_not_written_again(monkeypatch):
    import validate
    draft = {"tamil_headline": CASES[1][0], "reel_script": CASES[1][1], "caption": "x", "english_headline": "Crime", "category": "Crime", "location": "Town", "importance": "High",
             "post_to": "x", "scenes": ["a"], "slides_spec": {"slides": [{"title": "விவரம்", "lines": ["50 கிராம் கஞ்சா பறிமுதல்"]}]}}
    assert "accused_person_area" in ids(draft)
    told = lambda: [p for p in validate.validate(draft, "") if "accused_person_area" in p]
    assert not told()
    monkeypatch.setattr(known_issues, "repair", dict)      # the code could not put it right: the writer does it
    assert told()


def test_the_caption_check_does_not_ask_for_the_home():
    import allnews
    import validate
    words = [w for w in (getattr(allnews, "KARUR_WORDS", None) or getattr(allnews, "NAMAKKAL_WORDS", [])) if not w.isascii() and w.endswith("ூர்")]
    if not words:
        pytest.skip("this page has no own list of places: the check asks for none")
    town = words[0]
    head, cap = "நகரில் கஞ்சா விற்பனை செய்த வாலிபர் கைது", "நகரில் கஞ்சா விற்பனை செய்த வாலிபர் கைது செய்யப்பட்டார்."
    home = f"நகரில் கஞ்சா விற்பனை செய்த {town[:-1]}ைச் சேர்ந்த வாலிபர் கைது செய்யப்பட்டார்."
    place = f"{town} நகரில் கஞ்சா விற்பனை செய்த வாலிபர் கைது செய்யப்பட்டார்."
    assert not validate.caption_missing_facts(cap, home, head)
    assert validate.caption_missing_facts(cap, place, head)      # the place of the crime is asked for
