"""owner 23 Dec: a power-cut page's town that is the district's own name shows once on the reel (was 'கள்ளக்குறிச்சி, கள்ளக்குறிச்சி')"""
import datetime, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
for d in ("poster", "research_free", "reel"):
    sys.path.insert(0, str(ROOT / d))


def _row(monkeypatch, town):
    import pcpages, cutshare
    monkeypatch.setattr(cutshare, "town_leads", lambda key, subs: ({"kind": "town", "names": [town]}, {"hook": town, "voice": town}), raising=False)
    p = {"district_ta": "கள்ளக்குறிச்சி", "district_en": "Kallakurichi", "follow": "கள்ளக்குறிச்சி 360 பக்கத்தை பின்தொடருங்கள்."}
    day = datetime.date(2026, 12, 22)
    block = {"day": day, "time": ("காலை 10 மணி முதல் மதியம் 3 மணி வரை", "காலை 10 – மதியம் 3"), "subs": [], "reason": ""}
    subs = [{"name": "பெத்தாசமுத்திரம்", "areas": ["நைனார்பாளையம்", "கீழ்குப்பம்", "பெத்தாசமுத்திரம்"], "office": ""}]
    return pcpages.stories("kallakurichi", p, day, block, subs, {"url": "https://x", "source": "தினமலர்"}, today=datetime.date(2026, 12, 21))[0]


def test_town_named_like_the_district_once(monkeypatch):
    assert _row(monkeypatch, "கள்ளக்குறிச்சி")["slides_spec"]["loc"] == "கள்ளக்குறிச்சி"


def test_other_town_keeps_the_district(monkeypatch):
    assert _row(monkeypatch, "சின்னசேலம்")["slides_spec"]["loc"] == "சின்னசேலம், கள்ளக்குறிச்சி"
