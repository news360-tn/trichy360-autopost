"""owner 14 Dec: (1) a role abbreviation inside a place name is not expanded ('எஸ்.ஐ.எச்.எஸ் காலனி' was read 'காவல் உதவி ஆய்வாளர்எச்.எஸ்');
(2) popular place first - headline, voice sentence 1 and cover hl1 open with the district / city / big town, never a small village
(Kovai Minnal's power cut opening 'கோவை மாவட்டத்தில் நாளை மின்தடை' 3,562 views vs ours opening with a village 903)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import names      # noqa: E402
import validate as V      # noqa: E402

# a fixed rank list so the test is the same on every page: 3 district, 2 town, 1 village, 0 city area
RANK = {"கோவை": 3, "பொள்ளாச்சி": 2, "நெகமம்": 1, "காந்திபுரம்": 0, "துடியலூர்": 1}


class Abbr14Dec(unittest.TestCase):
    def test_si_inside_colony_name(self):
        s = names.spoken("எஸ்.ஐ.எச்.எஸ் காலனி பகுதிகளில் மின்தடை.")
        self.assertNotIn("ஆய்வாளர்", s)
        self.assertIn("எஸ் ஐ எச் எஸ் காலனி", s)

    def test_si_with_space_before_colony(self):
        self.assertNotIn("ஆய்வாளர்", names.spoken("எஸ்.ஐ. நகர் பகுதியில் கூட்டம்."))

    def test_role_alone_still_spoken(self):
        s = names.spoken("எஸ்.ஐ. ராஜா வழக்குப் பதிந்தார். டி.எஸ்.பி. விசாரணை நடத்தினார். எஸ்.ஐ.க்கு பாராட்டு.")
        self.assertIn("காவல் உதவி ஆய்வாளர் ராஜா", s)
        self.assertIn("காவல் துணை கண்காணிப்பாளர்", s)
        self.assertEqual(s.count("காவல் உதவி ஆய்வாளர"), 2)

    def test_person_initials_glued_not_a_role(self):      # Salem RN-692: S.P. Velumani is a person
        s = names.spoken("எஸ்.பி.வேலுமணி பேசினார்.")
        self.assertNotIn("கண்காணிப்பாளர்", s)
        self.assertIn("எஸ் பி வேலுமணி", s)

    def test_role_endings(self):      # Namakkal RN-1146: 'கண்காணிப்பாளர்க்கள்'
        s = names.spoken("ஏ.டி.எஸ்.பி.க்கள், டி.எஸ்.பி.க்கள் மற்றும் எஸ்.ஐ.க்கு")
        self.assertIn("கூடுதல் காவல் கண்காணிப்பாளர்கள்", s)
        self.assertIn("காவல் துணை கண்காணிப்பாளர்கள்", s)
        self.assertIn("காவல் உதவி ஆய்வாளருக்கு", s)
        self.assertNotIn("ர்க்கள்", s)

    def test_units_unchanged(self):
        self.assertIn("கிலோமீட்டர் சாலை", names.spoken("5 கி.மீ. சாலை"))


class LeadPlace14Dec(unittest.TestCase):
    def test_power_cut_village_first_flagged_and_fixed(self):
        d = {"tamil_headline": "மன்னம்பாளையத்தில் நாளை (டிசம்பர் 14) மின்தடை", "category": "மின் தடை",
             "reel_script": "மன்னம்பாளையத்தில் நாளை, டிசம்பர் 14ஆம் தேதி மின்தடை. காலை 10 மணி முதல் மதியம் 3 மணி வரை.",
             "slides_spec": {"hl1": "துடியலூர் உட்பட பல பகுதிகளில் டிச.14"}}
        fields = [f for f, _, _ in V.lead_places(d, RANK)]
        self.assertEqual(fields, ["tamil_headline", "reel_script"])      # the cover 'X உட்பட பல பகுதிகளில்' is the right power-cut form
        self.assertTrue(all(p.startswith(V.LEAD_PREFIX) for p in V.lead_place_problems(d, RANK)))
        with unittest.mock.patch.object(V, "_district", return_value="கோவை"):
            V.fix_lead_places(d, RANK)
        self.assertTrue(d["tamil_headline"].startswith("கோவை மாவட்டம் மன்னம்பாளையத்தில்"))
        self.assertTrue(d["reel_script"].startswith("கோவை மாவட்டம் மன்னம்பாளையத்தில் நாளை"))
        self.assertIn("காலை 10 மணி", d["reel_script"])      # the rest is untouched
        self.assertEqual(V.lead_places(d, RANK), [])

    def test_power_cut_district_first_ok(self):
        d = {"tamil_headline": "கோவை மாவட்டத்தில் நாளை (டிசம்பர் 14) மின்தடை: காலை 10 முதல் மதியம் 3 மணி வரை", "category": "மின் தடை",
             "reel_script": "கோவை மாவட்டத்தில் நாளை மின்தடை. டிசம்பர் 14ஆம் தேதி பல பகுதிகளில்.",
             "slides_spec": {"hl1": "துடியலூர் உட்பட பல பகுதிகளில் டிச.14"}}
        self.assertEqual(V.lead_place_problems(d, RANK), [])

    def test_accident_village_first_flagged(self):
        d = {"tamil_headline": "நெகமத்தில் பைக் மோதி முதியவர் பலி", "category": "விபத்து",
             "reel_script": "நெகமத்தில் பைக் மோதி முதியவர் உயிரிழந்தார். போலீசார் விசாரணை.",
             "slides_spec": {"hl1": "காந்திபுரத்தில் வழிப்பறி"}}
        got = {f: (w, r) for f, w, r in V.lead_places(d, RANK)}
        self.assertEqual(set(got), {"tamil_headline", "reel_script", "hl1"})
        with unittest.mock.patch.object(V, "_district", return_value="கோவை"):
            V.fix_lead_places(d, RANK)
        self.assertEqual(d["slides_spec"]["hl1"], "கோவை காந்திபுரத்தில் வழிப்பறி")      # a city area: the city name, not 'மாவட்டம்'
        self.assertTrue(d["tamil_headline"].startswith("கோவை மாவட்டம் நெகமத்தில்"))

    def test_crime_big_town_first_ok(self):
        d = {"tamil_headline": "பொள்ளாச்சி அருகே நெகமத்தில் வீட்டில் கொள்ளை", "category": "குற்றம்",
             "reel_script": "நாளை இல்லை. பொள்ளாச்சி அருகே நெகமத்தில் வீட்டில் 10 பவுன் நகை கொள்ளை.",
             "slides_spec": {"hl1": "கோவை காந்திபுரத்தில் வழிப்பறி"}}
        d["reel_script"] = "பொள்ளாச்சி அருகே நெகமத்தில் வீட்டில் 10 பவுன் நகை கொள்ளை."
        self.assertEqual(V.lead_place_problems(d, RANK), [])

    def test_unknown_word_not_flagged(self):
        d = {"tamil_headline": "பேரூராட்சி தலைவர் தேர்தல் அறிவிப்பு", "reel_script": "பைக் திருட்டு கும்பல் கைது.", "category": "அரசியல்",
             "slides_spec": {"hl1": "இளைஞர் கைது"}}
        self.assertEqual(V.lead_place_problems(d, RANK), [])

    def test_fame_order(self):
        self.assertEqual(V.fame_order(["துடியலூர்", "பொள்ளாச்சி", "மன்னம்பாளையம்"], RANK)[0], "பொள்ளாச்சி")


import unittest.mock      # noqa: E402

if __name__ == "__main__":
    unittest.main()
