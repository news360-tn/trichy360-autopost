"""owner 22 Dec: daily news volume restored per page (trichy360: 24 normal news a day, owner 24 Dec) - workflow caps and poster/config.json agree."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
POST_YML = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")


class Volume22Dec(unittest.TestCase):
    def test_daily_cap(self):
        self.assertIn('DAILY_CAP: "15"', POST_YML)
        self.assertEqual(1, len(re.findall(r'^\s*DAILY_CAP: "15"', POST_YML, re.M)))
        self.assertEqual(15, CFG["topic_mix"]["day_total"])      # owner 31 Dec

    def test_pick_round_top(self):
        pick = (ROOT / ".github" / "workflows" / "pick.yml").read_text(encoding="utf-8")
        self.assertIn('PICK_ROUND_TOP: "0=3,4=6,8=5,12=4,16=4,20=2"', pick)
        self.assertIn('PICK_EXTRA_MAX: "0"', pick)

    def test_block_caps(self):
        caps = [b["max"] for b in CFG["time_shape"]["block_caps"]]
        self.assertEqual([3, 5, 4, 2, 4, 4, 2], caps)
        self.assertEqual(24, sum(caps))

    def test_night_hold_stays_off(self):
        self.assertEqual([], CFG["power_cut"]["night_hold"])


class FacebookYoutubeMax22Dec(unittest.TestCase):
    """owner 22 Dec: the volume numbers are for Instagram; Facebook and YouTube post at most 10 a day per page
    (owner 24 Dec: only a power cut still posts after them; tests/test_posting_limits_24dec.py)"""

    def setUp(self):
        import os
        import sys
        from datetime import datetime, timezone
        from unittest import mock
        sys.path.insert(0, str(ROOT / "poster"))
        import facebook
        import ytupload
        self.fb, self.yt, self.mock, self.dt, self.tz = facebook, ytupload, mock, datetime, timezone
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("FB_DAILY_MAX_OFF", None)
        os.environ.pop("YT_DAILY_MAX_OFF", None)

    def test_config(self):
        self.assertEqual(10, CFG["fb_daily_max"])      # owner 31 Dec evening: 10 with the power cuts
        self.assertEqual(3, CFG["fb_cut_reserve"])      # owner 31 Dec: the last 3 of the 10 are kept for power cuts
        self.assertEqual(10, CFG["yt_daily_max"])      # owner 31 Dec evening
        self.assertEqual(10, self.fb.daily_max())
        self.assertEqual(10, self.yt.settings(CFG)["yt_daily_max"])
        self.assertLessEqual(CFG["youtube_upload"]["per_day"], 8)      # owner 24 Dec: 8 news + the 2 daily videos

    def gate(self, posted, power_cut):
        with self.mock.patch.object(self.fb, "posted_today", return_value=posted):
            return self.fb.daily_max_gate("x", {"power_cut": power_cut, "urgent": power_cut})

    def test_facebook_normal_news_stop_before_the_places_for_power_cuts(self):
        self.assertEqual("", self.gate(6, False))
        self.assertIn("limit", self.gate(7, False))

    def test_facebook_power_cut_posts_up_to_the_ten(self):
        for n in (0, 6, 7, 9):
            self.assertEqual("", self.gate(n, True), n)
        for n in (10, 14):      # owner 31 Dec evening: never above 10
            self.assertIn("limit 10", self.gate(n, True), n)

    def test_facebook_gate_applies_it(self):
        with self.mock.patch.object(self.fb, "posted_today", return_value=9), self.mock.patch.object(self.fb, "paused", return_value=""), \
                self.mock.patch.object(self.fb, "limited", return_value={}):
            self.assertEqual("", self.fb.gate("no-such-page", {"power_cut": True, "urgent": True}))
            self.assertTrue(self.fb.wait_reason(self.fb.gate("x", {"urgent": True})))

    def test_youtube_hard_maximum(self):
        now = self.dt(2026, 12, 22, 8, 0, tzinfo=self.tz.utc)      # 13:30 IST, inside the upload hours
        day = now.astimezone(self.yt.IST).strftime("%Y-%m-%d")
        s = self.yt.settings(CFG)
        ups = lambda n: {"uploads": [{"day": day, "at": "2026-12-22T00:00:00+00:00", "daily": i % 5 == 4} for i in range(n)]}
        with self.mock.patch.object(self.yt, "_state", return_value=ups(10)), self.mock.patch.object(self.yt, "login_off", return_value=None):
            for daily in (False, True):
                self.assertIn("hard maximum", self.yt.due("x", dict(s, channel_cap_24h=0), now, daily=daily, gap=0))
        with self.mock.patch.object(self.yt, "_state", return_value=ups(9)), self.mock.patch.object(self.yt, "login_off", return_value=None):
            self.assertEqual("", self.yt.due("x", dict(s, channel_cap_24h=0), now, daily=True, gap=0))      # the 10th


if __name__ == "__main__":
    unittest.main()
