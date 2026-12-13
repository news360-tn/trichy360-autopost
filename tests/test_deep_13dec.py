"""owner 13 Dec (deep check of the reels): 1) two outlets' copies of ONE news chosen in the same posting run went out together from
parallel jobs (Erode RN-695 / RN-696 47 s apart; Coimbatore's 11 Dec power cut twice at 00:41 / 00:42) - only the first goes now;
2) numbers the article gives in words or as a range held correct news for good (RN-1162 '100', RN-456 '10000', RN-767 '7, 8, 9')."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import post      # noqa: E402
import validate      # noqa: E402

CUT_A = {"story_id": "RN-1", "headline_ta": "இருகூர், சூலூரில் நாளை மின்தடை: காலை 10 – மதியம் 3 மணி வரை", "category": "மின் தடை",
         "published": "2026-12-10T18:26:00+05:30", "source": "https://a.com/1",
         "reel_script": "இருகூர், சூலூரில் நாளை மின்தடை. டிசம்பர் 11ஆம் தேதி காலை 10 மணி முதல் மதியம் 3 மணி வரை இருகூர், சூலூர், "
                        "ஒண்டிப்புதூர், பட்டணம் பகுதிகளில் மின்விநியோகம் இருக்காது."}
CUT_B = {"story_id": "RN-2", "headline_ta": "கோவையில் நாளை மின் தடை: இருகூர், சூலூர் உள்ளிட்ட பகுதிகளில் காலை 10 – மாலை 3 மணி வரை",
         "category": "மின் தடை", "published": "2026-12-10T19:00:00+05:30", "source": "https://b.com/2",
         "reel_script": "கோவையில் நாளை மின் தடை. இருகூர், சூலூர், ஒண்டிப்புதூர், பட்டணம் பகுதிகளில் டிசம்பர் 11ஆம் தேதி காலை 10 மணி முதல் "
                        "மாலை 3 மணி வரை மின்சாரம் இருக்காது."}
CUT_CANCEL = dict(CUT_B, story_id="RN-3", headline_ta="கோவையில் நாளை மின்தடை ரத்து: இருகூர், சூலூர்",
                  reel_script="கோவையில் நாளை அறிவிக்கப்பட்ட மின்தடை ரத்து செய்யப்பட்டது. இருகூர், சூலூர் பகுதிகளில் மின்விநியோகம் வழக்கம் போல் இருக்கும்.")
CUT_OTHER = {"story_id": "RN-4", "headline_ta": "பீளமேட்டில் நாளை மின்தடை: காலை 9 – மாலை 4", "category": "மின் தடை",
             "published": "2026-12-10T19:00:00+05:30", "source": "https://c.com/3",
             "reel_script": "பீளமேட்டில் நாளை மின்தடை. டிசம்பர் 11ஆம் தேதி பீளமேடு, ஹோப்ஸ் காலேஜ், சிட்ரா பகுதிகளில் காலை 9 முதல் மாலை 4 மணி வரை மின்சாரம் இருக்காது."}
CRIME_A = {"story_id": "RN-695", "headline_ta": "மது வாங்கப் பணம் தர மறுத்த தொழிலாளி அடித்துக் கொலை: இருவர் கைது", "source": "https://x.com/1",
           "published": "2026-12-12T08:00:00+05:30",
           "reel_script": "ஈரோட்டில் மது வாங்கப் பணம் தர மறுத்த தொழிலாளி அடித்துக் கொலை செய்யப்பட்டார். ஈரோடு கருங்கல்பாளையத்தைச் சேர்ந்த ரமேஷ் "
                          "என்பவரிடம் இருவர் மது வாங்க பணம் கேட்டனர். அவர் மறுத்ததால் அவரை அடித்துக் கொன்றனர். போலீசார் இருவரையும் கைது செய்தனர்."}
CRIME_B = {"story_id": "RN-696", "headline_ta": "மது குடிக்க பணம் தர மறுத்ததால் மாஜி மேலாளர் கொலை", "source": "https://y.com/2",
           "published": "2026-12-12T08:10:00+05:30",
           "reel_script": "ஈரோடு கருங்கல்பாளையத்தில் மது குடிக்க பணம் தர மறுத்த ரமேஷ் அடித்துக் கொலை செய்யப்பட்டார். இருவர் பணம் கேட்டு மறுத்ததால் "
                          "தாக்கினர். கருங்கல்பாளையம் போலீசார் இருவரையும் கைது செய்தனர்."}
OTHER = {"story_id": "RN-9", "headline_ta": "பொள்ளாச்சியில் பேருந்து மோதி முதியவர் பலி", "source": "https://z.com/9",
         "published": "2026-12-12T08:10:00+05:30",
         "reel_script": "பொள்ளாச்சி பேருந்து நிலையம் அருகே அரசுப் பேருந்து மோதி 70 வயது முதியவர் உயிரிழந்தார். மகாலிங்கபுரம் போலீசார் விசாரணை நடத்தி வருகின்றனர்."}


class SameNewsThisRun(unittest.TestCase):
    def setUp(self):
        self._rows = list(post.ALL_ROWS)
        post.ALL_ROWS[:] = [CUT_A, CUT_B, CUT_CANCEL, CUT_OTHER, CRIME_A, CRIME_B, OTHER]
        post._EVENT_DF = None

    def tearDown(self):
        post.ALL_ROWS[:] = self._rows
        post._EVENT_DF = None

    def test_same_power_cut_from_two_outlets_goes_once(self):
        self.assertTrue(post.same_news_this_run(CUT_A, CUT_B))

    def test_cancellation_and_other_areas_stay_apart(self):
        self.assertFalse(post.same_news_this_run(CUT_B, CUT_CANCEL))
        self.assertFalse(post.same_news_this_run(CUT_A, CUT_OTHER))

    def test_same_crime_from_two_outlets_goes_once(self):
        self.assertTrue(post.same_news_this_run(CRIME_A, CRIME_B))

    def test_different_news_both_go(self):
        self.assertFalse(post.same_news_this_run(CRIME_A, OTHER))
        self.assertFalse(post.same_news_this_run(CUT_A, OTHER))

    def test_same_source_rule_still_holds(self):
        a = dict(OTHER, story_id="RN-10")
        self.assertTrue(post.same_news_this_run(OTHER, a))
        self.assertFalse(post.same_news_this_run(OTHER, OTHER))


class NumbersInWordsAndRanges(unittest.TestCase):
    ART = ("7 முதல் 9ஆம் வகுப்பு மாணவர்களுக்கு போட்டி நடைபெற்றது. நூறு நாள் வேலை திட்டத்தில் பணியாற்றும் பெண்களுக்கு பத்தாயிரம் ரூபாய் "
           "உதவி வழங்கப்பட்டது. ஒரு குழுவில் 3 மற்றும் 6 பேர் இருந்தனர்.")

    def test_words_and_ranges_are_in_the_article(self):
        got = validate.article_number_extras(self.ART)
        for n in ("7", "8", "9", "100", "10000"):
            self.assertIn(n, got)
        self.assertNotIn("4", got)      # '3 மற்றும் 6' is two numbers, not a range
        self.assertNotIn("5", got)

    def test_posting_recheck_lifts_the_hold(self):
        for n in ("100", "10000", "8"):
            self.assertTrue(post._number_in_article(n, self.ART), n)
        self.assertFalse(post._number_in_article("250", self.ART))
        p = "numbers not found in the article: 100, 250"
        self.assertEqual(post._numbers_still_missing({"source": ""}, p), p)      # no article text: the note stands


if __name__ == "__main__":
    unittest.main()
