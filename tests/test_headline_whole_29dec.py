"""29 Dec 2026 (Ranipet reel): 'திருத்தணியில் ஆட்டோ ஓட்டுநர் மீது தாக்குதல்' was shortened to 'திருத்தணியில் ஆட்டோ மீது தாக்குதல்' - the driver was
attacked, not the auto. A too-long opening headline now loses only words that describe, else it stays whole (the reel wraps it)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
import run  # noqa: E402
import validate as V  # noqa: E402


def fitted(hl1, hl2="", errs=()):
    d = {"slides_spec": {"hl1": hl1, "hl2": hl2}}
    left = run.hl1_finished((d, "m", list(errs), 1))[2]
    return d["slides_spec"]["hl1"], d["slides_spec"]["hl2"], left


# every one of these lost a word that changed what it says ('தர வேண்டாம்' without லஞ்சம், 'பெண்ணுக்கு டிரைவருக்கு வலை', 'உரத்தால் விவசாயிகள்' ...)
@pytest.mark.parametrize("line", [
    "திருத்தணியில் ஆட்டோ ஓட்டுநர் மீது தாக்குதல்", "திருச்சி: அமைச்சர் பெயரில் லஞ்சம் தர வேண்டாம்", "ஈரோட்டில் பெண்ணுக்கு தொல்லை: டிரைவருக்கு வலை",
    "கூட்டாத்துப்பட்டி: பஸ் டிரைவர் தாக்கப்பட்டார்", "மதுரை வழியாக மும்பை - குமரி சிறப்பு ரயில்", "மேட்டுப்பாளையத்தில் 2 மாணவர்கள் உயிரிழப்பு"])
def test_the_opening_line_stays_whole(line):
    assert fitted(line)[0] == line


@pytest.mark.parametrize("line", ["உரத்தால் பாதிக்கப்பட்ட விவசாயிகள்", "எழுத்தாளர் நூல்களை வெளியிட்டார் நேற்று", "மனைவி மற்றும் கள்ளக்காதலன் கைது", "கோரிக்கைகளை வலியுறுத்தி போராட்டம்"])
def test_the_second_line_stays_whole(line):
    assert len(line) > 28 and fitted("சேலம்", line)[1] == line


def test_words_that_only_describe_are_left_out_first():
    assert fitted("சேலம் அருகே தொழிலதிபர் வீட்டில் பெரும் கொள்ளை")[0] == "சேலம் அருகே தொழிலதிபர் வீட்டில் கொள்ளை"
    assert fitted("திருப்பூர் மாவட்டம் காங்கயத்தில் நாளை மின்தடை")[0] == "திருப்பூர் காங்கயத்தில் நாளை மின்தடை"


def test_the_length_problem_is_dropped_and_others_stay():
    line = "திருத்தணியில் ஆட்டோ ஓட்டுநர் மீது தாக்குதல்"
    assert fitted(line, errs=["hl1 is 43 characters (max 40) - x", "slide 1 must have 2-3 lines"])[2] == ["slide 1 must have 2-3 lines"]


def test_even_the_last_cut_keeps_whom_it_is_about():
    cut = V.finish_phrase("திருத்தணியில் ஆட்டோ ஓட்டுநர் மீது தாக்குதல்", 40)
    assert "ஓட்டுநர் மீது" in cut and len(cut) <= 40


def test_a_proofread_with_a_whole_headline_is_not_rejected(monkeypatch):
    line = "திருத்தணியில் ஆட்டோ ஓட்டுநர் மீது தாக்குதல்"
    good = {"slides_spec": {"hl1": line, "hl2": ""}, "caption": "a"}
    monkeypatch.setattr(run.llm, "ask_json", lambda *a, **k: ({"slides_spec": {"hl1": line, "hl2": ""}, "caption": "b"}, "x"))
    monkeypatch.setattr(run, "validate", lambda *a, **k: ["hl1 is 43 characters (max 40) - x"])
    monkeypatch.setattr(run, "factcheck", lambda *a: [])
    d, model, errs, att = run.proofread((good, "m", [], 1), {"text": "t", "title": "t"})
    assert d["caption"] == "b" and errs == [] and "proofread" in model


def test_a_very_long_line_is_cut_without_losing_the_person():
    for line in ("ராணிப்பேட்டை அருகே அரசு பள்ளி மாணவிக்கு தொல்லை கொடுத்த தனியார் நிறுவன ஆசிரியர் கைது",
                 "ராணிப்பேட்டை அருகே அரசு பள்ளி மாணவிக்கு பாலியல் தொல்லை கொடுத்த ஆசிரியர் போக்சோவில் கைது"):      # was '... அரசு பள்ளி போக்சோவில் கைது'
        cut = fitted(line)[0]
        assert len(line) > 64 and len(cut) <= 40 and "ஆசிரியர்" in cut
    assert "தொழிலதிபர் வீட்டில்" in V.finish_phrase("சிங்கம்புணரி அருகே தொழிலதிபர் வீட்டில் பெரும் கொள்ளை")
