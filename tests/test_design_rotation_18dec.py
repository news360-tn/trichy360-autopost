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

    def test_no_record_starts_a_new_design(self):
        self.assertEqual(self._with_posted([], self.news), "FULL")

    def test_without_design_records_the_count_takes_turns(self):
        one = self._with_posted([("pg", "reel", "")], self.news)
        two = self._with_posted([("pg", "reel", ""), ("pg", "reel", "")], self.news)
        self.assertNotEqual(one, two)
        self.assertIn(one, ("A", "FULL", "FULLG", "D", "E"))

    def test_power_cut_stays_a(self):
        cut = {"cat": "மின் தடை", "mini": "நாளை மின் தடை", "hook": ["மின் தடை", "காலை 9 முதல் மாலை 5 வரை"]}
        self.assertEqual(self._with_posted([("pg", "reel", "A")], cut), "A")

    def test_designs_have_alignment_guards(self):
        for k in ("FULL", "FULLG"):
            css = reel4.STYLES[k]
            self.assertIn("-webkit-line-clamp:2", css)
            self.assertIn("#sum{top:580px}", css)
            self.assertIn("--h1max:200", css)
            self.assertNotIn("#stage::after", css)      # full picture, no half block
        self.assertEqual(reel4.STYLES["A"], "")

    def test_style_set_before_render(self):
        src = Path(reel4.__file__).read_text(encoding="utf-8")
        self.assertIn('spec["style"] = rotation_style(spec, page_key)', src)
        self.assertIn("V('--h1max',360)", src)


@unittest.skipIf(reel4 is None, "reel4 could not be imported")
class RendererAlone(unittest.TestCase):
    """owner 19 Dec: on 18-19 Dec every live reel stayed A - the renderer runs as its own process and could not import
    poster/freshness.py. Run rotation_style the way post.py runs reel4.py: a fresh python, only reel/ and research_free/ on the path."""
    def test_renderer_alone_still_rotates(self):
        import os
        import subprocess
        code = ("import sys;sys.path=[p for p in sys.path if not p.rstrip('/').endswith('poster')];"
                "sys.path.insert(0,'.');sys.path.insert(0,'../research_free');import reel4;"
                "print(reel4.rotation_style({'cat':'விபத்து','mini':'சாலை விபத்து','hook':['விபத்து','இருவர் காயம்']},'no-such-page'))")
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        r = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT / "reel"), capture_output=True, text=True, env=env, timeout=120)
        out = r.stdout.strip().splitlines()
        self.assertEqual(out[-1] if out else r.stderr[-400:], "FULL")      # no reel yet on that page: the next design, not A

if __name__ == "__main__":
    unittest.main()
