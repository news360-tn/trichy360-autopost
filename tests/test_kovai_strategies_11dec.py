"""owner 11 Dec: what grew Kovai Minnal's followers, on every page - learning engine, one power cut = one reel, dates with நாளை"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import freshness      # noqa: E402
import learned      # noqa: E402


def rows(n=60):
    out = []
    for i in range(n):
        crime = i % 2 == 0
        out.append({"t": f"2026-12-{1 + i % 9:02d}T0{i % 9}:00:00+0000", "views": 3000 if crime else 600, "ig_reels_avg_watch_time": 9000,
                    "caption": ("சூலூரில் கஞ்சா விற்ற இளைஞர் கைது" if crime else "பள்ளியில் ஆண்டு விழா கொண்டாட்டம்") + "\nவிவரம்"})
    return out


class Engine(unittest.TestCase):
    def test_learns_what_viewers_watch(self):
        e = learned.learn(rows())
        self.assertTrue(e["ready"])
        hi, _ = learned.engine_score("போலீசார் கஞ்சா பறிமுதல், ஒருவர் கைது", {"engine": e})
        lo, _ = learned.engine_score("அரசு பள்ளி ஆண்டு விழா", {"engine": e})
        self.assertGreater(hi, lo)

    def test_not_ready_with_few_reels(self):
        self.assertFalse(learned.learn(rows(10))["ready"])
        self.assertIsNone(learned.engine_score("கைது", {"engine": {"ready": False}})[0])

    def test_insights_writes_the_engine(self):
        self.assertIn('out["engine"] = learned.learn(', (ROOT / "poster" / "insights.py").read_text(encoding="utf-8"))

    def test_the_pick_or_collector_uses_it(self):
        pick = ROOT / "research_free" / "pick.py"
        src = pick.read_text(encoding="utf-8") if pick.exists() else (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
        self.assertIn("learned.pick_score(", src)      # owner 31 Dec: the score of all 7 pages, else this engine


class OneCutOneReel(unittest.TestCase):
    A = "⚡ இருகூர், சூலூரில் நாளை மின்தடை: காலை 10 – மதியம் 3 மணி வரை"

    def test_posted_reel_is_seen_by_the_same_run(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("IG_RECENT[pg].insert(0, (ts, caption", src)
        self.assertIn("freshness.same_cut_areas(head, cap, ts, ta", src)

    def test_area_check_needs_both_texts_and_the_same_day(self):
        self.assertFalse(freshness.same_cut_areas(self.A, "", "2026-12-10", self.A, "", "2026-12-10"))
        self.assertFalse(freshness.same_cut_areas("நாளை மின்தடை", "x" * 50, "2026-12-10", "நாளை மின்தடை", "y" * 50, "2026-12-14"))

    def test_cancellation_is_other_news(self):
        self.assertFalse(freshness.same_cut_areas(self.A, "z" * 60, "2026-12-10", "⚡ இருகூர், சூலூரில் நாளை மின்தடை ரத்து", "z" * 60, "2026-12-10"))


class Dates(unittest.TestCase):
    def test_writer_adds_the_date_to_naalai(self):
        src = (ROOT / "research_free" / "run.py").read_text(encoding="utf-8")
        self.assertIn("daydate.add_dates(d, art=art)", src)
        import datetime
        import daydate
        self.assertIn("(டிசம்பர் 12)", daydate.written("சூலூரில் நாளை மின்தடை", datetime.date(2026, 12, 11)))


if __name__ == "__main__":
    unittest.main()
