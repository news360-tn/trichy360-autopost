"""owner 28 Dec: Madurai, Ranipet and Kallakurichi post 15 news a day (plain local news too, after the important ones)"""
import datetime, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import pcnews as N      # noqa: E402
import pcpages as P      # noqa: E402

RAW = json.loads((ROOT / "poster" / "pcpages.json").read_text(encoding="utf-8"))
NOW = datetime.datetime(2026, 12, 28, 21, 0, tzinfo=N.IST)


def test_fifteen_slots_fit_into_the_day():
    assert RAW["news_daily_max"] == 15 and RAW["daily_max"] == 15 and RAW["cuts_extra"] and RAW["news_gap_min"] == 45 and RAW["facebook"] is False      # owner 31 Dec, evening: 15 on every page
    assert N.allowed_by(NOW.replace(hour=6), RAW) == 1 and N.allowed_by(NOW.replace(hour=13, minute=59), RAW) == 8 and N.allowed_by(NOW, RAW) == 15
    few = dict(RAW, news_daily_max=5)
    assert N.allowed_by(NOW.replace(hour=13, minute=59), few) == 3 and N.allowed_by(NOW, few) == 5
    assert RAW["news_gap_min"] * 15 <= (RAW["news_to_hour"] - RAW["news_from_hour"]) * 60


def _run(titles, **more):
    items = [{"url": f"https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/n/{4410000 + i}", "title": t} for i, t in enumerate(titles)]
    text = {x["url"]: x["title"] for x in items}
    read = lambda u: dict({"title": text[u], "text": "மதுரை: " + "மதுரை மாவட்டத்தில் இந்தப் பகுதி மக்கள் அவதிப்படுகின்றனர். " * 8, "published": (NOW - datetime.timedelta(hours=2)).isoformat()}, **more)      # noqa: E731
    return [(k, a["title"]) for _, k, a in N.choose("madurai", RAW["pages"]["madurai"], {}, NOW, RAW, items=items, read=read)]


def test_plain_local_news_comes_after_the_important_one(monkeypatch):
    monkeypatch.setattr(N, "recent_rows", lambda skip_page=None: [])
    local, crime = "மதுரையில் கால்வாய் கழிவுகளால் அவதி", "மதுரையில் நகை பறித்த இருவர் கைது"
    got = _run([local, crime, "நூல் வெளியீடு", "மதுரையில் முன்னாள் மாணவர் சந்திப்பு நிகழ்வு"])
    assert [t for _, t in got] == [crime, local] and got[1][0] == "local"
    monkeypatch.setitem(RAW, "news_local", False)
    assert [t for _, t in _run([local, crime])] == [crime]


def test_chennais_thirumangalam_is_not_madurai():
    d = P.District("madurai", RAW["pages"]["madurai"])
    art = lambda t: {"title": t, "text": "இந்த பாலம் கட்டப்படுகிறது.", "url": "https://www.dinamani.com/x"}      # noqa: E731
    assert not N.relevant(d, art("அம்பத்தூர் திருமங்கலம் இடையே புதிய மேம்பாலம்: சென்னை மாநகராட்சி"))
    assert N.relevant(d, art("திருமங்கலம் அருகே விபத்து"))
