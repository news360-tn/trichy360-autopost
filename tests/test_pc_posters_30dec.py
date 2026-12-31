"""owner 30 Dec: Madurai, Ranipet and Kallakurichi post posters too - the same rule and look as on the other pages, posted to their own accounts, else the usual reel"""
import datetime
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import newsposter      # noqa: E402
import pcnews as N      # noqa: E402
import pcpages as P      # noqa: E402
import posterdesign      # noqa: E402

RAW = json.loads((ROOT / "poster" / "pcpages.json").read_text(encoding="utf-8"))
NOW = datetime.datetime(2026, 12, 30, 12, 30, tzinfo=N.IST)
LOW, HIGH, CRIME = "மதுரையில் நூலக வார விழா", "மதுரையில் குடிநீர் தட்டுப்பாடு: மக்கள் அவதி", "மதுரை அருகே மணல் கடத்திய லாரி பறிமுதல்"


@pytest.fixture(autouse=True)
def scores(monkeypatch):
    monkeypatch.setenv("NEWS_POSTER", "")      # the switch of pcpages.json itself (the test runs switch the posters off)
    monkeypatch.setattr(N, "poster_cut", lambda key, c: ((lambda h: -.5 if h == LOW else .5), 0))


def row(head):
    return {"headline_ta": head, "headline_en": "x", "story_id": "MADURAI-NW-202612301230-0007", "category": "", "location": "மேலூர், மதுரை", "reel_script": "x", "slides_spec": "{}", "source": "https://www.dinamalar.com/n/1",
            "caption": head + "\n\n📰 முழு விவரம்:\nமதுரையில் நூலக வார விழா நடந்தது. 200 மாணவர்கள் பங்கேற்றனர். பரிசுகள் வழங்கப்பட்டன.\n\n📍 மேலூர், மதுரை | 30 டிசம்பர் 2026"}


def test_the_switch_the_limits_and_the_accounts():
    s = RAW["news_poster"]
    assert s["on"] is True and s["reel_max"] + s["poster_max"] >= RAW["news_daily_max"] and s["poster_max"] < s["reel_max"]
    for k in RAW["pages"]:
        assert posterdesign.PAGES[k][1] == k + "360.official" and (ROOT / "kit" / f"logo_{k}.png").exists()


def test_the_same_rule_as_on_the_other_pages():
    kind = lambda h, st=None, c=RAW: N.poster_format("madurai", c, row(h), st or {}, NOW)[0]      # noqa: E731
    assert kind(LOW) and not kind(HIGH) and not kind(CRIME)
    assert not kind(LOW, c=dict(RAW, news_poster={"on": False})) and not kind(LOW, c={k: v for k, v in RAW.items() if k != "news_poster"})
    out = lambda n, **more: {"news": [dict({"ig": "x", "at": NOW.isoformat()}, **more)] * n}      # noqa: E731
    assert not kind(LOW, out(7, format="poster")) and kind(HIGH, out(10)) and kind(LOW, out(2, format="poster"))      # owner 31 Dec: 5 a day, at most 3 posters (was 7)
    assert not kind(CRIME, out(10))      # a crime is never a poster, also after ten reels


def _run(monkeypatch, tmp_path, jpgs):
    made, posted = [], []
    monkeypatch.setattr(P, "OUT", tmp_path)
    monkeypatch.setattr(P, "ig_token", lambda key: "t")
    monkeypatch.setattr(P, "creds", lambda key: ("1", "t"))
    monkeypatch.setattr(P, "save_state", lambda *a: None)
    monkeypatch.setattr(P, "first_comment", lambda *a: None)
    monkeypatch.setattr(N, "choose", lambda *a, **k: [(9.0, "local", {"url": "https://www.dinamalar.com/n/1", "title": LOW, "text": "x"})])
    monkeypatch.setattr(N, "recent_rows", lambda *a: [])
    monkeypatch.setattr(N, "write_story", lambda *a: ({"tamil_headline": LOW}, ""))
    monkeypatch.setattr(N, "news_row", lambda *a: row(LOW))
    monkeypatch.setattr(N, "pictures", lambda *a, **k: ["p.jpg"])
    monkeypatch.setattr(N, "make_poster", lambda key, p, r, *a: r.update(design="lead brush rule school-ink") or jpgs)
    monkeypatch.setattr(P, "make_reel", lambda *a, **k: made.append("reel") or "r.mp4")
    monkeypatch.setattr(P, "post_instagram", lambda key, mp4, cap: posted.append("reel") or ("1", "https://ig/r"))
    monkeypatch.setattr(N, "post_poster", lambda key, js, cap: posted.append(("poster", key, len(js))) or ("2", "https://ig/p"))
    st = {}
    assert N.run_news("madurai", RAW["pages"]["madurai"], RAW, dry=False, now=NOW, st=st) == 1
    return made, posted, st["news"][-1]


def test_a_poster_is_posted_and_recorded(monkeypatch, tmp_path):
    made, posted, rec = _run(monkeypatch, tmp_path, ["1.jpg", "2.jpg"])
    assert made == [] and posted == [("poster", "madurai", 2)]
    assert rec["format"] == "poster" and rec["pages"] == 2 and rec["design"].endswith("school-ink") and rec["ig"] == "https://ig/p"


def test_without_a_good_poster_the_usual_reel_goes_out(monkeypatch, tmp_path):
    made, posted, rec = _run(monkeypatch, tmp_path, [])
    assert made == ["reel"] and posted == ["reel"] and "format" not in rec


def test_the_poster_goes_to_its_own_account_only(monkeypatch):
    import statewide
    seen = []
    monkeypatch.setattr(statewide, "post_pictures", lambda *a: seen.append(a) or ("1", "l"))
    N.post_poster("ranipet", ["a.jpg"], "cap")
    assert seen == [("ranipet", ["a.jpg"], "cap", "ranipet360.official")]


def test_the_text_and_the_page_of_the_poster(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(N, "poster_picture", lambda *a: None)
    monkeypatch.setattr(newsposter, "render", lambda c, out: seen.update(c) or ["1.jpg"])
    st = {"news": [{"ig": "x", "at": "2026-12-30T08:00:00+05:30", "format": "poster", "design": "full brush glass school-deep"}]}
    assert N.make_poster("madurai", RAW["pages"]["madurai"], row(LOW), {}, tmp_path, st) == ["1.jpg"]
    assert seen["page"] == "madurai" and seen["place"] == "மேலூர்" and seen["recent"] == ["full brush glass school-deep"] and len(seen["points"]) >= 2 and "pic" not in seen


def test_a_picture_that_shows_another_news_is_not_used(monkeypatch, tmp_path):
    import imagelib
    monkeypatch.setattr(imagelib, "plan", lambda *a, **k: {})
    monkeypatch.setattr(newsposter, "topic_picture", lambda *a: "topic.jpg")
    monkeypatch.setattr(N, "new_picture", lambda scene, head, k, poster=False: (_ for _ in ()).throw(ValueError("two pictures did not show the news")) if poster else b"x")
    assert N.poster_picture(row(LOW), {"prompts": "a library"}, tmp_path) == "topic.jpg" and N.poster_picture(row(LOW), {}, tmp_path) == "topic.jpg"


def test_the_place_is_in_tamil():
    p = {"district_ta": "மதுரை"}
    assert N.place_ta(p, "தலைப்பு\n\n📍 திருப்பரங்குன்றம் | 30-12-2026\n") == "திருப்பரங்குன்றம்"
    assert N.place_ta(p, "📍 Madurai | 30-12-2026") == "மதுரை" == N.place_ta(p, "")


def _no_picture(monkeypatch, tmp_path, head, jpgs):
    monkeypatch.setattr(N, "poster_format", lambda *a: (False, "a reel"))
    made, posted = [], []

    def nothing(r, story, work, **k):
        r["images"] = json.dumps(["NOIMAGE"])
        return ["background.jpg"]
    monkeypatch.setattr(P, "OUT", tmp_path)
    monkeypatch.setattr(P, "ig_token", lambda key: "t")
    monkeypatch.setattr(P, "creds", lambda key: ("1", "t"))
    monkeypatch.setattr(P, "save_state", lambda *a: None)
    monkeypatch.setattr(P, "first_comment", lambda *a: None)
    monkeypatch.setattr(N, "choose", lambda *a, **k: [(9.0, "local", {"url": "https://www.dinamalar.com/n/1", "title": head, "text": "x"})])
    monkeypatch.setattr(N, "recent_rows", lambda *a: [])
    monkeypatch.setattr(N, "write_story", lambda *a: ({"tamil_headline": head}, ""))
    monkeypatch.setattr(N, "news_row", lambda *a: row(head))
    monkeypatch.setattr(N, "pictures", nothing)
    monkeypatch.setattr(N, "make_poster", lambda key, p, r, *a: made.append("poster") or jpgs)
    monkeypatch.setattr(P, "make_reel", lambda *a, **k: made.append("reel") or "r.mp4")
    monkeypatch.setattr(P, "post_instagram", lambda key, mp4, cap: posted.append("reel") or ("1", "https://ig/r"))
    monkeypatch.setattr(N, "post_poster", lambda key, js, cap: posted.append("poster") or ("2", "https://ig/p"))
    assert N.run_news("madurai", RAW["pages"]["madurai"], RAW, dry=False, now=NOW, st={}) == 1
    return made, posted


def test_a_reel_without_a_picture_becomes_a_poster(monkeypatch, tmp_path):
    assert _no_picture(monkeypatch, tmp_path, "மதுரையில் புத்தாண்டு கொண்டாட்டங்களுக்கு கட்டுப்பாடுகள்", ["1.jpg"]) == (["poster"], ["poster"])


def test_no_poster_either_then_the_reel(monkeypatch, tmp_path):
    assert _no_picture(monkeypatch, tmp_path, "மதுரையில் புத்தாண்டு கொண்டாட்டங்களுக்கு கட்டுப்பாடுகள்", []) == (["poster", "reel"], ["reel"])


def test_a_crime_without_a_picture_stays_a_reel(monkeypatch, tmp_path):
    assert _no_picture(monkeypatch, tmp_path, CRIME, ["1.jpg"]) == (["reel"], ["reel"])
