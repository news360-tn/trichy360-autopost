"""owner 14 Dec: posting fixes found on Coimbatore 360 (the same on every page).

1. RN-1203 (ordinary footpath news the writer marked 'High') went out 12 minutes after RN-1200 while the older RN-1201 / RN-1202 waited
   for the 26-minute gap: only a power cut, an urgent topic or a news started by hand skips the gap; the gap is checked again right
   before publishing; the oldest ready news goes first.
2. 'published but not recorded' / ERROR lines were invisible (green run): red annotation + an alert file the workflow reads at the end.
3. image cost cap: every generate() call counts; a picture whose upload / setImages failed is used again, never made twice.
5. Cloudinary at 100 % of its credits is skipped for the day (next host at once, logged once); R2 full today is not listed again.
6. a stale news filed more than 24 h ago is expired once and then passed by without a word."""
import json
import os
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import post      # noqa: E402
import githost      # noqa: E402
import r2host      # noqa: E402
import imagegen      # noqa: E402
import realphoto      # noqa: E402

PAGE = getattr(post, "PAGES", (post.PAGE,))[0]      # news360 has two pages and no PAGES
ORDINARY = {"story_id": "RN-1203", "headline_ta": "நடைபாதை ஆக்கிரமிப்பு அகற்றம் தொடர்கிறதா", "importance": "High", "notes": "", "category": "சமூகம்"}
CUT = {"story_id": "RN-9", "headline_ta": "நாளை மின்தடை பகுதிகள்", "importance": "Low", "notes": "", "category": "மின் தடை"}
HAND = {"story_id": "RN-8", "headline_ta": "பள்ளி ஆண்டு விழா", "importance": "Low", "notes": "manual link (started by hand) - x", "category": ""}


def researched(hours_ago):
    return (datetime.now(post.IST) - timedelta(hours=hours_ago)).strftime("%d %b %Y, %H:%M")


class GapBypass(unittest.TestCase):
    def test_only_power_cut_urgent_topic_or_by_hand_skip_the_gap(self):
        with mock.patch.object(post, "is_must_topic", lambda r: False):
            self.assertFalse(post.gap_exempt(ORDINARY))      # the writer's 'High' label alone waits for the gap
            self.assertTrue(post.gap_exempt(CUT))
            self.assertTrue(post.gap_exempt(HAND))

    def test_check_loop_uses_gap_exempt(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn("if busy and not gap_exempt(r):", src)
        self.assertNotIn("if busy and not (is_urgent(r) or is_manual(r)):", src)

    def gap_check(self, row, since_feed, since_rec=1e9, ready_n=3):
        cfg = {"posting": {"spacing_min": 15}, "prime_time": {"windows": [["00:00", "23:59"]], "pace": {"enabled": True, "gap_min": 26,
               "best_gap_min": 26, "min_gap_min": 15, "best": []}}}
        with mock.patch.object(post, "DRY", False), mock.patch.object(post, "MANUAL", False), mock.patch.object(post, "CONFIG", cfg), \
                mock.patch.object(post, "READY_N", [ready_n]), mock.patch.object(post, "is_must_topic", lambda r: False), \
                mock.patch.object(post, "minutes_since_last_post", lambda p: since_feed), \
                mock.patch.object(post, "minutes_since_posted_record", lambda p: since_rec), mock.patch.object(post, "log"):
            return post.gap_not_over(row, PAGE)

    def test_gap_checked_again_right_before_publishing(self):
        self.assertTrue(self.gap_check(ORDINARY, 12.3))      # RN-1203: 12.3 min after RN-1200 - not published now
        self.assertTrue(self.gap_check(ORDINARY, 1e9, since_rec=5))      # the feed not readable: the posted record counts too
        self.assertFalse(self.gap_check(ORDINARY, 40))
        self.assertFalse(self.gap_check(CUT, 2))      # a power cut keeps its bypass
        self.assertFalse(self.gap_check(HAND, 2))

    def test_still_needed_holds_a_news_whose_gap_is_not_over(self):
        row = dict(ORDINARY, row=5, review="Auto", post_status="Queued", reel_link="")
        mock.patch.object(post, "IG_FEED_FAILED", set()).start()
        self.addCleanup(mock.patch.stopall)
        with mock.patch.object(post, "bridge_get", lambda *a, **k: {"rows": [row]}), mock.patch.object(post, "DRY", True), \
                mock.patch.object(post, "ig_duplicate", lambda r, p: ""), mock.patch.object(post, "skip_reason", lambda r: ""), \
                mock.patch.object(post, "gap_not_over", lambda r, p, fresh=False: True):
            self.assertFalse(post.still_needed("RN-1203", PAGE, "reel"))
        with mock.patch.object(post, "bridge_get", lambda *a, **k: {"rows": [row]}), mock.patch.object(post, "DRY", True), \
                mock.patch.object(post, "ig_duplicate", lambda r, p: ""), mock.patch.object(post, "skip_reason", lambda r: ""), \
                mock.patch.object(post, "gap_not_over", lambda r, p, fresh=False: False):
            self.assertTrue(post.still_needed("RN-1203", PAGE, "reel"))

    def test_oldest_ready_news_goes_first(self):
        rows = [dict(ORDINARY, story_id="RN-1203", researched=researched(0.4)), dict(ORDINARY, story_id="RN-1201", importance="Medium",
                researched=researched(1.1)), dict(ORDINARY, story_id="RN-1202", importance="Medium", researched=researched(0.5))]
        with mock.patch.object(post, "ready", lambda r: True), mock.patch.object(post, "carousel_hold", lambda r: False), \
                mock.patch.object(post, "is_power_cut", lambda r: False), mock.patch.object(post, "is_must_topic", lambda r: False):
            self.assertEqual([r["story_id"] for r in post.pick_all(rows)], ["RN-1201", "RN-1202", "RN-1203"])


class Alerts(unittest.TestCase):
    def test_alert_is_a_red_annotation_and_a_file(self):
        out = []
        with mock.patch("builtins.print", lambda *a, **k: out.append(" ".join(map(str, a)))):
            post.alert("Reel RN-1 published but not fully recorded", "bridge\n500")
        self.assertTrue(out[0].startswith("::error title=Reel RN-1 published but not fully recorded::bridge 500"))
        self.assertIn("published but not fully recorded: bridge 500", post.ALERT_FILE.read_text(encoding="utf-8"))

    def test_every_error_path_alerts_and_nothing_is_retried_after_publishing(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        for k in ('alert(f"Reel {sid} published but not fully recorded", e)', 'alert(f"ERROR reel {sid}", e)',
                  'alert(f"ERROR carousel {sid}", e)', 'alert(f"ERROR ready reel {sid}", e)', 'alert(f"Carousel {sid} published but not fully recorded", e)'):
            self.assertIn(k, src)
        i = src.index("if c_published:")
        self.assertLess(i, src.index('report_failure(row, "carousel", e)', i))      # a published carousel is never "tried again"


class ImageCap(unittest.TestCase):
    def run_auto(self, pend, cap, gen, upload, set_images=None):
        calls = {"gen": 0, "set": []}

        def generate(*a, **k):
            calls["gen"] += 1
            return gen(calls["gen"])

        def bridge_post(action, body):
            if action == "setImages":
                if set_images:
                    set_images(body)
                calls["set"].append(body)
        with mock.patch.object(post, "bridge_get", lambda *a, **k: {"rows": pend}), mock.patch.object(post, "bridge_post", bridge_post), \
                mock.patch.object(post, "upload", upload), mock.patch.object(post, "log"), mock.patch.object(post, "OUT", post.ALERT_FILE.parent / "out"), \
                mock.patch.object(post, "owner_powercut_pictures", lambda r: False), mock.patch.object(post, "wide_news", lambda r, f: False), \
                mock.patch.object(post, "age_hours", lambda r: 0.1), mock.patch.object(post.time, "sleep", lambda s: None), \
                mock.patch.object(realphoto, "for_story", return_value=([], "")), mock.patch.object(imagegen, "generate", generate), \
                mock.patch.object(imagegen, "matches", return_value=False), mock.patch.dict(os.environ, {"IMG_MAX_PER_RUN": str(cap)}):
            post.auto_images()
        return calls

    def test_every_generate_call_counts(self):
        pend = [{"story_id": f"RN-{i}", "row": i, "prompts": "scene", "source": "x"} for i in range(1, 5)]
        calls = self.run_auto(pend, 4, lambda n: b"jpg", lambda f, k: "https://h/p.jpg")
        self.assertEqual(calls["gen"], 4)      # was: 3 tries per picture, the cap counted pictures (4 pictures = up to 12 calls)
        self.assertEqual(len(calls["set"]), 2)      # 3 calls for the first picture (no match), 1 left: the second takes it

    def test_a_failed_upload_or_setimages_reuses_the_picture(self):
        pend = [{"story_id": "RN-77", "row": 7, "prompts": "scene", "source": "x"}]

        def down(f, k):
            raise RuntimeError("all hosts down")
        first = self.run_auto(pend, 40, lambda n: b"jpg", down)
        self.assertEqual(first["gen"], 3)
        second = self.run_auto(pend, 40, lambda n: b"jpg", lambda f, k: "https://h/p.jpg",
                               set_images=lambda b: (_ for _ in ()).throw(RuntimeError("bridge 500")))
        self.assertEqual(second["gen"], 0)      # the kept file is uploaded - no new picture
        third = self.run_auto(pend, 40, lambda n: b"jpg", down)
        self.assertEqual(third["gen"], 0)      # the uploaded link is sent again - nothing made, nothing uploaded
        self.assertEqual(third["set"][0]["images"], ["https://h/p.jpg" + post.AI_MARK])
        self.assertFalse((post.AUTOIMG_DIR / "RN-77.json").exists())      # saved: forgotten


class MediaHosts(unittest.TestCase):
    def test_cloudinary_over_100_percent_is_skipped_for_the_day(self):
        said, asked = [], []
        env = {"CLOUDINARY_CLOUD": "c", "CLOUDINARY_API_KEY": "k", "CLOUDINARY_API_SECRET": "s", "GH_MEDIA_TOKEN": "t", "GITHUB_REPOSITORY": "o/r"}
        import cloudclean
        with mock.patch.dict(os.environ, env), mock.patch.object(r2host, "enabled", return_value=False), \
                mock.patch.object(cloudclean, "used_percent", return_value=134.0) as used, \
                mock.patch.object(githost, "host", lambda data, name, kind: "https://raw.githubusercontent.com/o/r/x.jpg"):
            for _ in range(3):
                self.assertTrue(githost.fallback(lambda: asked.append(1), b"img", "image", "a.jpg", log=said.append).startswith("https://raw."))
            self.assertEqual(asked, [])      # Cloudinary never asked
            self.assertEqual(used.call_count, 1)      # usage read once per job
        self.assertEqual(len([s for s in said if "Cloudinary skipped today: 134%" in s]), 1)      # logged once
        self.assertEqual(json.loads(githost.CLD_STATE.read_text())["day"], githost._day())      # kept for the later jobs of the day

    def test_refused_upload_marks_the_day_and_reel_upload_skips(self):
        class Refused(Exception):
            response = type("R", (), {"status_code": 401})()
        githost.cloudinary_refused(Refused("401 Client Error"))
        self.assertTrue(githost.cloudinary_skip(log=lambda *a: None))
        with mock.patch.object(r2host, "enabled", return_value=False), mock.patch.object(post, "upload_cloudinary") as c:
            with self.assertRaises(RuntimeError):
                post.upload("x.mp4", "video")
            c.assert_not_called()

    def test_r2_full_today_is_not_listed_again(self):
        env = {"R2_ACCOUNT_ID": "a" * 32, "R2_ACCESS_KEY_ID": "k", "R2_SECRET_ACCESS_KEY": "s", "R2_BUCKET": "b", "R2_PUBLIC_URL": "https://p"}
        with mock.patch.dict(os.environ, env), mock.patch.object(r2host, "used_today", return_value=(299 * 1048576, 30)) as used:
            for _ in range(3):
                with self.assertRaises(RuntimeError):
                    r2host.put(b"x" * 2 * 1048576, "a.mp4", "video", page="pg")
            self.assertEqual(used.call_count, 1)
            self.assertIn("daily safety limit", r2host.full_today("pg"))

    def test_second_direct_refusal_goes_to_the_github_link(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        i = src.index("d = igdirect.ready(PAGE, uid, fresh=True)")
        part = src[i:i + 1500]
        self.assertIn("except Exception as e2:", part)
        self.assertLess(part.index("except Exception as e2:"), part.index("vurl = githost.host_file(path, \"video\")"))


class StaleExpiry(unittest.TestCase):
    def test_stale_old_news_is_expired_once_then_quiet(self):
        import expired
        row = {"story_id": "RN-46", "row": 46, "review": "Auto", "images": "x", "slides_spec": "{}", "researched": researched(1090),
               "headline_ta": "செய்தி"}
        sent, said = [], []
        with mock.patch.object(expired, "DIR", post.ALERT_FILE.parent / "expired"), mock.patch.object(post, "_SKIPPED", set()), \
                mock.patch.object(post, "_EXPIRE_OFF", []), mock.patch.object(post, "stale_24h", lambda r: False), \
                mock.patch.object(post, "page_done", lambda r, p: False), mock.patch.object(post, "retry_waits", lambda s: False), \
                mock.patch.object(post, "is_ready_reel", lambda r: False), mock.patch.object(post, "DRY", False), \
                mock.patch.object(post, "skip_reason", lambda r: "stale: the power cut was on 31 Oct - over"), \
                mock.patch.object(post, "bridge_post", lambda a, b: sent.append(a)), mock.patch.object(post, "log", lambda *a: said.append(a)), \
                mock.patch.object(sys, "argv", ["post.py", "check"]):
            self.assertFalse(post.ready(row))
            post._SKIPPED.clear()
            self.assertFalse(post.ready(row))      # the next run: expired before - not checked, not logged
        self.assertEqual(sent, ["expire"])
        self.assertEqual(len(said), 1)
        self.assertEqual(said[0][0], "EXPIRE")

    def test_a_fresh_stale_news_is_not_expired(self):
        self.assertFalse(post.expire_stale({"story_id": "RN-1", "researched": researched(3)}, "stale: x"))


class InsightsNoise(unittest.TestCase):
    def test_no_facebook_secrets_note_once_a_day_and_a_refusal_is_a_real_error(self):
        import tempfile
        import insights
        with tempfile.TemporaryDirectory() as d, mock.patch.object(insights, "HERE", d):
            self.assertTrue(insights.once_a_day("fb_followers_no_secrets", "pg"))
            self.assertFalse(insights.once_a_day("fb_followers_no_secrets", "pg"))      # the next pick round: quiet
        import facebook
        env = {"FB_PAGE_ID_PG": "1", "FB_TOKEN_PG": "t"}
        with mock.patch.dict(os.environ, env), mock.patch.object(facebook, "_call", return_value={}):
            with self.assertRaises(RuntimeError):
                insights.fb_followers("pg")      # secrets there but no count: said as a refusal, not 'secrets missing'
        with mock.patch.dict(os.environ, {"FB_PAGE_ID_PG": "", "FB_TOKEN_PG": ""}):
            self.assertIsNone(insights.fb_followers("pg"))


class CutDayWords(unittest.TestCase):      # owner 14 Dec: the owner's power-cut format, rebuilt when the day word changes at posting time
    def fix(self, text, posted_day):
        from datetime import date
        return post.fix_relative_days(text, date(2026, 12, 14), today=date(2026, 12, posted_day), cut=True)

    def test_headline_day_after_tomorrow_posted_a_day_late(self):
        self.assertEqual(self.fix("கரூர் மாவட்டத்தில் (டிசம்பர் 16) நாளை மறுநாள் மின்தடை", 15), "கரூர் மாவட்டத்தில் நாளை (டிசம்பர் 16) மின்தடை")
        self.assertEqual(self.fix("கரூர் மாவட்டத்தில் (டிசம்பர் 16) நாளை மறுநாள் மின்தடை", 16), "கரூர் மாவட்டத்தில் இன்று (டிசம்பர் 16) மின்தடை")

    def test_headline_tomorrow_posted_on_the_cut_day(self):
        self.assertEqual(self.fix("கரூர் மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", 15), "கரூர் மாவட்டத்தில் இன்று (டிசம்பர் 15) மின்தடை")

    def test_voice_opening_has_no_date(self):
        self.assertEqual(self.fix("கரூர் மாவட்டத்தில் நாளை மறுநாள் மின்தடை. பராமரிப்பு பணி காரணமாக இந்த மின்தடை.", 15),
                         "கரூர் மாவட்டத்தில் நாளை மின்தடை. பராமரிப்பு பணி காரணமாக இந்த மின்தடை.")
        self.assertEqual(self.fix("கரூர் மாவட்டத்தில் நாளை மின்தடை.", 15), "கரூர் மாவட்டத்தில் இன்று மின்தடை.")

    def test_a_later_day_and_the_same_day_stay(self):
        self.assertEqual(self.fix("கரூர் மாவட்டத்தில் டிசம்பர் 18 மின்தடை", 15), "கரூர் மாவட்டத்தில் டிசம்பர் 18 மின்தடை")
        self.assertEqual(self.fix("கரூர் மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", 14), "கரூர் மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை")
        self.assertEqual(self.fix("நாளை மின்தடை உள்ள பகுதிகள்", 15), "இன்று மின்தடை உள்ள பகுதிகள்")      # other wording: as before


class ReelSpec(unittest.TestCase):
    def test_source_url_goes_to_the_reel_and_v4_has_no_voice_lookup_line(self):
        src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
        self.assertIn('"source_url": str(row.get("source") or "").strip(),', src)      # reel/source360.py names the paper
        self.assertIn("except _NoVoiceLookup:", src)      # the v4 design: no 'voice lookup failed' line on every reel


if __name__ == "__main__":
    unittest.main()
