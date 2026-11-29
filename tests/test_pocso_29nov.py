"""owner 29 Nov ("pocso news related do not mention name, mention the area city ... only safe to use"): news about a sexual offence
against a child names nobody and tells the place only as its town. The writer has the rule; the checker sends a story that still
names someone back to be rewritten (and it is held if the name stays); the smiling news reader is never on such a reel."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
import pocso  # noqa: E402

ARTICLE = ("திருச்சி மாவட்டம் லால்குடி அருகே உள்ள ஒரு கிராமத்தைச் சேர்ந்த 14 வயது சிறுமிக்கு பாலியல் தொல்லை கொடுத்ததாக அதே பகுதியைச் சேர்ந்த "
           "முருகன் (38) என்பவரை போலீசார் போக்சோ சட்டத்தின் கீழ் கைது செய்தனர். சிறுமியின் தாய் லட்சுமி (35) அளித்த புகாரின் பேரில் "
           "லால்குடி அனைத்து மகளிர் காவல் நிலைய போலீசார் வழக்குப் பதிவு செய்தனர்.")


def story(script, loc="லால்குடி", head="லால்குடியில் சிறுமிக்கு பாலியல் தொல்லை: இளைஞர் போக்சோவில் கைது"):
    return {"tamil_headline": head, "english_headline": "Man held under POCSO Act near Lalgudi", "category": "குற்றம்", "location": loc,
            "reel_script": script, "caption": script, "slides_spec": {"location": loc, "mini": head, "hook": [head, "போக்சோ வழக்கு"]}}


SAFE = ("லால்குடி பகுதியில் சிறுமிக்கு பாலியல் தொல்லை கொடுத்ததாக ஒருவர் கைது செய்யப்பட்டார். சிறுமியின் குடும்பத்தினர் அளித்த புகாரின் பேரில் "
        "லால்குடி அனைத்து மகளிர் காவல் நிலைய போலீசார் போக்சோ சட்டத்தின் கீழ் வழக்குப் பதிவு செய்தனர்.")


class PocsoNews(unittest.TestCase):
    def test_which_news_it_is(self):
        for t in ("இளைஞர் போக்சோவில் கைது", "சிறுமிக்கு பாலியல் தொல்லை", "பள்ளி மாணவியை பலாத்காரம் செய்த வழக்கு", "Man booked under POCSO Act",
                  "minor girl sexually assaulted"):
            self.assertTrue(pocso.is_pocso(t), t)
        for t in ("நாளை மின்தடை", "பெண்ணிடம் நகை பறிப்பு", "சிறுமி கிணற்றில் விழுந்து பலி", "மாணவர்களுக்கு இலவச சைக்கிள்"):
            self.assertFalse(pocso.is_pocso(t), t)

    def test_a_safe_story_passes(self):
        self.assertEqual(pocso.problems(story(SAFE), ARTICLE), [])

    def test_a_name_from_the_article_is_caught(self):
        self.assertEqual(pocso.article_names(ARTICLE), ["முருகன்", "லட்சுமி"])
        for bad in (SAFE + " கைதானவர் முருகன் என்று போலீசார் தெரிவித்தனர்.", SAFE.replace("சிறுமியின் குடும்பத்தினர்", "சிறுமியின் தாய் லட்சுமி")):
            p = pocso.problems(story(bad), ARTICLE)
            self.assertTrue(p and "name NOBODY" in p[0], bad[:60])
        self.assertNotIn("சிறுமி", pocso.article_names("14 வயது சிறுமி (14) மீட்கப்பட்டார்"))      # a role before the age is not a name

    def test_an_age_in_brackets_or_a_naming_word_is_caught(self):
        for bad in ("லால்குடியில் சிறுமிக்கு பாலியல் தொல்லை கொடுத்த ராஜா (41) கைது.", "பாலியல் தொல்லை: குமார் என்பவரை போலீசார் போக்சோவில் கைது செய்தனர்."):
            p = pocso.problems(story(bad), "")
            self.assertTrue(p and "name NOBODY" in p[0], bad)

    def test_only_the_town_is_told(self):
        p = pocso.problems(story(SAFE.replace("லால்குடி பகுதியில்", "லால்குடி அருகே உள்ள ஒரு கிராமத்தில்")), ARTICLE)
        self.assertTrue(any("ONLY the town or city" in x for x in p))
        p = pocso.problems(story(SAFE, loc="காந்தி தெரு, அன்பில், லால்குடி"), ARTICLE)
        self.assertTrue(any("ONLY the town or city" in x for x in p))
        self.assertEqual(pocso.problems(story(SAFE, loc="லால்குடி, திருச்சி"), ARTICLE), [])

    def test_other_news_is_left_alone(self):
        other = {"tamil_headline": "லால்குடியில் நகை திருட்டு: ராஜா (41) கைது", "reel_script": "காந்தி தெருவில் ராஜா (41) என்பவர் கைது.", "caption": "x",
                 "location": "காந்தி தெரு, லால்குடி", "slides_spec": {}}
        self.assertEqual(pocso.problems(other, "ராஜா (41) என்பவர் கைது"), [])
        self.assertEqual(pocso.problems(None, ""), [])

    def test_wired_into_the_writer_and_the_checker(self):
        rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
        for k in ("POCSO NEWS (owner 29 Nov", "name NOBODY", "ONLY as the town or city", "ABOVE rule 3"):
            self.assertIn(k, rules, k)
        src = (ROOT / "research_free" / "validate.py").read_text(encoding="utf-8")
        self.assertIn("p += pocso.problems(d, article)", src)
        import validate
        d = dict(story(SAFE + " கைதானவர் முருகன் என்று போலீசார் தெரிவித்தனர்."), importance="High", post_to="x", scenes=[{"caption": "x"}])
        self.assertTrue(any(str(x).startswith("POCSO news") for x in validate.validate(d, ARTICLE)))

    def test_the_smiling_reader_is_never_on_such_a_reel(self):
        src = (ROOT / "reel" / "reader360.py").read_text(encoding="utf-8")
        self.assertIn("if SENSITIVE.search(words):", src)
        self.assertIn("news reader left out: news about a sexual offence", src)
        self.assertIn("போக்சோ", src)


if __name__ == "__main__":
    unittest.main()
