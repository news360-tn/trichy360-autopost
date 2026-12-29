"""owner 29 Dec: "all news poster not for same design - based on that news and news content size": the subject gives the colours, the kind of news the layout, the
amount of text decides which layouts come first, and a page's next posters never look like its last ones"""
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


def test_every_design_names_parts_that_exist():
    for kind, ways in pd.LAYOUTS.items():
        assert len(ways) >= 6 and len(set(ways)) == len(ways), kind
        for w in ways:
            if w != "strip":
                f, h, r = w.split()
                assert f in ("paint", "slant", "frame", "arch", "full", "under", "split", "circle") and h in ("strokes", "block", "tape", "box", "solid", "plain")
                assert r in ("card", "line", "num", "grid", "rule", "zig", "fill", "glass") and (r != "glass" or f == "full")
    assert set(pd.SUBJECT.values()) <= set(pd.SUBJECTS) and all(len(v) == 13 for v in pd.SCHEMES.values())


def test_the_subject_gives_the_colours():
    tint = lambda head, n=1: pd.colours("photo", np.scene_of(head), n)[0].split("_")[0]      # noqa: E731
    assert [tint(h) for h in ("22 மாவட்டங்களில் கனமழைக்கு வாய்ப்பு", "நெல் கொள்முதல் விலை உயர்வு", "அரசு மருத்துவமனையில் புதிய பிரிவு", "ஸ்ரீரங்கம் கோயிலில் தேரோட்டம்", "ரயில்வேயில் 35,600 பணியிடங்கள்",
                              "38 மாவட்டங்களில் வறட்சி: நிதி ஒதுக்கீடு")] == ["sky", "leaf", "care", "saffron", "royal", "leaf"]
    assert np.scene_of("காவிரி பாலம் சீரமைப்பு: போக்குவரத்து மாற்றம்") in ("road", "bridge")


def test_the_amount_of_text_decides_which_layouts_come_first():
    assert [pd.size_of(x) for x in (SHORT, MIDDLE, LONG)] == ["short", "middle", "long"]
    for kind in pd.LAYOUTS:
        for n in range(12):
            assert pd.designs(kind, "farm", n, SHORT, tall=True, simple=True)[0][0] in pd.BIG_PICTURE
            assert pd.designs(kind, "farm", n, LONG, tall=True)[0][0] in pd.MUCH_TEXT
            assert all(d[0] != "full" for d in pd.designs(kind, "farm", n, SHORT, tall=False, simple=True))      # a full page needs an upright photo
            assert all(d[0] != "strip" for d in pd.designs(kind, "farm", n, LONG, tall=True))
            assert all(d[0] not in ("circle", "frame", "full") for d in pd.designs(kind, "farm", n, SHORT, tall=False, simple=True, photo=False))      # a drawn scene is not cut round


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


def test_the_letters_are_readable_on_every_colour():
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= .04 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    ratio = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)      # noqa: E731
    for name, (b1, b2, c1, t1, c2, t2, i1, i2, h, alt, f1, f2, ft) in pd.SCHEMES.items():
        v = dict(x.split(":") for x in pd._vars(name).split(";"))
        for a, b in ((t1, c1), (t2, c2), (h, "#FFFFFF"), (h, alt), (ft, f2), (v["--ty"], c1), (v["--pl"], b1), (v["--ph"], b1), ("#FFFFFF", v["--g1"]), ("#FFFFFF", v["--g2"])):
            assert ratio(a, b) >= 3, (name, a, b, round(ratio(a, b), 1))      # large, bold letters


def test_the_design_is_kept_with_the_post_and_read_by_the_next_poster(monkeypatch, tmp_path):
    import post
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    monkeypatch.setattr(post, "tries_clear", lambda *a: None)
    post.LAST_DESIGN.update(story="RN-1", design="full solid glass sky")
    post.record_posted("RN-1", {"headline_ta": "செய்தி"}, "https://x", "poster")
    post.record_posted("RN-2", {"headline_ta": "செய்தி"}, "https://x", "reel")
    recs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(tmp_path.glob("*.json"))]
    assert sorted(r.get("design", "-") for r in recs) == ["-", "full solid glass sky"] and post.recent_designs() == ["full solid glass sky"]


def test_the_strip_of_page_two_shows_the_subject_not_the_dark_bottom_of_a_full_picture():
    c = {"n": 1, "layout": "photo", "design": ("full", "solid", "glass", "sky"), "head": "ஒரு செய்தி தலைப்பு இங்கே உள்ளது", "page": MINE, "pic": "x", "oy": 100, "oy_band": 21, "band": (1,), "scene": "water"}
    page = pd.page_html(dict(c), SHORT, 1, 2, 690, 40, np.TOOLS | {"scene": lambda *a: "<svg></svg>"})
    assert 'class="band" style="--oy:21%"' in page
    c.pop("pic")
    assert '<div class="band" style="--oy:21%"><svg></svg></div>' in pd.page_html(dict(c), SHORT, 1, 2, 690, 40, np.TOOLS | {"scene": lambda *a: "<svg></svg>"})      # no photo: the drawn scene


@pytest.mark.skipif(not (os.environ.get("CHROME_PATH") or os.environ.get("GITHUB_ACTIONS")), reason="needs a browser")
@pytest.mark.parametrize("way", ["full solid glass", "under plain rule", "split solid card", "circle box zig", "arch strokes line", "frame tape rule", "paint block fill"])
def test_new_designs_are_drawn_whole_with_fact_cards_and_the_second_line(way, tmp_path, monkeypatch):
    from PIL import Image
    Image.effect_noise((720, 1280), 60).convert("RGB").save(tmp_path / "p.jpg")
    monkeypatch.setattr(pd, "designs", lambda *a, **k: [(*way.split(), "leaf_deep")])
    pic, oy = np.photo(tmp_path / "p.jpg")
    c = {"id": "1", "head": "விவசாயிகளுக்கு நெல் கொள்முதல் விலை உயர்வு அறிவிப்பு", "points": ["புதிய விலை ஜனவரி 1 முதல் அமலுக்கு வருகிறது", "சன்ன ரக நெல்லுக்கு ரூ.2,545 வழங்கப்படும்", "ஆதார் அட்டை கொண்டு வர வேண்டும்"], "sub": "சன்ன ரகத்துக்கு ரூ.2,545",
         "place": "தஞ்சாவூர்", "date": "29 டிசம்பர் 2026", "n": 4, "page": MINE, "paper": "தினமலர்", "scene": "farm", "facts": [("calendar", "நாள்", "ஜனவரி 1")], "badge": None, "layout": "number", "pic": pic, "oy": oy, "ai": True}
    out = np.render(c, tmp_path / "o")
    assert 1 <= len(out) <= 2 and c["design"] == way + " leaf_deep"
