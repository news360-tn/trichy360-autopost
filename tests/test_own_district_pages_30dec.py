"""owner 30 Dec: Kallakurichi 360 told two reports of திருவெண்ணெய்நல்லூர் (Viluppuram district), news360.tn a notice of the Theni office."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import districtguard as g      # noqa: E402
import pcnews      # noqa: E402
import pcpages      # noqa: E402
import statewide      # noqa: E402

PAGES = json.loads((ROOT / "poster" / "pcpages.json").read_text(encoding="utf-8"))
PAGES = PAGES.get("pages") or PAGES


def dist(k):
    return pcpages.District(k, PAGES[k])


def art(paper, title, text):
    return {"url": f"https://www.dinamalar.com/news/tamil-nadu-district-news-{paper}/x/4415055", "title": title, "text": text}


def test_a_town_of_viluppuram_is_not_kallakurichis():
    text = "திருவெண்ணெய்நல்லுார்: திருவெண்ணெய்நல்லுார் அருகே கரும்பு லோடு ஏற்றி வந்த டிராக்டர் டிப்பர் கவிழ்ந்த விபத்தில் கூலித் தொழிலாளி இறந்தார்."
    assert not pcnews.relevant(dist("kallakurichi"), art("viluppuram", "டிராக்டர் டிப்பர் கவிழ்ந்து தொழிலாளி பலி", text))
    for w in ("திருவெண்ணெய்நல்லூர்", "பெரியசெவலை", "அரகண்டநல்லூர்"):
        assert not dist("kallakurichi").has_place(w)
    assert not dist("ranipet").has_place("திருவலம்")      # Katpadi taluk, Vellore district


def test_the_districts_own_news_stays():
    assert pcnews.relevant(dist("kallakurichi"), art("viluppuram", "லாரி மோதி வாலிபர் பலி", "உளுந்தூர்பேட்டை: உளுந்தூர்பேட்டை அருகே லாரி மோதி வாலிபர் இறந்தார்."))
    assert pcnews.relevant(dist("ranipet"), art("vellore", "லாரி மோதி வாலிபர் பலி", "சோளிங்கர்: சோளிங்கர் அருகே லாரி மோதி வாலிபர் இறந்தார்."))


@pytest.mark.parametrize("k", ["madurai", "ranipet", "kallakurichi"])
def test_a_page_knows_the_towns_of_all_the_other_pages(k):
    own, other = pcnews.places_of(dist(k))
    assert "கபிலர்மலை" in other and "தொண்டாமுத்தூர்" in other
    assert not set(g.PAGE_TOWNS[k]) & other


def test_a_notice_of_one_district_is_not_statewide():
    title = "தனித்தேர்வர்கள் ஜன., 7க்குள் விண்ணப்பிக்கலாம்"
    text = "தேனி: ஜன., 7க்குள் விண்ணப்பிக்கலாம் என மாவட்ட அலுவலகம் தெரிவித்துள்ளது. தேனி சேவை மையத்துக்கு நேரில் சென்று விண்ணப்பிக்க வேண்டும்."
    assert statewide.district_notice(title, text) == "தேனி"
    assert statewide.district_notice(title, "சேலம் மாவட்டத்தில் தனித்தேர்வர்கள் ஜன., 7க்குள் விண்ணப்பிக்கலாம் என முதன்மைக் கல்வி அலுவலர் தெரிவித்தார்.") == "சேலம்"


@pytest.mark.parametrize("text", [
    "சென்னை: பெட்ரோல் மற்றும் டீசல் விலை தினமும் மாற்றி அமைக்கப்படுகிறது.",
    "தேனி: அரசு பொதுத்தேர்வை தனித்தேர்வர்களாக எழுத ஜன., 7க்குள் விண்ணப்பிக்கலாம். மாவட்டம் வாரியாக அரசு தேர்வுகள் இயக்கக சேவை மையங்கள் அமைக்கப்பட்டுள்ளன.",
    "தேனி: தனித்தேர்வர்கள் ஜன., 7க்குள் விண்ணப்பிக்கலாம். மற்ற விவரங்களை www.dge.tn.gov.in என்ற இணையதளத்தில் தெரிந்து கொள்ளலாம்.",
    "தேனி: தமிழகம் முழுவதும் தனித்தேர்வர்கள் ஜன., 7க்குள் விண்ணப்பிக்கலாம்.",
    "பிஎம் கிசான் திட்டத்தில் விவசாயிகளுக்கு ரூ.2,000 வழங்கப்படுகிறது.",
    "சேலம், ஈரோடு, நாமக்கல் மாவட்டங்களில் நாளை கனமழை பெய்ய வாய்ப்பு உள்ளது."])
def test_statewide_news_stays(text):
    assert statewide.district_notice("விண்ணப்பிக்கலாம்", text) == ""
