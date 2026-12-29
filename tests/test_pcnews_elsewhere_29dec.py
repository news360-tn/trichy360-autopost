"""29 Dec 2026 (Ranipet 360): an attack at Tiruttani, Tiruvallur district, was posted because the injured man's home is Arakkonam. Neither the headline
nor the reel said so. Such an event is taken only when its headline names a place of the page's district."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for p in ("poster", "research_free"):
    sys.path.insert(0, str(ROOT / p))
import pcnews  # noqa: E402
import pcpages  # noqa: E402

TV = "https://www.dinamalar.com/news/tamil-nadu-district-news-thiruvallur/a-story/1"
FIRST = "திருத்தணி: முன்விரோதம் காரணமாக, ஆட்டோ ஓட்டுநரை தாக்கிய ஐந்து பேர் மீது வழக்கு.\n"
HOME = "ராணிப்பேட்டை மாவட்டம், அரக்கோணம் பகுதியைச் சேர்ந்தவர் ஒருவர், 26. இவர், திருத்தணியில் ஆட்டோ ஓட்டி வருகிறார்."


def ours(key, title, text, url=TV):
    return pcnews.relevant(pcpages.District(key, pcpages.cfg()["pages"][key]), {"title": title, "text": text, "url": url})


@pytest.mark.parametrize("url", [TV, "https://www.dinakaran.com/news/a-story"])
def test_somebodys_home_does_not_make_it_ours(url):
    assert not ours("ranipet", "ஆட்டோ ஓட்டுநரை தாக்கிய 5 பேர் மீது வழக்கு", FIRST + HOME, url)
    assert not ours("ranipet", "திருத்தணி பெண் உயிரிழப்பு", FIRST + HOME, url)


def test_the_headline_can_name_the_link():
    assert ours("ranipet", "அரக்கோணம் ஆட்டோ ஓட்டுநர் திருத்தணியில் தாக்கப்பட்டார்", FIRST + HOME)


@pytest.mark.parametrize("key, text, url", [
    ("ranipet", "ஆற்காடு: கடைகளில் திருட்டு நடந்தது. போலீசார் விசாரிக்கின்றனர்.", "https://www.dinamalar.com/news/tamil-nadu-district-news-vellore/a-story/1"),
    ("ranipet", "கலவை: கடைகளில் திருட்டு நடந்தது. அரக்கோணம் போலீசார் விசாரிக்கின்றனர்.", "https://www.dinamalar.com/news/tamil-nadu-district-news-vellore/a-story/1"),
    ("madurai", "மேலூர்: கடைகளில் திருட்டு நடந்தது.", "https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/a-story/1"),
])
def test_reports_from_our_own_towns_stay(key, text, url):
    assert ours(key, "கடைகளில் திருட்டு: போலீசார் விசாரணை", text, url)
