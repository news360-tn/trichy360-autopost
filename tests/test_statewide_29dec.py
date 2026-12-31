"""owner 29 Dec: news360.tn - statewide useful news only, posters only, 15 a day (poster/statewide.py)"""
import datetime as d
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import pcnews      # noqa: E402
import pcpages      # noqa: E402
import statewide as S      # noqa: E402
import watchdog as W      # noqa: E402

C = S.cfg()
NOW = d.datetime(2026, 12, 29, 10, 0, tzinfo=pcpages.IST)


def item(title, url="https://www.dinamani.com/a", h=8):
    return {"title": title, "url": url, "published": NOW.replace(hour=h).isoformat(), "source": "தினமணி"}


@pytest.mark.parametrize("title,kind", [
    ("ரயில்வே குரூப் D வேலைவாய்ப்பு: 35,600 காலிப்பணியிடங்கள்", "job"), ("ஜனவரி 10ல் குரூப் 4 தேர்வு; டிஎன்பிஎஸ்சி அறிவிப்பு", "job"),
    ("புதிய மின் இணைப்புகளுக்கு இனி ஸ்மார்ட் மீட்டர் மட்டுமே", "govt"), ("மாநிலம் முழுதும் வறட்சி பாதிப்பு! தமிழக அரசு அறிவிப்பு: 38 மாவட்டங்களுக்கும் நிவாரணம்", "govt"),
    ("2027 வங்கி விடுமுறை நாள்கள்! ரிசர்வ் வங்கி வெளியீடு", "money"), ("திருநெல்வேலி, கோவை, மதுரைக்கு புத்தாண்டு சிறப்பு ரயில்கள் அறிவிப்பு", "travel"),
    ("சென்னை வானிலை ஆய்வு மையம்: 16 மாவட்டங்களில் மழைக்கு வாய்ப்பு", "weather")])
def test_useful_statewide_news_is_taken(title, kind):
    assert S.kind_of(title) == (kind, "")


@pytest.mark.parametrize("title", [
    "மதுரையில் ரேஷன் அட்டை முகாம்", "சேலத்தில் வேலைவாய்ப்பு முகாம்", "லாரி மோதி இளைஞர் பலி", "ரேஷன் அரிசி கடத்தல்: 2 பேர் கைது",
    "பொங்கல் பரிசு ரூ.5,000 வழங்க உதயநிதி கோரிக்கை", "திமுக பொதுக்குழு கூட்டம்", "வறட்சி நிவாரணம்: அரசுக்கு அன்புமணி கண்டனம்", "இன்றைய ராசிபலன்"])
def test_other_news_is_not_taken(title):
    assert S.kind_of(title)[0] == ""


def test_the_free_model_rates_and_an_unrated_list_posts_nothing():
    news = [item("டிஎன்பிஎஸ்சி குரூப் 4 தேர்வு ஜனவரி 10-ல் நடக்கிறது", "https://a.in/1"), item("2027 வங்கி விடுமுறை நாள்கள் ரிசர்வ் வங்கி வெளியீடு", "https://a.in/2"),
            item("தமிழக அரசு அறிவிப்பு: கிராம ஊராட்சிகளுக்கு புதிய கட்டடம்", "https://a.in/3")]
    st = {}
    got = S.choose(st, C, NOW, items=news, ask=lambda s, u: {"list": [{"n": 1, "statewide": True, "useful": 9, "same": 0}, {"n": 2, "statewide": True, "useful": 8, "same": 0},
                                                                     {"n": 3, "statewide": True, "useful": 3, "same": 0}]})
    assert [x["url"][-1] for x in got] == ["1", "2"] and len(st["news_seen"]) == 1

    def dead(s, u):
        raise RuntimeError("free models busy")
    st = {}
    assert S.choose(st, C, NOW, items=news, ask=dead) == [] and not st["news_seen"]      # asked again by the next run, nothing is lost


def test_a_kind_never_fills_the_day_and_nothing_goes_out_twice():
    done = [{"story": f"TN-{i}", "kind": "job", "headline": f"செய்தி {i}", "source": f"https://b.in/{i}", "at": NOW.replace(hour=7).isoformat(), "ig": "x"} for i in range(C["kind_max"]["job"])]
    ask = lambda s, u: {"list": [{"n": i, "statewide": True, "useful": 9, "same": 0} for i in range(1, 9)]}
    news = [item("ரயில்வேயில் 35,600 காலிப்பணியிடங்கள் அறிவிப்பு", "https://a.in/1"), item("2027 வங்கி விடுமுறை நாள்கள் ரிசர்வ் வங்கி வெளியீடு", "https://b.in/0"),
            item("புதிய மின் இணைப்புகளுக்கு ஸ்மார்ட் மீட்டர் கட்டாயம்", "https://a.in/3")]
    assert [x["url"] for x in S.choose({"news": done}, C, NOW, items=news, ask=ask)] == ["https://a.in/3"]


def test_the_whole_day_is_used_and_never_more():
    assert C["news_daily_max"] == 5 == C["daily_max"] and C["news_gap_min"] == 60 and sum(C["kind_max"].values()) >= 5      # owner 31 Dec: 5 a day after the suspensions (was 15)
    row = lambda i, t: {"ig": "x", "at": t.isoformat()}
    st, t, n = {"news": []}, NOW.replace(hour=0), 0
    while t.day == NOW.day:      # a run every 30 minutes
        if pcnews.room(st, t, C)[0]:
            st["news"].append(row(n, t))
            n += 1
        t += d.timedelta(minutes=30)
    assert n == 5 and not pcnews.room(st, NOW.replace(hour=21, minute=59), C)[0]


def test_the_writer_is_asked_for_every_useful_fact_of_the_whole_state():
    w = S.WRITE.format(label=C["label"], en=C["district_en"], ta=C["district_ta"])
    assert all(x in w for x in ("every district", "last date", "qualification", "official website", "never named in crime")) and "town / village first" not in w
    assert pcnews.WRITE != S.WRITE      # the district pages keep their own prompt


def test_checks_of_a_district_reel_do_not_hold_a_statewide_poster(monkeypatch):
    voice = ["not grounded: location 'தமிழ்நாடு' is not in the article", "reel_script must have no English letters (write English words and abbreviations in Tamil script)",
             "reel_script sentence 1 (heard in the first 3 seconds) must name the place 'தமிழ்நாடு' and the news itself"]
    facts = ["not grounded: number '35600' is not in the article", "not grounded: location 'சேலம்' is not in the article", "fact-check: the last date differs from the article"]
    got = []
    monkeypatch.setattr(pcnews, "write_story", lambda key, p, art, rows: got.append((pcnews.WRITE, pcnews.blocking(voice + facts))) or (None, "x"))
    before = pcnews.WRITE, pcnews.blocking
    S.write(C, {}, [])
    assert got == [(S.WRITE, facts)] and (pcnews.WRITE, pcnews.blocking) == before
    assert "PUBLISHED date" in S.WRITE and set(voice) & set(pcnews.blocking(voice))      # the district pages keep these checks


def test_rain_of_the_next_hours_is_not_taken():
    assert S.kind_of("Rain Alert: அடுத்த 3 மணிநேரத்தில் மழைக்கு வாய்ப்பு")[0] == "" and S.kind_of("அடுத்த 24 மணி நேரத்தில் கனமழை பெய்யும்: வானிலை மையம்")[0] == "weather"


@pytest.fixture
def library(monkeypatch, tmp_path):
    """a small library of reel pictures: one for ration shops, one opening picture for jobs, one of another subject"""
    import re
    import imagelib as L
    rows = [{"file": "ration_1.jpg", "group": "ration", "pages": "all", "must": [re.compile("ரேஷன்")], "never": None}, {"file": "th_jobs_1.jpg", "group": "th_jobs", "theme": "jobs", "must": [], "never": None},
            {"file": "crop_1.jpg", "group": "crop", "pages": "all", "must": [re.compile("நெல்")], "never": None}]
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.delenv("IMAGE_LIBRARY", raising=False)
    monkeypatch.setattr(L, "_ROWS", rows)
    monkeypatch.setattr(L, "USED_FILE", tmp_path / "used.json")
    monkeypatch.setattr(L, "_picture", lambda cfg, folder, name, release="": name.encode())
    monkeypatch.setattr(L, "scores", lambda thumbs, *a: [80 for _ in thumbs])
    return L


def test_the_poster_takes_a_picture_of_the_reels_first(library, monkeypatch, tmp_path):
    monkeypatch.setattr(pcnews, "new_picture", lambda *a, **k: b"new")
    ration, jobs, other = ({"headline_ta": h, "headline_en": "x", "story_id": "TN-1"} for h in ("ரேஷன் கடைகளில் பொங்கல் பரிசு", "டிஎன்பிஎஸ்சி அறிவிப்பு: 500 இடங்கள்", "வாக்காளர் பட்டியல் வெளியீடு"))
    story = {"prompts": "A clear photo of an office in Tamil Nadu"}
    assert S.picture(ration, story, tmp_path / "a", "govt").read_bytes() == b"ration_1.jpg"
    assert S.picture(jobs, story, tmp_path / "b", "job").read_bytes() == b"th_jobs_1.jpg"
    assert S.picture(jobs, story, tmp_path / "c", "job").read_bytes() == b"new"      # the same picture rests some days on this page
    assert S.picture(other, story, tmp_path / "d", "govt").read_bytes() == b"new"
    assert set(library.used()) == {"statewide|ration_1.jpg", "statewide|th_jobs_1.jpg"}


def test_a_reel_picture_that_does_not_suit_or_a_dead_library_never_stops_the_poster(library, monkeypatch, tmp_path):
    monkeypatch.setattr(pcnews, "new_picture", lambda *a, **k: b"new")
    row, story = {"headline_ta": "ரேஷன் கடைகளில் பொங்கல் பரிசு", "headline_en": "x", "story_id": "TN-1"}, {"prompts": "A clear photo"}
    monkeypatch.setattr(library, "scores", lambda thumbs, *a: [60 for _ in thumbs])
    assert S.picture(row, story, tmp_path / "a", "govt").read_bytes() == b"new"

    def dead(*a):
        raise RuntimeError("library not readable")
    monkeypatch.setattr(library, "rows", dead)
    assert S.picture(row, story, tmp_path / "b", "govt").read_bytes() == b"new"


def test_every_kind_has_a_topic_picture_and_the_caption_does_not_ask_for_a_town(monkeypatch, tmp_path):
    import newsposter

    def none(*a, **k):
        raise RuntimeError("no free picture service answered")
    monkeypatch.setattr(pcnews, "new_picture", none)
    monkeypatch.setattr(S, "reel_picture", lambda *a: ("", None))
    assert set(S.TOPIC) == set(S.THEME) == {k for k, _ in S.KINDS}
    for kind in S.TOPIC:
        assert Path(S.picture({"headline_ta": "ஒரு புதிய தகவல்", "headline_en": "x", "story_id": "TN-1"}, {"prompts": "A photo"}, tmp_path, kind)).stat().st_size > 9999
    assert newsposter.topic_picture("ஆவாஸ் திட்டத்தில் வீடு கட்ட நிதி உதவி", "TN-1", tmp_path).name == "welfare_04.jpg"
    monkeypatch.setattr(pcnews, "news_caption", lambda p, r: "தலைப்பு\n\n" + pcpages.SHARE_CALL)
    assert "உங்கள் ஊரா" not in S.caption(C, {}) and S.SHARE in S.caption(C, {})


class Calls:
    def __init__(self, monkeypatch, user="news360.tn"):
        self.got, self.user = [], user
        monkeypatch.setenv("IG_TOKEN_NEWS360TN", "t")
        monkeypatch.setattr(pcpages, "_ig", self)
        monkeypatch.setattr(pcpages, "ig_token_days", lambda *a: 60)
        import r2host
        monkeypatch.setattr(r2host, "put_file", lambda p, k, key: "https://r2/" + Path(p).name)

    def __call__(self, method, path, tok, **k):
        if path == "me":
            return {"user_id": "7", "username": self.user}
        if method == "GET":
            return {"status_code": "FINISHED", "permalink": "https://www.instagram.com/p/x"}
        self.got.append((path, k))
        return {"id": str(len(self.got))}


def test_one_page_is_a_picture_and_more_pages_are_a_carousel(monkeypatch):
    c = Calls(monkeypatch)
    assert S.post_pictures("news360tn", ["a.jpg"], "cap")[1].startswith("https://www.instagram.com/")
    assert c.got[0][1] == {"image_url": "https://r2/a.jpg", "caption": "cap"} and c.got[-1][0].endswith("media_publish")
    c = Calls(monkeypatch)
    S.post_pictures("news360tn", ["a.jpg", "b.jpg", "c.jpg"], "cap")
    assert c.got[3][1]["media_type"] == "CAROUSEL" and c.got[3][1]["children"] == "1,2,3" and len(c.got) == 5


def test_the_token_of_another_page_never_posts(monkeypatch):
    c = Calls(monkeypatch, user="trichy360.official")
    with pytest.raises(RuntimeError) as e:
        S.post_pictures("news360tn", ["a.jpg"], "cap")
    assert not c.got and pcpages.token_problem(e.value)


def test_the_job_runs_every_half_hour_and_does_nothing_without_its_secret(monkeypatch, capsys):
    monkeypatch.delenv("IG_TOKEN_NEWS360TN", raising=False)
    S.main(["x", "live"])
    assert capsys.readouterr().out.strip().endswith("live=0")
    at = lambda h, m=0: d.datetime(2026, 12, 29, h, m, tzinfo=W.IST).astimezone(d.timezone.utc)
    assert W.statewide_due(at(10), []) and not W.statewide_due(at(23), []) and not W.statewide_due(at(10), None)
    assert not W.statewide_due(at(10), [("completed", at(10) - d.timedelta(minutes=10))])
    y = (ROOT / ".github" / "workflows" / "statewide.yml").read_text(encoding="utf-8")
    assert "secrets.IG_TOKEN_NEWS360TN" in y and "ANTHROPIC" not in y and (ROOT / "kit" / "logo_news360tn.png").exists()
    import posterdesign
    assert posterdesign.PAGES["news360tn"][1] == C["handle"]
