"""owner 2 Jan 2027, faults a second look at the LINK answers and the public logs found:
1. an error of requests is printed and saved without the query of the address and without any key
2. who got the link and then wrote 'நன்றி' or asked for a removal got the link again
3. after a failed look the page asked again after 5 minutes, also while its posting was paused
4. one request that always failed kept everybody behind it waiting for 6 days
5. posts from before 2 January kept a closing line that did not fit
6. six of the seven pages did not count a news that still waits for its pictures (Namakkal wrote 3 too many)"""
import datetime as dt
import json
import re
import subprocess
import sys
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import dayplan      # noqa: E402
import linkdm       # noqa: E402
import post         # noqa: E402
import safeerr      # noqa: E402

TOKEN = "IGAA" + "x0Y1z2" * 25      # made up
PAPER = "https://paper.example/x"
NOW = datetime.now(timezone.utc)


def ts(minutes):
    return f"{NOW - timedelta(minutes=minutes):%Y-%m-%dT%H:%M:%S}+0000"


# ---- 1. no token in an error
def test_a_connection_error_has_no_token(monkeypatch):
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", lambda self, r, **k: (_ for _ in ()).throw(requests.exceptions.ConnectionError(
        f"HTTPSConnectionPool(host='graph.instagram.com', port=443): Max retries exceeded with url: {r.path_url} (Caused by X)")))
    monkeypatch.setattr(post.guard, "check", lambda page: None)
    with pytest.raises(requests.exceptions.ConnectionError) as e:
        post.ig("GET", "me", TOKEN, fields="user_id,username")
    shown = str(e.value) + "".join(traceback.format_exception(e.type, e.value, e.tb)) + linkdm.why(e.value)
    assert TOKEN[:12] not in shown and "access_token" not in str(e.value) and "Max retries exceeded with url: /" in str(e.value)


def test_an_http_error_has_no_token():
    r = requests.models.Response()
    r.status_code, r.reason, r.url = 504, "Server timeout", f"https://graph.instagram.com/1796?fields=status&access_token={TOKEN}"
    with pytest.raises(requests.exceptions.HTTPError) as e:
        r.raise_for_status()
    assert TOKEN[:12] not in str(e.value) and "504 Server Error" in str(e.value) and "graph.instagram.com/1796" in str(e.value)


def test_an_answer_that_repeats_the_token(monkeypatch):
    class R:
        status_code, content = 400, b"x"

        def json(self):
            return {"error": {"message": f"Malformed access token {TOKEN}", "type": "OAuthException", "code": 190}}
    monkeypatch.setattr(requests, "request", lambda *a, **k: R())
    monkeypatch.setattr(post.guard, "check", lambda page: None)
    monkeypatch.setattr(post.guard, "saw", lambda page, e: False)
    with pytest.raises(RuntimeError) as e:
        post.ig("GET", "me", TOKEN)
    assert TOKEN[:12] not in str(e.value) and "'code': 190" in str(e.value)
    assert linkdm.why(e.value).startswith("code 190: Malformed access token")


@pytest.mark.parametrize("text,gone,stays", [
    ("https://script.google.com/macros/s/AB/exec?action=token&key=sEcReT9 failed", "sEcReT9", "failed"),
    ("login refused: {'refresh_token': '1//0gSecretSecret'}", "0gSecret", "login refused"),
    ("git https://user:ghp_abcdefgh12345678@github.com/a/b.git", "ghp_abc", "github.com/a/b.git"),
    ("மின் தடை? இன்று 5 மணி வரை", "#", "மின் தடை? இன்று 5 மணி வரை")])
def test_clean(text, gone, stays):
    assert gone not in safeerr.clean(text) and stays in safeerr.clean(text)


def test_every_file_that_asks_the_web_cleans_its_errors():
    files = [f for f in subprocess.run(["git", "-C", str(ROOT), "ls-files", "*.py"], capture_output=True, text=True).stdout.split() if not f.startswith("tests/")]
    assert len(files) > 50
    bad = [f for f in files if (ROOT / f).exists() and re.search(r"^[ \t]*(?:import|from) [^\n#]*\brequests\b", (ROOT / f).read_text(encoding="utf-8"), re.M)
           and "import safeerr" not in (ROOT / f).read_text(encoding="utf-8") and f != "poster/safeerr.py"]
    assert not bad, bad


# ---- 2. only a new LINK / SOURCE word is answered
YOU, ME = {"id": "111", "username": "viewer"}, {"id": "999", "username": "page"}
SHARE = {"id": "m1", "created_time": ts(36), "from": YOU, "message": "", "shares": {"data": [{"link": "https://www.instagram.com/reel/ABCDEF1/"}]}}
ASKED = {"id": "m2", "created_time": ts(35), "from": YOU, "message": "link"}
GOT = {"id": "m3", "created_time": ts(30), "from": ME, "message": f"📰 News Source\n🔗 {PAPER}"}


def answer(messages, **st):
    st = {"seen": {}, "done": {linkdm.mark("m2"): "2027-01-02"}, "links": {"555": {"u": PAPER, "d": "2027-01-02"}}, **st}
    return linkdm.dm_answer(messages, "page", {"ABCDEF1": "555"}, st, NOW, "salem")


def msg(text, i="m4", m=1, who=YOU, **kw):
    return {"id": i, "created_time": ts(m), "from": who, "message": text, **kw}


@pytest.mark.parametrize("text", ["நன்றி", "thanks", "இந்த செய்தி தவறு, உடனே நீக்குங்கள்", "இந்த link-ஐ நீக்குங்கள்", "please remove this link", "ok 👍", ""])
def test_other_messages_get_nothing(text):
    assert answer([msg(text), GOT, ASKED, SHARE]) is None


def test_a_new_link_word_is_answered_again():
    a = answer([msg("source please"), GOT, ASKED, SHARE])
    assert a[:2] == ("m4", "111") and PAPER in a[2]


def test_link_and_then_thanks_before_our_answer():
    a = answer([msg("நன்றி"), ASKED, SHARE], done={})
    assert a[0] == "m2" and PAPER in a[2]      # the LINK word is answered, once
    assert answer([msg("நன்றி"), ASKED, SHARE]) is None


def test_the_post_shared_after_our_question_is_answered():
    which = {"id": "m3", "created_time": ts(30), "from": ME, "message": linkdm.ASK_WHICH}
    shared = msg("", shares={"data": [{"link": "https://www.instagram.com/reel/ABCDEF1/"}]})
    assert PAPER in answer([shared, which, ASKED])[2]
    assert answer([msg("நன்றி"), which, ASKED]) is None and answer([ASKED], done={})[2] == linkdm.ASK_WHICH


def test_a_removal_comment_waits_for_the_owner():
    assert linkdm.asks("LINK") and linkdm.asks("source?") and not linkdm.asks("இந்த link-ஐ நீக்கவும்") and not linkdm.asks("delete this link")


# ---- 3. and 4. errors
class Insta:
    """Instagram for these tests: three people asked under one post"""

    def __init__(self, monkeypatch, tmp_path):
        self.calls, self.sent, self.fail, self.read_error, self.comment_error = [], [], {}, "", ""
        monkeypatch.setattr(linkdm, "STATE", tmp_path)
        monkeypatch.setattr(linkdm, "token", lambda page: "t")
        monkeypatch.setattr(linkdm, "not_its_turn", lambda page, st, now=None: False)
        monkeypatch.setattr(linkdm, "remember_links", lambda page, st: None)
        monkeypatch.setattr(linkdm, "send", self.send)
        monkeypatch.setattr(post, "ig", self.ig)
        monkeypatch.setattr(post, "ig_account", lambda tok: ("999", "page"))
        monkeypatch.setattr(post, "ig_paused", lambda page: "")
        monkeypatch.setattr(post.guard, "is_off", lambda page: False)
        monkeypatch.setattr(post.guard, "stopped", lambda: "")
        self.file = tmp_path / "salem.json"
        self.file.write_text(json.dumps({"links": {"555": {"u": PAPER, "d": f"{NOW:%Y-%m-%d}"}}, "hand": 1}))

    def ig(self, method, path, tok, **kw):
        self.calls.append(path)
        if self.read_error or (self.comment_error and path.endswith("/comments")):
            raise RuntimeError(self.read_error or self.comment_error)
        if path.endswith("/media"):
            return {"data": [{"id": "555", "comments_count": 3, "timestamp": ts(600), "permalink": "https://www.instagram.com/reel/ABCDEF1/", "caption": "x"}]}
        if path.endswith("/comments"):
            return {"data": [{"id": c, "text": "link", "username": c, "timestamp": ts(m)} for c, m in (("c3", 5), ("c2", 50), ("c1", 100))]}
        return {"data": []}

    def send(self, uid, tok, cid, text, person=""):
        if self.fail.get(cid):
            raise RuntimeError(f"Instagram messages: {self.fail[cid]}")
        self.sent.append(cid)

    def state(self, **change):
        st = json.loads(self.file.read_text())
        if change:
            st.update(change)
            self.file.write_text(json.dumps(st))
        return st

    def wait(self):
        """minutes until the next call, then the time is over"""
        w = linkdm.wait_min(self.state())
        self.state(next="2000-01-01T00:00:00+00:00")
        return w


@pytest.fixture
def insta(monkeypatch, tmp_path):
    return Insta(monkeypatch, tmp_path)


def err(code, words="x"):
    return "{'message': '%s', 'type': 'OAuthException', 'code': %d, 'fbtrace_id': 'A'}" % (words, code)


@pytest.mark.parametrize("where", ["read_error", "comment_error"])
def test_after_a_failed_look_nothing_for_15_minutes(insta, where):
    linkdm.run("salem")
    assert insta.sent == ["c1"] and 3 < insta.wait() <= 4 and insta.state()["waiting"] == 2
    setattr(insta, where, "Instagram x: " + err(4, "Application request limit reached"))
    insta.calls.clear()
    linkdm.run("salem")
    assert len(insta.calls) <= 2 and insta.sent == ["c1"]      # the first error ends the look: nothing more is read, nothing is sent
    linkdm.run("salem")
    assert len(insta.calls) <= 2      # not one call in the next runs
    assert 14 < insta.wait() <= 15 and insta.state()["waiting"] == 2      # who waits is not forgotten
    setattr(insta, where, "")
    linkdm.run("salem")
    assert insta.sent == ["c1", "c2"]


def test_the_pages_pause_and_the_stop_are_respected(insta, monkeypatch):
    monkeypatch.setattr(post, "ig_paused", lambda page: "blocked on salem - paused until 2027-01-02T12:00 UTC")
    linkdm.run("salem")
    monkeypatch.setattr(post, "ig_paused", lambda page: "")
    monkeypatch.setattr(post.guard, "stopped", lambda: "an account error")
    linkdm.run("salem")
    assert not insta.calls and not insta.sent


def test_one_request_that_always_fails_holds_up_nobody(insta):
    insta.fail["c1"] = err(200, "(#200) Requires permission to message this user")
    for _ in range(2):
        linkdm.run("salem")
        assert insta.wait() > 14
    assert not insta.sent
    for _ in range(2):
        linkdm.run("salem")
        insta.wait()
    assert insta.sent == ["c2", "c3"]      # the others go first after its second failure
    st = insta.state()
    (k, v), = st["tries"].items()
    insta.state(tries={k: [v[0], f"{NOW - timedelta(hours=25):%Y-%m-%dT%H:%M:%S}+00:00"]})
    n = linkdm.run("salem")
    assert n["dropped"] == 1 and n["waiting"] == 0 and k in insta.state()["done"] and not insta.state()["tries"]


@pytest.mark.parametrize("error", ["HTTPSConnectionPool(host='graph.instagram.com', port=443): Read timed out.", err(4), err(2)])
def test_a_limit_or_a_lost_connection_is_not_the_requests_fault(insta, error):
    insta.fail["c1"] = error
    linkdm.run("salem")
    assert not insta.state()["tries"] and not insta.state()["done"] and insta.wait() > 14
    insta.fail.clear()
    linkdm.run("salem")
    assert insta.sent == ["c1"]


def test_a_request_that_can_never_be_answered_is_not_tried_again(insta):
    insta.fail["c1"] = err(10, "This message is sent outside of allowed window.")[:-1] + ", 'error_subcode': 2534022}"
    linkdm.run("salem")
    insta.wait()
    linkdm.run("salem")
    assert insta.sent == ["c2"]


def test_a_post_whose_comments_cannot_be_read_is_left_alone(insta):
    insta.comment_error = "Instagram x: " + err(100, "Unsupported get request")
    for _ in range(2):
        linkdm.run("salem")
        assert insta.wait() > 14
    insta.calls.clear()
    linkdm.run("salem")
    assert not [c for c in insta.calls if c.endswith("/comments")]


# ---- 5. the closing line of older posts
OLD = {"weather": "🌧️ நிலவரம் மாறலாம்.", "civic": "📢 மக்கள் பிரச்சனையை உரியவர்களின் கவனத்துக்குக் கொண்டு செல்வதே எங்கள் நோக்கம்.", "safety": "🚨 தகவல் தெரிந்தால் அருகிலுள்ள காவல் நிலையத்தைத் தொடர்புகொள்ளுங்கள்.",
       "fair": post.FAIR_LINE, "death": post.COMMENT_PURPOSE["death"].split("\n")[0]}


@pytest.mark.parametrize("head,old,want", [
    ("எலச்சிபாளையம் அகரம் கிராமத்தில் டிசம்பர் 31 வேளாண் கண்காட்சி", "weather", "ℹ️"),      # Namakkal RN-1651
    ("திருச்சி: 146 பயணிகளுடன் மலேசிய விமானத்தில் பறவை மோதல் - திருச்சியில் பத்திரமாக தரையிறக்கம்", "death", "ℹ️"),
    ("கோபி மாவட்ட சிறையில் 3 அடி அகல முள் கம்பி வேலி: கைதிகள் தப்பாமல் இருக்க நடவடிக்கை", "fair", "ℹ️"),
    ("கோவை கொடூரம்: ஆண் நண்பரிடம் போலீசார் தீவிர விசாரணை", "safety", "⚖️"),
    ("அயோத்தியாப்பட்டினம்: 500க்கும் மேற்பட்ட பெண்களை மிரட்டியதாக கட்சி நிர்வாகி மீது பெண் புகார்", "fair", "⚖️"),
    ("நகரில் லாரி மோதி தொழிலாளி பலி", "death", "🙏"),
    ("நகரில் வீட்டின் பூட்டை உடைத்து 5 பவுன் திருட்டு", "safety", "📢")])
def test_the_saved_line_is_chosen_again(head, old, want):
    r = {"source": PAPER, "headline": head, "line": OLD[old]}
    assert linkdm.known(dict(r, at="2027-01-01T23:00:00+00:00"))["l"].startswith(want)
    assert linkdm.known(dict(r, at="2027-01-03T00:00:00+00:00"))["l"] == OLD[old]      # a new post was saved with the right line


def test_an_accusation_counts_also_in_politics():
    row = {"headline_ta": "அயோத்தியாப்பட்டினம்: பெண்களை மிரட்டியதாக கட்சி நிர்வாகி மீது பெண் புகார்", "category": "Politics"}
    assert post.fair_line(row, post.comment_kind(row)) == post.FAIR_LINE
    row = {"headline_ta": "சாலையை சீரமைக்காததாக மாநகராட்சி மீது பொதுமக்கள் புகார்", "category": "Civic"}
    assert post.fair_line(row, post.comment_kind(row)) == ""


# ---- 6. news that wait for their pictures
def test_waiting_pictures_count_by_the_day_they_were_written():
    now = dt.datetime(2027, 1, 2, 8, 30, tzinfo=post.IST)
    rows = [{"headline_ta": "நகரில் புதிய பூங்கா திறப்பு", "researched": "2 Jan 2027, 04:30"}, {"headline_ta": "நேற்றைய செய்தி", "researched": "1 Jan 2027, 22:00"},
            {"headline_ta": "நகரில் நாளை மின்தடை: பகுதிகள்", "researched": "2 Jan 2027, 04:31"}, {"headline_ta": "நேரம் இல்லை"}]
    assert dayplan.no_pictures_yet(rows, now=now) == 1


def test_the_round_counts_them():
    f = ROOT / "research_free" / "pick.py"
    if f.exists():
        assert 'used_ += dayplan.no_pictures_yet(bridge_get("autoPending").get("rows", []), now=at.astimezone(IST))' in f.read_text(encoding="utf-8")
    else:
        assert 'used_ += dayplan.no_pictures_yet(bridge("autoPending")' in (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
