"""owner 1 Dec (Trichy, local trial): the news360t reel look is switchable and always falls back to the classic reel4 design"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class News360tSwitch(unittest.TestCase):
    def test_classic_is_the_fallback(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        i = src.index('if CONFIG.get("reel_look") == "news360t":')
        block = src[i:i + 2600]
        self.assertIn("except Exception", block)
        self.assertIn("if not made:", block)
        self.assertIn("str(REEL / design)", block)

    def test_config_values(self):
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertIn(cfg["reel_look"], ("classic", "news360t"))
        self.assertEqual(cfg["reel_design"], "v4")


class News360tRepoCopy(unittest.TestCase):
    """the renderer and everything it needs live in the repo (no laptop paths)"""
    def test_files_in_repo(self):
        d = ROOT / "reel" / "news360t"
        self.assertTrue((d / "render_t.py").exists())
        self.assertTrue((d / "categories.json").exists())
        self.assertTrue((d / "library" / "bands" / "city.jpg").exists())
        self.assertTrue(any((d / "library" / "crime").glob("*.jpg")))
        self.assertTrue((ROOT / "goldrate" / "fonts" / "noto-sans-tamil-tamil-900-normal.woff2").exists())
        src = (d / "render_t.py").read_text(encoding="utf-8")
        self.assertNotIn("/home/", src)
        self.assertNotIn("BREAKING", src)
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        self.assertNotIn("news360t_cmd", cfg)      # post.py uses the repo copy

    def test_short_link_and_spoken_crore(self):
        import sys
        sys.path.insert(0, str(ROOT / "reel" / "news360t"))
        import importlib
        rt = importlib.import_module("render_t")
        self.assertEqual(rt.short_link("https://www.dinamalar.com/news/a/b/4390044"), "dinamalar.com/…/4390044")
        self.assertEqual(rt.short_link("https://tamil.abplive.com/news/x/some-story-280919/amp"), "tamil.abplive.com/…/some-story-280919")
        self.assertEqual(rt.spoken("ரூ.44.66 கோடி"), "44 கோடியே 66 லட்சம் ரூபாய்")
        self.assertNotIn("BREAKING", json.dumps(rt.TPL))

    def test_reel_json_carries_source_url(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn('"source_url":', src)


import shutil
import subprocess
import sys
import tempfile

for _d in ("poster", "research_free", "reel"):
    sys.path.insert(0, str(ROOT / _d))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg needed")
class News360tFallbackTriggers(unittest.TestCase):
    """every problem in a news360t reel -> news360t_problem() names it, so post.py renders the classic design"""
    @classmethod
    def setUpClass(cls):
        import post
        cls.check = staticmethod(post.news360t_problem)
        cls.d = Path(tempfile.mkdtemp())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d, ignore_errors=True)

    def make(self, name, size="1080x1920", dur=10, audio="voice", color="0x203060", qc=None):
        out = self.d / name
        v = ["-f", "lavfi", "-i", f"color=c={color}:s={size}:d={dur}:r=30" + ("" if color == "black" else ",noise=alls=40:allf=t")]
        a = []
        if audio == "voice":      # sound from 0.2 s
            a = ["-f", "lavfi", "-i", f"sine=f=220:d={dur},adelay=200|200,volume=0.5"]
        elif audio == "late":     # sound only from 2 s
            a = ["-f", "lavfi", "-i", f"sine=f=220:d={dur},adelay=2000|2000,volume=0.5"]
        cmd = ["ffmpeg", "-y", "-loglevel", "error"] + v + a + ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p"]
        cmd += (["-c:a", "aac", "-shortest"] if a else [])
        subprocess.run(cmd + [str(out)], check=True)
        if qc is not None:
            out.with_suffix(".qc.json").write_text(json.dumps({"issues": qc}))
        return out

    def test_good_reel_passes(self):
        self.assertEqual(self.check(self.make("ok.mp4", qc=[]), self.d / "ok.qc.json"), "")

    def test_missing_file(self):
        self.assertIn("no output", self.check(self.d / "none.mp4"))

    def test_tiny_file(self):
        f = self.d / "tiny.mp4"
        f.write_bytes(b"x" * 100)
        self.assertIn("too small", self.check(f))

    def test_wrong_size(self):
        self.assertIn("1080x1920", self.check(self.make("wide.mp4", size="1920x1080", qc=[])))

    def test_no_audio(self):
        self.assertIn("no audio", self.check(self.make("mute.mp4", audio=None, qc=[])))

    def test_too_short(self):
        self.assertIn("duration", self.check(self.make("short.mp4", dur=4, qc=[])))

    def test_late_voice(self):
        self.assertIn("voice", self.check(self.make("late.mp4", audio="late", qc=[]), self.d / "late.qc.json"))

    def test_black_frames(self):
        self.assertIn("black", self.check(self.make("black.mp4", color="black", qc=[]), self.d / "black.qc.json"))

    def test_layout_issue(self):
        f = self.make("lay.mp4", qc=["row text long: x"])
        self.assertIn("layout", self.check(f, f.with_suffix(".qc.json")))

    def test_qc_missing(self):
        f = self.make("noqc.mp4")
        self.assertIn("QC missing", self.check(f, f.with_suffix(".qc.json")))

    def test_post_uses_the_check_and_a_timeout(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        i = src.index('if CONFIG.get("reel_look") == "news360t":')
        block = src[i:i + 2200]
        for s in ("news360t_problem(", "timeout=900", "TimeoutExpired", "news360t failed:", "-> classic", "PROMO_NOW"):
            self.assertIn(s, block)


if __name__ == "__main__":
    unittest.main()
