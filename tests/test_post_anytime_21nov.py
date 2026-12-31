"""owner 27 Nov: 06:00-22:00 IST every news posts as soon as it is ready; 22:00-06:00 only urgent news (an upcoming power cut, or a topic
whose reels on this page often pass 10,000 views). Was (21 Nov): any time from 04:00, nothing at all 00:00-04:00."""
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import post      # noqa: E402
import learned      # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
ROW = {"story_id": "RN-1", "headline_ta": "சாலை சீரமைப்பு", "headline_en": "road work", "category": "civic"}
CUT = {"story_id": "RN-2", "headline_ta": "நாளை மின் தடை", "headline_en": "power cut tomorrow", "category": "மின் தடை"}


def at(h, m=0):
    return datetime(2026, 11, 21, h, m, tzinfo=IST)


class PostingHours(unittest.TestCase):
    def setUp(self):
        self.p = mock.patch.object(learned, "load", return_value={"urgent_topics": []})
        self.p.start()
        self.c = mock.patch.dict(post.CONFIG, {"prime_time": json.loads((ROOT / "tests" / "data" / "prime_time_10dec.json").read_text(encoding="utf-8"))})      # owner 12 Dec: frozen 10 Dec rules
        self.c.start()

    def tearDown(self):
        self.p.stop()
        self.c.stop()

    def test_settings(self):
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        cfg["prime_time"] = json.loads((ROOT / "tests" / "data" / "prime_time_10dec.json").read_text(encoding="utf-8"))      # owner 12 Dec: frozen 10 Dec copy
        self.assertEqual(cfg["prime_time"]["windows"], [["06:00", "12:00"], ["14:00", "22:00"]])      # owner 10 Dec: 12:00-14:00 is the weakest block - urgent news only
        self.assertEqual(cfg["prime_time"]["quiet_ist"], [])
        self.assertEqual(cfg["prime_time"]["immediate"], "priority")
        self.assertEqual(cfg["posting"]["spacing_min"], 15)      # owner 31 Dec, night

    def test_any_time_from_6_to_22(self):
        for h, m in ((6, 0), (7, 30), (11, 59), (14, 0), (15, 59), (16, 0), (21, 30), (21, 59)):
            self.assertEqual(post.prime_wait(ROW, at(h, m)), "", (h, m))
        for h, m in ((12, 0), (13, 0), (13, 59)):      # owner 10 Dec: 12:00-14:00 only urgent news; a normal one is made ready and waits
            self.assertTrue(post.prime_wait(ROW, at(h, m)).startswith("pause: "), (h, m))
            self.assertEqual(post.prime_wait(CUT, at(h, m)), "", (h, m))      # an upcoming power cut posts at once

    def test_only_urgent_news_at_night(self):
        with mock.patch.object(post, "age_hours", return_value=30):      # even a news that waited long
            for h, m in ((22, 0), (23, 30), (0, 30), (3, 0), (5, 59)):
                self.assertIn("night", post.prime_wait(ROW, at(h, m)), (h, m))
                self.assertEqual(post.prime_wait(CUT, at(h, m)), "", (h, m))      # an upcoming power cut posts at once

    def test_10k_topic_is_urgent(self):
        with mock.patch.object(learned, "load", return_value={"urgent_topics": ["civic"]}):
            self.assertTrue(post.is_priority_news(ROW))      # 'சாலை' = civic
            self.assertEqual(post.prime_wait(ROW, at(2)), "")
        self.assertFalse(post.is_priority_news(ROW))
        self.assertTrue(post.is_priority_news(CUT))


if __name__ == "__main__":
    unittest.main()
