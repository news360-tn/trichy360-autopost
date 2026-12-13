"""owner 1 Nov (Trichy): power-shutdown news is posted at once, without the owner's tick - never twice, never after the cut."""
import datetime, json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
import powercut      # noqa: E402
import pick          # noqa: E402  (pid is the same in both)

IST = pick.IST


class PowerCutLane(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.old = (powercut.STATE, powercut.URLS, powercut.DRY)
        powercut.STATE = Path(self.d.name) / "s.json"
        powercut.URLS = Path(self.d.name) / "u.txt"
        powercut.DRY = False

    def tearDown(self):
        powercut.STATE, powercut.URLS, powercut.DRY = self.old
        self.d.cleanup()

    def run_find(self, now, arts, recent=()):
        links = [{"url": u, "title": "", "published": ""} for u in arts]
        real_dt = datetime.datetime

        class FakeDT(real_dt):
            @classmethod
            def now(cls, tz=None):
                return now
        with mock.patch.object(powercut, "links", return_value=links), \
                mock.patch.object(powercut.allnews, "article_any", side_effect=lambda u: dict(arts[u], url=u)), \
                mock.patch.object(powercut, "recent_rows", return_value=list(recent)), \
                mock.patch.object(powercut.datetime, "datetime", FakeDT):
            powercut.cmd_find()
        return [l for l in powercut.URLS.read_text().split("\n") if l]

    def test_new_cut_once_and_never_late(self):
        now = datetime.datetime(2026, 11, 1, 15, 0, tzinfo=IST)
        dm = "https://www.dinamani.com/all-editions/edition-trichy/trichy/2026/Nov/01/kalappatti"
        cm = "https://www.dinamalar.com/news/tamil-nadu-district-news-trichirappalli/kalappatti-power-cut/9"
        old = "https://www.dinamalar.com/news/tamil-nadu-district-news-trichirappalli/old-cut/1"
        other = "https://www.dinamalar.com/news/tamil-nadu-district-news-trichirappalli/other-news/2"
        arts = {
            dm: {"title": "நாளைய மின்தடை: காளப்பட்டி துணை மின் நிலையம்", "text": "காளப்பட்டி துணை மின் நிலையத்தில் பராமரிப்புப் பணி",
                 "published": "2026-11-01T14:00:00+05:30"},
            cm: {"title": "நாளை காளப்பட்டி பகுதியில் மின்தடை", "text": "திருச்சி காளப்பட்டி", "published": "2026-11-01T14:30:00+05:30"},
            old: {"title": "லால்குடி பகுதியில் 30.10.2026 மின்தடை", "text": "", "published": "2026-10-29T18:00:00+05:30"},
            other: {"title": "திருச்சியில் சாலை பணி தொடக்கம்", "text": "", "published": "2026-11-01T10:00:00+05:30"},
        }
        got = self.run_find(now, arts)
        self.assertEqual(got, [dm])      # Dinamani first; Dinamalar's copy of the same cut and the past cut are not written
        self.assertEqual(self.run_find(now, arts), [])      # next hour: never twice
        st = json.loads(powercut.STATE.read_text())
        self.assertIn(pick.pid(dm), st["done"])

    def test_already_in_the_sheet_is_skipped(self):
        now = datetime.datetime(2026, 11, 1, 15, 0, tzinfo=IST)
        dm = "https://www.dinamani.com/all-editions/edition-trichy/trichy/2026/Nov/01/kalappatti"
        arts = {dm: {"title": "நாளைய மின்தடை: காளப்பட்டி துணை மின் நிலையம்", "text": "", "published": "2026-11-01T14:00:00+05:30"}}
        recent = [{"source": "https://x/y", "headline_ta": "காளப்பட்டி பகுதியில் நாளை மின்தடை", "published": "2026-11-01T12:00:00+05:30"}]
        self.assertEqual(self.run_find(now, arts, recent), [])

    def test_poster_posts_it_without_other_checks(self):
        sys.path.insert(0, str(ROOT / "poster"))
        import post
        url = "https://www.dinamani.com/all-editions/edition-trichy/trichy/2026/Nov/01/kalappatti"
        post._PICKED = {pick.pid(url)}
        try:
            self.assertTrue(post.owner_picked({"source": url}))
        finally:
            post._PICKED = None
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("powercut_state.json", src)

    def test_workflow(self):
        wf = (ROOT / ".github" / "workflows" / "powercut.yml").read_text(encoding="utf-8")
        self.assertIn('cron: "45 23,0-16 * * *"', wf)      # owner 13 Dec: :15 IST (was :50)
        self.assertIn("powercut.py find", wf)
        self.assertIn("powercut.py verify", wf)
        self.assertIn('PICK_ONLY: "1"', wf)
        for line in wf.splitlines():
            if "post.yml/dispatches" in line:
                self.assertIn("inputs[dry_run]=false", line)


class OtherDistrictPage13Nov(unittest.TestCase):
    """owner 13 Nov: a power cut filed under another district's page is never taken because its TEXT names one of our places"""
    def setUp(self):
        self.place = sorted(w for w in powercut.allnews.PLACE_STEMS if not w.isascii() and len(w) > 3)[0]
        self.now = datetime.datetime(2026, 11, 12, 19, 0, tzinfo=IST)

    def check(self, url, title, text):
        art = {"title": title, "text": text, "published": "2026-11-12T18:00:00+05:30", "url": url}
        with mock.patch.object(powercut.allnews, "article_any", return_value=art):
            return powercut.check({"url": url, "title": title}, self.now.date(), self.now)

    def test_other_district_edition_refused_even_if_text_names_our_place(self):
        url = "https://www.dinamani.com/all-editions/edition-coimbatore/coimbatore/2026/Nov/12/peelamedu"
        text = f"பீளமேடு துணை மின் நிலையத்தில் பராமரிப்புப் பணி. {self.place} சாலை பகுதிகள்."
        self.assertTrue(powercut.allnews.has_place(text))      # the text alone would have let it in before
        got, why = self.check(url, "நாளைய மின்தடை: பீளமேடு, முத்துக்கவுண்டன்புதூா்", text)
        self.assertIsNone(got)
        self.assertEqual(why, "other district")

    def test_own_district_page_still_taken(self):
        url = "https://www.dinamani.com/all-editions/" + powercut.DISTRICT_URL[1] + "/2026/Nov/12/x"
        got, why = self.check(url, f"நாளைய மின்தடை: {self.place} துணை மின் நிலையம்", "பராமரிப்புப் பணி")
        self.assertIsNotNone(got, why)


if __name__ == "__main__":
    unittest.main()
