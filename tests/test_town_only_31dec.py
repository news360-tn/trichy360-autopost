"""owner 31 Dec: a sexual offence is told with the district or big town only - also in the headline (Salem RN-1155 'சேலம் கருப்பூரில் சிறுமிக்கு ...') and
without the area of the police station; other news keeps its areas."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import known_issues  # noqa: E402
import pocso  # noqa: E402


def _story(head, voice, cap="", spec=None):
    return {"headline_ta": head, "reel_script": voice, "caption": cap, "slides_spec": json.dumps(spec or {}, ensure_ascii=False)}


def test_the_area_after_the_city_goes():
    o = pocso.town_only(_story("சேலம் கருப்பூரில் சிறுமிக்கு பாலியல் தொல்லை: கடைக்காரர் கைது", "சேலத்தில் சிறுமிக்கு பாலியல் தொல்லை அளித்தவர் கைது. சூரமங்கலம் அனைத்து மகளிர் "
                               "காவல் நிலைய போலீசார் கைது செய்தனர்.", spec={"loc": "சூரமங்கலம், சேலம்"}))
    assert o["headline_ta"].startswith("சேலத்தில் சிறுமிக்கு")
    assert "சூரமங்கலம்" not in o["reel_script"] + o["slides_spec"] and "அனைத்து மகளிர் காவல் நிலைய" in o["reel_script"]
    assert json.loads(o["slides_spec"])["loc"] == "சேலம்"


def test_an_area_alone_is_told_as_its_town():
    o = pocso.town_only(_story("கே.கே.நகரில் சிறுமிக்கு பாலியல் தொல்லை: முதியவருக்கு சிறை", "கே.கே.நகரில் 10 வயது சிறுமிக்கு பாலியல் தொல்லை அளித்தவருக்கு திருச்சி நீதிமன்றம் சிறை விதித்தது."))
    assert o["headline_ta"].startswith("திருச்சியில் சிறுமிக்கு") and "கே.கே" not in o["reel_script"]


def test_the_same_name_in_two_districts():
    salem = pocso.town_only(_story("அம்மாபேட்டையில் மாணவிக்கு பாலியல் தொந்தரவு: இளைஞர் கைது", "அம்மாபேட்டையில் மாணவிக்கு பாலியல் தொந்தரவு. சேலம் போலீசார் விசாரணை."))
    erode = pocso.town_only(_story("அம்மாபேட்டையில் மாணவிக்கு பாலியல் தொல்லை: ஓட்டுநர் கைது", "ஈரோடு மாவட்டம் அம்மாபேட்டையில் மாணவிக்கு பாலியல் தொல்லை."))
    assert salem["headline_ta"].startswith("சேலத்தில்") and erode["headline_ta"].startswith("அம்மாபேட்டையில்")


def test_towns_and_other_news_stay():
    a = _story("ஆத்தூரில் சிறுமிக்கு பாலியல் தொல்லை: முதியவர் கைது", "சேலம் மாவட்டம் ஆத்தூரில் சிறுமிக்கு பாலியல் தொல்லை. ஆத்தூர் அனைத்து மகளிர் போலீசார் விசாரணை.")
    b = _story("சேலம் சூரமங்கலத்தில் சாலை பணி தொடக்கம்", "சேலம் சூரமங்கலத்தில் சாலை பணி தொடங்கியது.")
    c = _story("சேலம் அழகாபுரத்தில் குழந்தைகள் பாதுகாப்பு விழிப்புணர்வு முகாம்", "சேலம் அழகாபுரத்தில் பாலியல் குற்றங்கள் குறித்து மாணவிகளுக்கு விழிப்புணர்வு.")
    assert pocso.town_only(a) == a and pocso.town_only(b) == b and pocso.town_only(c) == c


def test_the_post_and_the_writer_use_it():
    r = known_issues.repair(_story("சேலம் கருப்பூரில் சிறுமிக்கு பாலியல் தொல்லை: கடைக்காரர் கைது", "சேலத்தில் சிறுமிக்கு பாலியல் தொல்லை அளித்தவர் கைது."))
    assert r["headline_ta"].startswith("சேலத்தில்")
    d = {"tamil_headline": "சேலம் கருப்பூரில் சிறுமிக்கு பாலியல் தொல்லை: ஒருவர் கைது", "reel_script": "சேலத்தில் சிறுமிக்கு பாலியல் தொல்லை.", "caption": "", "slides_spec": {}}
    assert pocso.hide_areas(d) and d["tamil_headline"].startswith("சேலத்தில்")
