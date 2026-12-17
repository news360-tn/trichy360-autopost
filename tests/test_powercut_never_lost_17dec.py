"""owner 17 Dec: two power cuts of 17 Dec were never posted - Karur RN-610 (held: English place names in brackets in the voice script)
and Tirupur RN-813 (on Hold after 3 Instagram errors). Neither may happen again."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))
import known_issues  # noqa: E402
import post  # noqa: E402


def test_english_in_brackets_removed():
    s = {"headline_ta": "கரூர் பாலம்பாள்புரம் பகுதியில் நாளை மின்தடை", "reel_script": "பாலம்பாள்புரம் (Balambalpuram), ஆலமரத்துப்பட்டி (Alamara Koil) பகுதிகளில் மின்தடை.",
         "caption": "x", "slides_spec": "{}"}
    fixed = known_issues.repair(s)
    assert "Balambalpuram" not in fixed["reel_script"] and "Koil" not in fixed["reel_script"]
    assert "பாலம்பாள்புரம்" in fixed["reel_script"]


def test_power_cut_not_held_before_its_day(monkeypatch, tmp_path):
    store = {}
    monkeypatch.setattr(post, "_tries_load", lambda: dict(store))
    monkeypatch.setattr(post, "_tries_save", lambda d: (store.clear(), store.update(d)))
    monkeypatch.setattr(post, "ig_pause", lambda *a, **k: None)
    sent = []
    monkeypatch.setattr(post, "bridge_post", lambda action, body: sent.append(action) or {"ok": True})
    monkeypatch.setattr(post, "alert", lambda *a, **k: None)
    day = datetime.now(post.IST).date() + timedelta(days=1)
    row = {"row": 5, "story_id": "RN-PC", "headline_ta": f"திருப்பூர் பகுதியில் நாளை ({day.day} டிசம்பர்) மின்தடை",
           "headline_en": f"Power cut on {day:%d %B %Y}", "published": datetime.now(post.IST).date().isoformat()}
    for _ in range(len(post.RETRY_PLAN_MIN) + 4):
        post.report_failure(row, "reel", "container ERROR")
    assert "error" not in sent      # never put on Hold
    assert store.get("RN-PC:reel", {}).get("until")      # waits and is tried again


def test_other_news_still_held(monkeypatch):
    store = {}
    monkeypatch.setattr(post, "_tries_load", lambda: dict(store))
    monkeypatch.setattr(post, "_tries_save", lambda d: (store.clear(), store.update(d)))
    monkeypatch.setattr(post, "ig_pause", lambda *a, **k: None)
    sent = []
    monkeypatch.setattr(post, "bridge_post", lambda action, body: sent.append(action) or {"ok": True})
    monkeypatch.setattr(post, "alert", lambda *a, **k: None)
    row = {"row": 6, "story_id": "RN-N", "headline_ta": "திருப்பூரில் புதிய பேருந்து நிலையம்", "headline_en": "New bus stand"}
    for _ in range(len(post.RETRY_PLAN_MIN) + 1):
        post.report_failure(row, "reel", "container ERROR")
    assert sent.count("error") >= 3
