"""3 Dec: the music follows the tone of the news (sad / bright / soft)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))

import reel4  # noqa: E402


class Mood(unittest.TestCase):
    def test_moods(self):
        self.assertEqual(reel4.news_mood({"hook": ["லாரி மோதி இருவர் உயிரிழப்பு"]}), "sad")
        self.assertEqual(reel4.news_mood({"hook": ["ஸ்ரீரங்கம் தேரோட்ட விழா"]}), "bright")
        self.assertEqual(reel4.news_mood({"hook": ["காற்று ஒலிப்பான்கள் பறிமுதல்"]}), "soft")



if __name__ == "__main__":
    unittest.main()
