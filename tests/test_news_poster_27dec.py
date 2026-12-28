"""owner 27 Dec (Trichy 360 only): half of the news as reels, half as posters drawn by code; one switch in config.json (news_poster)"""
import json, os, re, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import newsposter as np      # noqa: E402

CONFIG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
CAP = """🚧 எடமலைப்பட்டி புதூரில் ரூ.23.5 கோடியில் புதிய 4-வழி பாலம்

📰 முழு விவரம்:
கோரையாற்றின் குறுக்கே ரூ.23.5 கோடி மதிப்பீட்டில் புதிய 4-வழி உயர்மட்டப் பாலம் கட்டப்பட்டு வருகிறது. பழைய குறுகிய பாலம் இடிக்கப்பட்டு, ஏப்ரல் 2026-இல் புதிய பாலப் பணிகள் தொடங்கின.
டி.ஆர். நகர் மக்களுக்கு கி.மீ. தூரம் குறையும். ரயில்வே பாலத்துக்கு இன்னும் ஒப்புதல் கிடைக்கவில்லை.

Trichy bridge | Trichy news
📍 எடமலைப்பட்டி புதூர், திருச்சி மாவட்டம் | 26 டிசம்பர் 2026
உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏

#Trichy360"""


def on(monkeypatch):
    monkeypatch.setenv("NEWS_POSTER", "1")


def test_story_reads_only_the_news_text():
    head, src = np.story(CAP)
    assert head == "எடமலைப்பட்டி புதூரில் ரூ.23.5 கோடியில் புதிய 4-வழி பாலம்"
    assert len(src) == 4 and src[2] == "டி.ஆர். நகர் மக்களுக்கு கி.மீ. தூரம் குறையும்."
    assert np.date_of(CAP) == "26 டிசம்பர் 2026"


@pytest.mark.parametrize("line,ok", [
    ("ரூ.23.5 கோடி மதிப்பீட்டில் 4-வழி உயர்மட்டப் பாலம்", True),
    ("ரூ.25.3 கோடி மதிப்பீட்டில் 4-வழி உயர்மட்டப் பாலம்", False),      # a changed number
    ("ரயில்வே பாலத்துக்கு ஒப்புதல் கிடைத்தது", False),      # 'not' lost
    ("ரயில்வே பாலத்துக்கு ஒப்புதல் கிடைக்கவில்லை", True),
    ("ரூ.23.5 கோடி பாலப் பணிகள் ஏப்ரல் 2026-இல் தொடங்கின", False),      # two sentences mixed
    ("முதலமைச்சர் பாலத்தைத் திறந்து வைக்கிறார்", False)])      # invented
def test_a_shortened_line_must_be_true_to_one_sentence(line, ok):
    assert np.checked(line, np.story(CAP)[1]) is ok


def test_no_key_point_is_lost_and_a_bad_ai_line_is_not_used():
    ai = lambda s, u: ({"points": [{"from": 1, "text": "ரூ.99 கோடி பாலம்"}, {"from": 4, "text": "ரயில்வே பாலத்துக்கு ஒப்புதல் கிடைக்கவில்லை"}], "big": {"value": "ரூ.99 கோடி", "label": "பாலம்"}}, "free")
    c = np.content("x" * 20, CAP, ask=ai)
    text = " ".join(c["points"])
    assert "99" not in text and c["big"] is None and "ரூ.23.5 கோடி" in text and "ஏப்ரல் 2026" in text and len(c["points"]) == 4

    def dead(s, u):
        raise RuntimeError("free models busy")
    assert np.content("x" * 20, CAP, ask=dead)["points"] == np.content("x" * 20, CAP)["points"]


def test_every_point_is_on_a_page():
    pts = [f"செய்தி {i} " * 6 for i in range(9)]
    for parts in np.splits(pts):
        assert [p for x in parts for p in x] == pts


def test_every_picture_name_exists():
    names = {k for k, _ in np.ICON} | {"mega", "check", "star"}
    for v in np.SCENE.values():
        names |= {x for x in v[3:6] if x} | set(v[6])
    assert not [n for n in names if not (np.ICONS / f"{n}.png").exists()]
    assert set(np.SCENE) == set(np.THEME) and np.FONT.exists() and (np.ICONS / "LICENSE").exists()


def test_which_news_is_a_poster(monkeypatch):
    on(monkeypatch)
    assert np.wanted("ஸ்ரீரங்கம் கோவிலில் சிறப்பு தரிசனம்", "temple", CONFIG)
    assert not np.wanted("ஸ்ரீரங்கம் கோவிலில் சிறப்பு தரிசனம்", "temple", CONFIG, blocked=True)
    for h, t in (("திருச்சியில் மின்தடை", "power_cut"), ("லாரி மோதல்", "accident"), ("பள்ளி மாணவர் உயிரிழப்பு", "education"), ("கோவில் உண்டியல் திருட்டு", "temple"), ("சாலை பணி", "civic")):
        assert not np.wanted(h, t, CONFIG), h
    monkeypatch.setenv("NEWS_POSTER", "0")
    assert not np.wanted("ஸ்ரீரங்கம் கோவிலில் சிறப்பு தரிசனம்", "temple", CONFIG)
    assert np.day_plan(CONFIG) is CONFIG


def test_the_day_plan_is_35_and_stays_below_instagrams_50(monkeypatch):
    on(monkeypatch)
    c, s = np.day_plan(CONFIG), CONFIG["news_poster"]
    assert sum(b["max"] for b in c["time_shape"]["block_caps"]) == s["day_max"] == 35 < s["hard_max"] < 45
    assert sum(int(x.split("=")[1]) for x in s["round_top"].split(",")) == 35
    assert c["posting"]["spacing_min"] >= 15 and c["lowcar"]["on"] is False and CONFIG["lowcar"]["on"] is True


def _run(code, flag):
    return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, NEWS_POSTER=flag, PICK_ROUND_TOP="0=3,4=6", DAILY_CAP="24", DAILY_MAX="25"), capture_output=True, text=True, check=True).stdout.split("\n")[-2]


def test_the_switch_reaches_every_program():
    code = """import sys; sys.path[:0]=['poster','research_free']
import post, pick, topicmix
r = lambda h, **k: dict(dict(headline_ta=h, headline_en='', importance='Medium', notes='', slides_spec='{}', reel_link='', source=''), **k)
print(post.SOFT_CAP, post.DAY_MAX, pick.ROUND_TOP, topicmix.cfg()['day_total'], int(post.poster_format(r('ஸ்ரீரங்கம் கோவிலில் சிறப்பு தரிசனம்'))),
      int(post.poster_format(r('திருச்சியில் நாளை மின்தடை'))), int(post.poster_format(r('ஸ்ரீரங்கம் கோவிலில் சிறப்பு தரிசனம்', notes='manual link'))), sep='|')"""
    assert _run(code, "1") == "35|38|0=5,4=8,8=8,12=6,16=5,20=3|35|1|0|0"
    assert _run(code, "0") == "24|25|0=3,4=6|24|0|0|0"


def test_a_poster_is_recorded_like_a_reel_and_never_posted_twice():
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    assert '"kind": "reel" if as_poster else "carousel"' in src and 'still_needed(sid, PAGE, "reel" if as_poster else "carousel")' in src
    assert "llm.ask_json(s, u, light=True)" in src      # only the free models write poster text


def test_a_reel_made_ahead_never_takes_the_posters_place():
    """28 Dec: RN-721 had a reel in poster/prebuilt, so the news chosen as a poster would have gone out as that reel"""
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    assert "poster_jpgs = make_poster(row, spec, caption, work) if as_poster else []\n    if poster_jpgs:\n        cached = None" in src
    assert src.index("if as_poster and PREBUILD:") < src.index("poster_jpgs = make_poster(")      # the prebuild run makes no poster (nor a reel for it)


def test_facts_that_stand_only_above_the_full_text_come_too():
    """28 Dec: RN-721's poster lost 'மார்கழி மாதம் முழுவதும்' and 'ஏழு நாட்கள்'; other news had the last date or the phone number only there"""
    d = json.loads((ROOT / "tests" / "data" / "poster_RN-721.json").read_text(encoding="utf-8"))
    pts = " ".join(np.content(d["headline_ta"], d["caption"])["points"])
    assert "மார்கழி மாதம் முழுவதும்" in pts and "2006" in pts and "20 நாட்கள்" in pts
    top = CAP.replace("\n\n📰", "\n⏳ விண்ணப்பிக்க கடைசி நாள்: டிசம்பர் 31, 2026\n📍 இடம்: எடமலைப்பட்டி புதூர்\n📅 நாள்: 26 டிசம்பர் 2026\n🌉 கோரையாற்றின் குறுக்கே புதிய 4-வழி பாலம்"
                      "\n📢 இந்த விவரங்களை Save செய்து வைத்துக்கொள்ளுங்கள்.\n\n📰", 1)
    assert np.story(top)[1] == np.story(CAP)[1] + ["விண்ணப்பிக்க கடைசி நாள்: டிசம்பர் 31, 2026"]      # no place, news date, repeat or call to save
    assert np.story(CAP.replace("📰 முழு விவரம்:", "⏳ கடைசி நாள்: டிசம்பர் 31"))[1] == []      # no full text: still no poster


def test_bare_times_get_their_label_and_no_clock_time_is_the_big_number():
    """28 Dec: RN-725 showed 'காலை 6 – 9 மணி' alone, 'நேற்று' two days later and '5 மணிக்கு புறப்பட்டார்' as the big number"""
    d = json.loads((ROOT / "tests" / "data" / "poster_RN-725.json").read_text(encoding="utf-8"))
    ask = lambda s, u: {"points": [], "sub": "", "big": {"value": "5", "label": "மணிக்கு புறப்பட்ட"}}      # noqa: E731
    c = np.content(d["headline_ta"], d["caption"], ask=ask)
    assert "தரிசன நேரம்: காலை 6 – 9 மணி; மதியம் 1 – மாலை 5.30 மணி; மாலை 6.30 – இரவு 8 மணி" in c["points"]
    assert not any(p.startswith(("காலை 6", "மதியம் 1", "மாலை 6.30")) for p in c["points"]) and c["big"] is None
    assert not any("நேற்று" in p for p in c["points"]) and any("டிசம்பர் 26" in p for p in c["points"])


def test_an_awareness_event_is_no_drug_crime(monkeypatch):
    on(monkeypatch)
    import learned
    kind = lambda h: np.wanted(np.no_drug_slogan(h), learned.topic(np.no_drug_slogan(h)), CONFIG)      # noqa: E731
    assert kind("திருச்சியில் 520 வீரர்களின் உலக சாதனை சிலம்ப நிகழ்ச்சி: போதைப்பொருள் இல்லாத தமிழகத்தை வலியுறுத்தல்")      # RN-727
    for h in ("திருச்சியில் போதைப்பொருள் விற்பனை: 3 பேர் கைது", "போதைப்பொருள் ஒழிப்பு சோதனை: 2 கிலோ கஞ்சா பறிமுதல்", "போதை மாத்திரை விற்ற இளைஞர் கைது"):
        assert not kind(h), h


def test_names_and_places_survive_the_shortening():
    """28 Dec: RN-729 said 'a new hotel with 126 rooms' without whose, and 'Taj, GRT and Blossom' without where"""
    d = json.loads((ROOT / "tests" / "data" / "poster_RN-729.json").read_text(encoding="utf-8"))
    ask = lambda s, u: {"points": [{"from": 2, "text": "ரயில்வே சந்திப்பு அருகே 126 அறைகளுடன் புதிய ஹோட்டல் கட்டி வருகிறது"}, {"from": 3, "text": "தாஜ், ஜிஆர்டி மற்றும் பிளாசம் குழுமங்கள் ஹோட்டல் அமைக்கத் திட்டமிட்டுள்ளன"},      # noqa: E731
                                   {"from": 4, "text": "டிவிஎஸ் டோல்கேட் பகுதியிலும் ஒரு ஹோட்டல் தொடங்கப்பட உள்ளது"}]}
    c = np.content(d["headline_ta"], d["caption"], ask=ask)
    pts = " ".join(c["points"])
    assert all(w in pts for w in ("மேரியட்", "126", "திருவானைக்கோவில்", "விமான நிலையம்", "பிளாசம்")) and "AI 3/" in c["how"]
    assert "டிவிஎஸ் டோல்கேட் பகுதியிலும் ஒரு ஹோட்டல் தொடங்கப்பட உள்ளது" in c["points"]      # a good short line stays
    assert c["head"] == "திருச்சியில் 4 புதிய 5 ஸ்டார் ஹோட்டல்கள்: 2028-க்குள் திறக்கத் திட்டம்!"
    for h in ("இன்று முதல் திருச்சி - காரைக்கால் ரயில் இயங்கும்", "திருச்சி - புதுக்கோட்டை சாலையில் வழிப்பறி", "திருச்சியில் நாளை காலை 10 - பிற்பகல் 3 மணி வரை மின்தடை"):
        assert np._head(h) == h


def test_real_posters_are_drawn(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    try:
        with pw.sync_playwright() as p:
            exe = os.environ.get("CHROME_PATH")
            p.chromium.launch(**({"executable_path": exe} if exe else {})).close()
    except Exception:
        pytest.skip("no browser here")
    from PIL import Image
    for n in ("721", "713", "725", "729"):
        d = json.loads((ROOT / "tests" / "data" / f"poster_RN-{n}.json").read_text(encoding="utf-8"))
        jpgs = np.render(np.content(d["headline_ta"], d["caption"], "திருச்சி", np.date_of(d["caption"]), "RN-" + n), tmp_path / n)
        assert 1 <= len(jpgs) <= 4 and all(Image.open(j).size == (1080, 1440) for j in jpgs)
