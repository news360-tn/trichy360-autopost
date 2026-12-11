"""owner 11 Dec: a carousel news got ONE wide picture but kept its 3 reel prompts, so the bridge (picture for EVERY prompt) left it in
"Awaiting images" and it never reached the 09:00 / 18:00 carousel. It now keeps only the prompt its wide picture was made from."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import collect      # noqa: E402
import imagegen      # noqa: E402
import realphoto      # noqa: E402


class CarouselPrompt(unittest.TestCase):
    def run_images(self, carousel):
        st = {"english_headline": "Tomato price falls", "tamil_headline": "தக்காளி விலை சரிவு", "source": "https://x.in/a/9",
              "prompts": "first scene\n---\nsecond scene\n---\nthird scene", "note": ""}
        env = {"AUTO_IMAGES": "1", "FAL_KEY": "x"}
        with mock.patch.dict(os.environ, env), mock.patch.object(collect, "DRY", False), \
                mock.patch.object(collect, "pictures_per_reel", return_value=3), \
                mock.patch.object(collect, "carousel_story", return_value=carousel), \
                mock.patch.object(collect, "reuse_images", return_value=[]), \
                mock.patch.object(collect, "_upload_image", side_effect=lambda b: "https://cdn.example/p.jpg"), \
                mock.patch.object(realphoto, "for_story", return_value=([], "")), \
                mock.patch.object(imagegen, "generate_wide", return_value=b"jpg"), \
                mock.patch.object(imagegen, "generate", return_value=b"jpg"), \
                mock.patch.object(imagegen, "matches", return_value=True):
            collect.IMG_DOWN[0] = False
            collect.make_images([st])
        return st

    def test_carousel_news_keeps_one_prompt_for_its_one_picture(self):
        st = self.run_images(True)
        prompts = [p for p in str(st["prompts"]).split("\n---\n") if p.strip()]
        self.assertEqual(len(st["images"]), 1)
        self.assertEqual(prompts, ["first scene"])      # the bridge check: len(images) >= len(prompts) -> Queued
        self.assertTrue(st["note"].startswith("carousel news"))

    def test_reel_news_keeps_all_prompts(self):
        st = self.run_images(False)
        self.assertEqual(len(st["images"]), 3)
        self.assertEqual(st["prompts"].count("\n---\n"), 2)


if __name__ == "__main__":
    unittest.main()
