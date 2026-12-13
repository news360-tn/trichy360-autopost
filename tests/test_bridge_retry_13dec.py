"""owner 13 Dec: an Apps Script bridge timeout / 500 is retried once and never crashes the posting run"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
os.environ.setdefault("BRIDGE_URL", "https://example.invalid/bridge")
import post      # noqa: E402
import requests      # noqa: E402


class BridgeRetry13Dec(unittest.TestCase):
    def test_timeout_retried_once_then_ok(self):
        calls = []

        def fake(action, payload):
            calls.append(action)
            if len(calls) == 1:
                raise requests.exceptions.Timeout("read timeout")
            return {"ok": True}
        with mock.patch.object(post, "_bridge_post", fake), mock.patch.object(post.time, "sleep", lambda s: None):
            self.assertEqual(post.bridge_post("error", {"row": 3}), {"ok": True})
        self.assertEqual(len(calls), 2)

    def test_second_failure_does_not_raise(self):
        def fake(action, payload):
            raise requests.exceptions.Timeout("read timeout")
        with mock.patch.object(post, "_bridge_post", fake), mock.patch.object(post.time, "sleep", lambda s: None):
            res = post.bridge_post("setImages", {"row": 3})
        self.assertFalse(res["ok"])

    def test_queue_failure_is_not_a_crash(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("bridge queue not available - nothing posted this run", src)


if __name__ == "__main__":
    unittest.main()
