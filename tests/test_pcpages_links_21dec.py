import datetime, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "poster"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "research_free"))
import pcpages as P


class OwnerLinks(unittest.TestCase):
    def test_papers_include_abp_and_timesnow(self):
        self.assertIn("tamil.timesnownews.com", P.PAPERS)
        self.assertIn("tamil.abplive.com", P.PAPERS)

    def test_queries_name_abp_and_timesnow(self):
        q = " ".join(P.queries(P.cfg()["pages"]["madurai"]))
        self.assertIn("ABP", q)
        self.assertIn("டைம்ஸ் நவ்", q)

    def test_owner_link_file_lists_both_pages(self):
        t = open(os.path.join(os.path.dirname(P.__file__), "pcpages_links.txt"), encoding="utf-8").read()
        self.assertIn("kallakurichi https://www.dinamalar.com", t)
        self.assertIn("madurai https://tamil.timesnownews.com", t)

    def test_kallakurichi_dot_time_layout_is_read(self):
        t = "மூங்கில்பாடி துணை மின்நிலையம்: காலை 10.00 மணி முதல் மதியம் 3.00 மணி வரை மூங்கில்பாடி, நாகலுார், ஆலத்துார், கச்சிராயபாளையம்."
        art = {"title": "நாளை (டிச.22) மின்தடை:கள்ளக்குறிச்சி", "text": t, "url": "https://www.dinamalar.com/news/tamil-nadu-district-news-kallakurichi/tomorrow/4409068", "published": ""}
        b = P.loose_blocks(art, datetime.date(2026, 12, 21))
        self.assertEqual(1, len(b))
        self.assertEqual(datetime.date(2026, 12, 22), b[0]["day"])
        self.assertIn("கச்சிராயபாளையம்", b[0]["subs"][0]["areas"])


if __name__ == "__main__":
    unittest.main()
