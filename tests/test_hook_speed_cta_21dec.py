"""owner 21 Dec (insights of all 7 pages, ~5,700 posts): views follow watch time and shares. (1) the hook - the first 3-5 spoken seconds carry the
main facts (a power cut: place + number of areas + day + time), (2) the news voice is read faster, (3) the power-cut title has the date and the time
and no '📌 N பகுதிகளில்' line, (4) a short share call is spoken after the last area, is in the caption and on the end card."""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for sub in ("research_free", "poster", "reel"):
    sys.path.insert(0, str(ROOT / sub))
import cutshare as C      # noqa: E402
import validate as V      # noqa: E402

CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
NOW = datetime.datetime(2026, 12, 21, 12, 0, tzinfo=IST)
TIME = "காலை 9 மணி முதல் மாலை 5 மணி வரை"
FOLLOW = "மேலும் செய்திகளுக்கு எங்கள் பக்கத்தை பின்தொடருங்கள்."
AREAS = ["கணபதி", "சரவணம்பட்டி", "துடியலூர்", "பீளமேடு", "வடவள்ளி"]


def voice(vword="நாளை", day=datetime.date(2026, 12, 22), follow=FOLLOW, areas=AREAS, time_long=TIME):
    return C.owner_voice("கோவை", vword, "பராமரிப்பு பணி காரணமாக இந்த மின்தடை.", [{"name": "கணபதி", "areas": list(areas)}], follow, main="கணபதி", day=day, time_long=time_long)


# ---- 1. the hook
def test_power_cut_sentence_1_holds_place_count_day_and_time():
    s1 = voice().split(". ")[0]
    assert s1 == "கோவை கணபதி உட்பட 5 பகுதிகளில் நாளை காலை 9 முதல் மாலை 5 மணி வரை மின்தடை"
    assert len(s1.split()) <= 16      # about 5 seconds of speech
    assert voice().split(". ")[1] == "டிசம்பர் 22 அன்று, பராமரிப்பு பணி காரணமாக இந்த மின்தடை"      # the exact date right after the hook


def test_far_day_names_its_date_in_the_hook():
    s1 = voice("டிசம்பர் 24", datetime.date(2026, 12, 24)).split(". ")[0]
    assert s1 == "கோவை கணபதி உட்பட 5 பகுதிகளில் டிசம்பர் 24 அன்று, காலை 9 முதல் மாலை 5 மணி வரை மின்தடை"


def test_every_area_is_still_read_in_one_piece():
    s = voice()
    assert ", ".join(AREAS) + "." in s
    many = [f"இடம்{chr(0x0B85 + i)}" for i in range(40)]
    s = voice(areas=many)
    assert ", ".join(many) + "." in s and "உட்பட 40 பகுதிகளில்" in s


def test_a_notice_with_two_areas_has_no_count():
    assert "பகுதிகளில்" not in voice(areas=AREAS[:2]).split(". ")[0] and "கணபதி பகுதியில் நாளை" in voice(areas=AREAS[:2])


def test_news_hook_rules_in_code_and_in_the_writer_prompt():
    d = {"reel_script": "ஆலம்பட்டியில் மணல் கடத்திய 3 பேர் கைது. போலீசார் விசாரணை.", "slides_spec": {"loc": "ஆலம்பட்டி", "hl1": "ஆலம்பட்டி: 3 பேர் கைது", "hl2": ""}}
    assert V.hook_problems(d, "ஆலம்பட்டி") == []
    d["reel_script"] = "வணக்கம் நண்பர்களே ஆலம்பட்டியில் மணல் கடத்திய 3 பேர் கைது. போலீசார் விசாரணை."
    assert any("slow intro" in x for x in V.hook_problems(d, "ஆலம்பட்டி"))
    d["reel_script"] = "ஆலம்பட்டியில் " + " ".join(["மணல்"] * 18) + " 3 பேர் கைது. போலீசார் விசாரணை."
    assert any("words" in x for x in V.hook_problems(d, "ஆலம்பட்டி"))
    d["reel_script"] = "ஆலம்பட்டி " + " ".join(["மணல்"] * 18) + " நாளை மின்தடை. காலை 9 மணி."      # a power cut is built by cutshare
    assert V.hook_problems(d, "ஆலம்பட்டி") == []
    assert "HOOK = THE WHOLE POINT IN 5 SECONDS" in (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")


# ---- 2. the reading speed
def test_news_voice_is_read_faster_and_stays_clear():
    import reel4
    rate = CFG["reel_voice"]["rate"]
    assert rate == "+15%" and CFG["reel_voice"]["pitch"] == "+4Hz"
    assert 8 <= int(rate.strip("%")) - 5 <= 12 + 2      # +8..+12 % over the old +5 % (a 1.095x faster voice)
    assert reel4.safe_rate("+15%") == "+15%" and reel4.safe_rate("+90%") == "+30%" and reel4.safe_rate("-60%") == "-20%" and reel4.safe_rate("fast") == "+8%"
    assert CFG["reel_max_seconds"] == 45 and CFG["power_cut"]["max_seconds"] == 45      # owner 22 Dec: every reel 45 s at most, a power cut too


def test_power_cut_script_is_short_enough_for_88_seconds():
    areas = [f"இடம்{i}" for i in range(49)]
    words = len(voice(areas=areas).split())
    assert words <= 49 * 1 + 40      # 49 area names + the hook, the reason, the substation, the share call and the follow line


# ---- 3. the title
def story(head, cap_extra="", n=5):
    areas = AREAS[:n]
    return {"tamil_headline": head, "english_headline": "Power cut", "category": "மின் தடை",
            "reel_script": "கோவை மாவட்டத்தில் நாளை மின்தடை. கணபதி துணை மின் நிலையம். " + ", ".join(areas) + ". " + FOLLOW,
            "caption": f"⚡ {head}\n\n🗓️ நாள்: 22 டிசம்பர் 2026\n⏰ நேரம்: {TIME}\n🏘️ கணபதி துணை மின் நிலையம்: {', '.join(areas)}\n{cap_extra}\nஉள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏\n\n#News",
            "slides_spec": {"v": 3, "cat": "மின்தடை", "loc": "x", "hl1": "x", "hl2": "y", "slides": []}}


def test_title_has_date_and_time_and_no_count_line():
    D = C._district()
    d = story("கணபதி துணை மின் நிலையம் பகுதியில் நாளை (டிசம்பர் 22) மின்தடை 📌 143 பகுதிகளில் மின்தடை", cap_extra="📌 143 பகுதிகளில் மின்தடை\n")
    C.apply(d, now=NOW)
    h = d["tamil_headline"]
    assert "📌" not in h and "பகுதிகளில் மின்தடை" not in h and "📌" not in d["caption"]
    assert re.fullmatch(rf"(?:{D} மாவட்டத்தில்|.+ பகுதியில்) நாளை \(டிசம்பர் 22\) மின்தடை: .*காலை 9 மணி முதல் மாலை 5 மணி வரை", h), h      # owner 22 Dec: the town (or district + biggest area) leads
    assert not h.startswith("கணபதி துணை")      # never the substation name first
    assert d["caption"].splitlines()[0] == "⚡ " + h
    assert C.count_line(143) == "" and C.count_line(143, True) == ""
    assert C.no_count("கோவை நாளை மின்தடை 📌 143 பகுதிகளில் மின்தடை") == "கோவை நாளை மின்தடை"


def test_each_area_name_stays_in_the_caption_and_five_hashtags():
    d = story("கோவை மாவட்டத்தில் நாளை மின்தடை")
    C.apply(d, now=NOW)
    for a in AREAS:
        assert a in d["caption"]
    five = C.tags5("")
    if five:
        tags = d["caption"].splitlines()[-1].split()
        assert len(tags) == len(five) <= 5 and all(t.startswith("#") for t in tags)      # the 5 tags of the page's fixed lists


# ---- 4. the share call
def test_share_call_is_spoken_after_the_last_area_and_before_the_follow_line():
    s = voice()
    assert s.endswith(f"{C.CTA_VOICE} {FOLLOW}")
    assert s.index(C.CTA_VOICE) > s.index(AREAS[-1])
    assert len(C.CTA_VOICE.split()) <= 5      # under 3 seconds
    assert C.CTA_VOICE not in voice(follow="உங்கள் ஊரா? ஷேர் பண்ணுங்க. " + FOLLOW)      # the power-cut pages' follow line already asks to share


def test_caption_has_the_share_and_tag_lines_and_apply_is_repeatable():
    d = story("கோவை மாவட்டத்தில் நாளை மின்தடை")
    C.apply(d, now=NOW)
    assert "ஷேர் பண்ணுங்க" in d["caption"] and "Tag பண்ணுங்க" in d["caption"] and d["caption"].count("ஷேர் பண்ணுங்க") == 1
    assert d["reel_script"].count("ஷேர் பண்ணுங்க") == 1 and d["reel_script"].endswith(FOLLOW)
    again = json.loads(json.dumps(d))
    C.apply(again, now=NOW)
    assert again["caption"] == d["caption"] and again["reel_script"] == d["reel_script"]
    c = C.for_check(d)
    assert "ஷேர்" not in c["reel_script"] and "ஷேர்" not in c["caption"]      # the share lines are no claim of the notice


def test_old_share_line_becomes_the_new_one():
    d = story("கோவை மாவட்டத்தில் நாளை மின்தடை", cap_extra=C.LEGACY_SHARE_CAPTION + "\n")
    C.apply(d, now=NOW)
    assert "குடும்பத்தினர்" not in d["caption"] and d["caption"].count("ஷேர் பண்ணுங்க") == 1


def test_end_card_and_on_screen_hook_of_a_power_cut(monkeypatch):
    import reel4
    html = "<html><style></style><body>" + reel4.END_CTA_OLD + "</body></html>"
    monkeypatch.setattr(reel4, "_build_html_page", lambda spec, *a, **k: html)
    monkeypatch.setattr(reel4, "is_cut_news", lambda spec: True)
    out = reel4.build_html({"hook": ["x", "y"], "cat": "மின் தடை"}, [], [])
    assert reel4.END_CTA in out and reel4.END_CTA_OLD not in out
    monkeypatch.setattr(reel4, "is_cut_news", lambda spec: False)
    out = reel4.build_html({"hook": ["x", "y"], "cat": "அரசியல்"}, [], [])
    assert reel4.END_CTA_OLD in out and reel4.END_CTA not in out      # a normal news keeps its Save line
    monkeypatch.setattr(reel4, "is_cut_news", lambda spec: True)
    sents = [{"say": "கோவை கணபதி உட்பட 49 பகுதிகளில் நாளை காலை 9 முதல் மாலை 5 மணி வரை மின்தடை."}]
    assert reel4.cut_hook({"hook": ["கோவை நாளை (டிச.22) மின்தடை", "காலை 9 – மாலை 5"]}, sents)[1] == "காலை 9 – மாலை 5 • 49 பகுதிகள்"
    assert reel4.cut_hook({"hook": ["a", "காலை 9 மணி முதல் மாலை 5 மணி வரை"]}, sents)[1] == "காலை 9 மணி முதல் மாலை 5 மணி வரை"      # too long for the line
    assert reel4.cut_hook({"hook": ["a", "b"]}, [{"say": "கோவை கணபதி பகுதியில் நாளை மின்தடை."}])[1] == "b"
