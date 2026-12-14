"""owner 14 Dec: Google News RSS 503 on every search made the power-cut run last 33 minutes; after 3 failures it is skipped for 10 minutes"""
import sys, time
from pathlib import Path
import pytest, requests
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
import allnews


class _Resp:
    status_code = 503


def _boom(q):
    raise requests.HTTPError("503 Server Error", response=_Resp())


def test_breaker_opens_after_three_503(monkeypatch):
    monkeypatch.setattr(allnews, "_from_google_raw", _boom)
    allnews._GCB.update(fails=0, until=0.0)
    for _ in range(3):
        with pytest.raises(requests.HTTPError):
            allnews.from_google("x")
    calls = []
    monkeypatch.setattr(allnews, "_from_google_raw", lambda q: calls.append(q) or [])
    with pytest.raises(RuntimeError):
        allnews.from_google("y")
    assert calls == []          # not even tried
    allnews._GCB["until"] = time.time() - 1      # after 10 minutes it is tried again
    assert allnews.from_google("z") == [] and calls == ["z"] and allnews._GCB["fails"] == 0


def test_success_resets_and_404_does_not_count(monkeypatch):
    allnews._GCB.update(fails=2, until=0.0)
    monkeypatch.setattr(allnews, "_from_google_raw", lambda q: [{"url": "u"}])
    assert allnews.from_google("a") == [{"url": "u"}] and allnews._GCB["fails"] == 0
    class R404: status_code = 404
    def nf(q): raise requests.HTTPError("404", response=R404())
    monkeypatch.setattr(allnews, "_from_google_raw", nf)
    with pytest.raises(requests.HTTPError):
        allnews.from_google("b")
    assert allnews._GCB["fails"] == 0


def test_function_name_kept():
    assert allnews.from_google.__name__ == "from_google"
