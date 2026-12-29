"""owner 29 Dec: a town that exists in two districts - Tiruvallur's Narasingapuram went out on Salem 360 (RN-1112), Cuddalore's Puduchatram on
Rasipuram 360 (RN-1553), Chennai's Kolathur on Salem 360. The article's first lines say whose town it is (research_free/samename.py)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import allnews      # noqa: E402
import districtguard      # noqa: E402
import samename      # noqa: E402

ME = samename.own()
PLACES = [p for p in sorted(allnews.CANON_PLACES) if len(p) >= 6 and p.endswith(("பட்டி", "பாளையம்", "புரம்", "கோட்டை", "மலை")) and " " not in p
          and allnews.places_in(p) == {p}][:12]


def test_the_page_knows_its_district():
    assert ME in samename.DISTRICTS and PLACES


@pytest.mark.parametrize("place", PLACES)
def test_every_town_of_ours(place):
    head = f"{place} பகுதியில் மருந்துக் கடையில் தீ விபத்து"
    assert samename.elsewhere(head, f"தூத்துக்குடி அருகே {place} பகுதியில் மருந்துக் கடையில் தீ பிடித்தது. யாருக்கும் காயம் இல்லை.")
    assert samename.elsewhere(head, f"தூத்துக்குடி மாவட்டம், {place} பகுதியில் மருந்துக் கடையில் தீ பிடித்தது.")
    ours = samename.DISTRICTS[ME][0]
    assert not samename.elsewhere(head, f"{ours} மாவட்டம் {place} பகுதியில் தீ பிடித்தது. தூத்துக்குடி அருகே {place} வேறு ஊர்.")
    assert not samename.elsewhere(head, f"{place} பகுதியில் மருந்துக் கடையில் தீ பிடித்தது. யாருக்கும் காயம் இல்லை.")
    assert not samename.elsewhere(f"சென்னை, {place}, மதுரை இடையே சிறப்பு ரயில்", "")      # a list of towns is no proof
    assert not samename.elsewhere(head, f"தூத்துக்குடி மாவட்டம் {place} கிராமத்தைச் சேர்ந்த முருகன் காயம் அடைந்தார்.")      # a person's home


def test_near_a_neighbour_district_is_still_ours():
    d = next(iter(samename.NEAR[ME]))
    p, w = PLACES[0], samename.DISTRICTS[d][0]
    assert not samename.elsewhere(f"{p} பகுதியில் விபத்து", f"{w} அருகே {p} பகுதியில் லாரி மோதியது.")
    assert samename.elsewhere(f"{p} பகுதியில் விபத்து", f"{w} மாவட்டம் {p} பகுதியில் லாரி மோதியது.")


def test_a_power_cut_list_of_ours_is_never_lost():
    a, b = PLACES[0], PLACES[-1]
    assert a != b
    assert not samename.elsewhere(f"{a}, {b} பகுதிகளில் நாளை மின்தடை", f"தூத்துக்குடி {a} துணை மின் நிலையத்தில் பராமரிப்பு பணி.")


CASES = {
    "salem": [("நரசிங்கபுரத்தில் மருந்துக் கடையில் கத்திமுனையில் மாமூல் கேட்டு ரகளை: போதை வாலிபர் கைது",
               "திருவள்ளூர் அருகே நரசிங்கபுரத்தில் மருந்துக் கடையில் கத்தியைக் காட்டி மிரட்டிய வாலிபர் கைது."),
              ("கொளத்தூரில் வீடிழந்தவர்களுக்கு மாற்று வீடுகள் ஒதுக்கீடு", "நீதிமன்ற உத்தரவையடுத்து சென்னை கொளத்தூரில் வீடுகள் அகற்றப்பட்டன.")],
    "namakkal": [("கடலூர் புதுச்சத்திரம் அருகே கரை ஒதுங்கிய மர்ம சொகுசுப் படகு: வெடிகுண்டு நிபுணர்கள் சோதனை",
                  "கடலூர் மாவட்டம் புதுச்சத்திரம் அருகே மர்மமான சொகுசுப் படகு ஒன்று கரை ஒதுங்கியுள்ளது.")],
    "erode": [("தென்காசி சிவகிரி பகுதியில் நாளை (டிசம்பர் 19) மின்தடை", "தென்காசி மாவட்டத்தில் நாளை மின்தடை.")],
    "tirupur": [("நல்லூர் வாரச்சந்தையில் மின் விளக்குகள் இல்லாததால் இருள்", "நாமக்கல் மாவட்டம் நல்லூர் வாரச்சந்தையில் மின் விளக்குகள் இல்லை.")],
}


@pytest.mark.parametrize("head,body", CASES.get(ME, []))
def test_the_real_cases_are_refused_everywhere(head, body):
    assert allnews.has_place(head)      # why they came through
    assert "another district" in allnews.written_elsewhere(head, body)
    assert "another district" in districtguard.article_problem("https://www.dinakaran.com/news/x", head, body, (ME,))
    row = {"headline_ta": head, "reel_script": body, "source": "https://www.dinakaran.com/news/x", "caption": "", "location": "", "slides_spec": "{}"}
    assert districtguard.wrong_district(row, (ME,))


def test_paramathi_velur_is_not_vellore():
    if ME == "namakkal":
        for w in ("பரமத்தி வேலூர் அருகே", "ப.வேலூர் அருகே", "ப. வேலூர்"):
            assert not samename.elsewhere("பாண்டமங்கலம் கோவிலில் விழா", f"{w} பாண்டமங்கலம் கோவிலில் விழா நடந்தது."), w
