"""owner 13 Dec 21:36 - the first live power cut with the share changes (Coimbatore RN-1181, a 14 AND 15 Dec cut of 47 areas under 3
substation lines) went out with AI pictures, '13 டிசம்பர்' on its date chip, 'கூடுதல் 3 பகுதிகளில்' (the 3 substations counted) and a
cover that named the same town twice. Same file on all 7 pages."""
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import cutshare as C  # noqa: E402
import freshness  # noqa: E402

IST = C.IST
NOW = datetime.datetime(2026, 12, 13, 19, 50, tzinfo=IST)
D = C._district()
SUB_A = ["அலம்பாளையம்", "புதூர் காலனி", "செம்மேடு", "கீழ்வலசு", "மேல்பட்டி", "வடக்குபாளையம்", "தெற்குத்தோட்டம்", "சின்னக்குளம்"]
SUB_B = ["அருணா நகர்", "காவேரி நகர்", "முத்து நகர்", "ராஜா நகர்", "இந்திரா நகர்", "பாரதி நகர்", "நேரு நகர்"]
SUB_C = ["கரட்டுப்பாளையம்", "மேட்டுப்பாளையம் சாலை", "கொல்லப்பட்டி", "வேலம்பட்டி", "நல்லூர்புதூர்"]


def story(head=None, two_days=True):
    days = "டிசம்பர் 14ஆம் தேதி மற்றும் டிசம்பர் 15ஆம் தேதிகளில்" if two_days else "டிசம்பர் 14ஆம் தேதி"
    return {"tamil_headline": head or "சில பகுதிகளில் நாளை (டிசம்பர் 14) மின்தடை", "english_headline": "Power cut", "category": "மின் தடை",
            "reel_script": f"நாளை மின்தடை. {days} காலை 10 மணி முதல் மாலை 3 மணி வரை மின்தடை இருக்கும். "
                           "மேலும் செய்திகளுக்கு எங்கள் பக்கத்தை பின்தொடருங்கள்.",
            "caption": "⚡ சில பகுதிகளில் நாளை (டிசம்பர் 14) மின்தடை\n\n📰 முழு விவரம்:\n"
                       f"{days} காலை 10 மணி முதல் மாலை 3 மணி வரை மின்தடை இருக்கும்.\n"
                       f"🏘️ முதல் துணை மின் நிலையம்: {', '.join(SUB_A)}.\n"
                       f"🏘️ இரண்டாம் துணை மின் நிலையம்: {', '.join(SUB_B)}.\n"
                       f"🏘️ மூன்றாம் துணை மின் நிலையம்: {', '.join(SUB_C)}.\n"
                       f"📍 {D} மாவட்டம் | 13 டிசம்பர் 2026\n\nஉள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏\n\n#A #B #C #D #E #F #G",
            "slides_spec": {"v": 3, "cat": "மின்தடை", "loc": "x", "hl1": "x", "hl2": "y", "slides": []}}


def test_areas_counted_from_substation_lines():
    areas = C.areas_of(story())
    assert len(areas) == len(SUB_A) + len(SUB_B) + len(SUB_C)
    assert "📍" not in " ".join(areas) and not any("|" in a for a in areas)


def test_headline_counts_areas_not_substations():
    d = story()
    C.apply(d, recent=[], now=NOW)
    n = len(SUB_A) + len(SUB_B) + len(SUB_C)
    assert "மின்தடை:" in d["caption"].split(chr(10))[0], d["caption"][:200]      # owner 18 Dec: no count line, the area and time in line 1
    assert "📌 3 பகுதிகளில்" not in d["caption"]


def test_two_day_cut_names_both_days():
    d = story()
    C.apply(d, recent=[], now=NOW)
    assert "டிசம்பர் 14, 15" in d["tamil_headline"], d["tamil_headline"]
    sp = d["slides_spec"] if isinstance(d["slides_spec"], dict) else json.loads(d["slides_spec"])
    assert len(sp["hl1"]) <= 64 and "மின்தடை" in sp["hl1"], sp      # owner 15 Dec: the area is in the headline - the cover fits it to 64 (cutshare._fit)


def test_one_day_cut_unchanged():
    d = story(two_days=False)
    C.apply(d, recent=[], now=NOW)
    assert "14, 15" not in d["tamil_headline"] and "டிசம்பர் 14" in d["tamil_headline"]


def test_cut_days_not_from_area_numbers():
    d = {"tamil_headline": "நாளை (டிசம்பர் 14, 20 பகுதிகளில்) மின்தடை", "reel_script": "", "caption": ""}
    assert C.cut_days(d, datetime.date(2026, 12, 14)) == [datetime.date(2026, 12, 14)]


def test_two_day_cut_not_stale_after_first_day():
    if not hasattr(freshness, "cut_day"):      # Namakkal: the posting check takes the latest date the headline prints
        assert max(freshness.dates_in("நாளை (டிசம்பர் 14, 15) மின்தடை", 2026)) == datetime.date(2026, 12, 15)
        return
    for head in (f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 14, 15) 20 பகுதிகளில் மின்தடை", "நாளை (டிச.14, 15) மின்தடை"):
        day, _ = freshness.cut_day(head, "2026-12-13")
        assert day == datetime.date(2026, 12, 15), head
    day, _ = freshness.cut_day("நாளை (டிசம்பர் 14) 20 பகுதிகளில் மின்தடை", "2026-12-13")
    assert day == datetime.date(2026, 12, 14)


def test_two_day_cut_not_late_on_first_day():
    d = story()
    late_now = datetime.datetime(2026, 12, 14, 14, 0, tzinfo=IST)      # day 1, four hours after the start
    d["tamil_headline"] = "சில பகுதிகளில் இன்று (டிசம்பர் 14) மின்தடை"
    C.apply(d, recent=[], now=late_now)
    assert not d.get("_late")


def test_extra_cut_cover_district_first_no_repeat():
    d = story()
    recent = [{"headline_ta": f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 14) மின்தடை: காலை 10 முதல் மதியம் 3 மணி வரை", "post_status": "posted",
               "story_id": "RN-1", "published": "2026-12-13", "source": "https://x/1"}]
    C.apply(d, recent=recent, now=NOW, source="https://x/2")
    assert "📌" not in d["caption"] and d["tamil_headline"].startswith(D)      # owner 21 Dec: no count line
    sp = d["slides_spec"] if isinstance(d["slides_spec"], dict) else json.loads(d["slides_spec"])
    assert sp["hl1"].startswith(D), sp
    main = sp["hl1"].split()[1]
    assert main not in sp["hl2"], sp


def test_power_cut_caption_has_five_tags():
    d = story()
    C.apply(d, recent=[], now=NOW)
    tags = [t for ln in d["caption"].split("\n") for t in ln.split() if t.startswith("#")]
    if C.tags5(""):
        assert len(tags) == 5, tags
        assert tags[2].endswith("PowerCut")


def test_owner_pictures_used_even_with_ai_images(tmp_path, monkeypatch):
    import post
    import powercut_pics
    monkeypatch.setattr(powercut_pics, "enabled", lambda cfg_path=None: True)      # owner 22 Dec: off in config; checked here switched on
    pool = sorted((ROOT / "reel" / "assets" / "powercut").glob("*.jpg"))
    if not pool:
        return
    row = {"story_id": "RN-1181", "headline_ta": f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 14) மின்தடை",
           "images": json.dumps(["https://example.invalid/ai.jpg#ai"])}
    monkeypatch.setattr(post.requests, "get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("AI picture downloaded")))
    imgs = post.fetch_images(row, tmp_path)
    assert 4 <= len(imgs) <= 5 and all(p.name.startswith("own") for p in imgs)
    assert post.ai_pictures(row, imgs)      # the owner keeps the "AI Illustration" label on these


def test_date_chip_shows_cut_days(monkeypatch):
    import post

    class FakeDT(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.datetime(2026, 12, 13, 19, 50, tzinfo=IST)
    monkeypatch.setattr(post, "datetime", FakeDT)
    row = {"headline_ta": f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 14, 15) 20 பகுதிகளில் மின்தடை", "reel_script": "", "caption": ""}
    assert post.chip_date(row) == "14, 15 டிசம்பர் 2026"
    assert post.chip_date({"headline_ta": "கார் விபத்தில் 2 பேர் காயம்"}) == "13 டிசம்பர் 2026"


def test_power_cut_caption_names_no_source():
    import post
    row = {"story_id": "RN-1181", "headline_ta": f"{D} மாவட்டத்தில் நாளை (டிசம்பர் 14) மின்தடை", "headline_en": "Power cut",
           "caption": story()["caption"], "source": "https://www.dinamalar.com/news/x/4402517", "published": "2026-12-13"}
    cap = post.final_caption(row)
    assert "📰 Source:" not in cap and "http" not in cap      # owner 26 Dec: never on a power cut
    assert len([t for t in cap.split() if t.startswith("#")]) == 5
