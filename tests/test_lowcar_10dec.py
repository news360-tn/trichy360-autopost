"""owner 10 Dec: the news carousel - low-interest news is decided BEFORE its picture is made, waits for the 09:00 or 18:00 IST
carousel ("morning one time, evening the remaining news"), and is never lost (released as a reel 90 minutes later)."""
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for d in ("poster", "research_free"):
    sys.path.insert(0, str(ROOT / d))
import lowinterest as L      # noqa: E402
import post as P      # noqa: E402
import lowcar as LC      # noqa: E402
import lowcar_render as R      # noqa: E402
import imagegen      # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
CFG = {"on": True, "at": ["12:30", "19:30"], "release_min": 90, "max": 7, "groups": {P.PAGE: ["market", "school"]}}


def at(h, m=0, day=10):
    return datetime(2026, 12, day, h, m, tzinfo=IST)


def row(head, **k):
    r = {"story_id": "RN-1", "row": 2, "headline_ta": head, "importance": "Medium", "researched": "10 Dec 2026, 09:10",
         "source": "https://www.dinamalar.com/news/a/1", "published": "2026-12-10T08:00:00+05:30", "notes": "", "slides_spec": "{}"}
    r.update(k)
    return r


class Slots(unittest.TestCase):
    def test_two_carousels_a_day(self):
        self.assertEqual([s.strftime("%H:%M") for s in L.slots(CFG, at(9))], ["12:30", "19:30"])
        self.assertEqual(L.slot_for(at(0, 30), CFG), at(12, 30))      # night / morning news -> the 12:30 carousel
        self.assertEqual(L.slot_for(at(12, 29), CFG), at(12, 30))
        self.assertEqual(L.slot_for(at(12, 30), CFG), at(19, 30))      # the remaining news -> 19:30
        self.assertIsNone(L.slot_for(at(19, 30), CFG))      # after the last carousel: a normal reel
        self.assertEqual(L.slot_for(at(9), {"at": "19:30"}), at(19, 30))      # one time still works

    def test_held_then_released(self):
        self.assertTrue(L.waits(at(9), CFG, at(12)))
        self.assertTrue(L.waits(at(9), CFG, at(13, 59)))
        self.assertFalse(L.waits(at(9), CFG, at(14, 0)))      # 12:30 + 90 min: the news goes as a reel
        self.assertTrue(L.waits(at(15), CFG, at(19, 45)))
        self.assertFalse(L.waits(at(15), CFG, at(21, 0)))
        self.assertFalse(L.waits(at(20), CFG, at(20, 5)))
        self.assertFalse(L.waits(None, CFG, at(9)))

    def test_current_slot(self):
        self.assertIsNone(L.current_slot(CFG, at(11)))
        self.assertEqual(L.current_slot(CFG, at(12, 40)), at(12, 30))
        self.assertEqual(L.current_slot(CFG, at(20)), at(19, 30))


class Kinds(unittest.TestCase):
    def test_page_kinds_plus_common(self):
        self.assertEqual(L.keys_for(CFG, P.PAGE), ["market", "school", "sports", "awareness", "welfare"])
        self.assertEqual(L.keys_for({}, P.PAGE), ["sports", "awareness", "welfare"])

    def test_urgent_kinds_never(self):
        keys = L.keys_for(CFG, P.PAGE)
        self.assertEqual(L.group("தக்காளி விலை சரிவு", keys), "market")
        self.assertEqual(L.group("பள்ளி மாணவர் விபத்தில் பலி", keys), "")
        self.assertEqual(L.group("மின் தடை: பள்ளி அருகே", keys), "")
        self.assertEqual(L.group("கலெக்டர் ஆய்வு", keys), "")      # not this page's kind

    def test_serious_or_useful_news_stays_a_reel(self):
        keys = list(L.GROUPS)       # every kind switched on: these must still never be held back
        for hl in ("பள்ளி விழாவில் விபத்து", "பள்ளி மாணவர்களுக்கு வேலைவாய்ப்பு முகாம்", "கூட்டத்தில் கூச்சல் குழப்பம்",
                   "எம்எல்ஏ மீது வழக்கு: ஆர்ப்பாட்டம்", "தங்கம் விலை உயர்வு", "கோவில் விழாவுக்கு மழை எச்சரிக்கை",
                   "முகாமில் புகார் மனு", "சந்தையில் பறவை காய்ச்சல் அச்சம்",
                   "அவதூறு பேச்சு: எம்எல்ஏ மீது நடவடிக்கை கோரி ஆர்ப்பாட்டம்"):
            self.assertEqual(L.group(hl, keys), "", hl)


class Decide(unittest.TestCase):
    def setUp(self):
        P._TICKED = None
        self.cfg = mock.patch.dict(P.CONFIG, {"lowcar": CFG})
        self.cfg.start()
        self.addCleanup(self.cfg.stop)

    def test_off_means_reels(self):
        with mock.patch.dict(P.CONFIG, {"lowcar": dict(CFG, on=False)}):
            self.assertEqual(P.carousel_type(row("தக்காளி விலை சரிவு")), "")

    def test_carousel_kind_and_exclusions(self):
        with mock.patch.object(P, "owner_ticked", return_value=False):
            self.assertEqual(P.carousel_type(row("தக்காளி விலை சரிவு")), "market")
            self.assertEqual(P.carousel_type(row("தக்காளி விலை சரிவு", importance="High")), "")
            self.assertEqual(P.carousel_type(row("தக்காளி விலை சரிவு", notes="manual link (started by hand)")), "")
        with mock.patch.object(P, "owner_ticked", return_value=True):
            self.assertEqual(P.carousel_type(row("தக்காளி விலை சரிவு")), "")

    def test_automatic_pick_is_not_a_tick(self):
        """the pick flow picks nearly every news automatically - only the owner's own tick keeps a news out of the carousel"""
        import hashlib
        u1, u2, u3 = "https://x.in/a/1", "https://x.in/a/2", "https://x.in/a/3"
        h = lambda u: "C" + hashlib.sha1(u.encode()).hexdigest()[:7]
        st = {"rounds": {"r1": {"decided": {"how": "automatic: top 3 of 20 by insights", "ids": [h(u1)]}, "written": [h(u1), h(u3)]},
                         "r2": {"decided": {"how": "owner ticked 1 at x", "ids": [h(u2)]}, "written": [h(u2)]}}}
        with mock.patch.object(Path, "read_text", return_value=json.dumps(st)):
            P._TICKED = None
            self.assertFalse(P.owner_ticked({"source": u1}))      # automatic pick
            self.assertTrue(P.owner_ticked({"source": u2}))       # the owner's tick
            self.assertTrue(P.owner_ticked({"source": u3}))       # a late tick (written, not in the decision)
        P._TICKED = None

    def test_hold_only_until_release(self):
        r = row("தக்காளி விலை சரிவு")
        with mock.patch.object(P, "owner_ticked", return_value=False):
            self.assertTrue(P.carousel_hold(r, at(11)))
            self.assertFalse(P.carousel_hold(r, at(14, 30)))
            self.assertFalse(P.carousel_hold(row("கொலை வழக்கில் கைது"), at(11)))

    def test_writer_decides_before_the_picture(self):
        import collect
        st = {"tamil_headline": "தக்காளி விலை சரிவு", "english_headline": "Tomato price falls", "importance": "Medium",
              "source": "https://x.in/a/9", "note": "", "slides_spec": {"v": 3}}
        with mock.patch.object(P, "owner_ticked", return_value=False):
            self.assertTrue(collect.carousel_story(st, at(10)))
            self.assertFalse(collect.carousel_story(st, at(20)))      # after the last carousel: a reel
            self.assertFalse(collect.carousel_story(dict(st, importance="High"), at(10)))


class Pictures(unittest.TestCase):
    def test_wide_prompt(self):
        import collect
        p = imagegen.wide_prompt(collect.IMG_TEMPLATE.format(scene="Tomatoes at the Tirupur market."))
        self.assertNotIn("9:16", p)
        self.assertIn("5:2", p)
        self.assertIn("middle band", p)
        self.assertTrue(p.startswith("Tomatoes at the Tirupur market."))

    def test_wide_size(self):
        from io import BytesIO
        from PIL import Image
        b = BytesIO()
        Image.new("RGB", (768, 1344), "red").save(b, "JPEG")
        im = Image.open(BytesIO(imagegen.to_wide_size(b.getvalue())))
        self.assertEqual(im.size, (1600, 640))


class Job(unittest.TestCase):
    def test_chunks_even(self):
        self.assertEqual([len(c) for c in LC.chunks(list(range(9)), 7)], [5, 4])
        self.assertEqual([len(c) for c in LC.chunks(list(range(7)), 7)], [7])
        self.assertEqual([len(c) for c in LC.chunks(list(range(15)), 7)], [5, 5, 5])
        self.assertEqual(LC.chunks([], 7), [])

    def test_caption_and_comment(self):
        items = [{"hl": f"செய்தி {i} தினமலர்", "secs": [{"title": "", "lines": ["ஒரு வரி"]}]} for i in range(3)]
        cap = LC.caption(items, {"town": "திருப்பூர்"}, at(12).date())
        self.assertIn("இன்றைய 3 செய்திகள்", cap)
        self.assertNotIn("தினமலர்", cap)      # a paper's name never in the post
        self.assertNotIn("http", cap)
        self.assertLessEqual(cap.count("#"), 5)
        com = LC.comment([row("அ", source="https://www.dinamalar.com/news/a/1"), row("ஆ", source="https://www.dinamani.com/b/2")])
        self.assertTrue(P.is_source_comment(com))      # comments.py knows it is the page's own comment
        self.assertIn("1. ", com)
        self.assertIn("https://www.dinamani.com/b/2", com)
        self.assertNotIn("நீக்கம்", com)      # owner 26 Dec: the correction / removal lines only with a sensitive news
        hot = LC.comment([row("அ", source="https://www.dinamalar.com/news/a/1"), row("குட்கா விற்றவர் கைது", source="https://www.dinamani.com/b/2")])
        self.assertTrue(hot.endswith(P.COMMENT_DM) and P.NOT_GUILTY in hot)

    def test_slides_count_and_no_paper_name(self):
        it = {"hl": "தலைப்பு", "short": "சிறு", "cat": "கல்வி", "icon": "school", "img": "", "loc": "திருப்பூர்",
              "secs": [{"title": "அ", "lines": ["வரி <b>10</b>"]}], "sdate": "10 டிசம்பர் 2026"}
        page = {"brand": "திருப்பூர் 360", "town": "திருப்பூர்", "logo": str(ROOT / "kit" / "logo_tirupur.png")}
        self.assertEqual(len(R.pages([it], page, "10 டிசம்பர் 2026")), 1)      # one news: one picture post, no number
        for n in range(2, 8):
            pages = R.pages([it] * n, page, "10 டிசம்பர் 2026")
            self.assertEqual(len(pages), n + 1)
            self.assertIn(f"cover_{n}.jpg", pages[0])
            self.assertIn(f"1/{n}", pages[1])
        html = "".join(R.pages([it] * 3, page, "x"))
        for o in P.OUTLETS:
            if o != "ஆதாரம்":
                self.assertNotIn(o, html)
        for f in ["cover_%d.jpg" % k for k in range(1, 8)] + ["news.jpg"]:
            self.assertTrue((ROOT / "poster" / "carousel_tpl" / f).exists(), f)

    def test_wrong_time_does_nothing(self):
        with mock.patch.object(LC, "CFG", CFG), mock.patch.object(LC, "datetime") as dt, \
                mock.patch.object(P, "live_allowed", return_value=True), mock.patch.object(P, "bridge_get") as bg:
            dt.now.return_value = at(11)
            self.assertEqual(LC.main(), 0)
            dt.now.return_value = at(13, 25)      # too late to start: it must be out well before the release
            self.assertEqual(LC.main(), 0)
            dt.now.return_value = at(14, 30)      # after the release - the news already went as reels
            self.assertEqual(LC.main(), 0)
            bg.assert_not_called()

    def test_link_failure_after_publish_never_posts_twice(self):
        calls = []

        def ig(method, path, token, **kw):
            calls.append(path)
            if method == "GET":
                raise RuntimeError("network")
            return {"id": "M1"}
        with mock.patch.object(P, "ig_account", return_value=("U", "")), mock.patch.object(P, "ig", side_effect=ig), \
                mock.patch.object(P, "wait_ready"):
            self.assertEqual(LC.publish_video_carousel("t", ["a", "b"], "cap"), ("M1", ""))
        self.assertEqual(calls.count("U/media_publish"), 1)

    def test_config(self):
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["lowcar"]
        self.assertTrue(cfg["on"])
        self.assertEqual(cfg["at"], ["18:00"])      # owner 12 Dec: one carousel a day (best_slot picks 16:00 / 18:00 / 20:00)
        self.assertTrue(cfg["best_slot"])
        for p in getattr(P, "PAGES", (P.PAGE,)):
            self.assertTrue(set(cfg["groups"].get(p) or []) <= set(L.GROUPS), p)
        wf = (ROOT / ".github" / "workflows" / "lowcar.yml").read_text()
        self.assertIn('cron: "30 3 * * *"', wf)
        self.assertIn('cron: "30 12 * * *"', wf)


if __name__ == "__main__":
    unittest.main()
