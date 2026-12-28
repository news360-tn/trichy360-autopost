"""owner 24 Dec: news reels take turns between two header looks - boxes and the improved red band; a power cut keeps its own."""
import json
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
NEWS = {"cat": "கல்வி", "mini": "பள்ளியில் ஆண்டு விழா", "hook": ["பள்ளியில்", "ஆண்டு விழா"]}
CUT = {"cat": "மின் தடை", "mini": "நாளை மின்தடை", "hook": ["ராசிபுரம் பகுதியில் நாளை மின்தடை", "காலை 9 மணி முதல்"]}


def page(spec, looks):
    with mock.patch.object(reel4, "_build_html_page", return_value=PAGE), mock.patch.object(reel4, "_cfg_all", return_value={"reel_looks": looks}):
        return reel4.build_html(dict(spec), [], [{"say": "ஒன்று", "fact": "பள்ளி"}], [], 0, 0, 0, {})


def test_two_looks_take_turns_evenly():
    got = [ND.look_for(n, ["box", "band"]) for n in range(80)]
    assert got.count("box") == got.count("band") == 40
    assert not any(got[i] == got[i + 1] == got[i + 2] for i in range(78))
    for turn in (2, 4):      # not tied to the voice (every 2nd) or headline-sound (every 4th) turns
        for k in range(turn):
            assert got[k::turn].count("box") == got[k::turn].count("band")


def test_one_name_stops_the_other():
    assert {ND.look_for(n, ["band"]) for n in range(9)} == {"band"}
    for off in (["box"], [], None, ["gone"], "band"):
        assert {ND.look_for(n, off) for n in range(9)} == {"box"}, off


def test_a_page_has_exactly_one_header_look():
    for n in range(8):
        out = page(dict(NEWS, story=f"RN-{n}"), ["box", "band"])
        look = ND.look_for(n, ["box", "band"])
        assert [k for k, v in ND.LOOKS.items() if v in out] == [look]


def test_power_cut_never_gets_the_band():
    for n in range(8):
        out = page(dict(CUT, story=f"RN-{n}"), ["band"])
        assert ND.HEAD_BAND_CSS not in out and ND.HEAD_BOX_CSS in out


def test_config_names_known_looks():
    looks = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8")).get("reel_looks")
    assert looks and all(x in ND.LOOKS for x in looks)


def test_every_news_reel_has_the_header_without_the_band():
    """owner 28 Dec: the red band across the header is off on every page"""
    cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
    assert cfg["reel_looks"] == ["box"]
    for n in range(12):
        out = page(dict(NEWS, story=f"RN-{n}"), cfg["reel_looks"])
        assert ND.HEAD_BAND_CSS not in out and ND.HEAD_BOX_CSS in out
