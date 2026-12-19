"""Owner 19 Dec review: on FULL / FULLG a long headline's yellow (orange) box let its last line spill out under the box and ran
into the captions. Now the captions wait for the headline (as on D / E), the box has room under its last line, the two lines shrink
further, and the whole headline is kept above y 1630 (Instagram safe area)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reel"))
import reel4  # noqa: E402

SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")


class FullHookFit(unittest.TestCase):
    def test_captions_wait_for_the_headline(self):
        self.assertTrue({"FULL", "FULLG"} <= reel4.HOOK_CLEAN)
        self.assertIn("A", reel4.HOOK_CLEAN)      # owner 19 Dec night: one thing on screen at a time - A waits too

    def test_box_has_room_and_text_shrinks(self):
        for k in ("FULL", "FULLG"):
            css = reel4.STYLES[k]
            self.assertIn("--h1min:48;--h2min:38;--hookbot:1630;", css)
            self.assertIn("padding:10px 50px 8px 26px}", css)
            self.assertNotIn("padding:10px 50px 0 26px}", css)
        self.assertIn("fitEl(document.querySelector('#hook .h2'),V('--h2max',210),V('--h2min',48));", SRC)

    def test_design_a_is_not_changed(self):
        self.assertEqual(reel4.STYLES.get("A", ""), "")


if __name__ == "__main__":
    unittest.main()
