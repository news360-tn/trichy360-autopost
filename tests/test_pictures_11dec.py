"""owner 11 Dec: realistic news pictures (Kovai Minnal style) and the two writer rules taken from Kovai Minnal"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))


def test_picture_template_is_plain_photojournalism():
    import collect
    t = collect.IMG_TEMPLATE
    assert "{scene}" in t and "true-to-life colours" in t and "large and close" in t
    for old in ("TNSTC", "palm", "warm sunlight", "Rich saturated", "named board"):
        assert old not in t
    assert "No text" in t


def test_no_ai_lettering_on_boards():
    src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
    assert "put ONE clear board" not in src and "except the ONE named board" not in src


def test_writer_rules_twist_first_and_name_the_place():
    rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
    assert "THE TWIST FIRST" in rules and "NAME THE PLACE WHERE IT HAPPENED" in rules
    assert rules.index("NAME THE PLACE") < rules.index("\ncaption rules\n") < rules.index("THE TWIST FIRST")
