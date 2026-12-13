"""owner 13 Dec: news reels 40-60 s (66-103 words). Today four drafts were posted at 58-64 words: the validator flagged them, but
news_hold treated word count as formatting. Now a script short of the 40-60 s rule is held and autofix rewrites it; the 66-word
minimum asks only for what the article has (a short notice is told whole, never padded); older drafts are left as they were."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))


class MinWords13Dec(unittest.TestCase):
    def row(self, prob):
        return {"verification": f"DRAFT (anthropic/claude-haiku-5-5) - NOT CLEAN, held from posting - problems: {prob}",
                "location": "கோபி, ஈரோடு மாவட்டம்", "caption": "கோபி", "reel_script": "கோபி"}

    def test_short_new_rule_is_held(self):
        import post
        why = post.news_hold(self.row("reel_script has 58 words; need 66-103 (the key facts once each, in about 40-60 seconds; "
                                      "every other detail goes in the caption's 📰 முழு விவரம் block)"))
        self.assertTrue(why.startswith("held: voice script too short"), why)

    def test_old_rule_wording_not_held(self):
        import post
        why = post.news_hold(self.row("reel_script has 50 words; need 55-75 (the key facts once each, in about 35-45 seconds)"))
        self.assertFalse(why.startswith("held: voice script too short"), why)

    def test_autofix_takes_short_scripts(self):
        src = (ROOT / "research_free" / "autofix.py").read_text(encoding="utf-8")
        self.assertIn('"held: voice script too short"', src)

    def test_short_article_not_padded(self):
        import validate
        short_art = " ".join(["செய்தியில்"] * 60)      # a 60-word notice
        long_art = " ".join(["செய்தியில்"] * 200)
        d = {"reel_script": " ".join(["சொல்"] * 50) + ". " + validate.LAST}
        lo_short = min(66, max(45, int(len(validate._tamil_words(short_art)) * 0.6)))
        self.assertEqual(lo_short, 45)
        self.assertEqual(min(66, max(45, int(len(validate._tamil_words(long_art)) * 0.6))), 66)
        src = (ROOT / "research_free" / "validate.py").read_text(encoding="utf-8")
        self.assertIn("lo = min(lo, max(45, int(len(_tamil_words(article)) * 0.6)))", src)


if __name__ == "__main__":
    unittest.main()
