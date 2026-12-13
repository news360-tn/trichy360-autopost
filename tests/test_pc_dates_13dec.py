"""owner 13 Dec (Tirupur): கரடிவாவி's 14 Dec cut was refused 3 times as a 'duplicate' of உடுமலை's 14 Dec cut - the only shared
'place' was the month word டிசம்பர். A month / weekday / date word is never a place: different areas on the same day stay two news."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))


def spc():
    import freshness
    if hasattr(freshness, "same_power_cut"):
        return freshness.same_power_cut
    import powercut_compat
    return powercut_compat.same_power_cut


A = "உடுமலை இந்திரா நகர் பகுதியில் நாளை (டிசம்பர் 14) மின் தடை காலை 9 முதல் மாலை 5 வரை"
B = "கரடிவாவியில் நாளை (டிசம்பர் 14) மின்தடை: காலை 9 முதல் மாலை 5 மணி வரை"
C = "உடுமலையில் நாளை (டிசம்பர் 14) மின் தடை: இந்திரா நகர் பகுதிகள்"


class PowerCutDates13Dec(unittest.TestCase):
    def test_different_areas_same_day_are_two_cuts(self):
        self.assertFalse(spc()(A, "2026-12-13T04:44:00+05:30", B, "2026-12-12T10:00:00+05:30"))

    def test_weekday_word_is_not_a_place(self):
        a = "வடுகபட்டியில் திங்கள்கிழமை (டிசம்பர் 14) மின்தடை"
        b = "பூலாங்கிணறில் திங்கள்கிழமை (டிசம்பர் 14) மின்தடை"
        self.assertFalse(spc()(a, "2026-12-13T06:00:00+05:30", b, "2026-12-13T07:00:00+05:30"))

    def test_same_area_same_day_is_still_one_cut(self):
        self.assertTrue(spc()(A, "2026-12-13T04:44:00+05:30", C, "2026-12-12T10:00:00+05:30"))


if __name__ == "__main__":
    unittest.main()
