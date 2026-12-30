"""owner 30 Dec (Kallakurichi's sand smuggling reel had no picture at all): when no new picture can be made, the library's opening pictures of this kind of news are used."""
import io
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import imagegen      # noqa: E402
import imagelib      # noqa: E402
import pcnews      # noqa: E402

SAND = "சங்கராபுரம் அருகே அனுமதியின்றி வண்டல் மண் கடத்திய இரு டிராக்டர்கள் பறிமுதல்"
THREE = "scene A\n---\nscene B\n---\nscene C"


def jpeg(colour):
    b = io.BytesIO()
    Image.new("RGB", (90, 160), colour).save(b, "JPEG")
    return b.getvalue()


def run(monkeypatch, tmp_path, head, good=(), used=(), or_poster=False, broken=False):
    made = []

    def generate(prompt, seed=0, free_only=False):
        assert free_only
        made.append(1)
        if len(made) not in good:
            raise RuntimeError("all image models failed")
        return jpeg("blue")

    def rows(cfg):
        if broken:
            raise RuntimeError("the library cannot be read")
        return [{"file": f"th_{n}.jpg", "theme": n.rsplit("_", 1)[0], "group": n} for n in ("crime_1", "crime_2", "crime_3", "crime_4", "crime_5", "crime_7", "arrest_1", "arrest_6")]
    monkeypatch.setattr(imagelib, "USED_FILE", tmp_path / "used.json")
    for n in used:
        imagelib.mark(n, "KALLAKURICHI 360")
    monkeypatch.setattr(imagelib, "settings", lambda: {**imagelib.DEFAULTS, "on": True, "url": "x"})
    monkeypatch.setattr(imagelib, "plan", lambda *a, **k: {})
    monkeypatch.setattr(imagelib, "rows", rows)
    monkeypatch.setattr(imagelib, "_picture", lambda cfg, folder, name, release="": jpeg("red"))
    monkeypatch.setattr(imagegen, "generate", generate)
    monkeypatch.setattr(imagegen, "matches", lambda *a, **k: True)
    row = {"story_id": "KALLAKURICHI-NW-202612301722-0001", "headline_ta": head, "headline_en": "y"}
    out = pcnews.pictures(row, {"prompts": THREE}, tmp_path / "w", or_poster=or_poster)
    return row, out, sorted(k.split("|")[1] for k in imagelib.used())


def test_no_new_picture_takes_three_of_the_library(monkeypatch, tmp_path):
    row, out, used = run(monkeypatch, tmp_path, SAND)
    assert len(out) == 3 and json.loads(row["images"]) == ["ai-picture#ai"] * 3
    assert len(used) == 3 and not {"th_crime_2.jpg", "th_crime_4.jpg", "th_arrest_1.jpg"} & set(used)      # never one that shows an accused person


def test_one_new_picture_is_filled_up_and_stays_first(monkeypatch, tmp_path):
    _, out, used = run(monkeypatch, tmp_path, SAND, good=(1,))
    assert len(out) == 3 and Image.open(out[0]).getpixel((5, 5))[2] > 200 and Image.open(out[1]).getpixel((5, 5))[0] > 200 and len(used) == 2


def test_a_picture_of_today_is_not_used_again(monkeypatch, tmp_path):
    _, out, used = run(monkeypatch, tmp_path, SAND, used=("th_crime_1.jpg", "th_crime_3.jpg", "th_crime_5.jpg"))
    assert len(out) == 1 and "th_crime_7.jpg" in used


def test_a_news_that_may_be_a_poster_still_becomes_one(monkeypatch, tmp_path):
    row, _, used = run(monkeypatch, tmp_path, SAND, or_poster=True)
    assert json.loads(row["images"]) == ["NOIMAGE"] and not used


def test_no_clear_kind_or_no_library_keeps_the_designed_background(monkeypatch, tmp_path):
    for k, (head, broken) in enumerate((("நூல் வெளியீடு", False), (SAND, True))):
        d = tmp_path / str(k)
        d.mkdir()
        row, _, used = run(monkeypatch, d, head, broken=broken)
        assert json.loads(row["images"]) == ["NOIMAGE"] and not used


def test_every_spare_picture_is_an_opening_picture_of_the_library():
    known = {k for _, _, ks in imagelib.THEMES for k in ks}
    assert set(pcnews.SPARE) <= known
