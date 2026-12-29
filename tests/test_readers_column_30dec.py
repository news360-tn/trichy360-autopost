"""30 Dec: the readers' question-and-answer column of Dinamalar ('அந்துமணி பதில்கள்') was written and posted as news (Trichy RN-754, Karur RN-836)"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import reviews  # noqa: E402

TEXT = """பா.முகில், திருச்சி:
* தமிழகத்தில், 40,000 பேருக்கு வேலைவாய்ப்பு அளிக்கும் முதலீட்டுக்கு, அமைச்சரவை ஒப்புதல் வழங்கி உள்ளதே?
* நல்ல விஷயம்; முதலீடுகள் பெருக வாழ்த்துவோம்!
கி.பாலா, ராமநாதபுரம்:
* எம்.எல்.ஏ.,க்களுக்கு அரசு கார்கள் வழங்கியுள்ளதே?
"""


class ReadersColumn(unittest.TestCase):
    def test_by_address(self):
        for u in ("https://www.dinamalar.com/news/tamil-nadu-news/the-answers-of-the-hour/4416021",
                  "https://www.dinamalar.com/news/tamil-nadu-news/ram-setu-land-bridge-may-bharathis-dream-come-true-antumanis-answers/4416198",
                  "https://www.dinamalar.com/news/tamil-nadu-news/gooniks-world-record-to-be-narrowed-down-and-shamed-answers/4405828",
                  "https://www.dinamalar.com/news/premium-news/70-year-old-but-udhayanidhi-is-the-leader-of-the-youth-answers/4393097"):
            self.assertTrue(reviews.why("தமிழகத்தில் முதலீட்டுக்கு ஒப்புதல்", u), u)

    def test_by_title_and_text(self):
        self.assertTrue(reviews.why("அந்துமணி பதில்கள் – 30.12.2026"))
        self.assertTrue(reviews.why("முதலீட்டு விழா", "https://example.org/a", TEXT))

    def test_news_stays(self):
        self.assertEqual(reviews.why("வினாடி வினா போட்டி: மாணவர்கள் அசத்தல்",
                                     "https://www.dinamalar.com/news/tamil-nadu-district-news-coimbatore/dinamalar-degree-quiz-competition-students-stun-with-lightning-fast-answers/4381591"), "")
        self.assertEqual(reviews.why("கேள்விகளுக்கு பதில் அளித்தார் அமைச்சர்", "https://example.org/minister-answers-questions/1",
                                     "திருச்சி: அமைச்சர் நேரு, திருச்சியில் நேற்று பேட்டி அளித்தார்.\nஅவர் கூறியதாவது:\nபணிகள் விரைவில் முடியும்."), "")


if __name__ == "__main__":
    unittest.main()
