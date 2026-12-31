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

    def ig(self, method, path, token, **kw):
        assert method == "GET"
        if path == "me":
            return {"user_id": "9", "username": "own.page"}
        if path.endswith("/media"):
            return {"data": [{"id": "77", "comments_count": self.count, "timestamp": "x", "permalink": "https://www.instagram.com/reel/AbCdEf12345/"}]}
        if path.endswith("/conversations"):
            return {"data": self.chats}
        self.reads += 1
        return {"data": self.comments}

    def send(self, uid, tok, cid, text, person=""):
        if self.fail:
            raise RuntimeError(self.fail)
        self.sent.append((cid or person, text))


def comment(i, text, user="viewer", days=0):
    return {"id": str(i), "text": text, "username": user, "timestamp": (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S+0000")}


@pytest.fixture
def page(monkeypatch, tmp_path):
    def start(fake):
        monkeypatch.setattr(linkdm, "STATE", tmp_path / "state")
        monkeypatch.setattr(linkdm, "HERE", tmp_path)
        monkeypatch.setattr(linkdm, "token", lambda p: "T")
        monkeypatch.setattr(linkdm, "not_its_turn", lambda *a: False)
        monkeypatch.setattr(linkdm.post, "ig", fake.ig)
        monkeypatch.setattr(linkdm, "send", fake.send)
        return fake
    (tmp_path / "posted").mkdir()
    (tmp_path / "posted" / "20261231-100000-p-RN-1.json").write_text(json.dumps({"media_id": "77", "source": LINK, "apply": "https://tnpsc.gov.in", "at": f"{datetime.now():%Y-%m-%d}"}))
    return start


def later(p="p"):
    """the page's 10-15 minutes are over"""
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


def test_one_message_then_10_to_15_minutes(page, monkeypatch):
    f = page(Insta([comment(1, "LINK"), comment(2, "link"), comment(3, "லிங்க்")]))
    linkdm.run("p")
    assert [c for c, _ in f.sent] == ["1"]
    w = linkdm.wait_min(linkdm.load("p"))
    assert 9.5 < w <= 15
    monkeypatch.setattr(linkdm, "token", lambda p: pytest.fail("Instagram was called while the page waits"))
    assert set(linkdm.run("p")) == {"wait"} and len(f.sent) == 1
    monkeypatch.setattr(linkdm, "token", lambda p: "T")
    for n in (2, 3):
        later()
        linkdm.run("p")
        assert [c for c, _ in f.sent] == [str(i) for i in range(1, n + 1)]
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
    assert len(f.sent) == 1
    later()
    g = page(Insta([comment(5, "LINK")], count=9, fail="Instagram messages: {'message': 'The comment is invalid', 'code': 100}"))
    linkdm.run("p")
    g.fail, g.count = None, 10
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


def test_a_comment_goes_before_a_direct_message(page):
    f = page(Insta([comment(1, "LINK")]))
    f.chats = [chat("LINK", share="https://www.instagram.com/reel/AbCdEf12345/")]
    linkdm.run("p")
    assert [c for c, _ in f.sent] == ["1"]
    later()
    linkdm.run("p")
    assert [c for c, _ in f.sent] == ["1", "55"]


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


def test_while_nobody_asks_the_comments_are_read_once_in_15_minutes():
    from datetime import datetime, timedelta, timezone
    t0 = datetime(2026, 12, 31, 6, 0, tzinfo=timezone.utc)
    day = [t0 + timedelta(minutes=5 * i) for i in range(12 * 12)]
    for p in ("karur", "salem", "namakkal", "trichy", "erode", "coimbatore"):
        assert sum(not linkdm.not_its_turn(p, {}, t) for t in day) == len(day) / 3
        assert not any(linkdm.not_its_turn(p, {"next": (t - timedelta(minutes=5)).isoformat()}, t) for t in day)      # somebody asked just now
