"""owner 2 Jan 2027: the news score of a page (research_free/typescore.py): many fine news types, each page learns from its own posts, the best score is chosen,
made and posted first, a power cut is always 100, suicide news only with the police in the report, what is not posted goes to the 4 PM mail in the order of the score.
The same file in all 7 repositories; names and places are invented."""
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import legal      # noqa: E402
import post      # noqa: E402
import topicmix      # noqa: E402
import typescore as ts      # noqa: E402

UTC, IST = dt.timezone.utc, ts.IST
NOW = dt.datetime(2027, 1, 2, 6, 0, tzinfo=UTC)
THEFT, MURDER, BURGLARY = "கடையில் பணம் திருட்டு", "முன்விரோதத்தில் இளைஞர் கொலை", "வீட்டின் பூட்டை உடைத்து நகை திருட்டு"
PLAIN = ["சாலை சீரமைக்கும் பணி தொடக்கம்", "கோவிலில் திருவிழா கோலாகலம்", "குடிநீர் குழாய் உடைப்பு", "இலவச மருத்துவ முகாம்", "புதிய பஸ் சேவை தொடக்கம்"]


def row(days, head, views, page="karur", kind="REELS", read=None):
    t = NOW - dt.timedelta(days=days)
    return {"page": page, "caption": head + "\n\nmore", "views": views, "t": t.isoformat(), "read": (read or NOW).isoformat(), "type": kind}


def hist(rows):
    return {str(i): r for i, r in enumerate(rows)}


def usual(n=200, page="karur", views=20000, span=60):
    """n ordinary news over the last days, all with the page's usual views"""
    return [row(3 + i * span / n, PLAIN[i % len(PLAIN)], views * (.9 + .05 * (i % 5)), page) for i in range(n)]


def far(kinds=None, n=900, words=None):
    return {"at": NOW.isoformat(), "pages": {"salem": {"n": n, "kinds": kinds or {}}}, "words": words or {}}


def rank_of(d, k):
    return d["kinds"][k]["rank"]


# ---------------------------------------------------------------- the types
@pytest.mark.parametrize("head, kind", [
    ("பூட்டிய வீட்டின் பூட்டை உடைத்து 20 பவுன் நகை திருட்டு", "house_burglary"), ("இருசக்கர வாகனம் திருடிய 2 பேர் கைது", "vehicle_theft"),
    ("நடந்து சென்ற மூதாட்டியிடம் 5 பவுன் செயின் பறிப்பு", "robbery"), ("கஞ்சா விற்ற 3 பேர் கைது", "ganja"), ("லாட்டரி சீட்டு விற்ற ஒருவர் கைது", "gambling"),
    ("ஏரியில் மூழ்கி 2 பேர் பலி", "drowning"), ("லாரி மோதி தொழிலாளி உயிரிழப்பு", "truck_accident"), ("மனைவியைக் கொன்ற கணவர் கைது", "family_murder"),
    ("முன்விரோதத்தில் இளைஞர் கொலை", "murder"), ("கிணற்றில் ஆண் சடலம் மீட்பு", "drowning"), ("நாளை மின்தடை செய்யப்படும் பகுதிகள்", "power_cut"),
    ("கனமழை: பள்ளிகளுக்கு நாளை விடுமுறை", "school_holiday"), ("தனியார் வேலைவாய்ப்பு முகாம் நாளை நடக்கிறது", "job_fair"),
    ("2027 ஜனவரி மாதத்திற்கான காஸ் சிலிண்டர் விலையில் மாற்றம் செய்யப்படவில்லை", "market_price"), ("காஸ் சிலிண்டர் வெடித்து வீடு சேதம்", "fire"),
    ("அடித்தளத்தில் ஈரத்தடுப்பு அவசியம் தவறினால் கருப்பு பூஞ்சை படரும்", "other"), ("கொண்டத்துக்காளியம்மன் கோவில் தீ மிதி விழா பூச்சாட்டுதலுடன் துவக்கம்", "temple_festival"),
    ("காய்ந்து கருகி வரும் நிலக்கடலை செடிகள்", "other"), ("போதை பொருள் விற்க முயன்றவர் கைது", "ganja"), ("டூவீலர்கள் மோதி விபத்து டாஸ்மாக் ஊழியர் பலி", "bike_accident"),
    ("வேப்பம் புண்ணாக்கு மூலம் கரையானை கட்டுப்படுத்தலாம்", "other"), ("மோகனூர் தாலுகாவில் கலெக்டர் மதுபாலன் வளர்ச்சித் திட்டப்பணிகளை ஆய்வு", "collector"),
    ("டூவீலரில் இருந்து விழுந்த வாலிபர் பலி", "bike_accident"), ("தந்தையை வெட்டிய மகன் மீது வழக்கு", "attempt_murder"), ("அதிகாலையில் கேக் வெட்டி புத்தாண்டு கொண்டாட்டம்", "festival_trade")])
def test_a_headline_gets_a_fine_type(head, kind):
    assert ts.kind(head) == kind


def test_there_are_many_types_and_each_has_a_group():
    ids = [k[0] for k in ts.KINDS]
    assert len(ids) == len(set(ids)) >= 80 and all(ts.GROUP[k] for k in ids) and "other" in ts.GROUP


@pytest.mark.parametrize("head", ["ஊதிய உயர்வு கோரி ஊழியர்கள் ஆர்ப்பாட்டம்", "கஞ்சாவுக்கு எதிரான விழிப்புணர்வு பேரணி", "மக்கள் குறைதீர் கூட்டம்", "குடிநீர் கேட்டு சாலை மறியல்"])
def test_protests_meetings_and_awareness_are_no_crime(head):
    k = ts.kind(head)
    assert k != "other" and not ts.GROUP[k].startswith("crime")


# ---------------------------------------------------------------- the score
def test_a_power_cut_is_always_100_and_first():
    d = ts.build("karur", hist(usual() + [row(5 + i, "நாளை மின்தடை பகுதிகள்", 900) for i in range(12)]), far(), NOW)
    assert d["kinds"]["power_cut"]["score"] == 100 and rank_of(d, "power_cut") == 1      # although its posts had few views
    r = ts.rate("நாளை மின்தடை செய்யப்படும் பகுதிகள்", data=d)
    assert r["score"] == 100 and r["order"] > max(ts.rate(h, data=d)["order"] for h in PLAIN + [THEFT, MURDER])


def test_a_type_that_starts_to_go_far_moves_up_by_itself():
    """the owner's example: theft had 40,000 views, then 99,000"""
    murder = [row(6 + 4 * i, MURDER, 60000) for i in range(12)]
    theft = [row(25 + 3 * i, THEFT, 40000) for i in range(12)]
    a = ts.build("karur", hist(usual() + murder + theft), far(), NOW)
    b = ts.build("karur", hist(usual() + murder + theft + [row(2 + i, THEFT, 99000) for i in range(10)]), far(), NOW)
    assert rank_of(a, "murder") < rank_of(a, "shop_theft") and rank_of(b, "shop_theft") < rank_of(b, "murder")
    assert b["kinds"]["shop_theft"]["score"] > a["kinds"]["shop_theft"]["score"] and b["kinds"]["shop_theft"]["views"] > a["kinds"]["shop_theft"]["views"]
    assert all(1 <= v["score"] <= 99 for k, v in b["kinds"].items() if k != "power_cut")


def test_one_viral_post_does_not_make_a_type():
    steady, rest = [row(3 + 3 * i, MURDER, 50000) for i in range(15)] + [row(5 + 4 * i, THEFT, 20000) for i in range(6)], far()
    a = ts.build("karur", hist(usual() + steady), rest, NOW)["kinds"]
    b = ts.build("karur", hist(usual() + steady + [row(4, THEFT, 900000)]), rest, NOW)["kinds"]      # 45 times the usual views
    assert a["shop_theft"]["score"] < b["shop_theft"]["score"] <= a["shop_theft"]["score"] + 9 and b["shop_theft"]["score"] < b["murder"]["score"]


def test_the_third_strong_post_moves_a_type_clearly():
    """a type with two posts a week that gets 2.7 times the views"""
    plain, before = own("road_bridge", [0.0] * 60, 1), lambda k: [{"t": NOW - dt.timedelta(days=1 + 3.5 * (k + i)), "kind": "theft", "y": 0.0} for i in range(12)]
    points = [ts.points(ts.effects(plain + own("theft", [1.0] * k, 3.5) + before(k), {}, NOW)["theft"][0]) for k in (0, 1, 2, 3, 6)]
    assert points[0] == 50 and points[1] <= 55 and points[3] >= 58 and points[4] >= 63 and points == sorted(points)
    viral = ts.points(ts.effects(plain + own("theft", [3.5], 3.5) + before(1), {}, NOW)["theft"][0])
    assert viral <= points[2]      # one viral post is less than two strong ones


def test_young_posts_and_posters_are_made_comparable():
    assert ts.grown(20) == .76 and ts.grown(45) == .88 and ts.grown(400) == 1 and .76 < ts.grown(30) < .88
    t = NOW - dt.timedelta(hours=45)
    young = {"page": "karur", "caption": THEFT, "views": 8800, "t": t.isoformat(), "read": NOW.isoformat(), "type": "REELS"}
    poster = row(10, THEFT, 5900, kind="FEED")
    assert [round(p["v"]) for p in ts.posts(hist([young, poster]), "karur", NOW)] == [10000, 10000]
    fresh = dict(young, t=(NOW - dt.timedelta(hours=5)).isoformat())
    assert ts.posts(hist([fresh]), "karur", NOW) == []      # too early to tell
    assert ts.posts(hist([row(5, "இன்றைய ராசி பலன்", 90000), row(5, THEFT, 100, page="salem")]), "karur", NOW) == []


def test_newer_posts_weigh_more():
    s = ts.sums([{"t": NOW, "kind": "theft", "y": 1.0}, {"t": NOW - dt.timedelta(days=ts.HALF_LIFE_D), "kind": "theft", "y": -1.0}], NOW)
    assert s["theft"] == [1.5, .5, 2]


# ---------------------------------------------------------------- every page has its own scoring
def own(kind, ys, step=3):
    return [{"t": NOW - dt.timedelta(days=1 + step * i), "kind": kind, "y": y} for i, y in enumerate(ys)]


def test_the_page_itself_decides_and_the_start_value_fades():
    """owner 2 Jan 2027: no common table; other pages are only a weak start of a type that has too few posts here"""
    assert ts.fade(0) == 1 and ts.fade(ts.FADE_N) == ts.fade(ts.FADE_N + 50) == 0 and ts.fade(5) > ts.fade(20) > 0
    loud, calm = {"murder": [80.0, 120.0, 90], "theft": [50.0, 0.0, 60]}, {"murder": [80.0, -120.0, 90], "theft": [50.0, 0.0, 60]}      # very far / hardly watched on the other pages
    plain = own("road_bridge", [0.0] * 60, 1)
    gap = lambda n: ts.effects(plain + own("murder", [0.0] * n), loud, NOW)["murder"][0] - ts.effects(plain + own("murder", [0.0] * n), calm, NOW)["murder"][0]      # noqa: E731
    gaps = [gap(n) for n in (0, 3, 6, 12, ts.FADE_N)]
    assert gaps == sorted(gaps, reverse=True) and gaps[0] > .5 and gaps[2] < .25 * gaps[0] and abs(gaps[-1]) < .05
    s = ts.own_sums(own("murder", [1.0] * 5, 1), NOW, lambda p: p["kind"])["murder"]
    assert s[0] / (s[0] + ts.K_OWN) > .5 and ts.effects(plain + own("murder", [0.0] * 5, 1), loud, NOW)["murder"][2] > .75      # a handful of fresh posts leads


def test_a_thin_type_takes_the_score_of_its_group_on_this_page():
    rows = own("road_bridge", [0.0] * 60, 1) + own("house_burglary", [1.0] * 12) + own("robbery", [0.0] * 2)
    e = ts.effects(rows, {}, NOW)
    assert e["robbery"][0] == e["livestock_theft"][0] > .3 and e["robbery"][1] == 2      # two posts are not enough for a score of its own
    d = ts.build("karur", hist(usual() + [row(2 + 3 * i, BURGLARY, 60000) for i in range(12)]), far(), NOW)
    assert "rank" in d["kinds"]["house_burglary"] and "rank" not in d["kinds"]["livestock_theft"]
    text = ts.table(d)
    assert text.index("வீட்டில் திருட்டு") < text.index("Start values:") < text.index("ஆடு, மாடு திருட்டு")


def test_two_pages_with_other_viewers_get_other_tables():
    a = ts.build("karur", hist(usual() + [row(2 + i, MURDER, 70000) for i in range(30)] + [row(2 + i, THEFT, 9000) for i in range(30)]), far(), NOW)
    b = ts.build("karur", hist(usual() + [row(2 + i, MURDER, 9000) for i in range(30)] + [row(2 + i, THEFT, 70000) for i in range(30)]), far(), NOW)
    assert rank_of(a, "murder") < rank_of(a, "shop_theft") and rank_of(b, "shop_theft") < rank_of(b, "murder")


@pytest.fixture
def live(monkeypatch, tmp_path):
    monkeypatch.delenv("SHARED_SCORE_OFF", raising=False)
    monkeypatch.setattr(ts, "DIR", tmp_path)
    monkeypatch.setattr(ts, "OWN", tmp_path / "history.json")
    monkeypatch.setattr(ts, "_off", lambda: set())
    ts._DATA.clear()
    yield tmp_path
    ts._DATA.clear()


def others(repo):
    page = ts.REPOS[repo]
    return hist(usual(150, page) + [row(3 + i, MURDER, 50000, page) for i in range(20)])


def test_the_insights_run_writes_a_table_for_every_page(live):
    rows = usual() + [row(2 + i, THEFT, 60000) for i in range(20)] + usual(100, "velur") + [row(2 + 3 * i, MURDER, 70000, "velur") for i in range(20)] + [row(3 + 3 * i, THEFT, 15000, "velur") for i in range(20)]
    (live / "history.json").write_text(json.dumps(hist(rows)), encoding="utf-8")
    assert ts.update(NOW, others, {}) is True
    a, b = (json.loads((live / f"type_score_{p}.json").read_text(encoding="utf-8")) for p in ("karur", "velur"))
    assert (a["page"], b["page"]) == ("karur", "velur") and a["words"] is not None and "words" not in b
    assert a["kinds"]["shop_theft"]["score"] > a["kinds"]["murder"]["score"] and b["kinds"]["murder"]["score"] > b["kinds"]["shop_theft"]["score"]
    assert rank_of(a, "shop_theft") == 2 and rank_of(b, "murder") == 2
    text = (live / "type_score_karur.md").read_text(encoding="utf-8")
    lines = [x for x in text.split("\n") if re.match(r"\| \d+ \|", x)]
    assert lines[0].startswith("| 1 | மின்தடை | 100 |") and [int(x.split("|")[1]) for x in lines] == list(range(1, len(lines) + 1)) and len(lines) < 20 < 80 < text.count("\n| ")
    assert "Start values" in text and "Typical views" in text and "Posts here" in text

    def gone(repo):
        raise OSError("no net")
    before = a["others"]
    assert ts.update(NOW + dt.timedelta(hours=14), gone, {}) is True      # the other pages could not be read: their last values stay, the page's own are counted new
    c = json.loads((live / "type_score_karur.json").read_text(encoding="utf-8"))
    assert c["others"]["pages"].keys() == before["pages"].keys() and c["updated"] > a["updated"]


def test_too_little_data_keeps_the_last_file(live):
    (live / "history.json").write_text(json.dumps(hist([row(5, THEFT, 100)])), encoding="utf-8")
    assert ts.update(NOW, lambda repo: {}, {}) is False and not list(live.glob("type_score_*"))


def test_an_old_or_missing_table_is_not_used(live, monkeypatch):
    d = ts.build("karur", hist(usual()), far(), NOW)
    assert ts.usable(d, NOW + dt.timedelta(days=ts.STALE_D - 1)) and not ts.usable(d, NOW + dt.timedelta(days=ts.STALE_D + 1)) and not ts.usable({}, NOW)
    assert ts.load() == {} and ts.on() is False and ts.rate(THEFT) is None and ts.bar() == 0      # no file: the earlier score is used
    monkeypatch.setattr(ts, "_now", lambda: NOW)
    ts._save(d)
    ts._DATA.clear()
    assert ts.on() is True and ts.rate(THEFT)["kind"] == "shop_theft"
    ts._DATA.clear()
    monkeypatch.setenv("SHARED_SCORE_OFF", "1")
    assert ts.on() is False


# ---------------------------------------------------------------- new types by themselves
def own_rows(heads_views):
    return ts.posts(hist([row(d, h, v) for d, h, v in heads_views]), "karur", NOW)


def test_news_that_fits_no_type_becomes_one_when_it_keeps_coming():
    """owner 2 Jan 2027: a new kind of news gets a type and a score by itself"""
    balloon = [(3 + 4 * i, f"பலூன்காட்சி எண்{i % 2} கண்டுகளிப்பு", 50000) for i in range(9)]
    assert all(ts.kind(h) == "other" for _, h, _ in balloon)
    base = [(3 + i * .3, PLAIN[i % 5], 20000) for i in range(190)]
    d = ts.build("karur", hist([row(*x) for x in base + balloon]), far(), NOW)
    m = [x for x in d["more"] if x["of"] == "other"]
    assert len(m) == 1 and m[0]["id"] in d["kinds"] and d["kinds"][m[0]["id"]]["n"] == 9 and d["kinds"][m[0]["id"]]["score"] > 55
    assert "(NEW, found 2027-01-02)" in ts.table(d) and ts.rate("பலூன்காட்சி நாளை", data=d)["kind"] == m[0]["id"]
    few = ts.build("karur", hist([row(*x) for x in base + balloon[:3]]), far(), NOW)
    assert not few["more"] and any("பலூன்" in w for w in few["unsorted"]) and "fits no type yet" in ts.table(few)      # kept as unsorted with its words


def test_news_found_but_not_posted_also_counts_for_a_new_type():
    base = [(3 + i * .3, PLAIN[i % 5], 20000) for i in range(190)] + [(3 + 4 * i, "பலூன்காட்சி கண்டுகளிப்பு", 30000) for i in range(4)]
    loose = {str(i): {"t": f"பலூன்காட்சி களம்{'அஆஇஈஉஊ'[i]}", "at": f"2026-12-{20 + i}T10:00:00+05:30"} for i in range(6)}
    d = ts.build("karur", hist([row(*x) for x in base]), far(), NOW, found=loose)
    assert [x["of"] for x in d["more"]] == ["other"] and len(d["loose"]) == 6
    assert not ts.build("karur", hist([row(*x) for x in base]), far(), NOW)["more"]


def test_a_big_type_is_split_where_its_posts_are_watched_differently():
    gold = [(2 + 3 * i, "பூட்டிய வீட்டில் வைரமாலை திருட்டு", 70000 + 900 * i) for i in range(14)]
    rest = [(3 + 3 * i, "பூட்டிய வீட்டில் பாத்திரம் திருட்டு", 20000 + 700 * i) for i in range(14)]
    base = [(3 + i * .3, PLAIN[i % 5], 20000) for i in range(190)]
    rows = own_rows(base + gold + rest)
    more = ts.grow(rows, NOW)
    assert [m["of"] for m in more] == ["house_burglary"]
    same = own_rows(base + gold + [(d, h, 70000 + 800 * (i % 5)) for i, (d, h, _) in enumerate(rest)])
    assert ts.grow(same, NOW) == []      # the same views: no reason to split


def test_places_fillers_and_one_off_news_make_no_type_and_there_is_a_limit():
    place = [(3 + 4 * i, "கரூரில் கண்டுகளிப்பு அருகே", 20000) for i in range(9)]
    with mock.patch.object(ts, "_place", lambda w: w.startswith("கரூர") or w.startswith("கண்டுக")):
        assert ts.grow(own_rows(place), NOW) == []
    assert ts.FILLER.search("அருகே") and ts.FILLER.search("விசாரணை")
    syll = "கசதபமயரலவநளழ"
    many = [(3 + 3 * j, f"{a}ட்டுப்பூ{a}", 20000) for a in syll[:14] for j in range(9)]
    with mock.patch.object(ts, "_place", lambda w: False), mock.patch.object(ts, "kind", lambda h, more=(): "other"):
        assert len(ts.grow(own_rows(many), NOW)) <= ts.NEW_MAX


# ---------------------------------------------------------------- the headline and the bar
def test_the_headline_moves_the_score_only_a_little():
    d = {"updated": NOW.isoformat(), "kinds": {"murder": {"score": 70}, "other": {"score": 40}}, "words": {"முன்வி": 9.0, "இளைஞர்"[:6]: -.1}, "bar": 50}
    r = ts.rate(MURDER, data=d)
    assert r["type"] == 70 and r["head"] == ts.HEAD_MAX and r["score"] == 85
    assert ts.rate("", data=d) is None and ts.bar(d) == 50


def test_the_bar_follows_the_last_two_weeks():
    today = "2027-01-02"
    good = {f"2026-12-{d}": [80] * 10 + [60] * 10 for d in range(20, 32)}
    assert ts._bar({}, today) == ts.BAR_LOW and ts._bar(good, today) == ts.BAR_HIGH
    assert ts._bar({k: [45] * 20 for k in good}, today) == 45
    assert ts._bar({k: v[:9] for k, v in good.items()}, today) == ts.BAR_LOW      # too few news: nearly everything may go
    f = {str(i): {"t": h, "at": "2026-12-30T08:00:00+05:30"} for i, h in enumerate([THEFT, THEFT, "நாளை மின்தடை பகுதிகள்", MURDER])}
    d = ts.build("karur", hist(usual()), far(), NOW)
    assert len(ts.found_days(f, d)["2026-12-30"]) == 2      # one event once, a power cut needs no place


# ---------------------------------------------------------------- the choice
TABLE = {"updated": NOW.isoformat(), "page": "x", "bar": 40, "words": {}, "more": [],
         "kinds": {k: {"score": s} for k, s in {"murder": 90, "house_burglary": 85, "ganja": 80, "gambling": 75, "robbery": 70, "bus_accident": 68, "truck_accident": 67, "bike_accident": 66, "drowning": 65, "road_bridge": 45, "other": 35, "suicide": 60}.items()}}
CRIMES = ["முன்விரோதத்தில் இளைஞர் கொலை", "பூட்டிய வீட்டின் பூட்டை உடைத்து 20 பவுன் நகை திருட்டு", "கஞ்சா விற்ற 3 பேர் கைது", "லாட்டரி சீட்டு விற்ற ஒருவர் கைது",
          "நடந்து சென்ற மூதாட்டியிடம் 5 பவுன் செயின் பறிப்பு"]


@pytest.fixture
def scored(monkeypatch):
    monkeypatch.setattr(ts, "load", lambda: TABLE)


def picked(monkeypatch, tmp_path, heads, hour=13, used=0, texts=None):
    """(the headlines that the round of this hour writes, {headline: what the 4 PM mail gets}) with the 15-a-day plan"""
    import daylist
    import dayplan
    import pick
    monkeypatch.setattr(dayplan, "plan", lambda: {"day_max": 15, "round_top": "0=5,20=10"})
    monkeypatch.setattr(dayplan, "taken", lambda *a: used)
    monkeypatch.setattr(pick, "ROUND_TOP", "0=5,20=10")
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path / "posted")
    at = dt.datetime(2027, 1, 5, hour, 0, tzinfo=pick.IST)

    def art(i, t, hours=1, **k):
        u = f"https://www.dinamalar.com/news/{i}"
        return dict({"id": pick.pid(u), "url": u, "title": t, "summary": "s", "source": "தினமலர்", "category": "பொது", "score": 5, "power_cut": False,
                     "published": (at - dt.timedelta(hours=hours)).isoformat(), "leftover": False, "police": False}, **k)
    import samenews
    items = [art(i, t, power_cut="மின்தடை" in t, event=samenews.marks(t, (texts or {}).get(t, ""))) for i, t in enumerate(heads)]
    f = tmp_path / f"day_list_{hour}.json"
    daylist.add(items, f, at)
    st = {"last_end": "", "pool": {x["id"]: x for x in items}, "rounds": {at.strftime("%Y-%m-%d_%H"): {
        "window": [(at - dt.timedelta(hours=4)).isoformat(), at.isoformat()], "ids": [x["id"] for x in items], "sent": False, "deadline": at.isoformat(), "decided": None, "written": []}}}
    for k, v in {"STATE": tmp_path / "s.json", "URLS": tmp_path / "u.txt", "DRY": False, "EMAIL": False, "INSIGHT_RANK": True}.items():
        monkeypatch.setattr(pick, k, v)
    monkeypatch.setattr(ts, "FOUND", f)
    monkeypatch.setattr(pick, "bridge_post", lambda *a, **k: {"ok": True})
    monkeypatch.setattr(pick, "bridge_get", lambda *a, **k: {"ok": True, "rows": []})
    monkeypatch.setattr(pick, "now", lambda: at)
    pick.save_state(st)
    pick.cmd_decide()
    urls = [u for u in (tmp_path / "u.txt").read_text().split("\n") if u]
    return [heads[int(u.rsplit("/", 1)[1])] for u in urls], {v["t"]: v for v in json.loads(f.read_text(encoding="utf-8")).values()}


PICK = pytest.mark.skipif(not (ROOT / "research_free" / "pick.py").exists(), reason="the Namakkal page chooses in collect.py")
HEADS = ["சாலை சீரமைக்கும் பணி தொடக்கம்", "புதிய செய்தி ஒன்று"] + CRIMES + ["நாளை மின்தடை செய்யப்படும் பகுதிகள்", "விஷம் குடித்து தொழிலாளி தற்கொலை"]


@PICK
def test_the_best_scores_are_picked_first_without_a_crime_limit(scored, monkeypatch, tmp_path):
    heads = HEADS
    got, d = picked(monkeypatch, tmp_path, heads, used=1)
    assert got == [heads[7]] + CRIMES      # the power cut, then five crime news in the order of their score
    assert d["புதிய செய்தி ஒன்று"]["w"] == "bar" and d[heads[-1]]["w"].startswith("suicide") and "w" not in d[CRIMES[0]]
    assert d[CRIMES[0]]["sc"] == 90 and d[CRIMES[0]]["n"] == ts.name("murder") and d[heads[0]]["w"] == "places"


@PICK
def test_the_free_places_of_the_evening_go_to_the_next_best_news(scored, monkeypatch, tmp_path):
    """owner 2 Jan 2027: 15 news a day when there are so many; a news that breaks a rule never fills a place"""
    low = [f"புதிய செய்தி {a}{a}{a}{a} வகை" for a in "கசதபமவ"] + ["புதிய செய்தி இரண்டு"]
    assert picked(monkeypatch, tmp_path, HEADS[:2] + low, hour=13)[0] == HEADS[:1]      # by day only what reaches the bar
    got, d = picked(monkeypatch, tmp_path, HEADS + low + ["தவெக சார்பில் நலத்திட்ட உதவி வழங்கல்"], hour=20, used=6)
    assert got[1:7] == CRIMES + HEADS[:1] and len(got) == 1 + 10 and set(got[7:]) <= set(low + HEADS[1:2])      # 15 - 6 = 9 places and one more for a refused draft
    assert not {HEADS[-1], "தவெக சார்பில் நலத்திட்ட உதவி வழங்கல்"} & set(got) and sum(1 for v in d.values() if v.get("w") == "bar") == 4


PAIRS = [("ஆத்தூர் அருகே லாரி மீது பஸ் மோதி விபத்து: 9 பேர் படுகாயம்", "ஆத்தூர் அருகே லாரி மீது பேருந்து மோதி விபத்து: 7 பெண்கள் காயம்"),
         ("வாழப்பாடி அருகே பைக்குகள் மோதி விபத்து: புத்தாண்டு கேக் வாங்கித் திரும்பிய 2 வாலிபர்கள் பலி",
          "ஆத்தூர் அருகே புத்தாண்டு கொண்டாட்டத்தின் போது சோகம்: 2 மோட்டார் சைக்கிள்கள் மோதி 2 பேர் உயிரிழப்பு")]


@pytest.fixture
def places(monkeypatch):
    import allnews
    monkeypatch.setattr(allnews, "places_in", lambda t: {p for p in ("ஆத்தூர்", "வாழப்பாடி", "ஓமலூர்") if p[:-1] in t})


def test_two_papers_tell_one_event(places):
    """Salem 1 and 2 January: RN-1218 / RN-1221 and RN-1232 / RN-1233"""
    import samenews as sn
    ev = lambda t, text="": {"t": t, "e": sn.marks(t, text)}      # noqa: E731
    for a, b in PAIRS:
        assert sn.same(ev(a), ev(b)) and sn.told(ev(b), [("RN-1", ev(a), NOW)], NOW).startswith("the same event as RN-1")
    for a in PAIRS[0]:
        assert not any(sn.same(ev(a), ev(b)) for b in PAIRS[1])
    x, y = ev("விபத்தில் 2 பேர் பலி", "எதிரே வந்த குமரன் (28), முருகன் (26) ஆகியோர் உயிரிழந்தனர்."), ev("கேக் வாங்கச் சென்றபோது சோகம்", "குமரன், 28, மற்றும் முருகன், 26, பலியாகினர்.")
    assert sn.same(x, y) == "the same people" and "குமரன்" not in json.dumps(x, ensure_ascii=False)      # only hashes are kept, never a name
    assert not sn.same(ev("ஆத்தூர் அருகே லாரி மோதி ஒருவர் பலி"), ev("ஓமலூர் அருகே லாரி மோதி ஒருவர் பலி"))
    assert not sn.same(ev("ஆத்தூரில் கோவில் திருவிழா"), ev("ஆத்தூரில் கோவில் தேரோட்டம்"))


def test_a_new_development_is_a_news_of_its_own(places):
    import samenews as sn
    old, new = ({"t": t, "e": {"k": "murder", "f": ["a1", "b2"]}} for t in ("முன்விரோதத்தில் இளைஞர் கொலை", "இளைஞர் கொலை வழக்கில் 2 பேர் கைது"))
    assert sn.told(new, [("RN-1", old, NOW - dt.timedelta(hours=2))], NOW) and not sn.told(new, [("RN-1", old, NOW - dt.timedelta(hours=20))], NOW)
    assert not sn.told(old, [("RN-1", old, NOW - dt.timedelta(days=3))], NOW)


@PICK
def test_one_event_is_picked_once(scored, places, monkeypatch, tmp_path):
    (tmp_path / "posted").mkdir()
    at = dt.datetime(2027, 1, 5, 9, 0, tzinfo=IST)
    (tmp_path / "posted" / f"20270105-033000-{post.PAGE}-RN-7.json").write_text(json.dumps({"page": post.PAGE, "story": "RN-7", "headline": PAIRS[0][0], "at": at.isoformat(), "source": "https://a.in/1"}), encoding="utf-8")
    got, d = picked(monkeypatch, tmp_path, [PAIRS[0][1], *PAIRS[1], CRIMES[0]])
    assert CRIMES[0] in got and len(set(got) & set(PAIRS[1])) == 1 and PAIRS[0][1] not in got      # one report of the night's accident, none of the posted one
    assert d[PAIRS[0][1]]["w"] == "twice"


def test_one_event_is_posted_once(places, monkeypatch, tmp_path):
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    at = dt.datetime.now(UTC) - dt.timedelta(hours=5)
    for i, (a, b) in enumerate(PAIRS):
        (tmp_path / f"{at:%Y%m%d-%H%M%S}-{post.PAGE}-RN-{i}.json").write_text(json.dumps({"page": post.PAGE, "story": f"RN-{i}", "headline": a, "at": at.isoformat(), "source": ""}), encoding="utf-8")
        assert post.told_before({"story_id": "RN-9", "headline_ta": b}).startswith(f"the same event as RN-{i}") and post.told_before({"story_id": f"RN-{i}", "headline_ta": a}) == ""
        assert post.same_news_this_run({"story_id": "RN-1", "headline_ta": a}, {"story_id": "RN-2", "headline_ta": b})
    assert post.told_before({"story_id": "RN-9", "headline_ta": "ஓமலூர் அருகே கார் மோதி மூதாட்டி பலி"}) == ""
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    assert 'return "duplicate: " + why' in src


@pytest.mark.skipif((ROOT / "research_free" / "pick.py").exists(), reason="the other pages choose in pick.py")
def test_the_best_scores_are_written_first_without_a_crime_limit(scored):
    import collect
    n = [{"title": t, "snippet": "", "published": dt.datetime.now(collect.IST).isoformat(), "mentions": 1} for t in CRIMES + ["சாலை சீரமைக்கும் பணி தொடக்கம்"]]
    s = [collect.score(x) for x in n]
    assert s == sorted(s, reverse=True)
    old = dict(n[0], published=(dt.datetime.now(collect.IST) - dt.timedelta(hours=9)).isoformat())
    assert collect.score(old) < collect.score(n[0]) and collect.score(n[0]) - collect.score(old) <= 7.5
    assert collect.below_bar({"title": "புதிய செய்தி ஒன்று"}) and not collect.below_bar(n[0]) and not collect.below_bar({"title": "நாளை மின்தடை பகுதிகள்"})
    assert collect.why_left("not written: below the page's bar") == "bar" and collect.why_left("not written: politics (dropped)") == "politics"
    assert collect.why_left("filed RN-1") == "" and collect.why_left("queued") == "places" and collect.why_left("suicide - x").startswith("suicide")


def test_no_crime_limit_and_no_topic_shares_in_the_settings():
    c = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
    assert "crime_max" not in c["news_poster"] and c["news_poster"]["day_max"] == 15 and c["type_score"]["on"] is True
    import dayplan
    plan = {"day_max": 15}
    news = [{"title": t} for t in CRIMES]
    assert dayplan.hold_crime(news, dayplan.crime_left(plan, 9)) == (news, [])


def test_the_queue_is_tried_in_the_order_of_the_score(scored, monkeypatch):
    now = dt.datetime.now(post.IST)
    rows = [{"story_id": f"RN-{now:%Y%m%d}-120000-0{i}", "headline_ta": h, "headline_en": "", "post_to": "", "post_date": f"{now:%Y-%m-%d}"}
            for i, h in enumerate(["சாலை சீரமைக்கும் பணி தொடக்கம்", CRIMES[2], CRIMES[0], "நாளை மின்தடை பகுதிகள்"])]
    s = [post._plan_score(r) for r in rows[:3]]
    assert s[2] > s[1] > s[0]
    assert post.type_score_on() and post.goes_first(rows[3]) and not post.goes_first(rows[2])      # only a power cut (and the owner's own news) goes before the order


# ---------------------------------------------------------------- suicide news only with the police in the report
TOLD = ["நகர போலீசார் வழக்குப்பதிவு செய்து விசாரித்து வருகின்றனர்.", "தகவல் அறிந்து வந்த போலீசார் உடலை மீட்டனர்.", "இதுகுறித்து போலீசார் விசாரணை நடத்தி வருகின்றனர்."]
SUICIDE = "கடன் தொல்லையால் தொழிலாளி தற்கொலை"


@pytest.mark.parametrize("line", TOLD)
def test_the_police_are_told_of(line):
    assert legal.police_told(f"{SUICIDE}. தொழிலாளி வீட்டில் இறந்து கிடந்தார். {line}")


def test_without_the_police_it_is_not_taken():
    assert not legal.police_told(f"{SUICIDE}. தொழிலாளி வீட்டில் இறந்து கிடந்தார். குடும்பத்தினர் சோகத்தில் உள்ளனர்.")
    if (ROOT / "research_free" / "pick.py").exists():
        import pick
        assert pick.auto_ok({"title": SUICIDE, "police": False}).startswith("suicide") and pick.auto_ok({"title": SUICIDE, "police": True, "url": ""}) == ""
    else:
        import collect
        assert collect.never_written(SUICIDE, "குடும்பத்தினர் சோகத்தில் உள்ளனர்.").startswith("suicide") and collect.never_written(SUICIDE, TOLD[0]) == ""


def test_a_suicide_news_stays_neutral_and_off_facebook():
    d = {"tamil_headline": SUICIDE, "headline_ta": SUICIDE, "reel_script": "தொழிலாளி உயிரிழந்தார். போலீசார் விசாரித்து வருகின்றனர்.", "caption": "தொழிலாளி உயிரிழப்பு"}
    legal.neutral_suicide(d)
    assert "தற்கொலை" not in d["tamil_headline"] and "உயிரிழப்பு" in d["tamil_headline"]
    legal.add_helpline(d, SUICIDE, TOLD[0])
    assert d["caption"].count(legal.SUICIDE_HELP_TA) == 1 and "14416" in legal.SUICIDE_HELP_TA
    import calmnews
    assert calmnews.sensitive(d["tamil_headline"] + "\n\n" + d["caption"]) and calmnews.sensitive(SUICIDE)


# ---------------------------------------------------------------- the 4 PM mail (sent from the Namakkal repository for all pages)
@pytest.mark.skipif(not (ROOT / "poster" / "evening.py").exists(), reason="the mails are sent from the Namakkal repository")
def test_the_mail_has_type_score_and_reason_in_the_order_of_the_score(monkeypatch):
    import evening
    now = dt.datetime(2027, 1, 5, 16, 1, tzinfo=IST)
    table = dict(TABLE, updated=dt.datetime.now(UTC).isoformat())
    news = [("சாலை சீரமைக்கும் பணி தொடக்கம்", "places"), (CRIMES[0], "places"), ("புதிய செய்தி ஒன்று", "bar"), (SUICIDE, "suicide - the article tells nothing of the police"),
            ("தவெக சார்பில் நலத்திட்ட உதவி வழங்கல்", "politics")]
    found = {str(i): {"t": t, "u": f"https://a.in/{i}", "s": "Dinamani", "at": "2027-01-05T10:00:00+05:30", "w": w} for i, (t, w) in enumerate(news)}
    seen = []

    def read(repo, path, empty):
        seen.append(path)
        return table if "type_score_" in path else found
    monkeypatch.setattr(evening, "_json", read)
    monkeypatch.setattr(evening, "filed_rows", lambda *a: [])
    monkeypatch.setattr(evening.pr, "posted_records", lambda *a: ([], []))
    monkeypatch.setattr(topicmix, "cfg", lambda: dict(topicmix.DEFAULTS))
    d = evening.day_of("salem360-autopost", "salem", *evening.window(now))
    assert "poster/insights/type_score_salem.json" in seen      # the page's own table
    assert [v["t"] for v in d["left"]][:3] == [CRIMES[0], SUICIDE, news[0][0]] and d["left"][0]["points"] == 90
    by = {v["t"]: v for v in d["left"]}
    assert by["புதிய செய்தி ஒன்று"]["why"] == "மதிப்பெண் குறைவு" and by[CRIMES[0]]["why"] == "இன்றைய இடங்கள் முடிந்தன" and "போலீஸ்" in by[SUICIDE]["why"]
    assert by[news[4][0]]["care"] == topicmix.WARN and by[news[4][0]]["why"] == "அரசியல் செய்தி"
    _, text, body = evening.email("salem", d, evening.window(now)[1])
    doc = evening.document("salem", "salem360-autopost", d, evening.window(now)[1])
    for page in (text, doc):
        assert f"[{ts.name('murder')} 90] {CRIMES[0]}" in page and "மதிப்பெண் குறைவு" in page and "முடக்கலாம்" in page
    assert ts.name("murder") in body and "https://a.in/1" in body


def test_the_reasons_are_noted_beside_the_found_news(scored, tmp_path):
    import daylist
    f, at = tmp_path / "d.json", dt.datetime(2027, 1, 5, 9, 0, tzinfo=IST)
    it = {"url": "https://a.in/1", "title": CRIMES[0], "source": "Dinamani"}
    daylist.add([it], f, at)
    assert ts.note([dict(it, why="bar"), {"url": "https://a.in/2", "title": "x", "why": "bar"}], f)
    v = next(iter(json.loads(f.read_text(encoding="utf-8")).values()))
    assert (v["k"], v["sc"], v["w"]) == ("murder", 90, "bar")
    ts.note([dict(it, why="")], f)
    assert "w" not in next(iter(json.loads(f.read_text(encoding="utf-8")).values()))


def test_the_insights_run_saves_the_table():
    src = (ROOT / "poster" / "insights.py").read_text(encoding="utf-8")
    assert "typescore.update()" in src and os.environ.get("SHARED_SCORE_OFF") == "1"      # the tests never download or write the real file
    assert ts.update(NOW) is False


def test_a_cake_that_is_cut_is_no_stabbing():
    assert "வெட்டி" not in ts.words("அதிகாலையில் கேக் வெட்டிய எஸ்.பி.,") and "வெட்டி" in ts.words("தந்தையை வெட்டிய மகன் மீது வழக்கு")
