"""owner 2 Jan 2027: what no court has proved is told as an allegation; the event, the victim, an accident and a court's sentence stay as they are."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import alleged      # noqa: E402
import known_issues      # noqa: E402


def story(head, text="", lines=()):
    return {"headline_ta": head, "reel_script": text or head + ".", "caption": "x",
            "slides_spec": json.dumps({"hl1": head, "hl2": "", "slides": [{"title": "விவரம்", "lines": list(lines)}]}, ensure_ascii=False)}


@pytest.mark.parametrize("before, after", [
    ("நகரில் கஞ்சா விற்ற வாலிபர் கைது", "நகரில் கஞ்சா விற்றதாக வாலிபர் கைது"),
    ("நகை திருடிய 2 பேர் கைது", "நகை திருடியதாக 2 பேர் கைது"),
    ("தாயை திட்டியவரை கொன்ற மகன் கைது", "தாயை திட்டியவரை கொன்றதாக மகன் கைது"),
    ("குளித்தலை அருகில் பணம் வைத்து சூதாடிய ஆறு பேர் கைது", "குளித்தலை அருகில் பணம் வைத்து சூதாடியதாக ஆறு பேர் கைது"),
])
def test_the_deed_of_an_arrested_person_is_an_allegation(before, after):
    out = known_issues.repair(story(before))
    assert out["headline_ta"] == after
    assert json.loads(out["slides_spec"])["hl1"] == after
    assert "accused_as_fact" in [i for i, _ in known_issues.problems(story(before))]
    assert not alleged.told(known_issues.texts(out))
    assert known_issues.repair(out)["headline_ta"] == after      # a second pass changes nothing more


@pytest.mark.parametrize("head", [
    "மனைவியை கொன்ற கணவருக்கு ஆயுள் தண்டனை",      # a court has spoken
    "பஸ் மோதி மாணவர் உயிரிழப்பு",
    "2 கல்லூரிகளில் கொள்ளை: மர்ம நபர்களுக்கு வலை",
    "நகரில் 5 கிலோ கஞ்சா பறிமுதல்",
    "நகரில் இன்று மின்தடை",
])
def test_other_news_stays_as_it_is(head):
    s = story(head)
    assert alleged.repair(s)["headline_ta"] == head and not alleged.told(known_issues.texts(s))


def test_the_writer_is_told_the_same():
    rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
    assert "THE PERSON AS AN ALLEGATION" in rules
