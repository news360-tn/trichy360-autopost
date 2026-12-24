"""owner 24 Dec: the news is bigger than the brand in the reel header - the page name is a small word on the date line."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("reel", "research_free", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import newsdesign as ND


def size(css, sel):
    return int(re.search(re.escape(sel) + r"\{[^}]*font-size:(\d+)px", css).group(1))


def test_the_place_is_bigger_than_the_page_name():
    for css in ND.LOOKS.values():
        assert "#hdr .nm{font-size:1em" in css      # the page name follows the date line's size
        assert size(css, "#hdr .sub") <= 36 < size(css, "#pin .tag") <= size(css, "#pin")


def test_a_long_place_drops_the_news_word_never_its_own_letters():
    js = ND.HEAD_ORDER_JS
    assert "insertBefore(nm" in js and "sp.scrollWidth>sp.clientWidth+1" in js and "if(over())tg.remove()" in js
    src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
    assert "newsdesign.HEAD_ORDER_JS + newsdesign.HEAD_FIT_JS" in src


def test_breaking_news_keeps_its_place_in_the_row():
    assert "c.dataset.live" in ND.HEAD_ORDER_JS and "lim=1016-c.offsetWidth-24" in ND.HEAD_ORDER_JS
