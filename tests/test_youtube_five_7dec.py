"""owner 7 Dec: YouTube - 7 a day: the day's 5 important news reels (power cut first, power cut always) + rasipalan + gold rate."""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

POSTER = Path(__file__).resolve().parent.parent / "poster"
sys.path.insert(0, str(POSTER))
import ytupload as Y  # noqa: E402

S = {"enabled": True, "per_day": 5, "gap_min": 120, "hours": [6, 22], "privacy": "public",
     "daily_videos": True, "power_cut_always": True}
POWER = {"id": "p", "caption": "நாமக்கல்லில் நாளை மின்தடை", "timestamp": "2026-12-07T05:00:00+0000"}
JOB = {"id": "j", "caption": "வேலைவாய்ப்பு முகாம்", "timestamp": "2026-12-07T06:00:00+0000"}
OTHER = {"id": "o", "caption": "சாலை பணி தொடக்கம்", "timestamp": "2026-12-07T07:00:00+0000"}
GOLD = {"id": "g", "caption": "இன்றைய தங்கம் விலை", "timestamp": "2026-12-07T04:00:00+0000"}


class YouTubeFiveAndPowerCut7Dec(unittest.TestCase):
    def test_power_cut_first(self):
        self.assertEqual(Y.choose([OTHER, JOB, POWER], [], [], S)[0]["id"], "p")

    def test_rasipalan_and_gold_go_daily(self):
        self.assertEqual(Y.choose([OTHER], [], [GOLD], S)[0]["id"], "g")      # the daily video first, outside the 5 news
        self.assertEqual(Y.choose([OTHER], [], [GOLD], dict(S, daily_videos=False))[0]["id"], "o")

    def test_after_the_five_only_power_cut_goes(self):
        self.assertEqual(Y.choose([OTHER, POWER], [], [], S, power_only=True)[0]["id"], "p")
        self.assertEqual(Y.choose([OTHER, JOB], [], [], S, power_only=True), [])
        self.assertEqual(Y.choose([OTHER, POWER], [], [GOLD], S, daily_only=True)[0]["id"], "g")      # after the 5: gold / rasipalan, then power cut
        self.assertEqual(Y.choose([OTHER, POWER], [], [], S, daily_only=True)[0]["id"], "p")

    def test_power_cut_waits_only_15_minutes(self):
        now = datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc)      # 11:30 IST
        st = {"uploads": [{"ig": "x", "youtube": "v", "day": "2026-12-07", "at": (now - timedelta(minutes=20)).isoformat()}]}
        with mock.patch.object(Y, "_state", return_value=st):
            self.assertIn("since the last upload", Y.due("namakkal", S, now))
            self.assertEqual(Y.due("namakkal", S, now, daily=True, gap=Y.POWER_GAP_MIN), "")

    def test_day_limit_is_five(self):
        now = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
        ups = [{"ig": str(i), "youtube": "v", "day": "2026-12-07", "at": (now - timedelta(hours=10 - i)).isoformat()} for i in range(5)]
        with mock.patch.object(Y, "_state", return_value={"uploads": ups}):
            self.assertIn("the day's limit", Y.due("namakkal", S, now))
            self.assertEqual(Y.due("namakkal", S, now, daily=True, gap=Y.POWER_GAP_MIN), "")


if __name__ == "__main__":
    unittest.main()
