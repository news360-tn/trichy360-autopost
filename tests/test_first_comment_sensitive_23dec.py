"""owner 23 Dec: the first comment only for sensitive news (death / accident with people, crime, court, sexual offence, missing person,
politics) - never for a power cut, a temple festival, an exam or a government update. Every line starts with its mark; the DM line asks
for an update / edit / removal request."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "poster"))
import post  # noqa: E402

LINK = "https://www.dinamalar.com/news/tamil-nadu-district-news/x/4001"


def row(head, cat=""):
    return {"source": LINK, "headline_ta": head, "category": cat, "published": "2026-12-23T08:00:00+05:30"}


@pytest.fixture(autouse=True)
def _sensitive_only(monkeypatch):
    monkeypatch.delenv("FIRST_COMMENT_ALL_ON", raising=False)


@pytest.mark.parametrize("head", [
    "சேந்தமங்கலத்தில் மாடியில் இருந்து விழுந்து ஒருவர் பலி",
    "பாண்டமங்கலம் அருகே குட்கா விற்பனையாளர் கைது",
])
def test_sensitive_news_gets_the_comment(head):
    m = post.source_comment(row(head))
    lines = m.split("\n")
    assert lines[0].startswith("📰 News Source: ") and lines[1].startswith("📅 News Date: ")
    assert lines[2].startswith("ℹ️ ")
    assert lines[-1] == "✉️ செய்தியில் திருத்தம், மாற்றம் அல்லது நீக்கம் தேவைப்பட்டால் DM செய்யுங்கள்."
    assert post.is_source_comment(m)


@pytest.mark.parametrize("head,cat", [
    ("ராசிபுரம் பகுதியில் நாளை மின்தடை", "மின் தடை"),
    ("மோகனூர் கோவில் திருவிழா கொடியேற்றத்துடன் தொடக்கம்", ""),
    ("குரூப் 4 தேர்வு: நாமக்கல்லில் 12 மையங்களில் நடக்கிறது", ""),
    ("ரேஷன் கடைகளில் பொங்கல் பரிசுத் தொகுப்பு வழங்கும் தேதி அறிவிப்பு", ""),
])
def test_normal_news_has_no_comment(head, cat):
    assert post.source_comment(row(head, cat)) == ""


def test_old_comment_still_known_to_the_comment_bot():
    assert post.is_source_comment("📰 News Source: தினமலர் - x\nதிருத்தம் / ஆட்சேபனை இருந்தால் DM மூலம் தெரிவிக்கலாம்.")
