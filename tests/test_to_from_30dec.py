"""30 Dec: Coimbatore RN-1647 'பொள்ளாச்சி அருகே கேரளாவுக்கு அதிக நீர் திறப்பு' was refused as Kerala news. 'to / from' another place is not where it happened;
'in' another place still is ('அருகே ... மூலனூரில்')."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import allnews  # noqa: E402
import districtguard as G  # noqa: E402

OWN = next(p for p in ("நாமக்கல்", "கரூர்", "சேலம்", "பெருந்துறை", "திருச்சி", "பல்லடம்", "பொள்ளாச்சி") if allnews.has_place(p))
SLUGS = tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",)))


def refused(head):
    return G.wrong_district({"headline_ta": head, "reel_script": head + ".", "source": "", "location": OWN, "caption": "", "slides_spec": "{}"}, SLUGS)


class ToAndFrom(unittest.TestCase):
    def test_to_or_from_another_place_is_our_news(self):
        for h in ("அருகே கேரளாவுக்கு அதிக நீர் திறப்பு: விவசாயிகள் வேதனை", "அருகே சென்னைக்கு சென்ற பஸ் கவிழ்ந்தது",
                  "அருகே சென்னையில் இருந்து வந்த லாரி கவிழ்ந்தது", "அருகே சென்னையிலிருந்து வந்த லாரி கவிழ்ந்தது"):
            self.assertEqual(refused(OWN + " " + h), "", h)

    def test_in_another_place_is_not(self):
        for h in ("அருகே சென்னையில் லாரி கவிழ்ந்தது", "அருகே மதுரையில் ஒருவர் கைது"):
            self.assertIn("in another district", refused(OWN + " " + h), h)


if __name__ == "__main__":
    unittest.main()
