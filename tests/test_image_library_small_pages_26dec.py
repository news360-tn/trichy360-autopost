"""owner 26 Dec: Madurai 360, Ranipet 360 and Kallakurichi 360 use the shared picture library too; owner 27 Dec: 3 pictures per reel."""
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


def run(monkeypatch, tmp_path, ready, prompts="a scene", fail=(), match=lambda n: True):
    asked, made = [], []
    monkeypatch.setattr(imagelib, "USED_FILE", tmp_path / "used.json")
    monkeypatch.setattr(imagelib, "plan", lambda ta, en, page, n, cover=False: asked.append((page, n, cover)) or ready)
    def generate(prompt, seed=0, free_only=False):
        assert free_only      # never a paid picture on these pages
        made.append(prompt[-1])
        if len(made) in fail:
            raise RuntimeError("all image models failed")
        return jpeg("blue")
    monkeypatch.setattr(imagegen, "generate", generate)
    monkeypatch.setattr(imagegen, "matches", lambda data, headline, **k: match(len(made)))
    row = {"story_id": "KALLAKURICHI-NW-202612261200-0001", "headline_ta": "x", "headline_en": "y"}
    out = pcnews.pictures(row, {"prompts": prompts}, tmp_path / "w")
    n = len(prompts.split("\n---\n"))
    assert asked == [("KALLAKURICHI 360", min(n, 3), True)] and json.loads(row["images"]) == ["ai-picture#ai"] * len(out)
    if n > 1:
        import post
        assert [p.name for p in out] == [f"img{k + 1}.jpg" for k in range(len(out))] and post.ai_pictures(row, out)
        return [Image.open(p).getpixel((5, 5)) for p in out], made, imagelib.used()
    return Image.open(out[0]).getpixel((5, 5)), made, imagelib.used()


def test_a_close_library_picture_is_the_picture(monkeypatch, tmp_path):
    px, made, used = run(monkeypatch, tmp_path, {0: ("shop_1.jpg", jpeg("red"))})
    assert px[0] > 200 and not made and list(used) == ["kallakurichi|shop_1.jpg"]


def test_no_library_picture_makes_a_new_one(monkeypatch, tmp_path):
    px, made, used = run(monkeypatch, tmp_path, {})
    assert px[2] > 200 and made and used == {}


THREE = "scene A\n---\nscene B\n---\nscene C\n---\nscene D"


def test_three_pictures_library_and_new_ones_together(monkeypatch, tmp_path):
    px, made, used = run(monkeypatch, tmp_path, {1: ("shop_1.jpg", jpeg("red"))}, THREE)
    assert len(px) == 3 and px[1][0] > 200 and px[0][2] > 200 and px[2][2] > 200 and made == ["A", "C"] and list(used) == ["kallakurichi|shop_1.jpg"]


def test_a_picture_that_cannot_be_made_is_left_out(monkeypatch, tmp_path):
    px, made, _ = run(monkeypatch, tmp_path, {}, THREE, fail=(2,))
    assert len(px) == 2


def test_a_picture_that_does_not_show_the_news_is_made_once_more(monkeypatch, tmp_path):
    px, made, _ = run(monkeypatch, tmp_path, {}, THREE, match=lambda n: n > 1)
    assert len(px) == 3 and made == ["A", "A", "B", "C"]


def test_no_picture_at_all_is_the_plain_background(monkeypatch, tmp_path):
    import post
    monkeypatch.setattr(imagelib, "plan", lambda *a, **k: {})
    monkeypatch.setattr(imagegen, "generate", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    monkeypatch.setattr(post, "plain_background", lambda work, n, row: ["plain"])
    row = {"story_id": "MADURAI-NW-1", "headline_ta": "x", "headline_en": "y"}
    assert pcnews.pictures(row, {"prompts": THREE}, tmp_path / "w") == ["plain"] and row["images"] == '["NOIMAGE"]'


def test_the_writer_is_asked_for_three_scenes_and_all_are_kept():
    p = {"label": "மதுரை 360", "district_en": "Madurai", "district_ta": "மதுரை"}
    assert "exactly 3 English texts" in pcnews.WRITE
    d = pcnews.build_draft(p, {"scenes": ["a", "b", "", "c", "d"], "reel": "x"}, "27-12-2026")
    assert d["scenes"] == ["a", "b", "c"]
    assert pcnews.build_draft(p, {"scene": "one"}, "27-12-2026")["scenes"] == ["one"]
    src = (ROOT / "poster" / "pcnews.py").read_text(encoding="utf-8")
    assert "scenes=scenes)" in src and 'scenes=d["scenes"]' in src      # validate.autofix keeps two
