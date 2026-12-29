"""29 Dec 2026, one week of posts compared with their articles: news of another district that came to a page because a home, a road, a destination or the
paper's own dateline named our city (Salem RN-1118, Coimbatore RN-1496, Madurai 5052 / 7367 / 8196, Ranipet 3535)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import allnews  # noqa: E402
import districtguard as g  # noqa: E402


@pytest.mark.parametrize("text,gone", [
    ("லாரியை சேலம் மாவட்டம், எருமைப்பாளையத்தைச் சோ்ந்த கண்ணன் ஓட்டி வந்தார்.", "சேலம்"),      # the old print's ர்
    ("லாரியை சேலம் மாவட்டம், எருமைப்பாளையத்தைச் சேர்ந்த கண்ணன் ஓட்டி வந்தார்.", "சேலம்"),
    ("ஒரு லாரி கோயம்புத்தூர் நோக்கி சென்று கொண்டிருந்தது.", "கோயம்புத்தூர்"), ("நத்தம் மதுரை ரோட்டில் நின்ற 3 பேரை பிடித்தனர்.", "மதுரை")])
def test_a_home_a_road_or_a_destination_is_no_event_place(text, gone):
    assert gone not in g.bare_lead(text)


def test_the_event_place_stays():
    assert "ஈரோட்டில்" in g.bare_lead("ஈரோட்டில் கார் மோதி ஒருவர் காயமடைந்தார்.") and "கரூரில்" in g.bare_lead("கரூரில் விழா நடந்தது.")


def test_the_section_of_dinamani():
    assert allnews.url_district("https://www.dinamani.com/thiruvallur/2026/Dec/27/heavy-duty-lorry") == "thiruvallur"
    assert allnews.url_district("https://www.dinamani.com/india/2026/Dec/27/x") == "" == allnews.url_district("https://www.dinamani.com/tamilnadu/2026/Dec/27/x")


def test_a_lorry_at_tiruttani_is_not_ours():
    text = ("திருத்தணி அருகே நெல் ஏற்றி வந்த லாரி தேசிய நெடுஞ்சாலையோரம் கவிழ்ந்தது. லாரி காஞ்சிபுரம் நோக்கிப் புறப்பட்டது. இந்த லாரியை சேலம் மாவட்டம், "
            "எருமைப்பாளையத்தைச் சோ்ந்த கண்ணன் (44) ஓட்டி வந்தார்.")
    assert g.article_problem("https://www.dinamani.com/thiruvallur/2026/Dec/27/x", "நெல் மூட்டைகளுடன் வந்த கனரக லாரி கவிழ்ந்து விபத்து", text,
                             tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",))))


PAGES = ROOT / "poster" / "pcpages.json"


@pytest.mark.skipif(not (ROOT / "poster" / "pcnews.py").exists(), reason="this page has no other pages")
@pytest.mark.parametrize("key,section,title,text,ours", [
    ("madurai", "theni", "140 கிலோ கஞ்சா பறிமுதல் மதுரை வாலிபர் கைது", "தேனி: மதுரை சோலைஅழகுபுரத்தை சேர்ந்தவர் ஜெயக்குமார் 24. தேனி பழனிசெட்டிபட்டி போலீசார் காரை மறித்து சோதனை செய்தனர்.", False),
    ("madurai", "dindigul", "புகையிலை விற்ற 3 பேர் கைது", "நத்தம்: நத்தம் போலீசார் ரோந்து சென்றனர். நத்தம் மதுரை ரோட்டில் பள்ளி அருகே நின்ற 3 பேரை பிடித்தனர்.", False),
    ("madurai", "madurai", "விடாமுயற்சியால் சக்தி மசாலா முதலிடம் நிறுவன இயக்குனர் பெருமிதம்", "மதுரை: பெருந்துறையில் நடந்த பிறந்தநாள் விழாவில் இயக்குனர் தெரிவித்தார். ஈரோடு மாவட்டம் பெருந்துறை குன்னத்தூரில் விழா நடந்தது.", False),
    ("madurai", "madurai", "பஸ் மோதி வாலிபர் பலி", "மதுரை: ஒத்தக்கடை அருகே பஸ் மோதி வாலிபர் உயிரிழந்தார். மேலூர் போலீசார் விசாரிக்கின்றனர்.", True),
    ("madurai", "madurai", "மதுரை வாலிபர் கைது", "மதுரை: மதுரை மாட்டுத்தாவணியில் கஞ்சா விற்ற வாலிபரை போலீசார் கைது செய்தனர்.", True),
    ("ranipet", "villupuram", "1,150 கிலோ ரேஷன் அரிசி பறிமுதல்: ராணிப்பேட்டை மாவட்டத்தைச் சோ்ந்தவா் கைது", "விழுப்புரம் மாவட்டம், திருவெண்ணெய்நல்லூா் அருகே ரேஷன் அரிசியைக் கடத்திய ராணிப்பேட்டை மாவட்டத்தைச் சோ்ந்தவா் கைது செய்யப்பட்டாா்.", False)])
def test_the_other_pages(key, section, title, text, ours):
    import pcnews
    import pcpages
    dist = pcpages.District(key, json.loads(PAGES.read_text(encoding="utf-8"))["pages"][key])
    art = {"url": f"https://www.dinamalar.com/news/tamil-nadu-district-news-{section}/x/1", "title": title, "text": text}
    assert bool(pcnews.relevant(dist, art)) is ours
