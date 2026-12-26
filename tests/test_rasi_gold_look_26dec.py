"""owner 26 Dec: the rasipalan and gold reels - words big enough to read on a phone, no half-empty opening second (checked by eye on
drawn frames; these keep the sizes and the timing)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "goldrate"))
import gold360_render as D      # noqa: E402

R = {"date": "26 டிசம்பர் 2026", "g22": 11665, "g22_prev": 11640, "g24": 12726, "g24_prev": 12700, "silver": 165, "silver_prev": 164,
     "vs": "நேற்றைய விலையைவிட", "week22": [("25 டிச", 11640), ("26 டிச", 11665)], "weeksilver": [("25 டிச", 164), ("26 டிச", 165)]}


def starts(scene):
    return [float(x) for x in re.findall(r'data-a="(-?[0-9.]+),', scene)]


def test_gold_first_frame_has_the_rates_and_the_rest_comes_at_once():
    html = D.reel_page({"name1": "கரூர்", "town": "கரூர்", "handle": "x", "logo": ""}, R)
    gold, silver = html.split('<div class="scene silver">')
    for row in range(3):
        assert re.search(r'class="row" data-a="-1', gold), row
    assert len(re.findall(r'class="row" data-a="-1', gold)) == 3 and len(re.findall(r'class="row" data-a="-1', silver)) == 0
    assert max(starts(gold)) <= 1.05 and D.COVER > 2
    assert min(starts(silver)) >= D.SCENE      # the second screen keeps its own timing


def test_small_words_stay_readable():
    css = D.REEL_CSS
    for sel, px in ((r"\.reel \.bar b", 25), (r"\.reel \.bar span", 24), (r"\.reel \.hl", 25), (r"\.reel \.tip p\.s", 24)):
        assert int(re.search(sel + r"\{font-size:(\d+)px", css).group(1)) >= px, sel
    src = (ROOT / "rasipalan" / "rasi_parrot.py").read_text(encoding="utf-8")
    assert "small{{display:inline" in src and '" two" if len(' in src      # the until-time beside the tithi; a long one on its own line, not shrunk
