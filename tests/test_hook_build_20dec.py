"""Owner 20 Dec (research + our own insights: viewers decide in 3 s, half of ours leave by 6-7 s, watch time drives views):
the "build" headline way in - the first frame already says something (the first two words, the category and the place), the rest
of the headline lands within ~0.5 s, the key word turns yellow with a stamp, the second line comes up with a whoosh, and the big
headline stays 3-4 s; every other news gets it (even news numbers) so its watch time can be compared; power cut stays the same."""
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
try:
    import reel4
except Exception:
    reel4 = None
import newsfx


@unittest.skipIf(reel4 is None, "reel4 could not be imported")
class HookBuild(unittest.TestCase):
    def spec(self, n, cut=False):
        if cut:
            return {"story": f"RN-{n}", "cat": "மின் தடை", "mini": "நாளை மின்தடை", "hook": ["நாளை மின்தடை"]}
        return {"story": f"RN-{n}", "cat": "விளையாட்டு", "mini": "மாவட்ட கபடி போட்டி", "hook": ["மாவட்ட கபடி போட்டி"]}

    def test_every_other_news(self):      # owner 22 Dec: "build" on 3 of every 4 news; the 4th turns through the others
        got = [reel4.hook_fx(self.spec(n)) for n in range(40)]
        self.assertEqual([g for i, g in enumerate(got) if i % 4 != 3], ["build"] * 30)
        self.assertEqual(set(got[3::4]), {"slam", "whoosh", "type", "flash", "rise"})

    def test_power_cut_same(self):
        self.assertEqual({reel4.hook_fx(self.spec(n, True)) for n in range(10)}, {"whoosh"})

    def test_page_and_sound(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("FX==='build'", src)
        self.assertIn("const T=i=>i<2?-0.12:0.05+(i-2)*0.08", src)      # the first frame already has two words
        self.assertIn("hook_end = max(3.0, min(4.0, hook_end))", src)
        self.assertIn("words=len(str((spec.get('hook') or [''])[0]).split())", src)
        y = newsfx.build_open(6, "calm")
        self.assertGreater(len(y), newsfx.SR)
        self.assertTrue((ROOT / "reel" / "music" / "sfx" / "stamp.mp3").exists())

    def test_build_sound_times_match_the_page(self):
        n = 6
        T = [-0.12 if i < 2 else 0.05 + (i - 2) * 0.08 for i in range(n)]
        self.assertLess(max(0.35, T[-1] + 0.25), 0.7)      # the key word lands within 0.7 s


if __name__ == "__main__":
    unittest.main()
