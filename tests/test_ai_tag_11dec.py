"""owner 11 Dec: a small "AI Illustration" label under the logo on news reels whose picture the AI made. The AI picture's link
carries "#ai" (research_free/collect.py, poster/post.py auto_images); the mark is removed before any download; real photos, the
owner's pictures and the designed plain background never get the label."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "reel"))
import post  # noqa: E402

try:
    import reel4  # noqa: E402
except Exception:      # the test machine has no browser library: the source checks below still run
    reel4 = None

U = "https://pub-x.r2.dev/p/20261211/abc.jpg"


class Marking(unittest.TestCase):
    def test_ai_link_and_bare_link(self):
        self.assertEqual(post.ai_link(U), U + "#ai")
        self.assertEqual(post.ai_link(U + "#ai"), U + "#ai")
        self.assertEqual(post.ai_link("NOIMAGE"), "NOIMAGE")
        self.assertEqual(post.bare_link(U + "#ai"), U)
        self.assertEqual(post.bare_link(U), U)

    def test_collect_marks_only_ai_pictures(self):
        src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
        self.assertIn("def ai_link(", src)
        self.assertEqual(src.count("ai_link(_upload_image(data))"), 2)      # the AI pictures (reel + wide carousel picture)
        self.assertNotIn("ai_link(_upload_image(b)", src)                   # the article's real photos are never marked
        back = (ROOT / "research_free" / "backend_news.py").read_text(encoding="utf-8")
        self.assertNotIn("ai_link", back)                                    # the owner's own picture is never marked

    def test_auto_images_marks_ai_not_real(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        # owner 14 Dec: the link is kept first (a failed setImages re-uses it) - the wide picture and the normal picture
        self.assertEqual(src.count('u = ai_link(upload(f, "image"))'), 2)
        self.assertNotIn('f"real_{k}.jpg"', src)      # owner 16 Dec: the source paper's photos are never used (real-photo code removed)


class Stripping(unittest.TestCase):
    def test_downloads_use_the_bare_link(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("requests.get(bare_link(u), timeout=120)", src)
        low = (ROOT / "poster" / "lowcar.py").read_text(encoding="utf-8")
        self.assertIn('str(u).split("#", 1)[0] for u in imgs', low)

    def test_website_links_are_bare(self):
        import website
        self.assertEqual(website.images_of({"images": json.dumps([U + "#ai", "NOIMAGE"])}), [U])


class Shown(unittest.TestCase):
    def test_ai_pictures(self, tmp=None):
        row = {"images": json.dumps([U + "#ai"])}
        self.assertTrue(post.ai_pictures(row, [Path("/w/img1.jpg")]))
        self.assertFalse(post.ai_pictures(row, [Path("/w/plain_bg.jpg")]))      # the picture could not be downloaded
        self.assertFalse(post.ai_pictures({"images": json.dumps([U])}, [Path("/w/img1.jpg")]))      # a real photo
        self.assertFalse(post.ai_pictures({"images": '["NOIMAGE"]'}, [Path("/w/plain_bg.jpg")]))
        self.assertFalse(post.ai_pictures({"images": json.dumps([U, U + "#ai"])}, [Path("/w/img1.jpg")]))
        self.assertTrue(post.ai_pictures({"images": json.dumps([U, U + "#ai"])}, [Path("/w/img1.jpg"), Path("/w/img2.jpg")]))
        self.assertFalse(post.ai_pictures({"images": "not json"}, [Path("/w/img1.jpg")]))

    def test_render_reel_passes_the_flag_and_config(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn('rs["ai_pics"] = ai_pictures(row, images)', src)
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertIs(cfg.get("reel_ai_tag"), True)

    def test_reel4_label_source(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("AI Illustration", src)
        self.assertIn("{AI_TAG_HTML if tag else \"\"}", src)
        self.assertIn("if(al_)al_.style.opacity=live", src)      # hidden on the end card
        chip = (ROOT / "reel" / "newsdesign.py").read_text(encoding="utf-8")
        self.assertIn("!document.getElementById('ailbl')", chip)      # the small BREAKING tag never sits on the label

    @unittest.skipIf(reel4 is None, "reel4 needs the browser library")
    def test_reel4_label_only_with_ai_pictures(self):
        self.assertTrue(reel4.ai_tag_on({"ai_pics": True}))
        self.assertFalse(reel4.ai_tag_on({"ai_pics": False}))
        self.assertFalse(reel4.ai_tag_on({}))
        self.assertTrue('id="ailbl"' in reel4.AI_TAG_HTML and "#pin{max-width:680px}" in reel4.AI_TAG_CSS)


if __name__ == "__main__":
    unittest.main()
