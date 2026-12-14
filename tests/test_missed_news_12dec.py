"""owner 12 Dec (Kovai Minnal comparison): news we lost. 4-6 Dec: free writers out (429 / 413 / quota) AND Claude 'credit balance is too
low' - 57 Coimbatore news 'all free models failed'. Owner 23:11: when the free models fail, Claude Haiku ALWAYS writes it (one more
try after a transient error / bad JSON); if Claude itself cannot, the news is kept for the next round. Also: Dinamalar's own-story
block, and a story the paper filed on our district page is not refused for another place in its first lines."""
import json
import os
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import llm      # noqa: E402
import run      # noqa: E402
import sources      # noqa: E402

ART = {"url": "https://example.com/x", "title": "செய்தி", "text": "செய்தி " * 50, "published": ""}
DRAFT = {"tamil_headline": "செய்தி", "reel_script": "செய்தி.", "scenes": []}


class ClaudeAlwaysWrites(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k"})
        self.env.start()
        llm.CLAUDE_CALLS[0] = 0
        llm.CLAUDE_STOP[0] = ""      # owner 14 Dec: a no-credit stop lasts the whole run
        self.p = [mock.patch.object(run.llm, "ask_json", side_effect=RuntimeError("no free model answered: groq 413 Request too large")),
                  mock.patch.object(run, "_obj", side_effect=lambda d: d), mock.patch.object(run, "autofix", side_effect=lambda d, **k: d),
                  mock.patch.object(run, "_norm", side_effect=lambda d: d), mock.patch.object(run, "validate", return_value=[]),
                  mock.patch.object(run, "factcheck", return_value=[]), mock.patch.object(run, "proofread", side_effect=lambda b, a: b),
                  mock.patch.object(run, "hl1_finished", side_effect=lambda b: b), mock.patch.object(run.time, "sleep")]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.env.stop()
        llm.CLAUDE_CALLS[0] = 0
        llm.CLAUDE_STOP[0] = ""      # owner 14 Dec: a no-credit stop lasts the whole run

    def test_claude_writes_when_free_models_fail(self):
        with mock.patch.object(run.llm, "ask_claude", return_value=(dict(DRAFT), "anthropic/claude-haiku-5-5")) as c:
            d, model, errs, att = run.write(dict(ART), "today")
        self.assertEqual(model, "anthropic/claude-haiku-5-5")
        self.assertEqual(c.call_count, 1)

    def test_one_more_try_after_bad_json(self):
        calls = [ValueError("claude answer not JSON"), (dict(DRAFT), "anthropic/claude-haiku-5-5")]
        def ask(*a, **k):
            x = calls.pop(0)
            if isinstance(x, Exception):
                raise x
            return x
        with mock.patch.object(run.llm, "ask_claude", side_effect=ask):
            d, model, errs, att = run.write(dict(ART), "today")
        self.assertEqual(model, "anthropic/claude-haiku-5-5")

    def test_claude_down_twice_keeps_the_reason(self):
        with mock.patch.object(run.llm, "ask_claude", side_effect=RuntimeError("anthropic 529 overloaded")) as c:
            with self.assertRaises(RuntimeError) as e:
                run.write(dict(ART), "today")
        self.assertEqual(c.call_count, 2)
        self.assertIn("no usable answer from the models", str(e.exception))      # pick.py WRITER_BUSY: offered again next round
        self.assertIn("claude: anthropic 529", str(e.exception))

    def test_no_credit_stops_claude_for_the_run(self):
        err = RuntimeError('anthropic 400 {"error":{"message":"Your credit balance is too low to access the Anthropic API."}}')
        with mock.patch.object(run.llm, "ask_claude", side_effect=err) as c:
            with self.assertRaises(RuntimeError):
                run.write(dict(ART), "today")
        self.assertEqual(c.call_count, 1)
        self.assertFalse(llm.claude_available())

    def test_writer_busy_is_offered_again(self):
        p = ROOT / "research_free" / "pick.py"
        if not p.exists():
            return
        import pick
        self.assertGreaterEqual(pick.WRITER_RETRIES, 4)
        self.assertTrue(pick.WRITER_BUSY.search("all free models failed: no usable answer from the models; claude: anthropic 529"))


class TooLarge(unittest.TestCase):
    def test_413_skips_that_model_for_a_while(self):
        llm.DEAD.clear()
        fail = mock.Mock(side_effect=RuntimeError("groq qwen 413: Request too large for model"))
        with mock.patch.object(llm, "chain", return_value=[("groq", "qwen", fail, "k")]), mock.patch.object(llm, "_log"):
            with self.assertRaises(RuntimeError):
                llm.ask_json("s", "u")
        self.assertGreater(llm.DEAD.get(("groq", "qwen"), 0), time.time() + 1000)
        llm.DEAD.clear()


class DinamalarOwnStory(unittest.TestCase):
    def test_text_is_the_links_own_story(self):
        page = (ROOT / "tests" / "data" / "dinamalar_4393683.txt").read_text(encoding="utf-8")
        url = "https://www.dinamalar.com/news/tamil-nadu-district-news-coimbatore/passenger-expectation-for-new-memu-train/4393683"
        with mock.patch.object(sources, "_get", return_value=page):
            a = sources.article(url)
        self.assertIn("கிணத்துக்கடவு", a["text"])      # before: no text at all (dropped as 'only a headline')
        self.assertNotIn("ஒலிம்பிக்", a["text"])        # never another story of the page (the 6 Dec wrong-story kind)
        self.assertNotIn("திருநெல்வேலி", a["text"])

    def test_other_newsid_block_not_taken(self):
        page = (ROOT / "tests" / "data" / "dinamalar_4393683.txt").read_text(encoding="utf-8")
        self.assertEqual(sources.own_story(page, "1111111"), {})


class OwnDistrictPage(unittest.TestCase):
    def test_paper_filed_on_our_page(self):
        import allnews
        import collect
        if not (hasattr(allnews, "page_url") and hasattr(allnews, "statewide") and hasattr(collect, "_own_page_local")):
            return
        slug = sorted(allnews.DISTRICT_SLUGS)[0]
        ours = f"https://www.dinamalar.com/news/tamil-nadu-district-news-{slug}/school-education-protection-movement/4396000"
        self.assertTrue(collect._own_page_local({"url": ours, "title": "மாணவர்களை கழிவறை சுத்தம் செய்ய கட்டாயப்படுத்தக் கூடாது"}))
        other = "https://www.dinamalar.com/news/tamil-nadu-district-news-chennai/x/4396001"
        if "chennai" not in allnews.DISTRICT_SLUGS:
            self.assertFalse(collect._own_page_local({"url": other, "title": "மாணவர்களை கழிவறை சுத்தம் செய்ய கட்டாயப்படுத்தக் கூடாது"}))
        self.assertFalse(collect._own_page_local({"url": ours, "title": "தமிழகத்தில் நாளை மழை"}))


if __name__ == "__main__":
    unittest.main()


class WrongStoryGuard(unittest.TestCase):
    def test_other_story_refused(self):
        import collect
        art = {"title": "லாரி டிரைவரிடம் ரூ.1.74 லட்சம் பணம் பறித்த இரு திருநங்கையர்"}
        wrong = {"tamil_headline": "திருச்சுழி மெயின் பஜார் சாலையில் கடும் போக்குவரத்து நெரிசல்",
                 "reel_script": "அருப்புக்கோட்டை அருகே திருச்சுழி மெயின் பஜார் சாலையில் போக்குவரத்து நெரிசல் ஏற்படுகிறது."}
        right = {"tamil_headline": "சிங்காநல்லூரில் லாரி டிரைவரிடம் ரூ.1.74 லட்சம் பறிப்பு: இரு திருநங்கையர் மீது வழக்கு",
                 "reel_script": "கோவை சிங்காநல்லூரில் லாரி டிரைவரிடம் பணம் பறிக்கப்பட்டது."}
        self.assertTrue(collect.other_story(art, wrong))
        self.assertFalse(collect.other_story(art, right))
        self.assertFalse(collect.other_story({"title": "கோவை செய்தி"}, wrong))      # too short a headline to judge

    def test_reason_is_offered_once_more_only(self):
        import collect
        if hasattr(collect, "REFUSED_ONCE_MORE"):
            self.assertTrue(any("not news: the draft tells another story".startswith(k) for k, _ in collect.REFUSED_ONCE_MORE))
