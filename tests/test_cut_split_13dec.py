"""owner 13 Dec 21:43 (Coimbatore RN-1181: one notice, cuts on 14 AND 15 Dec with different substations, posted as one reel): a
several-day power-cut notice is written as ONE STORY PER CUT DAY (research_free/cutsplit.py). Same file on all 7 pages."""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import cutsplit as S  # noqa: E402
import cutshare as C  # noqa: E402

TODAY = datetime.date(2026, 12, 13)
D14, D15 = datetime.date(2026, 12, 14), datetime.date(2026, 12, 15)
ART = ("நாளைய மின்தடை (14ம் தேதி)\nபராமரிப்புப் பணிகள் காரணமாக கீழ்க்கண்ட பகுதிகளில் மின்தடை ஏற்படும்.\n"
       "டிசம்பர் 14: காலை 10 மணி முதல் மாலை 3 மணி வரை. முதல் துணை மின் நிலையம்: அலம்பாளையம், செம்மேடு, கீழ்வலசு, மேல்பட்டி.\n"
       "டிசம்பர் 15: காலை 9 மணி முதல் மதியம் 2 மணி வரை. இரண்டாம் துணை மின் நிலையம்: அருணா நகர், காவேரி நகர், முத்து நகர்.")


def test_two_cut_days_found():
    assert S.cut_dates(ART, "நாளைய மின்தடை", TODAY) == [D14, D15]


def test_one_day_notice_not_split():
    one = "நாளை (டிசம்பர் 14) காலை 9 மணி முதல் மின்தடை: அலம்பாளையம், செம்மேடு, கீழ்வலசு."
    assert len(S.cut_dates(one, "மின்தடை", TODAY)) == 1


def test_not_a_power_cut_not_split():
    assert S.cut_dates("டிசம்பர் 14, டிசம்பர் 15 ஆகிய நாட்களில் கண்காட்சி", "கண்காட்சி", TODAY) == []


def test_old_or_far_dates_ignored():
    t = "மின்தடை: டிசம்பர் 14 அன்று. கடந்த நவம்பர் 20 அன்றும் மின்தடை இருந்தது. ஜனவரி 30 அடுத்த பராமரிப்பு."
    assert S.cut_dates(t, "மின்தடை", TODAY) == [D14]


def test_day_words():
    assert S.dated(D14, TODAY) == "நாளை (டிசம்பர் 14)"
    assert S.dated(D15, TODAY) == "(டிசம்பர் 15) நாளை மறுநாள்"      # owner 14 Dec: the day after tomorrow puts its date first


def test_instruction_only_that_day_every_substation():
    t = S.instruction(D15, [D14, D15], "கோவை", TODAY)
    assert "ONLY the cut of டிசம்பர் 15" in t and "டிசம்பர் 14" in t      # the other day is named only to be left out
    assert "(டிசம்பர் 15) நாளை மறுநாள்" in t and "SUBSTATION BY SUBSTATION" in t and "COMPLETE list" in t
    assert "no count, no time" in t      # owner 14 Dec


def test_writer_prompt_carries_instruction():
    import run
    art = {"title": "x", "published": "", "text": "y", "instruction": S.instruction(D14, [D14, D15], "கோவை", TODAY)}
    assert "ONLY the cut of டிசம்பர் 14" in run.prompt(art, str(TODAY))


def _row(head, src="https://www.dinamalar.com/n/4402517"):
    return {"headline_ta": head, "source": src, "researched": "13 Dec 2026, 19:54", "published": "2026-12-13", "story_id": "RN-1"}


def test_other_cut_day_of_same_notice_not_duplicate(monkeypatch):
    import collect
    monkeypatch.delenv(S.FORCE, raising=False)
    d = C._district()
    art = {"url": "https://www.dinamalar.com/n/4402517", "title": "நாளைய மின்தடை", "published": "2026-12-13", "cut_day": D15}
    day15 = {"tamil_headline": f"{d} மாவட்டத்தில் நாளை மறுநாள் (டிசம்பர் 15) 3 பகுதிகளில் மின்தடை", "reel_script": "அருணா நகர், காவேரி நகர், முத்து நகர்."}
    filed14 = _row(f"{d} மாவட்டத்தில் நாளை (டிசம்பர் 14) 4 பகுதிகளில் மின்தடை")
    assert not collect.is_dup(art, day15, [filed14])
    art14 = dict(art, cut_day=D14)
    day14 = dict(day15, tamil_headline=f"{d} மாவட்டத்தில் நாளை (டிசம்பர் 14) 4 பகுதிகளில் மின்தடை")
    assert collect.is_dup(art14, day14, [filed14])      # the SAME day of the same notice is still a duplicate


def test_forced_split_not_duplicate(monkeypatch):
    import collect
    monkeypatch.setenv(S.FORCE, "1")
    d = C._district()
    art14 = {"url": "https://www.dinamalar.com/n/4402517", "title": "நாளைய மின்தடை", "published": "2026-12-13", "cut_day": D14}
    day14 = {"tamil_headline": f"{d} மாவட்டத்தில் நாளை (டிசம்பர் 14) 4 பகுதிகளில் மின்தடை", "reel_script": "x"}
    assert not collect.is_dup(art14, day14, [_row(f"{d} மாவட்டத்தில் நாளை (டிசம்பர் 14) கூடுதல் 3 பகுதிகளில் மின்தடை")])


def test_split_days_detected_by_collect(monkeypatch):
    import collect

    class _On13Dec(datetime.datetime):
        """'now' is the evening of 13 Dec: the test no longer depends on the day it runs (on 15 Dec it found only 1 day)"""
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 13, 20, 0, tzinfo=tz)

    monkeypatch.setattr(collect.datetime, "datetime", _On13Dec)
    art = {"title": "நாளைய மின்தடை (14ம் தேதி)", "text": ART}
    assert collect._cut_split_days(art) == [D14, D15]


def test_second_day_headline_kept_as_naalai_marunaal():
    d = C._district()
    now = datetime.datetime(2026, 12, 13, 21, 50, tzinfo=C.IST)
    st = {"tamil_headline": f"{d} மாவட்டத்தில் நாளை மறுநாள் (டிசம்பர் 15) 3 பகுதிகளில் மின்தடை: காலை 9 – மதியம் 2", "category": "மின் தடை",
          "reel_script": "நாளை மறுநாள் டிசம்பர் 15ஆம் தேதி காலை 9 மணி முதல் மதியம் 2 மணி வரை மின்தடை. இரண்டாம் துணை மின் நிலையம்: அருணா நகர், காவேரி நகர், முத்து நகர்.",
          "caption": f"⚡ x\n\n🏘️ இரண்டாம் துணை மின் நிலையம்: அருணா நகர், காவேரி நகர், முத்து நகர்.\n\n#A",
          "slides_spec": {"v": 3, "hl1": "x", "hl2": "y", "slides": []}}
    C.apply(st, recent=[], now=now)
    assert re.search(r"( மாவட்டத்தில்| பகுதியில்| பகுதிகளில்) \(டிசம்பர் 15\) நாளை மறுநாள் மின்தடை$", st["tamil_headline"].split(": ")[0]), st["tamil_headline"]      # owner 15 Dec: '<district> <main area> பகுதியில் <when> மின்தடை'
    assert "📌" not in st["caption"].split(chr(10))[1]      # owner 18 Dec: no area-count line
    assert "அருணா நகர், காவேரி நகர், முத்து நகர்" in st["caption"]      # the caption keeps the full list
    sp = st["slides_spec"] if isinstance(st["slides_spec"], dict) else json.loads(st["slides_spec"])
    assert st["tamil_headline"].startswith(sp["hl1"].split(" நாளை")[0].split(" (")[0]) and "மின்தடை" in sp["hl1"] and len(sp["hl1"]) <= 64, sp      # owner 15 Dec: a headline over 64 gets the short cover form
    assert sp["hl2"] == "காலை 9 மணி முதல் மதியம் 2 மணி வரை" and sp["box"] == "இரண்டாம் துணை மின் நிலையம்"
