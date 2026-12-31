"""owner 14 Dec (review of the 12-14 Dec changes): the daily cap where no workflow sets it, an unreadable Instagram feed, day words of a
power cut posted days later, the age remover, counts read as phone numbers, a Facebook news whose views cannot be read, bridge
failures, short power-cut voices, whole-word number check, நாளை in the fact-check, Top 5 leftovers, event place vs hometown (Trichy RN-478)."""
import datetime as d
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for sub in ("poster", "research_free", "reel"):
    if str(ROOT / sub) not in sys.path:
        sys.path.insert(0, str(ROOT / sub))
import post      # noqa: E402
import facebook      # noqa: E402
import names      # noqa: E402
import tamilnum      # noqa: E402
import validate      # noqa: E402
import watchdog      # noqa: E402

PAGE = list(post.LABEL)[0]
OTHER = [p for p in post.LABEL if p != PAGE]


class DailyCapDefault(unittest.TestCase):
    def test_default_is_21_like_post_yml(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertRegex(src, r'\nSOFT_CAP = int\(os\.environ\.get\("DAILY_CAP", "24"\) or 24\)')
        self.assertRegex(src, r'\nDAY_MAX = int\(os\.environ\.get\("DAILY_MAX", "25"\) or 25\)')
        wf = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")
        self.assertIn('DAILY_CAP: "15"', wf)
        self.assertIn('DAILY_MAX: "15"', wf)
        lc = (ROOT / ".github" / "workflows" / "lowcar.yml").read_text(encoding="utf-8")
        m = re.search(r'DAILY_CAP: "(\d+)"', lc)
        self.assertTrue(m is None or m.group(1) == "21")      # lowcar uses post.py's numbers


class FeedUnreadable(unittest.TestCase):
    ROW = {"story_id": "RN-9", "row": 9, "headline_ta": "பள்ளி ஆண்டு விழா", "category": "கல்வி", "reel_link": ""}

    def run_check(self, failed, minutes, row=None):
        row = dict(row or self.ROW)
        alerts = []
        with mock.patch.object(post, "bridge_get", lambda what, **k: {"rows": [row] if what == "queue" else []}), \
                mock.patch.object(post, "ig_duplicate", lambda r, p, recent=None: ""), \
                mock.patch.object(post, "local_duplicate", lambda r, p: ""), \
                mock.patch.object(post, "feed_failed_minutes", lambda p: minutes), \
                mock.patch.object(post, "skip_reason", lambda r: ""), \
                mock.patch.object(post, "gap_not_over", lambda *a, **k: False), \
                mock.patch.object(post, "alert", lambda t, m: alerts.append(t)), \
                mock.patch.object(post.time, "sleep", lambda s: None), \
                mock.patch.object(post, "IG_FEED_FAILED", set(failed)):
            return post.still_needed("RN-9", PAGE, "reel"), alerts

    def test_target_page_holds_then_posts_with_alert(self):
        self.assertEqual(self.run_check({PAGE}, 5), (False, []))
        ok, alerts = self.run_check({PAGE}, 31)
        self.assertTrue(ok)
        self.assertEqual(alerts, ["Instagram feed not readable"])

    def test_power_cut_never_held(self):
        cut = dict(self.ROW, headline_ta="நாளை மின்தடை", category="மின் தடை")
        self.assertEqual(self.run_check({PAGE}, 1, cut), (True, []))

    def test_other_page_does_not_hold(self):
        if OTHER:
            self.assertEqual(self.run_check({OTHER[0]}, 1), (True, []))

    def test_local_records_find_the_duplicate(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / f"20261214-050000-{PAGE}-RN-1.json").write_text(json.dumps(
            {"story": "RN-1", "headline": "பள்ளி ஆண்டு விழா", "at": d.datetime.now(d.timezone.utc).isoformat()}, ensure_ascii=False), encoding="utf-8")
        with mock.patch.object(post, "POSTED_DIR", tmp), mock.patch.object(post, "CACHE", tmp), mock.patch.object(post, "ig_recent", lambda p: []):
            self.assertTrue(post.local_duplicate(self.ROW, PAGE))
            self.assertEqual(post.local_duplicate(dict(self.ROW, story_id="RN-1"), PAGE), "")

    def test_failure_streak_is_remembered(self):
        tmp = Path(tempfile.mkdtemp())
        with mock.patch.object(post, "FEED_FAIL_DIR", tmp):
            post.feed_fail_note("pg", True)
            st = json.loads((tmp / "_ig_feed_failed_pg.json").read_text(encoding="utf-8"))
            old = (d.datetime.now(d.timezone.utc) - d.timedelta(minutes=40)).isoformat(timespec="seconds")
            st.update(since=old, last=old)
            (tmp / "_ig_feed_failed_pg.json").write_text(json.dumps(st), encoding="utf-8")
            self.assertGreaterEqual(post.feed_failed_minutes("pg"), 39)
            post.feed_fail_note("pg", False)
            self.assertEqual(post.feed_failed_minutes("pg"), 0.0)


class DayWordsOnce(unittest.TestCase):
    TXT = "நாளை மறுநாள் (டிசம்பர் 13) மின்தடை. நாளை மறுநாள் காலை 9 மணி முதல் மின்தடை."

    def fix(self, posted, cut=True):
        return post.fix_relative_days(self.TXT, d.date(2026, 12, 11), d.date(2026, 12, posted), cut=cut)

    def test_cut_on_13_dec_posted_11_12_13(self):
        self.assertEqual(self.fix(11), self.TXT)
        self.assertEqual(self.fix(12), "நாளை (டிசம்பர் 13) மின்தடை. நாளை காலை 9 மணி முதல் மின்தடை.")
        self.assertEqual(self.fix(13), "இன்று (டிசம்பர் 13) மின்தடை. இன்று காலை 9 மணி முதல் மின்தடை.")

    def test_opening_and_ordinary_news(self):
        self.assertEqual(post.fix_relative_days("மாவட்டத்தில் நாளை மறுநாள் மின்தடை", d.date(2026, 12, 11), d.date(2026, 12, 12), cut=True),
                         "மாவட்டத்தில் நாளை மின்தடை")
        self.assertEqual(self.fix(12, cut=False), "டிசம்பர் 13ஆம் தேதி மின்தடை. டிசம்பர் 13ஆம் தேதி காலை 9 மணி முதல் மின்தடை.")      # owner 31 Dec: the date once
        self.assertEqual(post.fix_relative_days("நேற்று முன்தினம் இரவு; இன்று காலை", d.date(2026, 12, 11), d.date(2026, 12, 12)),
                         "டிசம்பர் 9ஆம் தேதி இரவு; டிசம்பர் 11ஆம் தேதி காலை")


class AgeEstimate(unittest.TestCase):
    def test_whole_phrase_goes(self):
        self.assertEqual(names.ages("சுமார் 45 வயது மதிக்கத்தக்க ஆண் சடலம் மீட்கப்பட்டது."), "ஆண் சடலம் மீட்கப்பட்டது.")
        self.assertEqual(names.ages("அடையாளம் தெரியாத சுமார் 45 வயது மதிக்கத்தக்க ஆண்"), "அடையாளம் தெரியாத ஆண்")
        self.assertEqual(names.ages("சுமார் 35 வயதுடைய வாலிபர் ஒருவர்"), "வாலிபர் ஒருவர்")
        self.assertEqual(names.ages("சுமார் 65 வயது மதிக்கத்தக்க முதியவர்"), "சுமார் 65 வயது மதிக்கத்தக்க முதியவர்")      # 60+ kept
        self.assertEqual(names.ages("சுமார் 100 பேர் கலந்து கொண்டனர்"), "சுமார் 100 பேர் கலந்து கொண்டனர்")


class CountsAreNotPhones(unittest.TestCase):
    def test_amounts(self):
        for t in ("25000-50000 பேர் திரண்டனர்", "அணைக்கு 120000 கனஅடி தண்ணீர்", "வினாடிக்கு 150000 கன அடி"):
            self.assertEqual(validate.phone_numbers(t), [], t)
            self.assertNotIn("பூஜ்ஜியம்", tamilnum.speak_numbers(t), t)
        self.assertIn("லட்சத்து இருபதாயிரம்", tamilnum.speak_numbers("120000 கனஅடி"))

    def test_real_phones(self):
        for t in ("99521 83761 என்ற எண்ணில்", "9952183761", "0421-2241234"):
            self.assertTrue(validate.phone_numbers(t), t)
            self.assertIn("ஒன்று", tamilnum.speak_numbers(t), t)


class FacebookViewsUnread(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.p = mock.patch.object(facebook, "STATE", self.d)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def test_unread_views_count_as_tries(self):
        rec = {"story": "RN-1", "kind": "reel", "status": "waiting", "views_pending": True, "ig_media": "M1",
               "waiting_since": d.datetime.now(d.timezone.utc).isoformat()}

        def boom(*a, **k):
            raise RuntimeError("media gone")
        with mock.patch.object(post, "bridge_get", lambda *a, **k: {"token": "T"}), mock.patch.object(post, "ig", boom):
            for n in range(1, post.VIEWS_TRIES + 1):
                self.assertFalse(post.fb_judge_views(facebook, "x", rec))
                self.assertEqual(rec["views_tries"], n)
        self.assertEqual(rec["status"], "skipped")

    def test_next_waiting_passes_over_excluded(self):
        now = d.datetime.now(d.timezone.utc)
        for sid, h in (("RN-1", 3), ("RN-2", 1)):
            facebook._save("x", sid, "reel", {"status": "waiting", "ig_media": "M" + sid, "waiting_since": (now - d.timedelta(hours=h)).isoformat()})
        self.assertEqual(facebook.next_waiting("x")["story"], "RN-1")
        self.assertEqual(facebook.next_waiting("x", exclude={"RN-1"})["story"], "RN-2")


class BridgeFailures(unittest.TestCase):
    def test_bridge_must_raises_on_soft_failure(self):
        with mock.patch.object(post, "bridge_post", lambda a, p: {"ok": False, "error": "unknown action"}):
            with self.assertRaises(RuntimeError) as e:
                post.bridge_must("expire", {})
            self.assertIn("unknown action", str(e.exception))
        with mock.patch.object(post, "bridge_post", lambda a, p: {"ok": True}):
            self.assertEqual(post.bridge_must("expire", {}), {"ok": True})

    def test_hold_needs_three_reports(self):
        calls, alerts, answers = [], [], iter([{"ok": False, "error": "x"}, {"ok": True}, {"ok": True}, {"ok": True}])
        with mock.patch.object(post, "bridge_post", lambda a, p: calls.append(a) or next(answers)), \
                mock.patch.object(post, "_tries_load", lambda: {"RN-1:reel": {"n": 99}}), mock.patch.object(post, "_tries_save", lambda s: None), \
                mock.patch.object(post, "alert", lambda t, m: alerts.append(t)), mock.patch.object(post.time, "sleep", lambda s: None):
            post.report_failure({"story_id": "RN-1", "row": 3}, "reel", "boom")
        self.assertEqual((len(calls), alerts), (4, []))


class ShortPowerCutVoice(unittest.TestCase):
    V = "DRAFT (m) - NOT CLEAN, held from posting - problems: reel_script has 30 words; need 60-110 (the key facts once each, in about 40-60 seconds"

    def test_power_cut_not_held_for_length(self):
        news = {"story_id": "RN-1", "headline_ta": "பள்ளி விழா", "verification": self.V, "location": "ஊர், மாவட்டம் x"}
        cut = dict(news, headline_ta="நாளை மின்தடை", category="மின் தடை")
        self.assertIn("too short", post.news_hold(news))
        self.assertNotIn("too short", post.news_hold(cut))


class WholeWordNumbers(unittest.TestCase):
    def test_iru_oru_whole_words(self):
        self.assertFalse(validate.says_number("அவர் வீட்டில் இருந்தார்", "2"))
        self.assertFalse(validate.says_number("ஒருங்கிணைந்த பள்ளி", "1"))
        self.assertTrue(validate.says_number("இரு சக்கர வாகனம்", "2"))
        self.assertTrue(validate.says_number("ஐந்து பேர்", "5"))
        self.assertFalse(validate.says_number("இருபத்து", "10"))

    def test_empty_counter_kept(self):
        from collections import Counter
        self.assertEqual(validate.fame_order(["அ", "ஆ"], rank={}, counts=Counter({"ஆ": 2})), ["ஆ", "அ"])


class TomorrowInTheArticle(unittest.TestCase):
    P = "fact-check: The article does not give the date 'டிசம்பர் 15' or the weekday 'செவ்வாய்க்கிழமை'"
    ROW = {"source": "https://x/1", "published": "14 Dec 2026, 10:00 IST"}

    def test_date_from_naalai(self):
        with mock.patch.object(post, "_article_text", return_value="நாளை காலை முதல் மின்தடை ஏற்படும்."):
            self.assertTrue(post._relative_date_ok(self.ROW, self.P))
            self.assertFalse(post._relative_date_ok(self.ROW, self.P.replace("15", "17")))
        with mock.patch.object(post, "_article_text", return_value="காலை முதல் மின்தடை ஏற்படும்."):
            self.assertFalse(post._relative_date_ok(self.ROW, self.P))


class NoTop5(unittest.TestCase):
    def test_leftovers_gone(self):
        for f in ("poster/watchdog.py", "poster/facebook.py"):
            self.assertNotRegex((ROOT / f).read_text(encoding="utf-8"), r"top5=|top 5 stay|carousel / top 5", f)
        self.assertNotIn("30 news a day", (ROOT / "PROJECT_CONTEXT.md").read_text(encoding="utf-8").split("<!-- recent-changes:start")[0])      # the automatic list of commit titles is not a rule


class EventPlaceNotHometown(unittest.TestCase):
    # Trichy RN-478 (Dinamalar 4402768): the family lived in சமயபுரம், the accident was at பழைய பால்பண்ணை
    ART = ("திருச்சி மாவட்டம் சமயபுரம், அண்ணாநகரைச் சேர்ந்த மணிகண்டன், சமயபுரம் கோவில் அருகே பொம்மைக் கடை வைத்துள்ளார். அவரது மனைவி "
           "விஜயலட்சுமி, மகள் ஷாலினி, 10, மகன் சபரிநாதன், 7. நேற்று மதியம், அரியமங்கலத்தில் உள்ள தாய் வீட்டுக்கு வந்திருந்த விஜயலட்சுமி, "
           "பிள்ளைகளுடன் ஸ்கூட்டியில் சமயபுரம் புறப்பட்டார். பழைய பால்பண்ணை அருகே, காந்தி மார்க்கெட் நோக்கிச் சென்ற லாரியை முந்த முயன்றபோது, "
           "ஸ்கூட்டி மீது லாரி மோதியது. விஜயலட்சுமி, ஷாலினி, சபரிநாதன் மூவரும் சம்பவ இடத்திலேயே உயிரிழந்தனர். திருச்சி மாநகர வடக்கு போக்குவரத்து "
           "போலீசார், சேலத்தைச் சேர்ந்த லாரி ஓட்டுநர் பன்னீர்செல்வத்தை கைது செய்தனர்.")
    RANK = {"திருச்சி": 3, "சமயபுரம்": 2, "அரியமங்கலம்": 0}

    def probs(self, head, loc, cap="", art=None):
        return validate.event_place_problems({"tamil_headline": head, "slides_spec": {"loc": loc, "hl1": head[:40]}, "caption": cap},
                                             art or self.ART, self.RANK)

    def test_rn478_sent_back(self):
        p = self.probs("சமயபுரத்தில் லாரி மோதி தாய், மகன், மகள் பலி", "சமயபுரம்",
                       "📍 இடம்: பழைய பால்பண்ணை அருகே, சமயபுரம், திருச்சி மாவட்டம்")
        self.assertTrue(p)
        self.assertIn("event place wrong", p[0])
        self.assertIn("பால்பண்ணை", p[0])
        self.assertEqual(len(p), 4)      # headline, hl1, loc, 📍 இடம்
        row = {"story_id": "RN-478", "headline_ta": "சமயபுரத்தில் லாரி மோதி தாய், மகன், மகள் பலி", "location": "சமயபுரம், திருச்சி",
               "verification": "DRAFT (m) - NOT CLEAN, held from posting - problems: " + p[0]}
        self.assertIn("held: fact-check problems", post.news_hold(row))      # still there after the rewrites: held

    def test_right_place_passes(self):
        self.assertEqual(self.probs("திருச்சி பழைய பால்பண்ணை அருகே லாரி மோதி மூவர் பலி", "பழைய பால்பண்ணை, திருச்சி",
                                    "📍 இடம்: பழைய பால்பண்ணை அருகே, திருச்சி\nசமயபுரத்தைச் சேர்ந்த மூவர்"), [])

    def test_variants(self):
        going = "சமயபுரம் கோவிலுக்கு குடும்பத்தினர் காரில் சமயபுரம் நோக்கி சென்றனர். டோல்கேட் அருகே கார் கவிழ்ந்ததில் இருவர் பலியாயினர்."
        self.assertTrue(self.probs("சமயபுரம் சென்ற கார் கவிழ்ந்து இருவர் பலி", "சமயபுரம்", art=going))
        lived = "மணப்பாறையைச் சேர்ந்த ராஜா. அவர் வையம்பட்டி அருகே பைக் விபத்தில் உயிரிழந்தார்."
        self.assertTrue(self.probs("மணப்பாறையில் பைக் விபத்தில் வாலிபர் பலி", "மணப்பாறை", art=lived))
        same = "சமயபுரம் அருகே லாரி மோதி, பைக்கில் சென்ற சமயபுரத்தைச் சேர்ந்த இருவர் உயிரிழந்தனர்."
        self.assertEqual(self.probs("சமயபுரம் அருகே லாரி மோதி இருவர் பலி", "சமயபுரம்", art=same), [])

    def test_writer_rule(self):
        self.assertIn("EVENT PLACE, NOT HOMETOWN", (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
