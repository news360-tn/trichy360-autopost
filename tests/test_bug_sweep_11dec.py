"""owner 11 Dec bug sweep: a picked news held back by the page's daily cap is a wait on purpose (Salem pick run 48816708951 went red for
RN-701); a news stuck in 'Awaiting images' 24 h after filing is set to Expired once (Erode RN-668, Tirupur RN-707)."""
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import expired      # noqa: E402
import post      # noqa: E402


def filed(hours):
    t = datetime.now(post.IST) - timedelta(hours=hours)
    return t.strftime("%d %b %Y, %H:%M")


class ExpireStuck(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.object(expired, "DIR", Path(self.tmp.name))
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(post._EXPIRE_OFF.clear)

    def row(self, **kw):
        r = {"row": "12", "story_id": "RN-668", "post_status": "Awaiting images", "researched": filed(30), "headline_ta": "கார் விபத்து",
             "headline_en": "car crash", "post_to": ""}
        r.update(kw)
        return r

    def test_old_awaiting_row_expired_once(self):
        with mock.patch.object(post, "filed_at", lambda r: datetime.now(post.IST) - timedelta(hours=30)), \
             mock.patch.object(post, "bridge_post") as bp:
            self.assertEqual(post.expire_stuck([self.row()]), 1)
            bp.assert_called_once_with("expire", {"row": "12", "story_id": "RN-668"})
            self.assertEqual(post.expire_stuck([self.row()]), 0)      # the marker: the Sheet is told once

    def test_fresh_queued_or_rowless_left_alone(self):
        with mock.patch.object(post, "bridge_post") as bp:
            with mock.patch.object(post, "filed_at", lambda r: datetime.now(post.IST) - timedelta(hours=3)):
                post.expire_stuck([self.row()])
            with mock.patch.object(post, "filed_at", lambda r: datetime.now(post.IST) - timedelta(hours=30)):
                post.expire_stuck([self.row(post_status="Queued"), self.row(row="")])      # old bridge: no row number in 'recent'
            bp.assert_not_called()

    def test_old_bridge_asked_once(self):
        with mock.patch.object(post, "filed_at", lambda r: datetime.now(post.IST) - timedelta(hours=30)), \
             mock.patch.object(post, "bridge_post", side_effect=RuntimeError("unknown action expire")) as bp:
            post.expire_stuck([self.row(), self.row(story_id="RN-707", row="13")])
            self.assertEqual(bp.call_count, 1)

    def test_recent_list_carries_the_row(self):
        self.assertIn("return { row: r.row, story_id: r.story_id", (ROOT / "apps_script" / "Code.gs").read_text(encoding="utf-8"))


@unittest.skipUnless((ROOT / "research_free" / "pick.py").exists(), "no pick round on this page")
class PickDailyCap(unittest.TestCase):
    def test_daily_cap_is_a_wait(self):
        import pick
        row = {"story_id": "RN-701", "headline_ta": "ஏரியில் கிராவல் மண் கடத்தல்"}
        with mock.patch.object(post, "prime_wait", return_value=""), mock.patch.object(post, "is_priority_news", return_value=False), \
             mock.patch.object(post, "news_today", return_value=post.SOFT_CAP):
            self.assertIn("daily cap", pick._waits(row))
        with mock.patch.object(post, "prime_wait", return_value=""), mock.patch.object(post, "is_priority_news", return_value=False), \
             mock.patch.object(post, "news_today", return_value=post.SOFT_CAP - 1):
            self.assertEqual(pick._waits(row), "")
        with mock.patch.object(post, "prime_wait", return_value=""), mock.patch.object(post, "is_priority_news", return_value=True), \
             mock.patch.object(post, "news_today", return_value=post.SOFT_CAP + 5):
            self.assertEqual(pick._waits(row), "")      # urgent news is not held by the cap


WHY_368 = ("Facebook video_reels: 400 368/1390008 We limit how often you can post, comment or do other things in a given amount of time "
           "in order to help protect the community from spam. You can try again later.")


class FacebookBackoff(unittest.TestCase):
    def test_repeated_limit_doubles_the_wait_up_to_24h(self):
        import json as _json
        import tempfile
        import facebook
        with tempfile.TemporaryDirectory() as d, mock.patch.object(facebook, "STATE", Path(d)):
            f = Path(d) / "_paused-x.json"

            def left():
                until = facebook.dt.datetime.fromisoformat(_json.loads(f.read_text())["until"])
                return round((until - facebook._now()).total_seconds() / 3600)
            facebook._pause("x", WHY_368)
            self.assertEqual(left(), 6)
            facebook._pause("x", WHY_368)      # refused again right after the pause
            self.assertEqual(left(), 12)
            facebook._pause("x", WHY_368)
            self.assertEqual(left(), 24)
            facebook._pause("x", WHY_368)
            self.assertEqual(left(), 24)      # never more than a day
            old = (facebook._now() - facebook.dt.timedelta(hours=20)).isoformat()
            f.write_text(_json.dumps({"until": old, "hours": 24}))      # a quiet day after the last pause: back to 6 h
            facebook._pause("x", WHY_368)
            self.assertEqual(left(), 6)


if __name__ == "__main__":
    unittest.main()
