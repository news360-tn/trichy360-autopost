"""owner 13 Dec: the same word was heard twice in reels - numbers were read "இரண்டு இரண்டு மணிக்கு" (2.02) and
"நான்கு நான்கு" (7.44). Hours/minutes and two-digit decimals are now read as whole numbers."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
sys.path.insert(0, str(ROOT / "research_free"))
import tamilnum as T  # noqa: E402


def doubled(s):
    w = s.split()
    return [a for a, b in zip(w, w[1:]) if a == b]


class VoiceNumbers(unittest.TestCase):
    def test_clock_minutes(self):
        self.assertEqual(T.speak_numbers("காலை 2.02 மணிக்கு"), "காலை இரண்டு மணி இரண்டு நிமிடத்துக்கு")
        self.assertEqual(T.speak_numbers("10.05 மணி"), "பத்து மணி ஐந்து நிமிடம்")
        self.assertEqual(T.speak_numbers("காலை 10.10 முதல்"), "காலை பத்து மணி பத்து நிமிடம் முதல்")

    def test_hour_and_half_unchanged(self):
        self.assertEqual(T.speak_numbers("காலை 10.30 மணி"), "காலை பத்தரை மணி")
        self.assertEqual(T.speak_numbers("மாலை 4.00 மணிக்கு"), "மாலை நான்கு மணிக்கு")

    def test_decimals(self):
        self.assertEqual(T.speak_numbers("7.44 கிலோமீட்டர்"), "ஏழு புள்ளி நாற்பத்து நான்கு கிலோமீட்டர்")
        self.assertEqual(T.speak_numbers("3.600 கிலோ"), "மூன்று புள்ளி ஆறு கிலோ")
        self.assertIn("அறுபத்து ஆறு லட்சத்து எண்பத்து எட்டாயிரம் ரூபாய்", T.speak_numbers("ரூ.66.88 லட்சம்"))      # owner 14 Dec: a decimal lakh is lakh + thousand
        self.assertEqual(T.speak_numbers("2.5 கோடி"), "இரண்டரை கோடி")

    def test_no_word_twice(self):
        for s in ["காலை 2.02 மணிக்கு", "7.44 கிலோமீட்டர்", "ரூ.66.88 லட்சம்", "3.600 கிலோ", "இரவு 11.11 மணியளவில்", "5.55 ஏக்கர்"]:
            self.assertEqual(doubled(T.speak_numbers(s)), [], s)

    def test_failed_try_never_keeps_old_line(self):
        src = (ROOT / "reel" / "reel4.py").read_text()
        self.assertIn("mp3.unlink(missing_ok=True)", src)


if __name__ == "__main__":
    unittest.main()
