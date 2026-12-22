"""owner 13 Dec: power cuts written for SHARES (research_free/cutshare.py), one story per cut day, and the late TODAY cut (Salem 8 Dec 17:01)"""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import cutshare as C  # noqa: E402

IST = C.IST
NOW = datetime.datetime(2026, 12, 13, 12, 0, tzinfo=IST)
D = C._district()


def _city_area():
    st = C._city_stems()
    return (st[0] + ("ம்" if st[0].endswith(("ர", "ட", "ல", "ய")) else "")) if st else ""


def story(areas, head=None, cap_date="டிசம்பர் 14"):
    return {"tamil_headline": head or f"{D} மாவட்டத்தில் நாளை ({cap_date}) மின்தடை: காலை 9 – மதியம் 2", "english_headline": "Power cut",
            "category": "மின் தடை",
            "reel_script": f"{D} மாவட்டத்தில் நாளை, டிசம்பர் 14ஆம் தேதி, காலை 9 மணி முதல் மதியம் 2 மணி வரை மின்தடை. "
                           f"{', '.join(areas)} பகுதிகளில் மின்தடை இருக்கும். மேலும் செய்திகளுக்கு எங்கள் பக்கத்தை பின்தொடருங்கள்.",
            "caption": f"⚡ {head or D + ' மாவட்டத்தில் நாளை (' + cap_date + ') மின்தடை'}\n\n📍 பகுதிகள்: {', '.join(areas)}\n\n"
                       "உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏\n\n#News",
            "slides_spec": {"v": 3, "cat": "மின்தடை", "loc": areas[0], "hl1": "x", "hl2": "y", "slides": []}}


AREAS = ["அய்யம்பாளையம்", "புதூர்மேடு", "கீழ்ப்பாளையம்", "மேல்ப்பாளையம்"]


def test_count_headline_cover_share():
    d = story(AREAS)
    assert C.apply(d, now=NOW)
    h = d["tamil_headline"]
    assert re.search(r"( மாவட்டத்தில்| பகுதியில்| பகுதிகளில்) நாளை \(டிசம்பர் 14\) மின்தடை$", h.split(": ")[0]), h      # owner 15 Dec: '<district> <main area> பகுதியில் <when> மின்தடை'
    assert "📌" not in d["caption"].split(chr(10))[1]      # owner 18 Dec: no area-count line
    assert d["caption"].splitlines()[0] == "⚡ " + d["tamil_headline"]
    assert C.SHARE_CAPTION in d["caption"] and C.TIP in d["caption"] and "PowerCut" in d["caption"]
    s = d["reel_script"]
    first = s.split(". ")[0]
    assert C.SHARE_VOICE not in s and first.endswith("மின்தடை") and "4 பகுதிகளில் நாளை " in first and "மணி வரை" in first      # owner 21 Dec: sentence 1 = place + count + day + time
    assert C.CTA_VOICE in s and s.index(C.CTA_VOICE) > s.index("கீழ்ப்பாளையம்") and "ஷேர் பண்ணுங்க" in d["caption"] and "Tag" in d["caption"]      # owner 21 Dec: the share call
    sp = d["slides_spec"]
    assert d["tamil_headline"].startswith(sp["hl1"].split(" நாளை")[0].split(" (")[0]) and sp["hl1"].endswith("மின்தடை") and re.search(r"( மாவட்டத்தில்| பகுதியில்| பகுதிகளில்) நாளை \(டிசம்பர் 14\) மின்தடை$", d["tamil_headline"].split(": ")[0])
    assert sp["hl2"] == "காலை 9 மணி முதல் மதியம் 2 மணி வரை" and sp["cat"] == "மின் தடை" and sp["loc"].endswith(D)


def test_idempotent():
    d = story(AREAS)
    C.apply(d, now=NOW)
    again = json.loads(json.dumps(d))
    assert C.apply(again, now=NOW) == [] and again == d


def test_city_areas_say_maanagaram():
    area = _city_area()
    if not area:
        return      # Namakkal: no city-area list
    d = story([area] + AREAS[:2])
    C.apply(d, now=NOW)
    assert re.search(r"( மாவட்டத்தில்| பகுதியில்| பகுதிகளில்) நாளை \(டிசம்பர் 14\) மின்தடை$", d["tamil_headline"].split(": ")[0]), d["tamil_headline"]
    assert d["slides_spec"]["loc"] == f"{D} மாநகரம்"      # owner 14 Dec: hl2 is the time, the chip still says மாநகரம்


def test_date_written_as_month_day():
    d = story(AREAS[:2], head=f"{D} மாவட்டத்தில் நாளை (14-12-2026) மின்தடை", cap_date="14-12-2026")
    C.apply(d, now=NOW)
    assert "14-12-2026" not in d["tamil_headline"] and "டிசம்பர் 14" in d["tamil_headline"]
    assert "14-12-2026" not in d["caption"]


def test_later_notice_of_a_posted_cut_day_is_additional_areas():
    rec = [{"story_id": "RN-1", "headline_ta": f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 14) மின்தடை", "post_status": "Posted",
            "researched": "2026-12-13T08:00:00", "source": "https://a"}]
    d = story(AREAS)
    C.apply(d, recent=rec, now=NOW, source="https://b")
    assert "📌" not in d["caption"] and "பகுதிகளில் மின்தடை" not in d["caption"].split(chr(10))[1]      # owner 21 Dec: no '📌 N பகுதிகளில்' count line, also for an additional cut
    d2 = story(AREAS)
    C.apply(d2, recent=[dict(rec[0], post_status="Queued")], now=NOW, source="https://b")
    assert "கூடுதல்" not in d2["caption"]      # only a POSTED cut makes the next one 'additional'


def test_late_today_cut_not_filed_and_ongoing_cut_says_till():
    late = {"tamil_headline": "இன்று காலை 10 மணி முதல் ஜலகண்டாபுரம் உள்ளிட்ட பகுதிகளில் மின்தடை",
            "reel_script": "இன்று காலை 10 மணி முதல் மின்தடை.", "caption": "x"}
    C.apply(late, now=datetime.datetime(2026, 12, 8, 17, 1, tzinfo=IST))
    assert late.get("_late")
    on = story(AREAS, head=f"{D} மாவட்டத்தில் இன்று காலை 9 மணி முதல் மாலை 5 மணி வரை மின்தடை")
    on["reel_script"] = on["reel_script"].replace("நாளை, டிசம்பர் 14ஆம் தேதி, காலை 9 மணி முதல் மதியம் 2 மணி", "இன்று காலை 9 மணி முதல் மாலை 5 மணி")
    C.apply(on, now=datetime.datetime(2026, 12, 13, 11, 0, tzinfo=IST))
    assert not on.get("_late") and "மாலை 5 மணி வரை மின்தடை நீடிக்கும்" in on["tamil_headline"]


def test_posting_check_start_only_today_cut_is_late():
    import freshness
    r = freshness.power_cut_over("ஜலகண்டாபுரத்தில் இன்று மின்தடை: காலை 10 மணி முதல்", "", "2026-12-08T06:00:00+05:30",
                                 datetime.datetime(2026, 12, 8, 17, 1, tzinfo=IST))
    assert "too late" in r
    ok = freshness.power_cut_over("ஜலகண்டாபுரத்தில் இன்று மின்தடை: காலை 10 மணி முதல்", "", "2026-12-08T06:00:00+05:30",
                                  datetime.datetime(2026, 12, 8, 7, 30, tzinfo=IST))
    assert ok == ""


def test_two_share_headlines_of_one_day_are_not_the_same_cut():
    import freshness
    if not hasattr(freshness, "same_power_cut"):
        from powercut_compat import same_power_cut      # Namakkal keeps it there
    else:
        same_power_cut = freshness.same_power_cut
    a = f"{D} மாநகரம் உட்பட 5 பகுதிகளில் நாளை (டிசம்பர் 14) மின்தடை: காலை 9 – மதியம் 2"
    b = f"{D} மாநகரம் உட்பட 3 பகுதிகளில் நாளை (டிசம்பர் 14) மின்தடை: காலை 10 – மாலை 4"
    assert not same_power_cut(a, "2026-12-13T08:00:00", b, "2026-12-13T09:00:00")


def test_merge_lines_one_story_per_cut_day(monkeypatch):
    import powercut
    found = [{"id": "C1", "url": "https://x/1", "title": "நாளை மின்தடை A", "cut_day": "2026-12-14"},
             {"id": "C2", "url": "https://x/2", "title": "நாளை மின்தடை B", "cut_day": "2026-12-14"},
             {"id": "C3", "url": "https://x/3", "title": "நாளை மின்தடை ரத்து", "cut_day": "2026-12-14"},
             {"id": "C4", "url": "https://x/4", "title": "நாளை மின்தடை D", "cut_day": "2026-12-15"}]
    st = {"done": {n["id"]: dict(n) for n in found}}
    lines = powercut.merge_lines(found, st)
    assert lines == ["https://x/1||https://x/2", "https://x/3", "https://x/4"]
    assert st["done"]["C2"]["merged_into"] == "C1"
    monkeypatch.setattr(powercut, "load", lambda: st)
    rows = [{"source": "https://x/1", "story_id": "RN-9", "post_status": "Posted"}]
    st["done"]["C2"]["merged_into"] = powercut.pid("https://x/1")
    out = powercut.status(["C2"], rows)
    assert out["C2"] == "posted"


def test_open_merged_joins_every_notice(monkeypatch):
    import collect
    import allnews
    monkeypatch.setattr(allnews, "resolve", lambda u: u)
    monkeypatch.setattr(allnews, "article_any", lambda u: {"title": "T" + u[-1], "text": "areas of " + u[-1], "published": "2026-12-13"})
    art = collect.open_article({"url": "https://x/1||https://x/2", "alts": [], "title": "", "published": ""})
    assert art["url"] == "https://x/1" and art["merged"] == ["https://x/2"]
    assert "areas of 1" in art["text"] and "areas of 2" in art["text"]


def test_for_check_leaves_out_share_lines_and_count():
    d = story(AREAS)
    C.apply(d, now=NOW)
    c = C.for_check(d)
    assert C.SHARE_VOICE not in c["reel_script"] and C.TIP not in c["caption"] and C.CTA_VOICE not in c["reel_script"] and "ஷேர் பண்ணுங்க" not in c["caption"]
    assert "4 பகுதிகளில்" not in c["reel_script"] and "பல பகுதிகளில்" in c["reel_script"]      # the count the system wrote is no claim of the article


def test_big_town_lead_is_kept():
    import validate as V
    towns = [k for k, v in (V._place_rank() or {}).items() if v == 2 and " " not in k and k.endswith("ம்")]
    if not towns:
        return
    t = towns[0]
    d = story(AREAS, head=f"{t[:-2]}த்தில் நாளை (டிசம்பர் 14) மின்தடை: காலை 9 – மதியம் 2")
    C.apply(d, now=NOW)
    assert re.search(r"( மாவட்டத்தில்| பகுதியில்| பகுதிகளில்) நாளை \(டிசம்பர் 14\) மின்தடை$", d["tamil_headline"].split(": ")[0]), d["tamil_headline"]
    assert d["slides_spec"]["loc"].startswith(t)      # owner 14 Dec: hl1 is the headline itself; the place chip keeps the town
