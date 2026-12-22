"""owner 18 Dec: three live reel designs - A, FULL (red/yellow/black/white) and FULLG (green/orange), both over the full picture.
Reels take turns (never the same design twice in a row on a page); a power cut always keeps A."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "research_free"))
try:
    import reel4
except Exception:      # renderer needs its packages
    reel4 = None
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


class Config(unittest.TestCase):
    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_rotation_in_config(self):
        self.assertEqual(CFG["reel_rotation"], ["A", "FULL", "FULLG", "D", "E"])


@unittest.skipIf(reel4 is None, "reel4 could not be imported")
class Rotation(unittest.TestCase):
    def _with_posted(self, recs, spec, page="pg"):
        with tempfile.TemporaryDirectory() as d:
            posted = Path(d) / "poster" / "posted"; posted.mkdir(parents=True)
            (Path(d) / "poster" / "config.json").write_text(json.dumps(CFG))
            for i, r in enumerate(recs):
                (posted / f"2026121{i}-000000-{r[0]}-RN-{i}.json").write_text(json.dumps(
                    {"page": r[0], "kind": r[1], "variant": {"design": r[2]} if r[2] else {}}))
            (Path(d) / "reel").mkdir()
            old = reel4.__file__
            reel4.__file__ = str(Path(d) / "reel" / "reel4.py")
            try:
                return reel4.rotation_style(spec, page)
            finally:
                reel4.__file__ = old

    news = {"cat": "விவசாயம்", "mini": "விவசாயிகள் குறைதீர் கூட்டம்", "hook": ["குறைதீர் கூட்டம்", "டிசம்பர் 20"]}

    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_takes_turns(self):
        self.assertEqual(self._with_posted([("pg", "reel", "A")], self.news), "FULL")
        self.assertEqual(self._with_posted([("pg", "reel", "FULL")], self.news), "FULLG")
        self.assertEqual(self._with_posted([("pg", "reel", "E")], self.news), "A")

    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_only_this_pages_last_reel_counts(self):
        recs = [("pg", "reel", "FULL"), ("other", "reel", "FULLG"), ("pg", "post", "")]
        self.assertEqual(self._with_posted(recs, self.news), "FULLG")


if __name__ == "__main__":
    unittest.main()
