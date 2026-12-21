"""owner 20 Dec: "Power cut news list all area do not Miss".
1. a one-day notice written by the AI writer that leaves out even one area (in the voice or the caption) is replaced by the notice's
   own draft with every substation and every area (research_free/cutsplit.complete_story, research_free/collect.py);
2. the 40-45 s cut of long scripts (poster/post.py) never touches a power cut - also one filed under another category."""
import datetime
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import cutsplit as S  # noqa: E402

SUBS = [{"name": "சாலைப்புதூர்", "areas": ["சாலைப்புதூர்", "பள்ளிப்பாளையம்", "கே.கே.புதூர்", "தேவநல்லூர்"]},
        {"name": "இந்திரா நகர்", "areas": ["இந்திரா நகர்", "ஆனைமலை ரோடு", "குமரன் நகர்"]}]
NOTICE = {"reel_script": "notice", "caption": "notice", "_cut_subs": SUBS, "scenes": ["x"], "tamil_headline": "h"}


def story(voice_areas, cap_areas):
    return {"reel_script": "மாவட்டத்தில் நாளை மின்தடை. பராமரிப்பு பணி. " + ", ".join(voice_areas) + ". பின்தொடருங்கள்.",
            "caption": "⚡ மின்தடை\n📍 பகுதிகள்: " + ", ".join(cap_areas) + ".", "scenes": ["y"], "tamil_headline": "w"}


ALL = [a for s in SUBS for a in s["areas"]]


class PowerCutAllAreas20Dec(unittest.TestCase):
    def setUp(self):
        self._bd = S.build_drafts
        S.build_drafts = lambda *a, **k: [(datetime.date(2026, 12, 21), NOTICE)] if k.get("force") else None

    def tearDown(self):
        S.build_drafts = self._bd

    def test_every_area_named_keeps_the_writer(self):
        st = story(ALL, ALL)
        out, note = S.complete_story({}, st, None, "x")
        self.assertIs(out, st)
        self.assertEqual(note, "")

    def test_one_area_missing_in_voice_takes_the_notice(self):
        out, note = S.complete_story({}, story(ALL[:-1], ALL), None, "x")
        self.assertIs(out, NOTICE)
        self.assertIn("குமரன் நகர்", note)

    def test_one_area_missing_in_caption_takes_the_notice(self):
        out, note = S.complete_story({}, story(ALL, ALL[1:]), None, "x")
        self.assertIs(out, NOTICE)
        self.assertIn("1 area", note)

    def test_spelling_variant_is_not_a_miss(self):
        v = [a.replace("பள்ளிப்பாளையம்", "பள்ளிபாளையம்") for a in ALL]
        self.assertEqual(S.missing_areas(story(v, v), SUBS), {"voice": [], "caption": []})

    def test_not_a_laid_out_notice_keeps_the_writer(self):
        S.build_drafts = lambda *a, **k: None
        st = story(ALL[:2], ALL[:2])
        self.assertIs(S.complete_story({}, st, None, "x")[0], st)

    def test_force_flag(self):
        src = (ROOT / "research_free" / "cutsplit.py").read_text(encoding="utf-8")
        self.assertIn("recent=None, force=False):", src)
        self.assertIn("and not split_any and not force:", src)

    def test_collect_checks_after_the_writer(self):
        src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
        i = src.index("            res = run.write(art, today)\n")
        j = src.index("res = cut_complete(art, res, ", i)
        self.assertLess(j - i, 900)      # owner 21 Dec: the code-writer rescue (cut_rescue) sits between the writer and the check
        h = src[src.index("def cut_complete("):]
        h = h[:h.index("\ndef ")]
        self.assertIn("complete_story(art, res[0]", h)
        self.assertIn('return (full_, "notice (copied, no AI text): " + note_, [], 1)', h)
        self.assertIn("return res", h)      # any failure keeps the writer's story

    def test_autofix_rewrite_checks_too(self):
        src = (ROOT / "research_free" / "autofix.py").read_text(encoding="utf-8")
        r = src[src.index("def rewrite(row, now):"):]
        self.assertLess(r.index("collect.cut_complete(art, res,"), r.index("collect.file_story("))
        self.assertIn("if is_power_cut(row):", r[:r.index("collect.cut_complete(")])

class FortyFiveSecondsNeverCutsAPowerCut(unittest.TestCase):
    POST = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")

    def test_guard(self):
        self.assertIn("if need_reel and not is_power_cut(row) and not CUT_WORDS.search(", self.POST)
        self.assertNotIn('CUT_WORDS.search(str(row.get("tamil_headline") or "")):', self.POST)

    def test_cut_words(self):
        cw = re.compile(re.search(r'CUT_WORDS = re.compile\(r"(.*?)", re.I\)', self.POST).group(1), re.I)
        for h in ("லால்குடியில் நாளை மின்தடை", "நாளை மின் நிறுத்தம்", "மின் விநியோகம் இருக்காது", "மின்வெட்டு", "Trichy power cut tomorrow"):
            self.assertTrue(cw.search(h), h)
        self.assertFalse(cw.search("திருச்சியில் திருட்டு: 2 பேர் கைது"))


if __name__ == "__main__":
    unittest.main()
