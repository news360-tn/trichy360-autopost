"""owner 30 Dec: a page tells the news of its own district only. Trichy 360 told the crowd at Tirupati ('as at Srirangam in Trichy'), Erode 360 a list of
stars who married, Karur 360 an auction at கபிலர்மலை (Namakkal district) from the paper's Karur page."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import allnews      # noqa: E402
import districtguard as g      # noqa: E402
import post      # noqa: E402
import samename      # noqa: E402

ME = samename.own()
OURS = samename.DISTRICTS[ME][0]
SLUGS = tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",)))
EN = {"trichy": "Trichy", "namakkal": "Namakkal"}.get(ME, ME.capitalize())
FAR = "https://www.dailythanthi.com/news/tamilnadu/some-story-1234567"
OWN_PAGE = f"https://www.dinamalar.com/news/tamil-nadu-district-news-{ME}/some-story/4416175"
OTHERS = [(k, w) for k, ws in g.PAGE_TOWNS.items() if k != ME for w in ws[:3]]


def row(head, script, loc="", source=FAR, location=None, caption=""):
    return {"headline_ta": head, "source": source, "location": f"{EN} district" if location is None else location, "reel_script": script,
            "caption": caption + f"\n📍 {EN} district | 29 December 2026\n#{EN}360 #{OURS}", "slides_spec": json.dumps({"loc": loc}, ensure_ascii=False)}


END = f" மேலும் செய்திகளுக்கு {OURS} த்ரீ சிக்ஸ்டி பக்கத்தை பின்தொடருங்கள்."


def test_a_news_without_a_place_of_ours_is_held():
    got = post.picked_wrong_district(row("2026-ல் திருமணம் செய்துகொண்ட பிரபலங்களின் பட்டியல்", "இந்த ஆண்டு பல பிரபலங்கள் திருமணம் செய்துகொண்டனர். முழுப் பட்டியல் இதோ." + END, "2026"))
    assert "names no place of ours" in got


def test_a_place_of_a_comparison_is_not_the_event_place():
    text = f"கோவிலில் 1.70 லட்சம் பக்தர்கள் காத்திருக்கின்றனர். {OURS} கோவிலைப் போல் இங்கும் சொர்க்கவாசல் தரிசனம் நடந்து வருகிறது."
    assert post.picked_wrong_district(row("கோவிலில் 1.70 லட்சம் பக்தர்கள் காத்திருப்பு", text + END, "திருமலை, திருப்பதி"))
    article = text + " பக்தர்களின் எண்ணிக்கை நாளுக்கு நாள் அதிகரித்து வருகிறது என்று கோவில் அதிகாரிகள் தெரிவித்தனர். கூடுதல் ஏற்பாடுகள் செய்யப்பட்டுள்ளன." * 2
    assert "names no place of ours" in g.article_problem(FAR, "கோவிலில் 1.70 லட்சம் பக்தர்கள் காத்திருப்பு", article, SLUGS)


def test_our_own_news_stays():
    text = f"{OURS} பகுதியில் புதிய மருத்துவமனை கட்டிடம் திறக்கப்பட்டது. பொதுமக்கள் மகிழ்ச்சி தெரிவித்தனர். இந்தக் கட்டிடத்தில் 50 படுக்கைகள் உள்ளன. மருத்துவர்கள் பணியில் உள்ளனர்."
    assert post.picked_wrong_district(row("புதிய மருத்துவமனை கட்டிடம் திறப்பு", text + END, OURS)) == ""
    assert g.article_problem(FAR, "புதிய மருத்துவமனை கட்டிடம் திறப்பு", text * 2, SLUGS) == ""


def test_our_own_page_of_the_paper_needs_no_place_name():
    text = "அரசு பள்ளியில் நூலகம் திறக்கப்பட்டது. தலைமை ஆசிரியர் வரவேற்றார். மாணவர்கள் பங்கேற்றனர்."
    assert post.picked_wrong_district(row("அரசு பள்ளியில் நூலகம் திறப்பு", text + END, "அரசு பள்ளி", source=OWN_PAGE)) == ""


@pytest.mark.parametrize("district,town", OTHERS)
def test_a_town_of_a_sister_district_is_held_even_on_our_page_of_the_paper(district, town):
    head, text = f"{town} தேர்த் திருவிழா: ராட்டினம் அமைக்க ஏலம்", f"{town} கோவில் திருவிழாவுக்கு ராட்டினம் அமைக்க ஏலம் நடந்தது. பலர் பங்கேற்றனர்."
    assert post.picked_wrong_district(row(head, text + END, town, source=OWN_PAGE))
    assert g.article_problem(OWN_PAGE, "திருவிழாவில் ராட்டினம் அமைக்க ஏலம்", f"{town}: {text}", SLUGS)


@pytest.mark.parametrize("town", g.PAGE_TOWNS.get(ME, ()))
def test_our_own_towns_are_never_far(town):
    assert not g.far_town(f"{town} அருகே விபத்து", allnews)
    assert not g.no_place_of_ours(FAR, (f"{town} அருகே விபத்து",), SLUGS)


def test_the_end_of_a_train_way_is_no_event_place():
    other = next(w for k, w in OTHERS if k in ("coimbatore", "tirupur") and k != ME)
    assert not g.far_town(f"சம்பல்பூர் - {other} இடையே வாராந்திர சிறப்பு ரயில்", allnews)


def test_the_filled_in_page_name_is_no_place():
    assert g.bare_page_place(f"{EN} district") and g.bare_page_place(f"{EN} city, {EN}") and g.bare_page_place("")
    assert not g.bare_page_place(OURS) and not g.bare_page_place("Gandhipuram, Coimbatore")


LEADER = ["எடப்பாடி பழனிசாமிக்கு எதிராக வேலுமணி அறிக்கை", "அதிமுக பொதுச்செயலாளர் பதவியை எடப்பாடி ராஜினாமா செய்ய வேண்டும்", "எடப்பாடி பழனிச்சாமி அரசுக்கு கேள்வி"]
TOWN = ["எடப்பாடி அருகே விபத்து", "எடப்பாடியில் எடப்பாடி பழனிசாமி பிரசாரம்", "எடப்பாடி நகராட்சியில் அதிமுக ஆர்ப்பாட்டம்", "எடப்பாடி: அதிமுக கூட்டம்"]


def test_a_leaders_name_is_no_place():
    assert all("எடப்பாடி" not in g.no_leaders(t) for t in LEADER)
    assert all("எடப்பாடி" in g.no_leaders(t) for t in TOWN)


def test_the_article_is_read_once_more_before_posting():
    """the writer can put a place of ours into a news that has none: Salem RN-1111 'எடப்பாடியில் அதிமுக பொதுச்செயலாளர் ...'"""
    import sourcematch
    text = "சென்னை: அதிமுக பொதுச்செயலாளர் எடப்பாடி பழனிசாமி வெளியிட்ட அறிக்கையில் விவசாயிகளுக்கு இழப்பீடு வழங்க வேண்டும் என்று கூறியுள்ளார். பயிர்கள் வாடியதால் விவசாயிகள் கவலையில் உள்ளனர். " * 2
    r = {"source": "https://tamil.oneindia.com/news/chennai/a-story-857469.html", "headline_ta": "விவசாயிகளுக்கு இழப்பீடு வழங்க எடப்பாடி பழனிசாமி வலியுறுத்தல்",
         "reel_script": f"{OURS} பகுதியில் எடப்பாடி பழனிசாமி கோரிக்கை விடுத்தார். விவசாயிகளுக்கு இழப்பீடு வழங்க வேண்டும் என்றார்.", "caption": "", "slides_spec": "{}"}
    a = {"title": "விவசாயிகளுக்கு இழப்பீடு: எடப்பாடி பழனிசாமி கேள்வி", "text": text, "url": r["source"]}
    assert any("not this district's news" in w for w in sourcematch.last(dict(r), lambda *x: None, a))
    ours = dict(a, text=f"{OURS}: {OURS} வந்த எடப்பாடி பழனிசாமி செய்தியாளர்களை சந்தித்தார். " + text.replace("சென்னை: ", ""), title=f"{OURS} வந்த எடப்பாடி பழனிசாமி பேட்டி", url=FAR)
    assert not any("not this district's news" in w for w in sourcematch.last(dict(r, source=FAR), lambda *x: None, ours))
