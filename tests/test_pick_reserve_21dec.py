"""owner 21 Dec (6 pick pages, 9-21 Dec): a picked news the writer refuses AFTER writing it ('duplicate after write' 137, another
district 90, every free writer failed 60 over the six pages) was simply lost - the round wrote 1-2 of its 3 although 7-9 more eligible news
waited in the list. The decision now also saves the next-ranked news as a RESERVE (research_free/results/pick_reserve.txt); the writer
takes a reserve news only when a picked one was refused (done + running < target), never in addition to a successful one."""
import datetime
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import pick      # noqa: E402
import learned      # noqa: E402

IST = pick.IST
T = datetime.datetime(2026, 12, 21, 13, 0, tzinfo=IST)


def art(n, title, hours_old=1, score=5):
    url = f"https://www.dinamalar.com/news/{n}"
    return {"id": pick.pid(url), "url": url, "title": title, "summary": "s", "source": "தினமலர்", "category": "பொது", "score": score,
            "power_cut": False, "published": (T - datetime.timedelta(hours=hours_old)).isoformat(), "leftover": False}


@mock.patch.object(pick, "SAME_DAY", False)
@mock.patch.object(pick, "PICK_ALL", False)
def RES():
    return pick.URLS.with_name("pick_reserve.txt")


class Reserve(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.old = (pick.STATE, pick.URLS, pick.DRY, pick.EMAIL, pick.INSIGHT_RANK)
        tmp = Path(self.d.name)
        pick.STATE, pick.URLS, pick.DRY, pick.EMAIL, pick.INSIGHT_RANK = tmp / "s.json", tmp / "u.txt", False, False, True

    def tearDown(self):
        pick.STATE, pick.URLS, pick.DRY, pick.EMAIL, pick.INSIGHT_RANK = self.old
        self.d.cleanup()

    def decide(self, items, at=T):
        st = {"last_end": "", "pool": {x["id"]: x for x in items}, "rounds": {
            at.strftime("%Y-%m-%d_%H"): {"window": [(at - datetime.timedelta(hours=4)).isoformat(), at.isoformat()],
                                         "ids": [x["id"] for x in items], "sent": False, "deadline": at.isoformat(), "decided": None, "written": []}}}
        pick.save_state(st)
        with mock.patch.object(learned, "load", return_value={"topic_weight": {}, "topic_n": {}}), \
                mock.patch.object(pick, "bridge_post", return_value={"ok": True}), mock.patch.object(pick, "now", return_value=at):
            pick.cmd_decide()
        read = lambda f: [u for u in f.read_text().split("\n") if u]      # noqa: E731
        return read(pick.URLS), read(RES())

    def test_reserve_follows_the_picked_news_and_never_repeats_one(self):
        news = [art(i, f"மாநகராட்சி கூட்டம் {i}", score=10 - i) for i in range(9)]
        urls, reserve = self.decide(news)
        self.assertTrue(urls)
        self.assertEqual(len(reserve), min(pick.RESERVE_N, len(news) - len(urls)))
        self.assertFalse(set(urls) & set(reserve))
        self.assertLessEqual(len(reserve), 3)

    def test_nothing_left_means_no_reserve(self):
        urls, reserve = self.decide([art(1, "மாநகராட்சி கூட்டம்")])
        self.assertEqual(reserve, [])

    def test_late_ticks_clear_the_old_reserve(self):
        RES().write_text("https://old/reserve", encoding="utf-8")
        pick.write_urls(["https://a/1"])
        self.assertEqual(RES().read_text(), "")
        pick.write_urls(["https://a/1"], ["https://a/1", "https://b/2"])
        self.assertEqual(RES().read_text(), "https://b/2")      # a picked link is never also a reserve


class Wiring(unittest.TestCase):
    def test_workflow_and_writer_use_the_reserve_only_for_refusals(self):
        yml = (ROOT / ".github" / "workflows" / "pick.yml").read_text(encoding="utf-8")
        self.assertIn('RESERVE_URL="$reserve"', yml)
        self.assertIn("pick_reserve.txt", yml)
        src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
        self.assertIn('os.environ.get("RESERVE_URL", "")', src)
        self.assertIn('queues[area][0].get("reserve") and done[area] + len(running) >= target[area]', src)
        self.assertIn('"reserve": mu in reserve_links', src)
        self.assertIn('and not n.get("reserve")', src)      # a reserve news left unwritten is never marked 'refused' / 'day maximum'


if __name__ == "__main__":
    unittest.main()
