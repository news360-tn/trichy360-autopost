"""owner 8 Dec: every automatic Instagram / Facebook post carries Meta's "AI info" label, set at posting time only
(Instagram is_ai_generated on the post's container - never on carousel children or stories); the label never stops a post."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import post  # noqa: E402


class AiLabel8Dec(unittest.TestCase):
    def setUp(self):
        self._ig, self._cfg, self._loc = post.ig, dict(post.CONFIG), post.LOC_ID
        post.AI_LABEL_REFUSED[0] = False
        post.LOC_ID = ""
        post.CONFIG.pop("ai_label", None)

    def tearDown(self):
        post.ig, post.LOC_ID = self._ig, self._loc
        post.CONFIG.clear(); post.CONFIG.update(self._cfg)
        post.AI_LABEL_REFUSED[0] = False

    def test_label_on_posts_not_on_stories_or_children(self):
        self.assertEqual(post.with_ai_label({"media_type": "REELS"})["is_ai_generated"], "true")
        self.assertEqual(post.with_ai_label({"media_type": "CAROUSEL"})["is_ai_generated"], "true")
        self.assertEqual(post.with_ai_label({"image_url": "x"})["is_ai_generated"], "true")
        self.assertNotIn("is_ai_generated", post.with_ai_label({"media_type": "STORIES"}))
        self.assertNotIn("is_ai_generated", post.with_ai_label({"image_url": "x", "is_carousel_item": "true"}))

    def test_switch_off_in_config(self):
        post.CONFIG["ai_label"] = False
        self.assertNotIn("is_ai_generated", post.with_ai_label({"media_type": "REELS"}))

    def test_container_sent_with_label(self):
        sent = []
        post.ig = lambda m, path, tok, **p: sent.append(p) or {"id": "c1"}
        cid, _, _ = post.create_with_collab("u", "t", {"media_type": "REELS", "video_url": "v"}, False)
        self.assertEqual(cid, "c1")
        self.assertEqual(sent[0]["is_ai_generated"], "true")

    def test_refused_label_never_stops_the_post(self):
        sent = []
        def ig(m, path, tok, **p):
            sent.append(dict(p))
            if p.get("is_ai_generated"):
                raise RuntimeError("400 (#100) Invalid parameter is_ai_generated")
            return {"id": "c2"}
        post.ig = ig
        cid, _, _ = post.create_with_collab("u", "t", {"media_type": "REELS", "video_url": "v"}, False)
        self.assertEqual(cid, "c2")
        self.assertNotIn("is_ai_generated", sent[-1])
        self.assertFalse(post.ai_label_on())      # not tried again in this run


if __name__ == "__main__":
    unittest.main()
