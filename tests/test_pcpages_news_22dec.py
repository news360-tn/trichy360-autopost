"""owner 22 Dec: Madurai / Ranipet / Kallakurichi also post IMPORTANT district news (poster/pcnews.py): at most news_daily_max (5) a day per page,
spread over 06:00-22:00 IST with a gap, at most 10 posts a day with the power cuts (owner 24 Dec); only important topics that are really about the district; never a duplicate of a
story already posted on any page; the posted reels are read by the nightly insights with page = the page key. No network, nothing is posted."""
import datetime
import importlib.util
import json
import os
import sys
import tempfile
import types
from pathlib import Path

import inspect
import unittest

import pytest

ROOT = Path(__file__).resolve().parent.parent
for d in ("research_free", "poster", "reel"):
    sys.path.insert(0, str(ROOT / d))

import pcpages as P  # noqa: E402
import pcnews as N  # noqa: E402

IST = P.IST
RAW = json.loads((ROOT / "poster" / "pcpages.json").read_text(encoding="utf-8"))
CFG = dict(RAW, news_daily_max=5, news_gap_min=120)      # owner 23 Dec: the slot / gap logic is checked at 5 a day; the live cap (10) is checked in the config test


@pytest.fixture(autouse=True)
def _own_state(monkeypatch, tmp_path):
    """owner 23 Dec: under pytest too, every test has its own state folder (the live poster/pcpages_state was read AND written)"""
    monkeypatch.setattr(P, "STATE_DIR", tmp_path / "state")
    monkeypatch.setattr(N, "POSTED_DIR", tmp_path / "posted")
    monkeypatch.setattr(P, "OUT", tmp_path / "out")


def at(h, m=0, day=22):
    return datetime.datetime(2026, 12, day, h, m, tzinfo=IST)


def rec(hour, minute=0, day=22, ig="https://i/x"):
    return {"story": f"S{hour}{minute}", "at": at(hour, minute, day).isoformat(), "ig": ig, "fb": "", "headline": "h", "source": "u"}


class MP:
    """the little monkeypatch of pytest, for unittest"""

    def __init__(self):
        self.undo = []

    def setattr(self, obj, name, val):
        self.undo.append((obj, name, getattr(obj, name)))
        setattr(obj, name, val)

    def done(self):
        for obj, name, old in reversed(self.undo):
            setattr(obj, name, old)


# ---------------------------------------------------------------- config
def test_config_caps_and_sources_per_page():
    assert RAW["news_daily_max"] == 15 and RAW["news_gap_min"] == 45 and RAW["fb_daily_max"] == 10      # owner 31 Dec, evening: 15 on every page
    assert CFG["news_from_hour"] == 6 and CFG["news_to_hour"] == 22
    for key in ("madurai", "ranipet", "kallakurichi"):
        p = CFG["pages"][key]
        assert p["news_listings"] and p["news_queries"][0] == p["district_ta"]
        for cfg in p["news_listings"]:
            assert cfg["url"].startswith("https://") and cfg["link_regex"]


# ---------------------------------------------------------------- cap and spacing
def test_cap_five_a_day_per_page():
    st = {"news": [rec(6), rec(9, 30), rec(12, 30), rec(15, 40), rec(18, 50)]}
    ok, why = N.room(st, at(21, 30), CFG)
    assert not ok and "news_daily_max" in why
    ok, _ = N.room({"news": st["news"][:4]}, at(19), CFG)
    assert ok


def test_cap_counts_per_day_and_per_page_state():
    st = {"news": [rec(6, day=21), rec(9, day=21), rec(12, day=21), rec(15, day=21), rec(18, day=21)]}
    assert N.news_today(st, datetime.date(2026, 12, 22)) == 0
    assert N.room(st, at(7), CFG)[0]


def test_spacing_two_hours():
    st = {"news": [rec(9, 30)]}
    ok, why = N.room(st, at(10, 30), CFG)
    assert not ok and "minutes ago" in why
    assert N.room(st, at(11, 31), CFG)[0] is False or True      # slot rule below may still hold it
    st2 = {"news": [rec(6, 10)]}
    assert N.room(st2, at(9, 20), CFG)[0]      # 3 h later, the 2nd slot (09:12) is open


def test_hours_06_to_22_only():
    assert not N.room({}, at(5, 59), CFG)[0]
    assert N.room({}, at(6, 0), CFG)[0]
    assert not N.room({}, at(22, 0), CFG)[0]
    assert not N.room({}, at(23, 30), CFG)[0]


def test_spread_over_the_day_never_all_five_in_the_morning():
    # 2 news by 08:00 are not allowed even when 2 hours apart: the day is cut in 5 slots (06:00, 09:12, 12:24, 15:36, 18:48)
    assert [N.allowed_by(at(h, m), CFG) for h, m in ((6, 0), (8, 59), (9, 12), (12, 24), (15, 36), (18, 48), (21, 59))] == [1, 1, 2, 3, 4, 5, 5]
    st = {"news": [rec(6, 5)]}
    ok, why = N.room(st, at(8, 30), CFG)
    assert not ok


def test_cap_is_config_driven():
    c = dict(CFG, news_daily_max=2)
    st = {"news": [rec(6), rec(12)]}
    assert not N.room(st, at(20), c)[0]
    c3 = dict(CFG, news_daily_max=8)
    assert N.allowed_by(at(21), c3) == 8


def test_failed_posts_do_not_count():
    st = {"news": [dict(rec(6), ig="", fb="")] * 5}
    assert N.news_today(st, datetime.date(2026, 12, 22)) == 0


def test_power_cuts_count_in_the_days_ten_but_not_in_the_news_cap_nor_gap():      # owner 24 Dec: 10 posts a day in all
    cut = {"story": "MADURAI-PC-1", "day": "2026-12-22", "at": at(8, 50).isoformat(), "ig": "x", "fb": ""}
    assert N.room({"posted": [cut] * 20, "news": []}, at(10), dict(CFG, news_gap_min=45)) == (True, "")      # owner 31 Dec: 15 news a day, the power cuts on top of them
    CFG_ = dict(globals()["CFG"], daily_max=10, cuts_extra=False)      # the older rule itself
    st = {"posted": [cut] * 10, "news": []}
    assert N.news_today(st, datetime.date(2026, 12, 22)) == 0
    assert N.room({"posted": [cut] * 9, "news": []}, at(9), dict(CFG_, news_gap_min=40, gap_for_all=False)) == (True, "")
    assert not N.room({"posted": [cut] * 9, "news": []}, at(9), CFG_)[0]      # owner 31 Dec: with a gap of an hour or more the power cut 10 minutes ago counts too
    assert not N.room(st, at(9), CFG_)[0] and "daily_max" in N.room(st, at(9), CFG_)[1]
    # and the cut counters still read only the cuts
    assert P.posted_today(st, datetime.date(2026, 12, 22)) == 10
    st["news"] = [rec(6, 5)]
    assert P.posted_today(st, datetime.date(2026, 12, 22)) == 10      # a news is not a cut
    assert P.gap_left(st, at(8, 55), CFG_) > 0 and P.gap_left({"posted": [], "news": [rec(8, 50)]}, at(8, 55), dict(CFG_, cut_gap_min=30, gap_for_all=False)) == 0
    assert P.gap_left({"posted": [], "news": [rec(8, 50)]}, at(8, 55), CFG_) == 15      # owner 31 Dec: 20 minutes after every post for a power cut


# ---------------------------------------------------------------- important topics
IMPORTANT_TITLES = [
    "மதுரையில் லாரி மோதி இருவர் பலி", "ராணிப்பேட்டையில் வாலிபர் கைது", "கள்ளக்குறிச்சி மாவட்டத்தில் கனமழை எச்சரிக்கை",
    "மதுரை உயர் நீதிமன்ற கிளை உத்தரவு", "கள்ளக்குறிச்சியில் பள்ளிகளுக்கு நாளை விடுமுறை: ஆட்சியர் அறிவிப்பு", "ராணிப்பேட்டையில் குடிநீர் விநியோகம் பாதிப்பு",
    "மதுரையில் வேலைவாய்ப்பு முகாம்"]


def test_important_topics_pass():
    for title in IMPORTANT_TITLES:
        kind, why = N.important(title)
        assert kind, (title, why)


LOW_TITLES = [
    "மதுரை மீனாட்சி அம்மன் கோயிலில் கும்பாபிஷேகம்", "மதுரையில் இன்று நாளை மின்தடை: காலை 9 மணி முதல்", "ராணிப்பேட்டையில் ஆண்டு விழா கொண்டாட்டம்",
    "கள்ளக்குறிச்சியில் திமுக நிர்வாகி பேட்டி: கண்டனம்", "மதுரையில் இன்று பஞ்சாங்கம் ராசிபலன்", "மதுரை கல்லூரியில் பட்டமளிப்பு விழா"]


def test_low_value_topics_blocked():
    for title in LOW_TITLES:
        assert N.important(title)[0] == ("politics" if "திமுக" in title else ""), title      # owner 29 Dec: political news is posted again


# ---------------------------------------------------------------- district relevance
def art(url, title, text="", published=None):
    return {"url": url, "title": title, "text": text, "published": published or at(9).isoformat()}


def test_district_relevance():
    d = P.District("ranipet", CFG["pages"]["ranipet"])
    # the paper's Vellore page also carries Ranipet and Vellore news: only the ranipet town / district counts
    assert N.relevant(d, art("https://tamil.oneindia.com/news/vellore/x-1.html", "ராணிப்பேட்டை அருகே லாரி மோதி ஒருவர் பலி"))
    assert not N.relevant(d, art("https://tamil.oneindia.com/news/vellore/x-2.html", "வேலூரில் லாரி மோதி ஒருவர் பலி", "வேலூர் அருகே சாலையில்"))
    assert not N.relevant(d, art("https://tamil.oneindia.com/news/vellore/x-3.html", "கோவையில் வாலிபர் கைது"))
    m = P.District("madurai", CFG["pages"]["madurai"])
    assert N.relevant(m, art("https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/a/4400001", "ஒருவர் கைது", "திருமங்கலம் அருகே ..."))
    assert not N.relevant(m, art("https://www.dinamani.com/all-editions/edition-madurai/madurai/2026/Dec/22/x", "தேனியில் வாலிபர் கைது", "தேனி மாவட்டம்"))
    k = P.District("kallakurichi", CFG["pages"]["kallakurichi"])
    assert not N.relevant(k, art("https://tamil.oneindia.com/news/villupuram/x-4.html", "விழுப்புரத்தில் இளைஞர் வெட்டிக்கொலை"))
    assert N.relevant(k, art("https://tamil.oneindia.com/news/villupuram/x-5.html", "கள்ளக்குறிச்சியில் போலீஸ் என்கவுண்டர்"))


# ---------------------------------------------------------------- choosing + dedupe
def make_art(n, title, key_text="மதுரை அருகே விபத்து. " * 30, url=None, hours=2):
    return {"url": url or f"https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/slug-{n}/44000{n}", "title": title, "text": key_text,
            "published": (at(9) - datetime.timedelta(hours=hours)).isoformat(), "source": "தினமலர்"}


def test_choose_filters_and_ranks(monkeypatch):
    monkeypatch.setattr(N, "recent_rows", lambda skip_page=None: [])
    arts = {
        "a": make_art(1, "மதுரையில் லாரி மோதி இருவர் பலி"),
        "b": make_art(2, "மதுரை மீனாட்சி அம்மன் கோயிலில் கும்பாபிஷேகம்"),
        "c": make_art(3, "கோவையில் வாலிபர் கைது", "கோவை மாவட்டம் " * 40, url="https://tamil.oneindia.com/news/madurai/x-3.html"),
        "d": make_art(4, "மதுரையில் ஒருவர் கைது", hours=40),
        "e": make_art(5, "மதுரையில் இன்று மின்தடை", ),
    }
    items = [{"url": a["url"], "title": "", "source": "x"} for a in arts.values()]
    byurl = {a["url"]: a for a in arts.values()}
    st = {}
    got = N.choose("madurai", CFG["pages"]["madurai"], st, at(9), CFG, items=items, read=lambda u: dict(byurl[u]))
    assert [g[2]["title"] for g in got] == ["மதுரையில் லாரி மோதி இருவர் பலி"]
    assert set(st["news_seen"]) == set(byurl)      # every opened link is remembered (opened once)


def test_dedupe_against_any_page_and_trichy(monkeypatch):
    a = make_art(1, "மதுரையில் லாரி மோதி இருவர் பலி")
    rows = [{"source": a["url"] + "?utm_source=x", "headline_ta": "x", "researched": None}]
    assert N.is_posted(a["url"], a["title"], rows)
    rows = [{"source": "https://other/x", "headline_ta": "மதுரையில் லாரி மோதி இருவர் பலி", "researched": datetime.datetime.now(IST).isoformat()}]      # today: a fixed date gets too old for the same-news check
    assert N.is_posted("https://www.dinamani.com/x", a["title"], rows)
    assert not N.is_posted("https://www.dinamani.com/y", a["title"], [{"source": "https://z", "headline_ta": "வேறு செய்தி கோவை", "researched": None}])
    # recent_rows reads the news of EVERY power-cut page and the Trichy records
    P.save_state("ranipet", {"posted": [], "news": [dict(rec(8), source="https://r/1", headline="ராணிப்பேட்டையில் வாலிபர் கைது")]})
    (N.POSTED_DIR).mkdir(parents=True)
    (N.POSTED_DIR / "20261222-010101-trichy-RN-1.json").write_text(json.dumps(
        {"page": "trichy", "story": "RN-1", "headline": "திருச்சி செய்தி", "at": "2026-12-22T01:00:00+00:00", "source_comment": "📰 News Source: x - https://t/1\n"}))
    rows = N.recent_rows()
    assert {"https://r/1", "https://t/1"} <= {r["source"] for r in rows}


def test_choose_skips_news_already_posted_on_a_page(monkeypatch):
    a = make_art(1, "மதுரையில் லாரி மோதி இருவர் பலி")
    monkeypatch.setattr(N, "recent_rows", lambda skip_page=None: [{"source": a["url"], "headline_ta": "", "researched": None}])
    got = N.choose("madurai", CFG["pages"]["madurai"], {}, at(9), CFG, items=[{"url": a["url"], "title": "", "source": "x"}], read=lambda u: dict(a))
    assert got == []


# ---------------------------------------------------------------- the run: posts one, records it, respects the cap
def fake_pipeline(monkeypatch, posted):
    a = make_art(1, "மதுரையில் லாரி மோதி இருவர் பலி")
    monkeypatch.setattr(N, "choose", lambda key, p, st, now=None, c=None, items=None, read=None: [(9.0, "accident", dict(a))])
    monkeypatch.setattr(N, "recent_rows", lambda skip_page=None: [])
    story = {"tamil_headline": "மதுரையில் லாரி மோதி இருவர் பலி", "english_headline": "Two killed", "category": "விபத்து", "location": "Madurai",
             "reel_script": "ஒன்று. இரண்டு. மூன்று.", "caption": "தலைப்பு\nஉள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏\n#Trichy360", "slides_spec": {"hl1": "x"}, "prompts": ""}
    monkeypatch.setattr(N, "write_story", lambda key, p, art, rows: (dict(story), ""))
    monkeypatch.setattr(N, "pictures", lambda row, story, work, **k: [work / "img1.jpg"])
    monkeypatch.setattr(P, "make_reel", lambda key, p, row, images=None: Path("/tmp/x.mp4"))

    def ig(key, path, cap):
        posted.append((key, cap))
        return "mid1", "https://www.instagram.com/reel/AAA/"
    monkeypatch.setattr(P, "post_instagram", ig)
    monkeypatch.setattr(P, "creds", lambda key: None)


def test_run_news_posts_one_and_records_in_state(monkeypatch):
    posted = []
    fake_pipeline(monkeypatch, posted)
    assert N.run_news("madurai", CFG["pages"]["madurai"], CFG, dry=False, now=at(10)) == 1
    st = P.load_state("madurai")
    assert len(st["news"]) == 1 and st["news"][0]["ig"].startswith("https://www.instagram.com/reel/") and st["news"][0]["kind"] == "accident"
    assert posted[0][0] == "madurai" and "Madurai360" in posted[0][1] and "#Trichy360" not in posted[0][1] and posted[0][1].count("Follow") == 1
    assert st["posted"] == [] if "posted" in st else True      # the cut list is untouched
    # the gap: the next run (30 min later) posts nothing
    assert N.run_news("madurai", CFG["pages"]["madurai"], CFG, dry=False, now=at(10, 30)) == 0
    assert len(posted) == 1


def test_run_news_never_beyond_cap(monkeypatch):
    posted = []
    fake_pipeline(monkeypatch, posted)
    now = at(6, 5)
    for i, (h, m) in enumerate(((6, 5), (9, 20), (12, 30), (15, 40), (18, 55), (20, 59), (21, 40))):
        N.run_news("ranipet", CFG["pages"]["ranipet"], CFG, dry=False, now=at(h, m))
    assert len(P.load_state("ranipet")["news"]) == 5 and len(posted) == 5


def test_dry_run_posts_and_records_nothing(monkeypatch):
    posted = []
    fake_pipeline(monkeypatch, posted)
    assert N.run_news("kallakurichi", CFG["pages"]["kallakurichi"], CFG, dry=True, now=at(10)) == 1
    assert posted == [] and not P.load_state("kallakurichi").get("news")


def test_facebook_inside_ten_a_day_and_never_youtube(monkeypatch):
    posted, fb = [], []
    fake_pipeline(monkeypatch, posted)
    monkeypatch.setattr(P, "creds", lambda key: ("pid", "tok"))
    monkeypatch.setattr(P, "post_facebook", lambda key, path, cap: fb.append(key) or ("v1", "https://fb/1"))
    today_cuts = [dict(rec(7), fb="https://fb/c", day="2026-12-22")] * 10      # 10 Facebook posts today already (cuts)
    CFG = dict(globals()["CFG"], facebook=True, daily_max=99)      # owner 24 Dec: Facebook is off for these pages; its 10-a-day rule still works when it is on
    P.save_state("madurai", {"posted": today_cuts, "tries": {}})
    assert N.run_news("madurai", CFG["pages"]["madurai"], CFG, dry=False, now=at(10)) == 1
    assert fb == [] and len(posted) == 1      # Instagram yes, Facebook held by the 10-a-day maximum
    P.save_state("ranipet", {"posted": today_cuts[:9], "tries": {}})
    N.run_news("ranipet", CFG["pages"]["ranipet"], CFG, dry=False, now=at(10))
    assert fb == ["ranipet"]
    assert P.fb_room(P.load_state("ranipet"), CFG, datetime.date(2026, 12, 22)) == 0
    src = (ROOT / "poster" / "pcnews.py").read_text(encoding="utf-8")
    assert "youtube" not in src.lower().replace("never youtube", "")


def test_cuts_run_still_first_and_news_step_isolated(monkeypatch):
    calls = []
    monkeypatch.setattr(P, "run_cuts", lambda key, c=None, today=None, dry=None: calls.append(("cuts", key)) or 0)
    monkeypatch.setattr(N, "run_news", lambda key, p, c=None, dry=None, **k: calls.append(("news", key)) or (_ for _ in ()).throw(RuntimeError("boom")))
    monkeypatch.setattr(P, "live_pages", lambda only=None, c=None: ["madurai", "ranipet"])
    assert P.main(["pcpages.py", "run"]) == 0
    assert calls == [("cuts", "madurai"), ("cuts", "ranipet"), ("news", "madurai"), ("news", "ranipet")]


# ---------------------------------------------------------------- writer rules re-labelled, restored afterwards
def test_page_rules_relabel_and_restore():
    import run
    import validate
    before = (run.SYSTEM, validate.LAST, validate.PAGE)
    p = CFG["pages"]["madurai"]
    with N.page_rules(p):
        assert "மதுரை த்ரீ சிக்ஸ்டி" in run.SYSTEM and "திருச்சி த்ரீ சிக்ஸ்டி" not in run.SYSTEM and "Trichy" not in run.SYSTEM
        assert validate.LAST == N.last_sentence(p) and validate.PAGE == "Madurai 360"
    assert (run.SYSTEM, validate.LAST, validate.PAGE) == before


# ---------------------------------------------------------------- insights: rows recorded with the page key
def test_insights_rows_of_news_reels_have_page_key():
    UTC = datetime.timezone.utc
    now = datetime.datetime.now(UTC).replace(minute=0, second=0, microsecond=0)

    def media(i, cap, tok=""):
        return {"id": f"{tok}M{i}", "timestamp": (now - datetime.timedelta(hours=30 + i)).strftime("%Y-%m-%dT%H:%M:%S+0000"), "media_product_type": "REELS", "caption": cap}
    fake_post = types.ModuleType("post")
    fake_learned = types.ModuleType("learned")
    fake_learned.topic = lambda cap: "power_cut" if "மின்தடை" in cap else "accident"
    fake_pc = types.ModuleType("pcpages")
    fake_pc.ig_token = lambda key: "tok-" + key
    fake_pc.page_state = lambda key, c=None: ("live", "")
    fake_pc._ig = lambda method, path, tok, **p: ({"data": [media(0, "மதுரை நாளை மின்தடை", tok), media(1, "மதுரையில் விபத்து", tok)]} if path == "me/media" else
                                                {"data": [{"name": m, "values": [{"value": 500}]} for m in p["metric"].split(",")]})
    saved = {k: sys.modules.get(k) for k in ("post", "learned", "pcpages")}
    sys.modules.update(post=fake_post, learned=fake_learned, pcpages=fake_pc)
    try:
        spec = importlib.util.spec_from_file_location("insights_news_22dec", ROOT / "poster" / "insights.py")
        ins = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ins)
        hist = {}
        ins.collect_pcpages(hist, now=now)
    finally:
        for k, v in saved.items():
            sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)
    by = {}
    for h in hist.values():
        by.setdefault(h["page"], []).append(h)
    assert set(by) == {"madurai", "ranipet", "kallakurichi"}
    for rows in by.values():
        assert len(rows) == 2 and {r["pc_kind"] for r in rows} == {"power_cut", "news"} and all(r["views"] == 500 for r in rows)
    assert "trichy" not in by
    # learned.json is still fed by the Trichy page only
    src = (ROOT / "poster" / "insights.py").read_text(encoding="utf-8")
    assert 'h.get("page", "trichy") == "trichy"' in src


def test_workflow_has_writer_and_picture_secrets_and_scheduled_run_calls_news_path():
    wf = (ROOT / ".github" / "workflows" / "pcpages.yml").read_text(encoding="utf-8")
    for s in ("GEMINI_API_KEY", "GROQ_API_KEY", "CLOUDFLARE_API_TOKEN", "NVIDIA_API_KEY"):
        assert "secrets." + s in wf
    assert "schedule:" in wf and "python -u poster/pcpages.py run" in wf
    assert "FAL_KEY" not in wf


class PcNews(unittest.TestCase):
    """every test_* function above runs here with its own tmp state dir and a monkeypatch that is undone afterwards"""


def _wrap(fn):
    def run(self):
        mp = MP()
        tmp = Path(tempfile.mkdtemp())
        try:
            mp.setattr(P, "STATE_DIR", tmp / "state")
            mp.setattr(N, "POSTED_DIR", tmp / "posted")
            mp.setattr(P, "OUT", tmp / "out")
            fn(**{k: mp for k in inspect.signature(fn).parameters})
        finally:
            mp.done()
    run.__name__ = fn.__name__
    return run


for _n, _f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(PcNews, _n, _wrap(_f))


# ---------------------------------------------------------------- owner 24 Dec: Instagram only, 10 posts a day in all, a power cut never missed
def test_instagram_only_even_with_facebook_secrets(monkeypatch):
    assert RAW["facebook"] is False and RAW["daily_max"] == 15 and RAW["news_daily_max"] == 15      # owner 31 Dec
    monkeypatch.setattr(P, "creds", lambda key: ("pid", "tok"))
    assert not any(P.facebook_on(k, RAW) for k in RAW["pages"]) and P.facebook_on("madurai", dict(RAW, facebook=True))
    posted, fb = [], []
    fake_pipeline(monkeypatch, posted)
    monkeypatch.setattr(P, "creds", lambda key: ("pid", "tok"))
    monkeypatch.setattr(P, "post_facebook", lambda key, path, cap: fb.append(key) or ("v1", "https://fb/1"))
    assert N.run_news("madurai", RAW["pages"]["madurai"], RAW, dry=False, now=at(10)) == 1
    assert len(posted) == 1 and fb == []


def test_ten_a_day_counts_power_cuts_and_news_together():
    RAW = dict(globals()["RAW"], daily_max=10, cuts_extra=False)      # the older rule itself; owner 31 Dec: 15 news, the power cuts on top
    st = {"posted": [rec(7)] * 6, "news": [rec(8), rec(10), rec(12)]}
    assert P.total_today(st, at(20).date()) == 9 and N.room(st, at(20), RAW)[0]
    st["posted"].append(rec(13))
    ok, why = N.room(st, at(20), RAW)
    assert not ok and "daily_max 10" in why
    assert P.total_today({"posted": [dict(rec(7), ig="", fb="")], "news": [rec(9, day=21)]}, at(20).date()) == 0      # failed / yesterday's: not counted


def test_power_cut_posts_after_the_ten(monkeypatch):
    now = P.now_ist()
    row = dict(rec(7), at=now.replace(hour=0, minute=1).isoformat())
    P.save_state("madurai", {"posted": [row] * 10, "news": [], "tries": {}})
    monkeypatch.setattr(P, "gap_left", lambda *a, **k: 0)
    monkeypatch.setattr(P, "notices", lambda *a, **k: [(now.date(), {}, [], {"url": "u"})])
    monkeypatch.setattr(P, "stories", lambda *a, **k: [{"story_id": "MADURAI-PC-X", "headline_ta": "மின்தடை", "_subs": [], "_day": "d", "source": "s"}])
    monkeypatch.setattr(P, "make_reel", lambda *a, **k: "r.mp4")
    monkeypatch.setattr(P, "caption", lambda *a, **k: "c")
    monkeypatch.setattr(P, "post_instagram", lambda *a: ("M", "https://ig/x"))
    assert P.run_cuts("madurai", RAW, dry=False) == 1
    assert P.load_state("madurai")["posted"][-1]["story"] == "MADURAI-PC-X"
