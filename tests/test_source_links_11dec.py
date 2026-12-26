"""owner 11 Dec (source-link audit): another district's story is held before posting (also a picked / manual-link news); one source link
+ one event goes out once per run; an aggregator page is never the shown source; every caption has its Source line; a summary page is
marked."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import allnews      # noqa: E402
import districtguard      # noqa: E402
import post      # noqa: E402
import sourcelink      # noqa: E402

OURS = ("நல்லூர்", "காங்கேயம்")


def fake_has(t):
    return any(p in (t or "") for p in OURS)


def fake_places(t):
    return {p for p in OURS if p in (t or "")}


class Guard(unittest.TestCase):
    def setUp(self):
        for name, val in (("has_place", fake_has), ("places_in", fake_places), ("OTHER_PLACES", ["உளுந்தூர்பேட்டை", "தென்காசி", "சென்னை"]),
                          ("_forms", lambda w: [w])):
            p = mock.patch.object(allnews, name, val, create=True)
            p.start()
            self.addCleanup(p.stop)

    def test_filed_under_another_district(self):      # Tirupur RN-609: கடையநல்லூர் contains நல்லூர் - not our place
        row = {"source": "https://www.dinakaran.com/district/tirunelveli-081226-2/amp", "headline_ta": "கடையநல்லூர் அருகே மனுக்கள் பெறும் முகாம்"}
        self.assertIn("tirunelveli", districtguard.wrong_district(row, ("tiruppur",)))
        row["headline_ta"] = "நல்லூர் அருகே மனுக்கள் பெறும் முகாம்"      # our own town as a whole word is kept
        self.assertEqual(districtguard.wrong_district(row, ("tiruppur",)), "")

    def test_main_place_elsewhere(self):      # Erode RN-640: Ulundurpet crash from a state-wide page
        row = {"source": "https://www.maalaimalar.com/news/tamilnadu/ulundurpettai-accident", "headline_ta": "லாரி மீது மினி வேன் மோதல்: டிரைவர் பலி",
               "caption": "🚚 உளுந்தூர்பேட்டை அருகே லாரி மீது மினி வேன் மோதி டிரைவர் பலி\n\nமுழு விவரம்"}
        self.assertIn("another district", districtguard.wrong_district(row, ("erode",)))

    def test_state_news_and_dateline_not_held(self):
        row = {"source": "https://www.dinakaran.com/news/aiadmk-meeting", "headline_ta": "அதிமுக பொதுக்குழு டிசம்பர் 27-ல்",
               "caption": "🏛️ சென்னை: அதிமுக பொதுக்குழு கூட்டம்"}
        self.assertEqual(districtguard.wrong_district(row, ("salem",)), "")

    def test_picked_news_is_checked_too(self):
        row = {"source": "https://www.dinakaran.com/district/tenkasi-081226-2/amp", "headline_ta": "கடையநல்லூர் அருகே முகாம்"}
        with mock.patch.object(allnews, "other_district", return_value=False):
            self.assertIn("tenkasi", post.picked_wrong_district(row))


class Links(unittest.TestCase):
    def test_summary_page_marked(self):
        self.assertTrue(sourcelink.summary_page("https://www.dinamalar.com/news/tamil-nadu-news/news-in-a-few-lines/4399194"))
        self.assertTrue(sourcelink.summary_page("https://x.in/a", "செய்திகள் சில வரிகளில்"))
        self.assertFalse(sourcelink.summary_page("https://www.dinamalar.com/news/tamil-nadu-district-news-erode/protest-at-collectorate/4397448"))
        self.assertIn(sourcelink.SUMMARY_MARK, sourcelink.shown("https://www.dinamalar.com/news/x/crime-news/4398877"))

    def test_aggregator_held(self):
        self.assertTrue(sourcelink.is_aggregator("https://tamil.getlokalapp.com/amp/tamilnadu-news/x"))
        self.assertIn("aggregator", post.link_hold({"source": "https://tamil.getlokalapp.com/amp/tamilnadu-news/x", "slides_spec": "{}"}))
        self.assertEqual(post.link_hold({"source": "https://www.dinamani.com/a/1", "slides_spec": "{}"}), "")

    def test_unknown_paper_still_has_source_line(self):
        row = {"story_id": "RN-1", "headline_ta": "தலைப்பு", "caption": "செய்தி\n\n#Page360", "source": "https://dhinasari.com/india-news/317545-x.html",
               "published": "2026-12-11T10:00:00+05:30"}
        cap = post.final_caption(row)
        self.assertIn("📰 Source: dhinasari.com (11 டிசம்பர் 2026)\n🔗 https://dhinasari.com/india-news/317545-x.html" if "dhinasari.com (" in cap else "📰 Source: dhinasari.com\n🔗 https://dhinasari.com/india-news/317545-x.html", cap)
        self.assertIn("\n🔗 https://dhinasari.com", post.source_comment(row))

    def test_same_source_same_event_once_per_run(self):
        a = {"story_id": "RN-574", "source": "https://www.dinamalar.com/news/d/protest/4397448", "headline_ta": "ஈரோடு கலெக்டர் அலுவலகத்தில் போராட்டம்"}
        b = dict(a, story_id="RN-575", source="https://www.dinamalar.com/news/d/protest/4397448/")
        self.assertTrue(post.same_source_event(a, b))
        c = dict(b, headline_ta="பேருந்து மோதி முதியவர் பலி")      # a summary page: another news of the same link
        self.assertFalse(post.same_source_event(a, c))
        self.assertFalse(post.same_source_event(a, dict(b, source="https://www.dinamani.com/x/1")))


if __name__ == "__main__":
    unittest.main()
