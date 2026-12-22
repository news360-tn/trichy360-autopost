"""owner 20 Dec: "Powercut must mention all area name - that only, not consider the duration"; every other news reel is 45 s at most.
A power-cut voice has no upper word limit, is checked against 180 s (not 90) and never loses a sentence (an area name) for length."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


class PowerCutNoLength20Dec(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(45, CFG["reel_max_seconds"])
        self.assertEqual(45, CFG["power_cut"]["max_seconds"])      # owner 22 Dec

    def test_writer_has_no_word_limit_for_a_power_cut(self):
        import validate
        ex = json.loads((ROOT / "research_free" / "examples.json").read_text(encoding="utf-8"))
        d = next((dict(e["output"]) for e in ex if re.search(r"மின்\s?தடை", e["output"]["tamil_headline"] + e["output"]["reel_script"][:80])), None)
        self.assertIsNotNone(d)
        areas = ", ".join(f"பகுதி{i}" for i in range(280))
        d["reel_script"] = d["reel_script"].replace(validate.LAST, "") + " " + areas + ". " + validate.LAST
        self.assertGreater(len(d["reel_script"].split()), 300)
        probs = [x for x in validate.validate(d, "") if x.startswith("reel_script has")]
        self.assertFalse(probs, probs)

    def test_rules(self):
        rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
        self.assertNotIn("160 words", rules)
        self.assertIn("a power-cut story has no word limit: EVERY area name, none dropped", rules)

    def test_verify_and_posting(self):
        v = (ROOT / "poster" / "verify.py").read_text(encoding="utf-8")
        self.assertIn("def check_reel(mp4, spoken_lines, max_s=90):", v)
        p = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("REEL_MAX_S = 46.0", p)      # owner 22 Dec: every reel 45 s (1 s encoder margin)
        self.assertIn("if is_power_cut(row) or not (probs and dur > REEL_MAX_S", p)      # a power cut never goes into the sentence-dropping loop

    def test_max_seconds(self):
        sys.path.insert(0, str(ROOT / "reel"))
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn('limit = float((cfg.get("power_cut") or {}).get("max_seconds") or limit)', src)


if __name__ == "__main__":
    unittest.main()
