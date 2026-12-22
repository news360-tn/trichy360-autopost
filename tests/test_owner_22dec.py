"""owner 22 Dec: every reel at most 45 s (a power cut too); every power-cut area on screen (paged panel) and in the caption (never cut
mid-list); only the designs that read as news (A, FULL); the bottom ticker off; 'கரூர்' is not money"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))

VOICE = ("கோவை மைலம்பட்டி உட்பட 27 பகுதிகளில் நாளை காலை 10 முதல் பிற்பகல் 3 மணி வரை மின்தடை. டிசம்பர் 23 அன்று, பராமரிப்பு பணி காரணமாக இந்த மின்தடை. "
         "மைலம்பட்டி துணை மின் நிலையம். கரையாம்பாளையம், சின்னியம்பாளையம், மைலம்பட்டி, ஆர்.ஜி.புதூர், கைக்கோலம்பாளையம், வெங்கிட்டாபுரம். "
         "அண்ணா பல்கலைக்கழகம் துணை மின் நிலையம். கல்வீரம்பாளையம், மருதமலை சாலை, ஐஓபி காலனி, அண்ணா பல்கலைக்கழகம், பாரதியார் பல்கலைக்கழகம், "
         "மருதமலை கோயில் பகுதி, டாடா நகர், அண்ணாநகர், லட்சுமி நகர், டான்சா நகர், நவாவூர் பிரிவு, கல்பனா நகர். "
         "தில்லைநகர் கிழக்கு, மேற்கு விஸ்தரிப்பு அனைத்து பகுதிகள், காந்திபுரம், அண்ணாமலை நகர், கரூர் பைபாஸ் ரோடு, தேவர் காலனி. "
         "உங்கள் ஊரா? ஷேர் பண்ணுங்க. மேலும் செய்திகளுக்கு பின்தொடருங்கள்.")


def sents():
    return [{"say": s, "caption": s} for s in re.split(r"(?<=[.!?])\s+", VOICE) if s.strip()]


class Config22Dec(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(45, CFG["reel_max_seconds"])
        self.assertEqual((45, 62, 400), (CFG["power_cut"]["max_seconds"], CFG["power_cut"]["script_max_words"], CFG["power_cut"]["split_words"]))
        self.assertEqual(["A", "FULL"], CFG["reel_rotation"])
        self.assertFalse(CFG["news_ticker"])
        self.assertEqual({"A": True, "FULL": True, "FULLG": False, "D": False, "E": False},
                         {k: CFG["reel_designs"][k]["on"] for k in ("A", "FULL", "FULLG", "D", "E")})

    def test_max_seconds_never_over_45(self):
        import reel4
        self.assertLessEqual(reel4.max_seconds(), 45)
        self.assertLessEqual(reel4.max_seconds({"cat": "மின்தடை", "mini": "நாளை மின்தடை", "hook": ["மின்தடை", ""]}), 45)

    def test_posting_gate(self):
        p = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("REEL_MAX_S = 46.0", p)
        self.assertNotIn("180 if pc_ else 90", p)


class PowerCutPanel22Dec(unittest.TestCase):
    def test_every_area_kept_for_the_screen(self):
        import reel4
        g = reel4.cut_groups(sents())
        flat = [a for _, aa in g for a in aa]
        self.assertEqual(24, len(flat))
        self.assertEqual("மைலம்பட்டி", g[0][0])
        self.assertIn("மேற்கு விஸ்தரிப்பு அனைத்து பகுதிகள்", flat)      # a 'பகுதிகள்' inside the list does not end it
        self.assertIn("தேவர் காலனி", flat)
        pages = reel4.cut_pages(g)
        self.assertEqual(flat, [a for p in pages for a in p["a"]])      # every area on a page, in order

    def test_voice_trimmed_not_the_facts(self):
        import reel4
        s = sents()
        t = reel4.trim_cut_voice(s, 62)
        self.assertLessEqual(sum(len(x["say"].split()) for x in t), 66)
        self.assertEqual(s[0]["say"], t[0]["say"])      # place, count, day, time
        self.assertEqual(s[1]["say"], t[1]["say"])      # date and reason
        self.assertTrue(any("உள்ளிட்ட பகுதிகள்" in x["say"] for x in t))
        self.assertEqual([x["say"] for x in s if "துணை மின் நிலையம்" in x["say"]], [x["say"] for x in t if "துணை மின் நிலையம்" in x["say"]])

    def test_short_list_untouched(self):
        import reel4
        s = [{"say": "நாளை மின்தடை."}, {"say": "அ, ஆ, இ."}]
        self.assertEqual(s, reel4.trim_cut_voice(s, 62))

    def test_older_writer_sentences(self):
        import reel4
        g = reel4.cut_groups([{"say": "கஸ்பாபேட்டை துணை மின் நிலையப் பகுதியில் வீரப்பம்பாளையம், செட்டிபாளையம், பாரதிபாளையம் உள்ளிட்ட பல பகுதிகளில் மின் தடை இருக்கும்."}], fame=False)
        self.assertEqual([("கஸ்பாபேட்டை", ["வீரப்பம்பாளையம்", "செட்டிபாளையம்", "பாரதிபாளையம்"])], g)

    def test_lead_line(self):
        import reel4
        self.assertTrue(reel4.cut_lead_line(reel4.cut_groups(sents())).endswith("+ 21 பகுதிகள்"))


class Caption22Dec(unittest.TestCase):
    def test_long_list_never_cut_mid_word_and_tags_kept(self):
        import post
        areas = ", ".join(f"பகுதி{i}" for i in range(400))
        cap = "\n".join(["⚡ திருச்சியில் நாளை மின்தடை", "", "⏰ நேரம்: காலை 9 மணி முதல் மாலை 5 மணி வரை", "📍 பகுதிகள்: " + areas, "",
                         "📢 உங்கள் ஊரா? ஷேர் பண்ணுங்க!", "உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏", "", "#Trichy360 #TrichyPowerCut"])
        out = post.fit_caption(post._drop_optional(cap, 2150), 2150)
        self.assertLessEqual(post.ig_len(out), 2150)
        self.assertTrue(out.startswith("⚡ திருச்சியில் நாளை மின்தடை"))
        self.assertIn("#TrichyPowerCut", out)
        self.assertTrue(re.search(r"பகுதி\d+…", out))      # cut at a whole item
        self.assertNotIn("ஷேர் பண்ணுங்க", out)

    def test_short_caption_unchanged(self):
        import post
        self.assertEqual("a\nb", post._drop_optional("a\nb", 2150))


class Kinds22Dec(unittest.TestCase):
    def test_karur_is_not_money(self):
        import reel4
        money = next(p for p, ic, lb in reel4.KINDS if ic == "indian-rupee-sign")
        self.assertFalse(re.search(money, "கரூர் சாலையில் விபத்து"))
        self.assertTrue(re.search(money, "ரூ.5 லட்சம் மோசடி"))
        clock = next(p for p, ic, lb in reel4.KINDS if ic == "clock")
        self.assertFalse(re.search(clock, "மணிகண்டன் கைது"))


if __name__ == "__main__":
    unittest.main()
