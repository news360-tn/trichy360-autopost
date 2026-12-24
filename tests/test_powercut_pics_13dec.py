"""owner 13 Dec: power cuts use the owner's pictures (5 per reel, cover turning with the story); other news unchanged"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
import powercut_pics as P  # noqa: E402

CUT = {"story_id": "RN-900", "row": 5, "category": "மின் தடை", "headline_ta": "கோவை மாவட்டத்தில் நாளை மின்தடை", "headline_en": "Power shutdown tomorrow"}
OTHER = {"story_id": "RN-901", "row": 6, "category": "விபத்து", "headline_ta": "பொள்ளாச்சி அருகே லாரி மோதி விபத்து", "headline_en": "Lorry accident near Pollachi"}


def test_pool_has_owner_pictures():
    assert len(P.pool()) >= 5


def test_power_cut_gets_five_different_pictures(monkeypatch):
    monkeypatch.setattr(P, "enabled", lambda cfg_path=None: True)      # owner 22 Dec: own_pictures is off in config; the rules of the switch-on state are checked here
    pics = P.choose("RN-900")
    assert len(pics) == 5 and len(set(pics)) == 5


def test_consecutive_stories_open_differently(monkeypatch):
    monkeypatch.setattr(P, "enabled", lambda cfg_path=None: True)      # owner 22 Dec: own_pictures is off in config; the rules of the switch-on state are checked here
    firsts = [P.choose(f"RN-{n}")[0] for n in range(900, 905)]
    assert all(a != b for a, b in zip(firsts, firsts[1:]))


def test_empty_pool_gives_nothing(tmp_path):
    assert P.choose("RN-900", folder=tmp_path) == []


def _post(monkeypatch):
    import post
    sent = []
    monkeypatch.setattr(post, "upload", lambda p, kind: f"https://media/{Path(p).name}")
    monkeypatch.setattr(post, "bridge_post", lambda action, body: sent.append((action, body)) or {"ok": True})
    return post, sent


def test_switched_off_gives_no_owner_pictures(monkeypatch):
    monkeypatch.setattr(P, "enabled", lambda cfg_path=None: False)
    assert P.choose("RN-900") == []      # owner 22 Dec: each notice gets its own AI picture


def test_power_cut_row_uses_owner_pictures(monkeypatch):
    monkeypatch.setattr(P, "enabled", lambda cfg_path=None: True)      # owner 22 Dec: own_pictures is off in config; the rules of the switch-on state are checked here
    post, sent = _post(monkeypatch)
    assert post.owner_powercut_pictures(dict(CUT)) is True
    urls = sent[0][1]["images"]
    assert len(urls) == 5 and all("powercut_" in u and u.endswith("#ai") for u in urls)


def test_other_news_unchanged(monkeypatch):
    post, sent = _post(monkeypatch)
    assert post.owner_powercut_pictures(dict(OTHER)) is False and not sent


def test_empty_pool_falls_back_to_ai(monkeypatch, tmp_path):
    post, sent = _post(monkeypatch)
    monkeypatch.setattr(P, "POOL", tmp_path)
    assert post.owner_powercut_pictures(dict(CUT)) is False and not sent
