"""owner 12 Dec: no topic weight below 0 when news is picked or scored (education was -0.50 on Coimbatore 360)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
import learned      # noqa: E402

DATA = {"topic_weight": {"education": -0.5, "crime": 1.1}, "topic_n": {"education": 20, "crime": 20},
        "engine": {"ready": True, "reels": 0, "topic": {"education": [-0.6, 20], "crime": [0.8, 20]}}}


class TopicFloor12Dec(unittest.TestCase):
    def test_boost(self):
        with mock.patch.object(learned, "load", return_value=DATA), mock.patch.object(learned, "topic", side_effect=lambda h: h):
            self.assertEqual(learned.boost("education"), 0.0)
            self.assertEqual(learned.boost("crime"), 1.1)

    def test_reach_weight(self):
        if not hasattr(learned, "reach_weight"):
            self.skipTest("no reach_weight here")
        with mock.patch.object(learned, "topic", side_effect=lambda h: h):
            self.assertEqual(learned.reach_weight("education", DATA)[0], 0.0)
            self.assertEqual(learned.reach_weight("crime", DATA)[0], 1.1)

    def test_engine(self):
        with mock.patch.object(learned, "topic", side_effect=lambda h: h.split()[0]):
            s, why = learned.engine_score("education news", DATA)
            self.assertGreaterEqual(s, 0.0, why)
            self.assertGreater(learned.engine_score("crime news", DATA)[0], 0.5)


if __name__ == "__main__":
    unittest.main()
