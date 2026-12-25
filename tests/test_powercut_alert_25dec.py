"""owner 25 Dec: the '[POWERCUT ALERT]' e-mails - alerts for cuts that were already posted as another news (Erode RN-1031 = RN-1027), one notice
filed twice by two jobs at the same time, and Trichy's 24 Dec cut that was never filed because a village has the name of Neyveli"""
import datetime
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import allnews  # noqa: E402
import collect  # noqa: E402
import cutshare  # noqa: E402
import facebook  # noqa: E402
import post  # noqa: E402
import promo  # noqa: E402
import pytest  # noqa: E402

HEAD = "கருங்கல்பாளையம் பகுதியில் டிசம்பர் 29 மின்தடை: காலை 9 மணி முதல் மாலை 5 மணி வரை"
CAP = f"⚡ {HEAD}\n🏘️ பகுதிகள்: கருங்கல்பாளையம், வெண்டிபாளையம், மோளகவுண்டன்பாளையம், லக்காபுரம்\n"
NOW = datetime.datetime(2026, 12, 25, 17, 47, tzinfo=post.IST)


@pytest.fixture
def sent(monkeypatch, tmp_path):
    mails = []
    monkeypatch.setattr(facebook, "STATE", tmp_path)
    monkeypatch.setattr(promo, "hub_post", lambda kind, d: mails.append(d))
    monkeypatch.setattr(post, "filed_at", lambda r: NOW - datetime.timedelta(minutes=62))
    monkeypatch.setattr(post, "pages_of", lambda r: ["page"])
    monkeypatch.setattr(post, "page_done", lambda r, p: False)
    monkeypatch.setattr(post, "skip_reason", lambda r: "duplicate of RN-1027")
    monkeypatch.setattr(post, "_ig_dup_for_check", lambda r, p: "")
    return mails


def row(**k):
    return dict({"story_id": "RN-1031", "headline_ta": HEAD, "caption": CAP, "reel_script": HEAD, "category": "power cut",
                 "published": "2026-12-25T10:00:00+05:30", "source": "https://x.in/a"}, **k)


def feed(monkeypatch, *caps):
    monkeypatch.setattr(post, "ig_recent", lambda p: [("2026-12-25T11:28:00+0000", c) for c in caps])


def test_no_alert_when_every_area_is_already_posted(sent, monkeypatch):
    feed(monkeypatch, CAP)
    post.powercut_alert([row()], NOW)
    assert not sent


def test_areas_spread_over_two_posts_of_the_day(sent, monkeypatch):
    feed(monkeypatch, f"⚡ {HEAD}\n🏘️ பகுதிகள்: கருங்கல்பாளையம், வெண்டிபாளையம்\n", f"⚡ {HEAD}\n🏘️ பகுதிகள்: மோளகவுண்டன்பாளையம், லக்காபுரம்\n")
    post.powercut_alert([row()], NOW)
    assert not sent


def test_alert_names_the_area_no_post_has(sent, monkeypatch, tmp_path):
    feed(monkeypatch, CAP.replace(", லக்காபுரம்", ""))
    post.powercut_alert([row()], NOW)
    assert len(sent) == 1 and "NOT in any post of that day: லக்காபுரம்" in sent[0]["text"]
    assert json.loads((tmp_path / "_powercut_alert_RN-1031.json").read_text(encoding="utf-8"))["story"] == "RN-1031"


@pytest.mark.parametrize("caps", [[], [CAP.replace("டிசம்பர் 29", "டிசம்பர் 28")]])      # nothing posted / the same areas on another day
def test_real_miss_is_still_mailed(sent, monkeypatch, caps):
    feed(monkeypatch, *caps)
    post.powercut_alert([row()], NOW)
    assert len(sent) == 1


def test_real_miss_is_mailed_when_the_feed_cannot_be_read(sent, monkeypatch):
    def broken(p):
        raise RuntimeError("no feed")
    monkeypatch.setattr(post, "ig_recent", broken)
    post.powercut_alert([row()], NOW)
    assert len(sent) == 1


STORY = {"tamil_headline": HEAD, "source": "https://x.in/a#district-section", "reel_script": HEAD}


@pytest.fixture
def bridge(monkeypatch):
    posts = []

    class R:
        status_code, text = 200, '{"ok":true}'

        def raise_for_status(self):
            pass

        def json(self):
            return {"ok": True}
    monkeypatch.setattr(collect, "BRIDGE_URL", "https://bridge.invalid")
    monkeypatch.setattr(collect, "DRY", False)
    monkeypatch.setattr(collect, "assign_carousel", lambda g: None)
    monkeypatch.setattr(collect, "_START_IDS", [{"RN-1"}])
    monkeypatch.setattr(collect.requests, "post", lambda *a, **k: posts.append(json.loads(k["data"])["stories"]) or R())
    return posts


@pytest.mark.parametrize("new, filed", [
    ({"story_id": "RN-1027", "headline_ta": HEAD, "source": "https://x.in/a"}, 0),      # the other job filed it 2 minutes ago
    ({"story_id": "RN-1027", "headline_ta": HEAD.replace("29", "30"), "source": "https://x.in/a"}, 1),      # another day of the notice
    ({"story_id": "RN-1027", "headline_ta": HEAD, "source": "https://y.in/b"}, 1),
    ({"story_id": "RN-1", "headline_ta": HEAD, "source": "https://x.in/a"}, 1)])      # known at the start: judged by is_dup already
def test_one_notice_is_not_filed_twice_by_two_jobs(bridge, monkeypatch, new, filed):
    monkeypatch.setattr(collect, "bridge", lambda a, **k: {"ok": True, "rows": [new]})
    assert collect.send_batch([dict(STORY)], images=False)
    assert len(bridge) == filed


def test_story_is_filed_when_the_sheet_cannot_be_read_again(bridge, monkeypatch):
    def broken(a, **k):
        raise RuntimeError("timeout")
    monkeypatch.setattr(collect, "bridge", broken)
    assert collect.send_batch([dict(STORY)], images=False) and len(bridge) == 1


def test_village_with_the_name_of_another_districts_town_never_leads(monkeypatch):
    monkeypatch.setattr(cutshare, "foreign_town", lambda a: a == "நெய்வேலி")
    areas = ["குணசீலம்", "வேங்கைமண்டலம்", "நெய்வேலி", "ஆமூர்", "ஏவூர்"]
    assert "நெய்வேலி" not in cutshare.lead_areas(areas) and len(cutshare.lead_areas(areas)) == 4
    assert cutshare.lead_areas(["நெய்வேலி"]) == ["நெய்வேலி"]      # the only / most areas: left as they are
    d = {"tamil_headline": "மாவட்டத்தில் நாளை (டிசம்பர் 24) மின்தடை", "english_headline": "Power cut tomorrow", "category": "power cut",
         "reel_script": "நாளை டிசம்பர் 24 காலை 10 மணி முதல் பிற்பகல் 3 மணி வரை மின்தடை. " + ", ".join(areas) + " பகுதிகளில் மின்சாரம் இருக்காது.",
         "caption": "⚡ நாளை மின்தடை\n🏘️ பகுதிகள்: " + ", ".join(areas) + "\n", "slides_spec": {"v": 3, "slides": []}}
    cutshare.apply(d, now=datetime.datetime(2026, 12, 23, 8, 0, tzinfo=post.IST))
    assert "நெய்வேலி" not in d["tamil_headline"] and "நெய்வேலி" not in d["reel_script"].split(".")[0]
    assert "நெய்வேலி" in d["caption"]      # the area itself stays in the list


@pytest.mark.skipif("Trichy" not in "".join(getattr(allnews, "OWN_NAMES", ())) and not allnews.has_place("திருச்சி"), reason="Trichy page only")
def test_trichy_24_dec_notice_is_our_news():
    assert cutshare.foreign_town("நெய்வேலி") and not cutshare.foreign_town("குணசீலம்")
    res, lead = cutshare.town_leads("திருச்சி", [{"name": "வேங்கைமண்டலம்", "areas": ["குணசீலம்", "நெய்வேலி", "ஆமூர்"]}], [], "திருச்சி மாவட்டத்தில் நாளை மின்தடை")
    head = f"{lead['hook']} நாளை (டிசம்பர் 24) மின்தடை"
    assert "நெய்வேலி" not in head and not allnews.written_elsewhere(head, f"{lead['voice']} நாளை மின்தடை.")
