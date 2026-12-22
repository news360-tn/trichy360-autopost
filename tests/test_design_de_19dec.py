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


if __name__ == "__main__":
    unittest.main()
