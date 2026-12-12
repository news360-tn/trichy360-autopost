"""owner 12 Dec: the Top 5 reel / Top 5 mail are removed - no workflow, no code, nothing starts or imports them."""
import datetime as d
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import watchdog as W      # noqa: E402


class NoTop5(unittest.TestCase):
    def test_files_gone(self):
        for rel in (".github/workflows/top5.yml", ".github/workflows/top5_mail.yml", "poster/top5.py", "poster/top5_mail.py",
                    "poster/top5_state", "poster/top5_mail_state.json"):
            self.assertFalse((ROOT / rel).exists(), rel)

    def test_nothing_imports_or_starts_it(self):
        for f in list((ROOT / "poster").glob("*.py")) + list((ROOT / "research_free").glob("*.py")) + list((ROOT / ".github" / "workflows").glob("*.yml")):
            src = f.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"import top5|from top5|top5\.yml|top5_mail\.py|top5\.py", src), f.name)

    def test_watchdog_never_starts_it(self):
        ist = d.timezone(d.timedelta(hours=5, minutes=30))
        now = d.datetime(2026, 12, 13, 21, 20, tzinfo=ist)
        self.assertNotIn("top5.yml", W.decide(now, True, True, [], [], "", None, True, top5=False, top5_runs=[]))


if __name__ == "__main__":
    unittest.main()
