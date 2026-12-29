"""owner 29 Dec: reels went out without a picture (Madurai 4 of 10 that day). NVIDIA's FLUX.2 klein takes at most 800 characters of prompt and we sent
up to 1,800; the 422, one timeout or the content filter then put the model away for every later picture of the run. No network here."""
import base64
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import collect      # noqa: E402
import imagegen      # noqa: E402

KLEIN = "black-forest-labs/flux.2-klein-4b"
SCENE = "A modern Vande Bharat express train standing at a busy railway platform in the morning, passengers with luggage walking along the platform."


class R:
    def __init__(self, code=200, text="", reason="SUCCESS"):
        self.status_code, self.text, self.reason = code, text, reason

    def json(self):
        return {"artifacts": [{"base64": base64.b64encode(b"jpg").decode(), "finishReason": self.reason}]}


@pytest.fixture
def asked(monkeypatch):
    """the prompts sent to the service; answers[...] are given one after the other, the last one again and again"""
    sent = []
    monkeypatch.setattr(imagegen, "DEAD", set())
    monkeypatch.setattr(imagegen, "SLOW", {})
    monkeypatch.setattr(imagegen, "USED", {})
    monkeypatch.setattr(imagegen.time, "sleep", lambda s: None)

    def play(*answers):
        left = list(answers)

        def post(url, json=None, **k):
            assert KLEIN in url
            sent.append(json)
            a = left.pop(0) if len(left) > 1 else left[0]
            if isinstance(a, Exception):
                raise a
            return a
        monkeypatch.setattr(imagegen.requests, "post", post)
        return sent
    return play


def test_the_prompt_fits_and_keeps_the_scene_and_the_no_text_line():
    for scene in (SCENE, SCENE * 5, "word " * 400, "x" * 2000):
        full = collect.IMG_TEMPLATE.format(scene=scene)
        for p in (full, imagegen.wide_prompt(full)):
            s = imagegen.short_prompt(p)
            assert len(s) <= 800 and "No text" in s
            assert s.startswith(scene[:120])
    s = imagegen.short_prompt(collect.IMG_TEMPLATE.format(scene=SCENE))
    assert SCENE in s and "  " not in s
    body = imagegen.short_prompt("word " * 400).replace(imagegen.CLEAN.strip(), "")
    assert set(body.replace(".", " ").split()) == {"word"}      # never cut inside a word
    assert imagegen.short_prompt("A tree. No text.") == "A tree. No text."      # a short one is not touched


def test_every_way_to_nvidia_sends_a_short_prompt(asked, monkeypatch):
    long = collect.IMG_TEMPLATE.format(scene=SCENE * 4)
    for k in ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "POLLINATIONS_API_KEY", "TOGETHER_API_KEY", "FAL_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_IMAGE", "0")
    monkeypatch.setenv("NVIDIA_API_KEY", "k")
    monkeypatch.setattr(imagegen, "to_story_size", lambda b: b)
    monkeypatch.setattr(imagegen, "to_wide_size", lambda b: b)
    sent = asked(R())
    assert imagegen.generate(long, 1, free_only=True) == b"jpg"
    assert imagegen.generate_wide(imagegen.wide_prompt(long), 1, free_only=True) == b"jpg"
    assert [len(b["prompt"]) <= 800 for b in sent] == [True, True]
    assert [(b["width"], b["height"]) for b in sent] == [(768, 1344), imagegen.WIDE_SIZES["nvidia"]]


def test_a_too_long_prompt_is_cut_again_and_the_model_stays(asked):
    too_long = R(422, '{"detail":[{"type":"string_too_long","msg":"String should have at most 500 characters","input":"the full height of a wall"}]}')
    sent = asked(too_long, R())
    assert imagegen.generate_nvidia(collect.IMG_TEMPLATE.format(scene=SCENE), 1, "k") == b"jpg"
    assert len(sent) == 2 and len(sent[1]["prompt"]) <= 500 and (sent[1]["width"], sent[1]["height"]) == (768, 1344)
    asked(too_long)
    with pytest.raises(RuntimeError):
        imagegen.generate_nvidia("a tree", 1, "k")
    assert not imagegen.DEAD


def test_one_timeout_does_not_put_the_model_away_two_running_do(asked):
    slow = imagegen.requests.exceptions.ReadTimeout("read timed out")
    asked(slow, R())
    assert imagegen.generate_nvidia("a tree", 1, "k") == b"jpg" and not imagegen.DEAD and not imagegen.SLOW
    sent = asked(slow)
    with pytest.raises(RuntimeError):
        imagegen.generate_nvidia("a tree", 1, "k")
    n = len(sent)
    with pytest.raises(RuntimeError, match="not asked again"):
        imagegen.generate_nvidia("a tree", 1, "k")
    assert imagegen.DEAD == {KLEIN} and len(sent) == n      # 150 seconds each: not a third time


@pytest.mark.parametrize("code", [401, 403, 404, 410])
def test_a_closed_model_or_refused_key_is_not_asked_again(asked, code):
    sent = asked(R(code, "no"))
    for _ in range(3):
        with pytest.raises(RuntimeError):
            imagegen.generate_nvidia("a tree", 1, "k")
    assert len(sent) == 1 and imagegen.DEAD == {KLEIN}


def test_after_the_content_filter_the_second_try_is_shorter_and_plainer(asked):
    p = collect.IMG_TEMPLATE.format(scene=SCENE + " People wait near the engine.")
    sent = asked(R(reason="CONTENT_FILTERED"), R())
    assert imagegen.generate_nvidia(p, 1, "k") == b"jpg"
    first, second = (b["prompt"] for b in sent)
    assert second.startswith(SCENE) and len(second) <= 300 < len(first) and "No text" in second
    assert "press photograph" in first and "press photograph" not in second and "People wait" not in second
    asked(R(reason="CONTENT_FILTERED"))
    with pytest.raises(RuntimeError):
        imagegen.generate_nvidia(p, 1, "k")
    assert not imagegen.DEAD      # the next picture is still asked
