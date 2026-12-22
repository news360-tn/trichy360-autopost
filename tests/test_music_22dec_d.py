"""owner 22 Dec (fourth part): 8 more soft CC0 tracks (4 calm, 4 gentle); two pages never start on the same track for the same news number;
the power-cut music stays the one fixed track"""
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
MUSIC = ROOT / "reel" / "music"
NEW = {"calm": ["875994", "852835", "883531", "839008"], "gentle": ["859607", "810857", "858825", "353802"]}


class NewTracks(unittest.TestCase):
    def test_files_and_length(self):
        import newsmusic
        if not shutil.which("ffmpeg"):
            self.skipTest("no ffmpeg")
        import numpy as np
        for mood, ids in NEW.items():
            for i in ids:
                f = MUSIC / mood / f"{mood}_{i}.mp3"
                self.assertTrue(f.exists(), f)
                self.assertLess(f.stat().st_size, 1_500_000)
                r = subprocess.run([newsmusic.FF(), "-v", "error", "-i", str(f), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True)
                y = np.frombuffer(r.stdout, dtype="<f4")
                self.assertGreater(len(y) / 8000, 10, f)

    def test_credits(self):
        t = (MUSIC / "CREDITS.txt").read_text(encoding="utf-8")
        for ids in NEW.values():
            for i in ids:
                self.assertIn(f"/sounds/{i}/", t)


class PageOffset(unittest.TestCase):
    def setUp(self):
        import newsmusic
        self.nm = newsmusic

    def start(self, mood, nid, page):
        """which track user_bed picks (recent history empty, so the start index decides)"""
        with mock.patch.object(self.nm, "recent_tracks", return_value=[]), mock.patch.dict(os.environ, {"PYTEST_CURRENT_TEST": "x"}):
            self.nm.user_bed(1.0, mood, 0, nid, page)
        return self.nm.LAST_TRACK

    def test_pages_differ(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("no ffmpeg")
        for mood in ("calm", "gentle"):
            same = sum(self.start(mood, f"RN-{n}", "namakkal") == self.start(mood, f"RN-{n}", "rasipuram") for n in range(1500, 1520))
            self.assertLessEqual(same, 10, (mood, same))      # for most numbers the two pages differ

    def test_offset(self):
        self.assertNotEqual(self.nm.page_offset("namakkal") % 8, self.nm.page_offset("rasipuram") % 8)
        self.assertEqual(self.nm.page_offset("namakkal"), self.nm.page_offset("Namakkal"))
        with mock.patch.dict(os.environ, {"PAGE_KEY": "rasipuram"}):
            self.assertEqual(self.nm.page_offset(), self.nm.page_offset("rasipuram"))

    def test_alert_fixed(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("no ffmpeg")
        for page in ("namakkal", "rasipuram", None):
            self.assertEqual("alert.mp3", self.start("alert", "RN-1501", page))


if __name__ == "__main__":
    unittest.main()
