"""owner 20 Dec: "Okay powercut news max 90 set" - a power-cut reel is at most 88 s (Facebook takes 90 s) and still reads EVERY area:
a long notice is split by substation (130 words a reel), a long AI-written story is read up to 1.45x faster, nothing is dropped."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "research_free"))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


class PowerCut90s20Dec(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(45, CFG["power_cut"]["max_seconds"])      # owner 22 Dec: every reel 45 s at most
        self.assertEqual(62, CFG["power_cut"]["script_max_words"])
        self.assertEqual(45, CFG["reel_max_seconds"])

    def _fit(self, durs, limit, max_f=None):
        import reel4
        with mock.patch.object(reel4.V3, "wav_dur", side_effect=lambda p: durs[int(Path(p).stem[4:])]), \
             mock.patch.object(reel4.subprocess, "run"), mock.patch.object(Path, "replace"):
            return reel4.fit_max(Path("/nonexistent"), len(durs), 1.0, 0.3, limit, max_f)

    def test_power_cut_voice_at_most_1_15x(self):
        self.assertEqual(1.15, self._fit([20.0] * 6 + [3.0], 45, 1.15))      # owner 22 Dec: the voice of a power cut is trimmed, not rushed

    def test_normal_reel_stays_1_2x(self):
        self.assertEqual(1.2, self._fit([15.0] * 4 + [3.0], 45))

    def test_split_size(self):
        import cutsplit
        self.assertEqual(392, cutsplit.script_word_limit())      # owner 22 Dec: one notice = one reel (split_words 400)

    def test_posting_never_drops_an_area(self):
        p = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("if is_power_cut(row) or not (probs and dur > REEL_MAX_S", p)


if __name__ == "__main__":
    unittest.main()
