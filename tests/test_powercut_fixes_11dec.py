"""owner 11 Dec (power-cut audit): the day of a cut is read from '11ம் தேதி' / '11ல்' and from the TITLE first (never the latest date
anywhere in the article); two power cuts are the same news only by cut day + places; failures of the writer / fact-check / an unmatched
duplicate count in the check; a cut posted on its day says இன்று; a held cut can become a plain factual reel; one report e-mail a day."""
import datetime
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import cutdate      # noqa: E402
import cut_template      # noqa: E402
import daydate      # noqa: E402
import freshness      # noqa: E402
import post      # noqa: E402
import powercut      # noqa: E402

D = datetime.date
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
AREAS = ("அலகுமலை", "பெருமாநல்லூர்", "குன்னத்தூர்", "வெள்ளகோவில்")


def fake_places(text):
    return {a for a in AREAS if a in (text or "")}


class DayReading(unittest.TestCase):
    def test_day_without_month(self):
        ref = D(2026, 12, 10)
        self.assertEqual(cutdate.day_only_dates("வரும் 11ம் தேதி மின் நிறுத்தம்", ref), [D(2026, 12, 11)])
        self.assertEqual(cutdate.day_only_dates("11-ம் தேதி", ref), [D(2026, 12, 11)])
        self.assertEqual(cutdate.day_only_dates("11ஆம் தேதி", ref), [D(2026, 12, 11)])
        self.assertEqual(cutdate.day_only_dates("11ல் மின் தடை", ref), [D(2026, 12, 11)])
        self.assertEqual(cutdate.day_only_dates("11இல் மின்தடை", ref), [D(2026, 12, 11)])
        self.assertEqual(cutdate.day_only_dates("2ம் தேதி மின்தடை", D(2026, 12, 30)), [D(2027, 1, 2)])
        self.assertEqual(cutdate.day_only_dates("வார்டு 5ல் மின் தடை", ref), [])      # a ward, not a day
        self.assertEqual(cutdate.day_only_dates("டிசம்பர் 11ம் தேதி", ref), [])      # has its month: read elsewhere
        self.assertEqual(cutdate.day_only_dates("11ல் கூட்டம்", ref), [])      # '11ல்' only next to a power cut

    def test_text_takes_earliest_coming_date_not_the_latest(self):
        text = "பராமரிப்புப் பணி காரணமாக 11ம் தேதி மின் தடை. அடுத்த கூட்டம் டிசம்பர் 24 அன்று நடைபெறும்."
        self.assertEqual(cutdate.text_cut_day(text, "2026-12-10T10:00:00+05:30")[0], D(2026, 12, 11))

    def test_bracket_date_first(self):
        self.assertEqual(cutdate.text_cut_day("நாளை (12.12.2026) மின்தடை. டிச.11 அறிவிப்பு", "2026-12-11T10:00:00+05:30"),
                         (D(2026, 12, 12), True))

    def test_headline_day_only(self):
        F = powercut.fr()
        self.assertEqual(F.cut_day("11ம் தேதி மின் நிறுத்தம்", "2026-12-10"), (D(2026, 12, 11), True))

    def test_stale_reason_reads_day_only(self):
        self.assertEqual(freshness.stale_reason("11ம் தேதி மின்தடை", "", "", "2026-12-10", D(2026, 12, 11)), "")
        self.assertIn("passed", freshness.stale_reason("9ம் தேதி மின்தடை", "", "", "2026-12-08", D(2026, 12, 11)))

    def test_check_uses_title_then_text(self):
        art = {"title": "மின்தடை அறிவிப்பு", "published": "2026-12-10T09:00:00+05:30",
               "text": "அலகுமலை பகுதியில் 11ம் தேதி மின் தடை. மின்வாரியக் கூட்டம் டிசம்பர் 24 அன்று நடைபெறும்."}
        now = datetime.datetime(2026, 12, 10, 12, 0, tzinfo=IST)
        with mock.patch.object(powercut.allnews, "article_any", return_value=art), \
                mock.patch.object(powercut.allnews, "url_district", return_value=""), \
                mock.patch.object(powercut.allnews, "has_place", return_value=True), \
                mock.patch.object(powercut.allnews, "other_district", return_value=""), \
                mock.patch.object(powercut.allnews, "places_in", side_effect=fake_places):
            n, why = powercut.check({"url": "https://www.dinamalar.com/news/x/1234567", "title": ""}, now.date(), now)
        self.assertEqual(why, "")
        self.assertEqual(n["cut_day"], "2026-12-11")
        self.assertEqual(n["areas"], ["அலகுமலை"])


class Duplicates(unittest.TestCase):
    def test_template_headlines_of_other_days_are_not_duplicates(self):
        self.assertFalse(freshness.similar("நாளை (டிச.8) மின்தடை: பகுதிகள் விவரம்", "நாளை (டிச.10) மின்தடை: பகுதிகள் விவரம்", 0.6))

    def test_same_words_same_day_still_duplicate(self):
        t = D(2026, 12, 11)
        self.assertTrue(freshness.similar("அலகுமலையில் நாளை மின்தடை", "அலகுமலையில் நாளை மின்தடை", 0.6, "2026-12-11", t))
        self.assertFalse(freshness.similar("அலகுமலையில் நாளை மின்தடை", "அலகுமலையில் நாளை மின்தடை", 0.6, "2026-12-08", t))

    def test_scripts_of_two_cuts_never_same_event(self):
        a = "நாளை மின்தடை. அலகுமலை துணை மின் நிலையத்தில் பராமரிப்புப் பணி காரணமாக காலை 9 மணி முதல் மாலை 5 மணி வரை மின் விநியோகம் இருக்காது."
        b = "நாளை மின்தடை. குன்னத்தூர் துணை மின் நிலையத்தில் பராமரிப்புப் பணி காரணமாக காலை 9 மணி முதல் மாலை 5 மணி வரை மின் விநியோகம் இருக்காது."
        df = freshness.event_df([a, b])
        self.assertFalse(freshness.same_event(a, b, df))

    def test_non_cut_stories_unchanged(self):
        self.assertFalse(freshness._cut_pair("பைக் விபத்து: இளைஞர் பலி", "பைக் விபத்து: இளைஞர் பலி"))

    def test_same_cut_needs_day_and_areas(self):
        a = {"url": "u1", "title": "மின்தடை அறிவிப்பு", "published": "2026-12-10", "cut_day": "2026-12-11", "areas": ["அலகுமலை", "குன்னத்தூர்"]}
        b = dict(a, url="u2", areas=["அலகுமலை", "குன்னத்தூர்", "வெள்ளகோவில்"])
        self.assertTrue(powercut.same_cut(a, b))
        self.assertFalse(powercut.same_cut(a, dict(b, cut_day="2026-12-12")))
        self.assertFalse(powercut.same_cut(a, dict(b, areas=["பெருமாநல்லூர்"])))


class Verify(unittest.TestCase):
    def test_refusal_kinds(self):
        self.assertEqual(powercut.refusal_kind("not filed: all free models failed: 429 quota"), "writer")
        self.assertEqual(powercut.refusal_kind("held: fact-check problems - numbers not found: 13"), "held")
        self.assertEqual(powercut.refusal_kind("not filed: duplicate after write"), "dup")
        self.assertEqual(powercut.refusal_kind("already on Instagram (2026-12-11T05:00)"), "dup")
        self.assertEqual(powercut.refusal_kind("not filed: all free models failed: not Coimbatore city news"), "other")
        self.assertEqual(powercut.refusal_kind("old"), "other")

    def test_duplicate_is_fine_only_when_that_cut_is_posted(self):
        n = {"title": "மின்தடை", "cut_day": "2026-12-11", "areas": ["அலகுமலை"]}
        posted = {"story_id": "RN-1", "headline_ta": "அலகுமலையில் நாளை மின்தடை", "published": "2026-12-10", "instagram_link": "https://instagram.com/p/x"}
        with mock.patch.object(powercut.allnews, "places_in", side_effect=fake_places):
            self.assertEqual(powercut.covered_by_posted(n, [posted]), "RN-1")
            self.assertEqual(powercut.covered_by_posted(n, [dict(posted, instagram_link="")]), "")
            self.assertEqual(powercut.covered_by_posted(dict(n, areas=["குன்னத்தூர்"]), [posted]), "")


class Wording(unittest.TestCase):
    def test_cut_posted_on_its_day_says_today(self):
        self.assertEqual(post.fix_relative_days("நாளை மின்தடை", D(2026, 12, 10), D(2026, 12, 11), cut=True), "இன்று மின்தடை")
        self.assertNotIn("நாளை", post.fix_relative_days("நாளை மின்தடை", D(2026, 12, 10), D(2026, 12, 11)))
        self.assertEqual(post.fix_relative_days("நாளை மின்தடை", D(2026, 12, 11), D(2026, 12, 11), cut=True), "நாளை மின்தடை")

    def test_screen_never_bare_tomorrow(self):
        long = "நாளை அலகுமலை, குன்னத்தூர், பெருமாநல்லூர் பகுதிகளில் மின்தடை"
        out = daydate.screen(long, D(2026, 12, 11), 40)
        self.assertIn("டிச.12", out)
        self.assertNotRegex(out, r"(?<![஀-௿])நாளை(?![஀-௿])")


class Template(unittest.TestCase):
    ART = {"title": "நாளை மின்தடை", "published": "2026-12-10T18:00:00+05:30",
           "text": "பராமரிப்புப் பணிகள் காரணமாக நாளை காலை 9 மணி முதல் மாலை 5 மணி வரை அலகுமலை, குன்னத்தூர், வெள்ளகோவில் பகுதிகளில் மின் விநியோகம் இருக்காது."}
    ROW = {"reel_script": "x. மேலும் செய்திகளுக்கு பக்கத்தை பின்தொடருங்கள்.", "caption": "#Page360 #மின்தடை", "location": "x, district"}

    def test_clean_notice_makes_a_factual_reel(self):
        with mock.patch.object(powercut.allnews, "places_in", side_effect=fake_places):
            fixed, why = cut_template.build(self.ROW, self.ART, 3, D(2026, 12, 10))
        self.assertEqual(why, "")
        self.assertIn("நாளை (டிசம்பர் 11) மின்தடை", fixed["headline_ta"])      # owner 14 Dec: the date is on screen, the voice says நாளை
        self.assertIn("நாளை காலை 9 முதல் மாலை 5 மணி வரை மின்தடை.", fixed["reel_script"])      # owner 21 Dec: area, count, day and time open the voice
        self.assertIn("டிசம்பர் 11 அன்று", fixed["reel_script"])
        self.assertIn("காலை 9 மணி முதல் மாலை 5 மணி வரை", fixed["caption"])
        for a in ("அலகுமலை", "குன்னத்தூர்", "வெள்ளகோவில்"):      # owner 14 Dec: best-known areas first, every area kept
            self.assertIn(a, fixed["caption"].split("📍")[1])
        self.assertTrue(fixed["reel_script"].endswith("பின்தொடருங்கள்."))
        import json
        self.assertEqual(len(json.loads(fixed["slides_spec"])["slides"]), 2)
        self.assertEqual(post.news_hold(dict(self.ROW, **fixed)), "")

    def test_unclear_notice_stays_held(self):
        two_times = dict(self.ART, text="காலை 9 மணி முதல் 2 மணி வரை அலகுமலை, மதியம் 2 மணி முதல் 5 மணி வரை குன்னத்தூர் மின் தடை")
        with mock.patch.object(powercut.allnews, "places_in", side_effect=fake_places):
            self.assertIsNone(cut_template.build(self.ROW, two_times, 3, D(2026, 12, 10))[0])
            self.assertIsNone(cut_template.build(self.ROW, dict(self.ART, text="காலை 9 மணி முதல் மாலை 5 மணி வரை மின் தடை"), 3, D(2026, 12, 10))[0])


class Report(unittest.TestCase):
    def test_one_report_lists_found_and_why_not_posted(self):
        now = datetime.datetime(2026, 12, 11, 21, 0, tzinfo=IST)
        ka, kb = powercut.pid("https://a/1"), powercut.pid("https://a/2")
        st = {"done": {ka: {"url": "https://a/1", "title": "அலகுமலை மின்தடை", "cut_day": "2026-12-12", "at": now.isoformat()},
                       kb: {"url": "https://a/2", "title": "குன்னத்தூர் மின்தடை", "cut_day": "2026-12-12", "at": now.isoformat()}},
              "refused": {kb: {"why": "not filed: all free models failed: 429"}}, "seen": {}}
        rows = [{"source": "https://a/1", "story_id": "RN-5", "instagram_link": "https://instagram.com/p/y"}]
        subject, text, html, n = powercut.report_text(st, rows, now)
        self.assertIn("1 of 2 posted", subject)
        self.assertIn("all free models failed", text)
        self.assertEqual(n, 2)

    def test_report_only_once_a_day_and_late(self):
        st = {"done": {}, "reported": "2026-12-11"}
        with mock.patch.object(powercut, "load", return_value=st), mock.patch.object(powercut, "bridge_get") as bg:
            with mock.patch.object(powercut.datetime, "datetime", wraps=datetime.datetime) as dt:
                dt.now.return_value = datetime.datetime(2026, 12, 11, 21, 0, tzinfo=IST)
                self.assertEqual(powercut.cmd_report(), 1)
                dt.now.return_value = datetime.datetime(2026, 12, 12, 15, 0, tzinfo=IST)
                self.assertEqual(powercut.cmd_report(), 1)
            bg.assert_not_called()


if __name__ == "__main__":
    unittest.main()
