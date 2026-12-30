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
    c = dict(page=page, n=3, head="அரசுப் பள்ளிகளில் முன்னாள் மாணவர் தினம்", place="", date="29 டிசம்பர் 2026", points=points, scene="school", layout=sorted(pd.LAYOUTS)[0], sub="", facts=[], paper="", cat="")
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
    assert not [x for x in pd.CSS.split("}") if "overflow:hidden" in x and any(w in x.split("{")[0] for w in (".row", ".tx", ".hd", ".fc", ".fg"))]      # only pictures and the page itself cut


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


def test_the_strip_and_the_first_point_never_repeat_the_headline():
    head = "பிரதமரின் வீட்டு வசதி திட்டத்தில் வீடு கட்ட நிதி உதவி பெறலாம்"
    said = ["வீட்டு வசதி திட்டத்தில் வீடு கட்ட நிதி உதவி பெறலாம்", "கிராமங்களில் ரூ.1.20 லட்சம் வழங்கப்படுகிறது", "கழிப்பறை கட்ட ரூ.12,000 கூடுதலாக கிடைக்கும்", "விண்ணப்பிக்க ஆதார் அட்டை அவசியம் தேவை",
            "பஞ்சாயத்து அலுவலகத்தில் மனு கொடுக்க வேண்டும்"]
    cap = head + "\n\n📰 முழு விவரம்:\n" + ". ".join(said) + ".\n\n📍 தமிழ்நாடு | 29-12-2026"
    ai = lambda strip: lambda s, u: {"points": [{"from": i, "text": t} for i, t in enumerate(said, 1)], "sub": strip}      # noqa: E731
    c = np.content(head, cap, "தமிழ்நாடு", ask=ai("வீடு கட்ட நிதி உதவி பெறலாம்"))
    assert c["sub"] == "" and c["points"] == said[1:]
    c = np.content(head, cap, "தமிழ்நாடு", ask=ai("விண்ணப்பிக்க ஆதார் அட்டை அவசியம்"))
    assert c["sub"] == "விண்ணப்பிக்க ஆதார் அட்டை அவசியம்"      # a new fact stays


def test_the_initial_of_a_name_stays_with_the_name():
    assert np.sentences("இந்த மென்பொருளை மாவட்ட ஆட்சியர் லி. மதுபாலன் அறிமுகம் செய்தார். மக்கள் பயன்படுத்தலாம்.") == [
        "இந்த மென்பொருளை மாவட்ட ஆட்சியர் லி. மதுபாலன் அறிமுகம் செய்தார்.", "மக்கள் பயன்படுத்தலாம்."]
    assert len(np.sentences("முகாம் நாளை நடக்கிறது. அனைவரும் வரலாம்.")) == 2


def test_a_key_line_that_is_already_said_is_not_said_again():
    body = ["வையம்பட்டி போலீசில் இரு தரப்பும் டிசம்பர் 27 அன்று புகார் அளித்தன", "சாலை அமைக்க ரூ.40 லட்சம் ஒதுக்கப்பட்டது", "போஸ்டர் கிழிக்கப்பட்டதால் மோதல் ஏற்பட்டது", "போலீசார் விசாரணை நடத்தி வருகின்றனர்"]
    keys = ["நாள்: டிசம்பர் 27 (புகார் அளிக்கப்பட்ட நாள்)", "நிதி: ரூ.40 லட்சம்", "உதவி எண்: 1077"]
    cap = "வையம்பட்டியில் இரு தரப்பு புகார்\n📅 " + keys[0] + "\n\n📰 முழு விவரம்:\n" + ". ".join(body) + ".\n" + "\n".join(keys) + "\n\n📍 வையம்பட்டி | 29-12-2026"
    c = np.content("வையம்பட்டியில் இரு தரப்பு புகார்", cap, "வையம்பட்டி")
    said = " | ".join(c["points"])
    assert [v for _, _, v in c["facts"]] == ["டிசம்பர் 27 (புகார் அளிக்கப்பட்ட நாள்)"] and "அளிக்கப்பட்ட நாள்" not in said      # it stands on page 1 as a card
    assert "நிதி: ரூ.40 லட்சம்" not in said and "1077" in said and all(b.split()[0] in said for b in body)      # a new fact (the number) is never lost
