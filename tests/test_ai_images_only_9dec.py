"""owner 9 Dec: never use the source article's photo; every story gets AI pictures only. owner 16 Dec: the real-photo code itself
(research_free/realphoto.py - downloading the paper's photo and removing its watermark) is deleted."""
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


class AiPicturesOnly(unittest.TestCase):
    def test_the_real_photo_code_is_gone(self):
        self.assertFalse((ROOT / "research_free" / "realphoto.py").exists())
        for f in list((ROOT / "poster").glob("*.py")) + list((ROOT / "research_free").glob("*.py")):
            self.assertNotIn("import realphoto", f.read_text(encoding="utf-8"), f.name)

    def test_no_job_turns_it_back_on(self):
        for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
            self.assertNotIn("REAL_PHOTOS", wf.read_text(encoding="utf-8"), wf.name)


if __name__ == "__main__":
    unittest.main()
