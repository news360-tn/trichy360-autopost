"""30 Dec: Coimbatore RN-1652 told the neighbourhood of a sexual offence against a girl ('குறிச்சி பகுதியில் உள்ள உறவினர் வீட்டில்'). In such a news only
the town and the police station's town are told; other news keeps its areas."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import pocso  # noqa: E402


class TownOnly(unittest.TestCase):
    def test_the_neighbourhood_goes(self):
        d = {"tamil_headline": "சுந்தராபுரத்தில் 9 வயது சிறுமிக்கு பாலியல் தொல்லை: ஊழியர் கைது", "category": "Crime",
             "reel_script": "செவ்வாய்க்கிழமை குறிச்சி பகுதியில் உள்ள உறவினர் வீட்டில் இந்தச் சம்பவம் நடந்துள்ளது. சுந்தராபுரம் போலீசார் போக்ஸோ சட்டத்தில் கைது செய்தனர்.",
             "caption": "சுந்தராபுரம் பகுதியில் 9 வயது சிறுமிக்கு பாலியல் தொல்லை. குறிச்சி பகுதியைச் சேர்ந்த சிறுமி.",
             "slides_spec": {"slides": [{"lines": ["குறிச்சி பகுதியில் சம்பவம்"]}]}}
        self.assertTrue(pocso.hide_areas(d))
        self.assertNotIn("குறிச்சி", pocso._text(d))
        self.assertIn("செவ்வாய்க்கிழமை உறவினர் வீட்டில்", d["reel_script"])
        self.assertIn("சுந்தராபுரம் பகுதியில்", d["caption"])      # the police station's town stays

    def test_other_news_and_towns_are_untouched(self):
        d = {"tamil_headline": "குறிச்சியில் சாலை பணி தொடக்கம்", "reel_script": "குறிச்சி பகுதியில் சாலை பணி தொடங்கியது.", "caption": "", "slides_spec": {}}
        self.assertFalse(pocso.hide_areas(d))
        self.assertIn("குறிச்சி பகுதியில்", d["reel_script"])
        t = {"tamil_headline": "சிறுமிக்கு பாலியல் தொல்லை: போக்சோவில் கைது", "reel_script": "அந்தியூர் பகுதியில் சம்பவம் நடந்தது.", "caption": "", "slides_spec": {}}
        self.assertFalse(pocso.hide_areas(t))


if __name__ == "__main__":
    unittest.main()
