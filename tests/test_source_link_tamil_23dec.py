"""owner 23 Dec: a percent-encoded Tamil link is shown as Tamil words in the source comment / caption line"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "poster"))
import sourcelink  # noqa: E402

ENC = ("https://www.dinamani.com/all-editions/edition-dharmapuri/namakkal/2026/Dec/22/"
       "%E0%AE%AA%E0%AE%BE%E0%AE%A3%E0%AF%8D%E0%AE%9F%E0%AE%AE%E0%AE%99%E0%AF%8D%E0%AE%95%E0%AE%B2%E0%AE%AE%E0%AF%8D")


class TamilLink(unittest.TestCase):
    def test_decoded(self):
        s = sourcelink.shown(ENC)
        self.assertIn("பாண்டமங்கலம்", s)
        self.assertNotIn("%E0", s)

    def test_plain_link_unchanged(self):
        u = "https://www.dinamalar.com/news/tamil-nadu-district-news-namakkal/man-dies-after-falling-from-terrace/4411122"
        self.assertEqual(sourcelink.shown(u).split(" ")[0], sourcelink.bare(u))

    def test_space_stays_encoded(self):
        self.assertIn("%20", sourcelink.shown("https://example.com/a%20b"))

    def test_bad_bytes_kept(self):
        self.assertIn("%FF", sourcelink.shown("https://example.com/a%FF"))


if __name__ == "__main__":
    unittest.main()
