import unittest
"""owner 19 Dec: D (white header/footer bands) and E (red bands) join the live rotation - A, FULL, FULLG, D, E take turns, one design per reel.
Rules from the owner: red / yellow / white only, black only for letters (no black backgrounds), nothing outside the outline,
captions never sit on the headline in the footer band."""
import json, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for d in ("reel", "research_free", "poster"):
    if str(ROOT / d) not in sys.path:
        sys.path.insert(0, str(ROOT / d))
try:
    import reel4
except Exception:      # pragma: no cover
    reel4 = None
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")


class Config(unittest.TestCase):
    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_five_designs_in_order(self):
        self.assertEqual(CFG["reel_rotation"], ["A", "FULL", "FULLG", "D", "E"])


@unittest.skipIf(reel4 is None, "reel4 could not be imported")
class Designs(unittest.TestCase):
    def test_d_and_e_exist(self):
        for k in CFG["reel_rotation"]:
            self.assertIn(k, reel4.STYLES)

    def test_no_black_backgrounds(self):
        for k in ("D", "E"):
            css = reel4.STYLES[k].lower()
            for bad in ("background:#0a0a0a", "background:#000", "background:black", "background:rgba(0,0,0", "background:rgba(5,5,5"):
                self.assertNotIn(bad, css, f"{k}: {bad}")

    def test_outline_and_guards(self):
        for k in ("D", "E"):
            css = reel4.STYLES[k]
            self.assertIn("body::after", css)               # the outline
            self.assertIn("body::after{display:none}", css)      # owner 19 Dec: one thick frame flush with the edge
            self.assertIn("body::before{display:none}", css)                 # no separate corners
            self.assertIn("-webkit-line-clamp:2", css)
            self.assertIn("#sum{top:580px}", css)
            self.assertIn("#hook{top:1368px;left:64px;right:170px}", css)    # headline inside the frame, a gap under the band
            self.assertIn("#foot{bottom:52px !important}", css)             # logo off the corner
            self.assertIn(".pic{top:374px;height:978px}", css)              # the picture fits the window between the bands
            self.assertIn("#stage::before", css)
            self.assertIn("#stage::after", css)
        self.assertIn("background:#fff;border-bottom:12px solid #D7191F", reel4.STYLES["D"])
        self.assertIn("border-bottom:10px solid #F2B705", reel4.STYLES["E"])

    def test_captions_wait_for_headline(self):
        self.assertEqual(reel4.HOOK_CLEAN, {"A", "D", "E", "FULL", "FULLG"})      # owner 19 Dec night: A too (one thing at a time)
        self.assertIn("(!D.clean_hook||t>=D.hook_end-0.05)", SRC)
        self.assertRegex(SRC, r"    style = [^\n]*\n    if style in HOOK_CLEAN:[^\n]*\n        data = data\[:-1\] \+ ', \"clean_hook\": true}'")
        for base in ({"a": 1}, {"a": 1, "clean_hook": False}):
            data = json.dumps(base)[:-1] + ', "clean_hook": true}'
            self.assertIs(json.loads(data)["clean_hook"], True)


@unittest.skipIf(reel4 is None, "reel4 could not be imported")
class Rotation(unittest.TestCase):
    def _next(self, last, spec=None):
        spec = spec or {"cat": "விவசாயம்", "mini": "விவசாயிகள் குறைதீர் கூட்டம்", "hook": ["குறைதீர் கூட்டம்", "டிசம்பர் 20"]}
        with tempfile.TemporaryDirectory() as d:
            posted = Path(d) / "poster" / "posted"; posted.mkdir(parents=True)
            (Path(d) / "poster" / "config.json").write_text(json.dumps(CFG))
            (posted / "20261219-000000-pg-RN-1.json").write_text(json.dumps({"page": "pg", "kind": "reel", "variant": {"design": last}}))
            (Path(d) / "reel").mkdir()
            old = reel4.__file__
            reel4.__file__ = str(Path(d) / "reel" / "reel4.py")
            try:
                return reel4.rotation_style(spec, "pg")
            finally:
                reel4.__file__ = old

    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_all_five_take_turns(self):
        self.assertEqual(self._next("FULLG"), "D")
        self.assertEqual(self._next("D"), "E")
        self.assertEqual(self._next("E"), "A")      # owner 21 Dec: only A, B, C, D, E take turns

    def test_power_cut_still_a(self):
        cut = {"cat": "மின் தடை", "mini": "நாளை மின் தடை", "hook": ["மின் தடை", "காலை 9 முதல் மாலை 5 வரை"]}
        self.assertEqual(self._next("FULLG", cut), "A")


if __name__ == "__main__":
    unittest.main()
