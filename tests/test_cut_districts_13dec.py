"""owner 13 Dec 22:21 - Samayam 136694710: one article with the 14 Dec cuts of சேலம், கோவை, திருப்பூர், புதுக்கோட்டை, each in its own
section. Each page takes ONLY its own district's section; a page without a section writes nothing from it. Same file on all 7 pages."""
import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import allnews  # noqa: E402
import cutshare  # noqa: E402
import cutsplit as S  # noqa: E402

TODAY = datetime.date(2026, 12, 13)
RAW = (ROOT / "tests" / "data" / "samayam_136694710.txt").read_text(encoding="utf-8")
TITLE = RAW.split("\n")[0].replace("TITLE: ", "")
TEXT = RAW.split("=====TEXT START=====")[1].split("=====TEXT END=====")[0]
SECTIONS = {"சேலம்": 22, "கோவை": 22, "திருப்பூர்": 13, "புதுக்கோட்டை": 1}


def test_sections_read():
    secs = S.parse_districts(TEXT, TITLE, TODAY)
    assert {b["district"]: len(b["subs"][0]["areas"]) for b in secs} == SECTIONS
    assert all(b["day"] == datetime.date(2026, 12, 14) and b["time"][1] == "காலை 10 – மதியம் 3" for b in secs)
    assert not any("(" in a for b in secs for a in b["subs"][0]["areas"])      # the English names in brackets are left out


def test_each_page_only_its_own_section():
    out = S.build_drafts({"title": TITLE, "text": TEXT}, allnews, cutshare._district(), TODAY)
    mine = next((d for d in SECTIONS if S.own_district(d, allnews)), None)
    if not mine:
        assert out == []
        return
    assert len(out) == 1
    day, d = out[0]
    secs = {b["district"]: b for b in S.parse_districts(TEXT, TITLE, TODAY)}
    others = [a for k, b in secs.items() if k != mine for a in b["subs"][0]["areas"] if a not in secs[mine]["subs"][0]["areas"]]
    assert not any(a in d["caption"] for a in others if len(a) > 6), mine
    assert f"{SECTIONS[mine]} பகுதிகளில்" in d["caption"] and d["tamil_headline"].startswith(cutshare._district())
