"""owner 24 Dec: the light sweep is on every news and power-cut reel, never on a condolence and never on the cover (0.9 s)."""
import re
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for _d in ("reel", "research_free", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import newsdesign as ND
import reel4

PAGE = ('<html><head><style>x</style></head><body><div id="hdr"><div class="nm">நாமக்கல் 360</div></div>'
        '<div id="hook"><div class="h1">a</div><div class="h2">b</div></div><div id="mini">m</div></body></html>')


def page(**spec):
    with mock.patch.object(reel4, "_build_html_page", return_value=PAGE):
        return reel4.build_html(dict({"story": "RN-7"}, **spec), [], [{"say": "ஒன்று", "fact": ""}], [], 0, 0, 0, {})


def test_motion_on_news_and_power_cut_not_on_a_condolence():
    news = page(cat="கல்வி", mini="பள்ளியில் ஆண்டு விழா", hook=["பள்ளியில்", "ஆண்டு விழா"])
    cut = page(cat="மின் தடை", mini="நாளை மின்தடை", hook=["ராசிபுரத்தில் நாளை மின்தடை", "காலை 9 – மாலை 5 மணி"])
    calm = page(cat="செய்தி", mini="முன்னாள் MLA காலமானார்", hook=["முன்னாள் MLA", "காலமானார்"])
    assert ND.MOTION_JS in news and ND.MOTION_CSS in news and ND.MOTION_JS in cut
    assert ND.MOTION_JS not in calm and ND.MOTION_CSS not in calm
    assert news.index(ND.TICKER_LOW_CSS) < news.index(ND.MOTION_CSS)


def test_no_light_on_the_cover():
    first = [float(x) for x in re.findall(r"\[(\d+\.\d+)(?:,|\])", ND.MOTION_JS.split("const cut=")[0])]
    assert len(first) >= 3 and min(first) > 0.9
