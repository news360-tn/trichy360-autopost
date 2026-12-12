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


class DailySummary12Dec(unittest.TestCase):
    """owner 12 Dec: the daily posted-news e-mail (one a day) stays - and the watchdog sends it when GitHub is late (11 Dec's came at 3:25 PM)"""

    def test_watchdog_daily_due(self):
        import watchdog as w
        t = lambda h, m: w.d.datetime(2026, 12, 13, h, m, tzinfo=w.IST)
        old = [("completed", t(0, 0) - w.d.timedelta(hours=5))]
        self.assertTrue(w.daily_report_due(t(0, 45), old, "2026-12-11"))       # yesterday (12 Dec) not sent yet
        self.assertFalse(w.daily_report_due(t(0, 45), old, "2026-12-12"))      # already sent
        self.assertFalse(w.daily_report_due(t(0, 20), old, "2026-12-11"))      # GitHub's own 00:10 run gets its chance first
        self.assertFalse(w.daily_report_due(t(12, 30), old, "2026-12-11"))     # not in the afternoon
        self.assertFalse(w.daily_report_due(t(0, 45), [("in_progress", t(0, 30))], "2026-12-11"))
        self.assertFalse(w.daily_report_due(t(0, 45), None, ""))               # repo without posted_report.yml

    def test_report_sends_a_day_once(self):
        p = ROOT / "poster" / "posted_report.py"
        if not p.exists():
            return
        import tempfile
        import posted_report as pr
        with tempfile.TemporaryDirectory() as tmp:
            st = Path(tmp) / "report_state.json"
            now = pr.datetime(2026, 12, 12, 9, 55, tzinfo=pr.timezone.utc)      # 3:25 PM IST: GitHub's late run of 11 Dec's summary
            st.write_text(json.dumps({"last": "2026-12-12T12:58:00+00:00", "daily": "2026-12-11"}), encoding="utf-8")
            sent = []
            with mock.patch.object(pr, "STATE", st), mock.patch.object(pr, "datetime", mock.Mock(now=lambda tz=None: now)), \
                 mock.patch.object(pr, "collect", side_effect=AssertionError("must not collect again")):
                import promo
                with mock.patch.object(promo, "hub_post", side_effect=lambda *a: sent.append(a)):
                    pr.main(daily=True)
            self.assertEqual(sent, [])
            self.assertEqual(pr.daily_day(now), "2026-12-11")
