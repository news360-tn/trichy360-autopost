"""owner 13 Dec (english_in_voice): English words in the voice script are written in Tamil letters, or the script goes back to the writer"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
import validate as v      # noqa: E402


class EnglishVoice13Dec(unittest.TestCase):
    def test_known_words_become_tamil(self):
        out = v.tamil_english("முழு விவரம் caption-ல் உள்ளது. ATM மையத்தில் police விசாரணை.")
        self.assertNotRegex(out, "[A-Za-z]")
        self.assertIn("விவரப்பகுதி", out)
        self.assertIn("போலீஸ்", out)

    def test_autofix_fixes_the_script(self):
        d = v.autofix({"reel_script": "விவரங்கள் caption-ல் உள்ளன."})
        self.assertNotRegex(d["reel_script"], "[A-Za-z]")

    def test_unknown_word_left_for_the_writer(self):
        self.assertIn("Summit", v.tamil_english("FBN Global Summit நடந்தது"))


if __name__ == "__main__":
    unittest.main()
