"""Owner 19 Dec: "the footer picture is not mandatory, do not use it - only the logo is mandatory". The page's footer strip
(reel/assets/footer_*.png) is no longer put on any news reel; the round page logo at the top right stays."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")


class NoFooterStrip(unittest.TestCase):
    def test_footer_strip_not_on_the_reel(self):
        self.assertNotIn('<img id="foot"', SRC)

    def test_page_logo_stays(self):
        self.assertIn("R.LOGO", SRC)
        self.assertIn('<img id="plogo" src="{logo}">', SRC)

    def test_ad_and_promo_layers_do_not_need_it(self):
        for name in ("adbanner360.py", "promo360.py"):
            f = ROOT / "reel" / name
            if f.exists():
                t = f.read_text(encoding="utf-8")
                if "foot" in t:
                    self.assertIn("if(ft)", t)      # they only hide it when it is there


if __name__ == "__main__":
    unittest.main()
