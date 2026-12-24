"""owner 9 Dec ("Rasipalan and gold rate do not post facebook now stop that"): the daily rasipalan and gold rate no longer go to
Facebook - no facebook.share call unless DAILY_FB=1 (owner 24 Dec: goldrate.yml, rasipalan.yml and post.yml set it - on Facebook again). Instagram, YouTube and the collab are not touched."""
import re, sys, types, unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "goldrate"))
sys.path.insert(0, str(ROOT / "rasipalan"))
sys.path.insert(0, str(ROOT / "poster"))
import gold_daily as G      # noqa: E402
try:
    import rasi_daily as R
except Exception:      # pragma: no cover - the rasipalan extras are not installed
    R = None


def fake_facebook():
    m = types.ModuleType("facebook")
    m.calls = []
    m.share = lambda *a, **k: m.calls.append((a, k)) or "fb-link"
    return m


class NoDailyFacebook(unittest.TestCase):
    def mods(self):
        return [G] + ([R] if R else [])

    def test_off_by_default(self):
        for mod in self.mods():
            self.assertFalse(mod.DAILY_FB, mod.__name__)
            fb = fake_facebook()
            with mock.patch.dict(sys.modules, {"facebook": fb}):
                self.assertIsNone(mod.fb_share("namakkal", "x-2026-12-10", "reel", ["u"], "cap", "#t", always=True))
            self.assertEqual(fb.calls, [], mod.__name__)

    def test_switch_turns_it_back_on(self):
        for mod in self.mods():
            fb = fake_facebook()
            with mock.patch.dict(sys.modules, {"facebook": fb}), mock.patch.object(mod, "DAILY_FB", True):
                self.assertEqual(mod.fb_share("namakkal", "x", "reel", ["u"], "cap", "#t"), "fb-link")
            self.assertEqual(len(fb.calls), 1)

    def test_every_share_goes_through_the_switch(self):
        for rel in ("rasipalan/rasi_daily.py", "goldrate/gold_daily.py"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            body = src.split("def fb_share(", 1)[1].split("\ndef ", 1)
            self.assertEqual((src.split("def fb_share(", 1)[0] + "\ndef " + body[1]).count("facebook.share("), 0, rel)
            self.assertGreaterEqual(src.count("fb_share("), 3, rel)
        fb = (ROOT / "poster" / "facebook.py").read_text(encoding="utf-8")
        self.assertIn('str(sid).startswith(("rasipalan", "goldrate")) and os.environ.get("DAILY_FB", "0") != "1"', fb)      # no retry either

    def test_only_the_daily_and_the_posting_workflow_set_it(self):      # owner 24 Dec: the rasipalan and the morning gold rate are on Facebook again
        on = {wf.name for wf in (ROOT / ".github" / "workflows").glob("*.yml") if "DAILY_FB" in wf.read_text(encoding="utf-8")}
        self.assertEqual(on, {"goldrate.yml", "rasipalan.yml", "post.yml"})


if __name__ == "__main__":
    unittest.main()
