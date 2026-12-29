"""29 Dec: political news is posted too. An old list dropped every headline with இடைத்தேர்தல், பிரதமர், தேர்தல் ஆணையம் or உச்ச நீதிமன்றம் as
"not our district", also when the headline named our own town (two Perundurai by-election stories were lost on the Erode page that evening)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import allnews  # noqa: E402

OWN = next(p for p in ("நாமக்கல்", "கரூர்", "சேலம்", "பெருந்துறை", "திருச்சி", "பல்லடம்", "பொள்ளாச்சி") if allnews.has_place(p))


class LocalPolitics(unittest.TestCase):
    def test_own_place_is_local(self):
        for t in (OWN + " இடைத்தேர்தல்: அதிமுக கைப்பற்ற தீவிரம்", OWN + " தொகுதி தேர்தல்: தேர்தல் ஆணையம் ஆலோசனை",
                  OWN + " வருகிறார் பிரதமர் மோடி: பாதுகாப்பு தீவிரம்", OWN + " கோவில் வழக்கு: உச்ச நீதிமன்றம் உத்தரவு"):
            self.assertFalse(allnews.outside_district(t), t)

    def test_no_own_place_stays_out(self):
        for t in ("கொளத்தூர் இடைத்தேர்தல்: ஸ்டாலின் போட்டியிடுவாரா என கேள்வி", "பிரதமர் மோடி பாராட்டு", "மாநிலங்களவையில் மசோதா நிறைவேற்றம்",
                  "5 தொகுதி இடைத்தேர்தல் தடை வழக்கு இன்று தீர்ப்பு", "உச்ச நீதிமன்றம் கேள்வி"):
            self.assertTrue(allnews.outside_district(t), t)

    def test_statewide_list_stays_out(self):
        self.assertTrue(allnews.outside_district(OWN + " உள்பட 5 மாவட்டங்களில் இடைத்தேர்தல் பணி"))
        self.assertTrue(allnews.outside_district("தமிழகம் முழுவதும் " + OWN + " உள்பட பல இடங்களில் சோதனை"))


if __name__ == "__main__":
    unittest.main()
