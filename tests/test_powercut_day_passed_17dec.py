"""owner 17 Dec (Namakkal RN-1268): a power-cut notice of the fast lane (owner_picked) whose cut day is over was posted the next day -
the cut-day check now runs for the fast lane too."""
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
import post  # noqa: E402

IST = post.IST


def _row(day):
    d = f"{day.day} டிசம்பர்" if day.month == 12 else day.strftime("%d %B")
    return {"story_id": "RN-T", "headline_ta": f"மாவட்டத்தில் {d.split()[0]} {'டிசம்பர்' if day.month == 12 else ''} மின்தடை".replace("  ", " "),
            "headline_en": f"Power cut on {day:%d %B %Y}", "published": (day - timedelta(days=2)).isoformat(), "source": "https://example.com/pc"}


def test_fast_lane_past_cut_is_held(monkeypatch):
    monkeypatch.setattr(post, "owner_picked", lambda row: True)
    monkeypatch.setattr(post, "picked_wrong_district", lambda row: "")
    monkeypatch.setattr(post, "link_hold", lambda row: "")
    monkeypatch.setattr(post, "is_ready_reel", lambda row: True)
    today = datetime.now(IST).date()
    assert post._skip_reason_base(_row(today - timedelta(days=1))).startswith("stale")
    assert post._skip_reason_base(_row(today + timedelta(days=1))) == ""
