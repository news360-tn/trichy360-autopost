"""Owner 19 Dec: the D/E outline looked like thin drawn lines. Now: one thick frame flush with the video edge (no gap, no
separate corners), thicker bands that end at the frame, the page name in red on D, and the "முக்கியச் செய்தி" label kept
clear of the red band, with a long hook made smaller so it never leaves the Instagram safe area (y 285-1635)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reel"))
import reel4  # noqa: E402

SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")


class ThickFrame(unittest.TestCase):
    def test_frame_is_thick_and_flush(self):
        for k, frame in (("D", "#D7191F"), ("E", "#FFD233")):
            css = reel4.STYLES[k]
            self.assertIn(f"body::after{{content:\"\";position:fixed;inset:0;z-index:45;border:30px solid {frame};", css)
            self.assertNotIn("inset:12px", css)
            self.assertNotIn("inset:4px", css)
            self.assertIn("body::before{display:none}", css)
            self.assertNotIn("left top/150px 24px", css)          # the old separate corner marks are gone

    def test_bands_are_thick_and_flat(self):
        for k in ("D", "E"):
            css = reel4.STYLES[k]
            self.assertEqual(len(re.findall(r"border-(?:bottom|top):22px solid", css)), 2)
            self.assertNotIn("border-bottom:12px", css)
            self.assertNotIn("border-top:12px", css)
            self.assertIn("height:382px", css)                     # the window still starts at y 404

    def test_page_name_red_on_white(self):
        self.assertIn("#hdr .nm{font:800 54px/1.05 'BT','NST';color:#D7191F;", reel4.STYLES["D"])
        self.assertIn("#hdr .nm{font:800 54px/1.05 'BT','NST';color:#fff;", reel4.STYLES["E"])     # E keeps white on red

    def test_label_has_a_gap_under_the_band(self):
        for k in ("D", "E"):
            css = reel4.STYLES[k]
            top = int(re.search(r"#hook\{top:(\d+)px", css).group(1))
            self.assertGreaterEqual(top - (1322 + 22), 20)
            self.assertIn("#cap{left:62px;right:62px;top:1392px;height:240px}", css)
            self.assertIn("#mini{top:412px;left:58px;right:58px;", css)

    def test_long_hook_stays_in_the_safe_area(self):
        for k in ("D", "E"):
            self.assertIn("--h1min:40;--hookbot:1630;", reel4.STYLES[k])
        self.assertIn("fitEl(document.querySelector('#hook .h1'),V('--h1max',360),V('--h1min',56));", SRC)
        self.assertIn("const HB=V('--hookbot',0)", SRC)
        self.assertIn("if(r.bottom>HB)", SRC)
        for k in ("A",):                                     # design A is not changed (FULL / FULLG: tests/test_full_hook_fit_19dec.py)
            self.assertNotIn("--hookbot", reel4.STYLES.get(k, ""))
            self.assertNotIn("--h1min", reel4.STYLES.get(k, ""))


if __name__ == "__main__":
    unittest.main()
