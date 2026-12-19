"""Owner 19 Dec night: a TV news ticker (this news's own details only) under A / FULL / FULLG / Studio, and the power-cut design H
(hazard stripes, black-and-yellow badge, a ticker of the areas). Both have switches in poster/config.json."""
import json, os, sys, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


class Ticker(unittest.TestCase):
    def test_designs_and_place(self):
        import reel4
        self.assertEqual(set(reel4.NEWS_TK_DESIGNS), {"A", "FULL", "FULLG", "ST"})
        self.assertIn("top:1584px", reel4.NEWS_TK_CSS)       # under the captions, above Instagram's caption area (1650)
        self.assertIn("left:64px;right:64px", reel4.NEWS_TK_CSS)
        self.assertIn("t>=D.end_t", reel4.NEWS_TK_JS)        # gone on the end card
        self.assertIn("adbox", reel4.NEWS_TK_JS)             # never with a sponsor ad

    def test_full_caption_moves_up(self):
        self.assertIn("#cap{top:1350px !important;height:200px !important}body{--hookbot:1560 !important}", SRC)

    def test_only_this_news(self):
        import reel4
        self.assertNotIn("other_news", SRC)       # owner: each news is unique - the ticker never runs another news
        self.assertNotIn("poster\" / \"posted\"", SRC[SRC.index("NEWS_TK_DESIGNS ="):SRC.index("def build_html(spec, *a")])
        got = reel4.own_details({"mini": "சமயபுரம் கோவிலில் விழா."}, [{"fact": "நாள்: டிசம்பர் 20"}, {"fact": ""}, {"fact": "நாள்: டிசம்பர் 20"}])
        self.assertEqual(got, ["சமயபுரம் கோவிலில் விழா", "நாள்: டிசம்பர் 20"])
        self.assertIn("செய்தி சுருக்கம்", SRC)

    def test_switches(self):
        import reel4
        self.assertTrue(reel4.news_ticker_on({}))
        self.assertFalse(reel4.news_ticker_on({"news_ticker": False}))
        self.assertIn("news_ticker", CFG)


class PowerCutDesign(unittest.TestCase):
    def test_config_entry(self):
        d = CFG["reel_designs"]["PCUT"]
        self.assertEqual(d["letter"], "H")
        import reel4
        self.assertNotIn("PCUT", reel4.design_order(CFG))     # never in the loop: only on power-cut news
        self.assertTrue(reel4.power_design_on(CFG))      # owner 19 Dec night: checked and chosen (natural picture, no colour wash)
        self.assertFalse(reel4.power_design_on({"reel_designs": {"PCUT": {"on": False}}}))

    def test_look(self):
        import reel4
        self.assertIn("மின் தடை அறிவிப்பு", reel4.PCUT_CSS)
        self.assertIn("repeating-linear-gradient(-45deg,#FFD233 0 16px,#D7191F", reel4.NEWS_TK_CSS)      # the power-cut ticker edge
        self.assertIn("no colour wash", reel4.PCUT_CSS)      # owner: the picture as it is
        self.assertNotIn("pcbar", reel4.PCUT_JS + reel4.PCUT_CSS)      # owner: no stripe line at the top
        for css in (reel4.PCUT_CSS, reel4.NEWS_TK_CSS):      # owner: red / yellow / white / blue only - no black
            self.assertNotIn("#111", css)
            self.assertNotIn("#000", css)

    def test_areas(self):
        import reel4
        s = [{"say": "நாளை மின்தடை."}, {"say": "சமயபுரம், இருங்களூர், கொணலை ஆகிய பகுதிகள்."}]
        self.assertEqual(reel4.cut_areas({}, s), ["சமயபுரம், இருங்களூர், கொணலை ஆகிய பகுதிகள்"])

    def test_scripts_parse(self):
        import reel4, shutil, subprocess
        if not shutil.which("node"):
            self.skipTest("no node")
        for js in (reel4.NEWS_TK_JS.replace("__LIST__", '["a"]').replace("__PC__", "true").replace("__LABEL__", "x").replace("__SPEED__", "120"),
                   reel4.PCUT_JS):
            body = js.replace("<script>", "").replace("</script>", "")
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
                f.write(body)
            r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
            os.unlink(f.name)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
