"""owner 22 Dec: one reel design for every news (no rotation), a power cut adds its notice layout. No browser, no kit needed."""
import re
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for _d in ("reel", "research_free", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import newsdesign as ND
import reel4

SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
PAGE = '<html><head><style>x</style></head><body><div id="hook"></div><div id="mini">m</div></body></html>'
NEWS = {"story": "RN-7", "cat": "கல்வி", "mini": "பள்ளியில் ஆண்டு விழா", "hook": ["பள்ளியில்", "ஆண்டு விழா"]}
CUT = {"story": "RN-8", "cat": "மின் தடை", "mini": "நாளை மின்தடை", "hook": ["ராசிபுரம் பகுதியில் நாளை மின்தடை", "காலை 9 மணி முதல்"]}


def page(spec):
    with mock.patch.object(reel4, "_build_html_page", return_value=PAGE):
        return reel4.build_html(dict(spec), [], [{"say": "ஒன்று", "fact": "பள்ளி"}], [], 0, 0, 0, {})


def rgb(hex_):
    h = hex_.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def test_no_dark_background():
    for css in (ND.CSS, ND.CALM_CSS, ND.AI_CSS, ND.CUT_CSS):
        for value in re.findall(r"background(?:-color)?\s*:\s*([^;}]+)", css):
            for hex_ in re.findall(r"#[0-9A-Fa-f]{3,6}\b", value):
                assert not all(v < 60 for v in rgb(hex_)), value
            for m in re.findall(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", value):
                assert not all(int(v) < 60 for v in m), value


def test_font_stretch_and_stroke_under_the_fill():
    assert "font-stretch:88% !important" in ND.CSS
    assert "paint-order:stroke fill" in ND.CSS


def test_ticker_and_subtitle_geometry():
    assert "#nwtk{position:absolute;left:0;right:0;top:1538px;height:72px" in ND.CSS
    assert "#cap{position:absolute;left:64px;right:180px;top:1290px;height:230px" in ND.CSS
    assert ND.CAP_TOP + ND.CAP_H <= 1520 and ND.TICKER_TOP + ND.TICKER_H <= 1650 and ND.TICKER_TOP - (ND.CAP_TOP + ND.CAP_H) >= 12
    assert "செய்திகள்" in ND.TICKER_JS


def test_chip_words():
    assert ND.chip_label({"cat": "சாலை விபத்து", "hook": ["லாரி மோதி", ""]}) == "சாலை விபத்து"
    assert ND.chip_label({"cat": "பொது செய்தி", "hook": ["3 நாட்களாக குடிநீர் இல்லை", ""]}) == "குடிநீர் பிரச்சனை"
    assert ND.chip_label({"cat": "", "hook": ["மூதாட்டி கொலை", ""]}) == "குற்றச் செய்தி"
    assert ND.chip_label({"cat": "அரசியல்", "hook": ["கனமழை எச்சரிக்கை", ""]}) == "வானிலை எச்சரிக்கை"
    assert ND.chip_label({"cat": "செய்தி", "hook": ["முன்னாள் MLA காலமானார்", ""]}) == "இரங்கல்"
    for word in ND.TOPIC_LABELS.values():
        assert len(word.split()) <= 3


def test_every_topic_has_a_label():
    import learned
    for key in list(learned.TOPICS) + list(learned.FIRST) + ["other"]:
        assert ND.TOPIC_LABELS.get(key), key


def test_breaking_only_for_breaking_and_calm_is_quiet():
    hurt = page({"cat": "விபத்து", "mini": "லாரி மோதி 2 பேர் உயிரிழப்பு", "hook": ["லாரி மோதி", "2 பேர் உயிரிழப்பு"]})
    assert "BREAKING NEWS</div>" in hurt and "data-live=1" in hurt
    plain = page(NEWS)
    assert 'id="lvbrk"' in plain and "BREAKING NEWS</div>" not in plain and "கல்வி</div>" in plain
    died = {"cat": "செய்தி", "mini": "முன்னாள் MLA உடல்நலக்குறைவால் உயிரிழந்தார்", "hook": ["முன்னாள் MLA", "காலமானார்"]}
    assert ND.is_calm(died)
    out = page(died)
    assert "BREAKING NEWS</div>" not in out and "இரங்கல்</div>" in out
    assert not ND.is_calm({"hook": ["விபத்தில் காலமானார்"]})
    assert "#flash{display:none !important}" in ND.CALM_CSS


@mock.patch.object(reel4, "news_look", return_value="box")      # owner 24 Dec: the header look alone takes turns (tests/test_two_looks_24dec.py)
def test_one_design_for_every_news(_look):
    base = page(NEWS)
    for story, style in (("RN-1", "FULL"), ("RN-2", "D"), ("RN-3", "E")):
        assert page(dict(NEWS, style=style, story=story)).replace(story, "RN-7") == base
    for gone in ("STYLES", "rotation_style", "_loop_style", "design_order", "fit_pool", "pic_shape", "keep_design", "last_design", "REEL_STYLE", "reel_style"):
        assert not re.search(r"\b%s\b" % gone, SRC), gone
    assert not (ROOT / "research_free" / "design_plan.py").exists()


def test_power_cut_notice():
    out = page(dict(CUT, _cut_groups=[("", ["அ1", "அ2", "அ3"])]))
    assert "மின்தடை அறிவிப்பு" in out and 'id="lvbrk"' not in out and "tk.id='nwtk'" in out and "cutp" in out
    assert "#shade" not in ND.CSS + ND.CUT_CSS and "radial-gradient" not in ND.CUT_CSS
    assert "#cutp{" in ND.CUT_CSS and "background:#FFD233" in ND.CUT_CSS
    assert not re.search(r"\bPCUT_CSS\b|\bHOOK_FX_JS\b", SRC)


def test_power_cut_pages_hold_ten_areas():
    names = [f"ஊர்{i}" for i in range(49)]
    pages = reel4.cut_pages([("அ", names[:20]), ("ஆ", names[20:])])
    assert all(len(p["a"]) <= 10 for p in pages)
    assert [a for p in pages for a in p["a"]] == names


def test_hook_event_goes_first():
    assert ND.lead_with_event(["பரமத்தி வேலூர் அருகே", "லாரி மோதி 2 பேர் உயிரிழப்பு"])[0] == "லாரி மோதி 2 பேர் உயிரிழப்பு"
    assert ND.lead_with_event(["ராசிபுரம் நகராட்சியில்", "3 நாட்களாக குடிநீர் இல்லை"])[0] == "3 நாட்களாக குடிநீர் இல்லை"
    for keep in (["ராசிபுரம் அருகே விபத்து", "2 பேர் காயம்"], ["சாலை விபத்து", "ஒருவர் பலி"], ["கோவிலில்", "பக்தர்கள் தரிசனம்"]):
        assert ND.lead_with_event(keep) == keep
    assert "if not is_cut_news(spec):\n            spec[\"hook\"] = [newsdesign.glue(h) for h in newsdesign.lead_with_event" in SRC


def test_no_orphan_words():
    for sel in ("#hook .h1{", "#hook .h2{", ".card .vl{", "#sum .row .v{", "#end .e4{"):
        rule = ND.CSS[ND.CSS.index(sel):]
        assert "text-wrap:balance" in rule[:rule.index("}")], sel
    assert ND.glue("இரவு 9 மணி") == "இரவு 9\u00a0மணி"
    assert ND.glue("Send பண்ணுங்க") == "Send\u00a0பண்ணுங்க"


def test_no_tiny_subtitle():
    w = lambda t: [[x, 0, 0] for x in t.split()]
    got = ND.merge_short([w("ராசிபுரம் நகராட்சிக்கு உட்பட்ட பல"), w("வார்டுகளில் இல்லை.")])
    assert len(got) == 1 or all(len(g) >= 3 for g in got)
    assert [x[0] for g in got for x in g] == "ராசிபுரம் நகராட்சிக்கு உட்பட்ட பல வார்டுகளில் இல்லை.".split()
    assert "newsdesign.merge_short(phrases(" in SRC


def test_video_is_bt709():
    args = " ".join(ND.ENCODE_ARGS)
    for part in ("out_color_matrix=bt709", "-colorspace bt709", "-color_primaries bt709", "-color_trc bt709"):
        assert part in args
    assert "*newsdesign.ENCODE_ARGS" in SRC


def test_font_is_installed_by_the_job():
    assert "@fontsource-variable/anek-tamil" in (ROOT / "kit" / "package.json").read_text()


def test_cut_time_range_never_breaks():
    import newsdesign
    assert newsdesign.cut_line("காலை 9 – மாலை 5 • 49 பகுதிகள்") == "காலை\u00a09\u00a0–\u00a0மாலை\u00a05\n49 பகுதிகள்"
    assert newsdesign.cut_line("காலை 10 – மாலை 3 மணி வரை") == "காலை\u00a010\u00a0–\nமாலை\u00a03\u00a0மணி\u00a0வரை"
    assert "#sum{display:none" in newsdesign.CUT_CSS


def test_pictures_still_take_turns_on_a_page_with_the_chip():
    """owner 22 Dec: every news page carries the chip, so the chip must not switch off reel/live360.py"""
    import live360
    shots = ",".join('{"a":%d,"b":%d,"img":0}' % (i, i + 1) for i in range(4))
    html_ = ('<style></style><body><div id="pin"></div><div id="hook"></div><div id="lvbrk"></div><div id="mini"></div><div id="cap"></div>'
             '<script>const D={"shots":[%s],"n":2,"hook_end":1,"end_t":4};window.renderAt=1</script></body>' % shots)
    with mock.patch.object(live360, "config", return_value={}):
        data = live360.page_data(live360.add(html_, {}))[0]
    assert [s["img"] for s in data["shots"]] == [0, 0, 1, 1]


def test_illness_without_a_death_is_not_condolence():
    sick = {"hook": ["முன்னாள் அமைச்சர் உடல்நலக்குறைவால்", "மருத்துவமனையில் அனுமதி"]}
    assert not ND.is_calm(sick) and ND.chip_label(sick) != "இரங்கல்"
    assert ND.is_calm({"hook": ["உடல்நலக்குறைவால்", "முன்னாள் அமைச்சர் உயிரிழப்பு"]})
