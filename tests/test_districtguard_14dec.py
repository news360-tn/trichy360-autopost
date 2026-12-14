"""owner 14 Dec: a story the paper filed under our district but whose own place (location line) is another district is held"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
import districtguard


def test_filed_under_us_but_place_is_other_district(monkeypatch):
    A = districtguard._allnews()
    monkeypatch.setattr(A, "url_district", lambda u: "coimbatore")
    row = {"source": "https://www.dinamani.com/tamilnadu/2026/Dec/14/x", "headline_ta": "மீமிசல் கடற்கரை வழியாக இலங்கைக்கு ஹெராயின் கடத்தல்: 5 பேர் கைது",
           "location": "மீமிசல் கடற்கரை, புதுக்கோட்டை மாவட்டம்", "caption": "x"}
    assert "another district" in districtguard.wrong_district(row, ("coimbatore",))


def _own_word(A):
    for n, v in vars(A).items():
        if n.endswith("_WORDS") and isinstance(v, list):
            for w in v[:6]:
                if isinstance(w, str) and districtguard.own_place(w, A):
                    return w
    return ""


def test_own_place_in_location_or_head_is_kept(monkeypatch):
    A = districtguard._allnews()
    w = _own_word(A)
    assert w
    monkeypatch.setattr(A, "url_district", lambda u: "coimbatore")
    row = {"source": "https://www.dinamani.com/tamilnadu/2026/Dec/14/x", "headline_ta": f"{w} மத்திய சிறையில் கைதிகள் மோதல்", "location": w, "caption": "x"}
    assert districtguard.wrong_district(row, ("coimbatore",)) == ""
