"""29 Dec: the news posted as a poster (no reel) never reached the website, because only the reel sent it there. Now every posted news is sent."""
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import post      # noqa: E402
import website      # noqa: E402

ROW = {"story_id": "RN-1", "headline_ta": "நகரில் விளையாட்டு விழா", "reel_script": "நகரில் விளையாட்டு விழா நடைபெற்றது.", "caption": "c"}


def test_the_story_is_sent_with_its_safe_kind():
    with mock.patch.object(website, "send") as send:
        post.to_website(dict(ROW), "https://www.instagram.com/reel/AbC/")
        post.to_website(dict(ROW, reel_link="https://www.instagram.com/reel/Old/"), "https://www.instagram.com/p/AbC/")
    (row, link), (row2, link2) = [c[0] for c in send.call_args_list]
    assert link.endswith("/reel/AbC/") and "_safe_kind" in row
    assert link2 == "" and website.payload(row2, link2)["reel_link"].endswith("/reel/Old/")      # a poster never removes the reel link of the story


def test_a_website_problem_never_stops_the_posting():
    with mock.patch.object(website, "send", side_effect=RuntimeError("down")):
        post.to_website(dict(ROW), "https://www.instagram.com/p/AbC/")


def test_the_poster_and_the_reel_both_send_it():
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    poster = src[src.index('log("carousel posted", sid, link)'):src.index('log("ERROR after the carousel was published')]
    reel = src[src.index('log("reel posted", sid, link)'):src.index('log("ERROR after the reel was published')]
    assert "if picture_post:      # a news without a reel" in poster and "to_website(row, link)" in poster
    assert "to_website(row, link)" in reel
