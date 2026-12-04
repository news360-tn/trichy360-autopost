"""3 Dec: one design per news in turn (A existing, B new template, C existing + new brand pieces) and music by the tone of the news."""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))

import reel4  # noqa: E402
import brand360  # noqa: E402
import news360v2  # noqa: E402
import reel as R  # noqa: E402


class Rotation(unittest.TestCase):
    def test_next_story_next_design(self):
        real = Path.read_text

        def config(rotation):
            def fake(self, *a, **k):
                if self.name == "config.json":
                    return json.dumps({"design_rotation": rotation})
                return real(self, *a, **k)
            return fake

        with mock.patch.object(Path, "read_text", config(True)):
            looks = [reel4.pick_look({"story": f"RN-{n}"}) for n in (300, 301, 302, 303)]
        self.assertEqual(looks, ["A", "B", "C", "A"])
        with mock.patch.object(Path, "read_text", config(False)):      # owner 4 Dec: one design (A) on every page
            looks = [reel4.pick_look({"story": f"RN-{n}"}) for n in (300, 301, 302, 303)]
        self.assertEqual(looks, ["A", "A", "A", "A"])

    def test_force_and_same_story_same_design(self):
        self.assertEqual(reel4.pick_look({"story": "RN-77"}), reel4.pick_look({"story": "RN-77"}))
        os.environ["REEL_LOOK_FORCE"] = "B"
        try:
            self.assertEqual(reel4.pick_look({"story": "RN-300"}), "B")
        finally:
            del os.environ["REEL_LOOK_FORCE"]

    def test_sponsored_reel_keeps_existing_design(self):
        os.environ["PROMO_JSON"] = "/tmp/promo.json"
        try:
            self.assertEqual(reel4.pick_look({"story": "RN-301"}), "A")
        finally:
            del os.environ["PROMO_JSON"]

    def test_falls_back_to_existing_design(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn('design B not made, the existing design is used', src)
        self.assertIn('design C pieces not added, the existing design is used', src)


class Mood(unittest.TestCase):
    def test_moods(self):
        self.assertEqual(reel4.news_mood({"hook": ["லாரி மோதி இருவர் உயிரிழப்பு"]}), "sad")
        self.assertEqual(reel4.news_mood({"hook": ["ஸ்ரீரங்கம் தேரோட்ட விழா"]}), "bright")
        self.assertEqual(reel4.news_mood({"hook": ["காற்று ஒலிப்பான்கள் பறிமுதல்"]}), "soft")


class Pages(unittest.TestCase):
    def test_brand_pieces_added(self):
        out = brand360.add("<html><body><div id='plogo'></div></body></html>", "@x360.official")
        for k in ("bo_rib", "bo_ring", "bo_foot", "@x360.official", "window.renderAt"):
            self.assertIn(k, out)

    def test_new_template_page(self):
        img = ROOT / "reel" / "assets" / "brand360" / "main_bg.jpg"
        spec = {"hook": ["ஒன்று இரண்டு", "மூன்று"], "date": "3 டிசம்பர் 2026", "cat": "செய்தி", "location": "திருச்சி", "images": [str(img)]}
        sents = [{"say": "ஒன்று இரண்டு", "a": 0.1, "b": 1.5}, {"say": "மூன்று நான்கு ஐந்து", "a": 3.4, "b": 6.0, "fact": "நான்கு"}]
        caps = [{"a": 3.4, "b": 6.0, "words": [["மூன்று", 3.4, 4.0], ["நான்கு", 4.0, 5.0], ["ஐந்து", 5.0, 6.0]]}]
        html = news360v2.page(spec, [], sents, caps, 3.2, 7.0, 10.0, R.PAGE)
        for k in ("window.renderAt", "function fitAll", "நான்கு", "gfoot", "hdr2"):
            self.assertIn(k, html)
        data = json.loads(html.split("const D=", 1)[1].split(", cl=", 1)[0])
        self.assertEqual([s["kind"] for s in data["scenes"]], ["intro", "story", "end"])


if __name__ == "__main__":
    unittest.main()
