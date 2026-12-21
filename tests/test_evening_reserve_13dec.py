"""owner 13 Dec (deep analysis: news posted 17:00-23:30 gets the most views; Coimbatore used its 20 normal reels by 16:52): before
config evening_reserve.until (17:00 IST) at most DAILY_CAP - reserve normal news post; the rest stays queued for the evening. Power cuts,
must-go / must-topic / urgent-topic news, hand-started / owner-ticked news and news about TODAY are never held."""
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import post  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
NORMAL = {"story_id": "RN-1", "headline_ta": "கோவையில் புதிய பூங்கா திறப்பு", "category": "civic", "importance": "Medium"}


@pytest.fixture
def on(monkeypatch):
    monkeypatch.delenv("EVENING_RESERVE_OFF", raising=False)
    monkeypatch.setitem(post.CONFIG, "evening_reserve", {"on": True, "until": "17:00", "reserve": 6})
    monkeypatch.setattr(post, "SOFT_CAP", 20)
    monkeypatch.setattr(post, "is_priority_news", lambda r: False)
    monkeypatch.setattr(post, "high_signal", lambda r, pt=None: None)
    monkeypatch.setattr(post, "is_must_topic", lambda r: False)
    return monkeypatch


def at(h, m=0):
    return datetime(2026, 12, 13, h, m, tzinfo=IST)


def test_config_has_a_reserve():
    cfg = post.CONFIG.get("evening_reserve") or {}
    assert cfg.get("on") is True and 5 <= int(cfg.get("reserve")) <= 8 and cfg.get("until") == "18:00"


def test_morning_normal_news_waits_after_14(on):
    assert post.evening_hold(NORMAL, "p", n=13, now=at(10)) == ""
    why = post.evening_hold(NORMAL, "p", n=14, now=at(16, 59))
    assert "evening" in why


def test_after_17_the_reserve_is_free(on):
    assert post.evening_hold(NORMAL, "p", n=18, now=at(17, 0)) == ""
    assert post.evening_hold(NORMAL, "p", n=19, now=at(22, 30)) == ""


def test_power_cut_and_must_go_never_held(on):
    cut = dict(NORMAL, headline_ta="கோவை மாவட்டத்தில் நாளை மின்தடை", category="மின் தடை")
    assert post.evening_hold(cut, "p", n=17, now=at(9)) == ""
    on.setattr(post, "is_must_topic", lambda r: True)
    assert post.evening_hold(NORMAL, "p", n=17, now=at(9)) == ""


def test_today_news_and_hand_started_never_held(on):
    today = dict(NORMAL, headline_ta="கோவையில் இன்று மாலை தேர் திருவிழா")
    assert post.evening_hold(today, "p", n=16, now=at(9)) == ""
    hand = dict(NORMAL, notes="manual link")
    assert post.evening_hold(hand, "p", n=16, now=at(9)) == ""


def test_cap_wait_uses_the_reserve(on):
    on.setattr(post, "news_today", lambda page, now=None: 15)
    assert "evening" in post.cap_wait(NORMAL, "p") or datetime.now(IST).hour >= 17


def test_off_switch(on):
    on.setenv("EVENING_RESERVE_OFF", "1")
    assert post.evening_hold(NORMAL, "p", n=19, now=at(9)) == ""
    on.delenv("EVENING_RESERVE_OFF")
    on.setitem(post.CONFIG, "evening_reserve", {"on": False})
    assert post.evening_hold(NORMAL, "p", n=19, now=at(9)) == ""


# ---- owner 13 Dec: the power-cut check lands at :15 / :45 IST (Kovai Minnal's runs at about :50) ----
import watchdog as W  # noqa: E402


def utc(h, m):
    return datetime(2026, 12, 13, h, m, tzinfo=IST).astimezone(timezone.utc)


def test_powercut_check_lands_on_15_and_45():
    assert W.powercut_due(utc(10, 15), [("completed", utc(10, 3))])      # last at :03 -> the :15 slot starts one
    assert not W.powercut_due(utc(10, 20), [("completed", utc(10, 16))])
    assert not W.powercut_due(utc(10, 44), [("completed", utc(10, 16))])
    assert W.powercut_due(utc(10, 46), [("completed", utc(10, 16))])
    assert not W.powercut_due(utc(10, 46), [("completed", utc(10, 38))])      # a run 8 min before the slot counts for it
    assert not W.powercut_due(utc(11, 5), [("completed", utc(10, 46))])


def test_powercut_never_more_than_40_minutes_apart():
    assert W.powercut_due(utc(10, 30), [("completed", utc(9, 49))])
    assert not W.powercut_due(utc(10, 30), [("in_progress", utc(9, 0))])
