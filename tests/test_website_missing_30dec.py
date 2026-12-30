"""30 Dec: 113 posters of 28 and 29 Dec never reached the website. The backfill can now send only what the site does not have, and never a news
that today's rules refuse."""
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import website      # noqa: E402


class Answer:
    def __init__(self, code):
        self.status_code = code


def test_only_a_clear_not_found_is_missing():
    asked = []

    def get(url, **k):
        asked.append(url)
        if url.endswith("RN-3"):
            raise RuntimeError("no answer")
        return Answer({"RN-1": 200, "RN-2": 404, "RN-4": 500}[url.split("/")[-1][len(website.SITE_ID):]])
    with mock.patch.object(website.requests, "get", side_effect=get):
        assert [website.on_site(f"RN-{n}") for n in (1, 2, 3, 4)] == [True, False, True, True]
    assert asked[0].endswith("/api/news/" + website.SITE_ID + "RN-1")


def test_missing_and_allowed_news_only():
    rows = [{"story_id": "RN-1"}, {"story_id": "RN-2", "reel_link": "https://www.instagram.com/p/AbC/"}, {"story_id": "RN-3"},
            {"story_id": "RN-4", "reel_link": "X: https://www.instagram.com/reel/AbC/"}]
    with mock.patch.object(website, "on_site", side_effect=lambda s: s == "RN-1"), \
            mock.patch.object(website, "refused_today", side_effect=lambda r: "another district" if r["story_id"] == "RN-3" else ""):
        out = website.only_missing(rows)
    assert [r["story_id"] for r in out] == ["RN-2", "RN-4"]
    assert out[0]["reel_link"] == "" and "/reel/AbC/" in out[1]["reel_link"]


def test_the_rules_of_today_are_asked():
    import post
    with mock.patch.object(post, "picked_wrong_district", return_value="not this district's news"), mock.patch.object(post, "news_hold", return_value=""):
        assert website.refused_today({"story_id": "RN-1"})
    with mock.patch.object(post, "picked_wrong_district", return_value=""), mock.patch.object(post, "news_hold", return_value="held: x"):
        assert website.refused_today({"story_id": "RN-1"}) == "held: x"
    past = "held: announcement of a coming event, but its day (29 Dec) has passed"
    with mock.patch.object(post, "picked_wrong_district", return_value=""), mock.patch.object(post, "news_hold", return_value=past):
        assert website.refused_today({"story_id": "RN-1"}) == ""


def test_the_workflow_sends_only_missing_ones_and_never_pays():
    y = (ROOT / ".github" / "workflows" / "website_backfill.yml").read_text(encoding="utf-8")
    assert "$IN_MISSING" in y and 'CLAUDE_MAX_CALLS: "0"' in y and "ANTHROPIC_API_KEY: ${{" not in y
