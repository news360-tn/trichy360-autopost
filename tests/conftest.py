"""owner 12 Dec: config "facebook_limited" is on for the pages Meta limited (Erode, Karur, Tirupur, Trichy). The older Facebook tests
check the normal rules, so every test runs with it OFF (FB_LIMITED_OFF=1); tests/test_fb_limited_12dec.py switches it on itself."""
import pytest


@pytest.fixture(autouse=True)
def _facebook_limited_off(monkeypatch):
    monkeypatch.setenv("FB_LIMITED_OFF", "1")
    monkeypatch.setenv("FB_VIEWS_OFF", "1")      # owner 12 Dec: the views rule too
    monkeypatch.setenv("FB_FIRST_COMMENT_ON", "1")      # owner 12 Dec: first comment off in config; older tests check its rules
    monkeypatch.setenv("EVENING_RESERVE_OFF", "1")      # owner 13 Dec: the older cap tests check 20 + 5; test_evening_reserve_13dec.py switches it on
