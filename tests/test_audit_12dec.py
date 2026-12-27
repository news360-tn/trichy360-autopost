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


class TomorrowIsLate12Dec(unittest.TestCase):
    """owner 12 Dec (Kovai Minnal comparison): our Coimbatore power-cut reel at 00:41 on 11 Dec said நாளை for an 11 Dec cut"""

    def setUp(self):
        import freshness
        self.f = freshness
        self.now = dt.datetime(2026, 12, 11, 0, 41, tzinfo=freshness.IST)

    def test_tomorrow_that_is_today(self):
        why = self.f.tomorrow_is_late(["இருகூர், சூலூரில் நாளை (டிசம்பர் 11) மின்தடை"], "2026-12-10", self.now)
        self.assertIn("today", why)

    def test_real_tomorrow_is_fine(self):
        self.assertEqual(self.f.tomorrow_is_late(["சூலூரில் நாளை (டிசம்பர் 12) மின்தடை"], "2026-12-10", self.now), "")

    def test_no_date_from_yesterdays_paper(self):
        self.assertIn("paper of", self.f.tomorrow_is_late(["சூலூரில் நாளை மின்தடை"], "2026-12-10", self.now))
        self.assertEqual(self.f.tomorrow_is_late(["சூலூரில் இன்று மின்தடை"], "2026-12-10", self.now), "")

    def test_writer_sends_it_back(self):
        import run
        d = {"tamil_headline": "சூலூரில் நாளை (டிசம்பர் 11) மின்தடை", "reel_script": "", "slides_spec": {}}
        with mock.patch.object(self.f, "tomorrow_is_late", lambda shown, pub: self.f.tomorrow_is_late.__wrapped__(shown, pub, self.now)
                               if hasattr(self.f.tomorrow_is_late, "__wrapped__") else "says நாளை but its day (11 Dec) is today"):
            self.assertTrue(run.day_problems(d, {"published": "2026-12-10"})[0].startswith("day word wrong"))
        src = (ROOT / "research_free" / "run.py").read_text(encoding="utf-8")
        self.assertEqual(src.count("+ day_problems(d, art)"), 1)      # owner 27 Dec: one judge() for the free drafts, the repairs and the Claude drafts
        self.assertGreaterEqual(src.count("= judge(d, art"), 3)

    def test_own_words_rule(self):
        self.assertIn("OWN WORDS", (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8"))


class ReelLength12Dec(unittest.TestCase):
    """owner 12 Dec: ~5,200 reels - 35-45 s gets the best median views, 55 s+ the worst; sentence 1 of 6-9 words (1-5 lowest views)"""

    def test_limits(self):
        import json
        c = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual((60, 66), (c["reach"]["script_min_words"], c["reach"]["script_max_words"]))
        self.assertEqual(62, c["power_cut"]["script_max_words"])      # owner 22 Dec: the power-cut VOICE budget (45 s); every area stays on screen and in the caption

    def test_rules(self):
        rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
        self.assertIn("6-9 words, about 3 seconds", rules)
        self.assertNotIn("5-7 words", rules)
        self.assertIn("60-66 words", rules)
        self.assertNotIn("70-160 words", rules)
        self.assertIn("40-45 seconds", rules)      # owner 20 Dec: 40-45 s reels


class CompleteStory12Dec(unittest.TestCase):
    """owner 12 Dec 23:55: shorter must NEVER mean an incomplete story"""

    def d(self, rs, loc="சூலூர்", hl1="சூலூரில் 5 பேர் கைது"):
        return {"reel_script": rs, "tamil_headline": hl1, "slides_spec": {"loc": loc, "hl1": hl1, "hl2": ""}}

    def test_complete_script_passes(self):
        import validate
        self.assertEqual(validate.script_story_problems(self.d("சூலூரில் 5 பேர் கைது செய்யப்பட்டனர். போலீசார் விசாரணை.")), [])

    def test_missing_place_is_sent_back(self):
        import validate
        p = validate.script_story_problems(self.d("5 பேர் கைது செய்யப்பட்டனர். போலீசார் விசாரணை."))
        self.assertTrue(any("never says the place" in x for x in p))

    def test_missing_headline_number_is_sent_back(self):
        import validate
        p = validate.script_story_problems(self.d("சூலூரில் பலர் கைது செய்யப்பட்டனர்."))
        self.assertTrue(any("key number" in x for x in p))

    def test_year_is_not_required(self):
        import validate
        d = self.d("சூலூரில் 5 பேர் கைது.", hl1="சூலூரில் 5 பேர் கைது 2026")
        self.assertEqual(validate.script_story_problems(d), [])

    def test_rules_and_validator_wired(self):
        rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
        self.assertIn("COMPLETE STORY, ALWAYS", rules)
        self.assertIn("ONLY by dropping repetition and side details", rules)
        src = (ROOT / "research_free" / "validate.py").read_text(encoding="utf-8")
        self.assertIn("p += script_story_problems(d)", src)
        self.assertIn("if not rs.endswith(LAST):", src)      # the follow line is still required
