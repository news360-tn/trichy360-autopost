"""owner 14 Dec - the power-cut copy format on all 7 pages (Karur 15 Dec example; only district, date, time, substations and areas change):
  headline 'கரூர் மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை' / time on screen only / small box of the substations on screen only /
  voice = opening, reason, per substation '<name> துணை மின் நிலையம்.' + its areas - nothing else (no count, no time).
Also: verify reads the posted story's script (Ce68c8bd / RN-1198), a notice tried again stays tracked, a notice that adds areas is
no duplicate (per AREA + DAY), and one Dinamalar article in two link forms is one item."""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import cutshare as C  # noqa: E402
import cutsplit as S  # noqa: E402

IST = C.IST
TODAY = datetime.date(2026, 12, 14)
NOW = datetime.datetime(2026, 12, 14, 9, 0, tzinfo=IST)
D = C._district()      # each page's own district (the Karur page reads the example word for word)
TIME = ("காலை 10 மணி முதல் மதியம் 3 மணி வரை", "காலை 10 – மதியம் 3")
SUB1 = ("மாலைக்கோவிலூர்", "மாலைக்கோவிலூர், செல்லிபாளையம், கனகபுரி, கேத்தம்பட்டி, கோவிலூர், சின்னக்கரியம்பட்டி, பெரியகரியம்பட்டி, செண்பகனம், "
        "வரிகாபட்டி, மாடு ரெட்டிபட்டி, மூளாபட்டி, நல்லகுமாரன்பட்டி, நாகம்பள்ளி, கே. வெங்கடாபுரம்")
SUB2 = ("கவல்காரன்பட்டி", "பொம்மநாயக்கன்பட்டி, ராஜன் காலனி, கவல்காரன்பட்டி, கீழவெளியூர், கல்லடை, மேலவெளியூர், ஆர்.டி. மலை, குளுத்தேரி, "
        "ஏடியாபட்டி, பிள்ளூர், சின்னபனையூர், பத்திரிப்பட்டி")
SUBS = [{"name": n, "areas": a.split(", "), "office": ""} for n, a in (SUB1, SUB2)]
BOX = "மாலைக்கோவிலூர் துணை மின் நிலையம், கவல்காரன்பட்டி துணை மின் நிலையம்"


def voice(day_word):
    return ("பராமரிப்பு பணி காரணமாக இந்த மின்தடை. "
            "மாலைக்கோவிலூர் துணை மின் நிலையம். "
            f"{SUB1[1]}. "
            "கவல்காரன்பட்டி துணை மின் நிலையம். "
            f"{SUB2[1]}. "
            "உங்கள் ஊரா, ஷேர் பண்ணுங்க.")      # owner 21 Dec: the short share call after the last area


def draft(day):
    return S._draft({"day": day, "time": TIME, "subs": SUBS}, SUBS, D, "", TODAY, C)


def test_karur_15_dec_example_word_for_word():
    d = draft(datetime.date(2026, 12, 15))
    assert d["tamil_headline"].startswith(f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை: ")
    assert d["reel_script"][d["reel_script"].index("பராமரிப்பு"):] == voice("நாளை")
    sp = d["slides_spec"]
    assert d["tamil_headline"].startswith(sp["hl1"].split(" நாளை")[0].split(" (")[0]) and sp["hl1"].endswith("மின்தடை") and sp["hl2"] == "காலை 10 மணி முதல் மதியம் 3 மணி வரை" and sp["box"] == BOX
    assert "இடங்கள்" not in d["reel_script"] and "இந்த தகவலை" not in d["reel_script"]      # owner 21 Dec: the count is in the hook, the share call is the short one
    again = json.loads(json.dumps(d))
    C.apply(again, now=NOW)      # the writer's share step leaves the owner's form as it is
    # owner 22 Dec: the share step only changes the opening (the town / biggest area leads, not the district alone); everything after it stays
    assert again["reel_script"][again["reel_script"].index("பராமரிப்பு"):] == d["reel_script"][d["reel_script"].index("பராமரிப்பு"):]
    assert re.match(rf"{D} .+ பகுதியில் நாளை \(டிசம்பர் 15\) மின்தடை: ", again["tamil_headline"]) or again["tamil_headline"] == d["tamil_headline"]


def test_day_words():
    d16 = draft(datetime.date(2026, 12, 16))
    assert d16["tamil_headline"].startswith(f"{D} மாவட்டத்தில் (டிசம்பர் 16) நாளை மறுநாள் மின்தடை: ")
    assert re.match(rf"{D} மாலைக்கோவிலூர் உட்பட \d+ பகுதிகளில் நாளை மறுநாள் காலை 10 முதல் மதியம் 3 மணி வரை மின்தடை$", d16["reel_script"].split(". ")[0]), d16["reel_script"]
    d18 = draft(datetime.date(2026, 12, 18))
    assert d18["tamil_headline"].startswith(f"{D} மாவட்டத்தில் டிசம்பர் 18 மின்தடை: ")
    assert re.match(rf"{D} மாலைக்கோவிலூர் உட்பட \d+ பகுதிகளில் டிசம்பர் 18 அன்று, காலை 10 முதல் மதியம் 3 மணி வரை மின்தடை$", d18["reel_script"].split(". ")[0]) and "நாளை" not in d18["reel_script"]
    d14 = draft(TODAY)
    assert d14["tamil_headline"].startswith(f"{D} மாவட்டத்தில் இன்று (டிசம்பர் 14) மின்தடை: ")
    assert re.match(rf"{D} மாலைக்கோவிலூர் உட்பட \d+ பகுதிகளில் இன்று காலை 10 முதல் மதியம் 3 மணி வரை மின்தடை$", d14["reel_script"].split(". ")[0])
    assert S.dated(datetime.date(2026, 12, 16), TODAY) == "(டிசம்பர் 16) நாளை மறுநாள்"
    two = [datetime.date(2026, 12, 15), datetime.date(2026, 12, 16)]
    assert C.headline(D, "நாளை", two[0], 26, False, None, days=two) == f"{D} மாவட்டத்தில் டிசம்பர் 15, 16 மின்தடை"


def ai_story(head, extra_script=""):
    """an AI writer's power cut: time, count, share line and the substations in its own words"""
    return {"tamil_headline": head, "english_headline": "Power cut", "category": "மின் தடை",
            "reel_script": f"{D} பகுதியில் நாளை டிசம்பர் 15ஆம் தேதி காலை 10 மணி முதல் மதியம் 3 மணி வரை மின்விநியோகம் இருக்காது. மொத்தம் 26 பகுதிகளில் "
                           f"மின்தடை. {extra_script}மாலைக்கோவிலூர் துணை மின் நிலையம்: {SUB1[1]}. கவல்காரன்பட்டி துணை மின் நிலையம்: {SUB2[1]}. "
                           "உங்கள் பகுதி குடும்பத்தினர், நண்பர்களுக்கு இந்த தகவலை ஷேர் செய்யுங்கள். மேலும் செய்திகளுக்கு எங்கள் பக்கத்தை பின்தொடருங்கள்.",
            "caption": f"⚡ {head}\n\n🗓️ நாள்: 15 டிசம்பர் 2026\n⏰ நேரம்: காலை 10 மணி முதல் மதியம் 3 மணி வரை\n\n"
                       f"🏘️ மாலைக்கோவிலூர் துணை மின் நிலையம்: {SUB1[1]}.\n✅ கவல்காரன்பட்டி துணை மின் நிலையம்: {SUB2[1]}.\n\n"
                       "உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏\n\n#News",
            "slides_spec": {"v": 3, "cat": "மின்தடை", "loc": "x", "hl1": "x", "hl2": "y", "slides": []}}


def test_an_ai_written_cut_gets_the_owner_form():
    d = ai_story(f"{D} பகுதியில் நாளை (டிசம்பர் 15) 26 பகுதிகளில் மின்தடை: காலை 10 – மதியம் 3")
    C.apply(d, now=NOW)
    assert re.search(r"( மாவட்டத்தில்| பகுதியில்| பகுதிகளில்) நாளை \(டிசம்பர் 15\) மின்தடை$", d["tamil_headline"].split(": ")[0]), d["tamil_headline"]      # owner 15 Dec: '<district> <main area> பகுதியில் <when> மின்தடை'
    assert d["reel_script"][d["reel_script"].index("பராமரிப்பு"):] == voice("நாளை") + " மேலும் செய்திகளுக்கு எங்கள் பக்கத்தை பின்தொடருங்கள்."      # the follow line stays last
    sp = d["slides_spec"]
    assert d["tamil_headline"].startswith(sp["hl1"].split(" நாளை")[0].split(" (")[0]) and sp["hl1"].endswith("மின்தடை") and sp["hl2"] == "காலை 10 மணி முதல் மதியம் 3 மணி வரை" and sp["box"] == BOX
    assert "⏰ நேரம்: காலை 10 மணி முதல் மதியம் 3 மணி வரை" in d["caption"]      # the time stays in the caption
    again = json.loads(json.dumps(d))
    assert C.apply(again, now=NOW) == [] and again == d


def test_the_notices_own_reason_is_read():
    d = ai_story(f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", "மின் பாதை மாற்றும் பணி காரணமாக மின்தடை செய்யப்படுகிறது. ")
    C.apply(d, now=NOW)
    assert "மின் பாதை மாற்றும் பணி காரணமாக இந்த மின்தடை." in d["reel_script"].split("துணை மின் நிலையம்")[0]      # owner 21 Dec: the time sentence comes before the reason
    m = ai_story(f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", "மாதாந்திரப் பராமரிப்புப் பணிகள் காரணமாக இந்த மின்தடை செய்யப்படுகிறது. ")
    C.apply(m, now=NOW)
    assert "பராமரிப்பு பணி காரணமாக இந்த மின்தடை." in m["reel_script"].split("துணை மின் நிலையம்")[0]


def test_a_list_with_marrum_keeps_both_areas():
    assert C.split_areas("அலமு நகர், ராமகிருஷ்ணா மருத்துவமனை மற்றும் கல்யாண மண்டபம்.") == ["அலமு நகர்", "ராமகிருஷ்ணா மருத்துவமனை", "கல்யாண மண்டபம்"]


def test_two_day_after_tomorrow_headlines_share_no_place():
    import freshness
    if hasattr(freshness, "_PLACE_COMMON"):
        spc = freshness.same_power_cut
    else:
        from powercut_compat import same_power_cut as spc      # Namakkal keeps it there
    a = f"{D} மாவட்டத்தில் (டிசம்பர் 16) நாளை மறுநாள் மின்தடை"
    assert not spc(a, "2026-12-14T08:00:00", a.replace(" ", "  ", 1), "2026-12-14T09:00:00")


# ---------------------------------------------------------------- duplicates per AREA + DAY
def _places(n):
    import allnews
    return sorted(allnews.CANON_PLACES, key=len, reverse=True)[:n]


def test_a_notice_that_adds_an_area_is_no_duplicate():
    import freshness
    p = _places(4)
    head = f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை"
    posted = f"{p[0]}, {p[1]}, {p[2]} ஆகிய பகுதிகளில் காலை 10 மணி முதல் மின்தடை ஏற்படும். பராமரிப்பு பணி."
    assert not freshness.same_cut_areas(head, posted, "2026-12-14", head, f"{p[1]}, {p[2]}, {p[3]} பகுதிகளில் காலை 10 மணி முதல் மின்தடை.", "2026-12-14")
    assert freshness.same_cut_areas(head, posted, "2026-12-14", head, f"{p[1]}, {p[2]} பகுதிகளில் காலை 10 மணி முதல் மின்தடை ஏற்படும்.", "2026-12-14")


def test_verify_reads_the_posted_script_and_names_the_new_areas(monkeypatch):
    import post
    import powercut
    p = _places(3)
    row = {"story_id": "RN-1198", "headline_ta": f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", "post_status": "Posted",
           "researched": "2026-12-14T08:00:00+05:30", "source": "https://a/1"}
    monkeypatch.setattr(post, "script_of", lambda r: f"{p[0]}, {p[1]} பகுதிகளில் மின்தடை." if r.get("story_id") == "RN-1198" else "")
    same = {"id": "C1", "title": "நாளை மின்தடை", "cut_day": "2026-12-15", "areas": [p[0], p[1]]}
    assert powercut.covered_by_posted(same, [row]) == "RN-1198"      # the headline alone names no area - the script does
    more = dict(same, areas=[p[0], p[1], p[2]])
    assert powercut.covered_by_posted(more, [row]) == ""
    assert powercut.posted_cover(more, [row]) == ("RN-1198", [p[2]])


def test_a_notice_tried_again_stays_tracked(monkeypatch, tmp_path):
    import powercut
    now = datetime.datetime.now(IST)
    tomorrow = (now + datetime.timedelta(days=1)).date().isoformat()
    url = "https://covaimail.com/power-shutdown-scheduled-to-take-place-in-x"
    k = powercut.pid(url)
    st = {"seen": {url: {"at": (now - datetime.timedelta(hours=2)).isoformat(), "power_cut": True, "why": "", "title": "நாளை மின்தடை"}},
          "done": {k: {"id": k, "url": url, "title": "நாளை மின்தடை", "published": "", "cut_day": tomorrow, "areas": [],
                       "at": (now - datetime.timedelta(hours=2)).isoformat()}},
          "retried": {}, "refused": {k: {"why": "not filed: duplicate after write", "at": now.isoformat()}}}
    monkeypatch.setattr(powercut, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(powercut, "URLS", tmp_path / "urls.txt")
    monkeypatch.setattr(powercut, "load", lambda: st)
    monkeypatch.setattr(powercut, "recent_rows", lambda: [{"story_id": "RN-1", "source": "https://other", "headline_ta": "x"}])
    monkeypatch.setattr(powercut, "bridge_get", lambda a: {"ok": True, "rows": []})
    monkeypatch.setattr(powercut, "links", lambda st_=None, extra=(): [])
    import types
    monkeypatch.setitem(sys.modules, "myeb_watch", types.SimpleNamespace(run=lambda *a, **k: []))
    opened = []
    monkeypatch.setattr(powercut, "check", lambda it, today, now_: (opened.append(it["url"]), (None, "could not open (403 Forbidden)"))[1])
    for _ in range(3):      # every try fails (the paper answers 403) - the notice never leaves 'done'
        st["done"][k]["at"] = (now - datetime.timedelta(hours=2)).isoformat()
        powercut.cmd_find()
        assert k in st["done"]
    assert opened == [url, url] and st["retried"][k]["n"] == 2      # opened again though no search found it; tries counted
    assert k in powercut.tracked(st, now + datetime.timedelta(hours=20))      # verify keeps checking it while the cut is ahead
    st["done"][k]["cut_day"] = (now - datetime.timedelta(days=1)).date().isoformat()
    assert k not in powercut.tracked(st, now + datetime.timedelta(hours=20))      # cut over: no longer followed


def test_one_dinamalar_article_in_two_link_forms_is_one_item():
    import powercut
    a = "https://www.dinamalar.com/news/tamil-nadu-district-news-karur/power-outage-tomorrow/4403124"
    b = "https://www.dinamalar.com/news/tamil-nadu-district-news-karur/4403124/power-outage-tomorrow"
    assert powercut.norm(b) == powercut.norm(a) == a
    assert powercut.pid(a) in powercut.pid_forms(b)


def test_autofix_leaves_a_stale_held_cut_alone(monkeypatch):
    """owner 14 Dec (Coimbatore RN-483): a held power cut whose day is long over is not re-checked - its article is never opened again"""
    import autofix
    import post
    opened = []
    monkeypatch.setattr(post, "news_hold", lambda r: opened.append(r["story_id"]) or "held: fact-check problems: x")
    monkeypatch.setattr(post, "page_done", lambda r, p: False)
    monkeypatch.setattr(post, "pages_of", lambda r: ["x"])
    old = {"story_id": "RN-0483x", "source": "https://covaimail.com/power-shutdown-x", "headline_ta": "நாளை (நவம்பர் 20) மின்தடை",
           "published": "2026-11-19T10:00:00+05:30", "category": "மின் தடை"}
    ahead = dict(old, story_id="RN-0484x", headline_ta="நாளை (டிசம்பர் 15) மின்தடை", published="2026-12-14T08:00:00+05:30")
    assert [r["story_id"] for r in autofix.candidates([old, ahead], NOW)] == ["RN-0484x"]
    assert opened == ["RN-0484x"]


def test_reel_box_of_the_substations_comes_from_the_voice():
    import pytest
    sys.path.insert(0, str(ROOT / "reel"))
    try:
        import reel4
    except Exception as e:      # the reel needs playwright (installed on GitHub Actions)
        pytest.skip(f"reel4 not importable here: {e}")
    sents = [{"say": s} for s in voice("நாளை").replace(". ", ".\n").split("\n")]
    spec = {"cat": "மின் தடை", "mini": f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", "hook": ["x", "காலை 10 மணி முதல் மதியம் 3 மணி வரை"]}
    assert reel4.cut_box(spec, sents) == BOX
    assert reel4.cut_box({"cat": "குற்றம்", "mini": "x", "hook": ["x", "y"]}, [{"say": "ஒருவர் கைது."}]) == ""


def test_a_substation_that_adds_areas_is_written_again():
    day = datetime.date(2026, 12, 15)
    filed = [({day}, S._squash(f"{D} மாவட்டத்தில் நாளை மின்தடை. " + ", ".join(SUBS[0]["areas"][:10])), "")]
    assert not S.sub_covered(day, SUBS[0], filed)      # 4 of its 14 areas were never posted
    full = [({day}, S._squash(", ".join(SUBS[0]["areas"][:13])), "")]
    assert S.sub_covered(day, SUBS[0], full)      # one name in 10 may be spelt differently by another paper


def test_find_keeps_a_notice_that_adds_an_area():
    import powercut
    a = {"url": "u2", "title": "நாளை மின்தடை", "published": "", "cut_day": "2026-12-15", "areas": ["அ", "ஆ", "இ"]}
    b = {"url": "u1", "title": "நாளை மின்தடை பகுதிகள்", "published": "", "cut_day": "2026-12-15", "areas": ["அ", "ஆ"]}
    assert not powercut.same_cut(a, b) and powercut.same_cut(b, a)


def test_two_cuts_of_one_day_with_the_same_owner_headline_are_judged_by_areas():
    import freshness
    head = f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை"
    assert not freshness.similar(head, "⚡ " + head, 0.62, "2026-12-14T08:00:00+05:30", TODAY)      # another notice of that day is not a duplicate by its headline
    named = "அலகுமலையில் நாளை (டிசம்பர் 15) மின்தடை"
    assert freshness.similar(named, named, 0.62, "2026-12-14T08:00:00+05:30", TODAY)      # the very same notice filed twice stays one
