import unittest
"""owner 19 Dec: the picture is made in the shape of the design that shows it - designs D / E show it in a wide window between two
bands, so their picture is made wide (never cut from a tall 9:16 one, which lost its top and bottom); A, FULL, FULLG keep the 9:16
picture. The renderer gives a wide picture D or E and a tall one A, FULL or FULLG, so picture and design always match."""
import io, json, re, sys, tempfile, threading, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for d in ("reel", "research_free", "poster"):
    if str(ROOT / d) not in sys.path:
        sys.path.insert(0, str(ROOT / d))
import design_plan
import imagegen
try:
    import reel4
except Exception:      # pragma: no cover
    reel4 = None
from PIL import Image

CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


def jpeg(w, h):
    b = io.BytesIO()
    Image.new("RGB", (w, h), (120, 90, 60)).save(b, "JPEG")
    return b.getvalue()


class Plan(unittest.TestCase):
    def _root(self, d, n_reels):
        (Path(d) / "poster" / "posted").mkdir(parents=True)
        (Path(d) / "poster" / "config.json").write_text(json.dumps(CFG))
        for i in range(n_reels):
            (Path(d) / "poster" / "posted" / f"r{i}.json").write_text(json.dumps({"kind": "reel"}))
        return Path(d)

    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_loop_gives_two_wide_in_five(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(design_plan, "ROOT", self._root(d, 0)), \
                mock.patch.object(design_plan, "_PLANNED", [0]):
            shapes = [design_plan.shape_for({"english_headline": "farmers meeting"}) for _ in range(5)]
        self.assertEqual(shapes.count("window"), 2)
        self.assertEqual(shapes.count("tall"), 3)

    def test_follows_the_loop(self):
        order = CFG["reel_rotation"]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(design_plan, "ROOT", self._root(d, 2)), \
                mock.patch.object(design_plan, "_PLANNED", [0]):
            self.assertEqual(design_plan.next_design({"headline": "x"}), order[3 % len(order)])

    def test_power_cut_is_tall(self):
        with mock.patch.object(design_plan, "_PLANNED", [0]):
            for _ in range(5):
                self.assertEqual(design_plan.shape_for({"category": "மின் தடை", "headline_ta": "நாளை மின் தடை"}), "tall")
                self.assertEqual(design_plan.shape_for({"english_headline": "Power shutdown on Friday"}), "tall")

    def test_never_raises(self):
        with mock.patch.object(design_plan, "ROOT", Path("/no/such/place")):
            self.assertEqual(design_plan.shape_for(None), "tall")


class Sizes(unittest.TestCase):
    def test_sizes_follow_the_shape(self):
        self.assertEqual(imagegen._wh(768, 1344), {"width": 768, "height": 1344})
        imagegen._TL.shape = "window"
        try:
            wh, fal = imagegen._wh(768, 1344), imagegen._wh(720, 1280, fal=True)
        finally:
            imagegen._TL.shape = "tall"
        self.assertGreater(wh["width"], wh["height"])
        self.assertEqual((wh["width"] % 64, wh["height"] % 64), (0, 0))
        self.assertTrue(768 <= wh["height"] <= 1344 and 768 <= wh["width"] <= 1344)
        self.assertLessEqual(fal["width"] * fal["height"], 1_000_000)
        self.assertGreater(fal["width"], fal["height"])

    def test_no_fixed_tall_size_left(self):
        src = (ROOT / "research_free" / "imagegen.py").read_text(encoding="utf-8")
        self.assertNotIn('"width": 768, "height": 1344', src)
        self.assertNotIn('{"width": FAL_W, "height": FAL_H}', src)

    def test_window_prompt(self):
        p = imagegen.window_prompt("news photo, tall vertical portrait (9:16 if possible, highest resolution), tall vertical 9:16 composition, a bus")
        self.assertNotIn("9:16", p)
        self.assertNotIn("tall vertical", p)
        self.assertIn("wide horizontal", p)
        self.assertIn("whole main subject", p)

    def test_window_size_from_any_answer(self):
        for w, h in ((1024, 1024), (768, 1344), (1152, 960), (1536, 640)):
            im = Image.open(io.BytesIO(imagegen.to_window_size(jpeg(w, h))))
            self.assertEqual(im.size, (1440, 1224))

    def test_generate_window_and_back_to_tall(self):
        seen = []

        def fake(prompt, *a, **k):
            seen.append((prompt, imagegen._wh(768, 1344)))
            return jpeg(1152, 960) if "wide horizontal" in prompt else jpeg(768, 1344)
        with mock.patch.object(imagegen, "_generate", fake):
            wide = imagegen.generate("photo, tall vertical 9:16 composition", seed=1, shape="window")
            tall = imagegen.generate("photo, tall vertical 9:16 composition", seed=1)
        self.assertEqual(Image.open(io.BytesIO(wide)).size, (1440, 1224))
        self.assertEqual(Image.open(io.BytesIO(tall)).size, (1152, 2048))
        self.assertEqual(seen[0][1], {"width": 1152, "height": 960})
        self.assertEqual(seen[1][1], {"width": 768, "height": 1344})
        self.assertEqual(getattr(imagegen._TL, "shape", "tall"), "tall")

    def test_threads_do_not_mix(self):
        got = {}

        def fake(prompt, *a, **k):
            got[threading.current_thread().name] = imagegen._wh(768, 1344)["width"]
            return jpeg(1152, 960)
        with mock.patch.object(imagegen, "_generate", fake):
            imagegen.generate("x", seed=1, shape="window")
            t = threading.Thread(target=lambda: imagegen.generate("x", seed=1), name="other")
            t.start(); t.join()
        self.assertEqual(got["MainThread"], 1152)
        self.assertEqual(got["other"], 768)


class Callers(unittest.TestCase):
    def test_shape_chosen_before_the_pictures(self):
        for f in ("research_free/collect.py", "poster/post.py"):
            src = (ROOT / f).read_text(encoding="utf-8")
            i = src.find("design_plan.shape_for(")
            self.assertGreater(i, 0, f)
            self.assertIn("_pic_shape = design_plan.shape_for(", src)
            calls = re.findall(r"imagegen\.generate\([^\n]*", src[i:])
            self.assertTrue(calls, f)
            for c in calls:      # every picture of the news is made in its shape (no shared setting that could carry over)
                self.assertIn("shape=_pic_shape", c, f)
        self.assertNotIn("NEXT", (ROOT / "research_free" / "imagegen.py").read_text(encoding="utf-8"))


@unittest.skipIf(reel4 is None, "reel4 could not be imported")
class Renderer(unittest.TestCase):
    def _style(self, last, size, spec=None):
        spec = dict(spec or {"cat": "விவசாயம்", "mini": "விவசாயிகள் குறைதீர் கூட்டம்", "hook": ["குறைதீர் கூட்டம்", "டிசம்பர் 20"]})
        with tempfile.TemporaryDirectory() as d:
            posted = Path(d) / "poster" / "posted"; posted.mkdir(parents=True)
            (Path(d) / "poster" / "config.json").write_text(json.dumps(CFG))
            (posted / "20261219-000000-pg-RN-1.json").write_text(json.dumps({"page": "pg", "kind": "reel", "variant": {"design": last}}))
            (Path(d) / "reel").mkdir()
            pic = Path(d) / "p.jpg"; pic.write_bytes(jpeg(*size))
            spec["images"] = [str(pic)]
            old = reel4.__file__
            reel4.__file__ = str(Path(d) / "reel" / "reel4.py")
            try:
                return reel4.rotation_style(spec, "pg")
            finally:
                reel4.__file__ = old

    def test_pic_shape(self):
        with tempfile.TemporaryDirectory() as d:
            for size, want in (((1440, 1224), "window"), ((1152, 2048), "tall"), ((1536, 1536), "")):
                p = Path(d) / "x.jpg"; p.write_bytes(jpeg(*size))
                self.assertEqual(reel4.pic_shape([str(p)]), want)
        self.assertEqual(reel4.pic_shape(["/no/such.jpg"]), "")

    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_wide_picture_gets_d_or_e(self):
        self.assertEqual(self._style("E", (1440, 1224)), "D")       # loop says A -> the next window design
        self.assertEqual(self._style("D", (1440, 1224)), "E")       # loop says E -> E
        self.assertEqual(self._style("FULL", (1440, 1224)), "D")    # loop says FULLG -> D

    def test_tall_picture_never_d_or_e(self):
        self.assertEqual(self._style("FULLG", (1152, 2048)), "A")   # loop says D -> the next tall design (A)
        self.assertEqual(self._style("A", (1152, 2048)), "FULL")

    @unittest.skip("owner 22 Dec: only A and FULL take turns (FULLG, D, E off in config) - this checked the earlier 5-design rotation")
    def test_square_picture_follows_the_loop(self):
        self.assertEqual(self._style("FULLG", (1536, 1536)), "D")

    def test_power_cut_stays_a_even_wide(self):
        cut = {"cat": "மின் தடை", "mini": "நாளை மின் தடை", "hook": ["மின் தடை", "காலை 9 முதல் மாலை 5 வரை"]}
        self.assertEqual(self._style("FULLG", (1440, 1224), cut), "A")


if __name__ == "__main__":
    unittest.main()
