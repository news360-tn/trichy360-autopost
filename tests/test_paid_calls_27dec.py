"""owner 27 Dec (the paid AI credit ran out): (a) a power cut whose every area is already filed for its day is refused BEFORE any AI call,
(b) what our own code repairs is never sent back to the paid writer, (c) '24-12-2026' in the article is told by 'டிசம்பர் 24'."""
import datetime
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import allnews  # noqa: E402
import collect  # noqa: E402
import cutshare  # noqa: E402
import draftfix  # noqa: E402
import run  # noqa: E402
import validate as V  # noqa: E402

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
NOW = datetime.datetime.now(IST)
DAY = NOW.date() + datetime.timedelta(days=1)
DIST = collect._cut_district()


def _places(n):
    """known places of this page's district, each read back alone by places_in"""
    out = []
    for w in sorted(allnews.CANON_PLACES):
        if (w.isascii() or " " in w or "." in w or len(w) < 7 or DIST[:4] in w or w.startswith(tuple(getattr(allnews, "OWN_NAMES", ()) or ()))
                or allnews.places_in(w) != {w}):
            continue
        if allnews.places_in(", ".join(out + [w])) == set(out + [w]):
            out.append(w)
        if len(out) == n:
            return out
    pytest.skip("too few known places")


P = _places(5)


def art(places, url="https://example.test/new"):
    return {"title": f"{DIST} மாவட்டத்தில் நாளை ({DAY:%d.%m.%Y}) மின்தடை: {places[0]} பகுதிகள்", "url": url,
            "published": NOW.isoformat(),
            "text": f"பராமரிப்பு பணி காரணமாக நாளை ({DAY:%d.%m.%Y}) காலை 9 மணி முதல் மாலை 5 மணி வரை {', '.join(places)} "
                    "ஆகிய பகுதிகளில் மின் விநியோகம் நிறுத்தப்படும் என மின்வாரியம் தெரிவித்துள்ளது."}


def filed(places, sid="RN-900"):
    return {"story_id": sid, "headline_ta": f"{DIST} மாவட்டத்தில் நாளை ({V._DATE_MONTHS[DAY.month - 1]} {DAY.day}) மின்தடை",
            "researched": NOW.isoformat(), "source": "https://example.test/old",
            "reel_script": f"{DIST} மாவட்டத்தில் நாளை மின்தடை. {', '.join(places)} ஆகிய பகுதிகளில் மின்சாரம் இருக்காது."}


@pytest.fixture(autouse=True)
def nothing_held(monkeypatch):
    monkeypatch.setattr(collect, "_is_held", lambda ids: False)
    monkeypatch.delenv("MANUAL_REPOST", raising=False)
    monkeypatch.delenv("CUT_SPLIT_FORCE", raising=False)


def test_same_areas_same_day_is_refused_before_writing():
    assert collect.cut_filed_before(art(P[:3]), [filed(P[:3])]) == "RN-900"


def test_areas_spread_over_two_filed_cuts_are_covered():
    got = collect.cut_filed_before(art(P[:4]), [filed(P[:2]), filed(P[2:4], "RN-901")])
    assert set(got.split(", ")) == {"RN-900", "RN-901"}


def test_one_new_area_is_written():
    assert collect.cut_filed_before(art(P[:4]), [filed(P[:3])]) == ""


def test_other_day_cancel_and_held_are_written(monkeypatch):
    old = filed(P[:3])
    other = DAY + datetime.timedelta(days=2)
    old["headline_ta"] = f"{DIST} மாவட்டத்தில் {V._DATE_MONTHS[other.month - 1]} {other.day} மின்தடை"
    assert collect.cut_filed_before(art(P[:3]), [old]) == ""
    a = art(P[:3])
    a["title"] = f"{DIST} மாவட்டத்தில் நாளை அறிவிக்கப்பட்ட மின்தடை ரத்து: {P[0]}"
    assert collect.cut_filed_before(a, [filed(P[:3])]) == ""
    monkeypatch.setattr(collect, "_is_held", lambda ids: True)      # its next clean draft may replace the held one
    assert collect.cut_filed_before(art(P[:3]), [filed(P[:3])]) == ""


def test_repost_and_other_news_are_never_stopped(monkeypatch):
    assert collect.cut_filed_before({"title": f"{P[0]} அருகே விபத்து: 2 பேர் காயம்", "text": "கார் மோதியது.", "url": "https://example.test/x"}, [filed(P[:3])]) == ""
    a = art(P[:3])
    monkeypatch.setenv("MANUAL_REPOST", "true")
    monkeypatch.setenv("MANUAL_URL", a["url"])
    assert collect.cut_filed_before(a, [filed(P[:3])]) == ""


def test_refusal_words_keep_the_old_rules():
    why = "duplicate before write: every area is already filed for that day (RN-900)"
    import cut_code
    import powercut
    assert collect.refusal_verdict(why, {}) == "dup"
    assert cut_code.KEEP_REFUSED.search(why)
    assert powercut.refusal_kind("not filed: " + why) == "dup"


def test_check_stands_before_the_writer():
    s = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
    assert s.index("ids_ = cut_filed_before(art, recent)") < s.index("run.write(art_d, today)") < s.index("res = run.write(art, today)")
    assert "if is_dup(art, d, recent):" in s      # the check after writing stays


def test_numeric_date_is_told_by_the_month_name():
    sent = "மின்தடை: பல்வேறு பகுதிகள் 24-12-2026"
    assert not V.re.findall(r"\d+", V._dates_told(sent, "டிசம்பர் 24 அன்று மின்தடை"))
    assert not V.re.findall(r"\d+", V._dates_told("05.01.27 அன்று", "ஜனவரி 5"))
    assert "24-12-2026" in V._dates_told(sent, "டிசம்பர் 25 அன்று மின்தடை")      # a wrong day stays a problem
    assert "24-12-2026" in V._dates_told(sent, "நாளை மின்தடை")
    assert "24-12-2026" in V._dates_told(sent, "டிசம்பர் 2 அன்று 24 பேர்")
    assert V._dates_told("12 பேர் காயம்", "டிசம்பர் 24") == "12 பேர் காயம்"      # a real count is never taken for a date


def test_caption_facts_check_no_longer_asks_for_the_month_number():
    story = "மின்தடை பல்வேறு பகுதிகளில் பராமரிப்பு காரணமாக நிறுத்தம்"
    sent = "மின்தடை: பல்வேறு பகுதிகளில் பராமரிப்பு காரணமாக 24-12-2026 நிறுத்தம் 37 இடங்கள்"
    miss = V.caption_missing_facts("டிசம்பர் 24 மின்தடை பல்வேறு பகுதிகளில்", sent, story)
    assert [m.split(" ")[0] for m in miss if m[0].isdigit()] == ["37"]


def _draft(hl1):
    return {"tamil_headline": f"{P[0]}: பேருந்து மோதியதில் 2 பேர் காயம்", "reel_script": f"{P[0]} அருகே பேருந்து மோதியது.", "caption": "", "category": "விபத்து",
            "slides_spec": {"hl1": hl1, "hl2": "2 பேர் காயம்", "loc": P[0], "slides": []}}


def test_long_cover_line_is_shortened_by_code_and_facts_stay():
    d = _draft(f"{P[0]} அருகே அதிவேகமாக வந்த தனியார் பேருந்து மோதியதில் இரண்டு பேர் காயம்")
    left = draftfix.settle(d, ["hl1 is 70 characters (max 40) - write", "numbers not found in the article: 7", "fact-check: wrong day"], {"title": "", "text": ""})
    assert left == ["numbers not found in the article: 7", "fact-check: wrong day"]
    assert len(d["slides_spec"]["hl1"]) <= 40


def test_ordinary_news_keeps_its_format_problems():
    errs = ["sentence 1 (one-line story) has 14 words; make it", "slides_spec.loc 'x' is only the district: write"]
    assert draftfix.settle(_draft("விபத்து"), list(errs), {"title": "", "text": ""}) == errs


def test_power_cut_format_is_code_work_but_facts_are_not(monkeypatch):
    d = {"tamil_headline": filed(P[:3])["headline_ta"], "english_headline": "Power cut", "category": "மின் தடை", "location": DIST,
         "reel_script": filed(P[:3])["reel_script"], "caption": f"⏰ காலை 9 மணி முதல் மாலை 5 மணி வரை\n📍 {P[0]}, {P[1]}, {P[2]}",
         "slides_spec": {"hl1": "மின்தடை", "hl2": "x", "loc": f"{DIST} மாவட்டம்", "slides": []}}
    before = str(d)
    monkeypatch.setattr(V, "validate", lambda *a, **k: ["sentence 1 (one-line story) has 12 words; make it"])
    monkeypatch.setattr(cutshare, "apply", lambda x, **k: ["voice (owner form)", "cover loc"])
    errs = ["sentence 1 (one-line story) has 14 words; make it", f"slides_spec.loc '{DIST}' is only the district: write", "numbers not found in the article: 77"]
    assert draftfix.settle(d, errs, art(P[:3])) == ["numbers not found in the article: 77"]
    assert str(d) == before      # tried on a copy
    monkeypatch.setattr(cutshare, "apply", lambda x, **k: [])      # the code could not write it: every problem stays
    assert draftfix.settle(d, errs, art(P[:3])) == errs


@pytest.mark.parametrize("fact_ok,calls", [(True, 1), (False, 3)])
def test_paid_writer_is_asked_once_when_code_repairs_the_rest(monkeypatch, fact_ok, calls):
    asked, checked = [], []
    monkeypatch.setattr(run.llm, "ask_json", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no quota")))
    monkeypatch.setattr(run.llm, "claude_available", lambda: True)
    monkeypatch.setattr(run.llm, "ask_claude", lambda *a, **k: (asked.append(1) or _draft("மிக " * 20 + "விபத்து"), "paid"))
    monkeypatch.setattr(run, "autofix", lambda d, **k: d)
    monkeypatch.setattr(run, "day_problems", lambda d, a: [])
    monkeypatch.setattr(run, "validate", lambda *a, **k: ["hl1 is 87 characters (max 40) - write"])
    monkeypatch.setattr(run, "factcheck", lambda d, a: checked.append(1) or ([] if fact_ok else ["fact-check: wrong place"]))
    monkeypatch.setattr(run, "proofread", lambda best, a: best)
    d, _, errs, _ = run.write({"title": "விபத்து", "text": "பேருந்து மோதியது", "published": ""}, "today")
    assert len(asked) == calls and len(checked) == calls      # every accepted draft is still fact-checked
    assert errs == ([] if fact_ok else ["fact-check: wrong place"])
    assert len(d["slides_spec"]["hl1"]) <= 40
