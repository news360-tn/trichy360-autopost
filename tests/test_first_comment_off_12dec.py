"""owner 12 Dec: no first comment on Instagram or Facebook (the 📰 Source line stays in the caption)."""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))


class FirstCommentOff12Dec(unittest.TestCase):
    def test_config_off(self):
        self.assertIs(json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["first_comment"], False)

    def test_facebook_follows_it(self):
        import facebook
        with mock.patch.dict(os.environ, {"FB_FIRST_COMMENT_ON": ""}):
            self.assertFalse(facebook.first_comment_on())

    def test_instagram_follows_it(self):
        import post
        with mock.patch.dict(post.CONFIG, {"first_comment": False}), mock.patch.object(post, "ig") as ig:
            post.first_comment("tok", "M1", "RN-1", {"source": "https://www.dinamalar.com/x"})
        ig.assert_not_called()


if __name__ == "__main__":
    unittest.main()
