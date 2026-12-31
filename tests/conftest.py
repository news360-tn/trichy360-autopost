"""owner 12 Dec: config "facebook_limited" is on for the pages Meta limited (Erode, Karur, Tirupur, Trichy). The older Facebook tests
check the normal rules, so every test runs with it OFF (FB_LIMITED_OFF=1); tests/test_fb_limited_12dec.py switches it on itself."""
import os

import pytest

os.environ.setdefault("SHARED_SCORE_OFF", "1")      # owner 29 Dec: the older tests check the page's own engine; tests/test_shared_score_29dec.py switches it on
os.environ.setdefault("NEWS_SITEMAPS", "0")      # owner 28 Dec: no test reads the live news lists of the papers
os.environ.setdefault("GUARD_TEST", "1")      # owner 31 Dec: the account stop never reads the network in a test; tests/test_safe_posting_31dec.py switches it on
for _k, _v in (("FB_BLOCK_PAUSE_H", "6"), ("FB_GAP_MIN", "30"), ("FB_URGENT_GAP_MIN", "0")):      # owner 31 Dec: 24 h, 60 min and 60 min; the older tests check the rules with their own numbers
    os.environ.setdefault(_k, _v)
os.environ.setdefault("NEWS_POSTER", "0")      # owner 27 Dec: the older tests check the all-reels day (24 news); tests/test_news_poster_27dec.py switches it on


@pytest.fixture(autouse=True)
def _facebook_limited_off(monkeypatch):
    monkeypatch.setenv("FB_LIMITED_OFF", "1")
    monkeypatch.setenv("FB_POWER_ONLY_OFF", "1")
    monkeypatch.setenv("YT_POWER_ONLY_OFF", "1")      # owner 17 Dec: the power-cut-only rule; test_power_cut_only_17dec.py switches it on
    monkeypatch.setenv("FB_VIEWS_OFF", "1")      # owner 12 Dec: the views rule too
    monkeypatch.setenv("FB_DAILY_MAX_OFF", "1")      # owner 22 Dec: the 10-a-day Facebook / YouTube maximum; tests/test_volume_22dec.py switches it on
    monkeypatch.setenv("YT_DAILY_MAX_OFF", "1")
    monkeypatch.setenv("FB_FIRST_COMMENT_ON", "1")      # owner 12 Dec: first comment off in config; older tests check its rules
    monkeypatch.setenv("FIRST_COMMENT_ALL_ON", "1")      # owner 23 Dec: comment on sensitive news only; tests/test_first_comment_sensitive_23dec.py checks that rule
    monkeypatch.setenv("DAILY_POSTS_ON", "1")      # owner 31 Dec: rasipalan and gold rate are off in config; the older tests check their rules
    monkeypatch.setenv("CALM_ONLY_OFF", "1")      # owner 31 Dec: no sensitive news on Facebook / YouTube; tests/test_safe_posting_31dec.py checks it
    monkeypatch.setenv("EVENING_RESERVE_OFF", "1")      # owner 13 Dec: the older cap tests check 20 + 5; test_evening_reserve_13dec.py switches it on


@pytest.fixture(autouse=True)
def _media_host_state(monkeypatch, tmp_path, request):
    """owner 14 Dec: the 'Cloudinary skipped today' / 'R2 full today' memory and the made-pictures / alert files never touch the
    real poster/prebuilt or the repo root during a test, and every test starts with a fresh memory"""
    import sys
    from pathlib import Path
    p = str(Path(__file__).resolve().parent.parent / "poster")
    if p not in sys.path:
        sys.path.insert(0, p)
    if "test_safe_posting_31dec" not in request.module.__name__:      # owner 31 Dec: the older tests do not know the pages that are off today
        import guard
        monkeypatch.setattr(guard, "off_pages", lambda: {})
    try:
        import githost
        monkeypatch.setattr(githost, "CLD_STATE", tmp_path / "_cloudinary_full.json", raising=False)
        monkeypatch.setattr(githost, "_CLD", {}, raising=False)
    except Exception:
        pass
    try:
        import r2host
        monkeypatch.setattr(r2host, "_FULL", {}, raising=False)
    except Exception:
        pass
    try:
        import errnote      # 15 Dec: a test's posting error never lands in the real poster/posting_errors.json
        monkeypatch.setattr(errnote, "FILE", tmp_path / "posting_errors.json", raising=False)
    except Exception:
        pass
    mod = sys.modules.get("post")
    if mod is not None:
        monkeypatch.setattr(mod, "ALERT_FILE", tmp_path / ".post_alert", raising=False)
        monkeypatch.setattr(mod, "AUTOIMG_DIR", tmp_path / "_autoimg", raising=False)
        if "test_double_and_date_31dec" not in request.module.__name__:      # owner 31 Dec: a test's story number may be the one of a real saved text
            monkeypatch.setattr(mod, "checked_text", lambda row, page: row, raising=False)
        if "test_link_dm_31dec" not in request.module.__name__ and hasattr(mod, "CONFIG"):      # owner 31 Dec: the older tests check the public link line
            monkeypatch.setitem(mod.CONFIG, "link_ask", False)
        if "test_safe_posting_31dec" not in request.module.__name__ and hasattr(mod, "CONFIG"):      # owner 31 Dec: the older tests check the page's own pace and cap
            monkeypatch.setitem(mod.CONFIG["posting"], "gap_for_all", False)


@pytest.fixture(autouse=True)
def _day_list_file(monkeypatch, tmp_path):
    """owner 31 Dec: the news of the tests never land in the real list of the day (research_free/archive/day_list.json) - the 4 PM mail reads it"""
    import sys
    from pathlib import Path
    p = str(Path(__file__).resolve().parent.parent / "research_free")
    if p not in sys.path:
        sys.path.append(p)
    import daylist
    monkeypatch.setattr(daylist, "FILE", tmp_path / "day_list.json")
