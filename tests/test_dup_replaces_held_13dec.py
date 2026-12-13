"""owner 13 Dec (Coimbatore pregnant-wife murder: the 1st version was HELD by the fact-check, the 2nd was refused as "not filed: duplicate
after write" - the news never went out): a clean newer draft of a HELD, unposted version replaces that version's text
(poster/fixed/<story>.json, read by post.apply_fixes); exactly one version ever posts."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for d in ("research_free", "poster"):
    sys.path.insert(0, str(ROOT / d))
import collect as C      # noqa: E402
import post as P      # noqa: E402

HELD = {"story_id": "RN-500", "row": 9, "source": "https://www.dinamalar.com/news/a/1", "headline_ta": "கர்ப்பிணி மனைவி கொலை",
        "images": "https://x/1.jpg https://x/2.jpg", "verification": "DRAFT (m) - NOT CLEAN, held from posting - problems: fact-check: wrong age",
        "location": "சூலூர், கோவை"}
DRAFT = {"tamil_headline": "சூலூரில் கர்ப்பிணி மனைவி கொலை", "english_headline": "Pregnant wife killed", "caption": "செய்தி",
         "reel_script": "சூலூரில் கர்ப்பிணி மனைவி கொலை செய்யப்பட்டார்.", "location": "சூலூர், கோவை",
         "slides_spec": {"v": 3, "slides": [{"title": "அ", "lines": ["வரி"]}, {"title": "ஆ", "lines": ["வரி"]}]},
         "verification": "DRAFT (m) - fact-check: no problems found"}
ART = {"url": "https://www.dinamani.com/b/2", "title": "x", "published": "2026-12-13"}


class ReplaceHeld(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.here = Path(self.tmp.name) / "research_free"
        (self.here.parent / "poster").mkdir(parents=True)
        self.here.mkdir()
        self.fix = self.here.parent / "poster" / "fixed"

    def tearDown(self):
        self.tmp.cleanup()

    def run_it(self, held=HELD, draft=DRAFT, hold=lambda r: "" if "no problems" in str(r.get("verification")) else "held: fact-check problems - x",
               done=False):
        with mock.patch.object(C, "HERE", self.here), mock.patch.object(C, "DRY", False), \
                mock.patch.object(C, "dup_rows", return_value=[held]), \
                mock.patch.object(P, "bridge_get", return_value={"rows": [held]}), \
                mock.patch.object(P, "news_hold", side_effect=hold), \
                mock.patch.object(P, "page_done", return_value=done), mock.patch.object(P, "pages_of", return_value=["coimbatore"]):
            return C.replace_held(ART, json.loads(json.dumps(draft)), [held])

    def test_clean_draft_replaces_the_held_version(self):
        self.assertEqual(self.run_it(), "RN-500")
        f = json.loads((self.fix / "RN-500.json").read_text(encoding="utf-8"))
        self.assertEqual(f["source"], HELD["source"])      # post.apply_fixes matches the held row by its source
        self.assertEqual(f["headline_ta"], DRAFT["tamil_headline"])
        self.assertEqual(len(json.loads(f["slides_spec"])["slides"]), 1)      # fits the held version's 2 pictures
        with mock.patch.object(P, "FIXED_DIR", self.fix):
            r = P.apply_fixes([dict(HELD)])[0]
        self.assertEqual(r["headline_ta"], DRAFT["tamil_headline"])
        self.assertIn("no problems found", r["verification"])

    def test_only_one_version_posts(self):
        self.assertEqual(self.run_it(), "RN-500")
        self.assertEqual(self.run_it(), "")      # a 3rd draft: the fixed version already posts - nothing more
        self.assertEqual(len(list(self.fix.glob("RN-*.json"))), 1)

    def test_posted_or_not_held_stays_a_duplicate(self):
        self.assertEqual(self.run_it(done=True), "")
        self.assertEqual(self.run_it(hold=lambda r: ""), "")
        self.assertFalse(self.fix.exists() and list(self.fix.glob("RN-*.json")))

    def test_new_draft_held_too_is_not_used(self):
        self.assertEqual(self.run_it(hold=lambda r: "held: fact-check problems - y"), "")
        self.assertFalse((self.fix / "RN-500.json").exists())

    def test_too_few_slides_sends_the_held_one_to_autofix(self):
        self.fix.mkdir(parents=True)
        (self.fix / "_tries.json").write_text(json.dumps({"RN-500": 2, "RN-1": 1}))
        d = dict(DRAFT, slides_spec={"v": 3, "slides": []})
        held = dict(HELD, images="https://x/1.jpg https://x/2.jpg https://x/3.jpg")
        self.assertEqual(self.run_it(held=held, draft=d), "")
        self.assertEqual(json.loads((self.fix / "_tries.json").read_text()), {"RN-1": 1})

    def test_file_story_says_so(self):
        src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
        self.assertIn("took = replace_held(art, dict(d, verification=ver_), recent)", src)
        for wf in ("pick.yml", "research_free.yml", "write_stories.yml"):
            p = ROOT / ".github" / "workflows" / wf
            if p.exists():
                self.assertIn("git add -f poster/fixed", p.read_text(), wf)

    def test_switch_off(self):
        with mock.patch.dict(os.environ, {"REPLACE_HELD": "0"}):
            self.assertEqual(self.run_it(), "")


if __name__ == "__main__":
    unittest.main()
