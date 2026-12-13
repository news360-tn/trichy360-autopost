"""owner 13 Dec: Trichy had 1 candidate in the 08:33 / 12:33 rounds. Dinakaran changed its district links
('trichy_111226_1' -> 'trichy-111226-1', Karur the same), so its listing gave 0 links for weeks; Trichy had no OneIndia
district listing (tamil.oneindia.com/news/trichirappalli/); a Maalaimalar panchangam page was taken as district news."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "research_free"
sys.path.insert(0, str(HERE))
CFGS = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))


def test_dinakaran_link_pattern_takes_new_and_old_links():
    for c in CFGS:
        if "dinakaran.com/district/" not in c["url"]:
            continue
        rx = re.compile(c["link_regex"])
        page = c["url"]
        slugs = ("trichy", "karur", "erode", "tiruppur", "coimbatore", "kovai", "namakkal")
        new = [m.group(1) for slug in slugs for m in rx.finditer(f'<a href="https://www.dinakaran.com/district/{slug}-111226-1/">')]
        old = [m.group(1) for slug in slugs for m in rx.finditer(f'<a href="https://www.dinakaran.com/district/{slug}_301026_3/">')]
        assert new, f"{page}: the new 'name-ddmmyy-n' links are not matched"
        assert old, f"{page}: the old 'name_ddmmyy_n' links are not matched"


def test_panchangam_is_not_news():
    import collect
    assert collect.low_interest("Today Panchangam மற்றும் முக்கிய நிகழ்வுகள்- 13 டிசம்பர் 2026: வளர்பிறை சதுர்த்தி",
                                "https://www.maalaimalar.com/spirituality/today-panchangam-and-important-events-december-13")
    assert collect.low_interest("இன்றைய பஞ்சாங்கம்", "https://www.dailythanthi.com/x")
    assert not collect.low_interest("லாரி மோதி இருவர் பலி", "https://www.dailythanthi.com/news/tamilnadu/lorry-accident")


def test_trichy_has_oneindia_district_listing():
    c = next(c for c in CFGS if "tamil.oneindia.com/news/trichirappalli/" in c["url"])
    rx = re.compile(c["link_regex"])
    assert rx.search('href="/news/trichirappalli/youth-caught-in-lalgudi-after-5-months-851713.html"')
    assert not rx.search('href="/news/chennai/something-851713.html"')
    import allnews
    assert allnews.trichy_url("https://tamil.oneindia.com/news/trichirappalli/youth-caught-851713.html")
    assert allnews.trichy_url("https://www.dinakaran.com/district/trichy-111226-1/")
