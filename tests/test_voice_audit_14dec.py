"""owner 14 Dec: voice (spoken text) faults found in the 7-day audit of all pages - money words with case endings, halves, decimal
crore / lakh, ஒரு before a noun, '108 ஆம்புலன்ஸ்', dotted dates, wrong months in date ranges, everyday words with endings, phone
numbers, a time span with a dash, and role words (எஸ்.பி.) that were written into the stored script."""
import ast
import datetime
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "research_free"))
import tamilnum as T  # noqa: E402
import tts  # noqa: E402
import names  # noqa: E402


def load(path, wanted):
    """only some top-level names of a file (reel4.py / run.py need heavy libraries to import as a whole)"""
    import json, os, re
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    body = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in wanted)
            or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in wanted)]
    ns = {"os": os, "sys": sys, "json": json, "re": re, "Path": Path, "__file__": str(path)}
    exec(compile(ast.Module(body, []), str(path), "exec"), ns)
    return ns


R4 = load(ROOT / "reel" / "reel4.py", {"everyday", "everyday_on", "EVERYDAY", "fix_dates", "strip_phones", "MONTHS_TA"})
S = T.speak_numbers


class Money(unittest.TestCase):
    def test_case_endings_after_unit(self):
        self.assertEqual(S("ரூ.13 லட்சத்துக்கு வாங்கினர்"), "பதிமூன்று லட்சம் ரூபாய்க்கு வாங்கினர்")      # Karur: 'ரூ.16 லட்சத்துக்கு பருத்தி'
        self.assertEqual(S("ரூ.5 கோடியைப் பறிமுதல்"), "ஐந்து கோடி ரூபாயைப் பறிமுதல்")
        self.assertEqual(S("ரூ.20 லட்சத்தில்"), "இருபது லட்சம் ரூபாயில்")
        self.assertEqual(S("ரூ.50 ஆயிரத்துக்கு"), "ஐம்பதாயிரம் ரூபாய்க்கு")

    def test_chain_rupee_after_last_unit(self):      # Karur RN-492
        self.assertEqual(S("ரூ.37 கோடியே 7 லட்சத்து 85 ஆயிரம்"), "முப்பத்து ஏழு கோடியே ஏழு லட்சத்து எண்பத்து ஐயாயிரம் ரூபாய்")
        self.assertNotIn("ரூபாய்யே", S("ரூ.37 கோடியே 7 லட்சத்து 85 ஆயிரம் ரூபாய்"))
        self.assertEqual(S("ரூ.5 கோடி ரூபாய்க்கு").count("ரூபாய்"), 1)

    def test_halves(self):
        self.assertEqual(S("7½ கோடி"), "ஏழரை கோடி")
        self.assertEqual(S("ரூ.4½ லட்சம்"), "நாலரை லட்சம் ரூபாய்")
        self.assertNotIn("½", S("4½ லட்சம்"))
        self.assertIn("நாலரை லட்சம்", S("4½ லட்சம்"))

    def test_decimal_crore_lakh(self):
        self.assertEqual(S("ரூ.1.92 கோடி"), "ஒரு கோடியே தொண்ணூற்று இரண்டு லட்சம் ரூபாய்")
        self.assertEqual(S("ரூ.1.5 கோடி"), "ஒன்றரை கோடி ரூபாய்")
        self.assertEqual(S("ரூ.1.2 கோடிக்கு"), "ஒரு கோடியே இருபது லட்சம் ரூபாய்க்கு")

    def test_one_before_noun(self):
        self.assertEqual(S("1 கோடி"), "ஒரு கோடி")
        self.assertEqual(S("1 கிலோ கஞ்சா"), "ஒரு கிலோ கஞ்சா")
        self.assertEqual(S("1 கடை"), "ஒரு கடை")
        self.assertEqual(S("61 வயது"), "அறுபத்தொரு வயது")
        self.assertEqual(S("1 முதல் 5"), "ஒன்று முதல் ஐந்து")      # not a noun

    def test_ambulance_is_not_an_ordinal(self):
        self.assertEqual(S("108 ஆம்புலன்ஸ்"), "நூற்றெட்டு ஆம்புலன்ஸ்")
        self.assertEqual(S("12ஆம் தேதி"), "பன்னிரண்டாம் தேதி")

    def test_ayiram_forms(self):
        self.assertEqual(S("ரூ.50 ஆயிரம்"), "ஐம்பதாயிரம் ரூபாய்")
        self.assertEqual(S("ரூ.41 ஆயிரம்"), "நாற்பத்தோராயிரம் ரூபாய்")

    def test_train_numbers_and_zeros_digit_by_digit(self):
        self.assertEqual(S("ரயில் எண் 12631"), "ரயில் எண் ஒன்று இரண்டு ஆறு மூன்று ஒன்று")
        self.assertEqual(S("006 வார்டு"), "பூஜ்ஜியம் பூஜ்ஜியம் ஆறு வார்டு")

    def test_ending_in(self):
        self.assertEqual(S("2023-இன்"), "இரண்டாயிரத்து இருபத்து மூன்றின்")

    def test_dotted_dates(self):
        self.assertEqual(S("ஜன.10 அன்று"), "ஜனவரி பத்து அன்று")
        self.assertEqual(S("டிச.14 முதல்"), "டிசம்பர் பதினான்கு முதல்")
        self.assertEqual(S("12.12.2019 அன்று"), "இரண்டாயிரத்து பத்தொன்பதாம் ஆண்டு டிசம்பர் பன்னிரண்டாம் தேதி அன்று")


class TimeSpan(unittest.TestCase):
    def test_dash_between_times(self):
        self.assertEqual(tts.clean("காலை 10 – மதியம் 3 திறந்திருக்கும்"), "காலை பத்து மணி முதல் மதியம் மூன்று மணி வரை திறந்திருக்கும்")
        self.assertNotIn(",", tts.clean("காலை 9 மணி - மாலை 5 மணி"))


class Dates(unittest.TestCase):
    T = datetime.date(2026, 12, 12)

    def f(self, t, ctx=""):
        return R4["fix_dates"](t, self.T, ctx)

    def test_range_keeps_its_month(self):      # Coimbatore RN-1024 / 1027 / 1032
        for t in ("கடந்த அக்டோபர் 23 முதல் 25-ஆம் தேதி வரை பெய்த மழை", "டிசம்பர் 4-ஆம் தேதி முதல் 6-ஆம் தேதி வரை சோதனை",
                  "ஜனவரி 15ம் தேதி முதல் 17ம் தேதி வரை இயங்காது"):
            self.assertEqual(self.f(t), t)

    def test_last_month(self):      # Namakkal RN-1113 / 1221
        self.assertEqual(self.f("கடந்த மாதம் 6ஆம் தேதி இரவு"), "கடந்த மாதம் நவம்பர் 6ஆம் தேதி இரவு")
        self.assertEqual(self.f("கடந்த மாதம், 14ல் திருமணத்துக்கு"), "கடந்த மாதம் நவம்பர் 14ஆம் தேதி திருமணத்துக்கு")

    def test_future_sentence_and_next_day(self):      # Coimbatore RN-1153
        a = self.f("ஆன்லைனில் 30ம் தேதி பிற்பகல் 3 மணிக்குள் டெண்டர் கோர வேண்டும்.")
        self.assertIn("டிசம்பர் 30", a)
        self.assertIn("டிசம்பர் 31", self.f("மறுநாள் 31ம் தேதி திறக்கப்படும்.", a))

    def test_past_sentence(self):
        self.assertIn("நவம்பர் 22", self.f("22-ஆம் தேதி நடைபெற்றது."))

    def test_short_month(self):      # Namakkal RN-1068
        self.assertEqual(R4["everyday"]("ஜன. 24-ஆம் தேதி ஜல்லிக்கட்டு"), "ஜனவரி 24-ஆம் தேதி ஜல்லிக்கட்டு")
        self.assertEqual(self.f("ஜன. 24-ஆம் தேதி ஜல்லிக்கட்டு"), "ஜன. 24-ஆம் தேதி ஜல்லிக்கட்டு")
        self.assertEqual(names.full_places("குமாரபாளையத்தில் ஜன. 24-ஆம் தேதி போட்டி"), "குமாரபாளையத்தில் ஜனவரி 24-ஆம் தேதி போட்டி")


class Everyday(unittest.TestCase):
    def test_endings_kept(self):
        e = R4["everyday"]
        self.assertEqual(e("இருசக்கர வாகனங்களை பறிமுதல்"), "டூவீலர்களை பறிமுதல்")
        self.assertEqual(e("காவல் நிலையத்தில் புகார்"), "போலீஸ் ஸ்டேஷனில் புகார்")
        self.assertEqual(e("பேருந்து நிலையத்துக்கு"), "பஸ் ஸ்டாண்டுக்கு")
        self.assertEqual(e("பேருந்து நிலையம்"), "பஸ் ஸ்டாண்ட்")
        self.assertEqual(e("பேருந்துகளில்"), "பஸ்களில்")
        self.assertEqual(e("காவலர்களை"), "போலீசாரை")
        self.assertEqual(e("திமுக ஆட்சியில்"), "திமுக ஆட்சியில்")
        for bad in ("ர்ங்", "ன்த்", "ட்ம்", "ர்ங்களை"):
            self.assertNotIn(bad, e("இருசக்கர வாகனங்களை காவல் நிலையத்தில் பேருந்து நிலையம்"))


class Phones(unittest.TestCase):
    def test_phone_clause_dropped(self):
        sp = R4["strip_phones"]
        self.assertEqual(sp("போலீசார் விசாரணை. தகவல் தெரிந்தால் 98765 43210 என்ற எண்ணில் தெரிவிக்கலாம்."), "போலீசார் விசாரணை.")
        self.assertEqual(sp("விவரங்களுக்கு, 0421-2241234, அழைக்கவும்."), "விவரங்களுக்கு, அழைக்கவும்.")
        self.assertEqual(sp("ரூ.9876543210 நிதி"), "ரூ.9876543210 நிதி")      # an amount, not a phone


class Roles(unittest.TestCase):
    def test_norm_keeps_written_script(self):
        n = load(ROOT / "research_free" / "run.py", {"_norm"})["_norm"]
        for t in ("எஸ்.பி.வேலுமணி, நத்தம் விஸ்வநாதன்", "எஸ்.ஐ.எச்.எஸ். காலனி பகுதிகளில்", "நாமக்கல் எஸ்.பி.கே. நகரில் விழா", "எஸ்.பி. யாதவ் கிரிஷ் அசோக்"):
            self.assertEqual(n({"reel_script": t}, "")["reel_script"], t)

    def test_voice_time_expansion(self):
        self.assertEqual(names.spoken("எஸ்.பி. யாதவ் கிரிஷ் அசோக் பேசினார்."), "காவல் கண்காணிப்பாளர் யாதவ் கிரிஷ் அசோக் பேசினார்.")
        self.assertEqual(names.spoken("எஸ்.பி.வேலுமணி"), "எஸ் பி வேலுமணி")
        self.assertEqual(names.spoken("எஸ்.ஐ.எச்.எஸ். காலனி"), "எஸ் ஐ எச் எஸ் காலனி")
        self.assertEqual(names.spoken("எஸ்.பி.கே. நகர்"), "எஸ் பி கே நகர்")
        self.assertNotIn("காவல் துணை கண்காணிப்பாளர்", names.spoken("மாநிலத் தலைவர் டி.எஸ்.பி. பிரபுராஜா"))

    def test_initial_with_vowel_sign_and_ending(self):
        self.assertEqual(names.spoken("ஹெச்.ராஜா"), "ஹெச் ராஜா")
        self.assertEqual(names.spoken("இ.பி.எஸ்.க்கு ஆதரவு"), "இ பி எஸ்க்கு ஆதரவு")
        self.assertEqual(names.spoken("இபிஎஸ்க்கு ஆதரவு"), "இ பி எஸ்க்கு ஆதரவு")

    def test_in_charge(self):
        self.assertIn("பொறுப்பு", names.full_places("டிஎஸ்பி (பொ) கண்ணன்"))
