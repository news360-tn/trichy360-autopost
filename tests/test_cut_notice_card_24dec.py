"""owner 24 Dec: the power-cut notice keeps the day, the date and the time on every page; nothing uncertain is shown."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("reel", "research_free", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import newsdesign as ND


def facts(hook, *say):
    return ND.cut_facts({"hook": list(hook)}, [{"say": s} for s in say])


def test_day_date_time_and_count():
    c = facts(["மணப்பாறையில் நாளை மின்தடை", "காலை 9.45 – மாலை 4 மணி • 26 பகுதிகள்", "📍 அ, ஆ, இ + 23 பகுதிகள்"],
              "மணப்பாறையில் நாளை, டிசம்பர் 25 அன்று மின்தடை.", "காலை 9.45 மணி முதல் மாலை 4 மணி வரை.")
    assert c["day"] == "நாளை, டிசம்பர் 25" and c["time"] == c["panel_time"] == "காலை 9.45 – மாலை 4 மணி"
    assert c["areas"] == "📍 அ, ஆ, இ உள்ளிட்ட 26 பகுதிகள்"


def test_uncertain_facts_are_left_out():
    two = facts(["நாளை மின்தடை", "காலை 9 – மாலை 5 மணி"], "டிசம்பர் 25 அன்றும் டிசம்பர் 26 அன்றும்.", "காலை 9 மணி முதல் 2 மணி வரை, 3 மணி முதல் 5 மணி வரை.")
    assert two["date"] == "" and two["day"] == "நாளை" and two["panel_time"] == ""
    none = facts(["மின்தடை"])
    assert not any(none.values())
    kept = facts(["கோவை உட்பட 32 பகுதிகளில் நாளை", "காலை 9 – மாலை 5 மணி", "📍 அ, ஆ + 28 பகுதிகள்"])
    assert kept["areas"] == "📍 அ, ஆ + 28 பகுதிகள்"      # the total is not in the time line: the box stays as written


def test_a_long_time_is_said_short():
    assert facts(["x", "காலை 10 மணி முதல் மதியம் 12.30 மணி வரை"])["time"] == "காலை 10 – மதியம் 12.30 மணி"


def test_css_and_script_are_complete():
    css, js = ND.cut_notice({"hook": ["நாளை மின்தடை", "காலை 9 – மாலை 5 மணி"]}, [{"say": "டிசம்பர் 25 அன்று"}])
    assert "மின்தடை அறிவிப்பு • டிசம்பர் 25" in css and "__" not in js and js.count("<script>") == js.count("</script>") == 1
