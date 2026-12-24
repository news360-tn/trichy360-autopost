"""owner 24 Dec: the reel header at its 23 Dec size - not a thin line, not a big brand; on the red band the place sits inside, above the yellow edge."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("reel", "research_free", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import newsdesign as ND


def px(css, sel, prop):
    return int(re.search(re.escape(sel) + r"\{[^}]*?\b" + prop + r":(\d+)px", css).group(1))


def test_the_page_name_keeps_its_medium_size():
    assert px(ND.CSS, "#hdr .nm", "font-size") == 52 and "#hdr .nm{" not in ND.HEAD_BAND_CSS
    assert px(ND.HEAD_BOX_CSS, "#hdr .nm", "font-size") == 48
    assert not hasattr(ND, "HEAD_ORDER_JS")
    assert "HEAD_ORDER_JS" not in (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")


def test_the_band_starts_above_the_ring_around_the_logo():
    ring_top = px(ND.HEAD_BAND_CSS, "#plogo", "top") - 16      # reel/clock360.py draws the ring 16 px outside the logo
    assert px(ND.HEAD_BAND_CSS, "body::before", "top") + 15 <= ring_top


def test_the_band_is_not_a_thin_line():
    assert px(ND.HEAD_BAND_CSS, "body::before", "height") >= px(ND.CSS, "body::before", "height") == 208


def test_the_place_and_the_ai_label_sit_inside_the_band():
    c = ND.HEAD_BAND_CSS
    bottom = px(c, "body::before", "top") + px(c, "body::before", "height")      # where the yellow edge starts
    assert px(c, "#pin", "top") + 64 <= bottom - 10 and px(c, "#ailbl", "top") + 42 <= bottom - 10
    assert px(c, "#ailbl", "top") >= px(c, "#plogo", "top") + 112 + 16      # below the ring around the logo
