"""owner 26 Dec: the daily rasipalan - whole lines only, one list of lucky rasis, the cards inside the mat, no second table box."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("rasipalan", "goldrate", "research_free"):
    sys.path.insert(0, str(ROOT / _d))
import rasi_parrot as PR      # noqa: E402
import rasi_writer as W      # noqa: E402

SRC = [{"name": "x", "rasis": {r: "மூலம்" for r in W.RASI}}]


def _data(**first):
    base = {"stars": 4, "work": "முயற்சிகள் வெற்றி பெறும்", "money": "வருமானம் உயரும்", "family": "வீட்டில் அமைதி நிலவும்", "health": "உடல்நலம் சீராக இருக்கும்"}
    rows = [dict(base, rasi=r) for r in W.RASI]
    rows[0].update(first)
    return {"rasis": rows}


def test_a_line_cut_short_is_sent_back():
    assert W.check(_data(), SRC, "தனுசு") == []
    for bad in ("தொழில் முதலீடு தள்ளி", "வியாபார வரவு நிலைமையில", "உடல் நலம் சீராக", "குடும்பம் மகிழ்ச்சியுடன்", "புதிய திட்டங்கள் தவிர்க்க"):
        assert any("unfinished" in e for e in W.check(_data(work=bad), SRC, "தனுசு")), bad
    assert any("fear word" in e for e in W.check(_data(money="நிதி இழப்பு வாய்ப்பு"), SRC, "தனுசு"))


def test_the_safe_lines_pass_and_replace_a_cut_line():
    for f, levels in W.SAFE.items():
        for t in (x for v in levels.values() for x in v):
            assert not W.UNFINISHED.search(t) and not any(z in t for z in W.FEAR), t
    d = _data(work="தொழில் முதலீடு தள்ளி")
    assert W.repair(d, W.check(d, SRC, "தனுசு"), SRC, "தனுசு", log=lambda *a: None) == []


def test_one_list_of_lucky_rasis_and_equal_stars_take_turns():
    rs = [dict(r, stars=2 if r["rasi"] == "தனுசு" else 4) for r in _data()["rasis"]]
    days = {tuple(W.lucky(rs, f"2026-12-{d:02d}")) for d in range(20, 27)}
    assert len(days) == 7 and all(len(x) == 3 and 8 not in x for x in days)
    rs[5]["stars"] = 5
    assert W.lucky(rs, "2026-12-26")[0] == 5
    best, hook, *_ = PR.lines({}, {"date": "2026-12-26", "chandrashtamam": "தனுசு"}, rs)
    assert best == W.lucky(rs, "2026-12-26") and all(rs[i]["rasi"] in hook for i in best)
    src = (ROOT / "rasipalan" / "rasi_daily.py").read_text(encoding="utf-8")
    assert "writer.lucky(rs, day)" in src and "hook(rs)" not in src


def test_cards_stand_in_the_middle_of_the_mat():
    left, right = 292 + 17, 1080 - 18 - 17      # the mat's inner edge
    a, b = PR.card_x(0) - left, right - (PR.card_x(11) + PR.SMALL_W)
    assert a >= 8 and abs(a - b) <= 1
    m = re.search(r"\.mat\{[^}]*top:(\d+)px;height:(\d+)px", PR.CSS)
    assert abs((int(m[1]) + int(m[2]) / 2) - (PR.SMALL_Y + PR.SMALL_H / 2)) <= 1


def test_only_the_full_width_table_is_drawn():
    src = (ROOT / "rasipalan" / "rasi_parrot.py").read_text(encoding="utf-8")
    assert '<div class="table"></div>' not in src and '<div class="table" style=' in src


def test_neighbour_list_address():
    import cutsplit
    assert "pudukottai" in cutsplit.EXTRA_PAGES["trichy"] and "pudukkottai" not in cutsplit.EXTRA_PAGES["trichy"]


def test_a_long_rasi_name_shrinks_to_its_lucky_tile():
    """விருச்சிகம் ran out of its tile and was cut at the card's edge on the cover"""
    src = (ROOT / "rasipalan" / "rasi_parrot.py").read_text(encoding="utf-8")
    assert '<div class="n fit">{E(rasis[i]["rasi"])}' in src
