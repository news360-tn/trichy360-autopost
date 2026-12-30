"""owner 30 Dec: the under-18 name guard also reads an age written without 'வயது' ('சேகர் மகன் அருண், 16;' - Dinamalar's way)"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import pocso  # noqa: E402


class BareAge(unittest.TestCase):
    def test_a_child_is_seen(self):
        for art, name in (("கள்ளக்குறிச்சியைச் சேர்ந்தவர் தேவேந்திரன் மகள் நஷ்மிதா, 17; கடந்த 26ம் தேதி காலை கடைக்குச் சென்றவர் வீடு திரும்பவில்லை.", "நஷ்மிதா"),
                          ("சேகர் மகன் அருண்,15. இவர் நீரில் மூழ்கி உயிரிழந்தார்.", "அருண்"),
                          ("பைக்கில் சென்ற அருண், 16, என்பவர் விபத்தில் பலியானார்.", "அருண்")):
            self.assertEqual(pocso.article_children(art), [name], art)
            self.assertEqual(pocso.minors_named("வீட்டை விட்டு சென்றவர் மாயம்", f"{name} என்பவர் மாயமானார்.", art), [name], art)

    def test_adults_numbers_and_good_news_are_not_touched(self):
        for art in ("தேவேந்திரன் மகள் நஷ்மிதா, 20; கடைக்குச் சென்றவர் மாயம்.", "மாரியப்பன், 45; இவரது மகள் தேவி, 21; இருவரும் காயம்.",
                    "வார்டு, 12, 14 பகுதிகளில் விபத்து.", "சேகர், 12.5 ஏக்கர் நிலத்தில் வைத்திருந்த நெல் தீயில் எரிந்தது.", "முருகன், 5 லட்சம் ரூபாய் மோசடி செய்ததாக கைது.",
                    "டிசம்பர், 17; சேலம், 12; விபத்து நடந்த நாட்கள்."):
            self.assertEqual(pocso.article_children(art), [], art)
        self.assertEqual(pocso.minors_named("செஸ் போட்டியில் மாணவன் அருண் சாதனை", "மாணவன் அருண் முதலிடம் பெற்றார்.", "சேகர் மகன் அருண், 12; செஸ் போட்டியில் முதலிடம்."), [])


if __name__ == "__main__":
    unittest.main()
