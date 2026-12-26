"""owner 26 Dec: Madurai 360, Ranipet 360 and Kallakurichi 360 (one picture per reel) use the shared picture library too."""
import io
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import imagegen      # noqa: E402
import imagelib      # noqa: E402
import pcnews      # noqa: E402


def jpeg(colour):
    b = io.BytesIO()
    Image.new("RGB", (90, 160), colour).save(b, "JPEG")
    return b.getvalue()


def run(monkeypatch, tmp_path, ready):
    asked, made = [], []
    monkeypatch.setattr(imagelib, "USED_FILE", tmp_path / "used.json")
    monkeypatch.setattr(imagelib, "plan", lambda ta, en, page, n, cover=False: asked.append((page, n, cover)) or ready)
    monkeypatch.setattr(imagegen, "generate", lambda *a, **k: made.append(1) or jpeg("blue"))
    row = {"story_id": "KALLAKURICHI-NW-202612261200-0001", "headline_ta": "x", "headline_en": "y"}
    out = pcnews.pictures(row, {"prompts": "a scene"}, tmp_path / "w")
    assert asked == [("KALLAKURICHI 360", 1, True)] and json.loads(row["images"]) == ["ai-picture#ai"]
    return Image.open(out[0]).getpixel((5, 5)), made, imagelib.used()


def test_a_close_library_picture_is_the_picture(monkeypatch, tmp_path):
    px, made, used = run(monkeypatch, tmp_path, {0: ("shop_1.jpg", jpeg("red"))})
    assert px[0] > 200 and not made and list(used) == ["kallakurichi|shop_1.jpg"]


def test_no_library_picture_makes_a_new_one(monkeypatch, tmp_path):
    px, made, used = run(monkeypatch, tmp_path, {})
    assert px[2] > 200 and made and used == {}
