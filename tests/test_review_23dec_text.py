"""owner 23 Dec (content review): doubled words, the papers' old print letters, "SI" on screen, 'கி.கிராம்' in the voice"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
import names      # noqa: E402


class DoubledWords(unittest.TestCase):
    def test_a_word_typed_twice_is_said_once(self):
        self.assertEqual(names.full_places("அவர் கைது செய்யப்பட்டார் செய்யப்பட்டார். பின்னர்"), "அவர் கைது செய்யப்பட்டார். பின்னர்")
        self.assertEqual(names.full_places("சடலத்தை மீட்டனர் மீட்டனர்\nஅடுத்த"), "சடலத்தை மீட்டனர்\nஅடுத்த")

    def test_normal_doubling_and_lists_stay(self):
        for t in ("விடிய விடிய மழை", "யார் யார்?", "மீண்டும் மீண்டும் புகார்", "யூனியன் நகர், யூனியன் விஸ்தரிப்பு",
                  "பட்டணம், பட்டணம் ரோடு", "எஸ் எஸ் நிறுவனம்"):
            self.assertEqual(names.full_places(t), t)


class OldPrintLetters(unittest.TestCase):
    def test_old_forms_become_todays_letters(self):
        self.assertEqual(names.full_places("காடையூா் உகாயனுார்"), "காடையூர் உகாயனூர்")
        self.assertEqual(names.full_places("தாசில்தாா் தோட்டம்"), "தாசில்தார் தோட்டம்")
        self.assertEqual(names.parties("அவா்கள் புதுார்"), "அவர்கள் புதூர்")


    def test_two_spelling_slips_seen_in_posts(self):
        self.assertEqual(names.full_places("திிருப்பூர் போலிஸார்"), "திருப்பூர் போலீஸார்")


class AssistantInspectorOnScreen(unittest.TestCase):
    def test_no_english_si(self):
        self.assertEqual(names.latin_abbr("SI சாந்தகுமார் ஆய்வு"), "எஸ்ஐ சாந்தகுமார் ஆய்வு")
        self.assertEqual(names.latin_abbr("காவல் உதவி ஆய்வாளர் சாந்தகுமார்"), "எஸ்ஐ சாந்தகுமார்")
        self.assertEqual(names.latin_abbr("எஸ்.ஐ. சாந்தகுமார்"), "எஸ்.ஐ. சாந்தகுமார்")
        w = [(x, i, i + 1) for i, x in enumerate("காவல் உதவி ஆய்வாளர் சாந்தகுமார்".split())]
        self.assertEqual([x[0] for x in names.latin_abbr_words(w)], ["எஸ்ஐ", "சாந்தகுமார்"])

    def test_the_voice_still_says_the_role(self):
        self.assertEqual(names.spoken("எஸ்.ஐ. சாந்தகுமார்"), "காவல் உதவி ஆய்வாளர் சாந்தகுமார்")


class Kilogram(unittest.TestCase):
    def test_full_word_after_the_dot(self):
        self.assertEqual(names.spoken("5 கி.கிராம் அரிசி"), "5 கிலோகிராம் அரிசி")
        self.assertEqual(names.spoken("5 கி.கி. அரிசி").split()[1], "கிலோகிராம்")

class CaptionShapeKept(unittest.TestCase):
    def test_length_and_tag_count_are_stored(self):
        src = (ROOT / "poster" / "insights.py").read_text(encoding="utf-8")
        self.assertIn('row.update(cap_len=len(cap), tags=cap.count("#"))', src)


if __name__ == "__main__":
    unittest.main()


def test_thooymai_spelling():
    import names
    assert names.old_print("'துய்மை இந்தியா இயக்கம் 2.0'") == "'தூய்மை இந்தியா இயக்கம் 2.0'"
