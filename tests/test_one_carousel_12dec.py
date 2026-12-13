"""owner 12 Dec: ONE news carousel a day, only with 5-7 news (low-interest news + news over the day's reel limit), at the page's best
evening time from its own views (lowcar.slot_choices 16:00 / 18:00 / 20:00, default 18:00)."""
import datetime as dt
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import lowinterest as L      # noqa: E402

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["lowcar"]
NOW = dt.datetime(2026, 12, 13, 10, 0, tzinfo=IST)


def hist(views_by_hour):
    out, i = {}, 0
    for h, vs in views_by_hour.items():
        for v in vs:
            out[str(i)] = {"t": (NOW - dt.timedelta(days=2)).replace(hour=h, minute=15).isoformat(), "views": v}
            i += 1
    return out


class OneCarousel12Dec(unittest.TestCase):
    def test_config(self):
        self.assertTrue(CFG["best_slot"] and CFG["max_per_day"] == 2)      # owner 13 Dec: up to 2 a day (was one_a_day)
        self.assertEqual((CFG["min"], CFG["max"]), (5, 7))
        self.assertEqual(CFG["slot_choices"], ["16:00", "18:00", "20:00"])

    def test_best_slot_from_views(self):
        h = hist({16: [100] * 6, 18: [900] * 6, 20: [500] * 6})
        self.assertEqual(L.best_slot(CFG, h, NOW), "18:00")
        h = hist({16: [100] * 6, 18: [900] * 3, 20: [500] * 6})      # 18:00 has too few posts
        self.assertEqual(L.best_slot(CFG, h, NOW), "20:00")
        self.assertEqual(L.best_slot(CFG, {}, NOW), "18:00")      # no history: the default

    def test_one_slot_a_day(self):      # owner 13 Dec: best time 20:00 -> the 2nd carousel cannot be 2-3 hours later the same day
        with mock.patch.object(L, "best_slot", lambda cfg, hist=None, now=None: "20:00"):
            self.assertEqual([s.strftime("%H:%M") for s in L.slots(CFG, NOW.date())], ["20:00"])
        with mock.patch.object(L, "best_slot", lambda cfg, hist=None, now=None: "20:00"):
            self.assertEqual(len(L.slots(dict(CFG, max_per_day=1), NOW.date())), 1)

    def test_lowcar_needs_five(self):
        src = (ROOT / "poster" / "lowcar.py").read_text(encoding="utf-8")
        self.assertIn("now_rows, left = take(cand)", src)      # owner 13 Dec: one post of 5-7 news (tests/test_two_carousels_13dec.py)
        self.assertIn("over_reel_limit(r)", src)


if __name__ == "__main__":
    unittest.main()
