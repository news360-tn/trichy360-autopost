"""owner 29 Nov ("history reel go live 7.15am"): one history story a day per page at 07:15 IST, no approval hold, the page's news voice;
the watchdog starts the job when GitHub skips its schedule (as it did with the Top 5 on its first evening)."""
import datetime as d
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
import watchdog  # noqa: E402

IST = d.timezone(d.timedelta(hours=5, minutes=30))
WF = (ROOT / ".github" / "workflows" / "history.yml").read_text(encoding="utf-8")
CFG = json.loads((ROOT / "history" / "config.json").read_text(encoding="utf-8"))


def at(h, m):
    return d.datetime(2026, 11, 30, h, m, tzinfo=IST).astimezone(d.timezone.utc)


def decide(now, hist=False, hist_runs=()):
    return watchdog.decide(now, True, True, [], [], "", None, pm=True, hist=hist, hist_runs=list(hist_runs) if hist_runs is not None else None)


class HistoryLive(unittest.TestCase):
    def test_settings(self):
        self.assertEqual(CFG["slot_ist"], "07:15")
        self.assertEqual((CFG["voice"], CFG["voice_name"]), ("edge", "ta-IN-ValluvarNeural"))      # the free voice the news uses
        self.assertEqual(CFG["hold_until"], "")      # no approval hold: nothing manual
        self.assertTrue(CFG["enabled_pages"])
        self.assertIn('cron: "45 1 * * *"', WF)      # 07:15 IST
        self.assertIn('LANE_POST: "1"', WF)
        self.assertIn("github.event_name == 'schedule' && '0' || inputs.dry", WF)      # the daily run posts and records it; by hand it is a dry run
        self.assertIn('default: "1"', WF)
        src = (ROOT / "history" / "history_daily.py").read_text(encoding="utf-8")
        self.assertIn('voice=cfg.get("voice_name") or None', src)

    def test_watchdog_starts_it_when_github_did_not(self):
        for h, m in ((7, 20), (8, 0), (8, 59)):
            self.assertEqual(decide(at(h, m)), ["history.yml"], (h, m))
        for h, m in ((7, 15), (7, 19), (9, 0), (14, 0), (23, 0)):
            self.assertEqual(decide(at(h, m)), [], (h, m))
        self.assertEqual(decide(at(8, 0), hist=True), [])      # every enabled page has today's story
        self.assertEqual(decide(at(8, 0), hist=None), [])      # not known / not switched on
        self.assertEqual(decide(at(8, 0), hist_runs=[("in_progress", at(7, 16))]), [])
        self.assertEqual(decide(at(8, 0), hist_runs=None), [])      # never start blind

    def test_posted_today_is_read_per_enabled_page(self):
        files = {"history/config.json": json.dumps({"enabled_pages": ["namakkal", "rasipuram"]}),
                 "history/state/posted_namakkal.json": json.dumps([{"date": "2026-11-30"}]),
                 "history/state/posted_rasipuram.json": json.dumps([{"date": "2026-11-29"}])}
        with mock.patch.object(watchdog, "raw", lambda p: files.get(p)):
            self.assertFalse(watchdog.history_posted("2026-11-30"))      # Rasipuram has not had today's story
            files["history/state/posted_rasipuram.json"] = json.dumps([{"date": "2026-11-30"}])
            self.assertTrue(watchdog.history_posted("2026-11-30"))
            files["history/config.json"] = json.dumps({"enabled_pages": []})
            self.assertIsNone(watchdog.history_posted("2026-11-30"))
        src = (ROOT / "poster" / "watchdog.py").read_text(encoding="utf-8")
        self.assertIn('start(wf, "dry=0", "pages=")', src)


if __name__ == "__main__":
    unittest.main()
