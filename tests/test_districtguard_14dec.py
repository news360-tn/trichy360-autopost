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


# owner 14 Dec (Coimbatore fix ported to every page): the reel's own place (slides_spec loc) and the caption's 📍 இடம் line outrank
# the paper's section and a road name in the headline; English district names count too (OTHER_EN); a failed check holds the news
OTHER_TA = "மீமிசல் கடற்கரை, புதுக்கோட்டை மாவட்டம்"


def _other_en(A):
    return next(w for w in ("madurai", "chennai", "vellore", "thanjavur") if w in getattr(A, "OTHER_EN", ()))


def test_reel_place_of_another_district_outranks_our_headline(monkeypatch):
    A = districtguard._allnews()
    w = _own_word(A)
    monkeypatch.setattr(A, "url_district", lambda u: "coimbatore")
    row = {"source": "https://www.dinamani.com/tamilnadu/2026/Dec/14/x", "headline_ta": f"{w} சாலையில் ரவுண்டானா கோரிக்கை",
           "location": OTHER_TA, "caption": "கோரிக்கை", "slides_spec": '{"loc": "' + OTHER_TA + '"}'}
    assert "another district" in districtguard.wrong_district(row, ("coimbatore",))


def test_caption_place_line_outranks_our_headline(monkeypatch):
    A = districtguard._allnews()
    w = _own_word(A)
    monkeypatch.setattr(A, "url_district", lambda u: "coimbatore")
    row = {"source": "https://www.dinamani.com/tamilnadu/2026/Dec/14/x", "headline_ta": f"{w} சாலையில் ரவுண்டானா கோரிக்கை", "location": "Chennai",
           "caption": "🚧 செய்தி விவரம்\n📍 இடம்: " + OTHER_TA, "slides_spec": "{}"}
    assert "another district" in districtguard.wrong_district(row, ("coimbatore",))


def test_english_other_district_place_is_held(monkeypatch):
    A = districtguard._allnews()
    en = _other_en(A).title()
    assert districtguard.other_place(f"{en}, Tamil Nadu", A)
    monkeypatch.setattr(A, "url_district", lambda u: "coimbatore")
    row = {"source": "https://www.dinamani.com/tamilnadu/2026/Dec/14/x", "headline_ta": "சாலையில் ரவுண்டானா கோரிக்கை",
           "location": f"{en}, Tamil Nadu", "slides_spec": '{"loc": "' + en + ', Tamil Nadu"}', "caption": "Public request"}
    assert "another district" in districtguard.wrong_district(row, ("coimbatore",))


def test_our_place_in_reel_place_is_kept(monkeypatch):
    A = districtguard._allnews()
    w = _own_word(A)
    monkeypatch.setattr(A, "url_district", lambda u: "coimbatore")
    row = {"source": "https://www.dinamani.com/tamilnadu/2026/Dec/14/x", "headline_ta": f"{w} பகுதியில் போக்குவரத்து மாற்றம்",
           "location": w, "caption": f"{w} பகுதியில் போக்குவரத்து மாற்றம்", "slides_spec": '{"loc": "' + w + '"}'}
    assert districtguard.wrong_district(row, ("coimbatore",)) == ""


def test_district_guard_failure_is_held(monkeypatch):
    def broken():
        raise RuntimeError("place database unavailable")
    monkeypatch.setattr(districtguard, "_allnews", broken)
    assert districtguard.wrong_district({"source": "https://example.com/story", "headline_ta": "செய்தி"}, ("coimbatore",)).startswith("held: district validation")


def test_picked_story_guard_failure_is_held(monkeypatch):
    import allnews
    import post

    def broken(_):
        raise RuntimeError("place database unavailable")
    monkeypatch.setattr(allnews, "other_district", broken)
    assert post.picked_wrong_district({"headline_ta": "செய்தி"}).startswith("held: district validation")
