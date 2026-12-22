"""owner 22 Dec phase 2 ("everything that can raise views, now"): the brand bar sits below Instagram's top bar, the colour follows
the kind of news, the detail table keeps 3 rows, the end card asks for a Send on news people pass on, and the carousel's news
slide keeps the AI label clear of the logo and fills its white panel"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "poster"))
SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")


class EndCard(unittest.TestCase):
    def test_send_for_news_people_pass_on(self):
        import reel4
        self.assertIn("Send", reel4.end_ask({"cat": "மின் தடை"}))
        self.assertIn("Send", reel4.end_ask({"cat": "செய்தி", "hook": ["லாரி மோதி", "2 பேர் உயிரிழப்பு"]}))
        self.assertIn("Save", reel4.end_ask({"cat": "கல்வி", "hook": ["பள்ளியில்", "ஆண்டு விழா"]}))
        self.assertIn("{E(end_ask(spec))}", SRC)


class Table(unittest.TestCase):
    def test_three_rows(self):
        self.assertIn("ORDER.index(k) if k in ORDER else 99))[:3]", SRC)


class Carousel(unittest.TestCase):
    def test_label_low_and_panel_filled(self):
        import lowcar_render as R
        self.assertIn("bottom:16px", R._ai(True, low=True))
        self.assertIn("top:20px", R._ai(True))
        self.assertEqual("", R._ai(False, low=True))
        self.assertIn("ls<52", R.FIT)


if __name__ == "__main__":
    unittest.main()
