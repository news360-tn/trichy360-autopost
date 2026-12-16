"""owner 16 Dec (legal compliance audit): nobody is called guilty before a court verdict, no private phone numbers in crime news, no
suicide method, the legal line in the caption (presumption of innocence / appeal / Tele-MANAS 14416), and identity protection for adult
sexual-offence victims (BNS s.72) and children in crime news (JJ Act s.74). Same file on all 7 pages."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import known_issues  # noqa: E402
import legal  # noqa: E402
import pocso  # noqa: E402
import post  # noqa: E402


def ids(story):
    return [i for i, _ in known_issues.problems(story)]


class GuiltWords(unittest.TestCase):
    def test_arrested_person_called_guilty_is_caught(self):
        for w in ("குற்றவாளி", "குற்றவாளிகள்", "கொலையாளி", "திருடன்", "கொள்ளையர்கள்", "மோசடிக்காரர்"):
            self.assertIn("guilt_word_before_verdict", ids({"headline_ta": f"நகரில் {w} கைது", "reel_script": "போலீசார் கைது செய்தனர்."}), w)

    def test_in_the_voice_cards_and_caption_too(self):
        self.assertIn("guilt_word_before_verdict", ids({"headline_ta": "நகரில் ஒருவர் கைது", "reel_script": "கொலையாளியை போலீசார் பிடித்தனர்."}))
        self.assertIn("guilt_word_before_verdict", ids({"headline_ta": "நகரில் ஒருவர் கைது", "caption": "திருடன் சிக்கினான்"}))
        self.assertIn("guilt_word_before_verdict", ids({"headline_ta": "x", "slides_spec": {"slides": [{"lines": ["கொள்ளையன் கைது"]}]}}))

    def test_the_presumption_sentence_itself_is_fine(self):
        s = {"headline_ta": "நகரில் ஒருவர் கைது", "caption": legal.PRESUMPTION_TA}
        self.assertNotIn("guilt_word_before_verdict", ids(s))
        self.assertNotIn("guilt_word_before_verdict", ids({"headline_ta": "x", "caption": post.NOT_GUILTY}))

    def test_a_court_verdict_allows_the_word(self):
        self.assertNotIn("guilt_word_before_verdict",
                         ids({"headline_ta": "கொலை வழக்கில் குற்றவாளிக்கு ஆயுள் தண்டனை", "reel_script": "நீதிமன்றம் ஆயுள் தண்டனை விதித்தது."}))
        self.assertNotIn("guilt_word_before_verdict", ids({"headline_ta": "குற்றவாளி என நீதிமன்றம் தீர்ப்பு", "reel_script": "x"}))

    def test_ordinary_words_are_not_caught(self):
        self.assertNotIn("guilt_word_before_verdict",
                         ids({"headline_ta": "நகரில் பைக் திருட்டு: ஒருவர் கைது", "reel_script": "பைக் திருடியதாக ஒருவர் கைது செய்யப்பட்டார்."}))


class PrivatePhone(unittest.TestCase):
    def test_mobile_in_a_crime_caption_is_caught(self):
        for n in ("9876543210", "98765 43210", "+91 9876543210"):
            self.assertIn("private_phone_in_crime", ids({"headline_ta": "நகரில் விபத்து: இருவர் உயிரிழப்பு", "caption": f"தொடர்புக்கு {n}"}), n)

    def test_helplines_and_other_news_are_fine(self):
        self.assertNotIn("private_phone_in_crime", ids({"headline_ta": "நகரில் விபத்து", "caption": "அவசர உதவிக்கு 108, இணைய மோசடிக்கு 1930"}))
        self.assertNotIn("private_phone_in_crime", ids({"headline_ta": "வேலைவாய்ப்பு முகாம்", "caption": "விவரங்களுக்கு 9876543210"}))
        self.assertNotIn("private_phone_in_crime", ids({"headline_ta": "சிறுவன் மாயம்: கண்டால் தகவல் தரவும்", "caption": "தொடர்புக்கு 9876543210"}))


class SuicideMethod(unittest.TestCase):
    def test_method_is_caught(self):
        for m in ("தூக்கிட்டு", "விஷம் குடித்து", "பூச்சிக்கொல்லி மருந்தை குடித்து", "ரயில் முன் பாய்ந்து"):
            self.assertIn("suicide_method", ids({"headline_ta": "நகரில் இளைஞர் தற்கொலை", "reel_script": f"இளைஞர் {m} தற்கொலை செய்து கொண்டார்."}), m)

    def test_a_protest_attempt_and_plain_death_are_fine(self):
        self.assertNotIn("suicide_method", ids({"headline_ta": "ஆட்சியர் அலுவலகத்தில் தீக்குளிக்க முயற்சி", "reel_script": "போலீசார் தடுத்தனர்."}))
        self.assertNotIn("suicide_method", ids({"headline_ta": "நகரில் இளைஞர் தற்கொலை", "reel_script": "இளைஞர் உயிரிழந்தார். போலீசார் விசாரணை."}))


ROW = {"story_id": "RN-T", "headline_en": "x", "location": "Town", "post_to": "", "source": "https://www.dinamalar.com/news/x"}


class CaptionLine(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(post.CONFIG, {"keywords": False, "legal_caption_line": True})
        p.start()
        self.addCleanup(p.stop)

    def cap(self, head, caption, **kw):
        return post.final_caption(dict(ROW, headline_ta=head, caption=caption, **kw))

    def test_crime_caption_says_presumed_innocent_above_the_hashtags(self):
        c = self.cap("நகரில் நகை திருட்டு: ஒருவர் கைது", "💍 நகரில் நகை திருட்டு: ஒருவர் கைது\n\nபோலீசார் விசாரணை.\n#Crime")
        self.assertIn(legal.PRESUMPTION_TA, c)
        self.assertLess(c.find(legal.PRESUMPTION_TA), c.find("#"))
        self.assertEqual(c.count(legal.PRESUMPTION_TA), 1)

    def test_court_verdict_gets_the_appeal_line(self):
        c = self.cap("கொலை வழக்கில் ஒருவருக்கு ஆயுள் தண்டனை", "⚖️ கொலை வழக்கில் ஆயுள் தண்டனை\n#Court")
        self.assertIn(legal.COURT_TA, c)
        self.assertNotIn(legal.PRESUMPTION_TA, c)

    def test_suicide_gets_the_helpline(self):
        c = self.cap("நகரில் இளைஞர் தற்கொலை", "நகரில் இளைஞர் உயிரிழந்தார்\n#News")
        self.assertIn("14416", c)

    def test_ordinary_news_gets_no_legal_line(self):
        c = self.cap("பள்ளியில் புதிய கட்டடம் திறப்பு", "🏫 பள்ளியில் புதிய கட்டடம் திறப்பு\n#School")
        self.assertNotIn("⚖️", c)
        self.assertNotIn("14416", c)

    def test_switch_off_in_config(self):
        with mock.patch.dict(post.CONFIG, {"legal_caption_line": False}):
            self.assertNotIn(legal.PRESUMPTION_TA, self.cap("நகரில் ஒருவர் கைது", "நகரில் ஒருவர் கைது\n#Crime"))

    def test_a_too_long_caption_keeps_the_legal_line(self):
        long = "நகரில் ஒருவர் கைது\n\n" + "போலீசார் விசாரணை நடத்தி வருகின்றனர். " * 120 + "\n#Crime"
        c = self.cap("நகரில் ஒருவர் கைது", long)
        self.assertLessEqual(post.ig_len(c), post.CAPTION_LIMIT)
        self.assertIn(legal.PRESUMPTION_TA, c)

    def test_a_too_long_suicide_caption_keeps_the_helpline(self):
        long = "நகரில் இளைஞர் உயிரிழந்தார்\n\n" + "போலீசார் விசாரணை நடத்தி வருகின்றனர். " * 120 + "\n#News"
        c = self.cap("நகரில் இளைஞர் தற்கொலை", long)
        self.assertLessEqual(post.ig_len(c), post.CAPTION_LIMIT)
        self.assertIn(legal.SUICIDE_HELP_TA, c)


class AiLabel(unittest.TestCase):
    """owner 16 Dec: the visible AI line is on - only for a story whose pictures the AI made; YouTube declares synthetic media"""
    def setUp(self):
        p = mock.patch.dict(post.CONFIG, {"keywords": False, "ai_label": True})
        p.start()
        self.addCleanup(p.stop)

    def test_ai_pictures_get_the_ai_line_above_the_hashtags(self):
        c = post.final_caption(dict(ROW, headline_ta="பள்ளியில் விழா", caption="🏫 பள்ளியில் விழா\n#School",
                                    images='["https://cdn.example/a.jpg#ai"]'))
        self.assertIn(post.AI_LINE, c)
        self.assertLess(c.find(post.AI_LINE), c.find("#"))

    def test_no_ai_picture_no_ai_line(self):
        c = post.final_caption(dict(ROW, headline_ta="பள்ளியில் விழா", caption="🏫 பள்ளியில் விழா\n#School", images='["https://cdn.example/a.jpg"]'))
        self.assertNotIn(post.AI_LINE, c)

    def test_the_page_config_has_it_on(self):
        import json
        self.assertTrue(json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8")).get("ai_label"))

    def test_a_too_long_caption_keeps_the_ai_line(self):
        long = "பள்ளியில் விழா\n\n" + "மாணவர்கள் பங்கேற்றனர். " * 160 + "\n#School"
        c = post.final_caption(dict(ROW, headline_ta="பள்ளியில் விழா", caption=long, images='["https://cdn.example/a.jpg#ai"]'))
        self.assertLessEqual(post.ig_len(c), post.CAPTION_LIMIT)
        self.assertIn(post.AI_LINE, c)

    def test_youtube_declares_synthetic_media(self):
        src = (ROOT / "poster" / "ytupload.py").read_text(encoding="utf-8")
        self.assertIn('"containsSyntheticMedia": SYNTHETIC[0]', src)
        import ytupload
        self.assertTrue(ytupload.SYNTHETIC[0])


class IdentityProtection(unittest.TestCase):
    def test_adult_sexual_offence_victim_place_is_held(self):
        d = {"tamil_headline": "பெண் பாலியல் வன்கொடுமை: இளைஞர் கைது", "reel_script": "நகர் அருகே உள்ள கிராமத்தில் பெண் பாலியல் வன்கொடுமை.",
             "caption": "x"}
        p = pocso.problems(d)
        self.assertTrue(any(x.startswith("Sexual-offence news") for x in p), p)

    def test_child_in_crime_news_with_school_is_held(self):
        d = {"tamil_headline": "சிறுவன் தாக்குதல்: இருவர் கைது", "reel_script": "கிராமத்தைச் சேர்ந்த சிறுவன் தாக்கப்பட்டார்.", "caption": "x"}
        p = pocso.problems(d)
        self.assertTrue(any(x.startswith("Child-in-crime news") for x in p), p)

    def test_town_only_is_fine(self):
        d = {"tamil_headline": "நகரில் சிறுவன் தாக்குதல்: இருவர் கைது", "reel_script": "நகரில் சிறுவன் தாக்கப்பட்டார். இருவரை போலீசார் கைது செய்தனர்.",
             "caption": "x", "location": "Town"}
        self.assertEqual(pocso.problems(d), [])

    def test_child_news_without_a_crime_is_not_touched(self):
        d = {"tamil_headline": "கிராமப் பள்ளி மாணவி மாநில அளவில் முதலிடம்", "reel_script": "கிராமத்து மாணவி சாதனை.", "caption": "x"}
        self.assertEqual(pocso.problems(d), [])


if __name__ == "__main__":
    unittest.main()
