"""Owner 19 Dec night: TV-news sounds and music go on ALL news reels - the headline's way in has its sound (power cut: a zap),
soft taps as captions come, a ding on facts, a ticking clock under power cut / crime news, and a real CC0 music bed for the
news's mood; the news number picks among several tracks (variety)."""
import os, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
import numpy as np
import newsfx, newsmusic
import subprocess


def can_decode():
    try:
        return subprocess.run([newsmusic.FF(), "-version"], capture_output=True).returncode == 0
    except Exception:
        return False


DECODE = can_decode()


class NewsSound(unittest.TestCase):
    def test_library_is_there(self):
        m = ROOT / "reel" / "music"
        for k in ("hit", "whoosh", "zap", "tap", "ding", "tick", "news"):
            self.assertTrue(list((m / "sfx").glob(k + "*")), k)
        for mood in ("alert", "serious", "gentle", "info", "calm"):
            self.assertTrue(list((m / mood).glob("*.mp3")), mood)
        self.assertIn("Creative Commons 0", (m / "CREDITS.txt").read_text(encoding="utf-8"))

    @unittest.skipUnless(DECODE, "no ffmpeg here (the posting jobs and the GitHub test job have it)")
    def test_news_number_picks_the_track(self):
        keep = newsmusic.recent_tracks
        newsmusic.recent_tracks = lambda *a, **k: []      # the live music log must not change this test
        try:
            a = newsmusic.user_bed(3, "calm", 0, "RN-1")
            b = newsmusic.user_bed(3, "calm", 0, "RN-2")
        finally:
            newsmusic.recent_tracks = keep
        self.assertIsNotNone(a); self.assertIsNotNone(b)
        self.assertEqual(len(a), 3 * newsmusic.SR)
        self.assertFalse(np.allclose(a[:20000], b[:20000]))

    @unittest.skipUnless(DECODE, "no ffmpeg here (the posting jobs and the GitHub test job have it)")
    def test_sound_effects_vary_by_news(self):
        old = os.environ.get("REEL_MUSIC_ID")
        try:
            os.environ["REEL_MUSIC_ID"] = "RN-1"; x = newsfx.user_sound("whoosh")
            os.environ["REEL_MUSIC_ID"] = "RN-2"; y = newsfx.user_sound("whoosh")
        finally:
            os.environ.pop("REEL_MUSIC_ID", None)
            if old is not None:
                os.environ["REEL_MUSIC_ID"] = old
        self.assertIsNotNone(x); self.assertIsNotNone(y)

    def test_condolence_is_gentle(self):
        self.assertEqual(newsmusic.mood_for("முன்னாள் எம்எல்ஏ காலமானார்"), "gentle")

    def test_ffmpeg_found(self):      # owner 20 Dec: the GitHub test job has no ffmpeg on PATH - imageio-ffmpeg's copy is used
        self.assertIn("def FF():", (ROOT / "reel" / "newsmusic.py").read_text(encoding="utf-8"))
        self.assertIn("def FF():", (ROOT / "reel" / "newsfx.py").read_text(encoding="utf-8"))
        self.assertNotIn('subprocess.run(["ffmpeg",', (ROOT / "reel" / "newsfx.py").read_text(encoding="utf-8"))
        self.assertIn("imageio-ffmpeg", (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8"))

    def test_every_reel_gets_the_sounds(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("newsfx.add(work_, total_, fx_, mood_, cut_, taps=taps_, dings=dings_)", src)
        self.assertIn("V3.add_music = _am", src)
        self.assertIn("bed = user_bed(total, mood, var,", (ROOT / "reel" / "newsmusic.py").read_text(encoding="utf-8"))

    def test_never_twice_in_a_row(self):      # owner 20 Dec: do not use the same music for all news
        fs = [Path(f"alert_{i}.mp3") for i in range(4)]
        self.assertEqual(newsmusic.pick_track(fs, 1, []).name, "alert_1.mp3")
        self.assertEqual(newsmusic.pick_track(fs, 1, ["alert_1.mp3"]).name, "alert_2.mp3")
        got, recent = [], []
        for n in (5, 9, 13, 17, 21, 25, 29, 33):      # numbers that all land on the same track by number alone
            f = newsmusic.pick_track(fs, n, recent).name
            got.append(f); recent.insert(0, f)
        for a, b in zip(got, got[1:]):
            self.assertNotEqual(a, b)
        self.assertEqual(set(got[:4]), {f.name for f in fs})
        src = (ROOT / "reel" / "newsmusic.py").read_text(encoding="utf-8")
        self.assertIn("f = pick_track(fs,", src)
        self.assertIn('"posted" / "music"', src)      # one file per reel: parallel posting jobs never edit the same file
        self.assertNotIn("music_recent.log", src)

    @unittest.skipUnless(DECODE, "no ffmpeg here (the posting jobs and the GitHub test job have it)")
    def test_power_cut_keeps_same(self):      # owner 20 Dec: "Power cut keep same"
        a = newsmusic.user_bed(2, "alert", 0, "RN-1")
        b = newsmusic.user_bed(2, "alert", 0, "RN-2")
        self.assertTrue(np.allclose(a, b))
        self.assertEqual(newsmusic.LAST_TRACK, "alert.mp3")
        old = dict(os.environ)
        try:
            os.environ["REEL_MUSIC_MOOD"] = "alert"
            os.environ["REEL_MUSIC_ID"] = "RN-1"; x = newsfx.user_sound("whoosh")
            os.environ["REEL_MUSIC_ID"] = "RN-2"; y = newsfx.user_sound("whoosh")
        finally:
            os.environ.clear(); os.environ.update(old)
        self.assertTrue(np.allclose(x, y))

    def test_enough_tracks_to_take_turns(self):      # owner 20 Dec: do not use the same music for all news
        m = ROOT / "reel" / "music"
        for mood in ("serious", "gentle", "calm"):
            self.assertGreaterEqual(len(list((m / mood).glob("*.mp3"))), 4, mood)
        self.assertGreaterEqual(len(list((m / "info").glob("*.mp3"))) + len(list((m / "calm").glob("*.mp3"))), 6)
        self.assertEqual(newsmusic.SHARE_MOODS.get("info"), ("calm",))

    def test_power_cut_headline_same(self):      # owner 20 Dec: "Power cut keep same"
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn('if is_cut_news(spec) and "whoosh" in HOOK_FX:', src)

    def test_music_log_files(self):
        import tempfile
        keep = newsmusic.MUSIC_DIR
        with tempfile.TemporaryDirectory() as d:
            newsmusic.MUSIC_DIR = Path(d)
            try:
                for n in ("20261220-010000-RN-1--calm_1.mp3.txt", "20261220-020000-RN-2--info.mp3.txt"):
                    (Path(d) / n).write_text("")
                self.assertEqual(newsmusic.recent_tracks()[:2], ["info.mp3", "calm_1.mp3"])
            finally:
                newsmusic.MUSIC_DIR = keep


if __name__ == "__main__":
    unittest.main()
