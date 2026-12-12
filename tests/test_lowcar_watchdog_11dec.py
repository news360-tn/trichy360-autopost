"""owner 11 Dec: GitHub started no 09:00 / 18:00 carousel schedule - the watchdog starts the news carousel instead"""
import datetime as d, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "poster"))
import watchdog as w

U = d.timezone.utc


def at(h, m):      # IST clock time on 11 Dec as UTC
    return d.datetime(2026, 12, 11, h, m, tzinfo=w.IST).astimezone(U)


import pytest


@pytest.fixture(autouse=True)
def _fixed_slots(monkeypatch):      # owner 12 Dec: the live time comes from the page's views; the mechanics use 09:00 / 18:00
    monkeypatch.setattr(w, "lowcar_slots", lambda ist: ((9, 0), (18, 0)))


def test_carousel_started_after_its_time():
    assert w.lowcar_due(at(18, 10), [("completed", at(12, 22))])
    assert "lowcar.yml" in w.decide(at(9, 6), None, None, [], [], "", None, lc_runs=[])


def test_not_before_not_late_not_twice():
    assert not w.lowcar_due(at(18, 3), [])
    assert not w.lowcar_due(at(18, 46), [])
    assert not w.lowcar_due(at(13, 0), [])
    assert not w.lowcar_due(at(18, 20), [("completed", at(18, 6))])
    assert not w.lowcar_due(at(18, 20), [("in_progress", at(17, 50))])
    assert not w.lowcar_due(at(18, 20), None)


def test_not_while_instagram_paused():
    assert "lowcar.yml" not in w.decide(at(18, 10), None, None, [], [], "", None, paused=True, lc_runs=[])
