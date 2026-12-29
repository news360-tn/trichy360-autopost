"""29 Dec 2026 (Tirupur, 20:52): 'ஜன. 8ல் தனியார் துறை வேலைவாய்ப்பு முகாம்' and 'ஜன. 2ம் தேதி மின் நிறுத்தம்' were written and then refused as
"announced date 08 Jan has passed": a date without a year was always read in the running year. Now it is read near the day it is read on."""
import datetime
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for p in ("poster", "research_free"):
    if str(ROOT / p) not in sys.path:
        sys.path.insert(0, str(ROOT / p))
import cutdate  # noqa: E402
import freshness  # noqa: E402

D = datetime.date
DEC29, JAN2 = D(2026, 12, 29), D(2027, 1, 2)


@pytest.mark.parametrize("ref, month, day, want", [
    (DEC29, 1, 8, D(2027, 1, 8)), (DEC29, 3, 15, D(2027, 3, 15)), (DEC29, 12, 28, D(2026, 12, 28)), (DEC29, 11, 2, D(2026, 11, 2)),
    (JAN2, 12, 30, D(2026, 12, 30)), (JAN2, 1, 1, D(2027, 1, 1)), (JAN2, 4, 14, D(2027, 4, 14)),
    (D(2026, 7, 1), 6, 28, D(2026, 6, 28)), (D(2026, 7, 1), 12, 25, D(2026, 12, 25)), (D(2027, 12, 30), 2, 29, D(2028, 2, 29)),
])
def test_a_date_without_a_year_is_read_near_the_day(ref, month, day, want):
    assert freshness.near_year(ref, month, day) == want


def test_dates_in_still_takes_a_year_and_skips_a_day_that_does_not_exist():
    assert freshness.dates_in("ஜன. 8", 2026) == [D(2026, 1, 8)]
    assert freshness.dates_in("ஜன. 8", DEC29) == [D(2027, 1, 8)]
    assert freshness.dates_in("30 Feb", DEC29) == []


@pytest.mark.parametrize("head", ["ஜன. 8ல் தனியார் துறை வேலைவாய்ப்பு முகாம்", "ஜன.23-இல் வேலைவாய்ப்பு முகாம்", "ஜனவரி 2 மின்தடை", "Job fair on January 8"])
def test_a_january_announcement_read_in_december_is_not_over(head):
    assert freshness.stale_reason(head, "", "", "2026-12-29T19:36:03+05:30", DEC29) == ""


@pytest.mark.parametrize("head, pub, today", [
    ("ஜனவரி 2 மின்தடை", "2027-01-01T08:00:00+05:30", D(2027, 1, 3)),
    ("டிச. 30ல் வேலைவாய்ப்பு முகாம்", "2026-12-29T08:00:00+05:30", JAN2),
    ("டிச. 28ல் வேலைவாய்ப்பு முகாம்", "2026-12-27T08:00:00+05:30", DEC29),
])
def test_a_day_that_is_over_is_still_refused(head, pub, today):
    assert "has passed" in freshness.stale_reason(head, "", "", pub, today)


def test_power_cut_dates_over_the_new_year():
    assert cutdate.explicit_dates("ஜனவரி 2 மின்தடை", DEC29) == [D(2027, 1, 2)]
    assert cutdate.explicit_dates("டிசம்பர் 31 மின்தடை", D(2027, 1, 1)) == [D(2026, 12, 31)]
    if hasattr(freshness, "cut_day"):
        assert freshness.cut_day("ஜனவரி 2 மின்தடை", "2026-12-31T19:00:00+05:30") == (D(2027, 1, 2), True)


def test_the_title_day_of_a_new_year_notice():
    import daydate
    if not hasattr(freshness, "_num_dates"):
        pytest.skip("this page reads the notice day elsewhere")
    art = {"title": "ஜனவரி 1 அன்று பூங்கா மூடல்", "published": "2026-12-31T19:00:00+05:30"}
    assert daydate.announced_day(art) == D(2027, 1, 1)


def test_the_writer_may_name_the_year_of_a_date_that_is_near():
    import validate
    now = datetime.datetime.now(freshness.IST)
    ok = validate._calendar_digits()
    assert str((now + datetime.timedelta(days=60)).year) in ok and str(now.year) in ok and str(now.month) in ok


@pytest.mark.parametrize("pub", ["2026-01-01T19:00:00+05:30", "01 Jan 2026, 19:00 IST"])
def test_an_old_january_story_is_not_taken_for_next_january(pub):
    """a search in December also finds last January's notices: their day is read near the day they were published"""
    assert "has passed" in freshness.stale_reason("ஜனவரி 2 மின்தடை", "", "", pub, DEC29)
    assert "has passed" in freshness.stale_reason("ஜன. 8ல் வேலைவாய்ப்பு முகாம்", "", "", pub, DEC29)
    if hasattr(freshness, "power_cut_ahead"):
        assert not freshness.power_cut_ahead("ஜனவரி 2 மின்தடை", pub, DEC29)
        assert freshness.power_cut_ahead("ஜனவரி 2 மின்தடை", "2026-12-29T19:36:03+05:30", DEC29)
