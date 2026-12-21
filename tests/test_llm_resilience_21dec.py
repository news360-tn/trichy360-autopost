"""owner 21 Dec (7 pages: 14 Dec and 20-21 Dec 'all free models failed ... no free model answered: None'): one network timeout or
one unreadable answer must not put the best free model out for 30 minutes, and when every model is only paused for a short time the
call waits for the first one instead of failing the news."""
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
import llm      # noqa: E402


class Chain(unittest.TestCase):
    def setUp(self):
        llm.DEAD.clear()
        llm.PREFERRED[0] = None
        llm.DEADLINE[0] = None
        self.sleep = mock.patch.object(llm.time, "sleep", lambda s: llm.DEAD.clear() if s >= 20 else None)      # a long wait ends every pause
        self.sleep.start()
        self.addCleanup(self.sleep.stop)
        self.addCleanup(llm.DEAD.clear)

    def run_chain(self, fns):
        ch = [("p%d" % i, "m%d" % i, f, "k") for i, f in enumerate(fns)]
        with mock.patch.object(llm, "chain", lambda: list(ch)):
            return llm.ask_json("sys", "user")

    def test_timeout_is_tried_again_and_the_model_stays_usable(self):
        calls = []

        def flaky(model, system, user, key):
            calls.append(1)
            if len(calls) < 3:
                raise RuntimeError("HTTPSConnectionPool(host='generativelanguage.googleapis.com', port=443): Read timed out. (read timeout=60)")
            return '{"a": 1}'
        data, name = self.run_chain([flaky])
        self.assertEqual(data, {"a": 1})
        self.assertEqual(len(calls), 3)
        self.assertNotIn(("p0", "m0"), llm.DEAD)

    def test_timeout_three_times_pauses_only_minutes_not_half_an_hour(self):
        def down(model, system, user, key):
            raise RuntimeError("HTTPSConnectionPool(host='x'): Max retries exceeded")
        with self.assertRaises(RuntimeError):
            self.run_chain([down])
        left = llm.DEAD[("p0", "m0")] - time.time()
        self.assertLessEqual(left, llm.NET_PAUSE + 2)
        self.assertLess(left, 1800)

    def test_one_unreadable_answer_gets_a_second_try(self):
        calls = []

        def odd(model, system, user, key):
            calls.append(1)
            return "not json at all" if len(calls) == 1 else '{"ok": true}'
        data, _ = self.run_chain([odd])
        self.assertEqual(data, {"ok": True})
        self.assertNotIn(("p0", "m0"), llm.DEAD)

    def test_two_unreadable_answers_pause_ten_minutes_at_most(self):
        def junk(model, system, user, key):
            return "nope"
        with self.assertRaises(RuntimeError):
            self.run_chain([junk])
        self.assertLessEqual(llm.DEAD[("p0", "m0")] - time.time(), llm.POOR_PAUSE + 2)

    def test_every_model_paused_briefly_waits_instead_of_failing(self):
        calls = []

        def good(model, system, user, key):
            calls.append(1)
            return '{"x": 2}'
        llm.DEAD[("p0", "m0")] = time.time() + 30
        data, _ = self.run_chain([good])
        self.assertEqual(data, {"x": 2})
        self.assertEqual(len(calls), 1)

    def test_every_model_paused_long_fails_with_a_reason_not_None(self):
        def good(model, system, user, key):
            return "{}"
        llm.DEAD[("p0", "m0")] = time.time() + 6 * 3600
        with self.assertRaises(RuntimeError) as cm:
            self.run_chain([good])
        msg = str(cm.exception)
        self.assertTrue(msg.startswith("no free model answered:"))
        self.assertNotIn("None", msg)
        self.assertIn("paused", msg)


if __name__ == "__main__":
    unittest.main()
