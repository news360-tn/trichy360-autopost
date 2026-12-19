"""Owner 19 Dec night audit with very long text: a long category keeps its first whole words (header on one line, no cut word,
no "..."); design A's 3-line headline zooms down before the captions; a very long Photo Card fact gets a smaller font."""
import os, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")


class LongText(unittest.TestCase):
    def test_short_cat(self):
        import reel4
        self.assertEqual(reel4.short_cat("மாநகராட்சி குடிநீர் விநியோகம் மற்றும் உள்கட்டமைப்பு"), "மாநகராட்சி குடிநீர்")
        self.assertEqual(reel4.short_cat("கோவில் விவகாரம்"), "கோவில் விவகாரம்")
        self.assertNotIn("...", reel4.short_cat("அ " * 40))
        self.assertTrue(all(len(reel4.short_cat(x)) <= 28 or " " not in reel4.short_cat(x) for x in ("அஆஇ " * 20, "சுற்றுச்சூழல் விழிப்புணர்வு")))

    def test_wired(self):
        self.assertIn('spec = dict(spec, cat=short_cat(spec["cat"]))', SRC)
        self.assertIn('body{--hookbot:1170}', SRC)
        self.assertIn("if(act&&mini.scrollHeight>mini.clientHeight+f*0.6){while(f>22", SRC)


if __name__ == "__main__":
    unittest.main()
