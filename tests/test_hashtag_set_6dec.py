"""owner 6 Dec: the 5-tag rule (poster/hashtag_set.py) - district EN + Tamil, district news, #TamilNadu, topic tag."""
import json
import sys
import unittest
from pathlib import Path

POSTER = Path(__file__).resolve().parent.parent / "poster"
sys.path.insert(0, str(POSTER))
import hashtag_set as H  # noqa: E402

REACH = {"hashtag_rule": "district_tamil_local",
         "hashtag_set": {"en": "#Namakkal", "ta": "#நாமக்கல்", "news": "#NamakkalNews", "extra": "#TamilNadu",
                         "rasipuram": {"en": "#Rasipuram", "ta": "#ராசிபுரம்", "news": "#RasipuramNews", "extra": "#Namakkal"}}}
NAMAKKAL_CUT = "📍 நாமக்கல் | 8 டிசம்பர் 2026\nநாமக்கல்லில் நாளை மின்தடை அறிவிப்பு"
RASI_GENERAL = "📍 ராசிபுரம், நாமக்கல் | 6 டிசம்பர் 2026\nராசிபுரத்தில் சாலை பணி தொடக்கம்"


class FiveTags6Dec(unittest.TestCase):
    def test_namakkal_power_cut(self):
        self.assertEqual(H.owner_set(REACH, NAMAKKAL_CUT),
                         ["#Namakkal", "#நாமக்கல்", "#NamakkalNews", "#TamilNadu", "#PowerCut"])

    def test_rain_and_general_topics(self):
        self.assertEqual(H.topic_tag("மழை பெய்தது"), "#TNRain")
        self.assertEqual(H.topic_tag("heavy rain in Salem"), "#TNRain")
        self.assertEqual(H.topic_tag("train service changed"), "#TamilNews")      # 'rain' inside 'train' is not rain
        self.assertEqual(H.topic_tag("சாலை பணி"), "#TamilNews")

    def test_rasipuram_news_uses_its_own_set(self):
        self.assertEqual(H.owner_set(REACH, RASI_GENERAL),
                         ["#Rasipuram", "#ராசிபுரம்", "#RasipuramNews", "#Namakkal", "#TamilNews"])

    def test_rasipuram_word_only_in_body_keeps_namakkal_set(self):
        cap = "📍 நாமக்கல் | 6 டிசம்பர்\nராசிபுரம் பக்கம் சாலை பணி"
        self.assertEqual(H.owner_set(REACH, cap)[0], "#Namakkal")

    def test_rule_off_or_incomplete_gives_none(self):
        self.assertIsNone(H.owner_set({"hashtag_rule": "district_news_viral"}, NAMAKKAL_CUT))
        self.assertIsNone(H.owner_set({"hashtag_rule": "district_tamil_local", "hashtag_set": {"en": "#X"}}, NAMAKKAL_CUT))

    def test_this_repo_config_gives_five_tags(self):
        reach = json.loads((POSTER / "config.json").read_text(encoding="utf-8"))["reach"]
        tags = H.owner_set(reach, NAMAKKAL_CUT)
        self.assertIsNotNone(tags)
        self.assertEqual(len(tags), 5)
        self.assertTrue(all(t.startswith("#") and " " not in t for t in tags))
        self.assertEqual(len(set(t.lower() for t in tags)), 5)      # no tag repeated


if __name__ == "__main__":
    unittest.main()
