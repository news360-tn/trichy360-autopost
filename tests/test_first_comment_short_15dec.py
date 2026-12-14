"""owner 15 Dec: the first comment is back on Instagram and Facebook, SHORT - source + link, news date, one short line only for
sensitive news, and the DM line (owner 12 Dec had turned it off: it was too long)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import post  # noqa: E402
import facebook  # noqa: E402


def test_config_on():
    assert json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["first_comment"] is True


def test_facebook_follows_the_config(monkeypatch):
    monkeypatch.delenv("FB_FIRST_COMMENT_ON", raising=False)
    assert facebook.first_comment_on() is True


def test_comment_is_short_with_source_and_date():
    m = post.source_comment({"source": "https://www.dinamani.com/a/b", "headline_ta": "கோவையில் புத்தகத் திருவிழா தொடக்கம்",
                             "published": "2026-12-14T08:00:00+05:30"})
    lines = m.split("\n")
    assert lines[0] == "📰 News Source: தினமணி - https://www.dinamani.com/a/b" and lines[1].startswith("📅 News Date:")
    assert len(lines) == 3 and len(m) < 200 and post.is_source_comment(m)


def test_sensitive_news_gets_one_short_line():
    m = post.source_comment({"source": "https://www.dinamani.com/a/c", "headline_ta": "சிங்காநல்லூரில் 310 கிலோ குட்கா பறிமுதல்: ஒருவர் கைது",
                             "published": "2026-12-14T08:00:00+05:30"})
    assert post.NOT_GUILTY in m and len(m.split("\n")) == 4


def test_no_source_no_comment():
    assert post.source_comment({"headline_ta": "x", "source": ""}) == ""
