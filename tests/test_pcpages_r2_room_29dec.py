"""29 Dec: Madurai and Kallakurichi 360 post with the Instagram login, only by the reel's R2 link. When the page's R2 room of the day was used up, every
run still made up to three reels (4 minutes each), could not post them and counted a failed try against each news. The limit itself is unchanged."""
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import pcnews      # noqa: E402
import pcpages      # noqa: E402
import r2host      # noqa: E402

MB = 1048576


def room(used, files):
    with mock.patch.object(r2host, "enabled", return_value=True), mock.patch.object(r2host, "full_today", return_value=""), \
            mock.patch.object(r2host, "used_today", return_value=(used * MB, files)):
        return r2host.no_room("madurai")


def test_room_for_one_more_average_reel():
    assert room(0, 0) == "" and room(273, 11) == ""
    assert "05:30" in room(292, 12)
    assert r2host.DAILY_MB == 300


def test_an_unreadable_bucket_does_not_stop_the_news():
    with mock.patch.object(r2host, "enabled", return_value=True), mock.patch.object(r2host, "used_today", side_effect=RuntimeError("HTTP 500")):
        assert r2host.no_room("madurai") == ""


def run(no_room="", error=None, dry=False):
    st, made = {}, []
    art = {"url": "https://x/1", "title": "t", "text": "x"}
    with mock.patch.object(pcnews, "room", return_value=(True, "")), mock.patch.object(pcpages, "creds", return_value=None), \
            mock.patch.object(r2host, "no_room", return_value=no_room), mock.patch.object(pcnews, "choose", return_value=[(9, "crime", art), (8, "crime", dict(art, url="https://x/2"))]), \
            mock.patch.object(pcpages, "save_state"), mock.patch.object(pcnews, "recent_rows", return_value=[]), \
            mock.patch.object(pcnews, "write_story", return_value=({"x": 1}, "")), \
            mock.patch.object(pcnews, "news_row", return_value={"story_id": "MADURAI-NW-1", "headline_ta": "h", "reel_script": "s", "caption": "c"}), \
            mock.patch.object(pcnews, "pictures", return_value=[]), mock.patch.object(pcnews, "news_caption", return_value="c"), \
            mock.patch.object(pcpages, "make_reel", side_effect=lambda *a, **k: made.append(1) or "r.mp4"), \
            mock.patch.object(pcpages, "post_instagram", side_effect=RuntimeError(error or "x")), mock.patch.object(pcpages, "facebook_on", return_value=False):
        done = pcnews.run_news("madurai", {}, pcpages.cfg(), dry=dry, st=st)
    return done, len(made), st


def test_no_reel_is_made_without_room():
    assert run(no_room="R2 room of today is used up") == (0, 0, {})


def test_a_full_bucket_counts_no_try_and_stops_the_run():
    done, made, st = run(error="R2 daily safety limit reached for madurai (292 MB, 12 files today)")
    assert (done, made) == (0, 1) and not st.get("news_tries")


def test_another_error_still_counts_a_try():
    done, made, st = run(error="Instagram media: something else")
    assert made == 2 and st["news_tries"] == {"https://x/1": 1, "https://x/2": 1}
