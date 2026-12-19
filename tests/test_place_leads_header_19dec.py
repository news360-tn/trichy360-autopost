"""Owner 19 Dec: every page shows "<district> 360" in the top-right logo AND again on the left - the same name twice. The left side
now leads with the place of the news (the location pin, big, at the top left); the page name stays in the logo (and the end card)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reel"))
import reel4  # noqa: E402


class PlaceLeads(unittest.TestCase):
    def test_page_name_not_repeated_on_the_left(self):
        self.assertIn("#hdr .nm{display:none}", reel4.CSS)
        for k, css in reel4.STYLES.items():
            self.assertNotRegex(css, r"#hdr \.nm\{[^}]*display:(?!none)", k)

    def test_place_on_top_and_clear_of_the_logo(self):
        self.assertIn("#pin{position:absolute;left:48px;top:150px;", reel4.CSS)
        self.assertIn("max-width:830px;", reel4.CSS)                 # 48 + 830 < 904, where the logo starts
        self.assertIn("#hdr{position:absolute;left:48px;top:236px;", reel4.CSS)

    def test_band_designs(self):
        self.assertIn("#hdr{top:262px}#pin{top:170px;background:none;color:#D7191F;", reel4.STYLES["D"])
        self.assertIn("#hdr{top:262px}#pin{top:170px;", reel4.STYLES["E"])
        for k in ("D", "E"):
            self.assertIn("font:800 52px/1.2 'BT','NST'", reel4.STYLES[k])
            self.assertNotIn("#pin{top:318px", reel4.STYLES[k])

    def test_logo_and_end_card_keep_the_page_name(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn('<img id="plogo" src="{logo}">', src)
        self.assertIn("FOLLOW @{page['handle']}", src)


if __name__ == "__main__":
    unittest.main()
