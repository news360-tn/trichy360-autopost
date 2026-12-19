"""owner 11 Dec: the animated 'advertise with us' banner (reel/adbanner360.py) - power-cut reels only, never with a
sponsor ad, never changes a page it does not expect."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
import adbanner360 as A  # noqa: E402

PC = {"cat": "மின் தடை", "mini": "கோவையில் நாளை மின்தடை", "hook": ["இருகூர், சூலூரில் நாளை மின்தடை", "காலை 10 – மதியம் 3 வரை"]}
OTHER = {"cat": "விழா", "mini": "பள்ளியில் ஆண்டு விழா", "hook": ["பள்ளியில் ஆண்டு விழா", ""]}
PAGE = "<html><head><style>body{}</style></head><body><div id='foot'></div><script>const D={end_t:50};window.renderAt=function(t){};</script></body></html>"


class Banner(unittest.TestCase):
    def test_only_power_cut_on_listed_pages(self):
        cfg = {"powercut_ad": {"on": True, "pages": ["trichy"]}}
        self.assertTrue(A.wanted(cfg, "trichy", PC))
        self.assertFalse(A.wanted(cfg, "trichy", OTHER))
        self.assertFalse(A.wanted(cfg, "nowhere", PC))
        self.assertFalse(A.wanted({"powercut_ad": {"on": False, "pages": ["trichy"]}}, "trichy", PC))
        self.assertFalse(A.wanted({}, "trichy", PC))

    def test_config(self):
        # owner 18 Dec: the banner is switched off until the owner enables it - the setting must still be readable and
        # follow the switch either way
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        ad = cfg.get("powercut_ad") or {}
        self.assertIsInstance(ad.get("pages", []), list)
        self.assertEqual(bool(ad.get("on")) and "trichy" in ad.get("pages", []), A.wanted(cfg, "trichy", PC))

    def test_added_once_and_never_with_a_sponsor_ad(self):
        out = A.add(PAGE)
        self.assertIn('id="hb"', out)
        self.assertEqual(A.add(out), out)
        self.assertEqual(A.add(PAGE.replace("<body>", '<body><div id="adbox"></div>')), PAGE.replace("<body>", '<body><div id="adbox"></div>'))
        self.assertEqual(A.add("<html><body>no reel page</body></html>"), "<html><body>no reel page</body></html>")

    def test_words_and_pictures(self):
        out = A.add(PAGE)
        for w in ("தினசரி", "விளம்பர", "செய்யுங்கள்", "DM"):
            self.assertIn(w, out)
        self.assertNotIn("திசைரி", out)      # the typo in the owner's picture is fixed
        for n in ("film", "phone", "i1", "i2", "i3", "i4", "plane", "spark1", "spark2", "spark3"):
            self.assertTrue((A.ART / f"{n}.png").exists(), n)
        for _, p in A.FONT_FILES:
            self.assertTrue((ROOT / p).exists(), p)

    def test_reel4_hook(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("adbanner360.wanted(cfg, page_key, spec)", src)


if __name__ == "__main__":
    unittest.main()
