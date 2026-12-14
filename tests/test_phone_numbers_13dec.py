"""owner 13 Dec (Tirupur RN-717): phone numbers were read as amounts - now digit by digit, and kept out of the voice script"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "research_free"))
import tamilnum      # noqa: E402
import validate      # noqa: E402


class Phones13Dec(unittest.TestCase):
    def test_rn717_numbers_digit_by_digit(self):
        s = tamilnum.speak_numbers("மேலும் விவரங்களுக்கு 99521 83761, 95002 41971 ஆகிய எண்களில் தொடர்புகொள்ளலாம்.")
        self.assertNotIn("ஆயிரத்து", s)
        self.assertNotIn("தொண்ணூற்று", s)
        self.assertIn("ஒன்பது ஒன்பது ஐந்து இரண்டு ஒன்று, எட்டு மூன்று ஏழு ஆறு ஒன்று", s)

    def test_other_phone_forms(self):
        for t, want in (("9952183761", "ஒன்பது ஒன்பது ஐந்து இரண்டு ஒன்று எட்டு மூன்று ஏழு ஆறு ஒன்று"),
                        ("+91 99521 83761", "ஒன்பது ஒன்பது ஐந்து இரண்டு ஒன்று, எட்டு"),
                        ("0421-2241234", "பூஜ்ஜியம் நான்கு இரண்டு ஒன்று, இரண்டு இரண்டு நான்கு ஒன்று"),
                        ("1800 425 1234", "ஒன்று எட்டு பூஜ்ஜியம் பூஜ்ஜியம், நான்கு இரண்டு ஐந்து")):
            s = tamilnum.speak_numbers(f"எண் {t} அழைக்கலாம்.")
            self.assertIn(want, s, t)
            self.assertNotIn("ஆயிரத்து", s, t)

    def test_pin_code_digit_by_digit(self):
        self.assertIn("ஆறு நான்கு ஒன்று ஆறு பூஜ்ஜியம் மூன்று", tamilnum.speak_numbers("திருப்பூர் 641603 முகவரி."))

    def test_money_and_counts_unchanged(self):
        self.assertIn("அறுநூற்று ஐம்பது ரூபாய்", tamilnum.speak_numbers("தினசரி ஊதியம் ரூ.650 வழங்கப்படும்."))
        self.assertIn("ஐம்பதாயிரம்", tamilnum.speak_numbers("ரூ.150000 நிதி."))
        self.assertNotIn("பூஜ்ஜியம்", tamilnum.speak_numbers("ரூ.150000 நிதி."))
        self.assertIn("பதினோராயிரத்து அறுநூறு", tamilnum.speak_numbers("11,600 பேர்"))
        self.assertIn("ஆறு மணி", tamilnum.speak_numbers("காலை 6 மணி முதல்"))

    def test_vehicle_number_not_broken(self):
        s = tamilnum.speak_numbers("TN 39 AB 1234 என்ற வாகனம்")
        self.assertNotIn("பூஜ்ஜியம்", s)

    def test_validator_sends_phone_back(self):
        self.assertEqual(validate.phone_numbers("அழைக்க 99521 83761 எண்."), ["99521 83761"])
        self.assertEqual(validate.phone_numbers("ரூ.11,600 வழங்கப்படும். 2026 ஆண்டு."), [])
        rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
        self.assertIn("CONTACT NUMBERS ONLY IN THE CAPTION", rules)


if __name__ == "__main__":
    unittest.main()
