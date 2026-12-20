"""owner 20 Dec: tools/hook_test.py splits reels by their hook and only counts reels a day old."""
import datetime, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import hook_test


class HookAB(unittest.TestCase):
    def test_split_and_age(self):
        now = datetime.datetime(2026, 12, 25, 12, tzinfo=hook_test.IST)
        rows = [{"t": "2026-12-21T01:00:00+0000", "variant": {"hook": "build"}, "ig_reels_avg_watch_time": 8000},
                {"t": "2026-12-21T02:00:00+0000", "variant": {"hook": "whoosh"}, "ig_reels_avg_watch_time": 6000},
                {"t": "2026-12-25T05:00:00+0000", "variant": {"hook": "build"}},     # too new
                {"t": "2026-12-21T03:00:00+0000", "variant": {"design": "A"}}]        # older post, no hook
        g = hook_test.groups(rows, now)
        self.assertEqual((len(g["build"]), len(g["other"])), (1, 1))
        self.assertIn("8.0 s", hook_test.line("build", g["build"]))


if __name__ == "__main__":
    unittest.main()
