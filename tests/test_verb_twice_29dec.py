"""owner 29 Dec (Namakkal RN-1576): 'அறிமுகம் செய்தார் செய்துள்ளார்' - the same verb twice is written once"""
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "research_free")]
import names      # noqa: E402


@pytest.mark.parametrize("was,now", [
    ("ஆட்சியர் அறிமுகம் செய்தார் செய்துள்ளார்.", "ஆட்சியர் அறிமுகம் செய்துள்ளார்."), ("போலீசார் கைது செய்தனர் செய்துள்ளனர்.", "போலீசார் கைது செய்துள்ளனர்."),
    ("நிதி வழங்கினார் வழங்கியுள்ளார்.", "நிதி வழங்கியுள்ளார்."),
    ("அமைச்சர் ஆய்வு செய்தார். பின்னர் அறிமுகம் செய்துள்ளார்.", "அமைச்சர் ஆய்வு செய்தார். பின்னர் அறிமுகம் செய்துள்ளார்."),
    ("புகார் கொடுத்தார் என போலீசார் வழக்கு பதிவு செய்துள்ளனர்.", "புகார் கொடுத்தார் என போலீசார் வழக்கு பதிவு செய்துள்ளனர்.")])
def test_a_verb_is_said_once(was, now):
    assert names.full_places(was) == now
