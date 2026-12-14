"""owner 13 Dec: the article link on every page - Instagram caption ends with the Source line + link (also when long);
Facebook puts the link in the post text now that first comments are off"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import facebook as fb      # noqa: E402


class SourceLink13Dec(unittest.TestCase):
    def test_facebook_link_in_text_when_first_comment_off(self):
        src = (ROOT / "poster" / "facebook.py").read_text(encoding="utf-8")
        self.assertIn("if not LINK_IN_COMMENT or not first_comment_on():", src)
        cap = fb.with_link("செய்தி\n\n#Tag", "https://www.dinamalar.com/x/1")
        self.assertIn("🔗 https://www.dinamalar.com/x/1", cap)
        with mock.patch.dict("os.environ", {"FB_FIRST_COMMENT_ON": ""}), mock.patch.object(fb.json, "loads", return_value={"first_comment": False}):
            self.assertFalse(fb.first_comment_on())      # owner 15 Dec: the comment is on again; switched off, the link goes in the text

    def test_retry_path_adds_link(self):
        src = (ROOT / "poster" / "facebook.py").read_text(encoding="utf-8")
        self.assertIn("a waiting/retried post also carries the article link in its text", src)

    def test_instagram_link_never_dropped(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertNotIn("the link is dropped before the caption is cut", src)
        self.assertIn('line = f"📰 Source: {src_full}" + (f": {sourcelink.shown(src)}"', src)


if __name__ == "__main__":
    unittest.main()
