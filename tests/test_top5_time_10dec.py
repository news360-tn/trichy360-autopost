"""owner 10 Dec ("Yes fix it all pages live"): a GitHub schedule that starts many hours late (Trichy: 11:27 IST on 10 Dec) must not
post the day's top 5 in the morning and so block the 21:00 one."""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
import top5 as T      # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))


def at(h, m=0):
    return datetime(2026, 12, 10, h, m, tzinfo=IST)


class TooEarly(unittest.TestCase):
    def test_before_and_after_2030(self):
        self.assertEqual(T.EARLIEST, "20:30")
        for h, m in ((0, 30), (5, 54), (11, 27), (20, 29)):
            self.assertTrue(T.too_early(at(h, m)), (h, m))
        for h, m in ((20, 30), (21, 0), (21, 30), (23, 59)):
            self.assertFalse(T.too_early(at(h, m)), (h, m))
        self.assertTrue(T.too_early(datetime(2026, 12, 10, 5, 57, tzinfo=timezone.utc)))      # 11:27 IST

    def test_a_late_run_does_nothing(self):
        with mock.patch.object(T, "DRY", False), mock.patch.object(T, "too_early", return_value=True), \
                mock.patch.object(T, "todays_posts", side_effect=AssertionError("must not read the news")), \
                mock.patch.object(T.D, "bridge_get", side_effect=AssertionError("must not get a token")):
            self.assertEqual(T.main(), 0)


if __name__ == "__main__":
    unittest.main()
