"""owner 19 Dec: the 6th live design PC (Photo Card) - picture in a white tilted card on red, no text over the picture,
headline yellow, text with a dark red drop shadow, the card's strip always written"""
import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
import reel4  # noqa: E402

CFG = json.loads((ROOT / "poster" / "config.json").read_text())


class PhotoCard(unittest.TestCase):
    def test_in_rotation_and_window_pool(self):
        self.assertIn("PC", CFG["reel_rotation"])
        self.assertIn("PC", reel4.STYLES)
        self.assertIn("PC", reel4.WINDOW_DESIGNS)
        self.assertIn("PC", reel4.HOOK_CLEAN)

    def test_no_text_over_picture(self):
        css = reel4.STYLES["PC"]
        self.assertIn(".card,#sum{visibility:hidden !important}", css)
        self.assertIn("#mini{top:1218px", css)

    def test_colours_and_text_style(self):
        css = reel4.STYLES["PC"]
        self.assertIn("#hook .h1{color:#FFD233", css)
        self.assertIn("text-align:center", css)
        self.assertIn("rgba(110,0,0", css)
        self.assertIn("box-shadow:0 0 0 2400px #D7191F", css)

    def test_drop_script_only_for_pc(self):
        src = (ROOT / "reel" / "reel4.py").read_text()
        self.assertIn('if reel_style(spec) == "PC" and html_.count("</body>") == 1:', src)
        self.assertIn("mini.style.setProperty('opacity','1','important')", reel4.PC_JS)
        self.assertEqual(reel4.PC_JS.count("<script>"), 1)


if __name__ == "__main__":
    unittest.main()
