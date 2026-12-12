"""owner 12 Dec: gold, rasipalan and top-5 reels - the page / 360 logo on the RIGHT (Instagram shows the profile picture top-left)"""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def test_gold_and_rasi_logo_right():
    g = (ROOT / "goldrate/gold360_render.py").read_text(encoding="utf-8")
    assert '<div class="tl"{a("logo")}>' in g and ".top .tl{{order:9" in g and ".top .brand{{flex:1 1 auto" in g
    assert '<div class="tl"{a("logo")}>' in (ROOT / "rasipalan/rasi360_render.py").read_text(encoding="utf-8")


def test_top5_logo_right():
    band = re.search(r"\.band\{\{(.*?)\}\}", (ROOT / "poster/top5.py").read_text(encoding="utf-8"), re.S).group(1)
    assert "flex-direction:row-reverse" in band and "justify-content:space-between" in band
