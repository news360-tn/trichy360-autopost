"""owner 13 Dec 21:51-21:53 - the real Dinamalar notice 4402517 (Coimbatore RN-1181 had merged it): 14 Dec = சாலைப்புதூர் (14 areas, Negamam
office, Coimbatore district) + இந்திரா நகர் (14 areas, Udumalai office, Tiruppur district); 15 Dec = கோமங்கலம்புதூர் (19 areas, Pollachi
office, Coimbatore district). Each page writes only its own district's substations, one story per cut day, and never an officer's name.
Same file on all 7 pages (the page's own place lists decide which substations are its own)."""
import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import allnews  # noqa: E402
import cutsplit as S  # noqa: E402

TODAY = datetime.date(2026, 12, 13)
TEXT = (ROOT / "tests" / "data" / "cut_4402517.txt").read_text(encoding="utf-8")
OFFICERS = ("அய்யப்பராஜன்", "மூர்த்தி", "ராஜா,", "செயற்பொறியாளர்", "தகவல்")


def test_notice_read_by_day_and_substation():
    b = S.parse_notice(TEXT, TODAY)
    assert [x["day"] for x in b] == [datetime.date(2026, 12, 14), datetime.date(2026, 12, 15)]
    assert [(s["name"], len(s["areas"]), s["office"]) for s in b[0]["subs"]] == [("சாலைப்புதூர்", 14, "நெகமம்"), ("இந்திரா நகர்", 14, "உடுமலை")]
    assert [(s["name"], len(s["areas"]), s["office"]) for s in b[1]["subs"]] == [("கோமங்கலம்புதூர்", 19, "பொள்ளாச்சி")]
    assert all(x["time"][0] == "காலை 10 மணி முதல் மாலை 3 மணி வரை" for x in b)
    assert "கே.கே.புதூர்" in b[0]["subs"][1]["areas"] and "தேவநல்லூர்" in b[1]["subs"][0]["areas"]      # spelling: புதுார் -> புதூர், no stray comma


def _drafts():
    import cutshare
    return S.build_drafts({"text": TEXT, "title": "நாளைய மின்தடை (14ம் தேதி)"}, allnews, cutshare._district(), TODAY)


def test_each_page_gets_only_its_own_substations():
    out = _drafts()
    own = {(d.day, s["name"]) for d, _ in (out or []) for s in [] }      # placeholder to keep the shape clear
    has = lambda sub: allnews.has_place(sub)
    texts = {day: d["caption"] for day, d in (out or [])}
    if has("நெகமம்") and has("பொள்ளாச்சி"):      # Coimbatore 360
        assert sorted(texts) == [datetime.date(2026, 12, 14), datetime.date(2026, 12, 15)]
        assert "சாலைப்புதூர்" in texts[datetime.date(2026, 12, 14)] and "இந்திரா நகர் துணை" not in texts[datetime.date(2026, 12, 14)]
        assert "கோமங்கலம்புதூர்" in texts[datetime.date(2026, 12, 15)]
    elif has("உடுமலை"):      # Tirupur 360
        assert sorted(texts) == [datetime.date(2026, 12, 14)]
        c = texts[datetime.date(2026, 12, 14)]
        assert "இந்திரா நகர் துணை மின் நிலையம்" in c and "சாலைப்புதூர்" not in c and "கோமங்கலம்" not in c
    else:      # another page: none of its substations is ours
        assert out == []
    assert own == set()


def test_counts_days_and_no_officer_names():
    for day, d in _drafts() or []:
        n = 19 if day.day == 15 else 14
        assert f"{n} பகுதிகளில்" in d["caption"] and "மாவட்டத்தில்" in d["tamil_headline"], d["tamil_headline"]
        assert ("(டிசம்பர் 15) நாளை மறுநாள்" if day.day == 15 else "நாளை (டிசம்பர் 14)") in d["tamil_headline"]      # owner 14 Dec order
        for k in ("tamil_headline", "reel_script", "caption"):
            assert not any(o in d[k] for o in OFFICERS), (k, d[k])
        assert "20" not in d["reel_script"] and "தொடர்பு" not in d["reel_script"]
        assert "துணை மின் நிலையம்." in d["reel_script"] and "இடங்கள்" not in d["reel_script"] and "மொத்தம்" not in d["reel_script"]      # owner 14 Dec format


def test_officer_lines_stripped_everywhere():
    cap = "⚡ x\n📞 தொடர்புக்கு: நெகமம் – அய்யப்பராஜன், செயற்பொறியாளர்\n🏘️ சாலைப்புதூர் துணை மின் நிலையம்: a, b, c.\nதகவல்: மூர்த்தி, செயற்பொறியாளர், உடுமலை."
    out = S.strip_officers(cap)
    assert "அய்யப்பராஜன்" not in out and "மூர்த்தி" not in out and "சாலைப்புதூர்" in out
    vo = "நாளை மின்தடை. விவரப்பகுதியில் உள்ள தொடர்பு எண்களைப் பாருங்கள். சாலைப்புதூர் துணை மின் நிலையம்: a, b."
    assert "தொடர்பு" not in S.strip_officers(vo, sentences=True) and "சாலைப்புதூர்" in S.strip_officers(vo, sentences=True)


def test_cutshare_removes_officers_from_writer_text():
    import cutshare
    d = {"tamil_headline": f"{cutshare._district()} மாவட்டத்தில் நாளை (டிசம்பர் 14) மின்தடை", "category": "மின் தடை",
         "reel_script": "நாளை மின்தடை. தகவல்: ராஜா, செயற்பொறியாளர். தொடர்பு எண்களைப் பாருங்கள்.",
         "caption": "⚡ x\n📞 தொடர்புக்கு: பொள்ளாச்சி – ராஜா, செயற்பொறியாளர்\n🏘️ கோமங்கலம்புதூர் துணை மின் நிலையம்: a, b, c.",
         "slides_spec": {"v": 3, "hl1": "x", "hl2": "y", "slides": [{"title": "t", "lines": ["a", "தகவல்: ராஜா, செயற்பொறியாளர்"]}]}}
    cutshare.apply(d, recent=[], now=datetime.datetime(2026, 12, 13, 20, 0, tzinfo=cutshare.IST))
    blob = d["reel_script"] + d["caption"] + str(d["slides_spec"])
    assert "ராஜா" not in blob and "செயற்பொறியாளர்" not in blob and "தொடர்பு எண்" not in blob


def test_real_page_layout_with_title_day():
    """the page as our reader opens it: the 14th is only in the TITLE, substation headers have no colon, a 'read also' card sits inside"""
    page = (ROOT / "tests" / "data" / "cut_4402517_page.txt").read_text(encoding="utf-8")
    b = S.parse_notice("நாளைய மின்தடை (14ம் தேதி)\n" + page, TODAY)
    assert [x["day"].day for x in b] == [14, 15]
    assert [(s["name"], len(s["areas"]), s["office"]) for s in b[0]["subs"]] == [("சாலைப்புதூர்", 14, "நெகமம்"), ("இந்திரா நகர்", 14, "உடுமலை")]
    assert [(s["name"], len(s["areas"]), s["office"]) for s in b[1]["subs"]] == [("கோமங்கலம்புதூர்", 19, "பொள்ளாச்சி")]
    import cutshare
    d1 = S.build_drafts({"title": "நாளைய மின்தடை (14ம் தேதி)", "text": page}, allnews, cutshare._district(), TODAY)
    d2 = S.build_drafts({"title": "நாளைய மின்தடை (14ம் தேதி)", "text": TEXT}, allnews, cutshare._district(), TODAY)
    assert [(a, b_["tamil_headline"]) for a, b_ in (d1 or [])] == [(a, b_["tamil_headline"]) for a, b_ in (d2 or [])]
