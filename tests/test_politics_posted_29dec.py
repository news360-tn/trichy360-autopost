"""owner 29 Dec: "political news also now post" - taken back on 2 Jan 2027: Instagram blocked six political posts in India (see test_politics_out_2jan.py)"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import topicmix      # noqa: E402

NEWS = ("திமுக பொதுக்குழு கூட்டம் நாளை நடக்கிறது", "அதிமுக வேட்பாளர் பிரசாரம் தொடங்கினார்", "தவெக நிர்வாகிகள் ஆலோசனைக் கூட்டம்")


def test_political_news_is_dropped_again():
    assert json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["topic_mix"]["drop"] == ["politics"]
    for t in NEWS:
        assert topicmix.dropped(t), t


def test_the_gossip_column_stays_out():
    assert topicmix.dropped("‘பரிவர்த்தனை’ பஞ்சாயத்து | உள்குத்து உளவாளி")
