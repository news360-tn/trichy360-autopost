"""owner 24 Dec (RN-1477): an amount of 1,000 crore and more with a decimal part stopped every voice; the reel was never made."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _d in ("reel", "research_free"):
    sys.path.insert(0, str(ROOT / _d))
import names  # noqa: E402
import tamilnum  # noqa: E402
import tts  # noqa: E402


@pytest.mark.parametrize("text, said", [
    ("ரூ.4,155.41 கோடி", "நாலாயிரத்து நூற்று ஐம்பத்து ஐந்து கோடியே நாற்பத்து ஒரு லட்சம் ரூபாய்"),
    ("ரூ.155.41 கோடி", "நூற்று ஐம்பத்து ஐந்து கோடியே நாற்பத்து ஒரு லட்சம் ரூபாய்"),
    ("ரூ.4,155 கோடி", "நாலாயிரத்து நூற்று ஐம்பத்து ஐந்து கோடி ரூபாய்"),
])
def test_big_amounts_are_said(text, said):
    assert tts.clean(names.spoken(text)) == said


def test_no_amount_stops_the_voice():
    for c in (999, 1000, 1001, 4155, 10000, 41554, 100000, 250000):
        for d in ("", ".5", ".05", ".41", ".75", ".99"):
            assert "கோடி" in tts.clean(names.spoken(f"ரூ.{c:,}{d} கோடி"))
    for n in (0, 9, 10 ** 7, 10 ** 10, 41554100000, 10 ** 12 + 1):
        assert tamilnum.words(n)
