"""30 Dec: Salem RN-1149 (a theft in a bus at Rajapalayam, Virudhunagar) went out on Salem 360 because no page's list had the town; Erode RN-1143
('கள்ளக்குறிச்சிக்கு அனுப்பப்பட்ட 93 ஆயிரம் சேலைகள்', filed by the paper on its Erode page) was refused for the town the goods were sent to."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import allnews as A  # noqa: E402
import districtguard as G  # noqa: E402
import post  # noqa: E402

OURS = tuple(getattr(post, "DISTRICTS", ("namakkal",)))


def refused(head, slug="", loc=""):
    src = f"https://www.dinamalar.com/news/tamil-nadu-district-news-{slug}/x/1" if slug else ""
    return post.picked_wrong_district({"headline_ta": head, "reel_script": "", "source": src, "location": "", "caption": "",
                                       "slides_spec": '{"loc": "%s"}' % loc})


class FarTowns(unittest.TestCase):
    def test_the_event_town_decides(self):
        own = {"namakkal": "நாமக்கல்", "coimbatore": "கோவை", "karur": "கரூர்", "salem": "சேலம்", "erode": "ஈரோடு", "trichy": "திருச்சி"}.get(OURS[0], "திருப்பூர்")
        self.assertTrue(refused(f"ராஜபாளையத்தில் பஸ்சில் நகை பறித்த {own} பெண் கைது", loc="ராஜபாளையம்"))
        for t in ("அருப்புக்கோட்டையில் விபத்து", "ஆவடியில் தீ விபத்து", "செய்யாறு அருகே விபத்து"):
            self.assertTrue(G.other_place(t), t)

    def test_our_own_places_and_common_words_stay(self):
        for t in ("மின்கம்பத்தில் பைக் மோதி வாலிபர் பலி", "பெரிய குளத்தில் மீன்கள் இறப்பு", "ஏரிகளைத் தூர்வார கோரிக்கை"):
            self.assertFalse(G.far_town(t, A), t)
        for w in G.FAR_TOWNS:
            if A.has_place(w):
                self.assertFalse(G.far_town(w, A), w)

    def test_goods_sent_to_another_district(self):
        h = "கள்ளக்குறிச்சிக்கு அனுப்பப்பட்ட 93 ஆயிரம் பழைய சேலைகள் திரும்பப் பெற உத்தரவு"
        self.assertEqual(refused(h, OURS[0]), "")
        self.assertTrue(refused(h))      # no page of ours filed it: still refused
        self.assertTrue(refused("கள்ளக்குறிச்சியில் 93 ஆயிரம் பழைய சேலைகள் பறிமுதல்", OURS[0]))

    def test_a_leaders_news_belongs_to_his_town_only_when_it_happens_there(self):      # owner 30 Dec: what he says in Chennai (Salem RN-1111) is no Salem news
        if A.has_place("எடப்பாடி"):
            row = {"headline_ta": "வறட்சியால் விவசாயிகள் உயிரிழப்பு: இழப்பீடு வழங்க எடப்பாடி பழனிசாமி கோரிக்கை", "reel_script": "", "location": "", "caption": "",
                   "source": "https://www.dinakaran.com/district/chennai-1", "slides_spec": "{}"}
            self.assertNotEqual(post.picked_wrong_district(row), "")
            row["headline_ta"] = "எடப்பாடியில் எடப்பாடி பழனிசாமி பிரசாரம்: திரளான மக்கள் வரவேற்பு"
            self.assertEqual(post.picked_wrong_district(row), "")

    def test_a_plain_story_of_ours_is_never_held(self):
        self.assertEqual(refused("அங்கன்வாடி ஊழியர்கள் ஆர்ப்பாட்டம்: 5 முக்கிய கோரிக்கைகள்", OURS[0]), "")


if __name__ == "__main__":
    unittest.main()
