"""owner 28 Dec: the papers' own news sitemaps are a news source (research_free/sitemaps.py)"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import sitemaps      # noqa: E402

ROW = "<url><loc>%s</loc><news:news><news:publication_date>%s</news:publication_date><news:title>%s</news:title><news:keywords>k</news:keywords></news:news></url>"
XML = "<urlset>" + ROW % ("https://a.com/news/tamilnadu/x", "2026-12-28T06:00:00Z", "<![CDATA[சோதனை ஊர் அருகே விபத்து &amp; மீட்பு]]>") \
    + ROW % ("https://a.com/cinema/y", "2026-12-28T07:00:00Z", "சோதனை ஊர் சினிமா") + ROW % ("https://a.com/news/z", "2026-12-28T08:00:00Z", "English only") \
    + ROW % ("https://a.com/news/w", "2026-12-28T09:00:00Z", "வேறு மாவட்டச் செய்தி") + "</urlset>"


def test_only_tamil_news_with_link_time_and_headline():
    got = sitemaps.parse(XML, "தாள்")
    assert [x["url"][-1] for x in got] == ["x", "w"]
    assert got[0]["title"] == "சோதனை ஊர் அருகே விபத்து & மீட்பு" and got[0]["published"].startswith("2026-12-28") and got[0]["via"] == "sitemap"


def test_only_this_districts_news_and_a_dead_paper_stops_nothing(monkeypatch):
    monkeypatch.setattr(sitemaps, "MAPS", (("ஒன்று", "u1"), ("இரண்டு", "u2")))
    monkeypatch.setattr(sitemaps, "_READ", {})

    def fetch(url):
        if url == "u2":
            raise RuntimeError("503")
        return XML
    log = []
    got = sitemaps.items(lambda t, u: "சோதனை ஊர்" in t, log, fetch)
    assert len(got) == 1 and got[0]["source"] == "ஒன்று" and any("இரண்டு not read" in x for x in log)


def test_it_is_read_beside_the_other_sources():
    f = ROOT / "research_free" / "pick.py"
    src = (f if f.exists() else ROOT / "research_free" / "allnews.py").read_text(encoding="utf-8")
    assert "sitemaps.items(lambda title, url:" in src and "from_google" in src
