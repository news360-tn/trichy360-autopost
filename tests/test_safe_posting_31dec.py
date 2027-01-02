"""owner 31 Dec, the day Instagram suspended accounts: the rules of the new posting (poster/guard.py, calmnews.py, config.json) - the same file on all 7 pages"""
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in ("poster", "research_free", "reel", "kit"):
    if str(ROOT / _p) not in sys.path:
        sys.path.insert(0, str(ROOT / _p))
import calmnews  # noqa: E402
import collect  # noqa: E402
import guard  # noqa: E402
import learned  # noqa: E402
import newsposter  # noqa: E402
import post  # noqa: E402

CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
BLOCK = "Instagram API: {'message': 'API access blocked.', 'code': 190, 'error_subcode': 460} log in to www.instagram.com"


@pytest.fixture
def real_guard(monkeypatch, tmp_path):
    monkeypatch.setenv("GUARD_TEST", "0")
    monkeypatch.setattr(guard, "STOP_FILE", tmp_path / "_stop_all.json")
    monkeypatch.setattr(guard, "ROOT", tmp_path)
    monkeypatch.setattr(guard, "_read", lambda repo: "")      # the other repositories have no stop
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    return guard


# ---------------------------------------------------------------- the pages that are off, the stop

def test_suspended_pages_are_not_tried():
    off = guard.off_pages()
    assert set(off) == {"rasipuram", "tirupur", "madurai", "ranipet", "kallakurichi", "news360tn"}
    for p in off:
        with pytest.raises(guard.Stopped):
            guard.check(p)
    for p in ("namakkal", "karur", "salem", "erode", "trichy", "coimbatore"):
        guard.check(p)


@pytest.mark.parametrize("err,yes", [
    (BLOCK, True), ("Instagram API: {'code': 368, 'message': 'x'}", True), ("this content was deemed abusive", True), ("Your account has been disabled", True),
    ("{'message': 'Session has expired', 'code': 190, 'error_subcode': 463}", False), ("{'message': 'We limit how often you can post', 'code': 368}", True),
    ("{'message': 'Invalid OAuth access token - Cannot parse access token', 'code': 190}", False), ("{'code': 4, 'message': 'Application request limit reached'}", False),
    ("{'code': 9, 'error_subcode': 2207042, 'message': 'limit of posts'}", False), ("Read timed out", False)])
def test_only_an_account_error_counts(err, yes):
    assert guard.account_error(err) is yes


def test_one_account_error_stops_every_page(real_guard):
    assert real_guard.stopped() == ""
    assert real_guard.saw("karur", RuntimeError(BLOCK)) is True
    d = json.loads(real_guard.STOP_FILE.read_text(encoding="utf-8"))
    assert d["page"] == "karur" and not re.search(r"\d{6,}", d["why"])
    assert "karur" in real_guard.stopped()
    for p in ("karur", "salem"):
        with pytest.raises(real_guard.Stopped):
            real_guard.check(p)
    assert real_guard.saw("salem", RuntimeError(BLOCK)) is False      # the first reason stays


def test_a_normal_limit_does_not_stop_the_pages(real_guard):
    assert real_guard.saw("karur", RuntimeError("{'code': 4, 'message': 'Application request limit reached'}")) is False and not real_guard.STOP_FILE.exists()


def test_the_stop_of_another_repository_counts(real_guard, monkeypatch):
    monkeypatch.setattr(real_guard, "_read", lambda repo: "salem on 2027-01-02: code 190" if repo == "salem360" else "")
    assert "salem" in real_guard.stopped()


def test_nothing_is_collected_while_everything_is_stopped(real_guard):
    real_guard.saw("karur", RuntimeError(BLOCK))
    assert collect.posting_stopped() is True


def test_posting_runs_only_for_a_page_that_is_on(real_guard, monkeypatch):
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.setattr(real_guard, "off_pages", lambda: {})
    assert post.live_allowed() is not False and collect.posting_stopped() is False
    monkeypatch.setattr(real_guard, "off_pages", lambda: {p: "x" for p in post.PAGES})
    assert post.live_allowed() is False and collect.posting_stopped() is True
    monkeypatch.setattr(real_guard, "off_pages", lambda: {})
    real_guard.saw("karur", RuntimeError(BLOCK))
    assert post.live_allowed() is False


def test_nothing_goes_out_before_the_owner_starts(real_guard, monkeypatch, tmp_path):
    (tmp_path / "poster").mkdir()
    (tmp_path / "poster" / "HOLD").write_text("x", encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.setattr(post, "DRY", False)
    assert "not started" in guard.stopped() and not post.live_allowed()
    with pytest.raises(guard.Stopped):
        post.bridge_get("token", page=post.PAGE)
    (tmp_path / "poster" / "HOLD").unlink()
    assert guard.stopped() == ""


def test_only_the_owner_starts_again():
    y = (ROOT / ".github" / "workflows" / "start_again.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in y and "schedule" not in y and "started.json" in y


# ---------------------------------------------------------------- 15 a day, 15 minutes, power cut above

def test_the_numbers():
    np = CFG["news_poster"]
    assert np["on"] is True and np["day_max"] == np["hard_max"] == np["ramp"]["max"] == 15 and "crime_max" not in np and np["spacing_min"] == CFG["posting"]["spacing_min"] == CFG["posting"]["urgent_gap_min"] == CFG["time_shape"]["cut_gap_min"] == 15
    assert CFG["posting"]["gap_for_all"] is True
    assert (np["reel_max"] + np["poster_max"]) >= 15
    y = CFG["youtube_upload"]
    assert y["per_day"] == 4 and CFG["yt_daily_max"] == 10 and CFG["fb_daily_max"] == 10 and CFG["fb_cut_reserve"] == 3
    assert CFG["daily_posts"] == {"rasipalan": False, "gold": False} or not any(v for k, v in CFG["daily_posts"].items() if k in ("rasipalan", "gold"))
    assert CFG["ai_label_must"] is True and sorted(CFG["calm_only"]) == ["facebook", "youtube"]


def test_a_post_before_the_gap_is_over_is_not_published(monkeypatch):
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setattr(post, "MANUAL", False)
    monkeypatch.setattr(post, "CONFIG", newsposter.day_plan(dict(CFG, news_poster=dict(CFG["news_poster"], on=True))) if os.environ.get("NEWS_POSTER") == "1" else
                        CFG)
    monkeypatch.setattr(post, "cap_wait", lambda row, page: "")
    cut = {"story_id": "RN-1", "headline_ta": "நாளை மின்தடை", "category": "power cut"}
    news = {"story_id": "RN-2", "headline_ta": "பழைய பேருந்து நிலையத்தில் புதிய நூலகம்", "category": "general"}
    monkeypatch.setattr(post, "IG_FEED_FAILED", type(post.IG_FEED_FAILED)())
    for mins, cut_held, news_held in ((5, True, True), (14, True, True), (16, False, False)):      # 15 minutes, a power cut too
        monkeypatch.setattr(post, "minutes_since_last_post", lambda page, m=mins: m)
        monkeypatch.setattr(post, "minutes_since_posted_record", lambda page, m=mins: m)
        assert [post.gap_not_over(r, "karur", fresh=True) for r in (cut, news)] == [cut_held, news_held]


def test_an_unknown_gap_waits(monkeypatch):
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setattr(post, "MANUAL", False)

    def broken(page):
        raise RuntimeError("feed not read")
    monkeypatch.setattr(post, "minutes_since_last_post", broken)
    assert post.gap_not_over({"story_id": "RN-2", "headline_ta": "இலவச பயிற்சி முகாம்"}, "karur", fresh=True) is True


def test_an_unreadable_feed_waits(monkeypatch):
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setattr(post, "MANUAL", False)
    monkeypatch.setattr(post, "minutes_since_last_post", lambda page: 1e9)      # what a feed that cannot be read gives
    monkeypatch.setattr(post, "minutes_since_posted_record", lambda page: 1e9)
    monkeypatch.setattr(post, "cap_wait", lambda row, page: "")
    row = {"story_id": "RN-2", "headline_ta": "நாளை மின்தடை", "category": "power cut"}
    monkeypatch.setattr(post, "IG_FEED_FAILED", {"karur"})
    assert post.gap_not_over(row, "karur", fresh=True) is True
    monkeypatch.setattr(post, "IG_FEED_FAILED", set())
    assert post.gap_not_over(row, "karur", fresh=True) is False


def test_the_hour_counts_after_a_carousel_too(monkeypatch, tmp_path):
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    t = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=10)
    (tmp_path / f"{t:%Y%m%d-%H%M%S}-karur-CAR-20270101-1230-1.json").write_text("{}", encoding="utf-8")
    assert post.minutes_since_posted_record("karur") < 12
    src = (ROOT / "poster" / "lowcar.py").read_text(encoding="utf-8")
    assert src.index("P.gap_not_over(") < src.index("post_one(now_rows")


def test_every_page_starts_slowly(monkeypatch, tmp_path):
    monkeypatch.setenv("GUARD_TEST", "0")
    monkeypatch.setenv("NEWS_POSTER", "1")
    monkeypatch.setenv("NEWS_RAMP_DAY", "")
    monkeypatch.setattr(guard, "STARTED", tmp_path / "started.json")
    today = dt.datetime.now(IST).date().isoformat()
    monkeypatch.setattr(guard, "_far", lambda repo, path: {"day": today} if repo == "salem360" else {})      # started again in Salem's repository
    monkeypatch.setattr(post, "DAY_MAX", 15)
    monkeypatch.setattr(post, "SOFT_CAP", 15)
    post.slow_start()
    assert (post.DAY_MAX, post.SOFT_CAP) == (15, 15)      # owner 31 Dec, evening: 15 from the first day
    monkeypatch.setattr(guard, "_far", lambda repo, path: {})
    assert guard.started_day() == ""


def test_the_other_repositories_are_asked_again(monkeypatch):
    calls = []
    monkeypatch.setattr(guard, "_SEEN", {})
    monkeypatch.setattr(guard, "_far", lambda repo, path: calls.append(repo) or ({"page": "salem", "why": "code 190"} if len(calls) > 1 else {}))
    assert guard._read("salem360") == "" and guard._read("salem360") == "" and len(calls) == 1
    guard._SEEN["salem360"] = (0, "")
    assert "salem" in guard._read("salem360")


def test_three_crime_news_a_day(monkeypatch, tmp_path):
    """no limit since 2 Jan 2027 (the news score decides); it is there again with news_poster.crime_max in the config"""
    monkeypatch.setenv("NEWS_POSTER", "1")
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    now = dt.datetime(2027, 1, 5, 12, 0, tzinfo=IST)
    crime = {"story_id": "RN-9", "headline_ta": "கஞ்சா விற்ற ஒருவர் கைது"}

    def posted(n):
        t = dt.datetime(2027, 1, 5, 2 + n, 0, tzinfo=dt.timezone.utc)
        (tmp_path / f"{t:%Y%m%d-%H%M%S}-karur-RN-{n}.json").write_text(json.dumps({"headline": "வீட்டின் பூட்டை உடைத்து திருட்டு"}), encoding="utf-8")
    import timeshape
    posted(0)
    name = next(tmp_path.glob("*.json")).name
    if timeshape.stamp_of(name) is None:
        pytest.skip("another file name on this page")
    posted(1)
    assert post.crime_wait(crime, "karur", now) == ""
    posted(2)
    assert post.crime_wait(crime, "karur", now) == ""      # as the config is now
    monkeypatch.setitem(post.CONFIG["news_poster"], "crime_max", 3)
    assert "3 crime news" in post.crime_wait(crime, "karur", now)
    assert post.crime_wait({"story_id": "RN-8", "headline_ta": "இலவச மருத்துவ முகாம்"}, "karur", now) == ""
    assert post.crime_wait(crime, "karur", now + dt.timedelta(days=1)) == ""


def test_slow_start(monkeypatch, tmp_path):
    c = {"day_max": 15, "hard_max": 15, "ramp": {"from": "2027-01-02", "days": 4, "max": 10}}
    d = dt.date
    monkeypatch.setattr(newsposter, "HERE", tmp_path)
    assert newsposter.ramp(c, d(2027, 1, 1)) == {}
    assert newsposter.ramp(c, d(2027, 1, 2)) == newsposter.ramp(c, d(2027, 1, 5)) == {"day_max": 10, "hard_max": 10}
    assert newsposter.ramp(c, d(2027, 1, 6)) == {} and newsposter.ramp({"day_max": 15}, d(2027, 1, 2)) == {}
    c["ramp"]["from"] = ""
    assert newsposter.ramp(c, d(2027, 1, 2)) == {}
    (tmp_path / "started.json").write_text('{"day": "2027-02-01"}', encoding="utf-8")
    assert newsposter.ramp(c, d(2027, 2, 3))["hard_max"] == 10


# ---------------------------------------------------------------- Facebook and YouTube: no sensitive news

SENSITIVE = ["கஞ்சா விற்ற ஒருவர் கைது", "கோவிலில் உண்டியல் உடைத்து திருட்டு", "பஸ் மோதி முதியவர் உயிரிழப்பு", "தனியார் பஸ் டிரைவர் மீது நடவடிக்கை", "10 வயது சிறுமி மாயம்",
             "கிணற்றில் ஆண் உடல் மீட்பு", "லஞ்சம் வாங்கிய அதிகாரி கைது", "கடைக்கு சீல் வைத்த அதிகாரிகள்", "இருதரப்பு மோதல்: 3 பேர் காயம்",
             "எம்எல்ஏ செந்தில் ஆய்வு", "எம்.பி. பேட்டி: மத்திய அரசு மீது புகார்"]
GENERAL = ["நாளை மின்தடை பகுதிகள்", "இலவச தையல் பயிற்சி: ஜனவரி 10 கடைசி நாள்", "கோவில் கும்பாபிஷேகம் கோலாகலம்", "தக்காளி விலை கிலோ ரூ.20 ஆக குறைவு", "வேலைவாய்ப்பு முகாம்: 500 பணியிடங்கள்",
           "கனமழை எச்சரிக்கை: பள்ளிகளுக்கு விடுமுறை", "புதிய பஸ் வழித்தடம் தொடக்கம்", "எம்பிராய்டரி இலவச பயிற்சி"]


@pytest.mark.parametrize("head", SENSITIVE)
def test_sensitive_news_stays_on_instagram(head, monkeypatch):
    monkeypatch.setenv("CALM_ONLY_OFF", "0")
    assert calmnews.keep_off("facebook", head) and calmnews.keep_off("youtube", head)


@pytest.mark.parametrize("head", GENERAL)
def test_general_news_goes_everywhere(head, monkeypatch):
    monkeypatch.setenv("CALM_ONLY_OFF", "0")
    assert calmnews.keep_off("facebook", head) == ""


def test_an_error_in_the_check_keeps_the_news_off(monkeypatch):
    monkeypatch.setenv("CALM_ONLY_OFF", "0")
    monkeypatch.setattr(calmnews, "sensitive", lambda c: 1 / 0)
    assert calmnews.keep_off("facebook", "x").startswith("not checked")


def test_no_facebook_for_a_page_that_is_off(monkeypatch):
    import facebook
    monkeypatch.setenv("FB_PAGE_ID_TIRUPUR", "1")
    monkeypatch.setenv("FB_TOKEN_TIRUPUR", "t")
    monkeypatch.setenv("FB_PAGE_ID_KARUR", "1")
    monkeypatch.setenv("FB_TOKEN_KARUR", "t")
    assert facebook.creds("tirupur") is None and facebook.creds("karur") == ("1", "t")


def test_every_job_that_asks_instagram_can_save_the_stop():
    for f in ("post", "comments", "ig_comments", "promo", "youtube", "linkdm", "insights", "lowcar"):
        p = ROOT / ".github" / "workflows" / f"{f}.yml"
        if p.exists():
            assert "contents: write" in p.read_text(encoding="utf-8"), f


# ---------------------------------------------------------------- the choice of the news

def test_the_picker_uses_the_score_of_all_pages(monkeypatch):
    monkeypatch.setattr(learned, "news_score", lambda t, data=None: (0.5, "all 7 pages"))
    monkeypatch.setattr(learned, "engine_score", lambda t, data=None: (9.0, "own"))
    assert CFG["pick_score"]["shared"] is True
    assert learned.pick_score("கோவில் விழா") == (0.5, "all 7 pages")
    s, why = learned.pick_score("100% மானியத்தில் ஆழ்துளை கிணறு: ஜனவரி 10 கடைசி")
    assert s == pytest.approx(0.5 + CFG["pick_score"]["useful_weight"]) and "useful" in why


def test_useful_news():
    assert learned.useful("5 ஆடுகள் இலவசம்: ரூ.20 ஆயிரம் மதிப்பு") == 1.0
    assert learned.useful("ஆசிரியர் பணியிடம்: 200 பேர் தேர்வு") == .7
    assert learned.useful("பட்டாசு கடை அமைக்க இடம்") == 0 and learned.useful("அமைச்சர் பேச்சு") == 0


# ---------------------------------------------------------------- pictures

def test_sensitive_news_gets_a_drawn_picture():
    scene = "A closed jewellery shop with a bent shutter in the early light. Professional DSLR, 35 mm, eye level. The street is empty and a police jeep stands at the kerb."
    p = collect.scene_prompt(scene, "நகைக்கடையில் 10 பவுன் திருட்டு")
    assert p.startswith("Hand-painted") and "clearly a drawing" in p and "Photorealistic" not in p and "DSLR" not in p and "bent shutter" in p and "No text" in p
    q = collect.scene_prompt(scene, "இலவச தையல் பயிற்சி தொடக்கம்")
    assert "Photorealistic" in q and "clearly a drawing" not in q
    import imagegen
    assert "Realistic news photograph" not in imagegen.short_prompt(p, 400) and "bent shutter" in imagegen.short_prompt(p, 400, plain=True)
    assert "no attack" in " ".join(collect.BRIEF_SYSTEM.split())


# ---------------------------------------------------------------- texts

def test_link_is_asked_as_a_comment_and_a_message_works_too():
    """owner 31 Dec, evening: 'say comment LINK'; the message stays a second way, so nothing is given ONLY for a public comment (Meta's spam rule)"""
    assert "LINK என்று comment பண்ணுங்க" in post.LINK_LINE and "DM" in post.LINK_LINE and "source link" in post.LINK_LINE
    assert not re.search(r"comment|கமெண்ட்", post.FIX_LINE, re.I) and "DM" in post.FIX_LINE      # a correction is asked in private
    r4 = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
    assert "LINK</u> என்று<br>Comment" in r4 and "LINK</u> என்று<br>DM" not in r4
    import linkdm
    assert "தானியங்கி" in linkdm.words({"u": "https://example.com/a"}) and "தானியங்கி" in linkdm.ASK_WHICH


def test_the_writer_knows_the_headline_and_police_rules():
    t = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
    assert t.count("HEADLINE THAT IS READ (31 Dec") == 1 and t.count("POLICE STATEMENTS (31 Dec") == 1


def test_the_poster_leaves_the_service_lines_out():
    body = "ஜனவரி 5 முதல் 10 வரை முகாம் நடக்கிறது. தினமும் காலை 9 மணிக்கு தொடங்கும்."
    cap = ("இலவச மருத்துவ முகாம் தொடக்கம்\n\n📰 முழு விவரம்:\n" + body + "\n\n⚖️ இந்தத் தீர்ப்பு மேல்முறையீட்டுக்கு உட்பட்டது.\n\n" + post.LINK_LINE
           + "\n\n📰 Source: தினமணி (29 டிசம்பர் 2026)\n\n📍 கரூர் | 29 டிசம்பர் 2026")
    _, points = newsposter.story(cap)
    assert len(points) == 2 and not re.search(r"Source|தீர்ப்பு|LINK", " ".join(points))


def test_an_office_fine_is_no_verdict():
    import legal
    assert not legal.CONVICTED.search("வாகனங்களுக்கு வருவாய் அலுவலர் ரூ.2,74,000 அபராதம் விதித்தார்")
    assert legal.CONVICTED.search("30 பேருக்கு நீதிமன்றம் ரூ.3 லட்சம் அபராதம் விதித்தது") and legal.CONVICTED.search("ரூ.5 ஆயிரம் அபராதம் விதித்து நீதிபதி உத்தரவு")
    assert legal.CONVICTED.search("இளைஞருக்கு 10 ஆண்டு சிறை")


# ---------------------------------------------------------------- the list for the 4 PM mail

def test_the_day_list(tmp_path):
    import daylist
    f, now = tmp_path / "d.json", dt.datetime(2027, 1, 5, 9, 0, tzinfo=IST)
    it = {"url": "https://a.in/1", "title": "இலவச மருத்துவ முகாம் நாளை", "source": "Dinamani"}
    assert daylist.add([it, it, {"url": "x", "title": "no link here"}], f, now) == 1
    assert daylist.add([], f, now + dt.timedelta(days=4)) == 0


@pytest.mark.skipif(not (ROOT / "poster" / "evening.py").exists(), reason="the mails are sent from the Namakkal repository")
def test_the_four_o_clock_mail():
    import watchdog
    now = dt.datetime(2027, 1, 5, 16, 1, tzinfo=IST)
    assert watchdog.evening_due(now, [], {}) is True
    assert watchdog.evening_due(now, [], {"namakkal": "2027-01-05"}) is False
    assert watchdog.evening_due(now.replace(hour=15), [], {}) is False and watchdog.evening_due(now, None, {}) is False
    import evening
    assert len({p for _, p in evening.PAGES}) == len(evening.PAGES) >= 11
    assert '"30 10 * * *"' in (ROOT / ".github" / "workflows" / "evening.yml").read_text(encoding="utf-8")      # 16:00 IST
    since, until = evening.window(now)
    assert (until - since, until.hour) == (dt.timedelta(days=1), 16)


@pytest.mark.skipif(not (ROOT / "poster" / "evening.py").exists(), reason="the mails are sent from the Namakkal repository")
def test_the_mail_lists_the_most_promising_news_first(monkeypatch):
    """owner 31 Dec, evening: 'in the order of priority, the category beside each news, with its link and the prompt'"""
    import evening
    import learned
    now = dt.datetime(2027, 1, 5, 16, 1, tzinfo=IST)
    heads = {"பூங்காவில் மரக்கன்று நடும் விழா": .1, "கடன் தொல்லையால் ஒருவர் தற்கொலை": 3.0, "வீட்டின் பூட்டை உடைத்து 20 பவுன் நகை திருட்டு": .9, "இலவச தையல் இயந்திரம் பெற விண்ணப்பிக்கலாம்": 1.4}
    found = {str(i): {"t": t, "u": f"https://a.in/{i}", "s": "Dinamani", "at": "2027-01-05T10:00:00+05:30"} for i, t in enumerate(heads)}
    monkeypatch.setattr(evening, "_json", lambda repo, path, empty: found)
    monkeypatch.setattr(evening, "filed_rows", lambda *a: [])
    monkeypatch.setattr(evening.pr, "posted_records", lambda *a: ([], []))
    monkeypatch.setattr(learned, "pick_score", lambda t: (heads[t], ""))
    d = evening.day_of("salem360-autopost", "salem", *evening.window(now))
    assert [v["no"] for v in d["left"]] == [1, 2, 3, 4] and d["left"][0]["t"].startswith("இலவச") and "திருட்டு" in d["left"][1]["t"] and "தற்கொலை" in d["left"][3]["t"]
    subject, text, body = evening.email("salem", d, evening.window(now)[1])
    doc = evening.document("salem", "salem360-autopost", d, evening.window(now)[1])
    assert "4 PM" in subject and "2. 🔥 [குற்றம்] வீட்டின் பூட்டை" in text and "https://a.in/2" in body and "🔥 4" not in text
    assert "```text" in doc and "2. [குற்றம்] வீட்டின் பூட்டை" in doc and "https://a.in/2" in doc


@pytest.mark.skipif(not hasattr(post, "collab_with"), reason="Namakkal's own rule")
def test_rasipuram_news_goes_on_namakkal_while_rasipuram_is_off():
    assert post.pages_of({"headline_ta": "ராசிபுரத்தில் இலவச முகாம்", "headline_en": "Free camp in Rasipuram", "location": "Rasipuram", "post_to": "Rasipuram 360"}) == ["namakkal"]
    assert post.collab_with() == ""


# ---------------------------------------------------------------- the day plan: 15 places over the whole day, the best news first
def _plan_day(monkeypatch, tmp_path, plan=(["06:00", 3], ["09:00", 6], ["12:00", 8], ["15:00", 10], ["18:00", 12], ["21:00", 14], ["24:00", 15])):
    """the day plan is off since the night of 31 Dec (no day_plan in the config: the hours of news_poster.block_caps count); it stays usable"""
    if plan:
        monkeypatch.setitem(post.CONFIG["time_shape"], "day_plan", [list(x) for x in plan])
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    monkeypatch.setattr(post, "SOFT_CAP", 15)
    for f in ("is_power_cut", "is_manual", "is_priority_news", "must_go", "prime_urgent"):
        monkeypatch.setattr(post, f, lambda r, *a, f=f: bool(r.get(f)))
    page = post.PAGE
    day = dt.datetime(2027, 1, 5, tzinfo=post.IST)

    def out(n, kind="RN"):
        for i in range(n):
            t = (day + dt.timedelta(minutes=10 + 5 * i)).astimezone(dt.timezone.utc)
            (tmp_path / f"{t:%Y%m%d-%H%M%S}-{page}-{kind}-{i}.json").write_text(json.dumps({"headline": "பூங்கா திறப்பு"}), encoding="utf-8")
    return page, out, lambda h, **k: post.block_wait(dict({"headline_ta": "கோவில் விழா"}, **k), page, day.replace(hour=h))


def test_the_evening_keeps_its_places(monkeypatch, tmp_path):
    page, out, wait = _plan_day(monkeypatch, tmp_path)
    out(10)
    assert "day plan" in wait(14) and wait(16) == "" and wait(14, prime_urgent=True) == ""      # an accident / a warning may go two in front
    out(12)
    assert "day plan" in wait(16) and wait(18) == ""      # 12 until 18:00, the evening has its own three
    assert wait(16, prime_urgent=True) and wait(16, is_power_cut=True) == ""      # nobody takes the evening's places, a power cut never waits
    out(14)
    assert wait(18) and wait(18, prime_urgent=True) == "" and wait(22) == ""
    plan = post.CONFIG["time_shape"]["day_plan"]
    assert plan[-1] == ["24:00", post.newsposter.settings(post.CONFIG)["day_max"]] and [x[1] for x in plan] == sorted(x[1] for x in plan)


def test_the_plan_shrinks_in_the_first_days(monkeypatch, tmp_path):
    page, out, wait = _plan_day(monkeypatch, tmp_path)
    monkeypatch.setattr(post, "SOFT_CAP", 10)
    out(8)
    assert wait(16) and wait(18) == ""      # 10 a day: 8 until 18:00
    out(10)
    assert wait(23)


def test_a_free_place_of_the_morning_is_not_lost(monkeypatch, tmp_path):
    page, out, wait = _plan_day(monkeypatch, tmp_path)
    out(2)
    assert wait(13) == ""      # only two in the morning: the afternoon may catch up, one an hour


def test_a_carousel_is_one_of_the_fifteen(monkeypatch, tmp_path):
    page, out, wait = _plan_day(monkeypatch, tmp_path)
    out(14)
    out(1, "CAR")
    assert post.news_today(page, dt.datetime(2027, 1, 5, 20, tzinfo=post.IST)) == 15


def test_the_best_waiting_news_goes_first(monkeypatch):
    monkeypatch.setattr(post, "ready", lambda r: True)
    monkeypatch.setattr(post, "carousel_hold", lambda r, *a: False)
    monkeypatch.setattr(post, "is_must_topic", lambda r: False)
    monkeypatch.setattr(post, "is_power_cut", lambda r: r["story_id"] == "cut")
    monkeypatch.setattr(post, "_plan_score", lambda r: r.get("s", 0))
    monkeypatch.setattr(post, "age_hours", lambda r: r.get("a", 1))
    rows = [{"story_id": "weak-old", "s": -.5, "a": 9}, {"story_id": "best", "s": 1.2}, {"story_id": "good-old", "s": 1.1, "a": 8}, {"story_id": "cut", "s": -2}]
    assert [r["story_id"] for r in post.pick_all(rows)] == ["cut", "good-old", "best", "weak-old"]


# ---------------------------------------------------------------- the collection rounds share the day (research_free/dayplan.py)
PLAN = {"round_top": "0=2,4=4,8=3,12=2,16=2,20=2", "crime_max": 3}


def test_a_round_never_writes_the_places_of_the_evening():
    import dayplan as D
    assert [D.places(PLAN, h, 0) for h in (0, 5, 8, 12, 16, 20)] == [3, 7, 10, 12, 14, 16]
    assert D.places(PLAN, 5, 9) == 0 and D.places(PLAN, 16, 8) == 6      # what the morning did not write is still open
    assert D.places(PLAN, 20, 14) == 2 and D.places(PLAN, 20, 16) == 0


def test_crime_news_over_the_limit_is_not_written():
    import dayplan as D
    c, n = {"title": "வீட்டில் நகை திருட்டு: வாலிபர் கைது"}, {"title": "அரசு பள்ளியில் அறிவியல் கண்காட்சி"}
    assert D.is_crime(c["title"]) and not D.is_crime(n["title"])
    keep, held = D.hold_crime([c, c, n, c, n, c], D.crime_left(PLAN, 0))
    assert keep == [c, c, n, n] and len(held) == 2      # two a round
    assert D.hold_crime([c, n], D.crime_left(PLAN, 4)) == ([n], [c])      # four written today: one more than the three that may post
    assert D.hold_crime([c, n], D.crime_left({}, 9)) == ([c, n], [])


def test_a_must_topic_stays_inside_the_count():
    import dayplan as D
    assert D.with_must(list("abcdef"), 4, ["e", "f"]) == ["a", "b", "e", "f"]
    assert D.with_must(list("abcdef"), 4, ["a", "b", "f"]) == ["a", "b", "c", "d"]      # half of the places have one already
    assert D.with_must(list("ab"), 0, ["b"]) == []


def test_the_rounds_of_today_are_counted():
    import dayplan as D
    r = {"2027-01-05_00": {"decided": {"ids": ["1", "2", "3"], "topics": {"1": "power_cut", "2": "crime", "3": "civic"}, "crime": 2}},
         "2027-01-05_04": {"decided": None}, "2027-01-04_20": {"decided": {"ids": ["9"], "topics": {}, "crime": 1}}}
    assert D.today(r, "2027-01-05") == (2, 2)
    assert D.plan() == {} and os.environ["NEWS_POSTER"] == "0"      # off in the older tests


def test_the_day_plan_is_on_and_used(monkeypatch):
    import dayplan as D
    monkeypatch.setenv("NEWS_POSTER", "1")
    p = D.plan()
    assert "crime_max" not in p and sum(int(x.split("=")[1]) for x in p["round_top"].split(",")) == p["day_max"] and p["round_top"] == PLAN["round_top"]
    f = ROOT / "research_free" / "pick.py"
    src = (f if f.exists() else ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
    assert "dayplan.places(" in src and "dayplan.crime_left(" in src


def test_an_urgent_news_can_have_a_shorter_gap(monkeypatch):
    """owner 31 Dec, evening: 'one hour is not fixed - a news must be out before the others have it'"""
    calm, urgent = {"story_id": "RN-1", "headline_ta": "பூங்கா திறப்பு"}, {"story_id": "RN-2", "headline_ta": "லாரி மோதி விபத்து"}
    monkeypatch.setattr(post, "goes_first", lambda r: False)
    monkeypatch.setattr(post, "prime_urgent", lambda r: r is urgent)
    assert (post.gap_min(calm, 15), post.gap_min(urgent, 15)) == (15, 15)      # owner 31 Dec, night: the same for all
    monkeypatch.setitem(post.CONFIG["posting"], "spacing_min", 45)
    monkeypatch.setitem(post.CONFIG["posting"], "urgent_gap_min", 20)
    assert (post.gap_min(calm, 45), post.gap_min(urgent, 45), post.gap_min(urgent, 10)) == (45, 20, 10)
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setattr(post, "MANUAL", False)
    monkeypatch.setattr(post, "cap_wait", lambda *a: "")
    monkeypatch.setattr(post, "minutes_since_posted_record", lambda p: 1e9)
    monkeypatch.setattr(post, "IG_FEED_FAILED", type(post.IG_FEED_FAILED)())      # an older test may have left a page there
    for minutes, held in ((15, (True, True)), (30, (True, False)), (50, (False, False))):      # the feed counts a post made by hand too
        monkeypatch.setattr(post, "minutes_since_last_post", lambda p, m=minutes: m)
        assert (post.gap_not_over(calm, post.PAGE, fresh=True), post.gap_not_over(urgent, post.PAGE, fresh=True)) == held, minutes


# ---------------------------------------------------------------- owner 31 Dec, night: 15 minutes after every post, only the important news of the day
def test_nothing_is_written_that_can_not_go_out_today(monkeypatch, tmp_path):
    """places of the day used = posted today + ready and waiting; a power cut, a held news, a posted one and an old one do not count"""
    import dayplan as D
    now = dt.datetime(2027, 1, 5, 8, 20, tzinfo=post.IST)
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    monkeypatch.setattr(post, "is_power_cut", lambda r: r["story_id"] == "RN-cut")
    monkeypatch.setattr(post, "skip_reason", lambda r: "held" if r["story_id"] == "RN-held" else "")
    page = post.PAGE
    for h in (1, 5):
        t = now.replace(hour=h).astimezone(dt.timezone.utc)
        (tmp_path / f"{t:%Y%m%d-%H%M%S}-{page}-RN-{h}.json").write_text(json.dumps({"headline": "பூங்கா திறப்பு"}), encoding="utf-8")
    row = lambda i, filed="5 Jan 2027, 04:40", **k: dict({"story_id": f"RN-{i}", "researched": filed, "headline_ta": "பூங்கா திறப்பு", "post_status": "Queued"}, **k)      # noqa: E731
    rows = [row(11), row(12, "4 Jan 2027, 20:40"), row("cut"), row("held"), row(5), row(13, "4 Jan 2027, 04:40"), row(14, **{page + "_link": "https://www.instagram.com/p/x/"})]
    assert D.taken(rows, page, now) == 4      # two posted, two waiting
    assert D.places(PLAN, 8, 4) == 6 and D.places(PLAN, 8, 10) == 0
    monkeypatch.setattr(post, "news_today", lambda *a: 1 / 0)
    assert D.taken(rows, page, now) is None      # not known: the round counts what was written today


def test_the_round_asks_for_the_waiting_news():
    f = ROOT / "research_free" / "pick.py"
    src = (f if f.exists() else ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
    assert f'"{post.PAGE}"' in src[src.index("dayplan.taken("):][:120] and src.index("dayplan.taken(") < src.index("dayplan.places(")


def test_the_hours_of_30_december(monkeypatch, tmp_path):
    """an ordinary news waits only when its part of the day is full; an urgent one and a power cut never wait for that"""
    page, out, wait = _plan_day(monkeypatch, tmp_path, None)
    caps = CFG["news_poster"]["block_caps"]
    assert [b["max"] for b in caps] == [4, 6, 5, 3, 5, 5, 2] and not any(b.get("per_hour") for b in caps) and "day_plan" not in CFG["time_shape"]
    monkeypatch.setitem(post.CONFIG["time_shape"], "block_caps", caps)
    out(3)
    assert wait(5) == ""
    out(4)
    assert wait(5) and wait(7) == "" and wait(5, prime_urgent=True) == "" and wait(5, is_power_cut=True) == ""


# ---------------------------------------------------------------- owner 31 Dec, night: after an error nothing is tried again at once, only 15 minutes later
TEMP = "Instagram 1/media: {'message': 'An unexpected error has occurred. Please retry your request later.', 'is_transient': True, 'code': 2}"


def test_after_an_error_the_next_try_is_15_minutes_later(monkeypatch, tmp_path):
    import facebook
    import ytupload
    assert post.RETRY_PLAN_MIN == (15, 15, 15, 15, 15, 60) and post.CUT_RETRY_MIN == 15 and CFG["ig_retry_wait_min"] == 15
    assert facebook.RETRY_WAIT_MIN == ytupload.RETRY_WAIT_MIN == 15
    monkeypatch.setattr(post, "CACHE", tmp_path)
    monkeypatch.setattr(post, "LIMIT", {})
    post.report_failure({"story_id": "RN-9", "row": 3, "headline_ta": "பூங்கா திறப்பு"}, "reel", TEMP)
    until = dt.datetime.fromisoformat(json.loads(post.ig_pause_file(post.PAGE).read_text(encoding="utf-8"))["until"])
    assert 14 < (until - dt.datetime.now(dt.timezone.utc)).total_seconds() / 60 <= 15 and post.ig_pause_kind(post.PAGE) == "retry"      # the whole page waits


def test_a_temporary_error_is_not_answered_with_another_request(monkeypatch):
    """before: the same post was sent again at once without the location / the alt text / by its link"""
    calls = []

    def ig(method, path, token, **k):
        calls.append(path)
        raise RuntimeError(TEMP)
    monkeypatch.setattr(post, "ig", ig)
    monkeypatch.setattr(post, "LOC_ID", "123")
    monkeypatch.setattr(post, "ig_account", lambda t: ("1", "x"))
    with pytest.raises(Exception):
        post.create_with_collab("1", "t", {"media_type": "REELS", "caption": "x"}, False)
    assert len(calls) == 1
    calls.clear()
    with pytest.raises(Exception):
        post.publish_carousel("t", ["https://x.in/1.jpg", "https://x.in/2.jpg"], "x", False, alt="x")
    assert len(calls) == 1
    calls.clear()
    monkeypatch.setitem(post.CONFIG, "first_comment", True)
    monkeypatch.setattr(post, "source_comment", lambda *a, **k: "x")
    monkeypatch.setattr(post, "remember_comment", lambda *a, **k: None)
    post.first_comment("t", "77", "RN-9", {"story_id": "RN-9"})
    assert len(calls) == 1


def test_a_wrong_location_still_goes_without_it(monkeypatch):
    calls = []

    def ig(method, path, token, **k):
        calls.append("location_id" in k)
        if "location_id" in k:
            raise RuntimeError("Instagram 1/media: {'message': 'Invalid parameter location_id', 'code': 100}")
        return {"id": "9"}
    monkeypatch.setattr(post, "ig", ig)
    monkeypatch.setattr(post, "LOC_ID", "123")
    assert post.create_with_collab("1", "t", {"media_type": "REELS", "caption": "x"}, False)[0] == "9" and calls == [True, False]
