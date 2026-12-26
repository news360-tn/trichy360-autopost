"""owner 26 Dec: a ready picture of the shared library is used only when it shows this news very closely (90+ of 100), the same page rests it
for 3 days, the cover is always new, and any problem with the library leaves the normal flow exactly as it was."""
import datetime
import json
import os
import re
import sys
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import collect      # noqa: E402
import imagegen      # noqa: E402
import imagelib      # noqa: E402
import post      # noqa: E402

PAGE = re.search(r'^PAGE = "(\w+)"', (ROOT / "poster" / "post.py").read_text(encoding="utf-8"), re.M).group(1)
POST_TO = PAGE.capitalize() + " 360"
TA, EN = "தக்காளி விலை சரிவு", "Tomato price falls"


def jpg(tag):
    return b"\xff\xd8\xff" + tag.encode() + b"\xff\xd9"


@pytest.fixture
def lib(tmp_path, monkeypatch):
    def pic(name, group, must, never="", pages="all"):
        for d in ("pictures", "thumbs"):
            (tmp_path / d).mkdir(exist_ok=True)
            (tmp_path / d / name).write_bytes(jpg(d[0] + name))
        return {"file": name, "group": group, "must": must, "never": never, "pages": pages}
    rows = [pic("tomato_1.jpg", "tomato", ["தக்காளி", "விலை"], "திருட்டு"), pic("tomato_2.jpg", "tomato", ["தக்காளி", "விலை"], "திருட்டு"),
            pic("market_1.jpg", "market", ["தக்காளி"]), pic("shop_1.jpg", "shop", ["விலை"]),
            pic("fort_1.jpg", "fort", ["தக்காளி"], pages="otherpage"), pic("bus_1.jpg", "bus", ["பேருந்து"])]
    (tmp_path / "catalog.json").write_text(json.dumps({"pictures": rows}), encoding="utf-8")
    monkeypatch.setenv("IMAGE_LIBRARY_DIR", str(tmp_path))
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.delenv("IMAGE_LIBRARY", raising=False)
    monkeypatch.setattr(imagelib, "USED_FILE", tmp_path / "used.json")
    monkeypatch.setattr(imagelib, "_ROWS", [])
    monkeypatch.setattr(imagelib, "settings", lambda: {**imagelib.DEFAULTS, "on": True})
    return tmp_path


def marks(monkeypatch, by_name):
    """the vision model's answer, by picture name"""
    def fake(thumbs, *a):
        return [by_name.get(t[4:-2].decode(), 0) for t in thumbs]
    monkeypatch.setattr(imagelib, "scores", fake)


def names(plan):
    return {k: v[0] for k, v in plan.items()}


def test_only_very_close_pictures_and_never_the_cover(lib, monkeypatch):
    marks(monkeypatch, {"tomato_1.jpg": 93, "market_1.jpg": 97, "shop_1.jpg": 89})
    got = imagelib.plan(TA, EN, POST_TO, 3)
    assert names(got) == {1: "market_1.jpg", 2: "tomato_1.jpg"}      # best first; 89 is not enough
    assert got[1][1] == jpg("pmarket_1.jpg")
    assert names(imagelib.plan(TA, EN, POST_TO, 3, taken=[1])) == {2: "market_1.jpg"}
    assert imagelib.plan(TA, EN, POST_TO, 1) == {}
    assert names(imagelib.plan(TA, EN, POST_TO, 1, cover=True)) == {0: "market_1.jpg"}      # a page whose reel has one picture only


def test_words_of_another_news_never_reach_the_check(lib):
    cfg = imagelib.settings()
    assert [r["file"] for r in imagelib.candidates(cfg, TA, [PAGE])] == ["tomato_1.jpg", "market_1.jpg", "shop_1.jpg"]
    assert [r["file"] for r in imagelib.candidates(cfg, TA + " திருட்டு", [PAGE])] == ["market_1.jpg", "shop_1.jpg"]
    assert imagelib.candidates(cfg, "மாநகராட்சி கூட்டம்", [PAGE]) == []


def test_same_page_rests_three_days_other_page_does_not(lib, monkeypatch):
    marks(monkeypatch, {"tomato_1.jpg": 99})
    today = imagelib._today()
    for days, free in ((0, False), (2, False), (3, True)):
        (lib / "used.json").write_text(json.dumps({f"{PAGE}|tomato_1.jpg": (today - datetime.timedelta(days=days)).isoformat(),
                                                   f"{PAGE}|tomato_2.jpg": today.isoformat()}))
        assert bool(imagelib.plan(TA, EN, POST_TO, 3)) is free, days
        assert names(imagelib.plan(TA, EN, "Elsewhere 360", 3)) == {1: "tomato_1.jpg"} or days == 0
    imagelib.mark("market_1.jpg", POST_TO + " (collab: Elsewhere 360)")
    assert json.loads((lib / "used.json").read_text())["elsewhere|market_1.jpg"] == today.isoformat()


@pytest.mark.parametrize("answer", ['{"scores": [95]}', '{"scores": [true, true, true]}', '{"scores": ["95", 95, 95]}', '{"scores": [950, 1, 1]}', '{"match": true}', "no"])
def test_an_unclear_answer_is_no_answer(lib, monkeypatch, answer):
    r = mock.Mock(status_code=200, json=lambda: {"candidates": [{"content": {"parts": [{"text": answer}]}}]})
    monkeypatch.setattr(imagegen, "_vision_models", lambda key: ["m"])
    monkeypatch.setattr(imagelib.requests, "post", lambda *a, **k: r)
    assert imagelib.plan(TA, EN, POST_TO, 3) == {}


def answers(monkeypatch, *texts):
    left = [mock.Mock(status_code=429 if t is None else 200, json=lambda t=t: {"candidates": [{"content": {"parts": [{"text": t}]}}]}) for t in texts]
    monkeypatch.setattr(imagegen, "_vision_models", lambda key: ["m1", "m2"])
    monkeypatch.setattr(imagelib.requests, "post", lambda *a, **k: left.pop(0))
    return left


def test_both_models_must_find_it_close(lib, monkeypatch):
    left = answers(monkeypatch, None, '{"scores": [91, 98, 95]}', '{"scores": [99, 40, 97]}', '{"scores": [0, 0, 0]}')      # the first is busy, then answers
    assert names(imagelib.plan(TA, EN, POST_TO, 3)) == {1: "shop_1.jpg", 2: "tomato_1.jpg"}
    assert len(left) == 1      # two answers are enough


def test_one_model_alone_is_not_enough(lib, monkeypatch):
    answers(monkeypatch, None, '{"scores": [99, 99, 99]}', None, None, None)
    assert imagelib.plan(TA, EN, POST_TO, 3) == {}


def test_the_check_of_new_pictures_has_the_lite_models_too(monkeypatch):
    import llm
    monkeypatch.setattr(imagegen, "_VISION", [])
    monkeypatch.setattr(llm, "gemini_models", lambda key: ["a", "b"])
    assert imagegen._vision_models("k")[-2:] == imagegen.LITE


def test_every_problem_means_no_library(lib, monkeypatch):
    marks(monkeypatch, {"tomato_1.jpg": 99})
    assert imagelib.plan(TA, EN, POST_TO, 3)
    assert imagelib.plan("நாளை மின்தடை: தக்காளி விலை", EN, POST_TO, 3) == {}      # owner 22 Dec: power cuts get their own pictures
    assert imagelib.plan(TA, EN, "", 3) == {}
    (lib / "pictures" / "tomato_1.jpg").write_bytes(jpg("x")[:-2])      # a half picture
    assert imagelib.plan(TA, EN, POST_TO, 3) == {}
    (lib / "used.json").write_text("{broken")
    assert imagelib.plan(TA, EN, POST_TO, 3) == {}      # not known what was used: nothing is used
    (lib / "used.json").unlink()
    monkeypatch.setattr(imagelib, "_ROWS", [])
    (lib / "catalog.json").unlink()
    assert imagelib.plan(TA, EN, POST_TO, 3) == {}
    monkeypatch.setenv("IMAGE_LIBRARY", "0")
    assert imagelib.plan(TA, EN, POST_TO, 3) == {}


def test_the_full_picture_comes_from_its_release(lib, monkeypatch):
    cat = json.loads((lib / "catalog.json").read_text(encoding="utf-8"))
    for p in cat["pictures"]:
        p["release"] = "library-2"
    asked = []

    def get(url, timeout):
        asked.append(url)
        body = json.dumps(cat).encode() if url.endswith("catalog.json") else jpg("t" + url.rsplit("/", 1)[1])
        return mock.Mock(content=body, raise_for_status=lambda: None)
    monkeypatch.delenv("IMAGE_LIBRARY_DIR")
    monkeypatch.setattr(imagelib, "settings", lambda: {**imagelib.DEFAULTS, "on": True, "url": "https://raw.x/b", "pictures_url": "https://gh.x/dl"})
    monkeypatch.setattr(imagelib.requests, "get", get)
    marks(monkeypatch, {"tomato_1.jpg": 99})
    assert names(imagelib.plan(TA, EN, POST_TO, 3)) == {1: "tomato_1.jpg"}
    assert asked[0] == "https://raw.x/b/catalog.json" and "https://raw.x/b/thumbs/tomato_1.jpg" in asked
    assert asked[-1] == "https://gh.x/dl/library-2/tomato_1.jpg"


def make(monkeypatch, plan):
    made = []
    st = {"english_headline": EN, "tamil_headline": TA, "post_to": POST_TO, "prompts": "a\n---\nb\n---\nc", "note": ""}
    monkeypatch.setenv("AUTO_IMAGES", "1")
    monkeypatch.setenv("FAL_KEY", "x")
    monkeypatch.setattr(collect, "DRY", False)
    monkeypatch.setattr(collect, "carousel_story", lambda st: False)
    monkeypatch.setattr(collect, "pictures_per_reel", lambda: 3, raising=False)
    monkeypatch.setattr(collect, "_upload_image", lambda b: "https://cdn.example/" + b.decode("latin1").strip("\xff\xd8\xd9") + ".jpg")
    monkeypatch.setattr(imagegen, "generate", lambda pr, **k: made.append(pr[-1]) or ("new" + pr[-1]).encode())
    monkeypatch.setattr(imagegen, "matches", lambda *a: True)
    monkeypatch.setattr(imagelib, "plan", plan)
    collect.IMG_DOWN[0] = False
    collect.IMG_SPENT[0] = 0.0
    collect.make_images([st])
    return st, sorted(made)


def test_the_collector_mixes_library_and_new(lib, monkeypatch):
    st, made = make(monkeypatch, lambda *a, **k: {1: ("tomato_1.jpg", b"ready")})
    assert st["images"] == ["https://cdn.example/newa.jpg#ai", "https://cdn.example/ready.jpg#ai", "https://cdn.example/newc.jpg#ai"]
    assert made == ["a", "c"]
    assert list(imagelib.used()) == [f"{PAGE}|tomato_1.jpg"]


def test_the_collector_without_a_library_picture_is_as_before(lib, monkeypatch):
    st, made = make(monkeypatch, lambda *a, **k: {})
    assert len(st["images"]) == 3 and made == ["a", "b", "c"] and imagelib.used() == {}


def test_the_posting_job_mixes_library_and_new(lib, monkeypatch):
    sent, made = [], []
    row = {"row": 5, "story_id": "T-1", "prompts": "a\n---\nb\n---\nc", "headline_ta": TA, "headline_en": EN, "post_to": POST_TO, "source": "https://x.in/1"}
    monkeypatch.setattr(post, "bridge_get", lambda what, *a, **k: {"rows": [row] if what == "autoPending" else []})
    monkeypatch.setattr(post, "bridge_must", lambda what, body: sent.append(body["images"]))
    monkeypatch.setattr(post, "OUT", lib / "out")
    monkeypatch.setattr(post, "AUTOIMG_DIR", lib / "auto")
    monkeypatch.setattr(post, "owner_powercut_pictures", lambda r: False)
    monkeypatch.setattr(post, "wide_news", lambda r, full: False)
    monkeypatch.setattr(post, "upload", lambda f, kind: "https://cdn.example/" + Path(f).read_bytes().decode() + ".jpg")
    monkeypatch.setattr(imagegen, "generate", lambda pr, **k: made.append(pr) or ("new" + pr).encode())
    monkeypatch.setattr(imagegen, "matches", lambda *a: True)
    monkeypatch.setattr(imagelib, "plan", lambda *a, **k: {2: ("market_1.jpg", b"ready")})
    monkeypatch.setitem(post.CONFIG, "free_images", {"pictures_per_reel": 3})
    post.auto_images()
    assert sent == [["https://cdn.example/newa.jpg#ai", "https://cdn.example/newb.jpg#ai", "https://cdn.example/ready.jpg#ai"]]
    assert made == ["a", "b"] and list(imagelib.used()) == [f"{PAGE}|market_1.jpg"]


def test_settings_and_saved_records():
    c = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["image_library"]
    assert c["min_match"] >= 90 and c["rest_days"] == 3 and c["max_per_reel"] == 2 and c["new_cover"] is True and c["url"].startswith("https://")
    flows = ROOT / ".github" / "workflows"
    for name in ("post.yml", "powercut.yml"):      # research_free.yml and write_stories.yml save the whole archive folder
        assert "research_free/archive/library_used.json" in (flows / name).read_text(encoding="utf-8")
    assert 'IMAGE_LIBRARY: "0"' in (flows / "backend_news.yml").read_text(encoding="utf-8")
    assert os.path.basename(imagelib.USED_FILE) == "library_used.json"
