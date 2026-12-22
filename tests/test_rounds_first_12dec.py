"""owner 12 Dec: 6 news rounds 00:15 / 04:15 / 08:15 / 12:15 / 16:15 / 20:15 IST (45 min before Kovai Minnal's 01/05/09/13/17/21),
a written news posts as soon as it is ready 05:45-24:00 (at night it waits for 05:45), a power cut at any hour, power-cut check
every 30 min 05:15-22:15."""
import datetime as d
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import post      # noqa: E402
import watchdog as W      # noqa: E402

IST = d.timezone(d.timedelta(hours=5, minutes=30))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


def at(h, m=0):
    return d.datetime(2026, 12, 13, h, m, tzinfo=IST)


class RoundsFirst12Dec(unittest.TestCase):
    def test_round_times_before_kovai_minnal(self):
        wf = ROOT / ".github" / "workflows" / ("pick.yml" if (ROOT / ".github" / "workflows" / "pick.yml").exists() else "research_free.yml")
        crons = re.findall(r'\n    - cron: "(\d+) ([\d,]+) \* \* \*"', wf.read_text(encoding="utf-8"))
        times = sorted(((int(h) * 60 + int(m) + 330) % 1440) for m, hs in crons for h in hs.split(","))
        self.assertEqual(times, [15, 255, 495, 735, 975, 1215])      # 00:15 ... 20:15 IST
        for ours, his in zip(times, (60, 300, 540, 780, 1020, 1260)):
            self.assertEqual(his - ours, 45)
        self.assertEqual([h * 60 + m for h, m in W.ROUNDS], times)

    def test_counts(self):
        wf = ROOT / ".github" / "workflows" / "pick.yml"
        if wf.exists():
            t = wf.read_text(encoding="utf-8")
            self.assertIn('PICK_ROUND_TOP: "0=3,4=5,8=3,12=3,16=3,20=2"', t)
            self.assertIn('PICK_EXTRA_MAX: "0"', t)

    def test_posts_when_ready_night_waits_power_cut_any_hour(self):
        news = {"headline_ta": "பள்ளி ஆண்டு விழா", "category": "கல்வி"}
        cut = {"headline_ta": "நாளை மின்தடை", "category": "மின் தடை"}
        for age in (1.0, 30.0):      # owner 14 Dec: also a news older than max_wait_hours (18) - it waited all day and still never posts at night
            with mock.patch.dict(post.CONFIG, {"prime_time": CFG["prime_time"]}), mock.patch.object(post, "age_hours", return_value=age):
                for h, m in ((5, 45), (9, 0), (12, 30), (13, 0), (22, 30), (23, 59)):
                    self.assertEqual(post.prime_wait(news, at(h, m)), "", (h, m, age))
                for h, m in ((0, 5), (0, 30), (3, 0), (5, 44)):
                    self.assertEqual(post.prime_wait(news, at(h, m)), "", (h, m, age))      # owner 21 Dec: 24 hours a day - the night is open (time_shape block quotas decide)
                    self.assertEqual(post.prime_wait(cut, at(h, m)), "", (h, m, age))      # owner 22 Dec evening: night hold off - night power cuts get the most views
                for h, m in ((5, 45), (9, 0), (22, 30), (23, 59)):
                    self.assertEqual(post.prime_wait(cut, at(h, m)), "", (h, m, age))
                # the switch still works: night_hold ["00:00", "05:45"] makes a power cut found at night wait for 05:45
                hold = {"power_cut": dict(post.CONFIG.get("power_cut") or {}, night_hold=["00:00", "05:45"])}
                with mock.patch.dict(post.CONFIG, hold):
                    for h, m in ((0, 5), (3, 0), (5, 44)):
                        self.assertIn("05:45", post.prime_wait(cut, at(h, m)), (h, m, age))
        self.assertFalse(CFG["prime_time"]["pace"]["enabled"])

    def test_round_restarted_15_min_late(self):
        old = [("completed", at(20, 20) - d.timedelta(days=1))]
        self.assertFalse(W.round_overdue(at(4, 25), old))
        self.assertTrue(W.round_overdue(at(4, 31), old))

    def test_power_cut_every_30_min(self):
        self.assertEqual((W.PC_FROM, W.PC_TO, W.PC_EVERY), (5 * 60 + 15, 22 * 60 + 15, 30))
        self.assertTrue(W.powercut_due(at(5, 20), [("completed", at(4, 0))]))
        self.assertFalse(W.powercut_due(at(10, 0), [("completed", at(9, 40))]))
        self.assertTrue(W.powercut_due(at(10, 0), [("completed", at(9, 29))]))


if __name__ == "__main__":
    unittest.main()
