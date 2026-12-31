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
        post.CONFIG.pop("meta_ai_label", None)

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
        post.CONFIG["meta_ai_label"] = False
        self.assertNotIn("is_ai_generated", post.with_ai_label({"media_type": "REELS"}))

    def test_container_sent_with_label(self):
        sent = []
        post.ig = lambda m, path, tok, **p: sent.append(p) or {"id": "c1"}
        cid, _, _ = post.create_with_collab("u", "t", {"media_type": "REELS", "video_url": "v"}, False)
        self.assertEqual(cid, "c1")
        self.assertEqual(sent[0]["is_ai_generated"], "true")

    def test_refused_label_stops_the_post(self):
        sent = []
        def ig(m, path, tok, **p):
            sent.append(dict(p))
            if p.get("is_ai_generated"):
                raise RuntimeError("400 (#100) Invalid parameter is_ai_generated")
            return {"id": "c2"}
        post.ig = ig
        with self.assertRaises(RuntimeError):      # owner 31 Dec: never on Instagram without its AI label (stops_the_post_31dec)
            post.create_with_collab("u", "t", {"media_type": "REELS", "video_url": "v"}, False)
        self.assertEqual(len(sent), 1)


if __name__ == "__main__":
    unittest.main()


class AiLabelOtherErrors8Dec(AiLabel8Dec):
    def test_other_error_still_raises_and_keeps_the_label(self):
        def ig(m, path, tok, **p):
            raise RuntimeError("400 (#9004) media download failed")
        post.ig = ig
        with self.assertRaises(RuntimeError):
            post.create_with_collab("u", "t", {"media_type": "REELS", "video_url": "v"}, False)
        self.assertTrue(post.ai_label_on())      # the label was not the problem - kept for the next post

    def test_plain_invalid_parameter_is_not_retried_without_label(self):
        sent = []
        def ig(m, path, tok, **p):
            sent.append(dict(p))
            if p.get("is_ai_generated"):
                raise RuntimeError("400 (#100) Invalid parameter")
            return {"id": "c3"}
        post.ig = ig
        with self.assertRaises(RuntimeError):      # owner 31 Dec: held, not posted without the label
            post.create_with_collab("u", "t", {"media_type": "CAROUSEL", "children": "a,b"}, False)
        self.assertEqual(len(sent), 1)


class AiLabelDailyPosts8Dec(unittest.TestCase):
    """rasipalan / gold rate (and top 5 / lanes through them) get the label on the post container only"""
    def _mod(self, name, folder):
        sys.path.insert(0, str(ROOT / folder))
        import importlib
        return importlib.import_module(name)

    def test_daily_modules(self):
        for name, folder in (("rasi_daily", "rasipalan"), ("gold_daily", "goldrate")):
            m = self._mod(name, folder)
            raw, m.AI_LABEL[0] = m._ig_raw, None
            sent = []
            def fake(method, path, token, **p):
                sent.append(dict(p))
                if p.get("is_ai_generated") and len(sent) > 3:
                    raise RuntimeError("Instagram x/media: {'message': 'Invalid parameter', 'code': 100}")
                return {"id": "c"}
            m._ig_raw = fake
            try:
                m.ig("POST", "u/media", "t", media_type="REELS", video_url="v")
                m.ig("POST", "u/media", "t", image_url="i", is_carousel_item="true")
                m.ig("GET", "u/media", "t", fields="caption")
                self.assertEqual(sent[0].get("is_ai_generated"), "true", name)
                self.assertNotIn("is_ai_generated", sent[1], name)
                self.assertNotIn("is_ai_generated", sent[2], name)
                self.assertEqual(m.ig("POST", "u/media", "t", media_type="CAROUSEL", children="a")["id"], "c")      # refused -> posted without
                self.assertNotIn("is_ai_generated", sent[-1], name)
                self.assertFalse(m.AI_LABEL[0], name)
            finally:
                m._ig_raw, m.AI_LABEL[0] = raw, None


class SeparateSwitch8Dec(unittest.TestCase):
    def test_old_visible_ai_line_switch_does_not_turn_off_the_meta_label(self):
        import json
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertIsNot(cfg.get("meta_ai_label", True), False)      # the Meta label is on for this page
        old, post.CONFIG["ai_label"] = post.CONFIG.get("ai_label"), False
        try:
            self.assertEqual(post.with_ai_label({"media_type": "REELS"}).get("is_ai_generated"), "true")
        finally:
            post.CONFIG["ai_label"] = old
