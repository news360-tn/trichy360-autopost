"""owner 9 Dec: a Facebook limit (368) with no stated time pauses the page 6 hours; old (expired) news is told to the Sheet once;
news that is only waiting for Facebook does not start the next run in 2 minutes"""
import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))

WHY_368 = ("Facebook video_reels: 400 368/1390008 We limit how often you can post, comment or do other things in a given amount of time "
           "in order to help protect the community from spam. You can try again later.")


class FacebookPause9Dec(unittest.TestCase):
    def test_368_without_a_time_pauses_6_hours(self):
        import facebook
        importlib.reload(facebook)
        self.assertEqual(facebook.BLOCK_PAUSE_H, 6)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(facebook, "STATE", Path(d)):
            facebook._pause("trichy", WHY_368)
            until = facebook.dt.datetime.fromisoformat(json.loads((Path(d) / "_paused-trichy.json").read_text())["until"])
            self.assertAlmostEqual((until - facebook._now()).total_seconds() / 3600, 6, delta=0.05)
            self.assertIn("paused until", facebook.gate("trichy", {"urgent": True}))      # urgent news waits too while paused
            facebook._pause("trichy", "You're temporarily blocked. Please try again in 3 hours.")      # Meta's own time still wins
            until = facebook.dt.datetime.fromisoformat(json.loads((Path(d) / "_paused-trichy.json").read_text())["until"])
            self.assertAlmostEqual((until - facebook._now()).total_seconds() / 3600, 3, delta=0.05)

    def test_workflow_settings(self):
        wf = (ROOT / ".github/workflows/post.yml").read_text(encoding="utf-8")
        self.assertIn('git add -f poster/expired', wf)      # the expired markers are kept between runs
        self.assertIn('nothing new to post now', wf)
        new_page = ROOT.name.split("360")[0] in ("erode", "karur", "salem", "tirupur", "trichy")
        if new_page:
            self.assertIn('FB_GAP_MIN: "90"', wf)
            self.assertIn('FB_TOP_PER_DAY: "8"', wf)
            self.assertIn('FB_URGENT_GAP_MIN: "60"', wf)


class ExpiredOnce9Dec(unittest.TestCase):
    def setUp(self):
        import post
        import expired
        self.post, self.expired = post, expired
        self.tmp = tempfile.TemporaryDirectory()
        self.p = [mock.patch.object(expired, "DIR", Path(self.tmp.name)), mock.patch.object(post, "_EXPIRE_OFF", [])]
        for p in self.p:
            p.start()
        self.post._SKIPPED.clear()

    def tearDown(self):
        for p in self.p:
            p.stop()
        self.tmp.cleanup()
        self.post._SKIPPED.clear()

    def row(self, sid):
        return {"story_id": sid, "row": 5, "researched": "01 Dec 2026, 10:00", "headline_ta": "பழைய செய்தி", "headline_en": "old news",
                "images": "x", "slides_spec": "y"}

    def test_mark_says_new_once(self):
        self.assertTrue(self.expired.mark("instagram", "pg", "RN-1", "old"))
        self.assertFalse(self.expired.mark("instagram", "pg", "RN-1", "old"))

    def test_sheet_told_once_across_runs(self):
        with mock.patch.object(self.post, "bridge_post") as bp:
            self.assertFalse(self.post.ready(self.row("RN-7")))
            self.post._SKIPPED.clear()      # the next run (a new process) - the saved marker remains
            self.assertFalse(self.post.ready(self.row("RN-7")))
            self.assertEqual(bp.call_count, 1)

    def test_unknown_action_stops_asking_in_this_run(self):
        with mock.patch.object(self.post, "bridge_post", side_effect=RuntimeError("bridge expire: unknown action expire")) as bp:
            for i in range(5):
                self.assertFalse(self.post.ready(self.row(f"RN-{100 + i}")))
            self.assertEqual(bp.call_count, 1)


if __name__ == "__main__":
    unittest.main()
