"""owner 20 Dec: the music is heard all through the reel - no track with gaps of silence (they sounded like the music stopped),
and no silent start under the headline (power cut keeps its own intro: "Power cut keep same")."""
import math, os, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
import newsmusic as M
import numpy as np

DECODE = bool(M.FF())


def halves(path):
    import subprocess
    raw = subprocess.run([M.FF(), "-v", "error", "-i", str(path), "-t", "40", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(raw, dtype="<f4").astype(float)
    n = 4000
    return [20 * math.log10(max(1e-9, float(np.sqrt(np.mean(y[i:i + n] ** 2))))) for i in range(0, len(y) - n, n)]


@unittest.skipUnless(DECODE, "no ffmpeg")
class MusicGaps20Dec(unittest.TestCase):
    def test_no_gappy_track(self):
        for d in ("calm", "gentle", "info", "serious"):
            for f in sorted((ROOT / "reel" / "music" / d).glob("*.mp3")):
                db = halves(f)[6:-1]      # after the start (a quiet start is trimmed), before the file's last half-second
                mid = sorted(db)[len(db) // 2]
                gaps = sum(1 for x in db if x < mid - 18)      # a drop-out: far below the track's own level
                self.assertLessEqual(gaps, 3, f"{f.name}: {gaps} silent half-seconds")

    def test_gappy_tracks_gone(self):
        for t in ("calm_671900.mp3", "calm_670039.mp3"):
            self.assertFalse((ROOT / "reel" / "music" / "calm" / t).exists())

    def test_quiet_start_is_trimmed(self):
        y = np.concatenate([np.zeros(3 * M.SR), 0.3 * np.sin(np.arange(2 * M.SR) * 0.05)])
        self.assertAlmostEqual(M.lead_silence(y) / M.SR, 3.0, delta=0.15)
        self.assertEqual(M.lead_silence(0.3 * np.ones(M.SR)), 0)

    def test_bed_starts_with_music(self):
        os.environ["PYTEST_CURRENT_TEST"] = os.environ.get("PYTEST_CURRENT_TEST", "x")
        bed = M.user_bed(6.0, "calm", 0, "RN-1")      # calm2 starts with 3 s of quiet
        self.assertIsNotNone(bed)
        first = bed[:int(0.5 * M.SR)]
        self.assertGreater(float(np.sqrt(np.mean(first ** 2))), float(np.max(np.abs(bed))) * 10 ** (-40 / 20))

    def test_more_info_tracks(self):      # owner 20 Dec: camp / job / scheme news had only 2 tracks of their own
        fs = list((ROOT / "reel" / "music" / "info").glob("*.mp3"))
        self.assertGreaterEqual(len(fs), 6)
        credits = (ROOT / "reel" / "music" / "CREDITS.txt").read_text(encoding="utf-8")
        for f in fs:
            if "_" in f.stem:
                self.assertIn("/" + f.stem.split("_")[1] + "/", credits)

    def test_power_cut_bed_kept(self):
        self.assertIn('if mood != "alert"', (ROOT / "reel" / "newsmusic.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
