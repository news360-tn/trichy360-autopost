"""owner 9 Dec: never use the source article's photo; every story gets AI pictures only."""
import os, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
import realphoto as R


class AiPicturesOnly(unittest.TestCase):
    def test_source_photo_is_off_by_default(self):
        old = os.environ.pop("REAL_PHOTOS", None)
        opened = []
        try:
            page = '<meta property="og:image" content="https://images.dinamalar.com/data/large_2026/a.jpg">'
            self.assertEqual(([], ""), R.for_story("https://www.dinamalar.com/news/x/1", "h", n=1, page=page,
                                                   fetch=lambda u: opened.append(u) or page, log=lambda *a: None))
            self.assertEqual([], opened)
            self.assertFalse(R.NEEDS_RETRY[0])      # no waiting for a photo check: the AI pictures are made at once
        finally:
            if old is not None:
                os.environ["REAL_PHOTOS"] = old

    def test_no_job_turns_it_back_on(self):
        for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
            self.assertNotIn("REAL_PHOTOS", wf.read_text(encoding="utf-8"), wf.name)


if __name__ == "__main__":
    unittest.main()
