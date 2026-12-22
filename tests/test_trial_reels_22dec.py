"""owner 22 Dec: Instagram trial reels (config trial_reels) - weak topics only, never power cut / accident / crime / collab,
per-day cap, off after the until date, a refused trial_params is retried once without it."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import post      # noqa: E402
import learned   # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
NOON = datetime(2026, 12, 23, 12, 0, tzinfo=IST)
CFG = {"on": True, "until": "2026-12-29", "per_day": 5, "topics": ["temple", "other"]}
TEMPLE = {"headline_ta": "திருச்சி கோயிலில் தேர்த் திருவிழா", "headline_en": "Temple car festival"}


class Trial22Dec(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ps = [mock.patch.object(post, "POSTED_DIR", Path(self.tmp.name)),
                   mock.patch.object(post, "PAGE", "trichy"),
                   mock.patch.object(post, "ALL_ROWS", []),
                   mock.patch.dict(post.CONFIG, {"trial_reels": CFG}),
                   mock.patch.object(learned, "topic", lambda t: "temple")]
        for p in self.ps:
            p.start()

    def tearDown(self):
        for p in self.ps:
            p.stop()
        self.tmp.cleanup()

    def test_weak_topic_is_trial(self):
        self.assertTrue(post.trial_wanted(TEMPLE, False, NOON))

    def test_strong_topic_is_not(self):
        with mock.patch.object(learned, "topic", lambda t: "crime"):
            self.assertFalse(post.trial_wanted(TEMPLE, False, NOON))

    def test_never_power_cut_accident_crime_collab(self):
        for head in ("திருச்சியில் நாளை மின் தடை", "திருச்சியில் லாரி விபத்தில் 2 பேர் காயம்", "திருச்சியில் திருடன் கைது",
                     "கோயிலில் முதியவர் உயிரிழப்பு"):
            self.assertFalse(post.trial_wanted({"headline_ta": head}, False, NOON), head)
        self.assertFalse(post.trial_wanted(TEMPLE, True, NOON))      # collab reel
        self.assertFalse(post.trial_wanted(dict(TEMPLE, importance="High"), False, NOON))      # urgent
        self.assertFalse(post.trial_wanted(dict(TEMPLE, headline_en="Breaking: temple"), False, NOON))

    def test_other_pages_never(self):
        with mock.patch.object(post, "PAGE", "madurai"):
            self.assertFalse(post.trial_wanted(TEMPLE, False, NOON))

    def test_per_day_cap(self):
        for n in range(5):
            (Path(self.tmp.name) / f"2026122{n}-trichy-RN-{n}.json").write_text(
                json.dumps({"trial": True, "at": NOON.isoformat()}))
        self.assertEqual(post.trial_today(NOON), 5)
        self.assertFalse(post.trial_wanted(TEMPLE, False, NOON))
        self.assertTrue(post.trial_wanted(TEMPLE, False, NOON + timedelta(days=1)))      # next day starts again

    def test_off_after_until(self):
        self.assertTrue(post.trial_on(datetime(2026, 12, 29, 23, 0, tzinfo=IST)))
        self.assertFalse(post.trial_on(datetime(2026, 12, 30, 0, 5, tzinfo=IST)))
        with mock.patch.dict(post.CONFIG, {"trial_reels": dict(CFG, on=False)}):
            self.assertFalse(post.trial_on(NOON))

    def test_high_score_skipped(self):
        post.ALL_ROWS.extend([dict(TEMPLE, headline_ta=f"h{i}", researched="23 Dec 2026, 09:00") for i in range(3)])
        with mock.patch.object(post, "row_score", lambda r: {"h0": 0.1, "h1": 0.2, "h2": 0.9}.get(r["headline_ta"], 1.0)):
            self.assertFalse(post.trial_wanted(TEMPLE, False, NOON))      # 1.0 is above the median
            self.assertTrue(post.trial_wanted(dict(TEMPLE, headline_ta="h1"), False, NOON))

    def test_trial_params_sent(self):
        calls = []

        def fake(uid, token, params, collab):
            calls.append(dict(params))
            return "cid", False, ""
        with mock.patch.object(post, "_create_with_collab", fake):
            post.create_with_collab("u", "t", {"media_type": "REELS", "trial_params": post.TRIAL_PARAMS}, False)
        self.assertEqual(json.loads(calls[0]["trial_params"]), {"graduation_strategy": "SS_PERFORMANCE"})
        self.assertTrue(post.LAST_TRIAL[0])

    def test_api_error_retried_without_trial(self):
        calls = []

        def fake(uid, token, params, collab):
            calls.append(dict(params))
            if "trial_params" in params:
                raise RuntimeError("Instagram u/media: {'code': 100, 'message': 'Invalid parameter trial_params'}")
            return "cid", False, ""
        with mock.patch.object(post, "_create_with_collab", fake):
            r = post.create_with_collab("u", "t", {"media_type": "REELS", "trial_params": post.TRIAL_PARAMS}, False)
        self.assertEqual(r[0], "cid")
        self.assertEqual(len(calls), 2)
        self.assertNotIn("trial_params", calls[1])
        self.assertFalse(post.LAST_TRIAL[0])

    def test_normal_reel_has_no_trial_params(self):
        calls = []
        with mock.patch.object(post, "_create_with_collab", lambda u, t, p, c: calls.append(p) or ("cid", False, "")):
            post.create_with_collab("u", "t", {"media_type": "REELS"}, False)
        self.assertNotIn("trial_params", calls[0])

    def test_config_and_insights_keep_trial(self):
        c = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["trial_reels"]
        self.assertEqual(c["per_day"], 5)
        self.assertTrue(c["until"])
        src = (ROOT / "poster" / "insights.py").read_text(encoding="utf-8")
        self.assertIn('row["trial"] = True', src)


if __name__ == "__main__":
    unittest.main()
