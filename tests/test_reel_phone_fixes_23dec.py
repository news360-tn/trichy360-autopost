"""owner 23 Dec (phone screenshots of the live reels): a number stays with its word in the subtitles, hl2 keeps its verb. No browser needed."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("reel", "research_free", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import newsdesign as ND
import reel4
import validate as V


def _chunks(text):
    words = [(w, i, i + 1) for i, w in enumerate(text.split())]
    got = [" ".join(w[0] for w in g) for g in ND.merge_short(reel4.phrases(words))]
    assert " ".join(got) == text
    return got


def test_number_stays_with_its_word():
    for text in ("சம்பவம் டிசம்பர் இரவு 9 மணிக்கு பழையபாளையம் பகுதியில் நடந்தது.",
                 "அந்த வீட்டில் இருந்த 5 பேர் உடனே வெளியே ஓடி வந்தனர்.",
                 "அவரிடம் இருந்து ரூ. 500 பணம் மற்றும் செல்போன் பறிமுதல்."):
        for chunk in _chunks(text):
            assert not chunk.startswith(("மணிக்கு", "பேர்", "500")), chunk
            assert not chunk.endswith((" 9", " 5", "ரூ.")), chunk


def test_headline_keeps_its_verb():
    assert V.finish_phrase("காதை அறுத்து நகை, பணம் கொள்ளை", 28) == "காதை அறுத்து பணம் கொள்ளை"
    assert "விழுந்து" in V.finish_phrase("சேந்தமங்கலத்தில் மாடியில் இருந்து விழுந்து ஒருவர் பலி", 40)
    assert V.BARE_LOOT.search("காதை அறுத்து நகை, பணம்")
    assert not V.BARE_LOOT.search("நகை, பணம் கொள்ளை")
