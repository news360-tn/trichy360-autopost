"""owner 13 Dec: the "AI Illustration" label is on EVERY reel / carousel slide whose picture the AI made, at its ORIGINAL size and
look (09:36: the night's smaller style undone) - reel4 21 px text + 22 px star, dark pill with border and shadow, same place."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "reel"))


class AiLabel13Dec(unittest.TestCase):
    def test_reel_label_original_size(self):
        import reel4
        self.assertIn("font:700 21px/1", reel4.AI_TAG_CSS)
        self.assertIn("background:rgba(7,20,51,.58)", reel4.AI_TAG_CSS)
        self.assertIn("right:64px;top:352px", reel4.AI_TAG_CSS)      # owner 22 Dec phase 2: under the logo, below Instagram's top bar
        self.assertNotIn("font:600 11px", reel4.AI_TAG_CSS)      # the night's small style is gone
        self.assertIn('width="22" height="22"', reel4.AI_TAG_HTML)
        self.assertIn("AI Illustration", reel4.AI_TAG_HTML)

    def test_label_switched_on(self):
        import json
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertIs(cfg.get("reel_ai_tag", True), True)

    def test_carousel_slide_label_on_ai_picture(self):
        import lowcar
        import lowcar_render as R
        self.assertTrue(lowcar.ai_picture({"images": '["https://x.r2.dev/a.jpg#ai"]'}))
        self.assertFalse(lowcar.ai_picture({"images": '["https://x.r2.dev/a.jpg"]'}))
        it = {"img": "", "ai": True, "hl": "h", "short": "h", "secs": [], "loc": "", "cat": "செய்தி", "icon": "news", "sdate": ""}
        self.assertIn("AI Illustration", R._ai(True))
        self.assertEqual(R._ai(False), "")
        self.assertIn("AI Illustration", R._collage([dict(it, img="/tmp/a.jpg")], 0, 0, 10, 10))
        self.assertNotIn("AI Illustration", R._collage([dict(it, img="/tmp/a.jpg", ai=False)], 0, 0, 10, 10))


if __name__ == "__main__":
    unittest.main()
