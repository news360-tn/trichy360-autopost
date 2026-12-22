"""owner 22 Dec (Instagram search reads the words of a caption): the English search line carries the town, the district and the
topic keyword, and is kept even when the story has English names in it"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
import post      # noqa: E402

REACH = {"english_search_line": True, "search_suffix": "Trichy news"}


class SearchLine(unittest.TestCase):
    def line(self, row, body="", reach=REACH):
        with mock.patch.dict(post.CONFIG, {"reach": dict(post.CONFIG.get("reach") or {}, **reach)}):
            return post.search_line(row, body)

    def test_town_district_topic(self):
        row = {"headline_en": "Power cut tomorrow in Srirangam", "location": "Srirangam town, Tiruchirappalli district",
               "headline_ta": "ஸ்ரீரங்கத்தில் நாளை மின்தடை"}
        self.assertEqual("Power cut tomorrow in Srirangam | Srirangam news | Trichy news | Trichy power cut", self.line(row))

    def test_english_names_in_the_story_do_not_stop_it(self):
        row = {"headline_en": "Agri expo", "location": "Trichy city, Tiruchirappalli district", "headline_ta": "வேளாண் கண்காட்சி"}
        out = self.line(row, "City Union Bank, ONGC நிறுவனங்கள் கைகோத்தன")
        self.assertIn("Trichy news", out)
        self.assertNotIn("Trichy news | Trichy news", out)

    def test_unknown_place_and_off(self):
        self.assertEqual("Trichy news", self.line({"location": "unknown"}))
        self.assertEqual("", self.line({"headline_en": "x"}, "Trichy news already here"))
        self.assertEqual("", self.line({"headline_en": "x"}, reach={"english_search_line": False}))


if __name__ == "__main__":
    unittest.main()
