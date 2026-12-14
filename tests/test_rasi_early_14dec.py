"""owner 14 Dec: the rasipalan can post from 05:30 with ONE outlet plus our own Swiss Ephemeris moon-transit source, and from 08:30 with our own data alone."""
import datetime as d
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "rasipalan"))
import rasi_sources as S      # noqa: E402

SRC = (ROOT / "rasipalan" / "rasi_daily.py").read_text(encoding="utf-8")


class OwnSource(unittest.TestCase):
    def test_twelve_rasis_with_real_text_for_any_day(self):
        for k in range(12):
            own = S.own_source({"moon_sign": k})
            self.assertEqual(list(own["rasis"]), S.RASI)
            self.assertTrue(all(len(t) >= 25 for t in own["rasis"].values()))
            self.assertEqual(own["name"], S.OWN_NAME)

    def test_chandrashtamam_rasi_gets_the_8th_house_text(self):
        for k in range(12):
            own = S.own_source({"moon_sign": k})
            self.assertIn("சந்திராஷ்டமம்", own["rasis"][S.RASI[(k - 7) % 12]])      # the moon is the 8th house from this rasi, as rasi_panchang computes
            self.assertEqual(sum("சந்திராஷ்டமம்" in t for t in own["rasis"].values()), 1)
            self.assertIn("உங்கள் ராசியிலேயே", own["rasis"][S.RASI[k]])

    def test_no_outlet_text_and_no_fear_words(self):
        for t in S._HOUSE.values():
            for bad in ("மரணம்", "விபத்து", "ஆபத்து", "சாபம்"):
                self.assertNotIn(bad, t)


class Timing(unittest.TestCase):
    def test_one_outlet_enough_from_05_30(self):
        self.assertIn('ONE_SOURCE_AT = os.environ.get("ONE_SOURCE_AT", "05:30")', SRC)
        self.assertIn('OWN_ONLY_AT = os.environ.get("OWN_ONLY_AT", "08:30")', SRC)
        self.assertIn("sources.own_source(p)", SRC)
        self.assertIn('GIVE_UP_AT = os.environ.get("GIVE_UP_AT", "09:00")', SRC)
        self.assertIn('MIN_SOURCES = int(os.environ.get("MIN_SOURCES", "2"))', SRC)


if __name__ == "__main__":
    unittest.main()
