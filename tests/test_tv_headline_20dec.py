"""owner 20 Dec: hl1 like a Tamil news channel's Shorts title - 3-6 words ending on the key word (shown in yellow by the 'build'
opening); no made-up drama words."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")


class TvHeadline20Dec(unittest.TestCase):
    def test_rule(self):
        self.assertIn("TV-STYLE HEADLINE (owner 20 Dec", RULES)
        self.assertIn("hl1 is 5-6 short words", RULES)      # owner 2 Jan (was 3-6): FIRST SCREEN
        self.assertIn("no ஷாக் / அதிர்ச்சி / பரபரப்பு", RULES)

    def test_hard_limit_kept(self):
        self.assertIn("hl1 max 40", RULES)


if __name__ == "__main__":
    unittest.main()
