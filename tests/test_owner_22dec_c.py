"""owner 22 Dec (third part): a power cut found at night waits for 05:45; a power cut's day words follow its own date on the posting day
(also when it was written that day); the Google voice gets the per-line speed; the way in of every reel is logged for the insights"""
import datetime as D
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


class NightHold22Dec(unittest.TestCase):
    def test_config(self):
        self.assertEqual([], CFG["power_cut"]["night_hold"])      # owner 22 Dec evening: night hold off - night power cuts get the most views

    def test_hold(self):
        import post
        ist = post.IST
        # owner 22 Dec evening: night hold off - night power cuts get the most views (config night_hold is [])
        for h, m in ((0, 0), (2, 10), (5, 44), (5, 45), (21, 30)):
            self.assertEqual("", post.cut_night_hold(D.datetime(2026, 12, 22, h, m, tzinfo=ist)), (h, m))
        # the switch still works: ["00:00", "05:45"] holds a power cut found at night until 05:45
        with mock.patch.dict(post.CONFIG, {"power_cut": dict(post.CONFIG.get("power_cut") or {}, night_hold=["00:00", "05:45"])}):
            self.assertIn("05:45", post.cut_night_hold(D.datetime(2026, 12, 22, 2, 10, tzinfo=ist)))
            self.assertIn("05:45", post.cut_night_hold(D.datetime(2026, 12, 22, 0, 0, tzinfo=ist)))
            self.assertEqual("", post.cut_night_hold(D.datetime(2026, 12, 22, 5, 45, tzinfo=ist)))
            self.assertEqual("", post.cut_night_hold(D.datetime(2026, 12, 22, 21, 30, tzinfo=ist)))

    def test_hold_off(self):
        import post
        with mock.patch.dict(post.CONFIG, {"power_cut": dict(post.CONFIG.get("power_cut") or {}, night_hold=[])}):
            self.assertEqual("", post.cut_night_hold(D.datetime(2026, 12, 22, 2, 0, tzinfo=post.IST)))


class CutDayWords22Dec(unittest.TestCase):
    T = D.date(2026, 12, 21)

    def test_paper_tomorrow_on_the_cut_day(self):
        import post
        self.assertEqual("திருப்பூர் மாவட்டத்தில் இன்று (டிசம்பர் 21) மின்தடை",
                         post.fix_cut_day_words("திருப்பூர் மாவட்டத்தில் நாளை (டிசம்பர் 21) மின்தடை", D.date(2026, 12, 21), self.T))

    def test_bare_words_follow_the_cut_date(self):
        import post
        t = "நாளை காலை 9 மணி முதல் மின்தடை."
        self.assertEqual("இன்று காலை 9 மணி முதல் மின்தடை.", post.fix_cut_day_words(t, D.date(2026, 12, 21), self.T))
        self.assertEqual(t, post.fix_cut_day_words(t, D.date(2026, 12, 22), self.T))

    def test_other_words_untouched(self):
        import post
        t = "இன்றைய பணிகள், நாளைய திட்டம்"
        self.assertEqual(t, post.fix_cut_day_words(t, D.date(2026, 12, 21), self.T))

    def test_past_or_far_cut_untouched(self):
        import post
        t = "நாளை (டிசம்பர் 20) மின்தடை"
        self.assertEqual(t, post.fix_cut_day_words(t, D.date(2026, 12, 20), self.T))
        self.assertEqual("நாளை மின்தடை", post.fix_cut_day_words("நாளை மின்தடை", D.date(2026, 12, 28), self.T))

    def test_cut_day_of(self):
        import post
        self.assertEqual(D.date(2026, 12, 22), post.cut_day_of({"headline_ta": "கோவை மாவட்டத்தில் நாளை (டிசம்பர் 22) மின்தடை"}, self.T))
        self.assertEqual(D.date(2027, 1, 2), post.cut_day_of({"reel_script": "ஜனவரி 2 அன்று மின்தடை."}, D.date(2026, 12, 31)))
        self.assertIsNone(post.cut_day_of({"headline_ta": "நாளை மின்தடை"}, self.T))


class Voice22DecC(unittest.TestCase):
    def test_google_line_rate(self):
        import reel4
        if not hasattr(reel4, "google_line_rate"):
            self.skipTest("this page has no Google voice")
        self.assertEqual(1.123, reel4.google_line_rate(0, 6, "x", 1.08))
        self.assertEqual(1.08, reel4.google_line_rate(2, 6, "x", 1.08))
        self.assertEqual(1.026, reel4.google_line_rate(5, 6, "x", 1.08))
        self.assertEqual(1.0, reel4.google_line_rate(2, 6, "x", None))
        self.assertEqual(1.08, reel4.google_line_rate(0, 6, "x", 1.08, shape=False))

    def test_log_hook(self):
        import tempfile, reel4
        with tempfile.TemporaryDirectory() as d, mock.patch.object(reel4, "HOOK_DIR", Path(d)), \
                mock.patch.dict(os.environ, {"PYTEST_CURRENT_TEST": "", "REEL_NO_LOG": ""}):
            reel4.log_hook({"story": "RN-12"}, "build", True, [{"say": "சேலம் அருகே லாரி மோதி 2 பேர் உயிரிழப்பு."}])
            names = [p.name for p in Path(d).iterdir()]
        self.assertEqual(1, len(names))
        self.assertTrue(names[0].endswith("-RN-12--build-n-brk.txt"), names)


class Review22Dec(unittest.TestCase):
    """the independent review of 22 Dec: names with மணி / முதல், many substations, the CTA filter, the outro, the arrest rule"""
    def test_mani_in_an_area_name(self):
        import reel4
        g = reel4.cut_groups([{"say": "கரையாம்பாளையம், மணியகாரம்பாளையம், மைலம்பட்டி, ஆர்.ஜி.புதூர், தேவர் காலனி."}], fame=False)
        self.assertEqual(5, len(g[0][1]))
        self.assertEqual(["தங்கமணி நகர்", "மணிகண்டம்", "அண்ணா நகர்"], reel4._area_items("தங்கமணி நகர், மணிகண்டம், அண்ணா நகர்."))
        self.assertFalse(reel4._is_area_sentence("காலை 9 மணி முதல், மாலை 5 மணி வரை, மின்தடை."))
        self.assertFalse(reel4._is_area_sentence("டிசம்பர் 23 அன்று, பராமரிப்பு, பணி."))

    def test_clean_area_whole_words(self):
        import cut_template as T
        for a in ("தங்கமணி நகர்", "சிவ மணி நகர்", "காந்தி நகர் முதல் தெரு", "மணியகாரம்பாளையம்"):
            self.assertEqual(a, T._clean_area(a))
        self.assertEqual("காளப்பட்டி", T._clean_area("வரை. காளப்பட்டி"))
        self.assertEqual("கரையாம்பாளையம்", T._clean_area("காலை 9 மணி முதல் மாலை 5 மணி வரை கரையாம்பாளையம்"))
        self.assertEqual("", T._clean_area("2026"))
        self.assertEqual("", T._clean_area("டிசம்பர்"))

    def many(self, k=15):
        S = [{"say": "கோவை சின்னத்தடாகம் உட்பட 60 பகுதிகளில் நாளை காலை 9 முதல் மாலை 5 மணி வரை மின்தடை."},
             {"say": "டிசம்பர் 23 அன்று, பராமரிப்பு பணி காரணமாக இந்த மின்தடை."}]
        for c in "அஆஇஈஉஊஎஏஐஒஓகசதந"[:k]:
            S += [{"say": f"{c}வூர் துணை மின் நிலையம்."}, {"say": f"{c}பாளையம், {c}புதூர், {c}நகர், {c}பட்டி."}]
        return S + [{"say": "உங்கள் ஊரா? ஷேர் பண்ணுங்க."}]

    def test_many_substations_fit_the_budget(self):
        import reel4
        out = reel4.trim_cut_voice(self.many(), 62)
        self.assertLessEqual(sum(len(x["say"].split()) for x in out), 62)
        self.assertTrue(any("உள்ளிட்ட 60 பகுதிகள்" in x["say"] for x in out))
        self.assertFalse(any("துணை மின் நிலையம்." in x["say"] for x in out))
        self.assertEqual("உங்கள் ஊரா? ஷேர் பண்ணுங்க.", out[-1]["say"])

    def test_many_substations_few_pages(self):
        import reel4
        pages = reel4.cut_pages(reel4.cut_groups(self.many(), fame=False))
        self.assertLessEqual(len(pages), reel4.MAX_CUT_PAGES)
        self.assertEqual(60, sum(len(p["a"]) for p in pages))

    def test_three_substations_keep_their_names(self):
        import reel4
        out = reel4.trim_cut_voice(self.many(3), 62)
        self.assertTrue(any("துணை மின் நிலையம்." in x["say"] for x in out))

    def test_cta_filter_keeps_news_words(self):
        import post
        self.assertFalse(post.CAP_OPTIONAL.search("போலீசார் பின்தொடர்ந்து பிடித்தனர்."))
        self.assertFalse(post.CAP_OPTIONAL.search("Follow-up meeting held"))
        self.assertTrue(post.CAP_OPTIONAL.search("நாமக்கல் 360 பக்கத்தை பின்தொடருங்கள்."))
        self.assertTrue(post.CAP_OPTIONAL.search("உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏"))

    def test_power_cut_guard_uses_cut_words(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("if pc_ or not (probs and dur > REEL_MAX_S", src)

    def test_outro_not_shaped(self):
        import tempfile, reel4
        calls = []
        def run(cmd, **k):
            calls.append([c for c in cmd if str(c).startswith(("--rate=", "--pitch="))] or cmd[3:5])
            raise RuntimeError("stop")
        with tempfile.TemporaryDirectory() as d, mock.patch.object(reel4.subprocess, "run", side_effect=run):
            try:
                reel4.edge_lines(Path(d), ["அ.", "ஆ.", "outro"], "v", "+15%", "+4Hz")
            except Exception:
                pass
        self.assertTrue(calls)
        self.assertEqual(("+15%", "+4Hz"), reel4.line_prosody(2, 2, "outro", "+15%", "+4Hz", False))
        self.assertEqual(("+9%", "+1Hz"), reel4.line_prosody(1, 2, "ஆ.", "+15%", "+4Hz"))

    def test_jail_death_stays_gentle(self):
        import newsmusic
        self.assertEqual("gentle", newsmusic.mood_for("சிறையில் கைதி உயிரிழப்பு"))
        self.assertEqual("serious", newsmusic.mood_for("கொலை வழக்கில் இளைஞர் கைது"))


if __name__ == "__main__":
    unittest.main()
