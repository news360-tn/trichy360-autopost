"""owner 30 Dec: "which news suitable for poster, which news reels, how to decide". Measured on 5,145 reels of 35 days: crime, accidents, deaths, missing people and power
cuts are always reels; the page's own learned score decides the rest, with a small push for the kinds of news that run far (or not) as a reel"""
import json
import re
import sys
import unittest
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import newsposter as np      # noqa: E402
import posterdesign      # noqa: E402

CONFIG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
SRC = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("NEWS_POSTER", "1")


@pytest.mark.parametrize("head", [
    "ஆத்தூரில் ஏரியில் மண் கடத்திய டிப்பர் லாரி பறிமுதல்", "குளித்தலை பகுதியில் 5 பேர் காணாமல் போனதாகப் புகார்", "கடவூர் அருகே விவசாயியை தாக்கிய 3 பேர் மீது வழக்கு", "லஞ்ச வழக்கில் செயல் அலுவலர் சஸ்பெண்ட்",
    "ஏல முறைகேடு புகார் அளித்தவருக்கு மிரட்டல்", "கலெக்டர் ஆபீசில் வாலிபர் தீக்குளிக்க முயற்சி", "சிறுமி வன்கொடுமை வழக்கு: 20 ஆண்டு சிறை தண்டனை", "லாரி மோதி முதியவர் உயிரிழப்பு"])
def test_crime_and_trouble_are_always_reels(head):
    poster, why = np.decide(head, "civic", CONFIG, score=-2, cut=0)
    assert not poster and "always a reel" in why


@pytest.mark.parametrize("head", ["கோவை உக்கடத்தில் புதிய பேருந்து முனையம்", "நெற்பயிரில் பூச்சி தாக்குதல்: வேளாண் துறை ஆலோசனை", "மரவள்ளியில் நோய் தாக்குதல் அதிகரிப்பு", "கோவிலில் பலிபீடம் அமைப்பு"])
def test_a_word_that_only_looks_like_crime_is_none(head):
    assert not np.sensitive(head)


def test_the_kind_of_news_leans_on_the_score():
    assert np.lean("ஆனைமலையில் யானை கூட்டம் அட்டகாசம்") == np.LEAN and np.lean("கோவிலில் ஆண்டு விழா") == -np.LEAN and np.lean("புதிய சாலை பணி தொடக்கம்") == 0
    far, near = "குடிநீர் தட்டுப்பாடு: மக்கள் அவதி", "அமைச்சர் பங்கேற்ற நிகழ்ச்சி"
    assert not np.wanted(far, "civic", CONFIG, score=-.05, cut=0) and np.wanted(near, "politics", CONFIG, score=.05, cut=0)
    assert np.wanted(far, "civic", CONFIG, score=-.5, cut=0) and not np.wanted(near, "politics", CONFIG, score=.5, cut=0)      # a clear score is stronger than the kind


def test_jobs_and_exams_go_by_their_score():
    """their reels do well (2.9 times a normal reel on average): no fixed poster"""
    assert np.lean("அரசு துறையில் 200 பணியிடங்கள்: விண்ணப்பிக்க கடைசி நாள்") == 0


def test_every_choice_has_its_reason():
    for a in (dict(score=.3, cut=0), dict(score=-.3, cut=0), dict(), dict(score=1, cut=0, today=(20, 0)), dict(score=-1, cut=0, today=(0, 15)), dict(blocked=True)):
        poster, why = np.decide("புதிய சாலை பணி", "civic", CONFIG, **a)
        assert isinstance(poster, bool) and len(why) > 10
    assert "newsposter.decide(" in SRC and "format: {'poster' if as_poster else 'reel'} - " in SRC


def test_a_poster_never_shows_a_picture_of_another_news(monkeypatch, tmp_path):
    """30 Dec: a smiling woman stood on a poster about a water shortage. A wrong picture: the picture of the topic, else the design without a photo"""
    import imagegen
    import post
    pic = tmp_path / "p.jpg"
    from PIL import Image
    Image.new("RGB", (720, 1280), "gray").save(pic)
    seen = {}
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setitem(sys.modules, "llm", type(sys)("llm"))
    monkeypatch.setattr(post, "poster_picture", lambda *a: (pic, True))
    monkeypatch.setattr(post, "recent_designs", lambda: [])
    monkeypatch.setattr(np, "topic_picture", lambda *a: None)
    monkeypatch.setattr(np, "render", lambda c, out: seen.update(c) or [pic])
    row = {"headline_ta": "மணப்பாறையில் குடிநீர் தட்டுப்பாடு: மக்கள் அவதி", "headline_en": "Water shortage", "story_id": "RN-1"}
    cap = row["headline_ta"] + "\n\n📰 முழு விவரம்:\nமூன்று நாட்களாக குடிநீர் வரவில்லை. மக்கள் காலி குடங்களுடன் காத்திருந்தனர்.\n\n📍 மணப்பாறை | 30-12-2026"
    for fits in (True, False):
        seen.clear()
        monkeypatch.setattr(imagegen, "matches", lambda data, head, poster=False: fits or not poster)
        assert post.make_poster(row, {}, cap, tmp_path) and bool(seen.get("pic")) is fits


def test_the_picture_check_of_a_poster_also_looks_at_the_mood(monkeypatch):
    import imagegen
    asked = []

    class Answer:
        status_code = 200
        raise_for_status = staticmethod(lambda: None)
        json = staticmethod(lambda: {"candidates": [{"content": {"parts": [{"text": '{"match": true, "bad_text": false}'}]}}]})
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(imagegen, "_vision_models", lambda key: ["m"])
    monkeypatch.setattr(imagegen.requests, "post", lambda url, **k: asked.append(json.dumps(k["json"])) or Answer())
    assert imagegen.matches(b"x", "Water shortage") and imagegen.matches(b"x", "Water shortage", poster=True)
    assert "smiles" not in asked[0] and "smiles" in asked[1]      # the reels' check stays as it was


class SmallThings(unittest.TestCase):
    def test_a_coloured_number_never_cuts_a_word(self):
        self.assertIn('<b class="hot">3.8 கிலோமீட்டர்</b> நீள', np._hot("3.8 கிலோமீட்டர் நீள சாலை"))
        self.assertIn('<b class="hot">50 பேருக்கும்</b>', np._hot("முகாமில் 50 பேருக்கும் சான்று"))
        self.assertIn('<b class="hot">ரூ.24.34 கோடி</b>', np._hot("மதிப்பு ரூ.24.34 கோடி ஆகும்"))

    def test_no_rain_is_no_rain_news(self):
        h = "திருப்பரங்குன்றம் பகுதியில் மழையின்றி நெற்பயிர்கள் கருகி விவசாயிகள் கவலை"
        self.assertEqual(np.scene_of(h), "farm")
        self.assertNotEqual(posterdesign.kicker_of(h), "வானிலை")
        pics = next(v for k, v in np.TOPIC_PICS if re.search(k, h))
        self.assertIn("agriculture", pics)
        self.assertEqual(np.scene_of("சேலத்தில் கனமழை எச்சரிக்கை"), "weather")

    def test_the_first_point_does_not_say_the_headline_again(self):
        h = "திருப்பரங்குன்றம் மானாவாரி பகுதியில் மழையின்றி நெற்பயிர்கள் கருகி விவசாயிகள் கடும் கவலை"
        body = ("திருப்பரங்குன்றம் மானாவாரி பகுதியில் மழையின்றி நெற்பயிர்கள் கருகி விவசாயிகள் கவலை அடைந்துள்ளனர். கிணறுகளில் நீர்மட்டம் வற்றியதால் பயிர்கள் காய்ந்துள்ளன. "
                "ஆடி மாதம் நாற்று பாவி பயிரிட்ட விவசாயிகள் மழை பெய்யும் என்ற நம்பிக்கையில் இருந்தனர். அரசு உரிய இழப்பீடு வழங்க வேண்டும் என விவசாயிகள் கோரிக்கை விடுத்தனர்.")
        c = np.content(h, h + "\n\n📰 முழு விவரம்:\n" + body + "\n\n📍", "மதுரை", "30 டிசம்பர் 2026", "1", "", "", None, page="madurai", paper="")
        self.assertFalse(c["points"][0].startswith("திருப்பரங்குன்றம் மானாவாரி"), c["points"])
        self.assertTrue(any("இழப்பீடு" in p for p in c["points"]))

    def test_who_said_it_stands_last(self):
        h = "கள்ளக்குறிச்சி மாவட்டத்தில் ஆதிதிராவிட விவசாயிகளுக்கு எண்ணெய்பனை சாகுபடி செய்ய சிறப்பு மானியம்"
        body = ("கள்ளக்குறிச்சி மாவட்டத்தில் ஆதிதிராவிட விவசாயிகளுக்கு எண்ணெய்பனை சாகுபடி செய்ய சிறப்பு மானிய உதவி வழங்கப்படுகிறது. தோட்டக்கலை துணை இயக்குநர் இதனை தெரிவித்துள்ளார். "
                "நடப்பாண்டில் 40 எக்டர் இலக்கில் 8 எக்டர் ஆதிதிராவிட விவசாயிகளுக்கு ஒதுக்கப்பட்டுள்ளது. ஒரு எக்டருக்கு 29 ஆயிரம் ரூபாய் நடவு மானியம் வழங்கப்படுகிறது. "
                "ஆர்வமுள்ள விவசாயிகள் தோட்டக்கலை அலுவலரை அணுகி பயன்பெறலாம்.")
        c = np.content(h, h + "\n\n📰 முழு விவரம்:\n" + body + "\n\n📍", "கள்ளக்குறிச்சி", "30 டிசம்பர் 2026", "1", "", "", None, page="kallakurichi", paper="")
        self.assertIn("40 எக்டர்", c["points"][0])
        self.assertIn("இதனை தெரிவித்துள்ளார்", c["points"][-1])


class SmallThings(unittest.TestCase):
    def test_a_coloured_number_never_cuts_a_word(self):
        self.assertIn('<b class="hot">3.8 கிலோமீட்டர்</b> நீள', np._hot("3.8 கிலோமீட்டர் நீள சாலை"))
        self.assertIn('<b class="hot">50 பேருக்கும்</b>', np._hot("முகாமில் 50 பேருக்கும் சான்று"))
        self.assertIn('<b class="hot">ரூ.24.34 கோடி</b>', np._hot("மதிப்பு ரூ.24.34 கோடி ஆகும்"))

    def test_no_rain_is_no_rain_news(self):
        h = "திருப்பரங்குன்றம் பகுதியில் மழையின்றி நெற்பயிர்கள் கருகி விவசாயிகள் கவலை"
        self.assertEqual(np.scene_of(h), "farm")
        self.assertNotEqual(posterdesign.kicker_of(h), "வானிலை")
        self.assertEqual(next(v for k, v in np.TOPIC_PICS if re.search(k, h)), "weather_04")      # the sun on a dry street, no canal full of water
        self.assertIn("agriculture", next(v for k, v in np.TOPIC_PICS if re.search(k, "நெல் சாகுபடி பணி தீவிரம்")))
        self.assertEqual(np.scene_of("சேலத்தில் கனமழை எச்சரிக்கை"), "weather")

    def test_the_first_point_does_not_say_the_headline_again(self):
        h = "திருப்பரங்குன்றம் மானாவாரி பகுதியில் மழையின்றி நெற்பயிர்கள் கருகி விவசாயிகள் கடும் கவலை"
        body = ("திருப்பரங்குன்றம் மானாவாரி பகுதியில் மழையின்றி நெற்பயிர்கள் கருகி விவசாயிகள் கவலை அடைந்துள்ளனர். கிணறுகளில் நீர்மட்டம் வற்றியதால் பயிர்கள் காய்ந்துள்ளன. "
                "ஆடி மாதம் நாற்று பாவி பயிரிட்ட விவசாயிகள் மழை பெய்யும் என்ற நம்பிக்கையில் இருந்தனர். அரசு உரிய இழப்பீடு வழங்க வேண்டும் என விவசாயிகள் கோரிக்கை விடுத்தனர்.")
        c = np.content(h, h + "\n\n📰 முழு விவரம்:\n" + body + "\n\n📍", "மதுரை", "30 டிசம்பர் 2026", "1", "", "", None, page="madurai", paper="")
        self.assertFalse(c["points"][0].startswith("திருப்பரங்குன்றம் மானாவாரி"), c["points"])
        self.assertTrue(any("இழப்பீடு" in p for p in c["points"]))

    def test_who_said_it_stands_last(self):
        h = "கள்ளக்குறிச்சி மாவட்டத்தில் ஆதிதிராவிட விவசாயிகளுக்கு எண்ணெய்பனை சாகுபடி செய்ய சிறப்பு மானியம்"
        body = ("கள்ளக்குறிச்சி மாவட்டத்தில் ஆதிதிராவிட விவசாயிகளுக்கு எண்ணெய்பனை சாகுபடி செய்ய சிறப்பு மானிய உதவி வழங்கப்படுகிறது. தோட்டக்கலை துணை இயக்குநர் இதனை தெரிவித்துள்ளார். "
                "நடப்பாண்டில் 40 எக்டர் இலக்கில் 8 எக்டர் ஆதிதிராவிட விவசாயிகளுக்கு ஒதுக்கப்பட்டுள்ளது. ஒரு எக்டருக்கு 29 ஆயிரம் ரூபாய் நடவு மானியம் வழங்கப்படுகிறது. "
                "ஆர்வமுள்ள விவசாயிகள் தோட்டக்கலை அலுவலரை அணுகி பயன்பெறலாம்.")
        c = np.content(h, h + "\n\n📰 முழு விவரம்:\n" + body + "\n\n📍", "கள்ளக்குறிச்சி", "30 டிசம்பர் 2026", "1", "", "", None, page="kallakurichi", paper="")
        self.assertIn("40 எக்டர்", c["points"][0])
        self.assertIn("இதனை தெரிவித்துள்ளார்", c["points"][-1])
