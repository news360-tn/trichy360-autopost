"""30 Dec 2026 (health check): (1) 'முட்டை விலை ரூ.6-ஆக நீடிப்பு' was thrown away as "announced date 06 Aug has passed": 'ஆக' after a number is the word 'as', a month only
with its dot. (2) Namakkal, 08:38: the writer had read the repository 4 seconds before the collector saved 21 news, saw an empty queue and stopped; the news waited for hours"""
import datetime
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import freshness  # noqa: E402

D = datetime.date
DAY = D(2026, 12, 30)


@pytest.mark.parametrize("text", ["முட்டை விலை ரூ.6-ஆக நீடிப்பு", "முட்டை விலை ரூ.6 ஆக உயர்வு", "முட்டை விலை ரூ.5.10 ஆக. நிர்ணயம்", "பலி எண்ணிக்கை 12 ஆக உயர்வு", "மொத்தம் ஆக 15 பேர் தேர்வு", "பங்கேற்பு 112 ஆக அதிகரிப்பு"])
def test_a_number_with_aaga_is_no_date_in_august(text):
    assert freshness.dates_in(text, DAY) == []


@pytest.mark.parametrize("text,want", [("ஆக. 6 முகாம்", [D(2026, 8, 6)]), ("ஆக.15ல் விழா", [D(2026, 8, 15)]), ("6 ஆக. அன்று", [D(2026, 8, 6)]), ("ஆகஸ்ட் 6", [D(2026, 8, 6)]), ("6 ஆகஸ்ட்", [D(2026, 8, 6)]),
                                       ("டிச. 31 முகாம்", [D(2026, 12, 31)]), ("31 டிச முகாம்", [D(2026, 12, 31)])])
def test_real_dates_are_still_read(text, want):
    assert freshness.dates_in(text, DAY) == want


def test_todays_egg_price_is_posted():
    assert freshness.stale_reason("முட்டை விலை ரூ.6-ஆக நீடிப்பு", "Egg price stays at Rs 6", "", "2026-12-30T05:00:00+05:30", today=DAY) == ""


def test_the_writer_reads_the_newest_queue():
    yml = (ROOT / ".github" / "workflows" / "write_stories.yml").read_text(encoding="utf-8")
    step = yml[yml.index("Check switch and queue"):yml.index("GITHUB_OUTPUT")]
    pull, wait, look = step.index("git pull -q origin main"), step.index("collection still saving"), step.index("research_free/archive/queue.json")
    assert wait < pull < look and "\n          for i in 1 2 3; do git pull" in step      # after the wait, before the look, on every way
