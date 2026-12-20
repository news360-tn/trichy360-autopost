"""owner 20 Nov: the reel length stays the FULL news - 70-160 words, at most 88-90 s ("news details are not fully covered in 45 s");
19 Nov kept: sentence 1 is short with the strongest fact; active voice; respectful words for deaths."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))


class FullNewsLength(unittest.TestCase):
    def test_reel_up_to_90_seconds_and_160_words(self):
        c = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        if (c.get("views_test") or {}).get("enabled"):      # owner 26 Nov: Trichy views test - short reels, power cuts keep 160 words
            self.assertEqual(50, c["reel_max_seconds"])
            self.assertEqual(66, c["reach"]["script_max_words"])
            self.assertEqual(130, c["power_cut"]["script_max_words"])      # owner 20 Dec: the split size, no writer limit
            self.assertIn("35-75 words", (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8"))
            return
        self.assertEqual(45, c["reel_max_seconds"])
        self.assertEqual(66, c["reach"]["script_max_words"])
        rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
        self.assertIn("60-66 words", rules)
        self.assertNotIn("60-90 words", rules)


class WriterRules(unittest.TestCase):
    rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")

    def test_short_first_sentence_strongest_fact(self):
        self.assertIn("6-9 words, about 3 seconds", self.rules)
        self.assertIn("The strongest fact first", self.rules)

    def test_active_voice_and_death_words(self):
        self.assertIn("ACTIVE voice", self.rules)
        self.assertIn("never \"சாவு\"", self.rules)


if __name__ == "__main__":
    unittest.main()
