"""owner 14 Dec: the daily rasipalan (கிளி ஜோசியம்) starts at 5:00 AM IST - same content, format and sources as before, only earlier.
It posts as soon as the sources have today's rasipalan (they publish by about 06:30), never twice a day, and is never counted in the
news cap (20 + 5 reels a day / evening reserve)."""
import datetime as d
import json
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster")); sys.path.insert(0, str(ROOT / "rasipalan")); sys.path.insert(0, str(ROOT / "research_free"))
import watchdog as W      # noqa: E402

UTC = d.timezone.utc


def ist(h, m):
    return d.datetime(2026, 12, 14, h, m, tzinfo=W.IST).astimezone(UTC)


OLD = [("completed", ist(0, 1) - d.timedelta(hours=8))]
WF = (ROOT / ".github" / "workflows" / "rasipalan.yml").read_text(encoding="utf-8")


class Schedule(unittest.TestCase):
    def test_timer_at_5am_ist(self):
        self.assertIn('cron: "30 23 * * *"', WF)      # 23:30 UTC + 5:30 = 05:00 IST
        for old in ('"5 1 * * *"', '"45 1 * * *"', '"15 2 * * *"', '"50 2 * * *"'):      # the earlier timers stay as backups
            self.assertIn(old, WF)

    def test_job_starts_at_5(self):
        src = (ROOT / "rasipalan" / "rasi_daily.py").read_text(encoding="utf-8")
        self.assertRegex(src, r'START_AT = os\.environ\.get\("START_AT", "02:20"\)')      # owner 14 Dec night: built from 02:20
        self.assertIn('PUBLISH_AT = os.environ.get("PUBLISH_AT", "05:00")', src)      # ... and published at 5:00 AM
        self.assertIn('GIVE_UP_AT = os.environ.get("GIVE_UP_AT", "09:00")', src)      # unchanged: never later than 9 AM
        self.assertIn("timeout-minutes: 340", WF)

    def test_watchdog_slot_from_5_05(self):
        self.assertEqual(W.decide(ist(2, 15), False, None, OLD, OLD, "", None), [])      # owner 14 Dec night: the slot opens at 02:20
        self.assertEqual(W.decide(ist(2, 25), False, None, OLD, OLD, "", None), ["rasipalan.yml"])
        self.assertEqual(W.decide(ist(5, 10), False, None, OLD, OLD, "", None), ["rasipalan.yml"])
        self.assertEqual(W.decide(ist(5, 10), True, None, OLD, OLD, "", None), [])      # already posted: nothing
        self.assertEqual(W.decide(ist(5, 10), False, None, [("in_progress", ist(5, 0))], OLD, "", None), [])      # the 5:00 job is still running
        self.assertEqual(W.decide(ist(8, 35), False, None, OLD, OLD, "", None), ["rasipalan.yml"])
        self.assertEqual(W.decide(ist(8, 45), False, None, OLD, OLD, "", None), [])      # never started after 8:40


class NotInTheNewsCap(unittest.TestCase):
    def test_rasipalan_and_gold_are_not_news(self):
        import post
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            for n in ("20261214-000000-pg-RN-1.json", "20261214-000500-pg-RN-2.json", "20261214-000100-pg-rasipalan.json",
                      "20261214-000200-pg-gold.json", "20261214-000300-pg-CAR-9.json"):
                (t / n).write_text("{}", encoding="utf-8")
            with mock.patch.object(post, "POSTED_DIR", t):
                self.assertEqual(post.news_today("pg", d.datetime(2026, 12, 14, 3, 0, tzinfo=UTC)), 2)


class NoSecondPost(unittest.TestCase):
    def setUp(self):
        if "swisseph" not in sys.modules:
            try:
                import swisseph      # noqa: F401
            except ImportError:      # the ephemeris is not needed here (only today's date and the state file are)
                sys.modules["swisseph"] = types.SimpleNamespace(set_sid_mode=lambda *a, **k: None, SIDM_LAHIRI=1, FLG_MOSEPH=4, FLG_SIDEREAL=65536)
        import rasi_daily
        self.R = rasi_daily

    def test_state_file_blocks_a_second_post(self):
        R = self.R
        day = d.date(2026, 12, 14)
        p = {"date_ta": "14 டிசம்பர் 2026"}
        with tempfile.TemporaryDirectory() as t:
            st = Path(t) / "pg.json"
            st.write_text(json.dumps({"date": "2026-12-14", "media_id": "1", "permalink": "https://x"}), encoding="utf-8")
            with mock.patch.object(R, "STATE", st), mock.patch.object(R, "REPOST", False):
                self.assertTrue(R.already_posted(day, p, None))
                st.write_text(json.dumps({"date": "2026-12-13", "media_id": "1"}), encoding="utf-8")
                self.assertEqual(R.already_posted(day, p, None), "")      # yesterday's post does not block today's


if __name__ == "__main__":
    unittest.main()
