import unittest
"""owner 19 Dec full design audit: nothing in Instagram's cut edges or under its like / share buttons, no cut line ("..."), the label
says the kind of news, the place line keeps its main part, the headline's way in takes turns, Studio (ST) live with background colours
by the kind of news, every design has a letter / name and an on / off switch"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
import reel4  # noqa: E402

CFG = json.loads((ROOT / "poster" / "config.json").read_text())


class NoCutText(unittest.TestCase):
    def test_mini_fit_and_fallback(self):
        self.assertIn("-webkit-line-clamp:2", reel4.CSS)
        js = reel4.MINI_FIT_JS
        self.assertIn("'-webkit-line-clamp','3'", js)
        self.assertIn("#hook .h1,#hook .h2", js)      # still too long: the headline instead
        # Tamil vowel signs reach past the line box: 5 px of ink made every strip line "too long" (smallest font, headline only)
        self.assertNotIn("clientHeight+3", js)

    def test_short_place(self):
        self.assertEqual(reel4.short_place("தெற்கு சித்திரை வீதி, ஸ்ரீரங்கம் ரங்கநாதர் கோவில், திருச்சி"), "ஸ்ரீரங்கம் ரங்கநாதர் கோவில், திருச்சி")
        self.assertEqual(reel4.short_place("ஆண்டாள் கோவில், திருச்சி"), "ஆண்டாள் கோவில், திருச்சி")
        self.assertEqual(reel4.short_place("மணப்பாறை"), "மணப்பாறை")


class HookEffects(unittest.TestCase):
    def test_turns(self):
        got = {reel4.hook_fx({"story": f"RN-{i}"}) for i in range(100, 140)}      # owner 22 Dec: "build" on 3 of 4, the 4th turns
        self.assertEqual(got, set(reel4.HOOK_FX))


class RemovedDesigns(unittest.TestCase):
    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_only_five_news_designs(self):      # owner 21 Dec: PC (Photo Card) and ST (Studio) are removed from the whole code
        self.assertEqual(set(reel4.STYLES), {"A", "FULL", "FULLG", "D", "E"})
        self.assertEqual(reel4.design_order(CFG), ["A", "FULL", "FULLG", "D", "E"])
        for gone in ("PC_JS", "ST_JS", "st_theme", "ST_THEMES"):
            self.assertFalse(hasattr(reel4, gone), gone)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ScriptsParse(unittest.TestCase):
    def test_every_added_script_is_valid_js(self):
        # owner 19 Dec: a doubled "const" stopped the whole Photo Card script without any error in the job
        import newsdesign as N
        for name, js in (("MINI_FIT_JS", reel4.MINI_FIT_JS), ("CUT_PANEL_JS", reel4.CUT_PANEL_JS.replace("__PAGES__", "[]")), ("HOOK_JS", N.HOOK_JS),
                         ("CHIP_JS", N.CHIP_JS), ("TICKER_JS", N.TICKER_JS.replace("__LIST__", "[]")), ("ONE_IDEA_JS", N.ONE_IDEA_JS), ("FIT_JS", N.FIT_JS)):
            body = js.replace("<script>", "").replace("</script>", "").replace("__LABEL__", "x").replace("__THEME__", "red").replace("__FX__", "slam")
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
                f.write(body)
            r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
            os.unlink(f.name)
            self.assertEqual(r.returncode, 0, name + ": " + r.stderr[:300])


if __name__ == "__main__":
    unittest.main()
