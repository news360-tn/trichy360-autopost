"""owner 18 Dec: on the gold rate post a price that went DOWN (குறைவு) is shown GREEN, a price that went UP (உயர்வு) is shown RED."""
import re
from pathlib import Path

G = Path(__file__).resolve().parent.parent / "goldrate"
GREEN = {"#2E9E5B", "#27D46A", "#1FA35A"}
RED = {"#E53935", "#FF3B3B", "#D8262E"}


def test_gold360_down_green_up_red():
    import sys
    sys.path.insert(0, str(G))
    import gold360_render as R
    assert R.DOWN.upper() in GREEN and R.UP.upper() in RED


def test_gold_render_down_green_up_red():
    src = (G / "gold_render.py").read_text(encoding="utf-8")
    for cls in ("head", "pill"):
        down = re.search(r"\." + cls + r"\.down\{\{[^}]*?(#[0-9A-Fa-f]{6})", src).group(1).upper()
        up = re.search(r"\." + cls + r"\.up\{\{[^}]*?(#[0-9A-Fa-f]{6})", src).group(1).upper()
        assert down in GREEN, (cls, down)
        assert up in RED, (cls, up)
