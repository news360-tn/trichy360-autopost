"""owner 13 Dec (Tirupur கரடிவாவி cut refused as 'duplicate after write'): a power cut is a duplicate only of a filed power cut
(same article, or same cut day + same areas) - never of another story with similar words"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import collect      # noqa: E402

ART = {"url": "https://www.dinamani.com/x/power-outage-in-karadivavi-tomorrow", "title": "கரடிவாவியில் நாளை மின்தடை",
       "published": "2026-12-13T00:58:04+05:30"}
D = {"tamil_headline": "கரடிவாவியில் நாளை (டிசம்பர் 14) மின்தடை: காலை 10 முதல் பிற்பகல் 3 மணி வரை",
     "reel_script": "கரடிவாவியில் நாளை டிசம்பர் 14 மின்தடை. பல்லடம் ஊத்துக்குளி பகுதிகளில் காலை 10 முதல் பிற்பகல் 3 மணி வரை மின்விநியோகம் இருக்காது."}


class PowerCutDup13Dec(unittest.TestCase):
    def test_other_story_with_same_words_is_not_a_duplicate(self):
        other = {"story_id": "RN-1", "headline_ta": "பல்லடம் ஊத்துக்குளி பகுதியில் சாலை பணி", "researched": "2026-12-13T04:00:00+05:30",
                 "reel_script": D["reel_script"], "source": "https://x/other"}
        with mock.patch.object(collect, "_filed_script", lambda r: r.get("reel_script", "")):
            self.assertFalse(collect.is_dup(ART, D, [other]))

    def test_other_day_other_area_cut_is_not_a_duplicate(self):
        other = {"story_id": "RN-2", "headline_ta": "உடுமலை இந்திரா நகர் பகுதியில் நாளை (டிசம்பர் 14) மின் தடை காலை 9 முதல் மாலை 5 வரை",
                 "researched": "2026-12-13T04:44:00+05:30", "reel_script": "உடுமலை இந்திரா நகர் பகுதியில் நாளை மின் தடை.", "source": "https://x/u"}
        with mock.patch.object(collect, "_filed_script", lambda r: r.get("reel_script", "")):
            self.assertFalse(collect.is_dup(ART, D, [other]))

    def test_same_article_cut_is_a_duplicate(self):
        same = {"story_id": "RN-3", "headline_ta": D["tamil_headline"], "researched": "2026-12-13T05:00:00+05:30",
                "reel_script": D["reel_script"], "source": ART["url"]}
        with mock.patch.object(collect, "_filed_script", lambda r: r.get("reel_script", "")):
            self.assertTrue(collect.is_dup(ART, D, [same]))


if __name__ == "__main__":
    unittest.main()
