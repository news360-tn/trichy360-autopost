"""owner 23 Dec: header in boxes (no red band), ticker just above Instagram's name line, fact / place cards and headline bars from
the header's left line (x 64), a power cut with the ticker and a cleaner notice. No browser, no kit needed."""
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for _d in ("reel", "research_free", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import newsdesign as ND
import reel4

PAGE = ('<html><head><style>x</style></head><body><div id="hdr"><div class="nm">நாமக்கல் 360</div></div>'
        '<div id="hook"><div class="h1">a</div><div class="h2">b</div></div><div id="mini">m</div></body></html>')
NEWS = {"story": "RN-7", "cat": "கல்வி", "mini": "பள்ளியில் ஆண்டு விழா", "hook": ["பள்ளியில்", "ஆண்டு விழா"]}
CUT = {"story": "RN-8", "cat": "மின் தடை", "mini": "நாளை மின்தடை", "hook": ["ராசிபுரம் பகுதியில் நாளை மின்தடை", "காலை 9 மணி முதல்"]}


def page(spec):
    with mock.patch.object(reel4, "_build_html_page", return_value=PAGE):
        return reel4.build_html(dict(spec), [], [{"say": "ஒன்று", "fact": "பள்ளி"}], [], 0, 0, 0, {})


def test_news_header_in_boxes_and_ticker_above_the_name_line():
    out = page(NEWS)
    assert ND.HEAD_BOX_CSS in out and "body::before{display:none}" in ND.HEAD_BOX_CSS
    assert ND.TICKER_LOW_CSS in out and "#nwtk{top:1624px}" in ND.TICKER_LOW_CSS and 1624 + ND.TICKER_H <= 1700
    assert "body:has(#adbox) #nwtk{top:%dpx}" % ND.TICKER_TOP in ND.TICKER_LOW_CSS      # a sponsor ad keeps its room
    assert 'நாமக்கல் <b>360</b>' in out
    assert ND.HEAD_FIT_JS in out


def test_cards_bars_and_place_card_start_on_the_header_line():
    for sel in (".card{left:64px", "#hook{left:64px}", "#lvbrk{left:64px}", "#mini{left:64px", "#lvmap{left:64px !important"):
        assert sel in ND.TICKER_LOW_CSS, sel
    assert "max-width:952px" in ND.TICKER_LOW_CSS      # never past the logo's right edge (x 1016)
    assert "MW=rd?950-L:952" in (ROOT / "reel" / "live360.py").read_text(encoding="utf-8")


def test_power_cut_has_the_ticker_and_a_clean_notice():
    out = page(dict(CUT, _cut_groups=[("பெத்தாசமுத்திரம்", ["அ1", "அ2", "அ3"])]))
    assert "tk.id='nwtk'" in out and '<div class="lb">மின்தடை</div>' in out
    assert "பெத்தாசமுத்திரம் துணை மின் நிலையம்: 3 பகுதிகள்" in out and reel4.END_CTA in out
    assert ND.HEAD_BOX_CSS in out and ND.CUT_CLEAN_CSS in out
    assert "#hook .h1{-webkit-text-stroke:14px #0A0A0A}" in ND.CUT_CLEAN_CSS and "#cutp{left:64px;right:64px" in ND.CUT_CLEAN_CSS


def test_long_header_shrinks_before_the_logo():
    js = ND.HEAD_FIT_JS
    assert "plogo" in js and "#hdr .tag" in js and "#hdr .nm" in js and "src.style.maxWidth" in js
