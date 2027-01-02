"""owner 31 Dec: a crime or suicide news is told in general - no private person is named in the headline, the voice, the cards or the caption
(research_free/noname.py); officers and politicians stay. One person in simple forms is put right by code, the rest is written again."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for d in ("poster", "research_free"):
    sys.path.insert(0, str(ROOT / d))
import autofix       # noqa: E402
import known_issues  # noqa: E402
import noname        # noqa: E402


def story(head, script, caption="", **spec):
    return {"headline_ta": head, "reel_script": script, "caption": caption or head, "slides_spec": json.dumps(dict({"hl1": "நகரில்", "hl2": "ஒருவர் கைது", "slides": []}, **spec), ensure_ascii=False)}


def named(s):
    return noname.named(known_issues.texts(s))


@pytest.mark.parametrize("script", ["நகரில் பைக் திருடியதாக ராஜேந்திரன் என்பவரை போலீசார் கைது செய்தனர்.", "அதே பகுதியைச் சேர்ந்த டிரைவர் முருகேசன் புகார் அளித்தார்.",
                                    "சாஹித், அஸ்கர், பாசித் ஆகியோர் கைது செய்யப்பட்டனர்.", "சுவாதி கொலையில் ஒருவர் கைதானார்."])
def test_a_private_person_is_found(script):
    assert "private person is named" in named(story("நகரில் குற்றம்: ஒருவர் கைது", script))


@pytest.mark.parametrize("head,script", [
    ("நகரில் பைக் திருட்டு: ஒருவர் கைது", "இன்ஸ்பெக்டர் ராஜேந்திரன் தலைமையில் போலீசார் விசாரிக்கின்றனர். ராஜேந்திரன் கூறுகையில், தேடல் தொடர்கிறது."),
    ("நகரில் பைக் திருட்டு: ஒருவர் கைது", "முருகன் கோவில் அருகே, லட்சுமி நகரில் 13 லட்சம் ரூபாய் திருடப்பட்டது. வீரபாண்டி போலீசார் விசாரிக்கின்றனர்."),
    ("லாரி மோதி தொழிலாளி உயிரிழப்பு", "நகரைச் சேர்ந்த முருகேசன் என்பவர் லாரி மோதி உயிரிழந்தார்."),
    ("யானை தாக்கி விவசாயி உயிரிழப்பு", "விவசாயி முருகேசன் என்பவர் யானை தாக்கி உயிரிழந்தார்."),
    ("முதியவர் மாயம்: தகவல் தெரிந்தால் தெரிவிக்கலாம்", "முருகேசன் என்பவர் காணவில்லை.")])
def test_these_names_stay(head, script):
    assert named(story(head, script)) == ""


@pytest.mark.parametrize("head,crime", [("உக்கடத்தில் புதிய பேருந்து முனையம்", False), ("கலெக்டர் ஆபீஸில் திடீர் மின்வெட்டு", False), ("மக்காச்சோளத்தில் படைப்புழு தாக்குதல்", False),
                                        ("கோவில் திருவிழா: அலகு குத்தி பக்தர்கள் ஊர்வலம்", False), ("காட்டெருமை தாக்கி தொழிலாளி பலி", False), ("கடத்தூரில் கேக் வெட்டி கொண்டாட்டம்", False),
                                        ("தொழிலாளியை அரிவாளால் வெட்டிய மூவர்", True), ("இளைஞரை கடத்த முயன்ற கும்பல்", True), ("யானை தந்தம் கடத்தல்: 2 பேர் கைது", True)])
def test_what_is_a_crime_news(head, crime):
    assert noname.is_crime(head) is crime


def test_one_person_is_put_right_by_code():
    s = known_issues.repair(story("நகரில் ரூ.1 கோடி மோசடி: வியாபாரி ராமச்சந்திரன் கைது",
                                  "ராசிபுரத்தைச் சேர்ந்த ராமச்சந்திரன் (45) என்பவர் பயிற்சி வகுப்பு நடத்தினார். ராமச்சந்திரனிடம் பலர் பணம் கொடுத்தனர். போலீசார் ராமச்சந்திரனைக் கைது செய்தனர்.", hl2="ராமச்சந்திரன் கைது"))
    assert s["headline_ta"] == "நகரில் ரூ.1 கோடி மோசடி: வியாபாரி ஒருவர் கைது"
    assert s["reel_script"] == "ராசிபுரத்தைச் சேர்ந்த ஒருவர் பயிற்சி வகுப்பு நடத்தினார். அவரிடம் பலர் பணம் கொடுத்தனர். போலீசார் அவரைக் கைது செய்தனர்."
    assert json.loads(s["slides_spec"])["hl2"] == "ஒருவர் கைது"
    s = known_issues.repair(story("நகரில் தகராறு: வாலிபர் கைது", "ராசிபுரத்தைச் சேர்ந்த விக்னேஷ் என்ற வாலிபர் கைது செய்யப்பட்டார்."))
    assert s["reel_script"] == "ராசிபுரத்தைச் சேர்ந்த வாலிபர் கைது செய்யப்பட்டார்."


def test_two_people_or_a_relative_are_written_again():
    for script in ("முருகேசன் என்பவரை ராஜேந்திரன் என்பவர் தாக்கினார்.", "அவரது மகன் விக்னேஷ் கைது செய்யப்பட்டார்."):
        s = story("நகரில் தகராறு: ஒருவர் கைது", script)
        out = known_issues.repair(s)["reel_script"]      # the names stay for the writer; the deed is told as an allegation since 2 Jan 2027
        assert out.split(".")[0].split()[:2] == script.split(".")[0].split()[:2] and named(s)
    assert "known issue person_named_in_crime" in autofix.FIXABLE_HOLDS
    assert "in general" in autofix.advice_of("known issue person_named_in_crime: a private person ...")


def test_the_writer_and_the_checker_know_the_rule():
    rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
    assert "CRIME NEWS IS TOLD IN GENERAL (owner 31 Dec" in rules and "an ADULT ACCUSED (18 or older) may be named" not in rules and "(an adult accused too)" not in rules
    run = (ROOT / "research_free" / "run.py").read_text(encoding="utf-8")
    assert "told in a crime or suicide news;" in run and "the name of an adult accused told as the article gives it" not in run


def test_the_english_line_of_a_crime_news_has_no_headline(monkeypatch):
    import post
    monkeypatch.setitem(post.CONFIG, "reach", dict(post.CONFIG.get("reach") or {}, english_search_line=True))
    line = post.search_line({"headline_ta": "நகரில் மோசடி: ஒருவர் கைது", "headline_en": "Trader Ramachandran arrested for fraud", "location": "Omalur"})
    assert "Ramachandran" not in line and "Omalur news" in line
    assert "Bus timings" in post.search_line({"headline_ta": "புதிய பஸ் நேரம்", "headline_en": "Bus timings changed", "location": "Omalur"})
