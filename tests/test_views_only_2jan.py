"""owner 2 Jan 2027: only the views give a news its points. What goes far NOW lifts the next news of the kind at once (typescore.heat), the views of the last 3 days are read
before every round with very few Instagram calls (poster/freshviews.py), no kind of news has a bonus, a share or places of its own.
The same file in all 7 repositories; names and places are invented."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import freshviews as fv      # noqa: E402
import insights      # noqa: E402
import learned      # noqa: E402
import topicmix      # noqa: E402
import typescore as ts      # noqa: E402

UTC = dt.timezone.utc
NOW = dt.datetime(2027, 1, 2, 6, 0, tzinfo=UTC)
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
THEFT, DOG, MURDER = "கடையில் பணம் திருட்டு", "தெரு நாய் கடித்து 3 பேர் காயம்", "முன்விரோதத்தில் இளைஞர் கொலை"
PLAIN = ["சாலை சீரமைக்கும் பணி தொடக்கம்", "கோவிலில் திருவிழா கோலாகலம்", "குடிநீர் குழாய் உடைப்பு", "இலவச மருத்துவ முகாம்", "புதிய பஸ் சேவை தொடக்கம்"]
USUAL = 20000


def row(hours, head, times, page="karur", kind="REELS", read=NOW):
    """a post that is `hours` old at NOW and has `times` the usual views at that age"""
    t = NOW - dt.timedelta(hours=hours)
    age = (read - t).total_seconds() / 3600
    return {"page": page, "caption": head + "\n\nmore", "views": USUAL * times * ts.grown(age), "t": t.isoformat(), "read": read.isoformat(), "type": kind}


def hist(*fresh, old=()):
    rows = [row(24 * (4 + i * .25), PLAIN[i % 5], 1.0) for i in range(200)] + [row(24 * (5 + 2 * i), THEFT, 1.0) for i in range(20)]
    return {str(i): r for i, r in enumerate(rows + list(old) + list(fresh))}


FAR = {"at": NOW.isoformat(), "pages": {"salem": {"n": 900, "kinds": {}}}, "words": {}}


def table(*fresh, now=NOW, **k):
    return ts.build("karur", hist(*fresh, **k), FAR, now)


def lift(d, k):
    return (d["kinds"].get(k, {}).get("now") or {}).get("lift", 0)


# ---------------------------------------------------------------- what goes far now
def test_one_viral_post_lifts_its_kind_at_once():
    k = ts.kind(THEFT)
    quiet, hot, hotter = table(), table(row(8, THEFT, 3.2)), table(row(8, THEFT, 5))
    assert lift(quiet, k) == 0 and 14 <= lift(hot, k) <= 21 < lift(hotter, k) <= 30
    assert hot["kinds"][k]["score"] == hot["kinds"][k]["long"] + lift(hot, k) and hot["kinds"][k]["long"] == quiet["kinds"][k]["score"]      # the long score stays what it is
    assert hot["kinds"][k]["rank"] <= 2 and ts.is_hot(hot["kinds"][k])      # right behind the power cut
    assert hot["kinds"]["power_cut"]["score"] == 100 and hot["kinds"]["power_cut"]["rank"] == 1


def test_the_second_viral_post_lifts_more():
    k = ts.kind(THEFT)
    assert lift(table(row(8, THEFT, 3.2), row(14, THEFT, 3.2)), k) >= lift(table(row(8, THEFT, 3.2)), k) + 3


def test_it_fades_in_days_and_a_weak_next_post_ends_it():
    k, last = ts.kind(THEFT), 99
    for h in (8, 24, 40, 60):
        now = lift(table(row(h, THEFT, 3.2)), k)
        assert now < last, h
        last = now
    assert lift(table(row(74, THEFT, 3.2)), k) == 0      # the fourth day: only the long score knows it
    assert lift(table(row(20, THEFT, 3.2), row(6, THEFT, .5), row(5, THEFT, .4)), k) <= 2


def test_a_kind_whose_last_posts_stay_weak_sinks_at_once():
    k = ts.kind(THEFT)
    one, two = table(row(8, THEFT, .3)), table(row(8, THEFT, .3), row(20, THEFT, .3))
    assert lift(one, k) == 0 and lift(two, k) <= -10      # one weak post is no proof
    assert two["kinds"][k]["score"] < two["kinds"][k]["long"]


def test_a_kind_the_page_never_had_is_lifted_too():
    d = table(row(8, DOG, 5))
    k = ts.kind(DOG)
    assert k != "other" and d["kinds"][k]["n"] <= 1 and lift(d, k) >= 15 and d["kinds"][k].get("rank")
    assert ts.rate("தெரு நாய்கள் கடித்து சிறுவர்கள் காயம்", "", d)["score"] >= ts.bar(d)


def test_a_viral_news_of_no_type_lifts_the_next_one_with_its_words(monkeypatch):
    monkeypatch.setattr(ts, "_now", lambda: NOW)
    head = "வானில் தோன்றிய மர்ம ஒளி வளையம்"
    assert ts.kind(head) == "other"
    d = table(row(8, head, 5))
    assert len(d["like"]) == 1
    near, far_ = ts.rate("வானில் மீண்டும் மர்ம ஒளி", "", d), ts.rate("மழலையர் மகிழ்ச்சி", "", d)
    assert near["now"] >= 15 and near["score"] > far_["score"] + 10 and far_["now"] == 0
    assert not table(row(8, head, 5), row(5, head, .3))["like"] or ts.rate("வானில் மீண்டும் மர்ம ஒளி", "", table(row(8, head, 5), row(5, head, .3)))["now"] < near["now"] / 2


def test_only_this_pages_own_posts_and_only_measured_ones_count():
    k = ts.kind(THEFT)
    assert lift(table(row(8, THEFT, 5, page="salem")), k) == 0
    assert lift(table(row(2, THEFT, 5)), k) == 0      # two hours old: too early to say


def test_old_numbers_lift_nothing(monkeypatch):
    d = table(row(8, THEFT, 5))
    monkeypatch.setattr(ts, "_now", lambda: NOW)
    hot = ts.rate(THEFT, "", d)
    monkeypatch.setattr(ts, "_now", lambda: NOW + dt.timedelta(hours=ts.HOT_STALE_H + 1))
    cold = ts.rate(THEFT, "", d)
    assert hot["now"] > 20 and "வைரல்" in hot["name"] and cold["now"] == 0 and cold["type"] == d["kinds"][ts.kind(THEFT)]["long"]


def test_the_table_says_what_is_hot_and_why():
    md = ts.table(table(row(8, THEFT, 5)))
    line = next(x for x in md.split("\n") if "🔥" in x)
    assert re.search(r"\| 🔥 \+\d+ \(1 post with 5 times the usual views\) \|", line) and "Times the usual views" in md and "Hot now" in md


# ---------------------------------------------------------------- only the views, no kind of news has anything of its own
def test_the_score_has_no_part_for_a_kind_of_news():
    for gone in ("USE", "FAIR", "OTHER_MAX"):
        assert not hasattr(ts, gone)
    assert not hasattr(learned, "useful") and "useful_weight" not in CFG["pick_score"]
    mix = CFG["topic_mix"]
    assert (mix["boost"], mix["weak"], mix["weak_min"], mix["weight_adj"]) == ({}, [], 0, {})
    assert mix["drop"] == ["politics"] and mix["day_total"] == 15      # held for another reason: political posts are blocked in India
    assert "crime_max" not in CFG.get("news_poster", {})


def test_without_shares_the_order_of_the_score_stays(monkeypatch):
    monkeypatch.setattr(topicmix, "cfg", lambda: dict(topicmix.DEFAULTS, **{k: v for k, v in CFG["topic_mix"].items() if k != "note"}))
    items = [{"t": t, "score": s} for s, t in zip(range(20, 0, -1), ["crime"] * 12 + ["temple", "civic"] * 4)]
    out, _ = topicmix.arrange(list(items), 5, {}, lambda x: x["t"], None, 15)
    assert out[:5] == items[:5] and topicmix.weight_adj("civic") == 0


def test_a_ceremony_has_its_score_a_recipe_is_no_news(monkeypatch):
    import collect
    if not hasattr(collect, "low_interest"):
        pytest.skip("this repository has no such filter")
    import pick
    award, temple, shop = "பள்ளி ஆசிரியருக்கு சிறப்பு விருது", "கோவிலில் ஆராதனை திருவிழா", "டிரெஸ் பர்ச்சேசில் தள்ளுபடி: வாங்கலாம்"
    assert collect.low_interest(award) and pick.auto_ok({"title": temple, "police": True})      # the earlier choice, while there is no score
    monkeypatch.setattr(ts, "load", lambda: table())
    assert not collect.low_interest(award) and not pick.auto_ok({"title": temple, "police": True})
    assert pick.auto_ok({"title": shop, "police": True}) and collect.low_interest("சுவையான ஆப்பிள் ரப்டி தயாரிப்பது எப்படி?")


# ---------------------------------------------------------------- the 15 best
def test_the_bar_is_the_15th_best_of_a_middling_day():
    days = {f"2026-12-{20 + i}": [90 - j for j in range(25)] if i % 2 else [60 - j for j in range(25)] for i in range(11)}
    assert ts._bar(days, "2027-01-02") == 46
    assert ts._bar({d: v[:12] for d, v in days.items()}, "2027-01-02") == ts.BAR_LOW      # fewer than 15 news a day: all of them may go


# ---------------------------------------------------------------- the fresh numbers, with recorded answers
def media(i, hours, views=None, kind="REELS"):
    t = NOW - dt.timedelta(hours=hours)
    d = {"id": str(i), "caption": f"{THEFT} {i}\n\n#a", "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S+0000"), "media_product_type": kind, "permalink": f"https://x.invalid/{i}"}
    if views is not None:
        d["insights"] = numbers(views)
    return d


def numbers(views):
    return {"data": [{"name": n, "values": [{"value": v}]} for n, v in (("views", views), ("reach", views // 2), ("saved", 3), ("shares", 9), ("total_interactions", 40))]}


class Insta:
    """recorded answers; every call is counted"""

    def __init__(self, items, form=True, fail=None, page_size=30):
        self.items, self.form, self.fail, self.size, self.calls = items, form, fail, page_size, []

    def __call__(self, method, path, token, **p):
        assert method == "GET" and token == "t"
        self.calls.append(path)
        if self.fail and self.fail in path:
            raise RuntimeError("Instagram: {'message': '(#4) Application request limit reached', 'code': 4}")
        if path == "me":
            return {"user_id": "77", "username": "x"}
        if path.endswith("/insights"):
            return numbers(1000 + int(path.split("/")[0]))
        inside = "insights.metric(views,reach,saved,shares,total_interactions)" in p["fields"]
        if inside and not self.form:
            raise RuntimeError("Instagram: {'message': '(#100) Tried accessing nonexisting field (insights)', 'code': 100}")
        at = int(p.get("after") or 0)
        got = [i if inside else {k: v for k, v in i.items() if k != "insights"} for i in self.items[at:at + self.size]]
        more = at + self.size < len(self.items)
        return {"data": got, "paging": {"cursors": {"after": str(at + self.size)}, **({"next": "x"} if more else {})}}


@pytest.fixture
def world(monkeypatch, tmp_path):
    def start(insta, old=None):
        monkeypatch.setattr(insights, "HIST", str(tmp_path / "history.json"))
        monkeypatch.setattr(fv, "STATE", str(tmp_path / "state.json"))
        (tmp_path / "history.json").write_text(json.dumps(old or {}), encoding="utf-8")
        monkeypatch.setattr(insights.post, "bridge_get", lambda action, **k: {"token": "t"})
        monkeypatch.setattr(insights.post, "ig", insta)
        monkeypatch.setattr(insights.post, "ig_paused", lambda page: "")
        return lambda now=NOW: (fv.main(["karur"], insights, now), json.loads((tmp_path / "history.json").read_text(encoding="utf-8")))[1]
    return start


def test_a_round_needs_two_or_three_calls(world):
    few, many = Insta([media(i, 2 + 5 * i, 500 + i) for i in range(14)]), Insta([media(i, 1 + 1.6 * i, 500 + i) for i in range(70)])
    h = world(few)()
    assert len(few.calls) == 2 and len(h) == 14 and h["3"]["views"] == 503 and h["3"]["reach"] == 251 and h["3"]["page"] == "karur"
    h = world(many)()
    assert len(many.calls) == 3 and len(h) == 45      # two lists of 30; only the posts of the last 3 days are kept


def test_what_the_daily_run_read_stays(world):
    old = {"1": {"page": "karur", "t": (NOW - dt.timedelta(hours=25)).isoformat(), "views": 10, "reach": 5, "watch_ms": 7000, "skip": 31.5, "r24": None},
           "2": {"page": "karur", "t": (NOW - dt.timedelta(hours=30)).isoformat(), "views": 10, "reach": 5, "final": True}}
    h = world(Insta([media(1, 25, 800), media(2, 30, 900), media(3, 6, 700, "FEED"), media(4, 6, 700, "STORY")]), old)()
    assert (h["1"]["views"], h["1"]["watch_ms"], h["1"]["skip"]) == (800, 7000, 31.5) and h["1"]["r24"]["reach"] == 400
    assert h["2"]["views"] == 10 and h["3"]["type"] == "FEED" and "4" not in h


def test_when_the_list_has_no_numbers_at_most_12_posts_are_read_one_by_one(world):
    for insta in (Insta([media(i, 2 + 3 * i, 500) for i in range(22)], form=False), Insta([media(i, 2 + 3 * i) for i in range(22)])):
        run = world(insta)
        h = run()
        assert len(insta.calls) <= 15 and len(h) == fv.SINGLE_MAX
        insta.calls.clear()
        h = run(NOW + dt.timedelta(hours=4))
        assert len(insta.calls) == 2 + fv.SINGLE_MAX and len(h) > fv.SINGLE_MAX      # the form is remembered; the posts never read come first


@pytest.mark.parametrize("where", ["me", "77/media", "/insights"])
def test_a_limit_ends_the_read_and_nothing_is_asked_again(world, where):
    insta = Insta([media(i, 5 + 3 * i) for i in range(20)], form=where != "/insights", fail=where)
    world(insta)()
    assert sum(where in c for c in insta.calls) == 1 and insta.calls[-1].endswith(where)


def test_a_page_that_is_off_stopped_or_paused_is_never_asked(world, monkeypatch):
    insta = Insta([media(1, 5, 500)])
    run = world(insta)
    for name, value in (("is_off", lambda p: True), ("stopped", lambda: "stop")):
        with monkeypatch.context() as m:
            m.setattr(insights.post.guard, name, value)
            run()
    with monkeypatch.context() as m:
        m.setattr(insights.post, "ig_paused", lambda p: "paused until tomorrow")
        run()
    assert insta.calls == []
    run()
    assert len(insta.calls) == 2


def test_every_round_reads_first_and_never_every_post():
    y = next(p for p in (ROOT / ".github" / "workflows" / f for f in ("pick.yml", "research_free.yml")) if p.exists() and "poster/insights.py" in p.read_text(encoding="utf-8"))
    text = y.read_text(encoding="utf-8")
    assert re.findall(r"poster/insights\.py(.*?)2>&1", text) == [" fresh "]
    i = text.index("poster/insights.py fresh")
    assert "collect.py" in text[i:] or "pick.py" in text[i:]
    src = (ROOT / "poster" / "insights.py").read_text(encoding="utf-8")
    assert '"fresh" in sys.argv' in src
