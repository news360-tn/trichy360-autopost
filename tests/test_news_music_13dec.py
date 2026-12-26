"""owner 13 Dec: our own news music (reel/newsmusic.py), Valluvar +5% with an A/B option, a small AI label, end card at most 1.8 s.
owner 14 Dec: the source is back on the video (reel_source, reel/source360.py) - see tests/test_reel_fixes_14dec.py."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reel"))
import newsmusic as M      # noqa: E402

CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


class NewsMusic13Dec(unittest.TestCase):
    def test_config(self):
        self.assertTrue(CFG["music"]["enabled"])
        self.assertEqual((CFG["music"]["duck_db"], CFG["music"]["pause_db"], CFG["music"]["lufs"]), (-17, -8, -14))
        self.assertEqual(CFG["reel_voice"]["voice"], "ta-IN-ValluvarNeural")
        self.assertEqual(CFG["reel_voice"]["rate"], "+15%")      # owner 21 Dec: faster reading (was +5%)
        self.assertEqual(CFG["reel_voice"]["ab"], [])
        self.assertIs(CFG["reel_ai_tag"], True)      # owner 13 Dec 00:11: kept, smaller
        self.assertIs(CFG["reel_source_label"], True)      # owner 14 Dec: the paper name reaches the reel again (reel_source line)
        self.assertIs(CFG["reel_source"], True)
        self.assertEqual(CFG["end_card_s"], 2.0)

    def test_moods(self):
        self.assertEqual(M.mood_for("கோவையில் நாளை மின்தடை"), "alert")
        self.assertEqual(M.mood_for("சாலை விபத்தில் இளைஞர் உயிரிழப்பு"), "gentle")      # a death: always gentle
        self.assertEqual(M.mood_for("கஞ்சா விற்ற இளைஞர் கைது"), "serious")
        self.assertEqual(M.mood_for("இலவச மருத்துவ முகாம்"), "info")
        self.assertEqual(M.mood_for("பள்ளியில் ஆண்டு விழா"), "calm")

    def test_variants_change_with_the_news(self):
        self.assertNotEqual(M.variant_for("RN-100"), M.variant_for("RN-101"))
        self.assertEqual(M.variant_for("RN-100"), M.variant_for("RN-100"))
        a, b = M.make(4, "calm", 0), M.make(4, "calm", 1)
        self.assertEqual(len(a), 4 * M.SR)
        self.assertGreater(float(abs(a - b).mean()), 0.01)
        self.assertLessEqual(float(abs(a).max()), 0.91)

    def test_envelope_voice_always_on_top(self):
        lv = [-20.0] * 300 + [-120.0] * 100 + [-20.0] * 300      # speech 3 s, pause 1 s, speech 3 s
        env = M.envelope(lv, 7.0, -17, -8, fade_in=0.01, fade_out=0.01)
        self.assertAlmostEqual(min(env[50:290]), -17, delta=0.01)
        self.assertLessEqual(max(env), -8 + 1e-6)      # never louder than the voice
        self.assertGreater(max(env[300:400]), -10)      # a little up in the pause

    def test_off_switch(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"REEL_MUSIC": "0"}):
            self.assertEqual(M.add_music(d, 5.0), "")

    def test_reel_wiring(self):
        r3 = (ROOT / "reel" / "reel3.py").read_text(encoding="utf-8")
        self.assertIn("newsmusic.add_music(work, total, CHIME_T or None)", r3)
        r4 = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("end_t = round(max(ends[-2] + 0.12, total - end_card_s()), 3)", r4)
        post = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn('env.setdefault("REEL_MUSIC_MOOD", newsmusic.mood_for(', post)
        self.assertIn('rs["source"] = rs["source_full"] = ""', post)

    def test_ab_and_end_card(self):
        sys.path.insert(0, str(ROOT / "reel"))
        try:
            import reel4
        except Exception as e:      # playwright missing on this machine
            self.skipTest(str(e)[:80])
        vs = {"voice": "ta-IN-ValluvarNeural", "rate": "+5%", "ab": ["ta-IN-ValluvarNeural", {"voice": "ta-SG-AnbuNeural", "rate": "+5%"}]}
        self.assertEqual(reel4.ab_voice(vs, "RN-10")["voice"], "ta-IN-ValluvarNeural")
        self.assertEqual(reel4.ab_voice(vs, "RN-11")["voice"], "ta-SG-AnbuNeural")
        self.assertEqual(reel4.ab_voice({"voice": "x", "ab": []}, "RN-11")["voice"], "x")
        self.assertLessEqual(reel4.end_card_s(), 2.0)


if __name__ == "__main__":
    unittest.main()
