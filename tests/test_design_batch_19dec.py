"""Owner 19 Dec: "why is it not live on even one page?" - reels made together in one run read the same last posted design, so a
whole batch got one design (FULL, FULL, FULL then D, D) and E never came. The design now follows the news number with the
picture's shape: a wide picture takes D / E in turn, a tall one A / FULL / FULLG in turn, a power cut stays A."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reel"))
import reel4  # noqa: E402


def pic(d, w, h, name):
    f = Path(d) / name
    Image.new("RGB", (w, h), "white").save(f)
    return str(f)


class Batch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.wide = pic(self.tmp, 1440, 1224, "w.jpg")
        self.tall = pic(self.tmp, 1152, 2048, "t.jpg")
        self.order = [x for x in json.loads((ROOT / "poster" / "config.json").read_text())["reel_rotation"] if x in reel4.STYLES]

    def design(self, n, img, cut=False):
        spec = {"story": f"RN-{n}", "cat": "செய்தி", "hook": ["மின் தடை" if cut else "விவசாயிகள் கூட்டம்"], "images": [img]}
        with mock.patch.object(reel4, "_loop_style", side_effect=lambda s, p: (reel4._KEEP.add(id(s)), "A")[1] if cut else "FULL"):
            return reel4.rotation_style(spec, "x")

    def test_story_number(self):
        self.assertEqual(reel4.story_number({"story": "RN-583"}), 583)
        self.assertEqual(reel4.story_number({"story": "SAMPLE-1"}), 1)
        self.assertIsNone(reel4.story_number({"story": "abc"}))
        self.assertIsNone(reel4.story_number({}))

    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_a_batch_of_wide_pictures_takes_d_and_e_in_turn(self):
        got = [self.design(n, self.wide) for n in range(580, 584)]
        self.assertEqual(set(got), set(reel4.WINDOW_DESIGNS))
        self.assertTrue(all(a != b for a, b in zip(got, got[1:])))

    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_a_batch_of_tall_pictures_never_repeats(self):
        got = [self.design(n, self.tall) for n in range(581, 587)]
        self.assertEqual(set(got), {x for x in self.order if x not in reel4.WINDOW_DESIGNS})
        self.assertTrue(all(a != b for a, b in zip(got, got[1:])))
        self.assertFalse(set(reel4.WINDOW_DESIGNS) & set(got))

    def test_power_cut_stays_a(self):
        for n in range(580, 585):
            self.assertEqual(self.design(n, self.wide, cut=True), "A")


if __name__ == "__main__":
    unittest.main()
