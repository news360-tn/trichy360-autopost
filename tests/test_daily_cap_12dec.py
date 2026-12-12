"""owner 12 Dec: 20 normal news a day; news 21-25 only a power cut or a news our insights rate viral (high_signal >= 0.3);
after 25 only a power cut (never missed)."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import post      # noqa: E402

NEWS = {"headline_ta": "கோவையில் விழா", "caption": "கோவையில் விழா", "category": "விழா"}
CUT = {"headline_ta": "கோவையில் நாளை மின்தடை", "caption": "கோவையில் நாளை மின்தடை", "category": "மின் தடை"}


class DailyCap12Dec(unittest.TestCase):
    def check(self, n, row, viral=False, cut=False):
        with mock.patch.object(post, "news_today", lambda page, now=None: n), mock.patch.object(post, "SOFT_CAP", 20), \
                mock.patch.object(post, "DAY_MAX", 25), mock.patch.object(post, "is_power_cut", lambda r: cut), \
                mock.patch.object(post, "high_signal", lambda r, pt=None: (0.4, "crime") if viral else None):
            return post.cap_wait(row, "pg")

    def test_twenty_normal(self):
        self.assertEqual(self.check(19, NEWS), "")
        self.assertIn("only a power cut or a news our insights rate viral", self.check(20, NEWS))

    def test_21_to_25_must_go(self):
        self.assertEqual(self.check(22, NEWS, viral=True), "")
        self.assertEqual(self.check(24, CUT, cut=True), "")

    def test_after_25_only_power_cut(self):
        self.assertIn("at most 25", self.check(25, NEWS, viral=True))
        self.assertEqual(self.check(30, CUT, cut=True), "")

    def test_workflow_and_config(self):
        wf = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")
        self.assertIn('DAILY_CAP: "20"', wf)
        self.assertIn('DAILY_MAX: "25"', wf)
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["prime_time"]["high_signal_min"], 0.3)

    def test_high_signal_threshold(self):
        import learned
        with mock.patch.object(learned, "engine_score", lambda h: (0.31, "x")):
            self.assertTrue(post.high_signal({"caption": "a"}, {"high_signal_min": 0.3}))
        with mock.patch.object(learned, "engine_score", lambda h: (0.2, "x")):
            self.assertIsNone(post.high_signal({"caption": "a"}, {"high_signal_min": 0.3}))
        with mock.patch.object(learned, "engine_score", lambda h: (None, "not ready")):
            self.assertIsNone(post.high_signal({"caption": "a"}, {"high_signal_min": 0.3}))


if __name__ == "__main__":
    unittest.main()
