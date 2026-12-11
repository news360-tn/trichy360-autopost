"""owner 22 Nov (viewer comment): never நாளை alone - the date goes with it, in the voice, headline, screen lines and caption."""
import datetime
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
import daydate as D      # noqa: E402

T = datetime.date(2026, 11, 22)


class DayDate(unittest.TestCase):
    def test_voice_gets_the_date(self):
        self.assertEqual(D.spoken("பொள்ளாச்சியில் நாளை காலை 9 மணி முதல் மின்தடை.", T),
                         "பொள்ளாச்சியில் நாளை, நவம்பர் 23ஆம் தேதி, காலை 9 மணி முதல் மின்தடை.")

    def test_no_comma_before_full_stop(self):
        self.assertEqual(D.spoken("மின்தடை நாளை.", T), "மின்தடை நாளை, நவம்பர் 23ஆம் தேதி.")

    def test_day_after_tomorrow(self):
        self.assertEqual(D.written("நாளை மறுநாள் விடுமுறை", T), "நாளை மறுநாள் (நவம்பர் 24) விடுமுறை")

    def test_month_end(self):
        self.assertEqual(D.written("நாளை கூட்டம்", datetime.date(2026, 11, 30)), "நாளை (டிசம்பர் 1) கூட்டம்")

    def test_already_dated_left_alone(self):
        for s in ["நாளை (நவம்பர் 23) மின்தடை", "நாளை 23ஆம் தேதி கூட்டம்", "நாளை (23.11.2026) மின்தடை", "நவ.23 நாளை மின்தடை"]:
            self.assertEqual(D.written(s, T), s)
            self.assertEqual(D.spoken(s, T), s)

    def test_clock_time_is_not_a_date(self):
        self.assertIn("(நவம்பர் 23)", D.written("நாளை காலை 10 மணி", T))

    def test_other_words_untouched(self):
        for s in ["நாளைய வானிலை", "நாளைக்கு விடுமுறை", "இன்று மின்தடை"]:
            self.assertEqual(D.written(s, T), s)

    def test_screen_line_keeps_its_limit(self):
        self.assertEqual(D.screen("சூலூரில் நாளை மின்தடை", T, 40), "சூலூரில் நாளை (நவ.23) மின்தடை")
        s = D.screen("நாளை மறுநாள் பள்ளிகளுக்கு விடுமுறை.", T, 40)
        self.assertEqual(s, "நவ.24 பள்ளிகளுக்கு விடுமுறை.")
        self.assertLessEqual(len(D.screen("ஆனைமலை, வால்பாறை பகுதிகளில் நாளை மின்தடை அறிவிப்பு", T, 40)), 60)

    def test_whole_draft(self):
        d = {"reel_script": "நாளை காலை 9 மணி முதல் மின்தடை.", "tamil_headline": "சூலூரில் நாளை மின்தடை", "caption": "⚡ சூலூரில் நாளை மின்தடை",
             "slides_spec": {"hl1": "சூலூர்: நாளை மின்தடை", "hl2": "காலை 9 - மாலை 5", "slides": [{"title": "நாளை", "lines": ["நாளை காலை 9 மணி"]}]}}
        D.add_dates(d, T)
        self.assertIn("நவம்பர் 23ஆம் தேதி", d["reel_script"])
        self.assertIn("(நவம்பர் 23)", d["tamil_headline"])
        self.assertIn("(நவம்பர் 23)", d["caption"])
        self.assertIn("நவ.23", d["slides_spec"]["hl1"])
        self.assertIn("நவ.23", d["slides_spec"]["slides"][0]["lines"][0])
        self.assertLessEqual(len(d["slides_spec"]["hl1"]), 40)

    def test_misspelt_tomorrow(self):
        """30 Nov: Salem RN-3 (held, never posted) said 'நாலை காலை 9 – மாலை 4 வரை' on screen - and got no date"""
        d = D.add_dates({"slides_spec": {"hl2": "நாலை காலை 9 – மாலை 4 வரை", "slides": [{"title": "நாலை", "lines": ["நாலை மின்தடை"]}]},
                         "reel_script": "நாலை காலை 9 மணி. நாலை எண்ணினார்."}, T)
        self.assertNotIn("நாலை", d["slides_spec"]["hl2"])
        self.assertIn("நவ.23", d["slides_spec"]["hl2"])
        self.assertIn("நாளை, நவம்பர் 23ஆம் தேதி", d["reel_script"])
        self.assertIn("நாலை எண்ணினார்", d["reel_script"])      # a real word (நாலு = four) stays

    def test_day_after_tomorrow_of_yesterdays_paper(self):
        """1 Dec: printed 30 Nov 'நாளை மறுதினம் (டிச.2)', written on 1 Dec - the voice said 'நாளை மறுதினம், டிசம்பர் 3ஆம் தேதி' (Kovai RN-476 went out so)"""
        day = datetime.date(2026, 12, 1)
        art = {"title": "நாளை மறுதினம் (டிச.2) மின்தடை", "published": "2026-11-30T18:52:02+05:30", "text": "காலை 9:00 மணி – மதியம் 2:00 மணி: ஊத்துப்பட்டி"}
        self.assertEqual(D.announced_day(art), datetime.date(2026, 12, 2))
        new = lambda: {"reel_script": "மதுரையில் நாளை மறுதினம் மின்தடை. இது நாளை மறுதினம் (டிசம்பர் 2) நடக்கும்.", "tamil_headline": "நாளை மறுதினம் மின்தடை",
                       "slides_spec": {"hl1": "நாளை மறுதினம் மின்தடை", "hl2": "காலை 9 முதல்", "slides": [{"title": "எப்போது?", "lines": ["நாளை மறுதினம்"]}]}}
        d = D.add_dates(new(), day, art)
        t = json.dumps(d, ensure_ascii=False)
        self.assertNotIn("மறுதினம்", t)
        self.assertNotIn("டிசம்பர் 3", t)
        self.assertNotIn("டிச.3", t)
        self.assertIn("நாளை, டிசம்பர் 2ஆம் தேதி, மின்தடை", d["reel_script"])
        self.assertIn("நாளை (டிசம்பர் 2) நடக்கும்", d["reel_script"])
        # no printed date: the word is counted from the day of the paper
        art2 = dict(art, title="நாளை மறுதினம் மின்தடை")
        self.assertIn("டிசம்பர் 2", D.add_dates(new(), day, art2)["reel_script"])
        # written the same day: nothing changes
        self.assertEqual(D.add_dates(new(), datetime.date(2026, 11, 30), art), D.add_dates(new(), datetime.date(2026, 11, 30)))

    def test_another_day_is_left_alone(self):
        day = datetime.date(2026, 12, 1)
        art = {"title": "நாளை மறுதினம் (டிச.2) மின்தடை", "published": "2026-11-30T18:52:02+05:30", "text": ""}
        s = "நாளை மறுதினம் (டிசம்பர் 3) மழை"      # its own date: it speaks of another day
        self.assertEqual(D.add_dates({"reel_script": s}, day, art)["reel_script"], s)
        two = dict(art, title="மின்தடை", text="டிசம்பர் 2 கோவை, டிசம்பர் 3 சூலூர்")      # two days in the notice: not certain, as before
        self.assertIsNone(D.announced_day(two))
        self.assertIn("டிசம்பர் 3", D.add_dates({"reel_script": "நாளை மறுதினம் மின்தடை"}, day, two)["reel_script"])
        self.assertIsNone(D.announced_day({}))
        # Chennai RN-329: only today's date is printed in the text - the right நாளை stays
        park = {"title": "கிண்டி சிறுவர் பூங்கா 3 நாட்கள் மூடல்", "published": "2026-11-27T05:57:02Z", "text": "இன்று (27.11.2026) பறவைகள் உயிரிழந்தன. நாளை முதல் 30-ம் தேதி வரை மூடல்"}
        self.assertIsNone(D.announced_day(park))

    def test_writer_adds_the_dates(self):
        src = (Path(__file__).resolve().parent.parent / "research_free" / "run.py").read_text(encoding="utf-8")
        self.assertIn("daydate.add_dates(d, art=art)", src)


if __name__ == "__main__":
    unittest.main()
