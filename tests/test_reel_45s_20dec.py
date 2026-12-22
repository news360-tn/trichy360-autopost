"""owner 20 Dec: news reels are 40-45 s ("shorter does not look good, 45 s is right"). Trichy data: 60-68 words = about 43 s,
72 words = 49 s. 45 s at most. A power cut reads every area name, whatever the length (no writer limit; 88 s; split at 130 words)."""
import json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
POST = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")


def shorten():
    ns = {"re": re}
    exec(re.search(r"\n_KEY_FACT = .*?\)\n", POST, re.S).group(0), ns)
    exec(re.search(r"\ndef shorten_script_detail.*?\n\n\n", POST, re.S).group(0), ns)
    return ns["shorten_script_detail"]


class Reel45s20Dec(unittest.TestCase):
    def test_writer_example_is_short(self):
        ex = json.loads((ROOT / "research_free" / "examples.json").read_text(encoding="utf-8"))
        for e in ex:
            sc = e["output"]["reel_script"]
            if not re.search(r"மின்\s?தடை", sc.split(".")[0]):
                self.assertLessEqual(len(sc.split()), 66)

    def test_limits(self):
        self.assertEqual((60, 66), (CFG["reach"]["script_min_words"], CFG["reach"]["script_max_words"]))
        self.assertEqual(45, CFG["reel_max_seconds"])
        self.assertEqual((62, 45, 400), (CFG["power_cut"]["script_max_words"], CFG["power_cut"]["max_seconds"], CFG["power_cut"]["split_words"]))      # owner 22 Dec

    def test_writer_told_45s(self):
        rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
        self.assertIn("40-45 seconds", rules)
        self.assertNotIn("66-103", rules)
        self.assertNotIn("up to 60 s", rules)
        self.assertIn("60-66 words: the voice is 40-45 seconds", (ROOT / "research_free" / "run.py").read_text(encoding="utf-8"))

    def test_old_long_script_cut_before_the_reel(self):
        self.assertIn("owner 20 Dec: 40-45 s reels", POST)
        self.assertIn("not is_power_cut(row) and not CUT_WORDS.search", POST)      # owner 20 Dec: a power cut keeps every area
        i = POST.index("owner 20 Dec: 40-45 s reels")
        j = POST.index("rs = reel_spec(row, spec, images)", i)
        self.assertLess(j - i, 2500)      # cut right before the reel is made
        self.assertIn("add_to_caption(caption, dropped)", POST[i:j])

    def test_shortening_keeps_first_and_follow(self):
        s = ("திருச்சியில் இன்று 3 பேர் கைது. " + " ".join(f"இது விவரம் வரி எண் ஒன்று இரண்டு மூன்று நான்கு ஐந்து ஆறு {k}." if k % 2 else
             "இது பொதுவான விவரம் வரி மட்டும் தான் இங்கே சொல்லப்படுகிறது இன்று காலை நேரம்." for k in range(1, 12))
             + " மேலும் செய்திகளுக்கு பக்கத்தை பின்தொடருங்கள்.")
        f = shorten()
        out = s
        for _ in range(2):
            if len(out.split()) <= 71:
                break
            out, _d = f(out, 69 / len(out.split()))
        self.assertLessEqual(len(out.split()), 75)
        self.assertTrue(out.startswith("திருச்சியில் இன்று 3 பேர் கைது."))
        self.assertTrue(out.endswith("பின்தொடருங்கள்."))

    def test_power_cut_words(self):
        cw = re.compile(re.search(r'CUT_WORDS = re.compile\(r"(.*?)", re.I\)', POST).group(1), re.I)
        for h in ("மணப்பாறையில் நாளை மின் தடை", "லால்குடியில் நாளை மின்தடை"):
            self.assertTrue(cw.search(h))
        self.assertFalse(cw.search("திருச்சியில் திருட்டு: 2 பேர் கைது"))


if __name__ == "__main__":
    unittest.main()
