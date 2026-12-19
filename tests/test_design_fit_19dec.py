"""Owner 19 Dec night: the design suits the news type - death news never gets a loud red design, crime / accident gets an urgent
one, camps / jobs a clear information one, the rest take turns among all; the picture shape still decides first."""
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
try:
    import reel4
except Exception:
    reel4 = None

ALL = ["A", "FULL", "FULLG", "D", "E", "PC", "ST"]


@unittest.skipIf(reel4 is None, "reel4 could not be imported")
class DesignFit(unittest.TestCase):
    def pick(self, cat, mini, pool=ALL, cfg=None):
        return reel4.fit_pool(list(pool), {"cat": cat, "mini": mini, "hook": [mini]}, cfg or {})

    def test_death_is_calm(self):
        got = self.pick("இரங்கல்", "முன்னாள் எம்எல்ஏ காலமானார்")
        self.assertTrue(got and set(got) <= {"D", "PC", "FULLG"}, got)

    def test_crime_is_urgent(self):
        got = self.pick("விபத்து", "பேருந்து விபத்தில் 5 பேர் காயம்")
        self.assertTrue(got and set(got) <= {"FULL", "ST", "E", "A"}, got)

    def test_rest_takes_all(self):
        self.assertEqual(self.pick("விளையாட்டு", "மாவட்ட கபடி போட்டி"), ALL)

    def test_shape_still_first(self):
        tall = [x for x in ALL if x not in reel4.WINDOW_DESIGNS]
        got = self.pick("இரங்கல்", "முன்னாள் எம்எல்ஏ காலமானார்", tall)
        self.assertTrue(got and set(got) <= set(tall), got)

    def test_switch_off_and_override(self):
        self.assertEqual(self.pick("விபத்து", "பேருந்து விபத்து", cfg={"design_fit": False}), ALL)
        self.assertEqual(self.pick("விபத்து", "பேருந்து விபத்து", cfg={"design_fit": {"serious": ["ST"]}}), ["ST"])

    def test_wired_into_rotation(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("pool = fit_pool(pool, spec, cfg)", src)


if __name__ == "__main__":
    unittest.main()
