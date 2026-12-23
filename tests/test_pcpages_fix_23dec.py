"""owner 23 Dec: Madurai / Ranipet / Kallakurichi posted no news at all. Causes checked here: the 23,000-token Trichy prompt no free model
took, the "not Trichy district news" refusal, the old print forms of the papers, good stories forgotten after one run. No network."""
import datetime
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for d in ("research_free", "poster", "reel"):
    sys.path.insert(0, str(ROOT / d))

import llm  # noqa: E402
import pcpages as P  # noqa: E402
import pcnews as N  # noqa: E402

CFG = json.loads((ROOT / "poster" / "pcpages.json").read_text(encoding="utf-8"))
NOW = datetime.datetime(2026, 12, 23, 9, 0, tzinfo=P.IST)


def dist(key):
    return P.District(key, CFG["pages"][key])


def art(title, text="", url="https://www.dinamalar.com/news/tamil-nadu-district-news-viluppuram/x/1"):
    return {"url": url, "title": title, "text": text, "published": (NOW - datetime.timedelta(hours=3)).isoformat()}


ARTICLE = ("கள்ளக்குறிச்சி மாவட்டம், உளுந்தூர்பேட்டையில் வீட்டின் பூட்டை உடைத்து 10 பவுன் நகைகள் திருடப்பட்டன. உளுந்தூர்பேட்டை நடராஜன் நகரைச் சேர்ந்தவர் "
           "வீட்டைப் பூட்டிவிட்டு மருத்துவமனைக்குச் சென்றார். செவ்வாய்க்கிழமை காலை வீட்டின் கதவுகள் திறந்து கிடந்தன. பீரோவில் இருந்த நகைகளும் பணமும் "
           "காணவில்லை. இதுகுறித்த புகாரின் பேரில் போலீஸார் வழக்குப் பதிவு செய்து விசாரித்து வருகின்றனர். ") * 2

ANSWER = {"tamil_headline": "உளுந்தூர்பேட்டையில் வீட்டின் பூட்டை உடைத்து நகைகள் திருட்டு", "english_headline": "Jewels stolen from a house",
          "category": "Crime", "location": "Ulundurpet, Kallakurichi district", "importance": "Medium", "cat": "திருட்டு", "loc": "உளுந்தூர்பேட்டை",
          "hl1": "உளுந்தூர்பேட்டை: வீட்டில் திருட்டு", "hl2": "10 பவுன் நகை திருட்டு",
          "slides": [{"title": "சம்பவம்", "lines": ["வீட்டின் பூட்டு உடைப்பு", "10 பவுன் நகைகள் திருட்டு"]}] * 3,
          "reel": "உளுந்தூர்பேட்டையில் வீட்டின் பூட்டு உடைப்பு. 10 பவுன் நகைகள் திருடப்பட்டன.",
          "details": "உளுந்தூர்பேட்டை நடராஜன் நகரில் வீட்டின் பூட்டை உடைத்து நகைகளும் பணமும் திருடப்பட்டன. போலீஸார் விசாரித்து வருகின்றனர்.",
          "hashtags": ["#திருட்டு", "#போலீஸ்"], "scene": "A broken door lock of a small house in a Tamil Nadu town, morning light, police nearby"}


class Fix23Dec(unittest.TestCase):
    def test_old_print_forms_are_this_district(self):
        self.assertTrue(dist("kallakurichi").has_place("உளுந்துார்பேட்டையில் திருட்டு"))
        self.assertTrue(dist("kallakurichi").has_place("திருக்கோவிலுார் ஆற்றில்"))
        self.assertEqual(P.modern_ta("இளைஞா்"), "இளைஞர்")

    def test_district_by_headline_or_dateline(self):
        d = dist("kallakurichi")
        self.assertTrue(N.relevant(d, art("பைக்குகள் மோதல்: இளைஞா் உயிரிழப்பு", "கள்ளக்குறிச்சி மாவட்டம், சங்கராபுரம் அருகே பைக்குகள் மோதின.")))
        self.assertTrue(N.relevant(d, art("தென்பெண்ணை ஆற்று குடிநீர் திட்டம் ஆய்வு", "திருக்கோவிலுார்: தென்பெண்ணை ஆற்றில் ...")))
        self.assertFalse(N.relevant(d, art("பைக்குகள் மோதல் வாலிபர் பலி", "செஞ்சி: செஞ்சி அருகே பைக்குகள் மோதிய விபத்தில் ...")))
        self.assertFalse(N.relevant(d, art("பணம் வைத்து சூதாட்டம்: 5 போ் கைது", "விழுப்புரம் மாவட்டம், மரக்காணம் அருகே ...")))
        # 'broke the lock' is not the village பூட்டை
        self.assertFalse(N.relevant(d, art("வீட்டின் பூட்டை உடைத்து திருட்டு", "விழுப்புரம்: வீட்டின் பூட்டை உடைத்து ...")))

    def test_high_court_bench_is_not_madurai_news(self):
        a = art("ஸ்ரீவைகுண்டம் நிர்வாகிகள் வழக்கை மீண்டும் விசாரிக்கக் கோரி மனு", "மதுரை: உயர்நீதிமன்ற மதுரை கிளையில் ...",
                "https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/x/2")
        self.assertFalse(N.relevant(dist("madurai"), a))

    def test_lengths_never_hold_a_story_but_facts_do(self):
        soft = ["reel_script has 102 words; need 60-66", "sentence 1 (one-line story) has 14 words", "hl1 is 44 characters (max 40)",
                "slide 1 line 1 longer than 60 characters"]
        hard = ["numbers not found in the article: 12", "fact-check: wrong place", "reel_script has English words (EB)"]
        self.assertEqual(N.blocking(soft + hard), hard)

    def test_story_is_filed_with_a_short_prompt(self):
        sent = []
        old = llm.ask_json

        def fake(system, user, *a, **k):
            sent.append(len((system + user).encode()) // 3)
            return ({"ok": True, "problems": []}, "fake/check") if "fact-checker" in system else (dict(ANSWER), "fake/writer")
        llm.ask_json = fake
        try:
            a = art("வீட்டின் பூட்டை உடைத்து நகைகள் திருட்டு", ARTICLE)
            story, why = N.write_story("kallakurichi", CFG["pages"]["kallakurichi"], a, [])
        finally:
            llm.ask_json = old
        self.assertEqual(why, "")
        self.assertNotIn("NOT CLEAN", story["verification"])
        self.assertIn("கள்ளக்குறிச்சி த்ரீ சிக்ஸ்டி", story["reel_script"])
        self.assertLess(max(sent), 6000)      # the Groq free models take about 8,000 tokens a request

    def test_a_good_story_not_posted_stays_a_candidate(self):
        u = "https://www.dinamalar.com/news/tamil-nadu-district-news-kallakurichi/a/4400001"
        a = art("உளுந்தூர்பேட்டையில் நகை கொள்ளை", ARTICLE, u)
        st, c = {}, dict(CFG)
        old, N.recent_rows = N.recent_rows, lambda skip_page=None: []
        try:
            got = N.choose("kallakurichi", CFG["pages"]["kallakurichi"], st, NOW, c, items=[{"url": u}], read=lambda _u: dict(a))
        finally:
            N.recent_rows = old
        self.assertEqual(len(got), 1)
        self.assertTrue(st["news_seen"][u].endswith("+"))


if __name__ == "__main__":
    unittest.main()
