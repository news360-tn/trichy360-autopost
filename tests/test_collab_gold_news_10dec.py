"""owner 9-10 Dec: (1) the gold rate reel is ONE post per group like the rasipalan - the owner page + 3 collaborators, a collaborator
page accepts the invite and posts its own only when no invite comes; (2) the invited page accepts news collaborations through the
Facebook login (poster/collab.py); (3) the rasipalan and gold reels: two colour themes (red + gold, blue + gold), only the 360 logo,
no words under Instagram's top bar, no follow end card."""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "goldrate"))
sys.path.insert(0, str(ROOT / "poster"))
import collab      # noqa: E402
import gold_daily as G      # noqa: E402
import gold360_render as D      # noqa: E402
import gold_reel      # noqa: E402

DAY = date(2026, 12, 10)


# ---------------- poster/collab.py ----------------
def test_groups_match_the_rasipalan():
    assert collab.GROUPS == {"namakkal": ["salem", "karur"], "coimbatore": ["erode", "tirupur", "trichy"]}
    assert collab.OWNER["trichy"] == "coimbatore" and collab.OWNER["salem"] == "namakkal" and not {"rasipuram", "madurai", "ranipet", "kallakurichi"} & set(collab.OWNER)
    assert collab.collaborators("coimbatore") == ["erode360.official", "tiruppur360.official", "trichy360.official"]
    assert collab.collaborators("salem") == []
    src = (ROOT / "rasipalan" / "rasi_daily.py").read_text(encoding="utf-8")
    assert 'COLLAB_GROUPS = {"namakkal": ["salem", "karur"], "coimbatore": ["erode", "tirupur", "trichy"]}' in src


def test_find_todays_invite():
    mark = G.gold_mark(DAY)
    data = [{"media_id": "1", "media_owner_username": "someone", "caption": mark},
            {"media_id": "2", "media_owner_username": "namakkal360.official", "caption": "yesterday"},
            {"media_id": "3", "media_owner_username": "namakkal360.official", "caption": "🎬 💰 இன்றைய " + mark, "permalink": "p3"}]
    assert collab.find(data, mark, "namakkal360.official") == ("3", "p3")
    assert collab.find(data[:2], mark, "namakkal360.official") is None
    assert collab.find([{"id": "9", "username": "NAMAKKAL360.official"}], mark, "namakkal360.official") == ("9", "")      # no caption given


class FakeResp:
    def __init__(self, d):
        self.d = d

    def json(self):
        return self.d


def test_invites_use_the_facebook_login(monkeypatch):
    monkeypatch.setenv("FB_PAGE_ID_RASIPURAM", "pid")
    monkeypatch.setenv("FB_TOKEN_RASIPURAM", "secret")
    calls = []

    def fake_get(url, params=None, timeout=None):
        calls.append(("GET", url, params))
        return FakeResp({"instagram_business_account": {"id": "igid"}})

    def fake_request(method, url, params=None, data=None, timeout=None):
        calls.append((method, url, data))
        return FakeResp({"success": True})
    monkeypatch.setattr(collab.requests, "get", fake_get)
    monkeypatch.setattr(collab.requests, "request", fake_request)
    assert collab.accept("rasipuram", 123) == {"success": True}
    assert calls[0][1].startswith("https://graph.facebook.com/") and calls[0][1].endswith("/pid")
    assert calls[1][0] == "POST" and calls[1][1].endswith("/igid/collaboration_invites")
    assert calls[1][2] == {"media_id": "123", "accept": "true", "access_token": "secret"}


def test_invites_say_why_when_no_login(monkeypatch):
    monkeypatch.delenv("FB_PAGE_ID_KARUR", raising=False)
    with pytest.raises(RuntimeError) as e:
        collab.invites("karur", "GET")
    assert "FB_PAGE_ID_KARUR" in str(e.value) and "secret" not in str(e.value)


def test_join_waits_then_accepts(monkeypatch):
    t = [0.0]
    seen = []

    def fake_invites(page, method, ig_token=None, **k):
        seen.append(method)
        if method == "POST":
            return {"success": True}
        return {"data": [{"media_id": "m9", "media_owner_username": "coimbatore360.official", "caption": "x " + G.gold_mark(DAY)}]
                if t[0] >= 240 else []}
    monkeypatch.setattr(collab, "invites", fake_invites)
    got = collab.join("erode", G.gold_mark(DAY), 45 * 60, log=lambda *a: None, sleep=lambda s: t.__setitem__(0, t[0] + s),
                      clock=lambda: t[0])
    assert got == ("m9", "") and seen == ["GET", "GET", "GET", "POST"]


def test_join_gives_up_and_never_raises(monkeypatch):
    t = [0.0]
    monkeypatch.setattr(collab, "invites", lambda *a, **k: {"data": []})
    assert collab.join("erode", "m", 600, log=lambda *a: None, sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0]) is None
    assert t[0] >= 600
    monkeypatch.setattr(collab, "invites", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Unsupported post request")))
    assert collab.join("erode", "m", 600, log=lambda *a: None, sleep=lambda s: pytest.fail("waited"), clock=lambda: 0) is None
    assert collab.join("coimbatore", "m", 600, log=lambda *a: None) is None      # the owner page never waits


# ---------------- the gold reel ----------------
def test_gold_mark_is_in_the_reel_caption():
    r = G.rates_for_slides([], DAY, {"g22": 11910, "g24": 12993}, None)
    p = G.PAGES["salem"]
    assert G.gold_mark(DAY) in G.reel_caption(G.caption(p, DAY, r))
    assert G.gold_mark(DAY, pm=True) in G.reel_caption(G.pm_caption(p, DAY, dict(r, g22_prev=11900, g24_prev=12980)))


def _post(monkeypatch, tmp_path, pg, joined, invited=False):
    monkeypatch.setattr(G, "DRY", False)
    monkeypatch.setattr(G, "STATE_DIR", tmp_path)
    monkeypatch.setattr(gold_reel, "make", lambda *a, **k: (tmp_path / "r.mp4", []))
    monkeypatch.setattr(G, "reel_done", lambda *a, **k: "")
    up, pub, acc = [], [], []
    monkeypatch.setattr(G, "upload_video", lambda p: up.append(p) or "https://v")

    def fake_publish(tok, url, cap, collab=None):
        pub.append(collab)
        G._INVITED[0] = invited
        return "m1", "own-link"
    monkeypatch.setattr(G, "publish_reel", fake_publish)
    monkeypatch.setattr(G, "join_gold", lambda *a, **k: joined)
    monkeypatch.setattr(G, "accept_others", lambda pg, day, pm=False: acc.append(pg))
    got = G.post_reel(pg, {}, {}, [], "cap", tmp_path, "tok", DAY)
    return got, up, pub, acc


def test_collaborator_accepts_instead_of_posting(monkeypatch, tmp_path):
    got, up, pub, acc = _post(monkeypatch, tmp_path, "salem", ("owner-mid", "owner-link"))
    assert got == ("owner-mid", "owner-link") and pub == [] and up == []      # nothing posted, nothing uploaded (Facebook is off)
    assert json.loads(G.reel_path("salem").read_text())["permalink"] == "owner-link"      # the day counts as done


def test_collaborator_posts_its_own_when_no_invite(monkeypatch, tmp_path):
    got, up, pub, acc = _post(monkeypatch, tmp_path, "salem", None)
    assert got == ("m1", "own-link") and pub == [[]] and up      # its own reel, no collaborators


def test_owner_invites_its_group(monkeypatch, tmp_path):
    got, up, pub, acc = _post(monkeypatch, tmp_path, "namakkal", None, invited=True)
    assert pub == [["salem360.official", "karur360.official"]] and acc == ["namakkal"]


def test_join_gold_only_for_collaborators(monkeypatch):
    monkeypatch.setattr(G, "DRY", False)
    called = []
    monkeypatch.setattr(collab, "join", lambda *a, **k: called.append(a) or None)
    G.join_gold("namakkal", DAY)
    G.join_gold("trichy", DAY, pm=True)
    assert [c[0] for c in called] == ["trichy"] and called[0][1] == G.gold_mark(DAY, True) and called[0][2] == G.GOLD_COLLAB_WAIT_MIN * 60
    monkeypatch.setattr(G, "DRY", True)
    assert G.join_gold("trichy", DAY) is None and len(called) == 1
    monkeypatch.setattr(G, "DRY", False)
    monkeypatch.setattr(G, "GOLD_COLLAB", False)
    assert G.join_gold("trichy", DAY) is None and G.collab_users("namakkal") == []


def test_publish_reel_sends_the_collaborators(monkeypatch):
    sent = []

    def fake_ig(method, path, token, **k):
        if path == "me":
            return {"user_id": "1"}
        if path.endswith("/media"):
            sent.append(k)
            if "collaborators" in k and len(sent) == 1 and refuse[0]:
                raise RuntimeError("Instagram 1/media: collaborators not allowed")
            return {"id": "c1"}
        return {"id": "m1", "permalink": "p"}
    monkeypatch.setattr(G, "ig", fake_ig)
    monkeypatch.setattr(G, "wait_ready", lambda *a, **k: None)
    refuse = [False]
    assert G.publish_reel("tok", "https://v", "cap", ["a", "b"]) == ("m1", "p") and G._INVITED[0]
    assert json.loads(sent[0]["collaborators"]) == ["a", "b"] and sent[0]["thumb_offset"] == "3400"
    sent.clear()
    refuse[0] = True
    assert G.publish_reel("tok", "https://v", "cap", ["a"]) == ("m1", "p") and not G._INVITED[0]
    assert "collaborators" not in sent[-1]      # refused -> the reel still goes out


def _fake_instagram(refuse_over=99, publish_fails_over=99, published=False):
    """Instagram that refuses a post with more than refuse_over collaborators / does not publish one with more than publish_fails_over"""
    made, out = [], []

    def ig(method, path, token, **k):
        if path.endswith("/media"):
            n = len(json.loads(k.get("collaborators", "[]")))
            if n > refuse_over:
                raise RuntimeError("Instagram media: too many collaborators")
            made.append(n)
            return {"id": f"c{n}"}
        if path.endswith("/media_publish"):
            if int(k["creation_id"][1:]) > publish_fails_over:
                raise RuntimeError("Instagram media_publish: error")
            out.append(int(k["creation_id"][1:]))
            return {"id": "m"}
        return {"status_code": "PUBLISHED" if published else "FINISHED"}
    return ig, made, out


def test_four_collaborators_then_three_then_none():
    four, quiet = ["a", "b", "c", "d"], lambda *a: None
    ig, made, out = _fake_instagram()
    assert collab.publish(ig, "1", "t", four, lambda c: None, quiet, media_type="REELS") == ("m", four) and made == [4]
    ig, made, out = _fake_instagram(refuse_over=3)
    assert collab.publish(ig, "1", "t", four, lambda c: None, quiet)[1] == four[:3] and out == [3]
    ig, made, out = _fake_instagram(refuse_over=0)
    assert collab.publish(ig, "1", "t", four, lambda c: None, quiet) == ("m", []) and out == [0]
    ig, made, out = _fake_instagram(publish_fails_over=3)
    assert collab.publish(ig, "1", "t", four, lambda c: None, quiet)[1] == four[:3] and out == [3]
    ig, made, out = _fake_instagram(publish_fails_over=3, published=True)      # Instagram published it although it answered an error
    with pytest.raises(RuntimeError):
        collab.publish(ig, "1", "t", four, lambda c: None, quiet)
    ig, made, out = _fake_instagram(publish_fails_over=0)      # 3 collaborators: a failed publish call is not repeated (as before)
    with pytest.raises(RuntimeError):
        collab.publish(ig, "1", "t", four[:3], lambda c: None, quiet)
    assert made == [3]


def test_no_gold_rate_on_rasipuram(monkeypatch):
    monkeypatch.setenv("GOLD_PAGES", "rasipuram")
    monkeypatch.setattr(G, "DRY", False)
    monkeypatch.setattr(G, "bridge_get", lambda *a, **k: pytest.fail("Rasipuram 360 must not be opened"))
    assert G.main() == 0


def test_trichy_accepts_gold_for_the_new_pages(monkeypatch):
    monkeypatch.setattr(G, "DRY", False)
    acc = []

    def invites(page, method, ig_token=None, **k):
        if page == "madurai":
            raise RuntimeError("no Facebook login")
        return {"data": [{"media_id": "g-" + page, "media_owner_username": "namakkal360.official", "caption": G.gold_mark(DAY)}]}
    monkeypatch.setattr(collab, "invites", invites)
    monkeypatch.setattr(collab, "accept", lambda page, mid, ig_token=None: acc.append((page, mid)))
    G.accept_others("trichy", DAY)
    assert acc == []      # not in a group: nothing is accepted for them
    monkeypatch.setattr(collab, "OWNER", dict(collab.OWNER, madurai="coimbatore", ranipet="namakkal", kallakurichi="namakkal"))      # once the owner adds them
    G.accept_others("trichy", DAY)
    assert acc == [("ranipet", "g-ranipet"), ("kallakurichi", "g-kallakurichi")]
    G.accept_others("salem", DAY)
    assert len(acc) == 2


# ---------------- the news collaboration ----------------
def test_news_accept_uses_the_facebook_login():
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    if "def accept_collab(page, mid):" not in src:
        pytest.skip("this page invites no other page on its news")
    body = src.split("def accept_collab(page, mid):", 1)[1].split("\ndef ", 1)[0]
    assert "collab.accept(page, mid" in body and "except Exception" in body
    if "collab_page(row, PAGE)" in src and 'CONFIG.get("collab_username"' in src:      # a page that invites another page
        assert src.count("accept_collab(COLLAB, mid)") == 3      # reel, picture post, ready-made reel


# ---------------- the look ----------------
def test_two_themes_and_the_360_logo():
    red, blue = D.GROUP_THEMES["நாமக்கல்"], D.GROUP_THEMES["கோவை"]
    assert red[:4] == D._BASE and blue[0] == "#071A3C"
    for n in ("நாமக்கல்", "இராசிபுரம்", "சேலம்", "கரூர்"):
        assert D.GROUP_THEMES[n] == red
    for n in ("கோவை", "கோயம்புத்தூர்", "ஈரோடு", "திருப்பூர்", "திருச்சி"):
        assert D.GROUP_THEMES[n] == blue
    assert D.LOGO360 == "kit/logo_360_round.png" and (ROOT / D.LOGO360).exists()
    assert not (ROOT / "kit" / "logo_360_redgold.png").exists() and not (ROOT / "kit" / "logo_360_bluegold.png").exists()
    r = G.rates_for_slides([], DAY, {"g22": 11910, "g24": 12993}, {"silver": 201})
    html = D.reel_page(dict(G.PAGES["erode"], logo=ROOT / "kit" / "logo_erode.png"), r)
    assert "#071A3C" in html and "#3A070B" not in html and "logo_360_round.png" in html and "logo_erode" not in html
    assert "padding-top:250px" in html      # the band's words start below Instagram's top bar


def test_parrot_has_no_page_logo_and_no_follow():
    src = (ROOT / "rasipalan" / "rasi_parrot.py").read_text(encoding="utf-8")
    assert "p['logo']" not in src and 'p["logo"]' not in src and "Follow @" not in src.split("def caption_text", 1)[0]
    assert "ஃபாலோ" not in src and "G.logo360(" in src and "group=True" in src
