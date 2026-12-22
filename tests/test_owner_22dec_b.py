"""owner 22 Dec (second part): power cuts - each notice its own AI picture (own_pictures off), best-known areas first, a slower voice,
the music from the first frame; every reel - a short beat after the hook, the "build" way in on 3 of 4, rise and fall in the voice,
fewer whooshes, the breaking-news jingle with the BREAKING tag, a murder arrest is not a mourning story"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
CUT = {"cat": "மின்தடை", "mini": "நாளை மின்தடை", "hook": ["மின்தடை", ""]}


class PowerCut22DecB(unittest.TestCase):
    def test_config(self):
        pc = CFG["power_cut"]
        self.assertIs(pc["own_pictures"], False)
        self.assertEqual(("+6%", 1.0), (pc["voice_rate"], pc["google_rate"]))

    def test_own_pictures_off_gives_no_pictures(self):
        import powercut_pics
        self.assertFalse(powercut_pics.enabled())
        self.assertEqual([], powercut_pics.choose("RN-12"))

    def test_own_pictures_switch(self):
        import tempfile, powercut_pics
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            p.write_text(json.dumps({"power_cut": {"own_pictures": True}}))
            self.assertTrue(powercut_pics.enabled(p))
            p.write_text("{")
            self.assertFalse(powercut_pics.enabled(p))

    def test_code_writer_scenes_vary(self):
        import cut_code
        seen = {cut_code.scene_for({"location": f"ஊர் {i}", "headline_en": f"Power cut {i}"}) for i in range(40)}
        self.assertGreaterEqual(len(seen), 4)
        f = {"location": "சேலம்", "headline_en": "Salem power cut"}
        self.assertEqual(cut_code.scene_for(f), cut_code.scene_for(dict(f)))

    def test_cut_voice_slower(self):
        import reel4
        self.assertEqual("+6%", reel4.cut_voice(CUT, {"engine": "edge", "rate": "+15%"})["rate"])
        self.assertEqual(1.0, reel4.cut_voice(CUT, {"engine": "google", "rate": 1.08})["rate"])
        news = {"cat": "விபத்து", "hook": ["லாரி மோதி 2 பேர் உயிரிழப்பு", ""]}
        self.assertEqual("+15%", reel4.cut_voice(news, {"engine": "edge", "rate": "+15%"})["rate"])

    def test_speak_runs_for_a_power_cut(self):      # owner 22 Dec: speak() itself, with the voice service stubbed (it crashed on 6 pages)
        import tempfile, reel4
        seen = {}
        stubs = {"edge_lines": lambda work, texts, voice, rate, pitch, *a, **k: seen.update(rate=rate),
                 "english_outro": lambda *a, **k: None, "google_lines": lambda *a, **k: 0}
        stubs = {k: v for k, v in stubs.items() if hasattr(reel4, k)}      # the district pages have no Google voice
        old = {k: getattr(reel4, k) for k in stubs}
        import os
        env = os.environ.get("PREVIEW_TTS")
        try:
            for k, v in stubs.items():
                setattr(reel4, k, v)
            os.environ["PREVIEW_TTS"] = "edge"
            with tempfile.TemporaryDirectory() as d:
                reel4.speak(Path(d), dict(CUT, story="RN-7", sentences=[{"say": "நாளை மின்தடை."}]), ["நாளை மின்தடை."])
        finally:
            for k, v in old.items():
                setattr(reel4, k, v)
            if env is None:
                os.environ.pop("PREVIEW_TTS", None)
            else:
                os.environ["PREVIEW_TTS"] = env
        self.assertEqual("+6%", seen.get("rate"))

    def test_short_cut_off_item_is_no_area(self):
        import reel4
        self.assertEqual(["சந்திராபுரம்", "விருகல்பட்டி", "வீதம்பட்டி"], reel4._area_items("சந்திராபுரம், விருகல்பட்டி, வீதம்பட்டி, வி"))

    def test_fame_sort_keeps_every_area(self):
        import reel4
        a = ["கரையாம்பாளையம்", "காந்திபுரம்", "டாடா நகர்", "மைலம்பட்டி"]
        self.assertEqual(sorted(a), sorted(reel4.fame_sort(a)))

    def test_lead_line_counts_the_rest(self):
        import reel4
        line = reel4.cut_lead_line([("x", ["அ1அ", "ஆ2ஆ", "இ3இ", "ஈ4ஈ", "உ5உ"])])
        self.assertTrue(line.startswith("📍 ") and line.endswith("+ 2 பகுதிகள்"), line)

    def test_panel_has_caption_and_share_footer(self):
        import reel4
        self.assertIn("முழு பட்டியல் கேப்ஷனிலும் உள்ளது", reel4.CUT_PANEL_JS)
        self.assertIn("ஷேர் செய்யுங்கள்", reel4.CUT_PANEL_JS)


class Voice22DecB(unittest.TestCase):
    def test_hook_gap_short(self):
        import reel4
        self.assertLessEqual(reel4.HOOK_GAP, 0.35)

    def test_line_prosody(self):
        import reel4
        self.assertEqual(("+19%", "+7Hz"), reel4.line_prosody(0, 6, "x", "+15%", "+4Hz"))
        self.assertEqual(("+15%", "+4Hz"), reel4.line_prosody(2, 6, "x", "+15%", "+4Hz"))
        self.assertEqual(("+11%", "+4Hz"), reel4.line_prosody(2, 6, "a, b, c, d", "+15%", "+4Hz"))
        self.assertEqual(("+9%", "+1Hz"), reel4.line_prosody(5, 6, "x", "+15%", "+4Hz"))
        self.assertEqual(("+15%", "+4Hz"), reel4.line_prosody(0, 6, "x", "+15%", "+4Hz", shape=False))
        self.assertEqual("+30%", reel4.line_prosody(0, 6, "x", "+29%", "+0Hz")[0])      # never over safe_rate's +30%

    def test_build_on_three_of_four(self):
        import reel4
        fx = [reel4.hook_fx({"story": f"RN-{i}", "cat": "விபத்து", "hook": ["லாரி மோதி விபத்து", ""]}) for i in range(1, 41)]
        self.assertGreaterEqual(fx.count("build"), 28)
        self.assertEqual("whoosh", reel4.hook_fx(dict(CUT, story="RN-5")))


class Sound22DecB(unittest.TestCase):
    def test_murder_arrest_is_serious(self):
        import newsmusic
        self.assertEqual("serious", newsmusic.mood_for("கொலை வழக்கில் இளைஞர் கைது"))
        self.assertEqual("gentle", newsmusic.mood_for("முன்னாள் எம்எல்ஏ காலமானார்"))

    def test_breaking_jingle_under_hook(self):
        import newsfx
        plain = newsfx.opening("build", "serious", False, 6)
        brk = newsfx.opening("build", "serious", False, 6, breaking=True)
        if newsfx.user_sound("news") is not None:
            self.assertGreaterEqual(len(brk), len(plain))
            self.assertLessEqual(len(brk) / newsfx.SR, 2.7)

    def test_fewer_whooshes(self):
        src = (ROOT / "reel" / "reel3.py").read_text(encoding="utf-8")
        self.assertIn('s["a"] - last >= 4.0', src)


if __name__ == "__main__":
    unittest.main()
