"""owner 29 Dec: "very crowded on single post, update 2 to 3, if simple news only one" and "do not miss any important details" """
import base64, io, os, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import newsposter as np      # noqa: E402
import posterdesign as pd      # noqa: E402

LINE = "மாவட்டத்தில் உள்ள அனைத்து அரசுப் பள்ளிகளிலும் ஜனவரி {n}-ம் தேதி முன்னாள் மாணவர் தினம் கொண்டாடப்பட உள்ளது"


def draw(points, tmp_path, monkeypatch=None):
    """(pages, the text that stands on them)"""
    sync = pytest.importorskip("playwright.sync_api")
    exe = os.environ.get("CHROME_PATH")
    try:
        with sync.sync_playwright() as p:
            p.chromium.launch(**({"executable_path": exe} if exe else {})).close()
    except Exception:
        pytest.skip("no browser here")
    page = sorted(pd.PAGES)[0]
    page = next((k for k in pd.PAGES if (ROOT / "kit" / f"logo_{k}.png").exists()), page)
    c = dict(page=page, n=3, head="அரசுப் பள்ளிகளில் முன்னாள் மாணவர் தினம்", place="", date="29 டிசம்பர் 2026", points=points, scene=sorted(np.SCENE)[0], layout=sorted(pd.LAYOUTS)[0], sub="", facts=[], paper="", cat="")
    jpgs = np.render(c, tmp_path)
    import html, re
    text = html.unescape(re.sub(r"<[^>]+>", "", (tmp_path / "poster.html").read_text(encoding="utf-8").split("</style>", 1)[1]))
    return len(jpgs), text


def test_a_simple_news_stands_on_one_page(tmp_path):
    pts = ["விவசாயிகள் நிழற்கூடம் மக்கள் பயன்பாட்டிற்கு வந்தது", "கடந்த மாதம் பணி தொடங்கியது", "பயணிகள் மகிழ்ச்சி அடைந்தனர்"]
    pages, text = draw(pts, tmp_path)
    assert pages == 1 and all(p in text for p in pts)


def test_a_full_news_is_never_crowded_on_one_page(tmp_path):
    pts = [LINE.format(n=n) for n in range(11, 17)]
    pages, text = draw(pts, tmp_path)
    assert 2 <= pages <= 3 and all(p in text for p in pts)


def test_too_much_text_goes_to_two_or_three_pages_and_none_is_lost(tmp_path):
    pts = [LINE.format(n=n) + ", இதற்கான ஏற்பாடுகளை மாவட்ட நிர்வாகம் செய்து வருகிறது" for n in range(11, 20)]
    pages, text = draw(pts, tmp_path)
    assert 2 <= pages <= 3 and all(p in text for p in pts)


def test_a_cut_line_is_never_accepted():
    assert "text cut off" in pd.FIT and "grid-auto-rows:max-content" in pd.CSS
    assert "overflow:hidden" not in pd.CSS.split(".rows.duo .row{", 1)[1].split("}", 1)[0]


def test_a_list_number_stays_with_its_line():
    assert np.sentences("கோரிக்கைகள்:\n1. நிவாரணம் வழங்க வேண்டும்.\n2. கடனை ரத்து செய்ய வேண்டும்.") == ["கோரிக்கைகள்:", "1. நிவாரணம் வழங்க வேண்டும்.", "2. கடனை ரத்து செய்ய வேண்டும்."]
    assert np.sentences("பணி ஜனவரி 2027. பின்னர் திறப்பு.") == ["பணி ஜனவரி 2027.", "பின்னர் திறப்பு."]


def test_the_picture_strip_keeps_the_head():
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (1080, 1920)).save(b, "JPEG")
    pic = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    for hero in (470, 330, 250):
        for top in (.05, .3, .6):
            y = np.strip_oy(pic, hero, [(top, top + .06, 9.0)], 38) / 100 * (1920 - hero)
            assert y <= top * 1920 and (top + .06) * 1920 <= y + hero - 20, (hero, top, y)
    assert np.strip_oy(pic, 470, [], 38) == 38      # no face: the part with the most detail, as before
    assert np.faces(pic) == [] and np.faces("") == []
