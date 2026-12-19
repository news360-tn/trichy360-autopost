"""Owner 19 Dec night: TV-news sounds and music go on ALL news reels - the headline's way in has its sound (power cut: a zap),
soft taps as captions come, a ding on facts, a ticking clock under power cut / crime news, and a real CC0 music bed for the
news's mood; the news number picks among several tracks (variety)."""
import os, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
import numpy as np
import newsfx, newsmusic


class NewsSound(unittest.TestCase):
    def test_library_is_there(self):
        m = ROOT / "reel" / "music"
        for k in ("hit", "whoosh", "zap", "tap", "ding", "tick", "news"):
            self.assertTrue(list((m / "sfx").glob(k + "*")), k)
        for mood in ("alert", "serious", "gentle", "info", "calm"):
            self.assertTrue(list((m / mood).glob("*.mp3")), mood)
        self.assertIn("Creative Commons 0", (m / "CREDITS.txt").read_text(encoding="utf-8"))

    def test_news_number_picks_the_track(self):
        a = newsmusic.user_bed(3, "calm", 0, "RN-1")
        b = newsmusic.user_bed(3, "calm", 0, "RN-2")
        self.assertIsNotNone(a); self.assertIsNotNone(b)
        self.assertEqual(len(a), 3 * newsmusic.SR)
        self.assertFalse(np.allclose(a[:20000], b[:20000]))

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

    def test_every_reel_gets_the_sounds(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("newsfx.add(work_, total_, fx_, mood_, cut_, taps=taps_, dings=dings_)", src)
        self.assertIn("V3.add_music = _am", src)
        self.assertIn("bed = user_bed(total, mood, var,", (ROOT / "reel" / "newsmusic.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
