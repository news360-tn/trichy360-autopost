"""owner 9 Dec: the "நம்ம ஊர் வரலாறு" history reel is removed for good (low views, the same story posted again and again)."""
import sys, unittest
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
import watchdog


class NoHistoryReel(unittest.TestCase):
    def test_no_history_job_or_code(self):
        self.assertFalse((ROOT / ".github" / "workflows" / "history.yml").exists())
        self.assertFalse((ROOT / "history").exists())
        for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
            self.assertNotIn("history_daily", wf.read_text(encoding="utf-8"), wf.name)

    def test_watchdog_never_starts_it(self):
        self.assertNotIn("history", (ROOT / "poster" / "watchdog.py").read_text(encoding="utf-8"))
        for h in range(24):
            now = datetime(2026, 12, 10, h, 30, tzinfo=timezone.utc)
            self.assertNotIn("history.yml", watchdog.decide(now, True, True, [], [], "", None, pm=True))


if __name__ == "__main__":
    unittest.main()
