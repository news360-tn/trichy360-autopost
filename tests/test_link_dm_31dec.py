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
                                     ("லாரி மோதி தொழிலாளி உயிரிழப்பு", True), ("போக்சோ வழக்கில் ஒருவர் கைது", False), ("கடன் தொல்லையால் ஒருவர் தற்கொலை", False),
                                     ("12 வயது சிறுமி கொலை: ஒருவர் கைது", False), ("நாளை மின்தடை: பகுதிகள் விவரம்", False)])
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
        assert LINK not in t and post.LINK_LINE in t and "📰 Source: " in t
    assert cap.index("📩") < cap.index("📰") < cap.index("#")
    assert post.is_source_comment(com)
    assert "🔗 " + LINK in post.source_comment(row(), link_shown=True)      # YouTube and Facebook send no private message
    bad = row("போக்சோ வழக்கில் ஒருவர் கைது")
    assert LINK not in post.source_comment(bad) and "📩" not in post.source_comment(bad)


def test_official_site():
    assert post.official_site(row(caption="📝 Apply: https://tnpsc.gov.in/apply\n#x")) == "https://tnpsc.gov.in/apply"
    assert post.official_site(row(caption="www.tnpsc.gov.in இணையதளத்தில்")) == "https://www.tnpsc.gov.in"
    assert post.official_site(row()) == ""


def test_reel_says_it_before_the_follow_line_on_the_end_card():
    import reel4
    src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
    assert "LINK" in reel4.link_box({"link_say": post.LINK_SAY}) and reel4.link_box({}) == ""
    assert "இரங்கல்" in reel4.link_box({"link_say": "x", "mourn": True})
    assert reel4.max_seconds({"link_say": "x"}) == reel4.max_seconds({}) + reel4.LINK_S
    assert reel4.LINK_S == post.LINK_EXTRA_S
    assert "end_t = round(ends[-2] + 0.12, 3)" in src
    assert '"link_say": LINK_SAY if link_ask(row) else ""' in (ROOT / "poster" / "post.py").read_text(encoding="utf-8")


def test_speak_joins_the_link_line_and_the_follow_line(monkeypatch, tmp_path):
    import subprocess
    import reel4
    said = []

    def fake(work, spec, texts):
        said.extend(texts)
        for i in range(len(texts)):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=300:d=1", "-ar", "22050", "-ac", "1", str(work / f"line{i}.wav")], check=True)
    monkeypatch.setattr(reel4, "_speak", fake)
    reel4.speak(tmp_path, {"link_say": "L"}, ["a", "b", "follow"])
    assert said == ["a", "b", "L", "follow"]
    assert sorted(f.name for f in tmp_path.glob("line*.wav")) == ["line0.wav", "line1.wav", "line2.wav"]
    assert 2.1 < reel4.V3.wav_dur(tmp_path / "line2.wav") < 2.4


@pytest.mark.parametrize("t,ok", [("LINK", True), ("link please 🙏", True), ("லிங்க்", True), ("லிங்க் அனுப்புங்க", True), ("Lynk", True), ("Blinking", False),
                                  ("லிங்கம் கோவில்", False), ("இது பொய் செய்தி", False), ("see https://x.y link", False), ("", False)])
def test_asks(t, ok):
    assert linkdm.asks(t) is ok


class Insta:
    def __init__(self, comments, count=None, fail=None):
        self.comments, self.count, self.fail, self.sent, self.reads = comments, count or len(comments), fail, [], 0

    def ig(self, method, path, token, **kw):
        assert method == "GET"
        if path == "me":
            return {"user_id": "9", "username": "own.page"}
        if path.endswith("/media"):
            return {"data": [{"id": "77", "comments_count": self.count, "timestamp": "x"}]}
        self.reads += 1
        return {"data": self.comments}

    def send(self, uid, tok, cid, text):
        if self.fail:
            raise RuntimeError(self.fail)
        self.sent.append((cid, text))


def comment(i, text, user="viewer", days=0):
    return {"id": str(i), "text": text, "username": user, "timestamp": (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S+0000")}


@pytest.fixture
def page(monkeypatch, tmp_path):
    def start(fake):
        monkeypatch.setattr(linkdm, "STATE", tmp_path / "state")
        monkeypatch.setattr(linkdm, "HERE", tmp_path)
        monkeypatch.setattr(linkdm, "token", lambda p: "T")
        monkeypatch.setattr(linkdm.time, "sleep", lambda s: None)
        monkeypatch.setattr(linkdm.post, "ig", fake.ig)
        monkeypatch.setattr(linkdm, "send", fake.send)
        return fake
    (tmp_path / "posted").mkdir()
    (tmp_path / "posted" / "20261231-100000-p-RN-1.json").write_text(json.dumps({"media_id": "77", "source": LINK, "apply": "https://tnpsc.gov.in", "at": f"{datetime.now():%Y-%m-%d}"}))
    return start


def test_one_message_for_one_comment(page, capsys):
    f = page(Insta([comment(1, "LINK"), comment(2, "நல்ல செய்தி"), comment(3, "LINK", user="own.page"), comment(4, "link", days=8)]))
    linkdm.run("p")
    assert [c for c, _ in f.sent] == ["1"] and LINK in f.sent[0][1] and "https://tnpsc.gov.in" in f.sent[0][1]
    linkdm.run("p")      # no new comment: nothing is read, nothing is sent again
    assert f.reads == 1 and len(f.sent) == 1
    f.count = 5
    linkdm.run("p")
    assert f.reads == 2 and len(f.sent) == 1
    out = capsys.readouterr().out + (linkdm.STATE / "p.json").read_text()
    assert "viewer" not in out and "செய்தி" not in out      # the repo and its logs are public


def test_count_sends_and_saves_nothing(page):
    f = page(Insta([comment(1, "LINK")]))
    assert linkdm.run("p", count=True)["asked"] == 1 and not f.sent and not linkdm.STATE.exists()


def test_a_limit_waits_a_refused_comment_does_not_come_back(page):
    f = page(Insta([comment(1, "LINK")], fail="Instagram messages: {'message': 'Too many calls', 'code': 613}"))
    linkdm.run("p")
    f.fail = None
    linkdm.run("p")
    assert len(f.sent) == 1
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
    g = page(Insta([comment(8, "LINK")], count=20))      # no link known: nothing is promised or sent
    linkdm.run("p")
    assert not g.sent


def test_the_five_minute_check_runs_it():
    y = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")
    assert re.search(r"python poster/linkdm\.py [a-z0-9 ]+ \|\| true", y) and "git add -f poster/linkdm_state" in y
    assert "poster/linkdm_state/*.json merge=jsonmerge" in (ROOT / ".gitattributes").read_text(encoding="utf-8")
