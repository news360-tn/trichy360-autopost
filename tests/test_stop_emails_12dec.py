"""owner 12 Dec: e-mails no longer wanted - [NEWS360 POSTED] per news, [YouTube] reels to upload, [News 360 REPORT] 4 a day,
[... IMAGES NEEDED] reminders, News Creation Top 5 mail. Problem e-mails (power-cut alert, timer, comments) stay."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))


def wf(name):
    p = ROOT / ".github" / "workflows" / name
    return p.read_text(encoding="utf-8") if p.exists() else None


class StopEmails12Dec(unittest.TestCase):
    def test_no_posted_email(self):
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["posted_email"], "off")
        import post
        with mock.patch.dict(post.CONFIG, {"posted_email": "off"}):
            self.assertTrue(post.posted_quiet())
            self.assertFalse(post.combined_mode())

    def test_youtube_email_not_scheduled(self):
        t = wf("youtube.yml")
        if t is not None:
            self.assertNotIn("cron:", t)
            self.assertIn("workflow_dispatch", t)      # can still be sent by hand

    def test_watchdog_never_starts_youtube_or_report(self):
        src = (ROOT / "poster" / "watchdog.py").read_text(encoding="utf-8")
        self.assertNotIn('runs("youtube.yml"), runs("cloudclean.yml")', src)
        self.assertIn('None, runs("cloudclean.yml"), all_paused(now), None', src)

    def test_report_and_top5_mail(self):
        rep = wf("posted_report.yml")
        if rep is not None:
            self.assertIn("40 18 * * *", rep)      # the daily summary stays
            self.assertNotIn("30 3 * * *", rep)
        top = wf("top5_mail.yml")
        if top is not None:
            self.assertNotIn("cron:", top)

    def test_images_not_offered_again(self):
        src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
        self.assertNotIn("REOFFER[:] = pending_ids()", src)
        self.assertIn("    pending_ids()      # owner 12 Dec", src)      # still counts today's stories (daily maximum)


if __name__ == "__main__":
    unittest.main()
