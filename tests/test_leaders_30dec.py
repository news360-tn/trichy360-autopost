"""30 Dec: Karur RN-863 (எடப்பாடி பழனிசாமி praises செந்தில் பாலாஜி) was refused at posting: the leader's name was read as the town Edappadi.
A headline that names another town itself is still refused."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import districtguard as G  # noqa: E402
import post  # noqa: E402


def refused(head):
    return post.picked_wrong_district({"headline_ta": head, "reel_script": "", "source": "", "location": "", "caption": "", "slides_spec": "{}"})


class LeadersAreNoTowns(unittest.TestCase):
    def test_a_leader_is_not_a_town(self):
        for h in ("செந்தில் பாலாஜியை புகழ்ந்த எடப்பாடி பழனிசாமி: சமூக வலைதளங்களில் கிண்டல்", "எடப்பாடி கே.பழனிசாமி பேட்டி", "எடப்பாடி பழனிச்சாமிக்கு வரவேற்பு",
                  "எடப்பாடியார் பிறந்தநாள் விழா"):
            self.assertEqual(refused(h), "", h)
            self.assertFalse(G.other_place(h), h)

    def test_another_town_is_still_refused(self):
        for h in ("எடப்பாடி பழனிசாமி மதுரையில் பேட்டி", "திண்டுக்கல்லில் விழா", "திருவண்ணாமலையில் விபத்து"):
            self.assertTrue(refused(h) or G.own_place(h), h)
        self.assertTrue(refused("திண்டுக்கல்லில் விழா"))
        self.assertTrue(refused("திருவண்ணாமலையில் விபத்து"))


if __name__ == "__main__":
    unittest.main()
