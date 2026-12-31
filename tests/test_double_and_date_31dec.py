"""owner 31 Dec: one event of two papers posted twice (Namakkal, Karur, Tirupur, Trichy, Kallakurichi), and two dates side by side in a headline
(Tirupur RN-1246 'டிசம்பர் 30ஆம் தேதி (டிசம்பர் 31)')"""
import json
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import freshness  # noqa: E402
import post  # noqa: E402

D30, D31, J1 = date(2026, 12, 30), date(2026, 12, 31), date(2027, 1, 1)


class TwoDates(unittest.TestCase):
    def f(self, t, today=D31, written=D30):
        return post.fix_relative_days(t, written, today=today)

    def test_the_date_beside_the_word_is_kept(self):
        head = "அவிநாசி கோவிலில் இன்று (டிசம்பர் 31) திருவாசகம் முற்றோதல் நிகழ்ச்சி"
        self.assertEqual(self.f(head), head)      # true on the posting day
        self.assertEqual(self.f(head, J1), "அவிநாசி கோவிலில் டிசம்பர் 31ஆம் தேதி திருவாசகம் முற்றோதல் நிகழ்ச்சி")
        self.assertEqual(self.f("இன்று <b>டிசம்பர் 31</b>", J1), "<b>டிசம்பர் 31</b>")
        self.assertEqual(self.f("நாளை, ஜனவரி 1ஆம் தேதி, காலை 9 மணி", J1), "ஜனவரி 1ஆம் தேதி, காலை 9 மணி")
        self.assertEqual(self.f("நாளை (31ம் தேதி) முகாம்"), "31ம் தேதி முகாம்")
        self.assertEqual(self.f("இன்று (டிசம்பர் 31) முதல் ஜனவரி 5 வரை", J1), "டிசம்பர் 31 முதல் ஜனவரி 5 வரை")
        self.assertEqual(self.f("நேற்றிரவு (டிசம்பர் 30) விபத்து", J1), "டிசம்பர் 30ஆம் தேதி இரவு விபத்து")

    def test_a_word_without_its_own_date_is_dated_as_before(self):
        self.assertEqual(self.f("இன்று 31 பேர் கைது"), "டிசம்பர் 30ஆம் தேதி 31 பேர் கைது")
        self.assertEqual(self.f("இன்று ஜனவரி 20 வரை நீட்டிப்பு"), "டிசம்பர் 30ஆம் தேதி ஜனவரி 20 வரை நீட்டிப்பு")
        self.assertEqual(self.f("நேற்று முகாம்", D30), "நேற்று முகாம்")

    def test_the_other_day_words_count_from_the_writers_own_day(self):
        row = {"headline_ta": "இன்று (டிசம்பர் 31) முற்றோதல்", "reel_script": "இன்று காலை 7 மணிக்கு தொடங்குகிறது.", "caption": "", "slides_spec": "{}",
               "published": "2026-12-30T21:59:00+05:30"}
        filed = post.datetime(2026, 12, 31, 4, 46, tzinfo=post.IST)
        with mock.patch.object(post, "filed_at", lambda r: filed):
            self.assertEqual(post.day_base(row), D31)
            self.assertEqual(post.day_base(dict(row, headline_ta="முற்றோதல்")), D30)      # no pair: the day the report was published


CROWD = [f"{w} பகுதியில் {x} தொடர்பான கூட்டம் நடந்தது. அதிகாரிகள் பலர் கலந்து கொண்டனர்." for w, x in
         zip(("மேட்டூர்", "பவானி", "ஆத்தூர்", "லால்குடி", "அன்னூர்", "காங்கேயம்"), ("நூலகம்", "பூங்கா", "ஏரி", "சாலை", "பள்ளி", "சந்தை"))] * 4


class TwoPapers(unittest.TestCase):
    A = {"headline_ta": "கரூரில் 16 ஆண்டுகள் பணிபுரிந்தோருக்கு பதவி உயர்வு கோரி டாஸ்மாக் ஊழியர்கள் கருப்பு சட்டை அணிந்து ஆர்ப்பாட்டம்",
         "reel_script": "கரூரில் டாஸ்மாக் பணியாளர்கள் கருப்புச் சட்டை அணிந்து ஆர்ப்பாட்டம். கரூர் மாவட்ட டாஸ்மாக் மேலாளர் அலுவலகம் முன்பு இந்த வாயிற்கூட்ட "
                        "ஆர்ப்பாட்டம் நடைபெற்றது. 16 ஆண்டு கால கடைப் பணிக்கு சிறப்பு ஊதியத்துடன் பதவி உயர்வு வழங்க வேண்டும் என வலியுறுத்தினர். தகுதியுள்ள இளநிலை "
                        "உதவியாளர்கள் அனைவருக்கும் உதவியாளர் பதவி உயர்வு வழங்க கோரிக்கை வைத்தனர். சங்க நிர்வாகிகள் தர்மலிங்கம், ராஜகோபால், மாரீஸ்வரன் கலந்துகொண்டனர்."}
    B = {"headline_ta": "கரூரில் டாஸ்மாக் ஊழியர்கள் ஆர்ப்பாட்டம்: 16 ஆண்டு பணிக்கு பதவி உயர்வு உட்பட பல்வேறு கோரிக்கைகள் வலியுறுத்தல்",
         "reel_script": "கரூரில் 16 ஆண்டு பணிக்கு பதவி உயர்வு கோரி டாஸ்மாக் ஊழியர்கள் ஆர்ப்பாட்டம் செய்தனர். தொழிற்பேட்டை டாஸ்மாக் குடோன் முன் டிசம்பர் 30ஆம் தேதி "
                        "இந்த போராட்டம் நடைபெற்றது. கரூர் மாவட்ட டாஸ்மாக் நிரந்தர பணியாளர்கள் சங்கம் இதனை நடத்தியது. இளநிலை உதவியாளர்களுக்கு பதவி உயர்வு மற்றும் "
                        "காலிப்பணியிடங்களை நிரப்ப கோரினர். இதில் மாவட்ட தலைவர் தர்மலிங்கம் உட்பட பலர் பங்கேற்றனர்."}

    def copy(self, a, b, hours=3):
        return freshness.same_copy(a, b, freshness.event_df(CROWD + [a["reel_script"], b["reel_script"]]), hours)

    def test_one_protest_of_two_papers(self):
        self.assertTrue(self.copy(self.A, self.B))
        self.assertFalse(self.copy(self.A, self.B, hours=60))

    def test_the_same_amount_in_both_headlines(self):
        a = {"headline_ta": "பல்லடம் அருகே ரூ.33 கோடி நலத்திட்ட உதவிகள்: 2,067 பேருக்கு இலவச வீட்டுமனைப் பட்டா",
             "reel_script": "பல்லடம் அருகே நடந்த விழாவில் 33 கோடி ரூபாய் நலத்திட்ட உதவிகள் வழங்கப்பட்டன. 2,067 பயனாளிகளுக்கு இலவச வீட்டுமனைப் பட்டா வழங்கப்பட்டது. அமைச்சர் தலைமை தாங்கினார்."}
        b = {"headline_ta": "பல்லடத்தில் ரூ.33 கோடி நலத்திட்ட உதவிகள்: 35,000 போலீஸ் பணியிடங்கள் நிரப்பப்படும்",
             "reel_script": "பல்லடத்தில் நடந்த விழாவில் 33 கோடி ரூபாய் நலத்திட்ட உதவிகள் வழங்கப்பட்டன. காலியாக உள்ள 35,000 போலீஸ் பணியிடங்கள் நிரப்பப்படும் என அமைச்சர் பேசினார்."}
        self.assertTrue(self.copy(a, b))
        c = dict(b, headline_ta=b["headline_ta"].replace("33", "12"), reel_script=b["reel_script"].replace("33", "12"))
        self.assertFalse(self.copy(a, c))      # another amount: another ceremony

    def test_two_arrests_of_one_town_are_two_news(self):
        """'2 பேர்' in both headlines is no shared amount (Namakkal RN-924 / RN-952)"""
        a = {"headline_ta": "பரமத்தி வேலூர் அருகே மது விற்ற 2 பேர் கைது",
             "reel_script": "பரமத்தி வேலூர் அருகே சட்டவிரோத மது விற்பனையில் ஈடுபட்ட இரண்டு பேர் கைது செய்யப்பட்டனர். உதவி ஆய்வாளர் தலைமையிலான போலீசார் தீவிர சோதனையில் ஈடுபட்டனர். "
                            "அப்போது பாண்டமங்கலம் அருகே மது விற்பனை செய்வது கண்டுபிடிக்கப்பட்டது. 15 குவார்ட்டர் பாட்டில்களைப் பறிமுதல் செய்தனர்."}
        b = {"headline_ta": "பரமத்தி வேலூர் கிடங்கில் பணம் திருடிய 2 பேர் கைது",
             "reel_script": "பரமத்தி வேலூர் தேங்காய் கிடங்கில் வேலை பார்த்து வந்த இருவர் கல்லாப்பெட்டியில் இருந்த பணத்துடன் மாயமானார்கள். உரிமையாளர் கொடுத்த புகாரின் பேரில் கேமரா பதிவுகள் "
                            "ஆராயப்பட்டன. திருப்பத்தூர் மாவட்டத்தில் பதுங்கி இருந்த அவர்களை தனிப்படை பிடித்து நீதிமன்றத்தில் ஆஜர்படுத்தி சிறையில் அடைத்தது."}
        self.assertFalse(self.copy(a, b))

    def test_the_dead_mans_name_is_read_in_both_wordings(self):
        a = "விளக்கூர் கிராமத்தைச் சேர்ந்த சக்தி என்பவரின் மகன் தமிழரசன், என்பவர் உயிரிழந்துள்ளார். டிப்ளமோ படித்து வந்த இவர் சோகமாக இருந்து வந்ததாக கூறப்படுகிறது."
        b = "கள்ளக்குறிச்சியை அடுத்த விளக்கூர் கிராமத்தைச் சேர்ந்த ச.தமிழரசன் என்பவர் சென்னையில் வேலை செய்து வந்த நிலையில் உயிரிழந்தார். போலீசார் விசாரித்து வருகின்றனர்."
        self.assertTrue(freshness.same_event(a, b, freshness.event_df(CROWD + [a, b])))


class CorrectedText(unittest.TestCase):
    """Trichy RN-784 / RN-785: the filed headline said 31 December, the checked text 2 January; the double check must read the checked one"""
    AREAS = "பராமரிப்பு பணி காரணமாக காலை 10 மணி முதல் மதியம் 3 மணி வரை மின் விநியோகம் இருக்காது என மின்வாரியம் அறிவித்துள்ளது."

    def test_the_checked_text_is_compared(self):
        import tempfile
        page = post.PAGE
        row = {"story_id": "RN-99784", "post_to": post.LABEL[page], "headline_ta": "இன்று (டிசம்பர் 31) மின்தடை", "reel_script": self.AREAS, "caption": self.AREAS}
        good = {"headline_ta": "ஜனவரி 2-ம் தேதி மின்தடை", "reel_script": "ஜனவரி 2 " + self.AREAS, "caption": "ஜனவரி 2 " + self.AREAS}
        seen = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(post, "CACHE", Path(d)), \
                mock.patch.object(freshness, "same_cut_areas", lambda *a, **k: seen.append(a[3]) or "ஜனவரி 2" in a[3]):
            recent = [("2026-12-30T14:00:00+0000", "ஜனவரி 2 மின்தடை\n\n" + self.AREAS)]
            self.assertEqual(post.ig_duplicate(row, page, recent), "")
            (Path(d) / f"RN-99784_{page}_text.json").write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(post.ig_duplicate(row, page, recent))
        self.assertEqual(seen[-1], good["headline_ta"])
        self.assertEqual(row["headline_ta"], "இன்று (டிசம்பர் 31) மின்தடை")      # the row itself is not changed


class AgeOfAScheme(unittest.TestCase):
    def test_the_age_a_scheme_asks_for_stays(self):
        import names
        for s in ("2026 ஜனவரி 1 அன்று 58 வயது நிறைவடைந்திருக்க வேண்டும்.", "58 வயது நிறைவடைந்து, ஆண்டு வருமானம் ரூ.1.20 லட்சத்துக்குள் இருப்பவர்கள்.", "45 வயது கடந்தவர்களுக்கு பரிசோதனை."):
            self.assertEqual(names.ages(s), s)
        self.assertEqual(names.ages("40 வயது சுப்பிரமணி கைது."), "சுப்பிரமணி கைது.")      # a person's age is left out as before


class LeaderIsNoTown(unittest.TestCase):
    """Salem RN-1209: 'எடப்பாடி ஆலோசனை' is the leader's meeting about Perundurai (Erode), not news of the town Edappadi"""

    def test_the_man_and_the_town(self):
        import districtguard as g
        self.assertNotIn("எடப்பாடி", g.no_leaders("பெருந்துறை வேட்பாளர் யார்? எடப்பாடி ஆலோசனை"))
        for town in ("எடப்பாடி அருகே விபத்தில் வாலிபர் பலி", "எடப்பாடி நகராட்சி கூட்டத்தில் தீர்மானம்", "எடப்பாடியில் மழை"):
            self.assertIn("எடப்பாடி", g.no_leaders(town))


if __name__ == "__main__":
    unittest.main()
