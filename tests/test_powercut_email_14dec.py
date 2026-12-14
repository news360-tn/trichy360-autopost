"""owner 14 Dec: the daily power-cut e-mails (Coimbatore RN-1208 never posted; wrong 'first seen after 10:00' reasons; MyEB 'no paper
notice yet' for a posted Udumalpet cut)"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import post  # noqa: E402
import pytest  # noqa: E402

CUT_A = ("⚡ கோவை ஒன்னிபாளையம் பகுதியில் நாளை (டிசம்பர் 15) மின்தடை: காலை 10 – மாலை 3\n"      # RN-1205 as posted
         "குப்பேபாளையம் துணை மின் நிலையத்தின் கீழ் உள்ள பகுதிகளில் மின்தடை இருக்கும். ஒன்னிபாளையம், சிக்காரம்பாளையம், சென்னிவீரம்பாளையம், "
         "கள்ளிபாளையம், காட்டம்பட்டி, குப்பேபாளையம், செங்காளிபாளையம் ஆகிய பகுதிகள் பாதிக்கப்படும். புகலூர் ஒரு பகுதி, வடவள்ளி, "
         "குரும்பபாளையம், கரிச்சிபாளையம், கதவுகரை, புத்தூர் பகுதிகளிலும் மின்தடை இருக்கும்.")
NEW = {"story_id": "RN-1208", "headline_ta": "கோவை மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", "category": "power cut",
       "reel_script": "கோவை சுல்தான்பேட்டை பகுதியில் நாளை மின்தடை. நாளை டிசம்பர் 15ஆம் தேதி காலை 9 மணி முதல் மாலை 5 மணி வரை "
                      "மின்விநியோகம் இருக்காது. சுல்தான்பேட்டை துணை மின் நிலையத்துக்கு உட்பட்ட பகுதிகளில் மின்தடை.",
       "caption": "⚡ கோவை மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை\nசுல்தான்பேட்டை துணை மின் நிலையம், காலை 9 முதல் மாலை 5 வரை",
       "published": "2026-12-14T20:41:03+05:30"}


def test_new_substation_same_day_is_not_an_instagram_duplicate():
    assert post.ig_duplicate(NEW, "coimbatore", [("2026-12-14T03:15:24+0000", CUT_A)]) == ""


@pytest.mark.skipif("coimbatore" not in ROOT.name, reason="Coimbatore area names are known only to the Coimbatore page")
def test_same_areas_same_day_is_still_a_duplicate():
    again = dict(NEW, headline_ta=CUT_A.split("\n")[0].lstrip("⚡ "), reel_script=CUT_A.split("\n")[1], caption=CUT_A)
    assert post.ig_duplicate(again, "coimbatore", [("2026-12-14T03:15:24+0000", CUT_A)])


def test_shortened_headline_keeps_the_bracket_whole():
    import validate
    r = validate.finish_phrase("கோவை மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", 40)
    assert len(r) <= 40 and r.count("(") == r.count(")") and "(டிசம்பர் 15)" in r


def test_dinamalar_page_data_is_not_article_text():
    import sources
    t = ("காலை 9:00 முதல் மாலை 5:00 மணி வரை\nசுல்தான்பேட்டை துணை மின் நிலையம்\n"
         "{'title': 'இதையும் படிங்க', 'maincat': 'கோயம்புத்தூர்', 'newstitle': 'நாளைய மின்தடை (14ம் தேதி)', 'slug': '/news/x/4402517'}")
    assert sources.drop_page_data(t) == "காலை 9:00 முதல் மாலை 5:00 மணி வரை\nசுல்தான்பேட்டை துணை மின் நிலையம்"


def test_myeb_town_matches_its_short_form():
    import powercut
    assert powercut._town_named("உடுமலைப்பேட்டை", "உடுமலை இந்திரா நகர் பகுதியில் நாளை (டிசம்பர் 14) மின் தடை")
    assert not powercut._town_named("பல்லடம்", "உடுமலை இந்திரா நகர் பகுதியில் நாளை மின் தடை")
