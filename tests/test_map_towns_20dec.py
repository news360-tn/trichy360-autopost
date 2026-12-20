"""owner 20 Dec ("do all"): the place card's district map pins more towns (GeoNames, placed by the map's own projection); only names
long enough that they never match inside another place name (live360.town_of matches by substring), and every pin inside the map."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
M = json.loads((ROOT / "reel" / "assets" / "district_map.json").read_text(encoding="utf-8"))
NEW = {"உப்பிலியபுரம்", "குமரலிங்கம்", "இருகூர்", "வேட்டைக்காரன்புதூர்"}


class MapTowns20Dec(unittest.TestCase):
    def test_pins_inside_the_map(self):
        for t, (x, y) in M["towns"].items():
            self.assertTrue(0 <= x <= 260 and 0 <= y <= 260, t)

    def test_new_towns_are_long_names(self):
        for t in NEW & set(M["towns"]):
            self.assertGreaterEqual(len(t), 5, t)
        self.assertNotIn("தளி", M["towns"])      # too short: would match inside other words
        self.assertNotIn("அழகாபுரம்", M["towns"])      # GeoNames' Alagapuram is another place than Salem's

    def test_credit(self):
        if NEW & set(M["towns"]):
            self.assertIn("GeoNames", M["credit"])

    def test_town_found(self):
        import live360
        for t in NEW & set(M["towns"]):
            self.assertEqual(live360.town_of(f"{t}, {M['district_ta']} மாவட்டம்", M), t)


if __name__ == "__main__":
    unittest.main()
