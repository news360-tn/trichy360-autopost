"""owner 13 Dec review of the day's runs: (1) the 30-minute autofix timer ran once or twice a day, so news held by the fact-check waited
3+ hours - the watchdog now starts it every 40 min (05:00-23:00 IST); (2) the Facebook views check looked at one news a check, so the
other news' views were read hours late - every news whose 2 hours are up is judged in the same check."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for d in ("poster", "research_free"):
    sys.path.insert(0, str(ROOT / d))
import watchdog as W      # noqa: E402
import facebook as fb      # noqa: E402
import post as P      # noqa: E402

UTC = dt.timezone.utc
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
ON = {"on": True, "after_min": 120, "top_share": 0.3, "days": 3, "min_samples": 8}
NOW = dt.datetime(2026, 12, 13, 8, 30, tzinfo=UTC)      # 14:00 IST


class AutofixWatchdog(unittest.TestCase):
    def test_due(self):
        self.assertTrue(W.autofix_due(NOW, []))
        self.assertTrue(W.autofix_due(NOW, [("completed", NOW - dt.timedelta(minutes=41))]))
        self.assertFalse(W.autofix_due(NOW, [("completed", NOW - dt.timedelta(minutes=20))]))
        self.assertFalse(W.autofix_due(NOW, [("in_progress", NOW - dt.timedelta(hours=3))]))
        self.assertFalse(W.autofix_due(NOW, None))      # GitHub did not answer: never start blind
        night = dt.datetime(2026, 12, 13, 2, 0, tzinfo=IST)
        self.assertFalse(W.autofix_due(night, []))

    def test_started(self):
        src = (ROOT / "poster" / "watchdog.py").read_text(encoding="utf-8")
        self.assertIn('if autofix_due(now, runs("autofix.yml")):', src)
        self.assertIn('elif wf == "autofix.yml":', src)
        self.assertIn("workflow_dispatch", (ROOT / ".github" / "workflows" / "autofix.yml").read_text())


class CarouselNotAReel(unittest.TestCase):
    def test_carousel_not_counted_in_the_reel_cap(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            for n in ("20261213-030000-coimbatore-RN-1.json", "20261213-040000-coimbatore-CAR-20261213-1800-1.json",
                      "20261213-050000-coimbatore-rasipalan.json"):
                (d / n).write_text("{}")
            with mock.patch.object(P, "POSTED_DIR", d):
                self.assertEqual(P.news_today("coimbatore", NOW), 1)


class FbViewsTogether(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name)
        self.p = [mock.patch.object(fb, "STATE", self.state), mock.patch.object(fb, "_now", lambda: NOW),
                  mock.patch.object(fb, "views_cfg", lambda: ON), mock.patch.object(fb, "limited", lambda: {})]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()

    def put(self, sid, minutes_ago, pending=True, status="waiting"):
        d = {"story": sid, "kind": "reel", "status": status, "views_pending": pending, "ig_media": "M" + sid,
             "waiting_since": (NOW - dt.timedelta(minutes=minutes_ago)).isoformat(), "rank": {}}
        (self.state / f"coimbatore-{sid}-reel.json").write_text(json.dumps(d), encoding="utf-8")

    def test_every_due_news_listed_oldest_first(self):
        self.put("RN-1", 300)
        self.put("RN-2", 130)
        self.put("RN-3", 60)      # not 2 hours yet
        self.put("RN-4", 400, pending=False)      # already judged
        self.put("RN-5", 500, status="posted")
        self.assertEqual([d["story"] for d in fb.views_due("coimbatore")], ["RN-1", "RN-2"])

    def test_catchup_judges_them_all(self):
        self.put("RN-1", 300)
        self.put("RN-2", 130)
        judged = []
        with mock.patch.object(P, "DRY", False), mock.patch.object(P, "quiet_now", return_value=False), \
                mock.patch.object(P, "LABEL", {"coimbatore": "x"}), mock.patch.object(fb, "creds", lambda page: ("1", "t")), \
                mock.patch.object(P, "fb_judge_views", side_effect=lambda f, pg, d: judged.append(d["story"]) or False), \
                mock.patch.object(fb, "next_waiting", return_value=None):
            P.facebook_catchup()
        self.assertEqual(judged, ["RN-1", "RN-2"])

    def test_judge_writes_result(self):
        self.put("RN-1", 300)
        d = fb.views_due("coimbatore")[0]
        with mock.patch.object(P, "bridge_get", return_value={"token": "t"}), \
                mock.patch.object(P, "ig", return_value={"data": [{"values": [{"value": 900}]}]}):
            self.assertTrue(P.fb_judge_views(fb, "coimbatore", d))      # too few samples: it goes
        rec = json.loads((self.state / "coimbatore-RN-1-reel.json").read_text(encoding="utf-8"))
        self.assertFalse(rec["views_pending"])
        self.assertEqual(rec["views"], 900)


if __name__ == "__main__":
    unittest.main()
