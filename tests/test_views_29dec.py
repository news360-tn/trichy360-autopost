"""owner 29 Dec (4,811 reels of 7 pages, 127 paid repairs read): skip rate read on every page, the picture check asks the right question, no paid
call for a news that goes out anyway, one bad draft never stops the writer, the political gossip column stays out."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for d in ("research_free", "poster"):
    sys.path.insert(0, str(ROOT / d))
import collect  # noqa: E402
import imagegen  # noqa: E402
import insights  # noqa: E402
import topicmix  # noqa: E402

OLD = {"reach": 900, "views": 1500, "saved": 3, "shares": 9, "total_interactions": 20, "ig_reels_avg_watch_time": 7000}


def _ig(monkeypatch, refuse=(), skip=41.5):
    asked = []

    def ig(method, path, token, **kw):
        ms = kw["metric"].split(",")
        asked.append(ms)
        if any(m in refuse for m in ms):
            raise RuntimeError(f"Instagram {path}: (#100) metric not available")
        return {"data": [{"name": m, "values": [{"value": dict(OLD, reels_skip_rate=skip)[m]}]} for m in ms]}
    monkeypatch.setattr(insights.post, "ig", ig)
    monkeypatch.setattr(insights, "_REFUSED", 0)
    return asked


def test_the_skip_rate_is_read_in_the_same_call(monkeypatch):
    asked = _ig(monkeypatch)
    assert insights.metrics("1", "t") == dict(OLD, reels_skip_rate=41.5) and len(asked) == 1
    assert "reposts" not in insights.MET      # not given to Instagram-login tokens; one refused metric refuses the whole call


def test_a_refused_skip_rate_never_costs_the_other_numbers(monkeypatch, capsys):
    asked = _ig(monkeypatch, refuse=("reels_skip_rate",))
    for _ in range(10):
        got = insights.metrics("1", "t")
        assert {k: got[k] for k in OLD} == OLD and got.get("reels_skip_rate") is None
    assert len(asked) == 10 + insights.REFUSED_MAX      # asked again only a few times in a run
    assert capsys.readouterr().out.count("skip rate not given") == 1


def test_carousels_are_not_asked_for_it(monkeypatch):
    asked = _ig(monkeypatch)
    insights.metrics("1", "t", insights.MET_FEED)
    assert asked == [insights.MET_FEED]


@pytest.mark.parametrize("answer, ok", [({"match": True, "bad_text": False}, True), ({"match": True, "bad_text": True}, False),
                                        ({"match": False, "bad_text": False}, False), ({"match": True}, True)])
def test_picture_check(monkeypatch, answer, ok):
    sent = []

    class R:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": json.dumps(answer)}]}}]}
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(imagegen, "_vision_models", lambda key: ["m"])
    monkeypatch.setattr(imagegen.requests, "post", lambda *a, **k: (sent.append(k["json"]), R())[1])
    assert imagegen.matches(b"x", 'Man held for "theft" {x}') is ok
    said = sent[0]["contents"][0]["parts"][1]["text"]
    assert 'Man held for "theft" {x}' in said and "ILLUSTRATION" in said and '{"match"' in said


def test_a_second_picture_is_never_a_paid_one():
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    assert '{"free_only": True} if as_poster or data is not None else {}' in src


def test_a_draft_with_a_missing_field_does_not_stop_the_run():
    art = {"url": "https://example.com/a", "title": "t", "text": "x", "manual": True, "published": collect.datetime.datetime.now(collect.IST).isoformat()}
    d = {"scenes": ["s"], "tamil_headline": "h", "category": "c", "location": "l", "slides_spec": {}, "reel_script": "r", "caption": "c"}
    got, why = collect.file_story(art, (d, "m", [], 1), [], [], scenes=["s"])      # no english_headline, no importance: a reason, never a KeyError
    assert got is None and why == "bad draft: no importance"
    src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
    assert 'd["english_headline"] = d.get("english_headline") or ""' in src


def test_the_gossip_column_is_politics():
    assert topicmix.is_politics("‘பரிவர்த்தனை’ பஞ்சாயத்து | உள்குத்து உளவாளி")
    assert not topicmix.is_politics("உளவாளி என கூறி பணம் பறித்தவர் கைது")


def test_pilot_order_and_headline_rule():      # Trichy and Karur only, 7 days from 29 Dec
    w = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["topic_mix"]["weight_adj"]
    assert (w["civic"], w["weather"], w["jobs"], w["crime"], w["accident"]) == (0.3, 0.3, 0.0, 0.3, 0.3)
    rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
    assert "CRIME, ACCIDENT AND DEATH NEWS: SMALL PLACE, THEN WHO" in rules and "EVENT PLACE FIRST" in rules
