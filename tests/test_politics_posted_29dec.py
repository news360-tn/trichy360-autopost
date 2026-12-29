"""owner 29 Dec: "political news also now post, do not miss any news" - political news of the district is collected, written and posted again"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import topicmix      # noqa: E402

NEWS = ("திமுக பொதுக்குழு கூட்டம் நாளை நடக்கிறது", "அதிமுக வேட்பாளர் பிரசாரம் தொடங்கினார்", "தவெக நிர்வாகிகள் ஆலோசனைக் கூட்டம்")


def test_political_news_is_not_dropped():
    assert json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["topic_mix"]["drop"] == []
    for t in NEWS:
        assert topicmix.is_politics(t) and not topicmix.dropped(t), t


def test_the_gossip_column_stays_out():
    assert topicmix.dropped("‘பரிவர்த்தனை’ பஞ்சாயத்து | உள்குத்து உளவாளி")


def test_party_news_is_told_neutrally():
    assert "ELECTIONS AND POLITICS: party news is told neutrally" in (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
