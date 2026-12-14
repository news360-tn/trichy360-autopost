"""owner 14 Dec: the paid Claude backup has a per-run cap (120 calls unless CLAUDE_MAX_CALLS says otherwise) and stops for the
whole run after 'credit balance is too low' (logs: 'claude: anthropic 400/429' once per story); a Groq model whose context is too
small for the prompt is skipped before calling (allam-2-7b 400 'Please reduce the length', qwen 413 'Request too large')."""
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
import llm      # noqa: E402


class R:
    def __init__(self, code, text="", body=None):
        self.status_code, self.text, self._b = code, text, body or {}

    def json(self):
        return self._b

    def raise_for_status(self):
        pass


class ClaudeCap(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k"})
        self.env.start()
        self.addCleanup(self.env.stop)
        llm.CLAUDE_CALLS[0] = 0
        llm.CLAUDE_STOP[0] = ""
        self.addCleanup(llm.CLAUDE_STOP.__setitem__, 0, "")
        self.addCleanup(llm.CLAUDE_CALLS.__setitem__, 0, 0)

    def test_default_cap_is_120_with_env_override(self):
        def cap(**env):
            e = {k: v for k, v in os.environ.items() if k != "CLAUDE_MAX_CALLS"}
            r = subprocess.run([sys.executable, "-c", "import llm; print(llm.CLAUDE_MAX)"], cwd=ROOT / "research_free",
                               env=dict(e, **env), capture_output=True, text=True)
            return int(r.stdout.strip())
        self.assertEqual(cap(), 120)
        self.assertEqual(cap(CLAUDE_MAX_CALLS="7"), 7)

    def test_no_credit_stops_every_later_call_with_one_line(self):
        body = {"type": "error", "error": {"type": "invalid_request_error",
                                           "message": "Your credit balance is too low to access the Anthropic API."}}
        post = mock.Mock(return_value=R(400, "credit balance", body))
        with mock.patch.object(llm.requests, "post", post), mock.patch("builtins.print") as pr:
            with self.assertRaises(RuntimeError):
                llm.ask_claude("s", "u")
            self.assertFalse(llm.claude_available())
            for _ in range(3):      # the next stories do not call Anthropic again
                with self.assertRaises(RuntimeError):
                    llm.ask_claude("s", "u")
            llm.claude_fatal(RuntimeError("anthropic 400 Your credit balance is too low"))
        self.assertEqual(post.call_count, 1)
        self.assertEqual(sum("Claude backup cannot write" in str(c) for c in pr.call_args_list), 1)

    def test_rate_limit_is_not_a_stop(self):
        body = {"type": "error", "error": {"type": "rate_limit_error", "message": "Number of request tokens has exceeded your per-minute rate limit"}}
        with mock.patch.object(llm.requests, "post", return_value=R(429, "rate", body)):
            with self.assertRaises(RuntimeError):
                llm.ask_claude("s", "u")
        self.assertTrue(llm.claude_available())

    def test_a_stop_survives_the_autofix_counter_reset(self):
        llm.claude_fatal(RuntimeError("anthropic 400 Your credit balance is too low"))
        llm.CLAUDE_CALLS[0] = 0      # research_free/autofix.py sets the counter back for power cuts
        self.assertFalse(llm.claude_available())


class GroqFit(unittest.TestCase):
    def setUp(self):
        self.addCleanup(llm.GROQ_FIT.clear)

    def test_context_window_read_from_the_model_list(self):
        data = {"data": [{"id": "allam-2-7b", "context_window": 4096}, {"id": "openai/gpt-oss-120b", "context_window": 131072}]}
        with mock.patch.object(llm.requests, "get", return_value=R(200, "", data)), mock.patch.object(llm, "_log"):
            llm.groq_models("k")
        self.assertEqual(llm.GROQ_FIT["allam-2-7b"], 4096)

    def test_too_long_prompt_is_not_sent(self):
        llm.GROQ_FIT["allam-2-7b"] = 4096
        post = mock.Mock()
        with mock.patch.object(llm.requests, "post", post):
            with self.assertRaises(llm.TooLong):
                llm._groq("allam-2-7b", "rules", "செய்தி " * 3000, "k")
        post.assert_not_called()

    def test_short_prompt_used_when_only_it_fits(self):
        llm.GROQ_FIT["m"] = 3000
        sent = []

        def post(url, headers=None, json=None, timeout=None):
            sent.append(json["messages"][1]["content"])
            return R(200, "", {"choices": [{"message": {"content": "{}"}}]})
        with mock.patch.object(llm.requests, "post", post):
            llm._groq("m", "rules", "EXAMPLES " + "x" * 9000 + "\n\nTODAY (IST): 14 Dec\nARTICLE: news", "k")
        self.assertEqual(sent, ["TODAY (IST): 14 Dec\nARTICLE: news"])

    def test_413_limit_is_remembered(self):
        msg = "Request too large for model `qwen/qwen3.8-27b` on tokens per minute (TPM): Limit 6000, Requested 9100"
        with mock.patch.object(llm.requests, "post", return_value=R(413, msg)):
            with self.assertRaises(RuntimeError):
                llm._groq("qwen/qwen3.8-27b", "rules", "x" * 300, "k")
        self.assertEqual(llm.GROQ_FIT["qwen/qwen3.8-27b"], 6000)

    def test_chain_skips_the_small_model_and_keeps_it_for_short_prompts(self):
        llm.GROQ_FIT["small"] = 2000
        ok = mock.Mock(return_value='{"a": 1}')
        with mock.patch.object(llm, "chain", return_value=[("groq", "small", llm._groq, "k"), ("groq", "big", ok, "k")]), \
                mock.patch.object(llm, "_log"), mock.patch.object(llm.requests, "post") as post:
            data, name = llm.ask_json("rules", "x" * 30000)
        post.assert_not_called()
        self.assertEqual(name, "groq/big")
        self.assertNotIn(("groq", "small"), llm.DEAD)


if __name__ == "__main__":
    unittest.main()
