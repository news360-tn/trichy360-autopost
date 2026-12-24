"""owner 24 Dec: every reel ends with the follow line alone - no spoken share request; the caption and the end card keep theirs."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("research_free", "reel", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import cutshare
import post

FOLLOW = "மேலும் செய்திகளுக்கு பக்கத்தை பின்தொடருங்கள்."
NEWS = ["மணப்பாறையில் நாளை மின்தடை.", "காலை 9 மணி முதல் மாலை 5 மணி வரை மின்சாரம் இருக்காது.", "மணப்பாறை நகர், புதுக்காலனி."]


def said(*extra):
    row = {"story_id": "RN-1", "reel_script": " ".join(NEWS + list(extra) + [FOLLOW]), "headline_ta": "மணப்பாறை மின்தடை",
           "caption": "", "source": "https://www.dinamalar.com/x", "created_at": "2026-12-24"}
    d = post.reel_spec(row, {"date": "24 டிசம்பர் 2026", "cat": "மின்தடை", "loc": "", "slides": []}, [])
    assert "பின்தொடரு" in d["outro"]["say"]
    return [x["say"] for x in d["sentences"]]


def test_no_share_request_is_spoken():
    plain = said()
    assert len(plain) == 3
    for share in (cutshare.CTA_VOICE, cutshare.SHARE_VOICE, "உங்கள் ஊரா? ஷேர் பண்ணுங்க."):
        assert said(share) == plain


def test_news_that_mentions_sharing_is_still_read():
    s = "இந்த வீடியோவை யாரும் ஷேர் செய்ய வேண்டாம் என போலீசார் தெரிவித்தனர்."
    assert s in said(s)


def test_the_closing_line_is_the_follow_line():
    src = (ROOT / "reel" / "reel3.py").read_text(encoding="utf-8")
    assert 'OUTRO_EN = "Follow ' in src and 'Three Sixty for more local news."' in src
