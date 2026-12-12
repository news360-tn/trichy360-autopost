"""owner 12 Dec (deep audit): held news are rewritten by Claude Haiku when the free models fail (every page), and a picked news that is
ready and waiting its turn in the posting queue does not make the pick run red."""
import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))


class AutofixClaude12Dec(unittest.TestCase):
    def test_workflow_lets_claude_fix_every_held_news(self):
        yml = (ROOT / ".github" / "workflows" / "autofix.yml").read_text(encoding="utf-8")
        self.assertNotIn("AUTOFIX_CLAUDE: power_cut", yml)
        self.assertIn("ANTHROPIC_API_KEY", yml)

    def test_busy_free_writers_do_not_stop_claude(self):
        src = (ROOT / "research_free" / "autofix.py").read_text(encoding="utf-8")
        self.assertIn("if busy and not is_power_cut(row) and not llm.claude_available():", src)


@unittest.skipUnless((ROOT / "research_free" / "pick.py").exists(), "no pick flow on this page")
class PickQueue12Dec(unittest.TestCase):
    def setUp(self):
        import pick
        self.pick = pick
        self.rnd = {"decided": {"at": "2026-12-12T09:00:00+05:30", "ids": []}}
        self.at = dt.datetime(2026, 12, 12, 11, 0, tzinfo=pick.IST)

    def test_ready_news_in_queue_is_waiting(self):
        w = self.pick._in_queue(self.rnd, {"post_status": "Queued"}, at=self.at)
        self.assertIn("posting queue", w)

    def test_stuck_news_is_still_not_posted(self):
        late = self.at + dt.timedelta(hours=6)
        self.assertEqual(self.pick._in_queue(self.rnd, {"post_status": "Queued"}, at=late), "")

    def test_other_status_not_hidden(self):
        self.assertEqual(self.pick._in_queue(self.rnd, {"post_status": "Hold"}, at=self.at), "")
        self.assertEqual(self.pick._in_queue({}, {"post_status": "Queued"}, at=self.at), "")

    def test_picked_status_uses_it(self):
        k = "C1234567"
        rnd = dict(self.rnd, written=[k])
        row = {"source": "https://x/a", "story_id": "RN-9", "post_status": "Queued"}
        with mock.patch.object(self.pick, "pid_forms", lambda u: {k} if u else set()), \
             mock.patch.object(self.pick, "_never_posted", lambda r: ""), mock.patch.object(self.pick, "_waits", lambda r: ""), \
             mock.patch.object(self.pick, "now", lambda: self.at):
            st = self.pick.picked_status(rnd, [row])
        self.assertTrue(st[k].startswith("waiting RN-9"), st[k])


if __name__ == "__main__":
    unittest.main()
