"""29 Dec 2026, two stories on the wrong page. (1) Ranipet: an attack at Tiruttani (Tiruvallur) was taken because the injured man's home is
Arakkonam; the district pages had the same gap. (2) Erode RN-1138: a list of film-star weddings - the actress Priya Bhavani Shankar was read as the
town Bhavani - out of a photo story."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for p in ("poster", "research_free"):
    sys.path.insert(0, str(ROOT / p))
import allnews  # noqa: E402
import districtguard as G  # noqa: E402
import reviews  # noqa: E402

OURS = tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",)))
TOWN = {"namakkal": "ராசிபுரம்", "karur": "குளித்தலை", "salem": "மேட்டூர்", "erode": "பெருந்துறை", "trichy": "முசிறி", "tiruppur": "பல்லடம்", "coimbatore": "பொள்ளாச்சி"}[OURS[0]]
SECTION = "https://www.dinamalar.com/news/tamil-nadu-district-news-%s/a-story/1"
TITLE = "ஆட்டோ ஓட்டுநரை தாக்கிய 5 பேர் மீது வழக்கு பதிவு"
FIRST = "திருத்தணி: முன்விரோதம் காரணமாக, ஆட்டோ ஓட்டுநரை தாக்கிய ஐந்து பேர் மீது, போலீசார் வழக்கு பதிந்தனர்.\n"
HOME = f"{TOWN} பகுதியைச் சேர்ந்தவர் ஒருவர், 26. இவர், திருத்தணியில் ஆட்டோ ஓட்டி வருகிறார்."


@pytest.mark.parametrize("url", [SECTION % "thiruvallur", "https://www.dinakaran.com/news/a-story"])
def test_an_event_elsewhere_is_not_ours_because_somebody_lives_here(url):
    assert "it happened at திருத்தணி" in G.article_problem(url, TITLE, FIRST + HOME, OURS)


def test_it_is_ours_when_the_headline_names_the_link():
    assert G.article_problem(SECTION % "thiruvallur", f"{TOWN} ஆட்டோ ஓட்டுநர் திருத்தணியில் தாக்கப்பட்டார்", FIRST + HOME, OURS) == ""


@pytest.mark.parametrize("url, text", [
    (SECTION % OURS[0], FIRST + HOME),                                                       # the paper's own page of this district
    (SECTION % "thiruvallur", f"{TOWN}: ஆட்டோ ஓட்டுநரை தாக்கிய ஐந்து பேர் மீது வழக்கு."),              # reported from our town
    (SECTION % "thiruvallur", f"திருத்தணி: {TOWN} அருகே அணையில் குளித்த மாணவர் ஒருவர் உயிரிழந்தார்."),      # the first sentence puts it at our town
    ("https://www.dinakaran.com/news/a-story", f"புதுக்குடியிருப்பு: {TOWN} பகுதியைச் சேர்ந்தவர் ஒருவர் தாக்கப்பட்டார்."),   # a village nobody knows: not judged
])
def test_our_own_news_still_passes(url, text):
    assert G.article_problem(url, TITLE, text, OURS) == ""


@pytest.mark.parametrize("title, url", [
    ("2026-ல் திருமணம் செய்துகொண்ட பிரபலங்கள்!", "https://example.org/a"), ("ஒரு செய்தி", "https://www.dailythanthi.com/ampstories/photo-story/celebrity-weddings-2026"),
    ("Rewind 2026: மறக்க முடியாத தருணங்கள்", ""), ("இந்த வார ஓடிடி ரிலீஸ்", ""), ("டாப் 10 வீரர்கள் பட்டியல்", ""), ("சினிமா புகைப்பட தொகுப்பு", "")])
def test_star_lists_and_photo_stories_are_no_news(title, url):
    assert "feature" in reviews.why(title, url)


@pytest.mark.parametrize("title", [
    f"Rewind 2026: {TOWN} பகுதியின் முக்கிய நிகழ்வுகள்", "2026-ல் 1,200 பேருக்கு வேலை: கலெக்டர் தகவல்", "இன்ஸ்டா பிரபலங்கள் 2 பேர் கைது",
    "முதல்வர் 2026-ல் அறிவித்த திட்டங்கள்: எதிர்க்கட்சி கேள்வி", "டாப் 10 மாணவர்களுக்கு கலெக்டர் பரிசு", "மீம்ஸ் வெளியிட்டவர் மீது போலீசில் புகார்"])
def test_local_and_political_news_stay(title):
    assert reviews.why(title, "https://example.org/a") == ""


@pytest.mark.skipif("erode" not in OURS, reason="Bhavani and Gobi are Erode's")
def test_a_persons_name_is_not_the_town():
    for t in ("பிரியா பவானி சங்கர் திருமணம்", "Priya Bhavani Shankar wedding", "மைம் கோபி பேட்டி", "ஈரோடு மகேஷ் நிகழ்ச்சி"):
        assert not allnews.has_place(t), t
    for t in ("பவானி அருகே விபத்து", "பவானி சங்கமேஸ்வரர் கோயில்", "கோபி பஸ் நிலையம்", "ஈரோடு கலெக்டர்"):
        assert allnews.has_place(t), t


@pytest.mark.skipif("namakkal" not in OURS, reason="the poet's name holds this district's name")
def test_the_secretariat_building_is_not_our_district():
    assert not allnews.has_place("நாமக்கல் கவிஞர் மாளிகையில் ஆலோசனை") and allnews.has_place("நாமக்கல் கலெக்டர் ஆய்வு")
