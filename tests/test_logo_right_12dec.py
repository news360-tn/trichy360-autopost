"""owner 12 Dec: gold, rasipalan and top-5 reels - the page / 360 logo on the RIGHT (Instagram shows the profile picture top-left)"""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def test_gold_and_rasi_logo_right():
    g = (ROOT / "goldrate/gold360_render.py").read_text(encoding="utf-8")
    assert '<div class="tl"{a("logo")}>' in g and ".top .tl{{order:9" in g and ".top .brand{{flex:1 1 auto" in g
    assert '<div class="tl"{a("logo")}>' in (ROOT / "rasipalan/rasi360_render.py").read_text(encoding="utf-8")


