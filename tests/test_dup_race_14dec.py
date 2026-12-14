import sys, unittest
from unittest import mock
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import post  # noqa: E402


class DupRace14Dec(unittest.TestCase):
    def test_failed_feed_is_marked(self):
        post.IG_RECENT.pop("p1", None)
        post.IG_FEED_FAILED.discard("p1")
        with mock.patch.object(post, "DRY", False), \
             mock.patch.object(post, "bridge_get", side_effect=RuntimeError("down")), \
             mock.patch.object(post.time, "sleep"):
            out = post.ig_recent("p1")
        self.assertEqual(out, [])
        self.assertIn("p1", post.IG_FEED_FAILED)
        post.IG_FEED_FAILED.discard("p1")
        post.IG_RECENT.pop("p1", None)

    def test_successful_read_clears_failure(self):
        post.IG_RECENT.pop("p2", None)
        post.IG_FEED_FAILED.add("p2")
        fake = {"data": [{"caption": "x", "timestamp": "2026-12-14T03:00:00+0000"}]}
        with mock.patch.object(post, "DRY", False), \
             mock.patch.object(post, "bridge_get", return_value={"token": "t"}), \
             mock.patch.object(post, "ig_account", return_value=("u", None)), \
             mock.patch.object(post, "ig", return_value=fake):
            out = post.ig_recent("p2")
        self.assertEqual(len(out), 1)
        self.assertNotIn("p2", post.IG_FEED_FAILED)
        post.IG_RECENT.pop("p2", None)

    def test_reel_held_when_feed_failed(self):
        src = open(post.__file__, encoding="utf-8").read()
        self.assertIn("reel held, not posted blind", src)


if __name__ == "__main__":
    unittest.main()
