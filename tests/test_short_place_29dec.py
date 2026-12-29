"""29 Dec: 'event place wrong' held true local news for good, because the paper prints a short name and the writer gives the full one:
Namakkal RN-1565 (ப.வேலுார் = பரமத்தி வேலூர்), Coimbatore RN-1420 (கோவை = கோயம்புத்தூர்). A place the article really does not name is still held."""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import names  # noqa: E402
import post  # noqa: E402
import validate as V  # noqa: E402

RANK = {"பரமத்தி": 5, "பரமத்தி வேலூர்": 5, "மேட்டுப்பாளையம்": 5, "கோயம்புத்தூர்": 1, "கோவை": 1, "சென்னை": 1}


def problems(head, article):
    return V._lead_not_in_article({"tamil_headline": head, "reel_script": head + "."}, article, RANK)


class ShortNames(unittest.TestCase):
    def test_short_name_is_the_same_place(self):
        art = "ப.வேலுார்: ப.வேலுார் தாலுகா அலுவலகத்தில் பழுதான ஆர்.ஓ., இயந்திரத்தை சீரமைக்க பொதுமக்கள் கோரிக்கை விடுத்துள்ளனர்."
        self.assertEqual(problems("பரமத்தி வேலூர் தாலுகா அலுவலகத்தில் குடிநீர் இயந்திரம் பழுது", art), [])

    def test_kovai_has_two_names(self):
        self.assertEqual(problems("கோயம்புத்தூர் அருகே விபத்து", "கோவை: கோவை அருகே நடந்த விபத்தில் ஒருவர் காயமடைந்தார்."), [])
        self.assertEqual(problems("கோவை அருகே விபத்து", "கோயம்புத்தூர்: இங்கு நடந்த விபத்தில் ஒருவர் காயமடைந்தார்."), [])

    def test_place_the_article_does_not_name_is_held(self):
        art = "ப.வேலுார்: தாலுகா அலுவலகத்தில் பொதுமக்கள் கோரிக்கை."
        self.assertTrue(problems("சென்னையில் பொதுமக்கள் கோரிக்கை", art))
        self.assertTrue(problems("பரமத்தி வேலூர் அருகே விபத்து", "நாமக்கல்: இங்கு நடந்த விபத்தில் ஒருவர் காயமடைந்தார்."))

    def test_full_name_is_written(self):
        self.assertIn("பரமத்தி வேலூர்", names.full_places("ப.வேலுார் சந்தையில் விலை உயர்வு"))
        self.assertIn("பரமத்தி வேலூர்", names.full_places("ப.வேலூர் சந்தையில் விலை உயர்வு"))

    def test_a_held_story_is_judged_again(self):
        """a note saved with the old check does not hold the story for good; a true one still does"""
        note = "event place wrong (இடம் தவறு) in %s: '%s' opens it but the article never names it - open with the place the event HAPPENED, from the article body"
        art = "ப.வேலுார்: ப.வேலுார் தாலுகா அலுவலகத்தில் பழுதான ஆர்.ஓ., இயந்திரத்தை சீரமைக்க பொதுமக்கள் கோரிக்கை விடுத்துள்ளனர். " * 4
        row = {"story_id": "RN-1565", "source": "https://www.dinamalar.com/x/1", "slides_spec": "{}",
               "headline_ta": "பரமத்தி வேலூர் தாலுகா அலுவலகத்தில் குடிநீர் இயந்திரம் பழுது", "reel_script": "சென்னையில் இயந்திரம் பழுது."}
        with mock.patch.dict(post._ARTICLE_TEXT, {row["source"]: art}), mock.patch.object(V, "_place_rank", return_value=RANK):
            self.assertFalse(post._location_still_wrong(row, note % ("tamil_headline", "பரமத்தி")))
            self.assertTrue(post._location_still_wrong(row, note % ("reel_script", "சென்னையில்")))
            self.assertTrue(post._location_still_wrong(row, "event place wrong (இடம் தவறு) in hl1: something else"))


if __name__ == "__main__":
    unittest.main()
