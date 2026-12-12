"""owner 11 Dec: since 16 Nov GitHub started the hourly power-cut check only 2-6 times a day; the posting job's watchdog starts it now"""
import datetime as d
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
import watchdog as W      # noqa: E402

IST = W.IST


def at(h, m):
    return d.datetime(2026, 12, 11, h, m, tzinfo=IST).astimezone(d.timezone.utc)


class PowercutTimer(unittest.TestCase):
    def test_started_when_none_ran_for_50_minutes(self):
        now = at(10, 0)
        self.assertTrue(W.powercut_due(now, [("completed", now - d.timedelta(minutes=55))]))
        self.assertIn("powercut.yml", W.decide(now, None, None, [], [], "", None, pc_runs=[("completed", now - d.timedelta(hours=9))]))

    def test_not_started_when_recent_or_running(self):
        now = at(10, 0)
        self.assertFalse(W.powercut_due(now, [("completed", now - d.timedelta(minutes=20))]))      # owner 12 Dec: every 30 min
        self.assertFalse(W.powercut_due(now, [("in_progress", now - d.timedelta(hours=3))]))
        self.assertFalse(W.powercut_due(now, None))      # GitHub did not answer: never start blind

    def test_only_in_the_day_window(self):
        old = [("completed", at(1, 0) - d.timedelta(hours=5))]
        self.assertFalse(W.powercut_due(at(5, 10), old))      # owner 12 Dec: from 05:15 (was 05:45)
        self.assertTrue(W.powercut_due(at(5, 20), old))
        self.assertTrue(W.powercut_due(at(22, 10), old))
        self.assertFalse(W.powercut_due(at(22, 20), old))
        self.assertNotIn("powercut.yml", W.decide(at(23, 0), None, None, [], [], "", None, pc_runs=old))

    def test_main_passes_the_runs_and_starts_it_live(self):
        src = (Path(W.__file__)).read_text(encoding="utf-8")
        self.assertIn('runs("powercut.yml"))', src)
        self.assertIn('elif wf == "powercut.yml":\n            start(wf, "dry=0")', src)


if __name__ == "__main__":
    unittest.main()
