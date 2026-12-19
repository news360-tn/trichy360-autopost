"""Owner 19 Dec: "leave it as before ... if that reader is there, remove it".
The round NEWS360-TN news reader must never come back on a reel by itself: reel4.py does not import or call reader360,
and a rendered page has no reader layer."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReaderRemoved(unittest.TestCase):
    def setUp(self):
        self.src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")

    def test_reel_does_not_import_the_reader(self):
        self.assertNotIn("import reader360", self.src)
        self.assertNotIn("reader360.add(", self.src)

    def test_page_is_built_without_the_reader(self):
        self.assertIn("live360.add(clock360.add(build_html(spec, shots, sents, caps, hook_end, end_t, total, R.PAGE)), spec)", self.src)

    def test_no_reader_layer_or_switch_in_the_renderer(self):
        for bad in ('id="rdr"', "REEL_READER_EVERY", "reel_reader_every"):
            self.assertNotIn(bad, self.src)


if __name__ == "__main__":
    unittest.main()
