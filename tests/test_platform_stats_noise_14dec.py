"""owner 14 Dec: Facebook reel views refused for 'read_insights permission missing' were tried reel by reel (2 calls each) on every run,
and the pick rounds (no Facebook / YouTube secrets there) printed 'secrets missing' every time - now one line a day, and the reel reads
stop at the first permission refusal."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import platform_stats      # noqa: E402


class Noise(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        mock.patch.object(platform_stats, "OUT", self.tmp.name).start()
        self.addCleanup(mock.patch.stopall)

    def test_missing_secrets_said_once_a_day(self):
        import facebook
        out = []
        with mock.patch.object(facebook, "creds", return_value=None), mock.patch("builtins.print", lambda *a, **k: out.append(a)):
            platform_stats.facebook_reels("trichy")
            platform_stats.facebook_reels("trichy")
        self.assertEqual(len(out), 1)

    def test_read_insights_refusal_stops_the_reads(self):
        import facebook
        folder = Path(self.tmp.name) / "fb_posted"
        folder.mkdir()
        import datetime
        import json
        now = datetime.datetime.now(datetime.timezone.utc)
        for i in range(5):
            (folder / f"trichy-RN-{i}-reel.json").write_text(json.dumps({"status": "posted", "kind": "reel", "id": str(i), "posted_at": now.isoformat()}))
        calls, out = [], []

        def call(*a, **k):
            calls.append(a)
            raise RuntimeError("Facebook video_insights: 403 200/ (#200) read_insights permission missing")
        with mock.patch.object(facebook, "creds", return_value=("p", "t")), mock.patch.object(platform_stats, "HERE", self.tmp.name), \
                mock.patch("builtins.print", lambda *a, **k: out.append(a)):
            platform_stats.facebook_reels("trichy", now=now, call=call)
        self.assertEqual(len(calls), 2)      # the first reel (all metrics, then plays alone) - not 2 calls for every reel
        self.assertEqual(sum("read_insights" in " ".join(map(str, a)) for a in out), 1)


if __name__ == "__main__":
    unittest.main()
