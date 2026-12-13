"""owner 13 Dec: a source link ending in '#district-section' showed '#district' as a hashtag - the fragment never goes into a caption"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))

import facebook  # noqa: E402
import sourcelink  # noqa: E402

URL = "https://tamil.samayam.com/tamil-nadu/news/power-outage/articleshow/136694710.cms#district-section"


def test_caption_link_has_no_fragment():
    assert sourcelink.shown(URL) == "https://tamil.samayam.com/tamil-nadu/news/power-outage/articleshow/136694710.cms"
    assert "#" not in sourcelink.shown(URL)


def test_facebook_link_has_no_fragment():
    out = facebook.with_link("⚡ x\n\n#A #B", URL)
    assert "#district" not in out and "136694710.cms\n" in out
