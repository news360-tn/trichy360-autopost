"""owner 12 Dec: Meta limited Erode / Karur / Tirupur / Trichy on Facebook (368) since 7-8 Dec. On a page with config
"facebook_limited" on: only important news (power cut / urgent, best topic, owner news), 5 a day, only TODAY's news, no rasipalan /
gold / carousel / top 5, a repeated limit waits up to 48 h. Pages without it work as before."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import facebook as fb      # noqa: E402

ON = {"on": True, "per_day": 5, "max_block_h": 48, "max_wait_h": 12}
NOW = dt.datetime(2026, 12, 13, 14, 30, tzinfo=dt.timezone.utc)      # 8 PM IST


class FbLimited12Dec(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name)
        self.p = [mock.patch.object(fb, "STATE", self.state), mock.patch.object(fb, "_now", lambda: NOW)]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()

    def posted(self, n, page="erode"):
        for i in range(n):
            (self.state / f"{page}-RN-{i}-reel.json").write_text(json.dumps(
                {"status": "posted", "story": f"RN-{i}", "posted_at": (NOW - dt.timedelta(hours=3 + i)).isoformat()}), encoding="utf-8")

    def gate(self, rank, always=False, lim=ON):
        with mock.patch.object(fb, "limited", lambda: lim):
            return fb.gate("erode", rank, always)

    def test_config_only_on_the_limited_pages(self):
        with mock.patch.dict("os.environ", {"FB_LIMITED_OFF": ""}):
            self.assertEqual(bool(fb.limited()), ROOT.name.startswith(("erode", "karur", "tirupur", "trichy")))
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8")).get("facebook_limited") or {}
        name = ROOT.name
        if any(name.startswith(p) for p in ("erode", "karur", "tirupur", "trichy")):
            self.assertTrue(cfg.get("on"))
            self.assertEqual(cfg.get("per_day"), 10)      # owner 24 Dec: 10 a day like every page (was 5)
        elif name.startswith(("news360", "coimbatore", "salem")):
            self.assertFalse(cfg.get("on"))

    def test_only_important_news(self):
        self.assertEqual(self.gate({"urgent": True, "topic": "power cut"}), "")
        self.assertEqual(self.gate({"urgent": False, "best": True, "topic": "crime"}), "")
        self.assertEqual(self.gate({"urgent": False, "owner": True}), "")
        why = self.gate({"urgent": False, "best": False, "topic": "event", "weight": 0.9})
        self.assertIn(fb.IMPORTANT_ONLY, why)
        self.assertFalse(fb.wait_reason(why))      # not kept waiting
        self.assertIn(fb.IMPORTANT_ONLY, self.gate(None))

    def test_no_rasipalan_gold_carousel_top5(self):
        why = self.gate(None, always=True)
        self.assertIn(fb.IMPORTANT_ONLY, why)
        self.assertFalse(fb.wait_reason(why))

    def test_five_a_day(self):
        self.posted(5)
        why = self.gate({"best": True, "topic": "crime"})
        self.assertIn("5 a day", why)
        self.assertFalse(fb.wait_reason(why))      # a normal news is not kept for tomorrow
        why = self.gate({"urgent": True, "topic": "power cut"})
        self.assertIn("limit 5", why)
        self.assertTrue(fb.wait_reason(why))       # a power cut waits

    def test_normal_page_unchanged(self):
        self.assertEqual(self.gate({"urgent": False, "best": False, "topic": "event", "weight": 0.1}, lim={}), "")
        self.assertEqual(self.gate(None, always=True, lim={}), "")

    def test_same_day(self):
        self.assertTrue(fb.same_day("2026-12-13T01:00:00+05:30", NOW))
        self.assertFalse(fb.same_day("2026-12-12T23:50:00+05:30", NOW))
        self.assertFalse(fb.same_day("", NOW))

    def test_waiting_news_of_an_earlier_day_dropped(self):
        for sid, since in (("RN-1", "2026-12-12T20:00:00+05:30"), ("RN-2", "2026-12-13T19:45:00+05:30")):
            (self.state / f"erode-{sid}-reel.json").write_text(json.dumps(
                {"status": "waiting", "story": sid, "waiting_since": since, "filed": since, "caption": "news",
                 "rank": {"urgent": True}}), encoding="utf-8")
        with mock.patch.object(fb, "limited", lambda: ON):
            w = fb.next_waiting("erode")
        self.assertEqual(w["story"], "RN-2")
        old = json.loads((self.state / "erode-RN-1-reel.json").read_text(encoding="utf-8"))
        self.assertEqual(old["status"], "expired")

    def test_repeated_block_waits_48h(self):
        fb._pause_file("erode").write_text(json.dumps(
            {"until": (NOW - dt.timedelta(hours=1)).isoformat(), "hours": 24}), encoding="utf-8")
        with mock.patch.object(fb, "limited", lambda: ON), mock.patch.object(fb, "log"):
            fb._pause("erode", "Facebook video_reels: 400 368/1390008 We limit how often you can post")
        d = json.loads(fb._pause_file("erode").read_text(encoding="utf-8"))
        self.assertEqual(d["hours"], 48)


if __name__ == "__main__":
    unittest.main()
