"""owner 31 Dec: no public article link; who comments LINK gets it as one private message (poster/linkdm.py). The caption, the first comment, the reel's voice
(before the follow line) and its end card say so."""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for d in ("poster", "research_free", "reel"):
    sys.path.insert(0, str(ROOT / d))
import linkdm  # noqa: E402
import post    # noqa: E402

LINK = "https://www.dinamalar.com/news/x/1"


def row(head="பேருந்து நிலையத்தில் புதிய நேர அட்டவணை", **kw):
    return dict({"story_id": "RN-1", "headline_ta": head, "caption": head + "\nவிவரம் இதோ.\n#Namakkal", "source": LINK, "published": "2026-12-30T10:00:00+05:30",
                 "reel_script": "அ ஆ. இ ஈ. உ ஊ."}, **kw)


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setitem(post.CONFIG, "link_ask", True)


def test_config_is_on():
    assert json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["link_ask"] is True


@pytest.mark.parametrize("head,ok", [("வீட்டில் நகை திருடிய 2 பேர் கைது", True), ("டிஎன்பிஎஸ்சி குரூப் 4 தேர்வு: விண்ணப்பிக்க ஜனவரி 20 கடைசி நாள்", True),
                                     ("லாரி மோதி தொழிலாளி உயிரிழப்பு", True), ("கடன் தொல்லையால் ஒருவர் தற்கொலை", False),
                                     ("நாளை மின்தடை: பகுதிகள் விவரம்", False)])
def test_who_offers_the_link(head, ok):
    assert post.link_ask(row(head)) is ok


def test_no_source_no_offer_and_the_switch():
    assert not post.link_ask(row(source=""))
    post.CONFIG["link_ask"] = False
    assert not post.link_ask(row())
    assert "🔗 " + LINK in post.source_comment(row())


def test_caption_and_comment_carry_the_line_not_the_link():
    cap, com = post.with_source("தலைப்பு\n#Namakkal", row()), post.source_comment(row())
    for t in (cap, com):
        assert LINK not in t and post.LINK_LINE in t
    assert "📰 Source: " in cap and cap.index("📩") < cap.index("📰") < cap.index("#")
    paper = com.split("\n")[0]
    assert paper.startswith("📰 தினமலர்") and "செய்தியின் அடிப்படையில் இந்த நியூஸ்" in paper and "30" in paper      # which paper, which day
    assert post.FIX_LINE in com and post.FAIR_LINE not in com and post.is_source_comment(com)
    assert "🔗 " + LINK in post.source_comment(row(), link_shown=True)      # YouTube and Facebook send no private message
    crime = post.source_comment(row("நகைக்கடையில் திருட்டு: ஒருவர் கைது"))
    assert post.FAIR_LINE in crime and post.LINK_LINE in crime
    assert post.source_comment(row("நாளை மின்தடை: பகுதிகள் விவரம்")) == ""


def test_every_news_gives_its_link_to_who_asks(monkeypatch):
    """owner 31 Dec, night: 'whoever asks for the link gets it, whatever the news is'; only our own public comment never leads to a child's name"""
    bad = row("போக்சோ வழக்கில் ஒருவர் கைது")
    import allnews
    monkeypatch.setattr(allnews, "article_any", lambda u: {"text": "மாலதி (14) என்ற சிறுமிக்கு பாலியல் தொல்லை கொடுத்தவர் கைது செய்யப்பட்டார். " * 4})
    post._ARTICLE_TEXT.clear()
    assert post.child_shown(bad) and post.link_ask(bad) and post.LINK_LINE in post.source_comment(bad)
    public = post.source_comment(bad, link_shown=True)      # YouTube, Facebook
    assert LINK not in public and "📩" not in public
    for head in ("நாளை மின்தடை: பகுதிகள் விவரம்", "கடன் தொல்லையால் ஒருவர் தற்கொலை"):      # these do not offer it, but who asks gets it
        assert not post.link_ask(row(head)) and post.link_known(row(head)) and post.link_info(row(head))["source"] == LINK
    assert not post.link_known(row(source="")) and post.link_info(row(source="")) == {}


def test_the_message_has_the_owner_s_form():
    """owner 31 Dec, night: not the bare link - paper, date, link, our video, one line for this kind of news, the page"""
    crime = post.link_info(row("நகைக்கடையில் திருட்டு: ஒருவர் கைது"))
    assert "தினமலர்" in crime["paper"] and crime["day"].endswith("2026") and crime["line"] == post.FAIR_LINE
    t = linkdm.words(linkdm.known(dict(crime, at="2026-12-31"), "https://www.instagram.com/reel/AbC/"), "trichy")
    assert t.split("\n\n") == [f"📰 News Source: {crime['paper']}\n📅 Date: {crime['day']}", f"🔗 {LINK}", "🎬 News Video: https://www.instagram.com/reel/AbC/",
                               post.FAIR_LINE, "- திருச்சி 360 (தானியங்கி பதில்)"]
    kinds = [post.link_info(row(h))["line"] for h in ("டிஎன்பிஎஸ்சி குரூப் 4 தேர்வு: விண்ணப்பிக்கலாம்", "லாரி மோதி தொழிலாளி உயிரிழப்பு", "நகைக்கடையில் திருட்டு: ஒருவர் கைது")]
    assert len(set(kinds)) == 3 and all(k and "\n" not in k for k in kinds)
    court = post.link_info(row("கொலை வழக்கில் வாலிபருக்கு ஆயுள் தண்டனை"))["line"]
    assert court and court != post.FAIR_LINE      # after a verdict 'not guilty until proven' is wrong
    assert set(linkdm.PAGE_TA) >= set(post.LABEL)


def test_a_message_is_never_longer_than_instagram_takes():
    tamil = linkdm.words({"u": "https://www.dinamani.com/2026/செய்தி", "l": post.FAIR_LINE}, "salem")
    assert "https://www.dinamani.com/2026/%E0%AE%9A" in tamil and post.FAIR_LINE in tamil      # a valid address, not cut at the first Tamil letter
    info = {"u": "https://www.dinamani.com/" + "செய்தி-" * 38, "p": "தினமணி", "n": "31 டிசம்பர் 2026", "l": post.FAIR_LINE, "a": "https://tnpsc.gov.in", "v": "https://www.instagram.com/reel/AbC/"}
    t = linkdm.words(info, "salem")
    assert len(t.encode()) <= linkdm.MAX_BYTES and info["u"] in t and info["l"] not in t


@pytest.mark.parametrize("head,card", [("கோவிலில் உண்டியல் திருட்டு", True), ("மதுபானக்கடை பூட்டை உடைத்து திருட முயற்சி", True), ("லாரி மோதி தொழிலாளி உயிரிழப்பு", True),
                                       ("கோவில் கும்பாபிஷேகம்: திரளான பக்தர்கள் பங்கேற்பு", False), ("டிஎன்பிஎஸ்சி குரூப் 4 தேர்வு: விண்ணப்பிக்கலாம்", False),
                                       ("கிறிஸ்துமஸ் விழா: தேவாலயங்களில் சிறப்புத் திருப்பலி", False), ("இலவச மருத்துவ முகாம்", False), ("நாளை மின்தடை: பகுதிகள் விவரம்", False),
                                       ("கிணற்றில் முதியவர் உடல் மீட்பு", True), ("மாயமான வாலிபர் உடல் கிணற்றில் மீட்பு", True)])
def test_the_end_card_is_for_sensitive_news_only(head, card):
    assert post.end_card(row(head)) is card


def test_official_site():
    assert post.official_site(row(caption="📝 Apply: https://tnpsc.gov.in/apply\n#x")) == "https://tnpsc.gov.in/apply"
    assert post.official_site(row(caption="www.tnpsc.gov.in இணையதளத்தில்")) == "https://www.tnpsc.gov.in"
    assert post.official_site(row()) == ""


def test_the_end_card_shows_it_and_the_voice_never_says_it():
    """owner 31 Dec, evening: 'do not say it, showing it is enough; the voice says only the follow message'"""
    import reel4
    src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
    assert "LINK" in reel4.link_box({"link_card": True}) and reel4.link_box({}) == ""
    assert "இரங்கல்" in reel4.link_box({"link_card": True, "mourn": True})
    assert reel4.max_seconds({"link_card": True}) == reel4.max_seconds({}) - reel4.LINK_HOLD_S      # the card's time never makes a reel longer than its limit
    assert reel4.end_ask({"dm_box": True, "cat": "குற்றம்"}) == "" and reel4.end_ask({"dm_box": True, "mourn": True}) and reel4.end_ask({"cat": "குற்றம்"})      # a crime against a child: no Send line
    assert "total = round(max(total, end_t + LINK_CARD_S), 3)" in src and reel4.LINK_CARD_S >= 4
    code = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    assert '"link_card": end_card(row) and link_ask(row)' in code
    assert "link_say" not in src + code and "LINK_SAY" not in src + code


@pytest.mark.parametrize("t,ok", [("LINK", True), ("link please 🙏", True), ("லிங்க்", True), ("லிங்க் அனுப்புங்க", True), ("Lynk", True), ("Blinking", False),
                                  ("லிங்கம் கோவில்", False), ("இது பொய் செய்தி", False), ("see https://x.y link", False), ("", False)])
def test_asks(t, ok):
    assert linkdm.asks(t) is ok


class Insta:
    def __init__(self, comments, count=None, fail=None):
        self.comments, self.count, self.fail, self.sent, self.reads, self.chats = comments, count or len(comments), fail, [], 0, []
        self.made, self.caption = f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%S}+0000", ""

    def ig(self, method, path, token, **kw):
        assert method == "GET"
        if path == "me":
            return {"user_id": "9", "username": "own.page"}
        if path.endswith("/media"):
            return {"data": [{"id": "77", "comments_count": self.count, "timestamp": self.made, "caption": self.caption,
                              "permalink": "https://www.instagram.com/reel/AbCdEf12345/"}]}
        if path.endswith("/conversations"):
            return {"data": self.chats}
        self.reads += 1
        return {"data": self.comments}

    def send(self, uid, tok, cid, text, person=""):
        if self.fail:
            raise RuntimeError(self.fail)
        self.sent.append((cid or person, text))


def comment(i, text, user="viewer", days=0, minutes=0):
    return {"id": str(i), "text": text, "username": user, "timestamp": (datetime.now(timezone.utc) - timedelta(days=days, minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S+0000")}


@pytest.fixture
def page(monkeypatch, tmp_path):
    def start(fake):
        monkeypatch.setattr(linkdm, "STATE", tmp_path / "state")
        monkeypatch.setattr(linkdm, "HERE", tmp_path)
        monkeypatch.setattr(linkdm, "token", lambda p: "T")
        monkeypatch.setattr(linkdm, "not_its_turn", lambda *a: False)
        monkeypatch.setattr(linkdm, "day_file", lambda p: tmp_path / "day_list.json")
        monkeypatch.setattr(linkdm.post, "ig", fake.ig)
        monkeypatch.setattr(linkdm, "send", fake.send)
        return fake
    (tmp_path / "posted").mkdir()
    (tmp_path / "posted" / "20261231-100000-p-RN-1.json").write_text(json.dumps({"media_id": "77", "source": LINK, "apply": "https://tnpsc.gov.in", "at": f"{datetime.now():%Y-%m-%d}"}))
    return start


def later(p="p"):
    """the page's waiting time is over"""
    f = linkdm.STATE / f"{p}.json"
    st = json.loads(f.read_text(encoding="utf-8"))
    st.pop("next", None)
    f.write_text(json.dumps(st), encoding="utf-8")


def test_one_message_for_one_comment(page, capsys):
    f = page(Insta([comment(1, "LINK"), comment(2, "நல்ல செய்தி"), comment(3, "LINK", user="own.page"), comment(4, "link", days=8)]))
    linkdm.run("p")
    assert [c for c, _ in f.sent] == ["1"] and LINK in f.sent[0][1] and "https://tnpsc.gov.in" in f.sent[0][1]
    later()
    linkdm.run("p")      # no new comment: nothing is read, nothing is sent again
    assert f.reads == 1 and len(f.sent) == 1
    f.count = 5
    linkdm.run("p")
    assert f.reads == 2 and len(f.sent) == 1
    out = capsys.readouterr().out + (linkdm.STATE / "p.json").read_text()
    assert "viewer" not in out and "செய்தி" not in out      # the repo and its logs are public


def test_one_message_then_the_next_after_5_minutes(page, monkeypatch):
    """owner 2 Jan 2027: one person is answered at a time, the next one 5 minutes later (31 Dec: 10 to 15)"""
    f = page(Insta([comment(1, "LINK"), comment(2, "link"), comment(3, "லிங்க்")]))
    linkdm.run("p")
    assert [c for c, _ in f.sent] == ["1"]
    w = linkdm.wait_min(linkdm.load("p"))
    assert 3 < w < 5 and linkdm.load("p")["waiting"] == 2      # the runs come every 5 minutes, sometimes a little early
    monkeypatch.setattr(linkdm, "token", lambda p: pytest.fail("Instagram was called while the page waits"))
    assert set(linkdm.run("p")) == {"wait"} and len(f.sent) == 1
    monkeypatch.setattr(linkdm, "token", lambda p: "T")
    for n in (2, 3):
        later()
        linkdm.run("p")
        assert [c for c, _ in f.sent] == [str(i) for i in range(1, n + 1)] and linkdm.load("p")["waiting"] == 3 - n
    later()
    linkdm.run("p")
    assert len(f.sent) == 3


def test_count_sends_and_saves_nothing(page):
    f = page(Insta([comment(1, "LINK")]))
    assert linkdm.run("p", count=True)["asked"] == 1 and not f.sent and not linkdm.STATE.exists()


def test_a_limit_waits_a_refused_comment_does_not_come_back(page):
    f = page(Insta([comment(1, "LINK")], fail="Instagram messages: {'message': 'Too many calls', 'code': 613}"))
    linkdm.run("p")
    f.fail = None
    linkdm.run("p")
    assert not f.sent      # owner 2 Jan 2027: nothing for 15 minutes after a failed message
    later()
    linkdm.run("p")
    assert len(f.sent) == 1
    later()
    g = page(Insta([comment(5, "LINK")], count=9, fail="Instagram messages: {'message': 'The comment is invalid', 'code': 100}"))
    linkdm.run("p")
    g.fail, g.count = None, 10
    later()
    linkdm.run("p")
    assert not g.sent


def test_an_old_post_takes_the_link_of_our_own_first_comment(page, tmp_path):
    (tmp_path / "posted" / "20261231-100000-p-RN-1.json").unlink()
    f = page(Insta([comment(1, "LINK"), comment(2, "📰 Source: தினமலர்\n🔗 https://a.b/c", user="own.page")]))
    linkdm.run("p")
    assert "https://a.b/c" in f.sent[0][1]
    later()
    g = page(Insta([comment(8, "LINK")], count=20))      # no link known: nothing is promised or sent
    linkdm.run("p")
    assert not g.sent


def chat(text, user="55", name="viewer", hours=1, share="", more=()):
    at = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    m = {"id": "m" + user, "created_time": at, "from": {"id": user, "username": name}, "message": text}
    if share:
        m["shares"] = {"data": [{"link": share}]}
    return {"id": "c" + user, "messages": {"data": [m, *more]}}


def test_a_direct_message_is_answered_with_the_link_of_the_shared_reel(page):
    f = page(Insta([]))
    f.chats = [chat("LINK", share="https://www.instagram.com/reel/AbCdEf12345/?igsh=x")]
    linkdm.run("p")
    assert len(f.sent) == 1 and f.sent[0][0] == "55" and LINK in f.sent[0][1]
    later()
    linkdm.run("p")
    assert len(f.sent) == 1      # one answer for one message


def test_a_direct_message_without_a_news_is_asked_once_and_others_are_left_to_the_owner(page):
    f = page(Insta([]))
    f.chats = [chat("link venum"), chat("விளம்பரம் செய்ய எவ்வளவு?", user="56"), chat("LINK", user="57", hours=30), chat("LINK", user="9", name="own.page")]
    linkdm.run("p")
    assert f.sent == [("55", linkdm.ASK_WHICH)]
    ours = {"id": "m0", "created_time": (datetime.now(timezone.utc) - timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%S+0000"), "from": {"id": "9", "username": "own.page"},
            "message": linkdm.ASK_WHICH}
    c = chat("link", hours=0, more=[ours])
    c["messages"]["data"][0]["id"] = "m-new"
    f.chats = [c]
    later()
    linkdm.run("p")
    assert len(f.sent) == 1      # not asked a second time


def test_comments_and_direct_messages_are_one_list_the_oldest_first(page, capsys):
    """owner 2 Jan 2027: a look reads both"""
    f = page(Insta([comment(1, "LINK", minutes=90), comment(2, "link", minutes=10)]))
    f.chats = [chat("LINK", share="https://www.instagram.com/reel/AbCdEf12345/")]      # an hour ago
    for n, want in enumerate((["1"], ["1", "55"], ["1", "55", "2"]), 1):
        linkdm.run("p")
        assert [c for c, _ in f.sent] == want
        assert linkdm.load("p")["waiting"] == 3 - n
        later()
    text = (linkdm.STATE / "p.json").read_text(encoding="utf-8") + capsys.readouterr().out
    assert "viewer" not in text and '"55"' not in text and "waiting 2" in text      # only the number is kept, never who waits
    linkdm.run("p")
    assert len(f.sent) == 3


def test_three_waiting_people_get_their_answer_in_three_runs(page, monkeypatch):
    """the real clock of the runs: every 5 minutes, one look in 15 minutes only while nobody waits"""
    real = linkdm.not_its_turn
    f = page(Insta([comment(i, "LINK", minutes=60 - i) for i in (1, 2, 3)]))
    monkeypatch.setattr(linkdm, "not_its_turn", real)
    start = datetime(2027, 1, 2, 6, 0, tzinfo=timezone.utc)
    start += timedelta(minutes=5 * next(i for i in range(3) if not real("p", {}, start + timedelta(minutes=5 * i))))

    class Clock(datetime):
        at = start

        @classmethod
        def now(cls, tz=None):
            return cls.at
    for c in f.comments:
        c["timestamp"] = (start - timedelta(minutes=60 - int(c["id"]))).strftime("%Y-%m-%dT%H:%M:%S+0000")
    monkeypatch.setattr(linkdm, "datetime", Clock)
    sent, looks = [], []
    for i in range(10):
        Clock.at = start + timedelta(minutes=5 * i, seconds=-20 * (i % 2))      # the timer is sometimes a little early
        looks.append("wait" not in linkdm.run("p"))
        sent.append(len(f.sent))
    assert sent[:4] == [1, 2, 3, 3]
    assert looks[:3] == [True] * 3 and 2 <= sum(looks[3:]) <= 3      # then one look in 15 minutes again


@pytest.mark.parametrize("code,waiting", [(613, 2), (100, 1)])      # a limit keeps the request; a comment that cannot be answered is given up
def test_after_a_failed_message_15_minutes(page, code, waiting):
    f = page(Insta([comment(1, "LINK", minutes=9), comment(2, "LINK")], fail=f"Instagram messages: {{'message': 'No', 'code': {code}}}"))
    linkdm.run("p")
    st = linkdm.load("p")
    assert not f.sent and 14 < linkdm.wait_min(st) <= 15 and st["waiting"] == waiting


def test_what_stops_the_messages():
    assert linkdm.STOP.search("code 190: x") and linkdm.STOP.search("code 10: x") and not linkdm.STOP.search("code 10/2534022: outside of allowed window")


def test_the_five_minute_check_runs_it():
    y = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")
    assert re.search(r"python poster/linkdm\.py [a-z0-9 ]+ \|\| true", y) and "git add -f poster/linkdm_state" in y
    assert "poster/linkdm_state/*.json merge=jsonmerge" in (ROOT / ".gitattributes").read_text(encoding="utf-8")


def test_a_post_made_by_hand_answers_too(monkeypatch, tmp_path):
    """owner 31 Dec, evening: he posts the news of the 4 PM mail himself; the number in his first comment tells which news a LINK comment means"""
    import daylist
    key = daylist.key_of(LINK)
    (tmp_path / "research_free" / "archive").mkdir(parents=True)
    (tmp_path / "research_free" / "archive" / "day_list.json").write_text(json.dumps({key: {"u": LINK, "t": "வீட்டில் நகை திருட்டு", "p": "2026-12-31T08:00"}}), encoding="utf-8")
    monkeypatch.setattr(linkdm, "HERE", tmp_path / "poster")
    own = [{"username": "page360", "text": f"📰 தினமலர் ...\n\nRef: {key[:8]}"}, {"username": "viewer", "text": "LINK"}]
    got = linkdm.by_ref(own, "page360")
    assert got["u"] == LINK and "தினமலர்" in got["p"] and got["l"] and got["n"]
    assert linkdm.by_ref(own[1:], "page360") == {} and linkdm.by_ref([dict(own[0], username="viewer")], "page360") == {}      # only the page's own comment counts


def test_while_nobody_waits_a_page_is_looked_at_once_in_15_minutes():
    from datetime import datetime, timedelta, timezone
    t0 = datetime(2026, 12, 31, 6, 0, tzinfo=timezone.utc)
    day = [t0 + timedelta(minutes=5 * i) for i in range(12 * 12)]
    for p in ("karur", "salem", "namakkal", "trichy", "erode", "coimbatore"):
        assert sum(not linkdm.not_its_turn(p, {}, t) for t in day) == len(day) / 3
        for st in ({"next": None}, {"waiting": 0}):      # owner 2 Jan 2027: also right after an answer, when nobody else waits
            assert sum(not linkdm.not_its_turn(p, dict(st, next=(t - timedelta(minutes=5)).isoformat()), t) for t in day) == len(day) / 3
        assert not any(linkdm.not_its_turn(p, {"waiting": 1}, t) for t in day)


# ---- owner 2 Jan 2027: SOURCE counts like LINK, and the posts the owner makes by hand give their link too
@pytest.mark.parametrize("t,ok", [("source", True), ("SOURCE", True), ("Sources please", True), ("soruce", True), ("sorce", True), ("souce", True), ("சோர்ஸ்", True), ("சோர்ஸு", True),
                                  ("சோர்ஸை அனுப்புங்க", True), ("சோர்ஸ் வேணும்", True), ("resource", False), ("outsourcing", False), ("ரிசோர்ஸ்", False), ("சோர்வு", False), ("of course", False)])
def test_source_is_the_same_as_link(t, ok):
    assert linkdm.asks(t) is ok


def test_only_link_is_offered():
    assert "SOURCE" not in post.LINK_LINE.upper().replace("SOURCE LINK", "") and "LINK" in post.LINK_LINE


def news(t, u, **kw):
    import daylist
    return {daylist.key_of(u): dict({"t": t, "u": u, "s": "தினமலர்", "p": "2027-01-01T08:00", "at": f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%S}+00:00"}, **kw)}


GOATS = news("வெறிநாய் கடித்து 4 ஆடுகள் பலி", "https://www.dinamalar.com/n/goats/1")
OTHERS = {**news("கல்லூரியில் 4ம் நாளாக சமையலர்கள் தர்ணா", "https://www.dinamalar.com/n/cooks/2"), **news("பாலத்தில் மின்விளக்கு பொருத்தும் பணி மும்முரம்", "https://www.dinamalar.com/n/lights/3")}
GOAT_POST = "🐐 கிராமத்தில் வெறிநாய் கடித்து 4 ஆடுகள் பலி\n\nஒரு பெண் வளர்த்து வந்த ஆடுகளை வெறிநாய் கடித்துள்ளது. 4 ஆடுகள் பலி, ஒரு ஆடு காயம்."


@pytest.fixture
def hand(page, tmp_path):
    """a post made by hand: no record of ours"""
    def start(listed, caption, comments=(), chats=()):
        for x in (tmp_path / "posted").glob("*.json"):
            x.unlink()
        (tmp_path / "day_list.json").write_text(json.dumps(listed), encoding="utf-8")
        f = page(Insta([comment(1, "source"), *comments]))
        f.caption, f.chats = caption, list(chats)
        return f
    return start


def test_a_hand_made_post_with_its_number(hand):
    import daylist
    u = "https://www.dinamalar.com/n/cooks/2"
    f = hand({**GOATS, **OTHERS}, GOAT_POST, [comment(2, f"📰 தினமலர்\n\nRef: {daylist.key_of(u)[:8]}", user="own.page")])
    linkdm.run("p")
    assert u in f.sent[0][1]      # the number is surer than the caption


def test_a_hand_made_post_without_a_number_is_found_by_its_caption(hand, capsys):
    f = hand({**GOATS, **OTHERS}, GOAT_POST)
    linkdm.run("p")
    assert "https://www.dinamalar.com/n/goats/1" in f.sent[0][1] and "தினமலர்" in f.sent[0][1]
    st = linkdm.load("p")
    assert st["links"]["77"]["u"].endswith("/goats/1")      # remembered; the caption is not
    assert "கிராமத்தில்" not in json.dumps(st, ensure_ascii=False) + capsys.readouterr().out


@pytest.mark.parametrize("second", ["வெறிநாய் கடித்து 6 ஆடுகள் பலி: விவசாயி வேதனை", "வெறிநாய் கடித்து 6 ஆடுகள் பலி"])
def test_two_similar_news_send_nothing(hand, capsys, second):
    f = hand({**GOATS, **OTHERS, **news(second, "https://www.dinamalar.com/n/goats/9")}, GOAT_POST)
    linkdm.run("p")
    assert not f.sent and "no_link 1" in capsys.readouterr().out
    assert linkdm.load("p")["waiting"] == 0


def test_two_papers_with_the_same_news_are_no_doubt(hand):
    f = hand({**GOATS, **OTHERS, **news("கிராமத்தில் வெறிநாய் கடித்து 4 ஆடுகள் பலி", "https://www.hindutamil.in/n/goats/9")}, GOAT_POST)
    linkdm.run("p")
    assert "/goats/" in f.sent[0][1]


@pytest.mark.parametrize("caption", ["🎉 ஷாப்பிங் திருவிழாவில் புத்தாண்டு கொண்டாட்டம்! மேடையில ஆட்டம் பாட்டம்", "", "🐐 வெறிநாய் கடித்து 7 ஆடுகள் பலி\n\nஆடுகளை வெறிநாய் கடித்துள்ளது.",
                                     "⚡ நாளை மின்தடை: வெறிநாய் கடித்து 4 ஆடுகள் பலி"])
def test_a_post_that_is_not_clearly_in_the_list_sends_nothing(hand, capsys, caption):
    f = hand({**GOATS, **OTHERS}, caption)
    linkdm.run("p")
    assert not f.sent and "no_link 1" in capsys.readouterr().out


def test_a_direct_message_that_shares_a_hand_made_post(hand, capsys):
    share = "https://www.instagram.com/reel/AbCdEf12345/"
    f = hand({**GOATS, **OTHERS}, GOAT_POST, chats=[chat("SOURCE", share=share)])
    f.comments.clear()
    linkdm.run("p")
    assert f.sent[0][0] == "55" and "/goats/1" in f.sent[0][1]
    later()
    g = hand(OTHERS, GOAT_POST, chats=[chat("LINK", user="58", share=share)])
    g.comments.clear()
    (linkdm.STATE / "p.json").unlink()
    linkdm.run("p")
    linkdm.run("p")
    assert not g.sent and capsys.readouterr().out.count("no_link 1") == 1      # not known: nothing is sent, counted once


def test_comments_under_hand_made_posts_are_read_again_once(hand):
    f = hand({**GOATS, **OTHERS}, GOAT_POST)
    linkdm.STATE.mkdir()
    (linkdm.STATE / "p.json").write_text(json.dumps({"seen": {"77": 1}, "done": {}, "links": {}}))      # LINK was asked before this rule and got nothing
    linkdm.run("p")
    assert len(f.sent) == 1 and linkdm.load("p")["hand"] == 1


def test_the_list_is_kept_10_days(tmp_path):
    import daylist
    f, day = tmp_path / "day_list.json", datetime(2027, 1, 1, 9, 0, tzinfo=timezone.utc)
    it = {"url": "https://www.dinamalar.com/n/goats/1", "title": "வெறிநாய் கடித்து 4 ஆடுகள் பலி", "source": "தினமலர்"}
    daylist.add([it], f, day)
    for n, listed, kept in ((3, 1, 1), (4, 0, 1), (9, 0, 1), (11, 0, 1)):
        assert daylist.add([{"url": f"https://www.dinamalar.com/n/x/{n}", "title": "வேறு ஒரு செய்தி இது"}] if n == 11 else [], f, day + timedelta(days=n)) >= listed
        assert (daylist.key_of(it["url"]) in daylist.kept(f)) is bool(kept)
    daylist.add([], f, day + timedelta(days=15))      # the next day something leaves the list the old ones go
    assert daylist.key_of(it["url"]) not in daylist.kept(f)
