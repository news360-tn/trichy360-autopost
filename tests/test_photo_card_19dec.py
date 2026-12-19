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
        self.assertIn("#mini{top:1242px", css)

    def test_colours_and_text_style(self):
        css = reel4.STYLES["PC"]
        self.assertIn("#hook .h1{color:#FFD233", css)
        self.assertIn("text-align:center", css)
        self.assertIn("border-width:28px 28px 156px 28px", css)      # owner 19 Dec: a wider white strip, a bigger photo
        self.assertIn("rgba(110,0,0", css)
        self.assertIn("box-shadow:0 0 0 2400px #D7191F", css)

    def test_long_headline_stays_under_the_card(self):
        # owner 19 Dec review: "#hook{top:..!important}" beat the fit's inline top - a zoomed long headline jumped onto the photo
        self.assertIn("#hook{top:1414px;left:44px;right:44px}", reel4.STYLES["PC"])
        self.assertNotIn("#hook{top:1414px !important", reel4.STYLES["PC"])

    def test_drop_script_only_for_pc(self):
        src = (ROOT / "reel" / "reel4.py").read_text()
        self.assertIn('if st == "PC" and html_.count("</body>") == 1:', src)
        self.assertIn('globals().get("reel_style")', src)      # owner 19 Dec: Namakkal / Coimbatore have no reel_style()

    def test_pc_page_gets_the_script(self):
        import os
        os.environ["REEL_STYLE"] = "PC"
        try:
            old = reel4._build_html_page
            reel4._build_html_page = lambda spec, *a, **k: "<html><body>x</body></html>"
            out = reel4.build_html({"story": "RN-1"}, [], [], [], 0, 0, 0, {})
        finally:
            reel4._build_html_page = old
            del os.environ["REEL_STYLE"]
        self.assertIn("const ch=[0]", out)
        self.assertEqual(out.count("</body>"), 1)
        self.assertIn("mini.style.setProperty('opacity','1','important')", reel4.PC_JS)
        self.assertEqual(reel4.PC_JS.count("<script>"), 1)


if __name__ == "__main__":
    unittest.main()
