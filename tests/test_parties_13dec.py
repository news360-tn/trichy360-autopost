"""owner 13 Dec 10:05: party names - one joined word in the voice, one undotted form on screen / caption"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
import names      # noqa: E402
import validate      # noqa: E402


class Parties13Dec(unittest.TestCase):
    def test_voice_one_word(self):
        for t, want in (("தி.மு.க. ஆர்ப்பாட்டம்", "திமுக ஆர்ப்பாட்டம்"), ("அ.தி.மு.க., நிர்வாகிகள்", "அதிமுக"),
                        ("தவெக தலைவர்", "தவெக தலைவர்"), ("பா.ஜ.க. நிர்வாகி", "பாஜக நிர்வாகி"), ("திமுக கூட்டம்", "திமுக கூட்டம்"),
                        ("அ.இ.அ.தி.மு.க. கட்சி", "அதிமுக கட்சி")):
            s = names.spoken(t)
            self.assertIn(want, s, t)
            for bad in ("தி மு க", "அ தி மு க", "த வெ க", "பா ஜ க"):
                self.assertNotIn(bad, s, t)

    def test_truncated_bjp_and_suffix(self):
        self.assertEqual(names.parties("பா.ஜ. நிர்வாகி"), "பாஜக நிர்வாகி")
        self.assertEqual(names.parties("பா.ஜ.,வினர் போராட்டம்"), "பாஜகவினர் போராட்டம்")
        self.assertEqual(names.parties("தி.மு.க.,வினர் மறியல்"), "திமுகவினர் மறியல்")

    def test_communists(self):
        self.assertEqual(names.parties("மா.கம்யூ., ஆர்ப்பாட்டம்"), "மார்க்சிஸ்ட் கம்யூனிஸ்ட் ஆர்ப்பாட்டம்")
        self.assertEqual(names.parties("இ.கம்யூ. கட்சி"), "இந்திய கம்யூனிஸ்ட் கட்சி")
        self.assertEqual(names.parties("மா.கம்யூ. கட்சி", short=True), "சிபிஎம் கட்சி")
        self.assertIn("மார்க்சிஸ்ட் கம்யூனிஸ்ட்", names.spoken("மா கம்யூ ஆர்ப்பாட்டம்"))

    def test_person_initials_untouched(self):
        self.assertEqual(names.parties("மு.க. ஸ்டாலின் பேசினார்"), "மு.க. ஸ்டாலின் பேசினார்")
        self.assertEqual(names.parties("கே. பழனிசாமி"), "கே. பழனிசாமி")

    def test_end_of_sentence_keeps_full_stop(self):
        self.assertEqual(names.parties("அவர் சேர்ந்தது தி.மு.க."), "அவர் சேர்ந்தது திமுக.")

    def test_autofix_normalises_draft(self):
        d = {"tamil_headline": "த.வெ.க. போராட்டம்", "caption": "பா.ஜ. நிர்வாகி", "reel_script": "அ.தி.மு.க. கூட்டம்.",
             "slides_spec": {"hl1": "மா.கம்யூ. மறியல்", "hl2": "", "slides": [{"title": "தி.மு.க.", "lines": ["பா.ஜ.க. புகார்"]}]}}
        d = validate.autofix(d)
        self.assertEqual(d["tamil_headline"], "தவெக போராட்டம்")
        self.assertEqual(d["caption"], "பாஜக நிர்வாகி")
        self.assertIn("அதிமுக", d["reel_script"])
        self.assertEqual(d["slides_spec"]["hl1"], "சிபிஎம் மறியல்")
        self.assertEqual(d["slides_spec"]["slides"][0]["lines"], ["பாஜக புகார்"])
        self.assertIn("PARTY NAMES", (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
