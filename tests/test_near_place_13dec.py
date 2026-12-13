"""owner 13 Dec (Salem 360 viewer comment): in 'X அருகே Y' the bigger place comes first"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
import validate as v      # noqa: E402

RANK = {"சேலம்": 3, "கோவை": 3, "ஆத்தூர்": 2, "பொள்ளாச்சி": 2, "தம்மம்பட்டி": 2, "கெங்கவல்லி": 2, "நெகமம்": 1, "காந்திபுர": 0}


class NearPlace13Dec(unittest.TestCase):
    def test_viewer_pair(self):
        self.assertTrue(v.near_problems("கெங்கவல்லி அருகே தம்மம்பட்டியில் விபத்து", RANK))
        self.assertFalse(v.near_problems("தம்மம்பட்டி அருகே கெங்கவல்லியில் விபத்து", RANK))

    def test_small_before_big(self):
        self.assertTrue(v.near_problems("நெகமம் அருகே பொள்ளாச்சியில் கொலை", RANK))
        self.assertTrue(v.near_problems("பொள்ளாச்சி அருகே கோவையில் விபத்து", RANK))
        self.assertTrue(v.near_problems("சின்னூர் அடுத்த ஆத்தூரில் விழா", RANK))

    def test_right_order_and_non_places(self):
        for s in ("பொள்ளாச்சி அருகே நெகமத்தில் கொலை", "கோவை அருகே பொள்ளாச்சியில்", "ஆத்தூர் அருகே சேலம் சாலையில் விபத்து",
                  "வீட்டின் அருகே பொள்ளாச்சி சாலையில்", "பள்ளி அருகே ஆத்தூரில்", "அடுத்த வாரம் கூட்டம்", "காந்திபுரம் அருகே பொள்ளாச்சி"):
            self.assertEqual(v.near_problems(s, RANK), [], s)

    def test_validator_and_rules(self):
        self.assertIn("near_problems(", (ROOT / "research_free" / "validate.py").read_text(encoding="utf-8"))
        self.assertIn("BIGGER PLACE FIRST", (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8"))
        self.assertIsInstance(v._place_rank(), dict)


if __name__ == "__main__":
    unittest.main()
