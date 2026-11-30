import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_preview import validate_story


class StoryValidationTests(unittest.TestCase):
    def setUp(self):
        self.story = {
            "headline": "மாதிரி தலைப்பு",
            "location": "திருச்சி, திருச்சி மாவட்டம்",
            "event_date": "2026-11-30",
            "source_name": "மாதிரி ஊடகம்",
            "source_url": "https://example.com/news",
            "tamil_proofread": True,
        }

    def test_valid_story(self):
        validate_story(self.story, today=date(2026, 11, 30))

    def test_missing_location_rejected(self):
        with self.assertRaisesRegex(ValueError, "location"):
            validate_story(dict(self.story, location=""), today=date(2026, 11, 30))

    def test_future_event_date_rejected(self):
        with self.assertRaisesRegex(ValueError, "future"):
            validate_story(dict(self.story, event_date="2026-12-01"), today=date(2026, 11, 30))

    def test_non_https_source_rejected(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            validate_story(dict(self.story, source_url="http://example.com/news"), today=date(2026, 11, 30))

    def test_unreviewed_tamil_rejected(self):
        with self.assertRaisesRegex(ValueError, "proofreading"):
            validate_story(dict(self.story, tamil_proofread=False), today=date(2026, 11, 30))

    def test_bad_date_rejected(self):
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            validate_story(dict(self.story, event_date="30-11-2026"), today=date(2026, 11, 30))


if __name__ == "__main__":
    unittest.main()
