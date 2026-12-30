"""owner 30 Dec: a poster looks like a news poster and its colours and design follow the CONTENT of its news - no fixed colour, no fixed design (29 Dec: "all news
poster not for same design - based on that news and news content size"). The reels keep their design; which news is a poster and which a reel: test_poster_or_reel_30dec.py"""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import newsposter as np      # noqa: E402
import posterdesign as pd      # noqa: E402

MINE = next(k for k in pd.PAGES if (ROOT / "kit" / f"logo_{k}.png").exists())      # a page whose logo is in this repository
SHORT, MIDDLE, LONG = ["நான்கு சொற்கள் உள்ள வரி"] * 3, ["ஒரு செய்தியின் முக்கிய தகவல் இந்த வரியில் முழுமையாக உள்ளது"] * 6, ["ஒரு செய்தியின் முக்கிய தகவல் இந்த வரியில் முழுமையாக உள்ளது, மேலும் ஒரு விவரம் உள்ளது"] * 11
FRAMES, HEADS, ROWS = {"lead", "band", "front", "full", "head", "split", "type"}, {"brush", "stroke", "paint", "box"}, {"rule", "card", "num", "grid", "fill", "glass", "dot"}


def test_every_design_names_parts_that_exist():
    for kind, ways in {**pd.LAYOUTS, **{"no photo " + k: v for k, v in pd.NO_PHOTO.items()}, "no photo": pd._TYPE}.items():
        assert len(ways) >= (3 if "no photo" in kind else 6) and len(set(ways)) == len(ways), kind
        for w in ways:
            if w != "strip":
                f, h, r = w.split()
                assert f in FRAMES and h in HEADS and r in ROWS and (r != "glass" or f == "full") and (f == "type") == ("no photo" in kind), w
    assert set(pd.SUBJECT.values()) | {t for t, _ in pd.MOOD} | set(pd.FIRST_TONE) <= set(pd.THEMES) and set(pd.FIRST_TONE.values()) <= set(pd.TONES)


@pytest.mark.parametrize("head,theme", [
    ("22 மாவட்டங்களில் கனமழைக்கு வாய்ப்பு", "rain"), ("விவசாயிகளுக்கு புதிய பயிர் காப்பீடு", "farm"), ("நாமக்கல்லில் முட்டை விலை உயர்வு", "market"), ("அரசு மருத்துவமனையில் புதிய பிரிவு", "health"),
    ("ஸ்ரீரங்கம் கோயிலில் தேரோட்டம்", "temple"), ("ரயில்வேயில் 35,600 பணியிடங்கள்", "jobs"), ("38 மாவட்டங்களில் வறட்சி: நிதி ஒதுக்கீடு", "heat"), ("குடிநீர் கேட்டு பெண்கள் சாலை மறியல்", "alert"),
    ("ஐகோர்ட் தீர்ப்பு: ஏரி நிலம் மீட்க உத்தரவு", "court"), ("பாலம் பணி: நாளை முதல் சாலை மூடல்", "warn"), ("ஆனைமலையில் யானை கூட்டம்", "nature"), ("மின் கட்டணம் செலுத்த புதிய செயலி", "power"),
    ("பள்ளி மாணவர்களுக்கு இலவச சைக்கிள்", "school"), ("மாநில கபடி போட்டி தொடக்கம்", "sports"), ("கபிலர்மலை தைப்பூசத் திருவிழா: ராட்டினம் அமைக்க ஏலம்", "temple")])
def test_the_content_gives_the_colours(head, theme):
    assert pd.themes_of(head, np.scene_of(head))[0] == theme
    assert all(c.split("-")[0] in pd.themes_of(head, np.scene_of(head)) and c.split("-")[1] in pd.TONES for c in pd.colours(head, np.scene_of(head), 3))


def test_party_news_has_neutral_colours():
    """a poster in the colour of one party looks like that party's poster"""
    for h in ("திமுக பொதுக்கூட்டம்", "அதிமுக ஆலோசனை", "பாஜக மாவட்ட தலைவர் நியமனம்", "தவெக நிர்வாகிகள் சந்திப்பு", "காங்கிரஸ் கட்சி கூட்டம்"):
        assert pd.themes_of(h, np.scene_of(h))[0] == "politics", h
    r, g, b = pd._rgb(pd.THEMES["politics"][0])
    assert max(r, g, b) - min(r, g, b) < 60


def test_the_letters_are_readable_in_every_colour():
    """large bold letters need a contrast of 3, the text of the points 4.5"""
    for t in pd.THEMES:
        for tone in pd.TONES:
            v = pd.vars_of(f"{t}-{tone}")
            for a, b, least in (("tx", "pg", 4.5), ("ct", "cd", 4.5), ("pl", "pg", 3), ("ph", "pg", 3), ("ht", "hb", 3), ("hh", "hb", 3), ("kt", "kb", 3), ("st", "sb", 3), ("ft", "fb", 3), ("fk", "fa", 3), ("hl", "cd", 3)):
                assert pd.contrast(v[a], v[b]) >= least, (t, tone, a, b, round(pd.contrast(v[a], v[b]), 1))


def test_the_amount_of_text_decides_which_layouts_come_first():
    assert [pd.size_of(x) for x in (SHORT, MIDDLE, LONG)] == ["short", "middle", "long"]
    for kind in pd.LAYOUTS:
        for n in range(12):
            assert pd.designs(kind, "farm", n, SHORT, tall=True, simple=True)[0][0] in pd.BIG_PICTURE
            assert pd.designs(kind, "farm", n, LONG, tall=True)[0][0] in pd.MUCH_TEXT
            assert all(d[0] != "full" for d in pd.designs(kind, "farm", n, SHORT, tall=False, simple=True))      # a full page needs an upright photo
            assert all(d[0] != "strip" for d in pd.designs(kind, "farm", n, LONG, tall=True))
            assert all(d[0] != "split" for d in pd.designs(kind, "farm", n, SHORT, tall=True, number=False))      # no big number without a number that says something
            assert all(d[0] == "type" for d in pd.designs(kind, "farm", n, SHORT, tall=False, simple=True, photo=False))      # no picture: letters only, never an empty box
    assert pd.designs("number", "farm", 5, MIDDLE, tall=True, number=True)[0][0] == "split"


@pytest.mark.parametrize("kind", list(pd.LAYOUTS))
@pytest.mark.parametrize("points", [SHORT, MIDDLE, LONG])
def test_twenty_posters_of_one_kind_never_repeat_a_look(kind, points):
    seen = []
    for n in range(20):
        d = pd.designs(kind, "govt", 41 * n, points, tall=True, simple=points is SHORT, recent=seen[:4])[0]
        look = " ".join(x for x in d if x)
        if seen:
            assert look.rsplit(" ", 1)[0] not in [x.rsplit(" ", 1)[0] for x in seen[:2]] and look.split()[-1] != seen[0].split()[-1] and look.split()[0] != seen[0].split()[0]
        seen.insert(0, look)
    assert len({x.rsplit(" ", 1)[0] for x in seen}) >= 4


def test_the_section_word_is_that_of_the_news():
    for h, k in (("ஐகோர்ட் தீர்ப்பு: ஏரி நிலம் மீட்க உத்தரவு", "நீதிமன்றம்"), ("ஆனைமலையில் யானை கூட்டம்", "வனம்"), ("விளைச்சல் குறைவால் தேங்காய் விலை உயர்வு", "சந்தை நிலவரம்"),
                 ("மாநில கபடி போட்டி தொடக்கம்", "விளையாட்டு"), ("அனுமன் ஜெயந்தி", "உள்ளூர் செய்தி")):
        assert pd.kicker_of(h) == k, h
    assert pd.kicker_of("மின்வாரியத்தை திட்டிய பெண்") != "அரசு திட்டம்"      # 'scolded' is no 'scheme'
    assert pd.kicker_of("அனுமன் ஜெயந்தி", "news360tn") == "தமிழ்நாடு" and pd.kicker_of("கபிலர்மலை திருவிழா: ராட்டினம் அமைக்க ரூ.14 லட்சத்திற்கு ஏலம்") != "சந்தை நிலவரம்"


def test_the_second_colour_stands_on_the_line_that_says_most():
    assert pd.key_line(["கோவை உக்கடத்தில் ரூ.21.55 கோடியில்", "பேருந்து முனையம்:", "விரைவில் திறப்பு"]) == 0      # the number
    assert pd.key_line(["பள்ளிப்பாளையத்தில் மேம்பால", "தூண்களில் ஒட்டப்பட்ட", "போஸ்டர்கள் அகற்றம்"]) == 2      # what happened
    assert pd.key_line(["2027 ஆண்டுக்கான", "சாலை பணிக்கு எதிர்ப்பு", "பொதுமக்கள் திரண்டனர்"]) == 1      # a year is not the news
    assert pd.key_line(["ஒரு வரி", "இன்னொரு வரி"]) == 1


def test_a_big_number_says_something():
    for v, l in (("3", "பேர்"), ("2027", "ஆண்டு"), ("142-ஆம்", "ஆண்டு"), ("ஜனவரி 5", "நாள்"), ("17", "")):
        assert not np._says_something(v, l), (v, l)
    for v, l in (("ரூ.21.55 கோடி", ""), ("58", "பேருந்து நிறுத்தங்கள்"), ("35,600", "பணியிடங்கள்"), ("40%", "")):
        assert np._says_something(v, l), (v, l)


def test_a_label_stands_beside_its_own_number():
    s = "ஆழியாறு அணையில் 7.25 அடியும், சோலையாறு அணையில் 12.3 அடியும் நீர் உள்ளது"
    assert np._beside("7.25", "ஆழியாறு", s) and np._beside("12.3", "சோலையாறு", s) and not np._beside("12.3", "ஆழியாறு", s)
    cap = "மூன்று அணைகளின் நீர்மட்டம்\n\n📰 முழு விவரம்:\n" + s + ". இந்த தகவலை விவசாயிகளுக்கு அனுப்புங்கள். பாசனத்துக்கு நீர் திறக்கப்படும்.\n\n📍 கோவை | 30-12-2026"
    ask = lambda f: lambda *_: {"points": [], "figures": f}      # noqa: E731
    good, wrong = [{"value": "7.25 அடி", "label": "ஆழியாறு"}, {"value": "12.3 அடி", "label": "சோலையாறு"}], [{"value": "12.3 அடி", "label": "ஆழியாறு"}, {"value": "7.25 அடி", "label": "சோலையாறு"}]
    c = np.content("மூன்று அணைகளின் நீர்மட்டம்", cap, ask=ask(good))
    assert c["figures"] == [("7.25 அடி", "ஆழியாறு"), ("12.3 அடி", "சோலையாறு")] and c["layout"] == "number"
    assert not np.content("மூன்று அணைகளின் நீர்மட்டம்", cap, ask=ask(wrong))["figures"]
    assert not any("அனுப்புங்கள்" in p for p in c["points"]) and len(c["points"]) == 2      # "send this to others" is no fact of the news


def test_the_design_is_kept_with_the_post_and_read_by_the_next_poster(monkeypatch, tmp_path):
    import post
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    monkeypatch.setattr(post, "tries_clear", lambda *a: None)
    post.LAST_DESIGN.update(story="RN-1", design="full brush glass rain-deep")
    post.record_posted("RN-1", {"headline_ta": "செய்தி"}, "https://x", "poster")
    post.record_posted("RN-2", {"headline_ta": "செய்தி"}, "https://x", "reel")
    recs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(tmp_path.glob("*.json"))]
    assert sorted(r.get("design", "-") for r in recs) == ["-", "full brush glass rain-deep"] and post.recent_designs() == ["full brush glass rain-deep"]


def test_the_strip_of_page_two_shows_the_subject_and_without_a_photo_there_is_none():
    c = {"n": 1, "layout": "photo", "design": ("full", "brush", "glass", "water-ink"), "head": "ஒரு செய்தி தலைப்பு இங்கே உள்ளது", "page": MINE, "pic": "x", "oy": 100, "oy_band": 21, "band": (1,), "scene": "water"}
    assert 'style="--oy:21%"><img class="pic"' in pd.page_html(dict(c), SHORT, 1, 2, 690, 40, np.TOOLS)
    c.pop("pic")
    assert 'class="pic"' not in pd.page_html(dict(c), SHORT, 1, 2, 690, 40, np.TOOLS)


@pytest.mark.skipif(not os.environ.get("CHROME_PATH"), reason="needs a browser")
@pytest.mark.parametrize("way", ["full brush glass farm-deep", "band paint rule market-ink", "split paint rule farm-paper", "head stroke card farm-deep", "lead brush fill market-paper", "front stroke dot farm-paper", "lead box num farm-ink", "type brush fill farm-paper"])
def test_new_designs_are_drawn_whole_with_fact_cards_and_the_second_line(way, tmp_path, monkeypatch):
    from PIL import Image
    Image.effect_noise((720, 1280), 60).convert("RGB").save(tmp_path / "p.jpg")
    monkeypatch.setattr(pd, "designs", lambda *a, **k: [tuple(way.split())])
    pic, oy = np.photo(tmp_path / "p.jpg")
    c = {"id": "1", "head": "விவசாயிகளுக்கு நெல் கொள்முதல் விலை உயர்வு அறிவிப்பு", "points": ["புதிய விலை ஜனவரி 1 முதல் அமலுக்கு வருகிறது", "சன்ன ரக நெல்லுக்கு ரூ.2,545 வழங்கப்படும்", "ஆதார் அட்டை கொண்டு வர வேண்டும்"], "sub": "சன்ன ரகத்துக்கு ரூ.2,545",
         "place": "தஞ்சாவூர்", "date": "29 டிசம்பர் 2026", "n": 4, "page": MINE, "paper": "தினமலர்", "scene": "farm", "facts": [("calendar", "நாள்", "ஜனவரி 1")], "badge": ("ரூ.2,545", "சன்ன ரகம்"), "figures": [], "layout": "number", "ai": True}
    if not way.startswith("type"):
        c.update(pic=pic, oy=oy)
    out = np.render(c, tmp_path / "o")
    assert 1 <= len(out) <= 2 and c["design"] == way
