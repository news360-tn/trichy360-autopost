"""owner 29 Dec: the news score learned from the reels of all 7 district pages (research_free/sharedscore.py) decides reel or poster and the order
of the ready news. No test here uses the network."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import learned      # noqa: E402
import sharedscore as S      # noqa: E402

NOW = dt.datetime(2026, 12, 29, 6, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def _on(monkeypatch, tmp_path):
    monkeypatch.delenv("SHARED_SCORE_OFF", raising=False)
    monkeypatch.setattr(S, "OUT", tmp_path / "shared_score.json")
    monkeypatch.setattr(S, "OWN", tmp_path / "history.json")
    S._DATA.clear()
    yield
    S._DATA.clear()


def history(page, n=260):
    """every third reel is a parrot news with 4 times the views of the others"""
    out = {}
    for i in range(n):
        t = NOW - dt.timedelta(hours=60 + i * 2.5)
        hot = i % 3 == 0
        out[f"{page}{i}"] = {"page": page, "t": t.strftime("%Y-%m-%dT%H:%M:%S+0000"), "views": 4000 if hot else 1000,
                             "caption": ("🦜 கிளிகள் கூட்டம் வந்தது" if hot else "📌 கூட்டம் நடந்தது") + "\n\nமுழு விவரம்"}
    return out


def test_learns_the_words_all_pages_share():
    d = S.build({p: history(p) for p in S.REPOS.values()}, "salem", NOW, learned.topic)
    assert len(d["pages"]) == 7 and d["reels"] >= S.MIN_REELS
    assert S.predict(d, "கிளிகள் பறந்தன", learned.topic) > S.predict(d, "கூட்டம் நடந்தது", learned.topic) + .3


def test_too_little_data_makes_no_score():
    assert S.build({p: history(p) for p in ("salem", "erode", "karur")}, "salem", NOW, learned.topic) is None
    assert S.build({p: history(p, 70) for p in S.REPOS.values()}, "salem", NOW, learned.topic) is None


def test_only_reels_of_the_window_and_only_news():
    h = history("salem", 100)
    h["a"] = dict(h["salem2"], type="FEED")
    h["b"] = dict(h["salem2"], caption="🔆 இன்றைய ராசி பலன் | 28 டிசம்பர் 2026")
    h["c"] = dict(h["salem2"], t=(NOW - dt.timedelta(hours=20)).strftime("%Y-%m-%dT%H:%M:%S+0000"))
    h["d"] = dict(h["salem2"], t=(NOW - dt.timedelta(days=50)).strftime("%Y-%m-%dT%H:%M:%S+0000"))
    h["e"] = dict(h["salem2"], page="rasipuram")
    assert len(S.reels(h, "salem", NOW)) == 100
    assert not S.NOT_NEWS.search("ராசிபுரத்தில் 5 பவுன் தங்கம் திருட்டு")      # Rasipuram and stolen gold are news


def test_update_saves_and_waits_12_hours():
    S.OWN.write_text(json.dumps(history("salem")), encoding="utf-8")
    calls = []

    def get(repo):
        calls.append(repo)
        return history(S.REPOS[repo])
    assert S.update(now=NOW, get=get) and len(calls) == 6 and "salem360" not in calls
    assert not S.update(now=NOW + dt.timedelta(hours=11), get=get) and len(calls) == 6
    assert S.update(now=NOW + dt.timedelta(hours=13), get=get) and len(calls) == 12


def test_a_fault_keeps_the_last_file():
    S.OWN.write_text(json.dumps(history("salem")), encoding="utf-8")
    assert S.update(now=NOW, get=lambda repo: history(S.REPOS[repo]))
    before = S.OUT.read_text(encoding="utf-8")

    def broken(repo):
        raise OSError("no network")
    assert not S.update(now=NOW + dt.timedelta(hours=13), get=broken)
    assert S.OUT.read_text(encoding="utf-8") == before


def test_old_or_missing_file_gives_the_pages_own_engine(monkeypatch):
    monkeypatch.setattr(learned, "engine_score", lambda h, data=None: (0.42, "own"))
    assert learned.news_score("கிளிகள் பறந்தன") == (0.42, "own")
    d = {"mu": 0, "words": {"கிளிகள"[:6]: .5}, "topics": {}, "updated": dt.datetime.now(dt.timezone.utc).isoformat()}
    S.OUT.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    S._DATA.clear()
    assert learned.news_score("கிளிகள் பறந்தன") == (.5, "all 7 pages")
    S.OUT.write_text(json.dumps(dict(d, updated="2026-11-01T00:00+00:00"), ensure_ascii=False), encoding="utf-8")
    S._DATA.clear()
    assert learned.news_score("கிளிகள் பறந்தன") == (0.42, "own")


def test_used_for_reel_or_poster_and_for_the_order_only():
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    assert src.count("learned.news_score(") == 2
    assert src.count("learned.engine_score(") == 1      # high_signal keeps its measured 0.3 line
    pick = ROOT / "research_free" / "pick.py"
    if pick.exists():
        assert "news_score(" not in pick.read_text(encoding="utf-8")
    ins = (ROOT / "poster" / "insights.py").read_text(encoding="utf-8")
    assert ins.index("sharedscore.update()") > ins.index('"learned.json"), "w"')


def test_the_saved_file_is_committed_by_the_jobs():
    flows = "".join(f.read_text(encoding="utf-8") for f in (ROOT / ".github" / "workflows").glob("*.yml"))
    runs = [x for x in flows.split("jobs:") if "poster/insights.py" in x]
    assert runs and all(any("git add" in line and "poster/insights" in line for line in x.split("\n")) for x in runs)
    assert S.__file__ and (ROOT / "poster" / "insights").exists()
