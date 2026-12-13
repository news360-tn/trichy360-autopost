"""owner 13 Dec ("no news lost"): news reels stay at most 25 a day; every other news goes in a carousel - ONE post of 5-7 news. The first
carousel at the page's best time; a 2nd the same day only when 5+ more news wait, 2-3 hours later; at most 2 a day. Fewer than 5 left
over wait for the next carousel (the next day's first) only while fresh (24 hours). Must-topic news never goes in unless the reel cap
holds it back. No first comment: the 📰 Source lines go in the carousel caption."""
import json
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

IST = timezone(timedelta(hours=5, minutes=30))
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["lowcar"]


def at(h, m=0, day=13):
    return datetime(2026, 12, day, h, m, tzinfo=IST)


def best(t):
    return mock.patch.object(L, "best_slot", lambda cfg, hist=None, now=None: t)


def rows(n, filed=None):
    return [{"story_id": f"RN-{i}", "row": i + 2} for i in range(n)]


class Slots(unittest.TestCase):
    def test_config(self):
        self.assertEqual(CFG["max_per_day"], 2)
        self.assertNotIn("one_a_day", CFG)
        self.assertEqual((CFG["min"], CFG["max"]), (5, 7))
        self.assertGreaterEqual(CFG["second_gap_min"], 120)
        self.assertLessEqual(CFG["second_gap_min"], 180)
        self.assertEqual(CFG["fresh_hours"], 24)

    def test_second_slot_two_or_three_hours_later(self):
        with best("16:00"):
            self.assertEqual([s.strftime("%H:%M") for s in L.slots(CFG, at(9).date())], ["16:00", "20:00"])
        with best("18:00"):
            self.assertEqual([s.strftime("%H:%M") for s in L.slots(CFG, at(9).date())], ["18:00", "21:00"])
        with best("20:00"):      # no time 2-3 hours later that evening: one carousel, the rest waits for tomorrow (if fresh)
            self.assertEqual([s.strftime("%H:%M") for s in L.slots(CFG, at(9).date())], ["20:00"])
        self.assertEqual(L.per_day({"one_a_day": True}), 1)      # an old config keeps one a day
        self.assertEqual(L.per_day({}), 2)

    def test_watchdog_starts_the_second_carousel(self):
        import watchdog
        with best("18:00"):
            self.assertEqual(watchdog.lowcar_slots(at(9)), ((18, 0), (21, 0)))
            self.assertTrue(watchdog.lowcar_due(at(21, 10), []))

    def test_leftover_waits_for_the_next_carousel_while_fresh(self):
        with best("18:00"):
            s1, s2 = at(18), at(21)
            st = {"left": {"2026-12-13 18:00": ["RN-1"]}}
            self.assertEqual(L.target(at(10), CFG, "RN-1", st), s2)      # left over at 18:00 -> 21:00
            self.assertEqual(L.target(at(10), CFG, "RN-2", st), s1)      # not left over: its own carousel
            self.assertTrue(L.waits(at(10), CFG, at(19, 45), "RN-1", st))      # past 18:00 + 90 min, still waiting for 21:00
            self.assertFalse(L.waits(at(10), CFG, at(19, 45), "RN-2", st))      # its carousel failed: released as a reel
            st["left"]["2026-12-13 21:00"] = ["RN-1"]      # 21:00 had fewer than 5 too
            self.assertIsNone(L.target(at(10), CFG, "RN-1", st))      # tomorrow 18:00 would be 32 hours: never stale -> a reel
            self.assertEqual(L.target(at(20, 30), CFG, "RN-3", {"left": {"2026-12-13 21:00": ["RN-3"]}}), at(18, day=14))      # 21.5 h

    def test_post_reads_leftovers(self):
        with mock.patch.object(P, "carousel_type", return_value="market"), best("18:00"), \
                mock.patch.object(P, "lowcar_left", return_value={"left": {"2026-12-13 18:00": ["RN-9"]}}):
            r = {"story_id": "RN-9", "researched": "13 Dec 2026, 10:00"}
            with mock.patch.object(P, "filed_at", return_value=at(10)):
                self.assertTrue(P.carousel_hold(r, at(20)))      # waits for the 21:00 carousel
                self.assertFalse(P.carousel_hold(r, at(22, 31)))      # 21:00 + 90 min: a reel (never lost)


class Take(unittest.TestCase):
    def test_one_post_of_five_to_seven(self):
        self.assertEqual(LC.take(rows(4), CFG), ([], rows(4)))
        now, left = LC.take(rows(5), CFG)
        self.assertEqual((len(now), len(left)), (5, 0))
        now, left = LC.take(rows(10), CFG)
        self.assertEqual((len(now), len(left)), (7, 3))      # ONE post of 7, the 3 others wait for the next carousel

    def test_main_second_carousel_only_with_five(self):
        st = {"posts": [{"day": "2026-12-13", "slot": "18:00", "id": "CAR-1"}]}
        posted, saved = [], []
        with best("18:00"), mock.patch.object(LC, "CFG", CFG), mock.patch.object(LC, "datetime") as dt, \
                mock.patch.object(P, "live_allowed", return_value=True), mock.patch.object(P, "ig_paused", return_value=""), \
                mock.patch.object(P, "bridge_get", return_value={"rows": []}), mock.patch.object(LC, "load_state", return_value=st), \
                mock.patch.object(LC, "save_state", side_effect=lambda s: saved.append(json.loads(json.dumps(s)))), \
                mock.patch.object(LC, "page_info", return_value={}), \
                mock.patch.object(LC, "post_one", side_effect=lambda r, *a: posted.append(len(r))):
            dt.now.return_value = at(21, 10)
            with mock.patch.object(LC, "candidates", return_value=rows(3)):
                LC.main()
            self.assertEqual(posted, [])      # only 3 more: no 2nd carousel
            self.assertEqual(saved[-1]["left"]["2026-12-13 21:00"], ["RN-0", "RN-1", "RN-2"])      # they wait (while fresh)
            with mock.patch.object(LC, "candidates", return_value=rows(9)):
                LC.main()
            self.assertEqual(posted, [7])      # ONE post of 7
            st["posts"].append({"day": "2026-12-13", "slot": "21:00"})
            with mock.patch.object(LC, "candidates", return_value=rows(9)):
                LC.main()
            self.assertEqual(posted, [7])      # at most 2 a day

    def test_must_topic_never_in_a_carousel_unless_capped(self):
        r = {"story_id": "RN-1", "headline_ta": "சந்தை விலை"}
        with mock.patch.object(P, "is_must_topic", return_value=True):
            self.assertEqual(P.carousel_type(r), "")
        with mock.patch.object(P, "cap_wait", return_value=""):
            self.assertFalse(LC.over_reel_limit(r))
        with mock.patch.object(P, "cap_wait", return_value="already 25 news today"):
            self.assertTrue(LC.over_reel_limit(r))


class Sources(unittest.TestCase):
    def test_sources_in_caption_when_no_first_comment(self):
        rs = [{"story_id": "A", "source": "https://www.dinamalar.com/news/a/1"}, {"story_id": "B", "source": "https://www.dinamani.com/b/2"}]
        cap = LC.with_sources("x" * 3000, rs)
        self.assertLessEqual(len(cap), 2150)
        self.assertIn("📰 Source:", cap)
        self.assertIn("2. ", cap)
        self.assertTrue(cap.rstrip().endswith(cap.splitlines()[-1]))
        src = (ROOT / "poster" / "lowcar.py").read_text(encoding="utf-8")
        self.assertIn('if not P.CONFIG.get("first_comment", False):', src)


if __name__ == "__main__":
    unittest.main()
