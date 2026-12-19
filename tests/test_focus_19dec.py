"""Owner 19 Dec night: one thing on screen at a time - while the headline shows there are no captions and no ticker (design A too),
and with the ticker running the top one-line story is not shown again (the ticker carries it)."""
import sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))


class OneFocus(unittest.TestCase):
    def test_headline_alone(self):
        import reel4
        self.assertTrue({"A", "FULL", "FULLG", "D", "E", "PC", "ST"} <= set(reel4.HOOK_CLEAN))

    def test_ticker_after_headline(self):
        import reel4
        self.assertIn("t<D.hook_end-0.05", reel4.NEWS_TK_JS)

    def test_no_double_story_line(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn('NEWS_TK_CSS + "#mini{display:none !important}"', src)


if __name__ == "__main__":
    unittest.main()
