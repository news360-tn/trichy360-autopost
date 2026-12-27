"""owner 11 Dec (Phase D): News18 photo galleries are read (captions once each, our district's part of a state-wide gallery), News18 is
used only while its galleries can be read and only for our district's path; Daily Thanthi, Maalaimalar and Hindu Tamil are searched
too (SITES order = credit); MyEB is a silent SIGNAL only (extra searches + the report), matched on OUR town list."""
import datetime
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import allnews      # noqa: E402
import myeb_watch      # noqa: E402
import powercut      # noqa: E402

OURS = allnews.SECTION_NAMES[0]
CAP1 = "பராமரிப்பு பணிகள் காரணமாக நாளை காலை 9 மணி முதல் மாலை 5 மணி வரை மின்விநியோகம் இருக்காது."
CAP2 = "மின்தடை ஏற்படும் பகுதிகள்: காந்திநகர், பெரியார் நகர், அண்ணா நகர் மற்றும் சுற்றுவட்டாரப் பகுதிகள்."


class Resp:
    def __init__(self, text, code=200):
        self.text, self.status_code = text, code


def ld_gallery(caps, title="நாளை மின்தடை அறிவிப்பு"):
    data = {"@context": "https://schema.org", "@type": "ImageGallery", "headline": title, "datePublished": "2026-12-11T10:00:00+05:30",
            "associatedMedia": [{"@type": "ImageObject", "url": f"https://img/{i}.jpg", "caption": c} for i, c in enumerate(caps)]}
    return (f'<html><head><meta property="og:title" content="{title}"/><script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}'
            f'</script></head><body></body></html>')


class Gallery(unittest.TestCase):
    URL = "https://tamil.news18.com/photogallery/salem/tnpdcl-power-shutdown-2271120.html"

    def test_captions_once_each(self):
        h = ld_gallery([CAP1, CAP1, CAP2, "<b>" + CAP2 + "</b>"])
        with mock.patch.object(allnews, "_get", return_value=Resp(h)):
            art = allnews.article_any(self.URL)
        self.assertEqual(art["title"], "நாளை மின்தடை அறிவிப்பு")
        self.assertEqual(art["text"].splitlines(), [CAP1, CAP2])
        self.assertTrue(art["published"].startswith("2026-12-11"))

    def test_page_data_and_figcaption_fallbacks(self):
        nd = {"props": {"pageProps": {"related": [{"headline": "வேறு செய்தி ஒன்று இங்கே உள்ளது பாருங்கள்"}] * 3,
                                      "gallery": [{"image": "a.jpg", "caption": CAP1}, {"image": "b.jpg", "caption": CAP2},
                                                  {"image": "c.jpg", "caption": CAP2}]}}}
        h = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(nd, ensure_ascii=False)}</script>'
        self.assertEqual(allnews.gallery_captions(h), [CAP1, CAP2])
        self.assertEqual(allnews.gallery_captions(f"<figure><figcaption>{CAP1}</figcaption></figure><figcaption>{CAP1}</figcaption>"), [CAP1])

    def test_state_gallery_cut_to_our_district(self):
        other = "நெல்லை" if OURS != "நெல்லை" else "மதுரை"
        h = ld_gallery([CAP1, f"{other}: பாளையங்கோட்டை, மேலப்பாளையம் பகுதிகள்.", f"{OURS}: காந்திநகர், பெரியார் நகர் பகுதிகள்."],
                       title="தமிழகத்தில் நாளை மின்தடை பகுதிகள்")
        with mock.patch.object(allnews, "_get", return_value=Resp(h)):
            art = allnews.article_any("https://tamil.news18.com/photogallery/tamil-nadu/power-cut-list-1.html" + allnews.SECTION_MARK)
        self.assertIn("காந்திநகர்", art["text"])
        self.assertNotIn("பாளையங்கோட்டை", art["text"])


class News18Switch(unittest.TestCase):
    def test_on_only_when_the_sample_reads(self):
        st = {}
        good = {"title": "நாளை மின்தடை", "text": CAP1 + "\n" + CAP2}
        with mock.patch.object(allnews, "article_any", return_value=good) as a:
            self.assertTrue(powercut.news18_on(st))
            self.assertTrue(powercut.news18_on(st))      # once a day
            self.assertEqual(a.call_count, 1)
        with mock.patch.object(allnews, "article_any", side_effect=RuntimeError("403 Client Error")):
            self.assertFalse(powercut.news18_on({}))
        with mock.patch.object(allnews, "article_any", return_value={"title": "x", "text": CAP1 + "\n" + CAP1}):
            self.assertFalse(powercut.news18_on({}))      # duplicated captions = not read right
        self.assertFalse(powercut.news18_on(None))

    def test_our_district_path_only(self):
        s = powercut.NEWS18_SLUG
        self.assertTrue(powercut.news18_ours(f"https://tamil.news18.com/photogallery/{s}/power-cut-1.html"))
        self.assertTrue(powercut.news18_ours(f"https://tamil.news18.com/{s}/power-cut-1.html"))
        self.assertFalse(powercut.news18_ours("https://tamil.news18.com/photogallery/madurai/power-cut-1.html"))


class Papers(unittest.TestCase):
    def run_links(self, n18):
        title = f"{powercut._D} பகுதியில் நாளை மின்தடை"
        s = powercut.NEWS18_SLUG
        hits = [{"url": "https://www.dailythanthi.com/news/state/power-cut-1", "title": title, "site": "dailythanthi.com"},
                {"url": "https://www.maalaimalar.com/news/district/power-cut-2", "title": title, "site": "maalaimalar.com"},
                {"url": "https://www.hindutamil.in/news/tamilnadu/power-cut-3", "title": title, "site": "hindutamil.in"},
                {"url": f"https://tamil.news18.com/photogallery/{s}/power-cut-4.html", "title": title, "site": "tamil.news18.com"},
                {"url": "https://tamil.news18.com/photogallery/madurai/power-cut-5.html", "title": title, "site": "tamil.news18.com"},
                {"url": "https://www.dailythanthi.com/news/state/cinema-6", "title": "புதிய படம் வெளியீடு", "site": "dailythanthi.com"}]
        with mock.patch.object(allnews, "from_google", return_value=hits), mock.patch.object(allnews, "from_bing", return_value=[]), \
             mock.patch.object(allnews, "from_dinamalar_list", return_value=[]), mock.patch.object(allnews, "from_listing", return_value=[]), \
             mock.patch.object(powercut, "news18_on", return_value=n18), \
             mock.patch.object(__import__("cutsplit"), "neighbour_pages", return_value=[]):      # never the papers' real pages (2 minutes)
            return [x["url"] for x in powercut.links({})]

    def test_new_papers_and_news18_gate(self):
        on, off = self.run_links(True), self.run_links(False)
        for u in ("dailythanthi.com/news/state/power-cut-1", "maalaimalar.com/news/district/power-cut-2", "hindutamil.in/news/tamilnadu/power-cut-3"):
            self.assertTrue(any(u in x for x in on) and any(u in x for x in off), u)
        self.assertTrue(any("power-cut-4" in x for x in on))
        self.assertFalse(any("power-cut-4" in x for x in off))
        self.assertFalse(any("madurai" in x and allnews.SECTION_MARK not in x for x in on))
        self.assertFalse(any("cinema" in x for x in on))

    def test_credit_order_and_queries(self):
        self.assertLess(powercut.site_rank("https://www.dinamani.com/a"), powercut.site_rank("https://www.dailythanthi.com/a"))
        self.assertLess(powercut.site_rank("https://www.hindutamil.in/a"), powercut.site_rank("https://tamil.news18.com/photogallery/x/a"))
        self.assertIn(f"மின்விநியோகம் இருக்காது {powercut._D}", powercut.NEW_QUERIES)
        self.assertNotIn("thehindu.com", " ".join(powercut.SITES))


PAGE = f"""<html><body><script>var x = "Power shutdown 01-01-2020";</script>
<h3>Power shutdown 12-12-2026 · 9:00 AM to 4:00 PM</h3><ul><li>Komarapalayam (Erode)</li><li>Udumalpet (Coimbatore)</li>
<li>Attur Town (Salem)</li><li>Pollachi (Coimbatore)</li><li>Fairlands (Salem)</li></ul>
<h3>Power shutdown 30-12-2026 &middot; 10 AM - 2 PM</h3><ul><li>Kulithalai (Karur)</li></ul></body></html>"""


class MyEB(unittest.TestCase):
    def test_parse(self):
        cuts = myeb_watch.parse(PAGE)
        self.assertEqual([c["day"] for c in cuts], [datetime.date(2026, 12, 12), datetime.date(2026, 12, 30)])
        self.assertEqual(cuts[0]["time"], "9:00 AM to 4:00 PM")
        self.assertIn(("Komarapalayam", "Erode"), cuts[0]["places"])

    def test_our_town_list_not_their_label(self):
        today = datetime.date(2026, 12, 11)
        get = lambda u: Resp(PAGE)
        self.assertEqual({c["ta"] for c in myeb_watch.coming("namakkal", today, get)}, {"குமாரபாளையம்"})
        self.assertEqual({c["ta"] for c in myeb_watch.coming("tirupur", today, get)}, {"உடுமலைப்பேட்டை"})
        self.assertEqual({c["ta"] for c in myeb_watch.coming("salem", today, get)}, {"ஆத்தூர்"})
        self.assertEqual({c["ta"] for c in myeb_watch.coming("coimbatore", today, get)}, {"பொள்ளாச்சி"})
        self.assertEqual(myeb_watch.coming("karur", today, get), [])      # 30 Dec is more than 3 days ahead

    def test_signal_and_extra_search(self):
        now = datetime.datetime(2026, 12, 11, 9, 0, tzinfo=myeb_watch.IST)
        st = {}
        q = myeb_watch.run(st, now, lambda ta, day: False, get=lambda u: Resp(PAGE), page="namakkal")
        self.assertEqual(q, ["குமாரபாளையம் மின்தடை"])
        self.assertEqual(st["signals_day"], "2026-12-11")
        self.assertIn("no paper notice yet", st["signals_today"][0])
        q = myeb_watch.run(st, now + datetime.timedelta(minutes=60), lambda ta, day: True,
                           get=lambda u: (_ for _ in ()).throw(AssertionError("read again within 3 hours")), page="namakkal")
        self.assertEqual(q, [])
        self.assertIn("paper notice found", st["signals_today"][0])

    def test_site_down_is_silent(self):
        def down(u):
            raise ConnectionError("myeb.in down")
        st = {}
        now = datetime.datetime(2026, 12, 11, 9, 0, tzinfo=myeb_watch.IST)
        self.assertEqual(myeb_watch.run(st, now, lambda ta, day: False, get=down, page="salem"), [])
        self.assertEqual(st.get("signals_today"), [])
        self.assertEqual(myeb_watch.run({}, now, None, get=lambda u: Resp("", 503), page="salem"), [])

    def test_page_key(self):
        self.assertIn(myeb_watch.page_key(), myeb_watch.PAGES)


class MyEBReadLog(unittest.TestCase):
    def test_what_was_read_is_noted(self):
        now = datetime.datetime(2026, 12, 11, 9, 0, tzinfo=myeb_watch.IST)
        st = {}
        myeb_watch.run(st, now, lambda ta, day: False, get=lambda u: Resp(PAGE), page="salem")
        self.assertTrue(st["myeb_last"].startswith("read 2 of 2 pages, 1 coming cuts"))
        st = {}
        myeb_watch.run(st, now, lambda ta, day: False, get=lambda u: Resp("", 403), page="salem")
        self.assertEqual(st["myeb_last"], "site not readable now (no signal)")


if __name__ == "__main__":
    unittest.main()
