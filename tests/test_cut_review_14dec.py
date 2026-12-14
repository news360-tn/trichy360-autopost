"""owner 14 Dec (review of the 12-14 Dec power-cut commits): a finished cut never posts, நாளை மறுநாள் is day + 2, date words never
delete real places, one article = one source key, duplicates per area + day against every filed cut of that day, the notice's own
reason, the 40-minute check in its own job, Samayam hours from the papers' notices"""
import datetime
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT / "research_free"), str(ROOT / "poster")):
    if p not in sys.path:
        sys.path.insert(0, p)

import freshness as F      # noqa: E402
import cutdate             # noqa: E402

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
NOW = datetime.datetime(2026, 12, 14, 15, 1, tzinfo=IST)
HEAD = "கரூர் மாவட்டத்தில் இன்று (டிசம்பர் 14) மின்தடை"


class CutOver(unittest.TestCase):
    def test_every_time_form(self):
        for t in ("காலை 10 – மாலை 3", "காலை 10 மணி முதல் மதியம் 3 மணி வரை", "10 am to 3 pm", "காலை 10 மணி முதல் பிற்பகல் 3 மணி வரை",
                  "(காலை 10 – மாலை 3)", "காலை 10.00 முதல் 3.00 வரை"):
            self.assertEqual(F.cut_window(t), ((10, 0), (15, 0)), t)
        self.assertEqual(F.cut_window("மாலை 5 வரை"), (None, (17, 0)))
        self.assertEqual(F.cut_window("இரவு 8 மணி வரை")[1], (20, 0))
        self.assertEqual(F.cut_window("டிசம்பர் 14 முதல் 16 வரை"), (None, None))      # days, not hours
        self.assertEqual(F.cut_window("15-12-2026"), (None, None))

    def test_today_cut_ending_15_is_over_at_1501(self):
        # the owner's format: no time in the headline - the English headline / the caption carries it
        self.assertIn("15:00", F.power_cut_over(HEAD, "Karur power cut on 14 Dec: 5 areas (காலை 10 – மாலை 3)", "2026-12-13T18:00:00+05:30", NOW))
        self.assertIn("15:00", F.power_cut_over(HEAD, "Power shutdown on 14 Dec (10 am to 3 pm)", "2026-12-13", NOW))
        self.assertIn("15:00", F.power_cut_over(HEAD, "", "2026-12-13", NOW, extra="⏰ நேரம்: காலை 10 மணி முதல் மதியம் 3 மணி வரை"))
        self.assertIn("15:00", F.power_cut_over("கரூரில் இன்று காலை 10 மணி முதல் மதியம் 3 மணி வரை மின்தடை", "", "2026-12-14", NOW))
        self.assertEqual("", F.power_cut_over(HEAD, "Power shutdown on 14 Dec (10 am to 3 pm)", "2026-12-13", NOW.replace(hour=12)))

    def test_cutshare_puts_the_time_in_the_english_headline(self):
        import cutshare
        tm = cutshare.times("காலை 10 மணி முதல் மதியம் 3 மணி வரை")
        self.assertEqual(cutshare.with_time_en("Power cut on 15 Dec", tm), "Power cut on 15 Dec (10 am to 3 pm)")
        self.assertEqual(cutshare.with_time_en("Power cut 9 am to 2 pm", tm), "Power cut 9 am to 2 pm")


class DayAfterTomorrow(unittest.TestCase):
    def test_cutdate(self):
        self.assertEqual(cutdate.text_cut_day("நாளை மறுநாள் மின்தடை பகுதிகள்", "2026-12-14T08:00:00+05:30")[0], datetime.date(2026, 12, 16))
        self.assertEqual(cutdate.text_cut_day("நாளை மின்தடை பகுதிகள்", "2026-12-14T08:00:00+05:30")[0], datetime.date(2026, 12, 15))

    def test_freshness(self):
        self.assertEqual(F.word_day("நாளை மறுநாள் மின்தடை", datetime.date(2026, 12, 14)), datetime.date(2026, 12, 16))
        self.assertEqual(F.stale_reason("நாளை மறுநாள் மின்தடை", "", "", "2026-12-13", datetime.date(2026, 12, 14)), "")
        self.assertIn("day after", F.stale_reason("நாளை மறுநாள் மின்தடை", "", "", "2026-12-11", datetime.date(2026, 12, 14)))
        self.assertIn("tomorrow", F.tomorrow_is_late(["கரூர் மாவட்டத்தில் (டிசம்பர் 15) நாளை மறுநாள் மின்தடை"], "2026-12-13", NOW))
        self.assertEqual(F.tomorrow_is_late(["கரூர் மாவட்டத்தில் (டிசம்பர் 16) நாளை மறுநாள் மின்தடை"], "2026-12-14", NOW), "")


class DateWords(unittest.TestCase):
    def test_places_are_not_date_words(self):
        for w in ("மேட்டுப்பாளையம்", "மேட்டூர்", "செவ்வாய்ப்பேட்டை", "புதன்சந்தை", "வெள்ளியணை"):
            self.assertFalse(F._date_word(w), w)
        for w in ("செவ்வாய்க்கிழமை", "புதன்", "வெள்ளிக்கிழமை", "ஞாயிற்றுக்கிழமை"):
            self.assertTrue(F._date_word(w), w)

    def test_two_cuts_in_these_towns_are_two_news(self):
        self.assertTrue(F.different_power_cut("மேட்டுப்பாளையத்தில் நாளை மின்தடை", "மேட்டூரில் நாளை மின்தடை"))
        self.assertFalse(F.different_power_cut("மேட்டுப்பாளையத்தில் நாளை மின்தடை", "மேட்டுப்பாளையம் பகுதியில் நாளை மின்தடை"))
        self.assertFalse(F.different_power_cut("செவ்வாய்ப்பேட்டையில் நாளை மின்தடை", "செவ்வாய்ப்பேட்டை பகுதியில் நாளை மின்தடை"))


class OneSourceKey(unittest.TestCase):
    def test_norm_and_src_key(self):
        import powercut
        import collect
        u = "https://tamil.abplive.com/news/power-cut-list-12345"
        self.assertEqual(powercut.norm(u + "#district-section"), powercut.norm(u))
        self.assertEqual(powercut.norm(u + "?utm_source=x"), powercut.norm(u))
        self.assertTrue(collect._same_src(u + "#district-section", u + "/?utm_medium=y"))
        self.assertFalse(collect._same_src(u, u.replace("12345", "12346")))
        a = {"url": u + "#district-section", "title": "a", "published": "", "cut_day": "2026-12-15", "areas": []}
        b = {"url": u, "title": "b", "published": "", "cut_day": "2026-12-15", "areas": []}
        self.assertTrue(powercut.same_cut(a, b))


class UnionOfTheDay(unittest.TestCase):
    def test_areas_over_two_filed_cuts(self):
        import allnews
        names = [w for w in allnews.CANON_PLACES if len(w) >= 5][:6]
        a, b = names[:3], names[3:6]
        s = lambda xs: "இந்த பகுதிகளில் மின்தடை ஏற்படும் என்று மின்வாரியம் அறிவித்துள்ளது: " + ", ".join(xs) + "."
        filed = [("RN-1", "நாளை (டிசம்பர் 15) மின்தடை", s(a), "2026-12-14"), ("RN-2", "நாளை (டிசம்பர் 15) மின்தடை", s(b), "2026-12-14")]
        both = a[1:] + b[:2]
        self.assertIn("RN-1", F.cut_areas_covered(filed, "நாளை (டிசம்பர் 15) மின்தடை", s(both), "2026-12-14"))
        self.assertEqual("", F.cut_areas_covered(filed[:1], "நாளை (டிசம்பர் 15) மின்தடை", s(both), "2026-12-14"))
        self.assertEqual("", F.cut_areas_covered(filed, "நாளை (டிசம்பர் 16) மின்தடை", s(both), "2026-12-14"))      # another day

    def test_substation_union(self):
        import cutsplit
        day = datetime.date(2026, 12, 15)
        rows = [({day}, cutsplit._squash("ஆலம்பட்டி கீழூர்"), ""), ({day}, cutsplit._squash("மேலூர் புதூர்"), "")]
        self.assertTrue(cutsplit.sub_covered(day, {"name": "", "areas": ["கீழூர்", "மேலூர்"]}, rows))
        self.assertFalse(cutsplit.sub_covered(day, {"name": "", "areas": ["கீழூர்", "வடவூர்"]}, rows))


class Reason(unittest.TestCase):
    def test_notice_reason_kept(self):
        import cutsplit
        t = ("நாளைய மின்தடை (15ம் தேதி): காலை 9:00 முதல் மாலை 4:00 மணி வரை. மின் பாதை மாற்றும் பணி காரணமாக மின் விநியோகம் இருக்காது.\n"
             "1) ஆலம்பட்டி துணை மின்நிலையம்: கீழூர், மேலூர், புதூர். தகவல்: செயற்பொறியாளர்.")
        b = cutsplit.parse_notice(t, datetime.date(2026, 12, 14))
        self.assertEqual(b[0]["reason"], "மின் பாதை மாற்றும் பணி காரணமாக இந்த மின்தடை.")
        v = cutsplit._voice("கரூர் மாவட்டத்தில்", "நாளை", "", "", b[0]["subs"], "", 3, b[0]["reason"])
        self.assertEqual(v[1], "மின் பாதை மாற்றும் பணி காரணமாக இந்த மின்தடை.")
        self.assertEqual(cutsplit._voice("கரூர் மாவட்டத்தில்", "நாளை", "", "", b[0]["subs"], "", 3)[1], "பராமரிப்பு பணி காரணமாக இந்த மின்தடை.")
        self.assertNotIn("forced()", (ROOT / "research_free" / "cutsplit.py").read_text(encoding="utf-8").split("def fresh_subs")[1].split("def all_filed")[0])


class VerifyJob(unittest.TestCase):
    def test_verify_has_its_own_job_and_group(self):
        import yaml
        wf = yaml.safe_load((ROOT / ".github" / "workflows" / "powercut.yml").read_text(encoding="utf-8"))
        self.assertNotIn("concurrency", wf)
        jobs = wf["jobs"]
        g1, g2 = jobs["powercut"]["concurrency"]["group"], jobs["verify"]["concurrency"]["group"]
        self.assertNotEqual(g1, g2)
        self.assertEqual(jobs["verify"]["needs"], "powercut")
        run = " ".join(str(s.get("run", "")) for s in jobs["verify"]["steps"])
        self.assertIn("powercut.py verify", run)
        self.assertIn("40 minutes", run)
        self.assertNotIn("powercut.py verify", " ".join(str(s.get("run", "")) for s in jobs["powercut"]["steps"]))


class SamayamHours(unittest.TestCase):
    def test_hours_from_a_paper_notice_of_the_day(self):
        import allnews
        names = [w for w in allnews.CANON_PLACES if len(w) >= 5][:3]
        st = {"done": {"C1": {"url": "https://www.dinamani.com/x", "cut_day": "2026-12-15", "areas": names,
                              "hours": "காலை 9 மணி முதல் மாலை 4 மணி வரை"},
                       "C2": {"url": "https://tamil.samayam.com/y#district-section", "cut_day": "2026-12-15", "areas": names,
                              "hours": "காலை 10 மணி முதல் மாலை 5 மணி வரை"}}}
        with mock.patch.object(allnews.Path, "read_text", return_value=json.dumps(st)):
            got = allnews._paper_hours("2026-12-15", names[:2] + ["வேறு ஊர்"])
            self.assertEqual(got, {"காலை 9 மணி முதல் மாலை 4 மணி வரை": names[:2]})
            self.assertEqual(allnews._paper_hours("2026-12-16", names), {})

    def test_powercut_keeps_the_hours(self):
        import powercut
        self.assertEqual(powercut._hours_of("அறிவிப்பு: காலை 9 மணி முதல் மாலை 4 மணி வரை மின்தடை"), "காலை 9 மணி முதல் மாலை 4 மணி வரை")
        self.assertEqual(powercut._hours_of("நாளை மின்தடை"), "")


if __name__ == "__main__":
    unittest.main()
