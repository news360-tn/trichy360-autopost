"""owner 28 Nov: NEWS CAMPAIGNS added in the News360 Backend - a sponsor's ad in the bottom space of news reels. They are a second
source for poster/promo.py (the backend's store): chosen pages, start and end date, on every news / a number a day / a number in
total, on normal / priority / all news. A sample reel is made first; only an APPROVED campaign reaches a posted reel.
The same test file is in all 7 page repositories."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import promo      # noqa: E402

DAY = "2026-11-28"


def camp(**kw):
    return dict({"id": "CP-1", "brand": "Sri Lakshmi Silks", "title": "விற்பனை", "message": "ஈரோடு", "pages": "erode,salem", "start": "2026-11-20", "end": "2026-12-05",
                 "per_day": "all", "total": "", "news": "mixed", "status": "approved", "_src": "backend"}, **kw)


class ChoosingTheCampaign(unittest.TestCase):
    def test_only_approved_on_its_pages_and_dates(self):
        self.assertEqual(promo.choose([camp()], {}, "erode", DAY)["id"], "CP-1")
        self.assertIsNone(promo.choose([camp()], {}, "karur", DAY))      # not one of its pages
        self.assertIsNone(promo.choose([camp(start="2026-11-29")], {}, "erode", DAY))      # not started
        self.assertIsNone(promo.choose([camp(end="2026-11-27")], {}, "erode", DAY))      # over
        for st in ("sample_needed", "sample_ready", "changes", "rejected", "paused"):      # the sample is not approved: never on a posted reel
            self.assertIsNone(promo.choose([camp(status=st)], {}, "erode", DAY), st)

    def test_a_number_of_news_a_day(self):
        c = camp(per_day="2")
        self.assertIsNotNone(promo.choose([c], {"CP-1|erode|" + DAY: 1}, "erode", DAY))
        self.assertIsNone(promo.choose([c], {"CP-1|erode|" + DAY: 2}, "erode", DAY))
        self.assertIsNotNone(promo.choose([c], {"CP-1|erode|" + DAY: 2}, "salem", DAY))      # each page has its own count
        self.assertIsNotNone(promo.choose([c], {"CP-1|erode|2026-11-27": 2}, "erode", DAY))      # a new day starts again

    def test_a_number_of_news_in_total(self):
        c = camp(total="50")
        self.assertIsNotNone(promo.choose([c], {"CP-1|total": 49}, "erode", DAY))
        self.assertIsNone(promo.choose([c], {"CP-1|total": 50}, "erode", DAY))
        self.assertIsNone(promo.choose([c], {"CP-1|total": 50}, "salem", DAY))      # the total is for all its pages together

    def test_normal_priority_or_mixed_news(self):
        for kind, urgent, normal in (("mixed", True, True), ("normal", False, True), ("priority", True, False)):
            c = camp(news=kind)
            self.assertEqual(promo.choose([c], {}, "erode", DAY, True) is not None, urgent, kind)
            self.assertEqual(promo.choose([c], {}, "erode", DAY, False) is not None, normal, kind)
            self.assertIsNotNone(promo.choose([c], {}, "erode", DAY, None), kind)      # the kind of news is unknown: the ad still goes
            self.assertIsNotNone(promo.choose([c], {}, "erode", DAY), kind)      # callers that do not say (the old way) are unchanged

    def test_a_full_campaign_gives_way_to_the_next(self):
        rows = [camp(id="CP-1", per_day="1"), camp(id="CP-2")]
        self.assertEqual(promo.choose(rows, {"CP-1|erode|" + DAY: 1}, "erode", DAY)["id"], "CP-2")

    def test_safe_bool(self):
        self.assertIs(promo.safe_bool(lambda r: 1, {}), True)
        self.assertIs(promo.safe_bool(lambda r: "", {}), False)
        self.assertIsNone(promo.safe_bool(lambda r: 1 / 0, {}))


class TheWiring(unittest.TestCase):
    def test_the_ad_starts_at_the_fifth_second_never_at_the_start_of_the_video(self):      # owner 29 Nov
        reel = (ROOT / "reel" / "promo360.py").read_text(encoding="utf-8")
        self.assertIn("t>=5&&t<e", reel)
        self.assertIn("cl((t-5)/0.4)", reel)
        self.assertNotIn("t>=3", reel)
        sample = (ROOT / "poster" / "promo.py").read_text(encoding="utf-8")
        self.assertIn("enable='between(t,5,{end:.2f})'", sample)      # the sample shows it exactly as the posted reels will
        self.assertNotIn("between(t,3,", sample)

    def test_the_caption_still_says_it_is_an_ad(self):
        self.assertIn("🤝 Sponsored: Sri Lakshmi Silks", promo.with_line("தலைப்பு\nசெய்தி", camp()))


if __name__ == "__main__":
    unittest.main()
