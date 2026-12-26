"""owner 13 Dec: captions like Kovai Minnal on every page - news body, English search line, the page's 5 tags from
reach.hashtag_profiles (page tag last), then "📰 Source: <paper>: <link>" at the very end; no 🔎 keyword line."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))


class Caption13Dec(unittest.TestCase):
    def test_config(self):
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertIs(cfg.get("keywords"), False)
        self.assertIsNone(cfg["reach"].get("hashtag_rule"))

    def test_final_caption_pattern(self):
        import post
        row = {"story_id": "RN-1", "headline_ta": "சாலை விபத்தில் ஒருவர் காயம்", "headline_en": "One injured in road accident",
               "location": "நகரம்", "category": "விபத்து",
               "caption": "🚨 சாலை விபத்தில் ஒருவர் காயம்\n\n📰 முழு விவரம்:\nவிபத்து நடந்தது.\n📍 இடம்: நகரம்\n\n#Test #விபத்து",
               "source": "https://www.dinamalar.com/news/x/1"}
        cap = post.final_caption(row)
        self.assertNotIn("🔎", cap)
        self.assertTrue(cap.rstrip().split("\n")[-1].startswith("#"), cap[-200:])
        self.assertIn("\n🔗 https://www.dinamalar.com/news/x/1\n\n#", cap)
        tags = re.findall(r"#[^\s#]+", cap.split("🔗")[1])
        self.assertIn(post.TAG.lower(), [t.lower() for t in tags])
        self.assertLessEqual(len(tags), 5)


if __name__ == "__main__":
    unittest.main()
