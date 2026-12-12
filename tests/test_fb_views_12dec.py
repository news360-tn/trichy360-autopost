"""owner 12 Dec: Facebook gets only the news that did well on Instagram (top 30% of the page's views 2 h after posting); a power cut
never waits for views. Config "facebook_views" (on for all 7 pages)."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import facebook as fb      # noqa: E402

ON = {"on": True, "after_min": 120, "top_share": 0.3, "days": 3, "min_samples": 8}
NOW = dt.datetime(2026, 12, 13, 8, 30, tzinfo=dt.timezone.utc)      # 2 PM IST


class FbViews12Dec(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name)
        self.p = [mock.patch.object(fb, "STATE", self.state), mock.patch.object(fb, "_now", lambda: NOW),
                  mock.patch.object(fb, "views_cfg", lambda: ON), mock.patch.object(fb, "limited", lambda: {}),
                  mock.patch.object(fb, "log"), mock.patch.object(fb, "creds", lambda page: ("1", "t"))]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()

    def test_config_on_for_every_page(self):
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8")).get("facebook_views") or {}
        self.assertTrue(cfg.get("on"))
        self.assertEqual(cfg.get("after_min"), 120)

    def share(self, caption, rank):
        return fb.share("erode", "RN-9", "reel", ["/tmp/x.mp4"], caption, "#Erode360", rank=rank, ig_media="1799",
                        filed=NOW.isoformat())

    def rec(self, sid="RN-9"):
        return json.loads((self.state / f"erode-{sid}-reel.json").read_text(encoding="utf-8"))

    def test_news_waits_for_its_views(self):
        self.share("ஈரோட்டில் சாலை விபத்து\nவிவரம்", {"urgent": False, "topic": "accident"})
        d = self.rec()
        self.assertEqual(d["status"], "waiting")
        self.assertTrue(d["views_pending"])
        self.assertTrue(fb.wait_reason(d["why"]))

    def test_power_cut_never_waits_for_views(self):
        with mock.patch.object(fb, "gate", lambda *a, **k: "less than 30 min since the last Facebook post"):
            self.share("ஈரோட்டில் நாளை மின்தடை\nபகுதிகள்", {"urgent": True, "power_cut": True, "topic": "power cut"})
        d = self.rec()
        self.assertFalse(d.get("views_pending"))      # it waits only for the gap, then goes - no views check

    def test_not_judged_before_two_hours(self):
        for sid, mins in (("RN-1", 30), ("RN-2", 130)):
            (self.state / f"erode-{sid}-reel.json").write_text(json.dumps(
                {"status": "waiting", "story": sid, "views_pending": True, "caption": "news", "rank": {},
                 "waiting_since": (NOW - dt.timedelta(minutes=mins)).isoformat(), "filed": NOW.isoformat()}), encoding="utf-8")
        self.assertEqual(fb.next_waiting("erode")["story"], "RN-2")

    def test_top_30_percent(self):
        for i, v in enumerate([100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]):
            fb.judge_views("erode", f"RN-{i}", v, NOW - dt.timedelta(hours=10 - i))
        ok, why = fb.judge_views("erode", "RN-50", 850, NOW)
        self.assertTrue(ok, why)
        ok, why = fb.judge_views("erode", "RN-51", 400, NOW)
        self.assertFalse(ok)
        self.assertIn("Instagram only", why)
        self.assertFalse(fb.wait_reason(why))

    def test_new_page_without_history_posts(self):
        ok, why = fb.judge_views("erode", "RN-1", 5, NOW)
        self.assertTrue(ok)

    def test_old_samples_forgotten(self):
        fb._views_file("erode").write_text(json.dumps({"samples": [
            {"at": (NOW - dt.timedelta(days=5)).isoformat(), "story": "RN-0", "views": 99999}]}), encoding="utf-8")
        self.assertEqual(fb.views_samples("erode"), [])

    def test_limited_page_top_views_is_important(self):
        with mock.patch.object(fb, "limited", lambda: {"on": True, "per_day": 5}):
            self.assertEqual(fb.limited_gate("erode", {"urgent": False, "views_ok": True, "topic": "event"}), "")

    def test_views_off_works_as_before(self):
        with mock.patch.object(fb, "views_cfg", lambda: {}), \
             mock.patch.object(fb, "gate", lambda *a, **k: "less than 30 min since the last Facebook post"):
            self.share("ஈரோட்டில் சாலை விபத்து", {"urgent": False, "topic": "accident"})
        self.assertFalse(self.rec().get("views_pending"))


if __name__ == "__main__":
    unittest.main()
