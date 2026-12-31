"""owner 29 Dec: the news video carousel (poster/lowcar.py) carries Meta's AI label like every other post; its slides never do."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import lowcar      # noqa: E402

P = lowcar.P


def run(monkeypatch, refuse=None):
    sent = []

    def ig(method, path, token, **p):
        sent.append(dict(p))
        if refuse and p.get("media_type") == "CAROUSEL" and refuse(p):
            raise RuntimeError(refuse(p))
        return {"id": str(len(sent)), "permalink": "https://www.instagram.com/p/x/"}
    monkeypatch.setattr(P, "ig", ig)
    monkeypatch.setattr(P, "ig_account", lambda token: ("1", "x"))
    monkeypatch.setattr(P, "wait_ready", lambda *a, **k: None)
    monkeypatch.setattr(P, "AI_LABEL_REFUSED", [False])
    monkeypatch.setitem(P.CONFIG, "meta_ai_label", True)
    try:
        got = lowcar.publish_video_carousel("t", ["u1", "u2"], "caption")
    except RuntimeError as e:
        got = e
    return got, [p for p in sent if p.get("media_type") == "CAROUSEL"], [p for p in sent if p.get("is_carousel_item")]


def test_label_on_the_carousel_never_on_its_slides(monkeypatch):
    got, cars, kids = run(monkeypatch)
    assert got[1] and len(cars) == 1 and cars[0]["is_ai_generated"] == "true"
    assert len(kids) == 2 and not any("is_ai_generated" in k for k in kids)


def test_refused_label_stops_the_post(monkeypatch):      # owner 31 Dec
    got, cars, _ = run(monkeypatch, lambda p: "(#100) Invalid parameter is_ai_generated" if "is_ai_generated" in p else "")
    assert isinstance(got, RuntimeError) and len(cars) == 1 and cars[0]["is_ai_generated"] == "true"


@pytest.mark.parametrize("why", ["Media upload has failed", "server error 500"])
def test_another_error_is_not_tried_again(monkeypatch, why):
    got, cars, _ = run(monkeypatch, lambda p: why)
    assert isinstance(got, RuntimeError) and len(cars) == 1
