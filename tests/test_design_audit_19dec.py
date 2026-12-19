"""owner 19 Dec full design audit: nothing in Instagram's cut edges or under its like / share buttons, no cut line ("..."), the label
says the kind of news, the place line keeps its main part, the headline's way in takes turns, Studio (ST) live with background colours
by the kind of news, every design has a letter / name and an on / off switch"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
import reel4  # noqa: E402

CFG = json.loads((ROOT / "poster" / "config.json").read_text())


class SafeZone(unittest.TestCase):
    def test_base_margins(self):
        css = reel4.CSS
        for x in ("#hdr{position:absolute;left:64px;", "#plogo{position:absolute;right:64px;", "#pin{position:absolute;left:64px;",
                  "#hook{position:absolute;left:64px;right:170px;", "#mini{position:absolute;left:64px;right:150px;",
                  ".card{position:absolute;left:64px;", "#cap{position:absolute;left:80px;right:170px;"):
            self.assertIn(x, css)
        self.assertIn("#ailbl{position:absolute;right:64px;", reel4.AI_TAG_CSS)

    def test_lower_half_clear_of_buttons(self):
        for st in ("D", "E"):
            self.assertIn("#hook{top:1368px;left:64px;right:170px}", reel4.STYLES[st])
            self.assertIn("#cap{left:80px;right:170px;", reel4.STYLES[st])
        for st in ("FULL", "FULLG"):
            self.assertIn("#hook{top:1080px;right:170px}", reel4.STYLES[st])
        self.assertIn("#hook{top:1440px;left:64px;right:170px}", reel4.STYLES["PC"])

    def test_no_edge_frame_on_bands(self):
        for st in ("D", "E"):
            self.assertIn("body::after{display:none}", reel4.STYLES[st])
            self.assertNotIn("border:30px solid", reel4.STYLES[st])


class NoCutText(unittest.TestCase):
    def test_mini_fit_and_fallback(self):
        self.assertIn("-webkit-line-clamp:2", reel4.CSS)
        js = reel4.MINI_FIT_JS
        self.assertIn("'-webkit-line-clamp','3'", js)
        self.assertIn("#hook .h1,#hook .h2", js)      # still too long: the headline instead
        self.assertIn("orig=E2((document.querySelector('#hook .h1')", reel4.PC_JS)
        # Tamil vowel signs reach past the line box: 5 px of ink made every strip line "too long" (smallest font, headline only)
        self.assertNotIn("clientHeight+2", reel4.PC_JS)
        self.assertNotIn("clientHeight+3", js)
        self.assertIn("mini.scrollHeight>mini.clientHeight+f*0.6", reel4.PC_JS)

    def test_short_place(self):
        self.assertEqual(reel4.short_place("தெற்கு சித்திரை வீதி, ஸ்ரீரங்கம் ரங்கநாதர் கோவில், திருச்சி"), "ஸ்ரீரங்கம் ரங்கநாதர் கோவில், திருச்சி")
        self.assertEqual(reel4.short_place("ஆண்டாள் கோவில், திருச்சி"), "ஆண்டாள் கோவில், திருச்சி")
        self.assertEqual(reel4.short_place("மணப்பாறை"), "மணப்பாறை")


class ZoomedHeadline(unittest.TestCase):
    def test_margins_kept_when_zoomed(self):
        src = (ROOT / "reel" / "reel4.py").read_text()
        self.assertIn("hk.style.left=(l0/z)+'px';hk.style.right=(r0/z)+'px'", src)


class Labels(unittest.TestCase):
    def test_label_by_kind(self):
        self.assertEqual(reel4.st_label({"cat": "மின் தடை"}), "முக்கியச் செய்தி")
        self.assertEqual(reel4.st_label({"cat": "விவசாயம்"}), "விவசாய செய்தி")
        self.assertEqual(reel4.st_label({"cat": "கோவில் விவகாரம்"}), "கோவில் விவகாரம்")

    def test_band_designs_get_the_label(self):
        old = reel4._build_html_page
        try:
            reel4._build_html_page = lambda spec, *a, **k: "<html><head><style>x</style></head><body>y</body></html>"
            for st in ("D", "E", "PC"):
                os.environ["REEL_STYLE"] = st
                out = reel4.build_html({"story": "RN-5", "cat": "விளையாட்டு"}, [], [], [], 0, 0, 0, {})
                self.assertIn('#hook::before{content:"விளையாட்டு செய்தி"}', out)
        finally:
            reel4._build_html_page = old
            os.environ.pop("REEL_STYLE", None)


class HookEffects(unittest.TestCase):
    def test_turns(self):
        got = {reel4.hook_fx({"story": f"RN-{i}"}) for i in range(100, 110)}
        self.assertEqual(got, set(reel4.HOOK_FX))

    def test_done_before_the_cover(self):
        js = reel4.HOOK_FX_JS      # Instagram's cover = the frame at 0.9 s: every way in is finished by 0.8 s
        self.assertIn("cl((t-0.02)/0.6)", js)
        self.assertIn("cl((t-0.62)/0.15)", js)


class Studio(unittest.TestCase):
    def test_live(self):
        self.assertIn("ST", reel4.STYLES)
        self.assertIn("ST", reel4.HOOK_CLEAN)
        self.assertIn("ST", reel4.WINDOW_DESIGNS)
        self.assertIn("ST", reel4.design_order(CFG))

    def test_background_colour_by_kind_news_parts_red(self):
        self.assertEqual(reel4.st_theme({"cat": "விவசாயம்"}), "green")
        self.assertEqual(reel4.st_theme({"cat": "கோவில் விவகாரம்"}), "maroon")
        self.assertEqual(reel4.st_theme({"cat": "விபத்து"}), "red")
        css = reel4.STYLES["ST"]
        for th in ("blue", "green", "maroon", "purple"):
            rule = re.search(r"body\.st-%s\{([^}]*)\}" % th, css).group(1)
            self.assertNotIn("--sa", rule)      # owner 19 Dec: only the background changes colour
        self.assertIn("linear-gradient(90deg,#B5121B,#D7191F);border-top:4px solid #FFD233", css)      # the ticker always red
        self.assertIn("#shade{inset:auto;left:96px;", css)      # inset after left made a yellow line at the left edge


class Switches(unittest.TestCase):
    def test_letters_names_and_on_off(self):
        ds = CFG["reel_designs"]
        self.assertEqual([v["letter"] for v in ds.values()], list("ABCDEFGH"))
        self.assertTrue(all(v.get("name") for v in ds.values()))
        cfg = json.loads(json.dumps(CFG))
        cfg["reel_designs"]["D"]["on"] = False
        self.assertNotIn("D", reel4.design_order(cfg))


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ScriptsParse(unittest.TestCase):
    def test_every_added_script_is_valid_js(self):
        # owner 19 Dec: a doubled "const" stopped the whole Photo Card script without any error in the job
        for name in ("PC_JS", "ST_JS", "MINI_FIT_JS", "HOOK_FX_JS"):
            js = getattr(reel4, name)
            body = js.replace("<script>", "").replace("</script>", "").replace("__LABEL__", "x").replace("__THEME__", "red").replace("__FX__", "slam")
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
                f.write(body)
            r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
            os.unlink(f.name)
            self.assertEqual(r.returncode, 0, name + ": " + r.stderr[:300])


if __name__ == "__main__":
    unittest.main()
