"""owner 13 Dec: the viral news pattern on all 7 pages (research_free/viral.py) - specific headline (soft writer check), targeted send
line in the voice and the caption, the caption's key lines first, save / follow-up lines, 5 hashtags in a fixed order, sends per reach
in the learning engine."""
import datetime
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import viral  # noqa: E402
import validate  # noqa: E402

LAST = validate.LAST
ARTICLE = ("கல்லூரி மாணவர்கள் தங்கியிருந்த அறைகளில் போலீசார் சோதனை நடத்தினர். அப்போது 250 கிராம் கஞ்சா, கத்தி, அரிவாள் ஆகியவை "
           "பறிமுதல் செய்யப்பட்டன. தப்பியோடிய இருவரை போலீசார் தேடி வருகின்றனர்.")


def story(head, script_body="போலீசார் சோதனை நடத்தினர். பொருட்கள் பறிமுதல் செய்யப்பட்டன.", cap_extra=""):
    return {"tamil_headline": head, "category": "Crime & Safety", "slides_spec": {"v": 3, "hl1": head[:38], "hl2": "", "slides": []},
            "reel_script": f"{script_body} {LAST}",
            "caption": (f"🚨 {head}\n\n📰 முழு விவரம்:\nபோலீசார் சோதனை நடத்தினர்.\nபொருட்கள் பறிமுதல் செய்யப்பட்டன.\n📍 இடம்: நகரம்\n"
                        f"{cap_extra}தேவைப்படுவோருக்கு Share செய்யுங்கள்\n\nTown news | News\n📍 நகரம் | 13 டிசம்பர் 2026\n"
                        f"{validate.FOLLOW}\n\n#A #B #C #D #E")}


class Headline(unittest.TestCase):
    def test_vague_word_with_specifics_is_flagged(self):
        p = viral.headline_problems(story("கல்லூரி அறைகளில் கஞ்சா, ஆயுதங்கள் பறிமுதல்"), ARTICLE)
        self.assertEqual(len(p), 1)
        self.assertTrue(p[0].startswith(viral.PREFIX))
        self.assertIn("250 கிராம்", p[0])
        self.assertIn("அரிவாள்", p[0])

    def test_specific_headline_passes(self):
        self.assertEqual(viral.headline_problems(story("கல்லூரி அறைகளில் 250 கிராம் கஞ்சா, அரிவாள் பறிமுதல்"), ARTICLE), [])

    def test_vague_word_without_specifics_in_article_passes(self):
        self.assertEqual(viral.headline_problems(story("பலர் பங்கேற்ற விழா"), "விழாவில் மக்கள் பங்கேற்றனர்."), [])

    def test_power_cut_is_left_to_cutshare(self):
        d = story("மாவட்டத்தில் நாளை பல்வேறு பகுதிகளில் மின்தடை")
        self.assertEqual(viral.headline_problems(d, "நாளை 11 பகுதிகளில் மின்தடை. 250 கிராம்"), [])
        self.assertEqual(viral.apply(d), [])

    def test_soft_problem_is_one_try_only(self):
        import run
        errs = [viral.PREFIX + " x", "hl2 longer than 28 characters"]
        self.assertEqual(run._soft(errs, True), errs)
        self.assertEqual(run._soft(errs, False), ["hl2 longer than 28 characters"])

    def test_validate_reports_it(self):
        src = (ROOT / "research_free" / "validate.py").read_text(encoding="utf-8")
        self.assertIn("viral.headline_problems(d, article)", src)


class SendLine(unittest.TestCase):
    def test_theft_gets_voice_and_caption_line(self):
        d = story("நகரில் வீட்டில் 20 பவுன் நகை திருட்டு")
        done = viral.apply(d, day=datetime.date(2026, 12, 13))
        self.assertIn("voice send line", done)
        line = viral.send_line(d, datetime.date(2026, 12, 13))
        self.assertIn(line, viral.SEND["theft"])
        rs = d["reel_script"]
        self.assertTrue(rs.endswith(LAST))
        self.assertLess(rs.index(line), rs.index(LAST))
        self.assertIn("📢 " + line, d["caption"])
        self.assertNotIn("தேவைப்படுவோருக்கு Share", d["caption"])      # the general prompt gives way to the targeted line
        self.assertEqual(viral.apply(d, day=datetime.date(2026, 12, 13)), [])      # idempotent
        self.assertEqual(d["caption"].count("📢"), 1)

    def test_topics(self):
        cases = {"பைக் மீது லாரி மோதி விபத்து: வாலிபர் உயிரிழப்பு": "accident", "தனியார் வேலைவாய்ப்பு முகாம்: 500 பணியிடங்கள்": "jobs",
                 "ஆன்லைன் லாட்டரி மோசடி: 8 பேர் கைது": "scam", "நாளை கனமழை எச்சரிக்கை": "weather",
                 "அரசு மருத்துவமனையில் இலவச கண் பரிசோதனை முகாம்": "health", "பள்ளிகளுக்கு நாளை விடுமுறை": "school",
                 "குடிநீர் தட்டுப்பாடு தீரும்: ரூ.14 கோடி ஒதுக்கீடு": "water",
                 "கார் விபத்தில் காயமடைந்தவர் உயிரிழப்பு": "accident", "ஊருக்குள் புகுந்த காட்டு யானை": "wildlife",
                 "யானைகள் நல்வாழ்வு முகாம்": ""}
        for head, want in cases.items():
            self.assertEqual(viral.topic({"tamil_headline": head}), want, head)

    def test_no_line_for_death_murder_or_sexual_offence(self):
        for head in ("குடும்ப தகராறில் கணவர் கொலை", "இளம்பெண் தற்கொலை", "சிறுமிக்கு பாலியல் தொல்லை: பள்ளி ஆசிரியர் கைது"):
            d = story(head)
            viral.apply(d)
            self.assertNotIn("அனுப்புங்கள்", d["reel_script"], head)
            self.assertNotIn("📢", d["caption"], head)

    def test_rotates_by_day(self):
        d = {"tamil_headline": "வேலைவாய்ப்பு முகாம்"}
        seen = [viral.send_line(d, datetime.date(2026, 12, 13) + datetime.timedelta(days=i)) for i in range(3)]
        self.assertEqual(len(set(seen)), 3)
        for a, b in zip(seen, seen[1:]):
            self.assertNotEqual(a, b)

    def test_voice_line_only_when_it_fits(self):
        long_body = " ".join(["போலீசார் சோதனை நடத்தினர்."] * 40)      # far over the 40-60 s word range
        d = story("நகரில் வீட்டில் 20 பவுன் நகை திருட்டு", long_body)
        viral.apply(d)
        self.assertNotIn("அனுப்புங்கள்", d["reel_script"])
        self.assertIn("📢", d["caption"])      # the caption still carries it

    def test_no_english_in_voice_lines(self):
        for v in viral.SEND.values():
            for s in v:
                self.assertFalse(re.search(r"[A-Za-z]", s), s)
                self.assertTrue(s.endswith("."), s)


class Caption(unittest.TestCase):
    def test_key_lines_first(self):
        d = story("நகரில் வீட்டில் 20 பவுன் நகை திருட்டு", cap_extra="📞 தொடர்புக்கு: காவல் நிலையம்\n💡 வீட்டைப் பூட்டிச் செல்லுங்கள்\n")
        d["caption"] = d["caption"].replace("📰 முழு விவரம்:", "📌 நகர மக்கள் கவனமாக இருக்க வேண்டும்\n\n📰 முழு விவரம்:")
        viral.apply(d)
        lines = [ln for ln in d["caption"].split("\n") if ln.strip()]
        self.assertTrue(lines[0].startswith("🚨"))
        self.assertTrue(lines[1].startswith("📌"))
        i = {k: next(n for n, ln in enumerate(lines) if ln.startswith(k)) for k in ("📍 இடம்", "📞", "💡", viral.SAVE, "📢", "📰", "#")}
        self.assertLess(i["📍 இடம்"], i["💡"])
        self.assertLess(i["💡"], i[viral.SAVE])
        self.assertLess(i[viral.SAVE], i["📢"])
        self.assertLess(i["📢"], i["📰"])
        self.assertLess(i["📰"], i["#"])
        self.assertIn(validate.FOLLOW, d["caption"])
        self.assertIn("Town news | News", d["caption"])
        self.assertEqual(len(re.findall(r"#\S+", d["caption"])), 5)

    def test_follow_up_only_when_ongoing(self):
        d = story("நகரில் வீட்டில் 20 பவுன் நகை திருட்டு", "திருடர்களை போலீசார் தேடி வருகின்றனர். நகை திருடப்பட்டது.")
        viral.apply(d)
        self.assertIn(viral.FOLLOW_UP, d["caption"])
        d2 = story("நகரில் வீட்டில் 20 பவுன் நகை திருட்டு", "திருடனை போலீசார் கைது செய்தனர். நகை மீட்கப்பட்டது.")
        viral.apply(d2)
        self.assertNotIn(viral.FOLLOW_UP, d2["caption"])

    def test_follow_up_line_is_not_a_no_news_note(self):
        import freshness
        self.assertEqual(freshness._meta(viral.FOLLOW_UP), [])

    def test_for_check_drops_the_lines(self):
        d = story("நகரில் வீட்டில் 20 பவுன் நகை திருட்டு", "திருடர்களை போலீசார் தேடி வருகின்றனர். நகை திருடப்பட்டது.", "📞 தொடர்புக்கு: காவல் நிலையம்\n")
        viral.apply(d)
        c = viral.for_check(d)
        self.assertNotIn("அனுப்புங்கள்", c["reel_script"] + c["caption"])
        self.assertNotIn(viral.SAVE, c["caption"])
        self.assertNotIn(viral.FOLLOW_UP, c["caption"])
        self.assertIn("📞", c["caption"])
        src = (ROOT / "poster" / "factgate.py").read_text(encoding="utf-8")
        self.assertIn("viral.for_check(d)", src)


class Hashtags(unittest.TestCase):
    def test_order_and_city_topic(self):
        import post
        reach = post.CONFIG.get("reach") or {}
        prof = (reach.get("hashtag_profiles") or {}).get(post.TAG.lower())
        if not prof:
            self.skipTest("no hashtag profile on this page")
        row = {"headline_ta": "பைக் மீது லாரி மோதி விபத்து", "location": ""}
        tags = post.hashtags_for(row, "🚨 பைக் மீது லாரி மோதி விபத்து", reach, prof)
        self.assertEqual(len(tags), 5)
        self.assertEqual(tags[0], prof["page"])
        self.assertEqual(tags[1], prof["area"])
        self.assertEqual(tags[2], prof["area"] + "Accident")
        self.assertIn(prof["tamil"], tags)
        self.assertFalse({t.lower() for t in tags} & {"#viral", "#trending", "#news"})
        cap = post.final_caption({"story_id": "RN-1", "headline_ta": "பைக் மீது லாரி மோதி விபத்து", "headline_en": "Bike accident",
                                  "caption": "🚨 பைக் மீது லாரி மோதி விபத்து\n\n#X", "source": ""})
        line = next(ln for ln in cap.split("\n") if ln.startswith("#"))
        self.assertTrue(line.split()[0].lower() == prof["page"].lower(), line)


class Learning(unittest.TestCase):
    def test_engine_uses_sends_per_reach(self):
        import learned
        rows = []
        for i in range(40):
            rows.append({"caption": ("விபத்து செய்தி" if i % 2 else "விழா செய்தி") + f" {i}", "t": f"2026-12-{1 + i % 9:02d}T10:00:00+0000",
                         "views": 1000, "reach": "800", "shares": str(40 if i % 2 else 0), "ig_reels_avg_watch_time": 8000})
        eng = learned.learn(rows)
        self.assertTrue(eng.get("ready"))
        self.assertGreater(eng["topic"]["accident"][0], 0)      # same views, more shares -> more love

    def test_insights_row_has_spr(self):
        src = (ROOT / "poster" / "insights.py").read_text(encoding="utf-8")
        self.assertIn('row["spr"]', src)


if __name__ == "__main__":
    unittest.main()
