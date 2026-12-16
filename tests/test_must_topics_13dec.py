"""owner 13 Dec ("check my insights on all pages - news of the categories that get good views must never be missed"): the topics whose
news got >= 1.5x the page median views over the last 30 days (8+ posts; rasipalan / gold left out) are MUST topics (power cut always).
Their news is written every round on top of the round's count, may use posts 21-25 of the day (25 stays the hard maximum), goes first
after power cuts, never into the carousel, counts as important on a Facebook-limited page, gets more writer / fact-fix tries."""
import datetime as dt
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import learned      # noqa: E402
import post      # noqa: E402
import facebook as fb      # noqa: E402

NOW = dt.datetime(2026, 12, 13, 6, 0, tzinfo=dt.timezone.utc)
DATA = {"must_topics": {"topics": ["crime", "accident", "power_cut"]}}


def rows(caption, views, n, days_ago=2):
    t = (NOW - dt.timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    return [{"caption": f"{caption} {i}\nமுழு விவரம்", "views": str(views), "t": t, "type": "REELS"} for i in range(n)]


class ComputeMust(unittest.TestCase):
    def test_threshold_count_and_power_cut(self):
        h = (rows("கோயில் திருவிழா", 100, 30) + rows("கொலை வழக்கில் இருவர் கைது", 300, 9) + rows("லாரி மோதி விபத்து", 400, 7)
             + rows("நகராட்சி குடிநீர் சாலை", 140, 10))
        m = learned.compute_must(h, now=NOW)
        self.assertIn("crime", m["topics"])            # 3x the page median, 9 posts
        self.assertNotIn("accident", m["topics"])      # 4x but only 7 posts (fewer than 8)
        self.assertNotIn("civic", m["topics"])         # 1.4x
        self.assertNotIn("temple", m["topics"])
        self.assertIn("power_cut", m["topics"])        # always
        self.assertEqual(m["page_median"], 100)

    def test_rasipalan_gold_and_old_posts_left_out(self):
        h = (rows("கோயில் திருவிழா", 100, 20) + rows("இன்றைய ராசிபலன்", 5000, 20) + rows("தங்கம் விலை", 5000, 20)
             + rows("கொலை வழக்கில் கைது", 900, 10, days_ago=40))
        m = learned.compute_must(h, now=NOW)
        self.assertEqual(m["page_median"], 100)
        self.assertEqual(m["topics"], ["power_cut"])

    def test_learned_json_has_the_measured_list(self):
        d = json.loads((ROOT / "research_free" / "learned.json").read_text(encoding="utf-8"))
        m = d["must_topics"]
        self.assertIn("power_cut", m["topics"])
        # 16 Dec: the list is the rule applied to the page's own measured ratios (not a fixed topic - Coimbatore crime fell to 1.34x)
        want = sorted({k for k, x in m["ratio"].items() if round(x, 1) >= m.get("min_ratio", 1.5)} | {"power_cut"})
        self.assertEqual(sorted(m["topics"]), want)

    def test_insights_job_writes_it(self):
        src = (ROOT / "poster" / "insights.py").read_text(encoding="utf-8")
        self.assertIn('out["must_topics"] = learned.compute_must(', src)


class Overrides(unittest.TestCase):
    def test_config_add_remove_and_power_cut_stays(self):
        with mock.patch.object(learned, "_cfg", lambda: {"must_topics_add": ["jobs"], "must_topics_remove": ["accident", "power_cut"]}):
            got = learned.must_topics(DATA)
        self.assertEqual(got, {"crime", "jobs", "power_cut"})
        self.assertTrue(learned.is_must("வேலைவாய்ப்பு முகாம்", {"must_topics": {"topics": ["jobs"]}}))
        self.assertFalse(learned.is_must("கோயில் திருவிழா", DATA))

    def test_no_list_yet_means_power_cut_only(self):
        with mock.patch.object(learned, "_cfg", lambda: {}):
            self.assertEqual(learned.must_topics({}), {"power_cut"})


class Posting(unittest.TestCase):
    def setUp(self):
        self.p = mock.patch.object(learned, "load", return_value=DATA)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def cap(self, n, row):
        with mock.patch.object(post, "news_today", lambda page, now=None: n), mock.patch.object(post, "SOFT_CAP", 20), \
                mock.patch.object(post, "DAY_MAX", 25), mock.patch.object(post, "high_signal", lambda r, pt=None: None):
            return post.cap_wait(row, "pg")

    def test_must_topic_uses_21_to_25_but_25_is_the_hard_max(self):
        crime = {"headline_ta": "நகை திருட்டு: இருவர் கைது", "category": "குற்றம்"}
        civic = {"headline_ta": "மாநகராட்சி கூட்டம்", "category": "பொது"}
        self.assertTrue(post.must_go(crime))
        self.assertEqual(self.cap(22, crime), "")
        self.assertIn("at most 25", self.cap(25, crime))
        self.assertIn("only a power cut", self.cap(20, civic))

    def test_must_topic_first_after_power_cut(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("0 if is_power_cut(r) else 1, 0 if is_must_topic(r) else 1", src)

    def test_must_topic_never_in_the_carousel(self):
        with mock.patch.dict(post.CONFIG, {"lowcar": {"on": True}}):
            self.assertEqual(post.carousel_type({"headline_ta": "பைக் மோதி விபத்து: ஒருவர் பலி"}), "")

    def test_facebook_limited_page_counts_it_important(self):
        with mock.patch.object(fb, "limited", lambda: {"on": True, "per_day": 5}):
            self.assertNotEqual(fb.limited_gate("pg", {"topic": "crime"}), "")
            self.assertNotIn("power cut / urgent / best topic", fb.limited_gate("pg", {"topic": "crime", "must": True}))


class Writing(unittest.TestCase):
    def test_round_writes_every_must_news_on_top(self):
        pk = ROOT / "research_free" / "pick.py"
        if not pk.exists():      # Namakkal 360: the collector's round queue
            src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
            self.assertIn('MAX_RASIPURAM + must_n["R"], "N": MAX_NAMAKKAL + must_n["N"]', src)
            return
        import pick
        import tempfile
        T = dt.datetime(2026, 12, 13, 8, 15, tzinfo=pick.IST)

        def art(n, title):
            url = f"https://www.dinamalar.com/news/x/{n}"
            return {"id": pick.pid(url), "url": url, "title": title, "summary": "s", "source": "தினமலர்", "category": "பொது", "score": 5,
                    "power_cut": False, "published": (T - dt.timedelta(hours=1)).isoformat()}
        news = ([art(i, f"மாநகராட்சி கூட்டம் {i}") for i in range(6)] + [art(10 + i, f"நகை திருட்டு வழக்கில் {i} பேர் கைது") for i in range(4)]
                + [art(20, "தொழிலாளி தற்கொலை")])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(pick, "PICK_ALL", False), mock.patch.object(pick, "SAME_DAY", False), \
                mock.patch.object(pick, "EXTRA_MAX", 0), mock.patch.object(pick, "STATE", Path(d) / "s.json"), \
                mock.patch.object(pick, "URLS", Path(d) / "u.txt"), mock.patch.object(pick, "DRY", False), \
                mock.patch.object(pick, "EMAIL", False), mock.patch.object(pick, "INSIGHT_RANK", True), \
                mock.patch.object(pick, "ROUND_TOP", "0=1,4=1,8=1,12=1,16=1,20=1"), \
                mock.patch.object(learned, "load", return_value=dict(DATA, topic_weight={}, topic_n={})), \
                mock.patch.object(pick, "bridge_post", return_value={"ok": True}), mock.patch.object(pick, "now", return_value=T):
            pick.save_state({"last_end": "", "pool": {x["id"]: x for x in news}, "rounds": {T.strftime("%Y-%m-%d_%H"): {
                "window": [(T - dt.timedelta(hours=4)).isoformat(), T.isoformat()], "ids": [x["id"] for x in news], "sent": False,
                "deadline": T.isoformat(), "decided": None, "written": []}}})
            pick.cmd_decide()
            urls = [u for u in (Path(d) / "u.txt").read_text().split("\n") if u]
        crime = {x["url"] for x in news if "கைது" in x["title"]}
        self.assertTrue(crime <= set(urls), urls)      # all 4 crime news this round
        self.assertNotIn(news[-1]["url"], urls)      # a suicide news never (auto_ok)
        self.assertLessEqual(len(urls), 5)      # 1 by the count + the 4 MUST news, no civic leftover added

    def test_writer_failure_retries_and_autofix_tries(self):
        pk = ROOT / "research_free" / "pick.py"
        if pk.exists():
            import pick
            self.assertTrue(pick.WRITER_BUSY.search("not filed: bad draft: 'scenes'"))
            it = {"title": "லாரி மோதி விபத்து: இருவர் பலி", "refused": "not filed: all free models failed: no usable answer", "writer_retries": 5}
            with mock.patch.object(learned, "load", return_value=DATA):
                self.assertTrue(pick.writer_retry(dict(it)))
                self.assertFalse(pick.writer_retry(dict(it, title="கோயில் திருவிழா")))
        src = (ROOT / "research_free" / "autofix.py").read_text(encoding="utf-8")
        self.assertIn("MAX_TRIES_POWER_CUT if (is_power_cut(row) or is_must(row)) else MAX_TRIES", src)
        self.assertIn("(not is_power_cut(r), not is_must(r))", src)


if __name__ == "__main__":
    unittest.main()
