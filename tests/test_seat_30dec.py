"""owner 30 Dec: Trichy RN-770 said 'திருச்சி எம்பி அருண் நேரு'; the article has 'திமுக எம்பி அருண் நேரு' (his seat is Perambalur)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import samename      # noqa: E402
import sourcematch as S      # noqa: E402

TOWN = samename.DISTRICTS[samename.own()][0]
ART = f"{TOWN}: இரண்டு பிஸ்கட்களுக்காக கட்சியை அடகு வைத்தவர் என்று திமுக எம்பி அருண் நேரு பதிலடி கொடுத்துள்ளார். தேர்தலில் திமுக எம்.பி. அருண் நேரு 148 வாக்குகள் பெற்று வெற்றி பெற்றார். " * 2


def draft(**k):
    d = {"tamil_headline": f"{TOWN} எம்பி அருண் நேரு பதிலடி", "reel_script": f"{TOWN} எம்பி அருண் நேரு பதிலடி கொடுத்தார். தேர்தலில் 148 வாக்குகள் பெற்று வெற்றி பெற்றார்.",
         "caption": f"தேர்தலில் {TOWN} திமுக எம்பி அருண் நேரு 148 வாக்குகள் பெற்று வெற்றி பெற்றார்.", "slides_spec": {"hl1": f"{TOWN} எம்பி அருண் நேரு வெற்றி", "slides": []}}
    return dict(d, **k)


def test_a_seat_the_article_does_not_give_is_left_out():
    d = S.repair(draft(), ART, "திமுக எம்பி அருண் நேரு பதிலடி")
    assert d["reel_script"].startswith("எம்பி அருண் நேரு") and "148 வாக்குகள்" in d["reel_script"]
    assert "திமுக எம்பி அருண் நேரு" in d["caption"] and f"{TOWN} திமுக" not in d["caption"]
    assert d["tamil_headline"].startswith(f"{TOWN}: எம்பி") and d["slides_spec"]["hl1"].startswith(f"{TOWN}: எம்பி")


@pytest.mark.parametrize("extra", ["{t} எம்.பி. துரை வைகோ", "{t} தொகுதி எம்.பி. துரை வைகோ", "{t} கிழக்கு எம்.எல்.ஏ. துரை வைகோ", "{t} நாடாளுமன்ற உறுப்பினர் துரை வைகோ"])
def test_a_seat_of_the_article_stays(extra):
    d = S.repair(draft(), extra.format(t=TOWN) + " மனு அளித்தார். " + ART.replace(TOWN, ""), "")
    assert d["reel_script"].startswith(f"{TOWN} எம்பி") and d["slides_spec"]["hl1"].startswith(f"{TOWN} எம்பி")


@pytest.mark.parametrize("text", ["{t} எம்எல்ஏ அலுவலகம் முன்பு போராட்டம்", "{l} எம்பி அருண் நேரு பேட்டி", "{t} எம்பிஏ மாணவர் சாதனை", "{t} மாநகராட்சி ஆணையர் ஆய்வு"])
def test_other_words_stay(text):
    t = text.format(t=TOWN, l=samename._stem(TOWN) + "ில்")
    assert S.no_made_up_seat(t, ART) == t


def test_without_an_article_nothing_is_changed():
    assert S.repair(draft(), "", "")["reel_script"].startswith(f"{TOWN} எம்பி")
