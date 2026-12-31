"""owner 24 Dec: posting limits. Instagram 24 normal news a day on every district page; Facebook and YouTube at most 10 posts a day per page
(power cuts, rasipalan, morning gold rate and important news only); a power cut - its HEADLINE says so - always posts, also after the 10."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import expired  # noqa: E402
import facebook as fb  # noqa: E402
import youtube  # noqa: E402
import ytupload as yt  # noqa: E402

CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
CUT = "⚡ கோவையில் நாளை மின்தடை: சூலூர் உள்ளிட்ட பகுதிகள்\n\n📰 முழு விவரம்:"
CUT_OFF = "⚡ நாளை அறிவிக்கப்பட்ட மின் தடை ரத்து\n\nமின்வாரியம் அறிவிப்பு"
BODY = "📈 ரெப்போ வட்டி உயர்வு: வீட்டுக் கடன் தவணை அதிகரிக்கும்\n\n📰 முழு விவரம்:\nமின்தடை குறித்த அறிவிப்பும் வெளியானது. ரயில் ரத்து."
TOP5 = "🔥 இன்றைய டாப் 5 | 10.12.2026\n\n1. நாளை மின்தடை: காலை 10 முதல்"
PLAIN = "🌸 பூங்காவில் மலர் கண்காட்சி தொடக்கம்\n\nபொதுமக்கள் வருகை"
NOW = dt.datetime(2026, 12, 24, 8, 0, tzinfo=dt.timezone.utc)      # 13:30 IST


# ---------------------------------------------------------------- the headline decides
def test_power_cut_is_read_from_the_headline_only():
    for cap in (CUT, CUT_OFF, "\n🏠\n" + CUT, "Power cut in Srirangam tomorrow", "நாளை மின்சார நிறுத்தம்: பகுதிகள் விவரம்", "மின்வெட்டு நேரம் மாற்றம்"):
        assert expired.power_cut_strict(cap) and expired.power_cut(cap) and youtube.rank(cap) == 3, cap
    for cap in (BODY, TOP5, PLAIN, ""):
        assert not expired.power_cut_strict(cap) and youtube.rank(cap) != 3, cap
    assert not expired.power_cut(BODY)      # the body's மின்தடை / ரத்து no longer skips the 24-hour rule


# ---------------------------------------------------------------- Facebook
@pytest.fixture
def page(monkeypatch, tmp_path):
    for k in ("FB_POWER_ONLY_OFF", "FB_DAILY_MAX_OFF", "FB_VIEWS_OFF", "YT_POWER_ONLY_OFF", "YT_DAILY_MAX_OFF"):
        monkeypatch.delenv(k, raising=False)
    sent = []
    monkeypatch.setattr(fb, "STATE", tmp_path)
    monkeypatch.setattr(fb, "_now", lambda: NOW)
    monkeypatch.setattr(fb, "creds", lambda p: ("1", "t"))
    monkeypatch.setattr(fb, "GAP_MIN", 90)
    monkeypatch.setattr(fb, "URGENT_GAP_MIN", 60)
    monkeypatch.setattr(fb, "TOP_PER_DAY", 20)
    monkeypatch.setattr(fb, "_attempt", lambda p, sid, *a, **k: sent.append(sid) or "link")

    class Page:
        out = sent

        def posted(self, n, prefix="RN-9", hours=2):
            for i in range(n):
                (tmp_path / f"trichy-{prefix}{i}-reel.json").write_text(json.dumps(
                    {"status": "posted", "story": f"{prefix}{i}", "posted_at": (NOW - dt.timedelta(hours=hours)).isoformat()}), encoding="utf-8")

        def share(self, sid, cap, rank=None, always=False, kind="reel"):
            fb.share("trichy", sid, kind, ["u"], cap, "#t", rank=rank, always=always, ig_media="" if always else "m1")
            return fb.state("trichy", sid, kind)
    return Page()


def test_config():
    assert CFG["power_cut_only"]["facebook"] is False and CFG["power_cut_only"]["youtube"] is False
    assert CFG["important_news_only"]["facebook"] is True and CFG["important_news_only"]["youtube"] is True
    assert CFG["fb_daily_max"] == 10 and CFG["fb_cut_reserve"] == 3 and CFG["yt_daily_max"] == 10
    lim = CFG.get("facebook_limited") or {}
    assert not lim.get("on") or (lim["per_day"] == 5 and lim["daily_posts"] is True)
    y = CFG["youtube_upload"]
    assert y["per_day"] == 4 and y["power_cut_always"] and y["daily_videos"]      # owner 31 Dec: 4 news, with the power cuts 10 uploads a day at most
    assert (y["hours"][1] - y["hours"][0]) * 60 // y["gap_min"] >= 5      # the uploads fit in the upload hours
    wf = ROOT / ".github" / "workflows"
    for name in ("post.yml", "goldrate.yml", "rasipalan.yml"):
        assert 'DAILY_FB: "1"' in (wf / name).read_text(encoding="utf-8"), name


def test_facebook_which_posts_go(page):
    assert page.share("rasipalan-2026-12-24", "ராசிபலன்", always=True) == {} and page.share("goldrate-reel-2026-12-24", "தங்கம்", always=True) == {}
    assert page.out == ["rasipalan-2026-12-24", "goldrate-reel-2026-12-24"]
    assert page.share("goldrate-pm-reel-2026-12-24", "தங்கம்", always=True)["status"] == "skipped"      # morning gold rate only
    assert page.share("lowcar-1", CUT, always=True, kind="photos")["status"] == "skipped"      # no carousel
    page.share("RN-1", CUT, {"power_cut": True, "urgent": True})
    page.share("RN-2", PLAIN, {"urgent": True})
    page.share("RN-3", PLAIN, {"must": True})
    assert page.out[2:] == ["RN-1", "RN-2", "RN-3"]      # power cut, urgent, must topic: at once
    for sid, cap in (("RN-4", PLAIN), ("RN-5", BODY)):
        d = page.share(sid, cap, {"urgent": False})
        assert d["status"] == "waiting" and d["views_pending"], sid      # other news: only with top Instagram views


def test_facebook_ten_a_day_and_the_last_three_for_power_cuts(page):      # owner 31 Dec evening: never above 10, a power cut too
    page.posted(5)
    page.posted(1, "rasipalan-")
    assert fb.posted_today("trichy") == 6 and fb.news_posted_today("trichy") == 5
    assert fb.gate("trichy", {"urgent": True}) == ""      # the 7th
    page.posted(1, "goldrate-")
    why = fb.gate("trichy", {"urgent": True})
    assert "kept for power cuts" in why and fb.wait_reason(why)
    assert fb.gate("trichy", {"power_cut": True}) == ""
    page.share("RN-1", CUT, {"urgent": False})      # the queue row did not say it, the headline does
    assert page.out == ["RN-1"]
    page.posted(1, "RN-8", hours=0.5)
    d = page.share("RN-2", CUT_OFF, None)
    assert d["status"] == "waiting" and "60 min" in d["why"] and d["rank"]["power_cut"]      # the urgent gap stays; the catch-up knows it is a cut
    page.share("RN-3", PLAIN, {"urgent": True, "owner": True})
    assert fb.next_waiting("trichy")["story"] == "RN-2"      # a waiting power cut goes before everything


def test_facebook_the_eleventh_is_never_posted(page):
    page.posted(9)
    assert fb.gate("trichy", {"power_cut": True}) == "" and fb.gate("trichy", {"urgent": True, "owner": True})
    page.posted(1, "RN-7")
    assert fb.posted_today("trichy") == 10
    d = page.share("RN-50", CUT, {"power_cut": True, "urgent": True})
    assert page.out == [] and d["status"] == "waiting" and "limit 10" in d["why"]


def test_facebook_meta_pause_also_holds_a_power_cut(page, monkeypatch):
    monkeypatch.setattr(fb, "paused", lambda p: "Facebook limited this page - paused until later")
    assert "paused" in fb.gate("trichy", {"power_cut": True, "urgent": True})


def test_facebook_page_meta_limited_before(page, monkeypatch):
    monkeypatch.setattr(fb, "limited", lambda: {"on": True, "per_day": 10, "daily_posts": True})
    assert fb.gate("trichy", None, always=True) == ""
    page.posted(9)
    assert fb.gate("trichy", {"power_cut": True}) == ""
    assert fb.gate("trichy", {"best": True})
    page.posted(1, "RN-7")
    assert "limit 10" in fb.gate("trichy", {"power_cut": True})      # owner 31 Dec: a power cut too
    monkeypatch.setattr(fb, "limited", lambda: {"on": True, "per_day": 5})
    assert fb.gate("trichy", None, always=True)


# ---------------------------------------------------------------- YouTube
def _s(**k):
    return dict(yt.settings(CFG), **k)


def _ups(monkeypatch, n, minutes=100, **extra):
    st = dict({"uploads": [{"day": "2026-12-24", "at": (NOW - dt.timedelta(minutes=minutes + i)).isoformat(), "youtube": f"v{i}", "title": "t",
                            **({"daily": True} if i < 2 else {})} for i in range(n)]}, **extra)
    monkeypatch.setattr(yt, "_state", lambda p: st)
    monkeypatch.setattr(yt, "login_off", lambda p, st_=None: None)


def test_youtube_ten_a_day_with_the_power_cuts(page, monkeypatch):      # owner 31 Dec evening: never above 10, a power cut too
    s = _s(channel_cap_24h=0, per_day=4, gap_min=90)
    _ups(monkeypatch, 5)      # 2 daily videos + 3 news
    assert yt.due("trichy", s, NOW) == ""
    _ups(monkeypatch, 6)
    assert "the day's limit" in yt.due("trichy", s, NOW)      # 4 news: only a power cut now
    for n in (6, 9):
        _ups(monkeypatch, n)
        assert yt.due("trichy", s, NOW, daily=True, gap=yt.POWER_GAP_MIN, cut=True) == "", n
    _ups(monkeypatch, 10)
    for k in ({}, {"daily": True}, {"daily": True, "gap": yt.POWER_GAP_MIN, "cut": True}):
        assert "hard maximum of 10" in yt.due("trichy", s, NOW, **k), k


def test_youtube_channel_cap_holds_normal_videos_only_and_youtubes_refusal_holds_all(page, monkeypatch):
    s = _s(channel_cap_24h=8)
    _ups(monkeypatch, 8)
    assert "allowance (8)" in yt.due("trichy", s, NOW)
    assert yt.due("trichy", s, NOW, daily=True, gap=yt.POWER_GAP_MIN, cut=True) == ""
    _ups(monkeypatch, 8, limit_until=(NOW + dt.timedelta(hours=2)).isoformat())
    assert "upload limit was reached" in yt.due("trichy", s, NOW, daily=True, gap=yt.POWER_GAP_MIN, cut=True)
    _ups(monkeypatch, 3, minutes=5)
    assert "15 min" in yt.due("trichy", s, NOW, daily=True, gap=yt.POWER_GAP_MIN, cut=True)


def test_youtube_important_news_only(page):
    s = _s()
    assert s["important_only"] is True and s["power_cut_only"] is False
    m = lambda i, cap: {"id": i, "caption": cap, "timestamp": "2026-12-24T05:00:00+0000"}
    ids = lambda *a, **k: [x["id"] for x in yt.choose(*a, **k)]
    cut, plain, body, alert, gold = m("c", CUT), m("p", PLAIN), m("b", BODY), m("a", "🌧️ கனமழை எச்சரிக்கை: பள்ளிகளுக்கு விடுமுறை"), m("g", "இன்றைய தங்கம் விலை")
    assert ids([plain, body], [], [], s) == []      # an ordinary news, and one whose body only mentions a power cut (Erode 22 Dec)
    assert ids([plain, body, alert], [], [], s) == ["a"]
    assert ids([alert, cut], [], [], s) == ["c"]
    assert ids([alert, cut], [], [gold], s) == ["g"]
    assert ids([alert, body], [], [gold], s, power_only=True) == []
    assert ids([alert, cut], [], [gold], s, power_only=True) == ["c"]
    assert ids([], [plain, alert], [], s) == ["a"]


def test_youtube_important_follows_the_pages_own_topics(monkeypatch):
    sys.path.insert(0, str(ROOT / "research_free"))
    import learned
    monkeypatch.setattr(learned, "is_must", lambda h, data=None: False)
    monkeypatch.setattr(learned, "urgent_topic", lambda h: False)
    monkeypatch.setattr(learned, "topic", lambda h: "crime" if "கைது" in h else "other")
    monkeypatch.setattr(learned, "load", lambda: {"best_topics": ["crime"]})
    assert youtube.important("🚨 நகை பறிப்பு: இருவர் கைது\n\nவிவரம்")
    assert not youtube.important("🌸 மலர் கண்காட்சி\n\nஒருவர் கைது")      # the headline, not the body


# ---------------------------------------------------------------- Instagram
def test_instagram_15_a_day_on_every_district_page():
    yml = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")
    assert 'DAILY_CAP: "15"' in yml and 'DAILY_MAX: "15"' in yml
    caps = CFG["news_poster"]["block_caps"]
    assert [b["max"] for b in caps] == [4, 6, 5, 3, 5, 5, 2] and CFG["topic_mix"]["day_total"] == 15      # owner 31 Dec
    if ROOT.name.startswith("news360"):
        assert CFG["rasipuram_daily_max"] == 8


def test_youtube_power_cut_goes_at_night_too(page, monkeypatch):
    """owner 24 Dec: a power cut is never missed, also after 22:00 and just after midnight; other news waits for the morning"""
    import types
    import localmedia
    s = _s()
    s["power_cut_always"], s["verify_channel"] = True, False
    monkeypatch.setattr(yt, "settings", lambda c: s)
    monkeypatch.setattr(yt, "keys", lambda p: True)
    monkeypatch.setattr(yt, "login_off", lambda p: None)
    monkeypatch.setattr(yt, "_state", lambda p: {})
    monkeypatch.setattr(yt, "_save", lambda p, st: None)
    monkeypatch.setattr(yt, "access_token", lambda p: "t")
    monkeypatch.setattr(yt, "extras", lambda *a: None)
    monkeypatch.setattr(localmedia, "download", lambda *a: "x.mp4")
    sent = []
    monkeypatch.setattr(yt, "upload", lambda tok, path, title, *a: sent.append(title) or "v")

    def run(cap, posted, now):
        sent.clear()
        reel = {"id": "1", "caption": cap, "media_type": "VIDEO", "timestamp": posted, "media_url": "u", "permalink": "p"}
        post = types.SimpleNamespace(CONFIG={}, DRY=False, LABEL={"namakkal": "x"}, bridge_get=lambda *a, **k: {"token": "t"},
                                     ig_account=lambda t: ("1", "u"), ig=lambda *a, **k: {"data": [reel]})
        yt.catchup(post, dt.datetime.fromisoformat(now))
        return len(sent)

    cut, news = "நாளை மின்தடை ஏற்படும் பகுதிகள்\n\nவிவரம்", "நகராட்சி கூட்டம் நடந்தது\n\nவிவரம்"
    assert run(cut, "2026-12-24T17:10:00+0000", "2026-12-24T17:15:00+00:00") == 1      # 22:45 IST
    assert run(cut, "2026-12-24T18:20:00+0000", "2026-12-24T18:40:00+00:00") == 1      # posted 23:50, run 00:10
    assert run(cut, "2026-12-24T10:00:00+0000", "2026-12-24T18:40:00+00:00") == 0      # yesterday afternoon
    assert run(news, "2026-12-24T17:10:00+0000", "2026-12-24T17:15:00+00:00") == 0
