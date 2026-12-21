"""owner 21 Dec: news held for 'location is only the district', 'location unknown', or a known issue english_in_voice /
guilt_word_before_verdict used to wait for the 24-hour limit and expire (31 + 5 stories 9-21 Dec); autofix now writes them again from the
article with the exact problem told to the writer. The new draft must pass the SAME hold checks - nothing is relaxed."""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import post      # noqa: E402
import autofix      # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime.now(IST)


def row(**k):
    r = {"story_id": "RN-9", "row": 10, "source": "https://www.dinamalar.com/news/a/1", "published": NOW.isoformat(),
         "verification": "DRAFT (x) - fact-check: no problems found", "headline_ta": "தலைப்பு", "caption": "c", "reel_script": "s",
         "location": "திருச்சி மாவட்டம்", "images": "https://img/1.jpg"}
    r.update(k)
    return r


class Holds(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.p = [mock.patch.object(autofix, "FIX", self.tmp), mock.patch.object(autofix, "TRIES", self.tmp / "_tries.json"),
                  mock.patch.object(post, "FIXED_DIR", self.tmp), mock.patch.object(post, "page_done", return_value=False)]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def test_location_and_known_issue_holds_are_candidates(self):
        holds = {"RN-1": "held: location is only the district - the town from the article is missing", "RN-2": "held: location unknown",
                 "RN-3": "", "RN-4": "held: POCSO news: the place is told in detail", "RN-5": ""}
        base = {"RN-3": "known issue english_in_voice: voice script has English words the voice skips (ESI)",
                "RN-5": "known issue something_else: x"}
        rows = [row(story_id=k) for k in holds]
        with mock.patch.object(post, "news_hold", side_effect=lambda r: holds[r["story_id"]]), \
                mock.patch.object(post, "_skip_reason_base", side_effect=lambda r: base.get(r["story_id"], "")):
            got = [r["story_id"] for r in autofix.candidates(rows, NOW)]
        self.assertEqual(sorted(got), ["RN-1", "RN-2", "RN-3"])      # POCSO and unknown issues are never rewritten here

    def test_writer_is_told_the_problem_and_the_new_draft_is_checked_again(self):
        story = {"tamil_headline": "நல்ல தலைப்பு", "english_headline": "Good", "caption": "cap", "reel_script": "இ.எஸ்.ஐ மருத்துவமனை",
                 "location": "லால்குடி, திருச்சி மாவட்டம்", "slides_spec": {"v": 3, "slides": []}, "verification": "DRAFT (y) - fact-check: no problems found"}
        r0 = row()
        why = "known issue english_in_voice: voice script has English words the voice skips (ESI, UKT)"
        calls = {"n": 0}

        def hold(rr):      # held before, clean after the rewrite
            calls["n"] += 1
            return "" if rr.get("caption") == "cap" else ""
        with mock.patch.object(autofix.allnews, "article_any", return_value={"title": "t", "text": "x"}), \
                mock.patch.object(autofix.run, "write", return_value=({}, "y", [], 1)), \
                mock.patch.object(autofix.collect, "file_story", return_value=(story, "")), \
                mock.patch.object(post, "news_hold", return_value=""), \
                mock.patch.object(post, "_skip_reason_base", return_value=""):
            fixed, err = autofix.rewrite(r0, NOW, why)
        self.assertEqual(err, "")
        self.assertEqual(fixed["reel_script"], "இ.எஸ்.ஐ மருத்துவமனை")
        self.assertIn("ESI", autofix.run.EXTRA[0])
        self.assertIn("Tamil letters", autofix.run.EXTRA[0])

    def test_a_draft_that_is_still_held_is_not_used(self):
        story = {"tamil_headline": "தலைப்பு", "english_headline": "T", "caption": "cap", "reel_script": "ESI hospital", "location": "திருச்சி மாவட்டம்",
                 "slides_spec": {"v": 3, "slides": []}, "verification": "DRAFT - fact-check: no problems found"}
        with mock.patch.object(autofix.allnews, "article_any", return_value={"title": "t", "text": "x"}), \
                mock.patch.object(autofix.run, "write", return_value=({}, "y", [], 1)), \
                mock.patch.object(autofix.collect, "file_story", return_value=(story, "")), \
                mock.patch.object(post, "news_hold", return_value=""), \
                mock.patch.object(post, "_skip_reason_base", return_value="known issue english_in_voice: voice script has English words (ESI)"):
            fixed, err = autofix.rewrite(row(), NOW, "known issue english_in_voice: x")
        self.assertIsNone(fixed)
        self.assertIn("still held", err)


if __name__ == "__main__":
    unittest.main()
