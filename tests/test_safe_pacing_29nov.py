"""owner 29 Nov ("safe is first, posting also must"): Meta limited six Facebook pages (error 368) and YouTube refused uploads on five
channels. Facebook on those pages: few news a day, an hour apart, urgent news spaced too, the owner's own news first. YouTube on the
capped channels: never more than the channel's allowance in a rolling 24 hours, and no wasted tries after a refusal."""
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
import facebook      # noqa: E402
import ytupload      # noqa: E402

NOW = datetime.now(timezone.utc).replace(hour=6, minute=0, second=0, microsecond=0)      # 11:30 IST today


class FacebookSlow(unittest.TestCase):
    def gate(self, rank, minutes_ago, urgent_gap):
        last = facebook._now() - timedelta(minutes=minutes_ago)
        with mock.patch.object(facebook, "paused", return_value=""), mock.patch.object(facebook, "day_full", return_value=False), \
                mock.patch.object(facebook, "_last_posted", return_value=last), mock.patch.object(facebook, "GAP_MIN", 60), \
                mock.patch.object(facebook, "URGENT_GAP_MIN", urgent_gap), mock.patch.object(facebook, "TOP_ONLY", False):
            return facebook.gate("x", rank)

    def test_normal_news_keeps_the_hour(self):
        self.assertIn("less than 60", self.gate({"urgent": False}, 20, 30))
        self.assertEqual(self.gate({"urgent": False}, 61, 30), "")

    def test_urgent_news_is_spaced_too(self):
        why = self.gate({"urgent": True}, 20, 30)
        self.assertIn("less than 30", why)
        self.assertTrue(facebook.wait_reason(why))      # it WAITS for its turn - it is not dropped
        self.assertEqual(self.gate({"urgent": True}, 31, 30), "")

    def test_without_the_setting_urgent_passes_as_before(self):
        self.assertEqual(self.gate({"urgent": True}, 1, 0), "")

    def test_the_owners_news_goes_first(self):
        owner = {"owner": True, "urgent": False, "best": False, "weight": 0}
        self.assertGreater(facebook.priority(owner), facebook.priority({"urgent": True, "best": True, "weight": 1.5}))
        self.assertGreater(facebook.priority({"urgent": True}), facebook.priority({"best": True, "weight": 1.5}))      # the old order below it

    def test_backend_news_is_ranked_as_the_owners(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn('rank["owner"] = True', src)

    def test_this_pages_settings_hold_together(self):
        wf = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")
        gap, top = (int(re.search(k + r': "(\d+)"', wf).group(1)) for k in ("FB_GAP_MIN", "FB_TOP_PER_DAY"))
        if top < 20:      # a page on the safe pace
            self.assertGreaterEqual(gap, 30)
            self.assertGreaterEqual(int(re.search(r'FB_URGENT_GAP_MIN: "(\d+)"', wf).group(1)), 20)
            self.assertLessEqual(top * gap, 16 * 60)      # the day's news fit between 06:00 and 22:00
        self.assertEqual(facebook.PAUSE_HOURS, 24)


def ups(*hours_ago, **kw):
    return [dict({"ig": f"m{i}", "youtube": f"v{i}", "day": (NOW - timedelta(hours=h)).astimezone(ytupload.IST).strftime("%Y-%m-%d"),
                  "at": (NOW - timedelta(hours=h)).isoformat(timespec="seconds")}, **kw) for i, h in enumerate(hours_ago)]


class YouTubeRollingDay(unittest.TestCase):
    S = {"per_day": 30, "gap_min": 60, "hours": [0, 24], "channel_cap_24h": 10}

    def due(self, uploads, s=None, **kw):
        with mock.patch.object(ytupload, "_state", return_value={"uploads": uploads}):
            return ytupload.due("x", s or self.S, NOW, **kw)

    def test_ten_in_the_last_24_hours_wait(self):
        ten = ups(23, 22.9, 22.8, 22.7, 22.6, 22.5, 22.4, 22.3, 22.2, 22.1)
        why = self.due(ten)
        self.assertIn("last 24 hours", why)
        free = (NOW + timedelta(hours=1)).astimezone(ytupload.IST).strftime("%H:%M")      # the oldest one is a day old in 1 hour
        self.assertIn(free, why)
        self.assertIn("last 24 hours", self.due(ten, daily=True))      # the rasipalan / gold rate count for YouTube too
        self.assertEqual(self.due(ten[1:]), "")      # nine: the tenth may go

    def test_older_uploads_and_refused_tries_do_not_count(self):
        old = ups(30, 29, 28, 27, 26, 25.5, 25, 24.8, 24.5, 24.1)
        marks = [{"ig": "", "youtube": "", "day": "x", "at": (NOW - timedelta(hours=3)).isoformat(timespec="seconds"), "title": "limit"}] * 5
        self.assertEqual(self.due(old + marks + ups(2)), "")

    def test_off_without_the_setting(self):
        ten = ups(23, 22.9, 22.8, 22.7, 22.6, 22.5, 22.4, 22.3, 22.2, 22.1)
        self.assertEqual(self.due(ten, dict(self.S, channel_cap_24h=0)), "")

    def test_after_a_refusal_wait_for_the_rolling_day(self):
        st = {"uploads": ups(20, 19, 18)}
        self.assertEqual(ytupload.limit_until(st, NOW), NOW - timedelta(hours=20) + timedelta(hours=24, minutes=10))
        self.assertEqual(ytupload.limit_until({"uploads": ups(23.9)}, NOW), NOW + timedelta(hours=1))      # never sooner than 1 hour
        self.assertEqual(ytupload.limit_until({"uploads": []}, NOW), NOW + timedelta(hours=ytupload.LIMIT_WAIT_H))
        self.assertEqual(ytupload.limit_until(st, NOW, 3), NOW + timedelta(hours=3))      # the wait YouTube states wins
        self.assertGreaterEqual(ytupload.LIMIT_WAIT_H, 4)

    def test_this_channels_settings_hold_together(self):
        y = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8")).get("youtube_upload") or {}
        if y.get("channel_cap_24h"):
            self.assertLessEqual(y["per_day"], y["channel_cap_24h"])
            self.assertGreaterEqual(y["gap_min"], 30)
            self.assertLessEqual(y["channel_cap_24h"] * y["gap_min"], (y["hours"][1] - y["hours"][0]) * 60)      # they fit in the upload hours


class R:
    def __init__(self, code, text=""):
        self.status_code, self.text = code, text

    def json(self):
        return {}


class ChannelCheckNamesTheReason(unittest.TestCase):
    def check(self, resp):
        with mock.patch.object(ytupload, "STATE", Path(tempfile.mkdtemp())), mock.patch.object(ytupload.requests, "get", return_value=resp):
            return ytupload.channel_ok("salem", "t", {"verify_channel": True}, NOW)

    def test_used_up_allowance_is_not_called_a_permission_problem(self):
        why = self.check(R(403, '{"error": {"code": 403, "errors": [{"domain": "youtube.quota", "reason": "quotaExceeded"}]}}'))
        self.assertIn("allowance", why)
        self.assertNotIn("permission", why)

    def test_a_missing_permission_keeps_youtubes_reason(self):
        why = self.check(R(403, '{"error": {"errors": [{"reason": "insufficientPermissions"}]}}'))
        self.assertIn("permission", why)
        self.assertIn("insufficientPermissions", why)


if __name__ == "__main__":
    unittest.main()
