"""owner 22 Dec: daily news volume restored per page (trichy360: 17 normal news a day) - workflow caps and poster/config.json agree."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
POST_YML = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")


class Volume22Dec(unittest.TestCase):
    def test_daily_cap(self):
        self.assertIn('DAILY_CAP: "17"', POST_YML)
        self.assertEqual(1, len(re.findall(r'^\s*DAILY_CAP: "17"', POST_YML, re.M)))
        self.assertEqual(17, CFG["topic_mix"]["day_total"])

    def test_pick_round_top(self):
        pick = (ROOT / ".github" / "workflows" / "pick.yml").read_text(encoding="utf-8")
        self.assertIn('PICK_ROUND_TOP: "0=2,4=4,8=3,12=3,16=3,20=2"', pick)
        self.assertIn('PICK_EXTRA_MAX: "0"', pick)

    def test_block_caps(self):
        caps = [b["max"] for b in CFG["time_shape"]["block_caps"]]
        self.assertEqual([2, 4, 2, 2, 2, 3, 2], caps)
        self.assertEqual(17, sum(caps))

    def test_night_hold_stays_off(self):
        self.assertEqual([], CFG["power_cut"]["night_hold"])


class FacebookYoutubeMax22Dec(unittest.TestCase):
    """owner 22 Dec: the volume numbers are for Instagram; Facebook and YouTube post at most 10 a day per page (power cuts first)"""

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
        self.assertEqual(10, CFG["fb_daily_max"])
        self.assertEqual(4, CFG["fb_cut_reserve"])
        self.assertEqual(10, CFG["yt_daily_max"])
        self.assertEqual(10, self.fb.daily_max())
        self.assertEqual(10, self.yt.settings(CFG)["yt_daily_max"])
        self.assertLessEqual(CFG["youtube_upload"]["per_day"], 6)      # normal news leave the rest for power cuts / the daily videos

    def gate(self, posted, power_cut):
        with self.mock.patch.object(self.fb, "news_posted_today", return_value=posted):
            return self.fb.daily_max_gate("x", {"power_cut": power_cut, "urgent": power_cut})

    def test_facebook_normal_news_stop_after_six(self):
        self.assertEqual("", self.gate(5, False))
        self.assertIn("limit", self.gate(6, False))
        self.assertIn("power cuts", self.gate(9, False))

    def test_facebook_power_cut_uses_the_reserved_slots_but_never_the_11th(self):
        for n in (0, 6, 9):
            self.assertEqual("", self.gate(n, True), n)
        self.assertIn("limit", self.gate(10, True))
        self.assertIn("limit", self.gate(14, True))

    def test_facebook_gate_applies_it(self):
        with self.mock.patch.object(self.fb, "news_posted_today", return_value=10), self.mock.patch.object(self.fb, "paused", return_value=""), \
                self.mock.patch.object(self.fb, "limited", return_value={}):
            self.assertIn("limit", self.fb.gate("x", {"power_cut": True, "urgent": True}))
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
            self.assertEqual("", self.yt.due("x", dict(s, channel_cap_24h=0), now, daily=True, gap=0))      # a power cut still fits the 10th


if __name__ == "__main__":
    unittest.main()
