"""owner 22 Dec ("the score must keep updating; the news with the higher score is selected and posted first"): the learned engine leads
the pick (8 x engine + 0.5 x keyword), ready news posts by its learned score (a news waiting 3 h+ still first), the engine learns from
reels 2+ days old with recent reels weighing more"""
import datetime as D
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


class Config(unittest.TestCase):
    def test_values(self):
        self.assertEqual(8, CFG["pick_score"]["engine_weight"])
        self.assertIn(CFG["pick_score"]["keyword_weight"], (0, 0.1, 0.5))      # owner 22 Dec: per page from its own backtest (Coimbatore 0, Erode 0.1)
        self.assertEqual((True, 3), (CFG["post_order"]["by_score"], CFG["post_order"]["overdue_h"]))


class PickScore(unittest.TestCase):      # the district pick runs in pick.reach_score (collect.score stays the keyword score)
    AT = D.datetime(2026, 12, 22, 9, 0, tzinfo=D.timezone.utc)

    def rs(self, e, score=6.0):
        import collect, learned, pick
        it = {"id": "x", "title": "சாதாரண செய்தி", "score": score, "published": "2026-12-22T08:30:00+00:00"}
        with mock.patch.object(learned, "engine_score", return_value=e), mock.patch.object(learned, "mix_adj", return_value=0.0), \
                mock.patch.object(learned, "reach_weight", return_value=(0.5, "other", "w")), \
                mock.patch.object(collect, "pick_weights", return_value=(8.0, 0.5)):
            return pick.reach_score(it, self.AT)[0]

    def test_engine_leads(self):
        self.assertAlmostEqual(16.0, self.rs((1.0, "")) - self.rs((-1.0, "")), places=3)      # 8 x (1 - -1)
        self.assertAlmostEqual(1.0, self.rs((0.0, ""), 8.0) - self.rs((0.0, ""), 6.0), places=3)      # the keyword score x0.5

    def test_old_sum_without_engine(self):
        self.assertAlmostEqual(6.0 + 3 * 0.5, self.rs((None, "not ready")), places=3)
        self.assertAlmostEqual(2.0, self.rs((None, ""), 8.0) - self.rs((None, ""), 6.0), places=3)


class PostOrder(unittest.TestCase):
    def rows(self):
        return [{"story_id": "RN-1", "headline_ta": "low", "_age": 1.0}, {"story_id": "RN-2", "headline_ta": "high", "_age": 0.5},
                {"story_id": "RN-3", "headline_ta": "mid", "_age": 5.0}, {"story_id": "RN-4", "headline_ta": "நாளை மின்தடை", "_age": 0.2}]

    def order(self, cfg):
        import post
        sc = {"low": -0.5, "high": 1.2, "mid": 0.3, "நாளை மின்தடை": 0.0}
        with mock.patch.object(post, "ready", return_value=True), mock.patch.object(post, "set_started", return_value=True), \
                mock.patch.object(post, "carousel_hold", return_value=False), mock.patch.object(post, "is_must_topic", return_value=False), \
                mock.patch.object(post, "is_power_cut", side_effect=lambda r: "மின்தடை" in r["headline_ta"]), \
                mock.patch.object(post, "age_hours", side_effect=lambda r: r["_age"]), \
                mock.patch.object(post, "row_score", side_effect=lambda r: sc[r["headline_ta"]]), \
                mock.patch.dict(post.CONFIG, {"post_order": cfg}):
            return [r["story_id"] for r in post.pick_all(self.rows())]

    def test_by_score(self):
        self.assertEqual(["RN-4", "RN-3", "RN-2", "RN-1"], self.order({"by_score": True, "overdue_h": 3}))      # cut, overdue, then best first

    def test_oldest_when_off(self):
        self.assertEqual(["RN-4", "RN-3", "RN-1", "RN-2"], self.order({"by_score": False}))


class Learning(unittest.TestCase):
    def rows(self, recent_topic):
        out, t0 = [], D.datetime(2026, 12, 1, 10, tzinfo=D.timezone.utc)
        for d in range(20):
            for k in range(6):
                crime = k < 3
                good = (crime and d < 10) or (not crime and d >= 10) if recent_topic else crime
                cap = "சேலம் கொலை வழக்கில் கைது" if crime else "சேலம் குடிநீர் சாலை பணி"
                out.append({"caption": cap, "t": (t0 + D.timedelta(days=d, minutes=k)).isoformat(), "views": 3000 if good else 1000,
                            "ig_reels_avg_watch_time": 8000})
        return out

    def test_recent_reels_weigh_more(self):
        import learned
        flat = learned.learn(self.rows(True), half_life=0)
        rec = learned.learn(self.rows(True), half_life=5)
        self.assertGreater(rec["topic"]["civic"][0], flat["topic"]["civic"][0])      # civic did well lately: it rises faster
        self.assertEqual(5, rec["half_life_d"])

    def test_engine_age(self):
        import insights
        now = D.datetime(2026, 12, 22, 12, tzinfo=D.timezone.utc)
        self.assertTrue(insights.engine_age_ok({"t": "2026-12-20T10:00:00+0000"}, now))
        self.assertFalse(insights.engine_age_ok({"t": "2026-12-21T10:00:00+0000"}, now))
        self.assertTrue(insights.engine_age_ok({"final": True, "t": "x"}, now))


if __name__ == "__main__":
    unittest.main()
