"""owner 12 Dec: no adult ages, no family list - only the person the news is about; a child's / elder's age stays"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "research_free"))
import names, validate


class FamilyAge(unittest.TestCase):
    def test_adult_age_dropped(self):
        self.assertEqual(names.ages("உரிமையாளர் செல்வம் (47) கைது"), "உரிமையாளர் செல்வம் கைது")
        self.assertEqual(names.ages("செல்வம் (47 வயது) கைது"), "செல்வம் கைது")
        self.assertEqual(names.ages("செல்வம் (வயது 47) கைது"), "செல்வம் கைது")
        self.assertEqual(names.ages("செல்வம், 47, கைது"), "செல்வம், கைது")

    def test_child_and_elder_age_kept(self):
        self.assertEqual(names.ages("கவுசிக், 14, ஸ்ரீதர், 15, ஆகியோரும்"), "கவுசிக் (14 வயது), ஸ்ரீதர் (15 வயது), ஆகியோரும்")
        self.assertEqual(names.ages("பழனியம்மாள் (75) உயிரிழந்தார்"), "பழனியம்மாள் (75 வயது) உயிரிழந்தார்")

    def test_other_adult_age_forms_dropped(self):
        self.assertEqual(names.ages("அப்துல் மஜித், 30 வயது; கைது"), "அப்துல் மஜித்; கைது")
        self.assertEqual(names.ages("அலங்காநத்தம் கிராமத்தைச் சேர்ந்த 40 வயது சுப்பிரமணி கோயிலுக்கு"), "அலங்காநத்தம் கிராமத்தைச் சேர்ந்த சுப்பிரமணி கோயிலுக்கு")
        self.assertEqual(names.ages("பைக் விபத்தில் 25 வயது இளைஞர் உயிரிழந்தார்."), "பைக் விபத்தில் இளைஞர் உயிரிழந்தார்.")
        self.assertEqual(names.ages("அவர் ஜானகிராமன், 52 வயது என்பதும்"), "அவர் ஜானகிராமன் என்பதும்")
        self.assertEqual(names.ages("14 வயது சிறுவன், 70 வயதான மூதாட்டி"), "14 வயது சிறுவன், 70 வயதான மூதாட்டி")

    def test_review_cases(self):
        self.assertEqual(names.ages("குமரேசன், 29 வயது, முருகன், 29 வயது ஆகியோரைக் கைது செய்தனர்."), "குமரேசன், முருகன் ஆகியோரைக் கைது செய்தனர்.")
        self.assertEqual(names.ages("தொழிலாளி ஆறுமுகம், 58 வயது, என்பவரை யானை தாக்கியது."), "தொழிலாளி ஆறுமுகம், என்பவரை யானை தாக்கியது.")
        self.assertEqual(names.ages("சேர்ந்த 24 வயது சுபாஷ் என்பவரை போலீசார் கைது செய்தனர்."), "சேர்ந்த சுபாஷ் என்பவரை போலீசார் கைது செய்தனர்.")
        self.assertEqual(names.ages("சேர்ந்த ஆறுமுகம், 56 வயதுடையவர். அவர்"), "சேர்ந்த ஆறுமுகம். அவர்")
        self.assertEqual(names.ages("இறந்தவர் 40 முதல் 50 வயது மதிக்கத்தக்க பெண் என போலீசார் தெரிவித்தனர்."),
                         "இறந்தவர் 40 முதல் 50 வயது மதிக்கத்தக்க பெண் என போலீசார் தெரிவித்தனர்.")

    def test_cards_and_short_sentences(self):
        self.assertEqual(names.ages('["ஜானகிராமன், <b>52 வயது</b>", "தெற்கு"]'), '["ஜானகிராமன்", "தெற்கு"]')
        self.assertEqual(names.ages('"அவர் தூக்கியெறிந்த கல் 23 வயது <b>நவீன்</b> மீது விழுந்தது"'), '"அவர் தூக்கியெறிந்த கல் <b>நவீன்</b> மீது விழுந்தது"')
        self.assertEqual(names.ages('"வெள்ளாளப்பட்டியைச் சேர்ந்த <b>54 வயது</b> சுப்ரமணி"'), '"வெள்ளாளப்பட்டியைச் சேர்ந்த சுப்ரமணி"')
        self.assertEqual(names.ages("தெரியவந்தது. அவருக்கு 24 வயது. சொந்தப் பயன்பாட்டுக்காக"), "தெரியவந்தது. சொந்தப் பயன்பாட்டுக்காக")
        self.assertEqual(names.ages("உரிமையாளர் கோபாலகிருஷ்ணன் 35 வயது. அவர் திருச்சி"), "உரிமையாளர் கோபாலகிருஷ்ணன். அவர் திருச்சி")
        self.assertEqual(names.ages("குணசேகரன், 45 வயது, ஆகிய மூவரையும்"), "குணசேகரன் ஆகிய மூவரையும்")
        self.assertEqual(names.ages('"அவரது <b>5 வயது</b> மகன்"'), '"அவரது <b>5 வயது</b> மகன்"')
        self.assertEqual(names.ages('"10 முதல் 20 வயது வரையிலான மாணவ-மாணவிகள்"'), '"10 முதல் 20 வயது வரையிலான மாணவ-மாணவிகள்"')

    def test_dash_and_bracket_lists(self):
        self.assertEqual(names.ages('"முத்துராமன், <b>45 வயது</b> - 12 பாட்டில்கள்"'), '"முத்துராமன் - 12 பாட்டில்கள்"')
        self.assertEqual(names.ages("செல்வம் (35), குணசேகரன் (45), ஆகிய மூவரையும்"), "செல்வம், குணசேகரன் ஆகிய மூவரையும்")

    def test_age_limits_untouched(self):
        for same in ("18 முதல் 35 வயது வரை உள்ளவர்கள் விண்ணப்பிக்கலாம்.", "21 வயது பூர்த்தி அடைந்தவர்கள் பங்கேற்கலாம்.",
                     "வயது வரம்பு 18 முதல் 40 வயது.", "25 வயதுக்கு மேற்பட்ட பெண்கள் பயன்பெறலாம்."):
            self.assertEqual(names.ages(same), same)

    def test_family_count_rule(self):
        rules = open(os.path.join(os.path.dirname(__file__), "..", "research_free", "rules.md"), encoding="utf-8").read()
        self.assertIn("மனைவி, ஒரு மகன், ஒரு மகள் உள்ளனர்", rules)

    def test_dates_untouched(self):
        for same in ("டிசம்பர் (12)", "அக்டோபர், 26, அன்று", "75 வயது மூதாட்டி"):
            self.assertEqual(names.ages(same), same)

    def test_caption_check_ignores_ages(self):
        art = "ராசிபுரம் அருகே லாரி மோதி விவசாயி செல்வம் (47) உயிரிழந்தார். அவரது மனைவி கலா (40). லாரி மோதி விவசாயி உயிரிழந்த சம்பவம் ராசிபுரம் போலீசார் 2 பேர் கைது."
        story = "ராசிபுரம் அருகே லாரி மோதி விவசாயி உயிரிழந்தார் போலீசார் கைது"
        miss = validate.caption_missing_facts("ராசிபுரம் அருகே லாரி மோதி விவசாயி செல்வம் உயிரிழந்தார். 2 பேர் கைது.", art, story)
        self.assertFalse([m for m in miss if m.startswith(("47", "40"))], miss)

    def test_rules_and_factcheck_carry_the_rule(self):
        here = os.path.join(os.path.dirname(__file__), "..", "research_free")
        rules = open(os.path.join(here, "rules.md"), encoding="utf-8").read()
        self.assertIn("PEOPLE AND FAMILY - SHORT", rules)
        self.assertNotIn("time, age, amount", rules)
        import run
        self.assertIn("family member's name / age that the draft leaves out", run.CHECK)


if __name__ == "__main__":
    unittest.main()
