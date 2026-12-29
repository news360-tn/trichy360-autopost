"""owner 27 Dec (909 paid rewrites in 4 days, 23 of them clean): the free models write AND repair; Claude is the backup - it writes when no
free model answers and repairs what they could not. No check is relaxed."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for d in ("research_free", "poster"):
    sys.path.insert(0, str(ROOT / d))
import collect  # noqa: E402
import llm  # noqa: E402
import mend  # noqa: E402
import run  # noqa: E402

ART = {"title": "சாலை விபத்தில் ஒருவர் காயம்", "text": "பேருந்து நிலையம் அருகே கார் மோதி ஒருவர் காயமடைந்தார்.", "url": "https://example.test/a",
       "published": "2026-12-27"}
WRONG, FORM = "number 47 is not in the article", "hl1 is 44 characters (max 40)"
DRAFT = {"tamil_headline": "h", "reel_script": "r", "caption": "c", "location": "l", "slides_spec": {"hl1": "a", "slides": [{"title": "1"}, {"title": "2"}, {"title": "3"}]}}


@pytest.fixture
def flow(monkeypatch):
    """script of the answers' problems; records who was asked: F = free full draft, f = free repair, C = paid full draft, c = paid repair"""
    calls, left = [], []

    def problems(d, art, first=False):
        return list(left.pop(0)) if left else []

    def answer(mark, full_ok=True):
        def ask(system, user, **kw):
            full = "PROBLEMS:\n" not in user or system == run.SYSTEM
            calls.append(mark if full else mark.lower())
            if isinstance(flow_state.get(mark), Exception):
                raise flow_state[mark]
            d = dict(DRAFT, caption=f"c{len(calls)}")
            return d, ("anthropic/x" if mark == "C" else "gemini/x")
        return ask
    flow_state = {}
    monkeypatch.setattr(run, "judge", problems)
    monkeypatch.setattr(run, "autofix", lambda d, published=None: d)
    monkeypatch.setattr(run, "_norm", lambda d, key="": d)
    monkeypatch.setattr(run, "prompt", lambda art, today, errors=None: "write it")
    monkeypatch.setattr(run, "proofread", lambda best, art: best)
    monkeypatch.setattr(run, "hl1_finished", lambda best: best)
    monkeypatch.setattr(run, "factcheck", lambda d, art: [])
    monkeypatch.setattr(run.draftfix, "settle", lambda d, errs, art: errs)
    monkeypatch.setattr(run.time, "sleep", lambda s: None)
    monkeypatch.setattr(llm, "ask_json", answer("F"))
    monkeypatch.setattr(llm, "ask_claude", answer("C"))
    monkeypatch.setattr(llm, "claude_available", lambda: True)
    monkeypatch.setattr(run, "PAID", ["full"])
    monkeypatch.setattr(run, "EXTRA", [""])
    for m in ("viral", "cutshare", "daydate"):
        monkeypatch.setitem(sys.modules, m, type("M", (), {"apply": staticmethod(lambda *a, **k: None), "apply_link": staticmethod(lambda *a: None),
                                                          "add_dates": staticmethod(lambda d, **k: d), "hard": staticmethod(lambda e: e)}))

    def go(script, art=None, **state):
        calls.clear()
        left[:] = script
        flow_state.clear()
        flow_state.update(state)
        try:
            return "".join(calls), run.write(dict(art or ART), "Sunday"), "".join(calls)
        except Exception as e:
            return "", e, "".join(calls)
    return go


def test_a_clean_free_draft_needs_nothing_else(flow):
    _, res, calls = flow([[]])
    assert calls == "F" and res[2] == []


def test_a_problem_is_repaired_by_the_free_models(flow):
    _, res, calls = flow([[WRONG], []])
    assert calls == "Ff" and res[2] == []


def test_only_form_left_is_never_paid_for(flow):      # owner 29 Dec: 7 of 56 such paid repairs were clean
    _, res, calls = flow([[WRONG], [FORM], [FORM], [FORM]])
    assert calls == "Fff" and res[2] == [FORM]      # no paid call, the news still goes on


def test_facts_still_wrong_claude_repairs_then_writes(flow):
    _, res, calls = flow([[WRONG]] * 9 + [[]])
    assert calls.startswith("FffFffFff") and calls[9:].replace("f", "") == "c" and res[2] == []
    _, res, calls = flow([[WRONG]] * 40)
    assert calls.count("C") + calls.count("c") == 3 and res[2] == [WRONG]      # three paid calls at most, and the problem is still reported


def test_no_free_model_answers_claude_writes(flow):
    _, res, calls = flow([[]], F=RuntimeError("no free model answered: 429"))
    assert calls == "FC" and res[1] == "anthropic/x" and res[2] == []


def test_the_first_autofix_try_pays_only_when_no_free_model_answers(flow, monkeypatch):
    monkeypatch.setattr(run, "PAID", ["silent"])
    _, res, calls = flow([[WRONG]] * 40)
    assert "C" not in calls and "c" not in calls and res[2] == [WRONG]
    _, res, calls = flow([[]], F=RuntimeError("no free model answered: 429"))
    assert calls == "FC"
    src = (ROOT / "research_free" / "autofix.py").read_text(encoding="utf-8")
    assert 'run.PAID[0] = "full" if tries[sid] >= max_tries(row) else "silent"' in src and src.count('run.PAID[0] = "full"') == 2


def test_a_notice_our_code_can_write_is_never_paid_for(flow):
    cut = dict(ART, _code_cut=True)
    _, res, calls = flow([[WRONG]] * 40, art=cut)
    assert isinstance(res, RuntimeError) and "C" not in calls and "c" not in calls      # collect.cut_rescue writes it from the notice
    _, res, calls = flow([[]], art=cut, F=RuntimeError("no free model answered"))
    assert isinstance(res, RuntimeError) and calls == "F"
    _, res, calls = flow([[FORM]] * 9, art=cut)
    assert res[2] == [FORM] and "c" not in calls


def test_code_can_write_only_power_cuts():
    assert collect.code_can_write(ART) is False
    src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
    assert 'art["_code_cut"] = code_can_write(art)\n            res = run.write(art, today)' in src


# ---------------- the short repair (mend.py)
def test_repair_prompt_is_short_and_keeps_the_rest_of_the_draft():
    d = {"tamil_headline": "பழைய தலைப்பு", "reel_script": "ஒன்று", "caption": "c", "category": "Crime",
         "slides_spec": {"hl1": "அ", "hl2": "ஆ", "slides": [{"title": "1"}, {"title": "2"}, {"title": "3"}]}}
    asked = []

    def ask(system, user):
        asked.append((system, user))
        return {"reel_script": "இரண்டு", "caption": "", "slides_spec": {"hl2": "புதிய", "slides": [{"title": "1"}]}, "category": ["x"]}, "gemini/lite"
    new, model = mend.mend(d, [WRONG], ART, ask)
    assert new["reel_script"] == "இரண்டு" and new["caption"] == "c" and new["category"] == "Crime" and new["tamil_headline"] == "பழைய தலைப்பு"
    assert len(new["slides_spec"]["slides"]) == 3      # the number of slides belongs to the pictures
    assert d["reel_script"] == "ஒன்று" and WRONG in asked[0][1] and ART["text"] in asked[0][1]
    assert len((asked[0][0] + asked[0][1]).encode()) < 12000
    with pytest.raises(ValueError):
        mend.mend(d, [WRONG], ART, lambda s, u: ({}, "x"))


def test_serious_problems_are_told_from_form():
    form = [FORM, "sentence 1 (8 words) must be 6-9", "slide 2 line 1 is 70 characters", "reel_script has 80 words; need 60-66", "reel_script has 54 words; need 60-66"]
    assert mend.serious(form) == [] and mend.weight(form) == (0, 5)
    for e in (WRONG, "reel_script has 31 words; need 60-66", "reel_script has 53 words; need 60-66", "fact-check: the cause is not in the article", "location is only the district"):
        assert mend.serious([e]) == [e]


# ---------------- which model is asked
def test_order_of_the_free_models(monkeypatch):
    cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["writers"]
    assert cfg["order"][:3] == ["gemini", "lite", "groq"] and cfg["lite_models"][0] == "gemini-3.1-flash-lite"
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.delenv("WRITERS_ORDER", raising=False)
    monkeypatch.setattr(llm, "_LISTS", {})
    monkeypatch.setattr(llm, "gemini_models", lambda k: ["gemini-3.6-flash", "gemini-3.5-flash"])
    monkeypatch.setattr(llm, "groq_models", lambda k: ["openai/gpt-oss-120b"])
    names = [c[1] for c in llm.chain()]
    assert names == ["gemini-3.6-flash", "gemini-3.5-flash"] + cfg["lite_models"] + ["openai/gpt-oss-120b"]
    light = [c[1] for c in sorted(llm.chain(), key=llm._light_order)]
    assert light == cfg["lite_models"] + ["openai/gpt-oss-120b", "gemini-3.6-flash", "gemini-3.5-flash"]


def test_a_fact_check_never_asks_groq(monkeypatch):
    asked = []

    def model(name):
        def fn(m, system, user, key):
            asked.append(m)
            raise RuntimeError(f"{name} {m} 404: gone")
        return fn
    monkeypatch.setattr(llm, "chain", lambda: [("gemini", "gemini-3.6-flash", model("gemini"), "k"), ("groq", "openai/gpt-oss-120b", model("groq"), "k"),
                                               ("gemini", "gemini-3.1-flash-lite", model("gemini"), "k")])
    monkeypatch.setattr(llm, "DEAD", {})
    monkeypatch.setattr(llm, "CLAUDE_FIRST", False)
    monkeypatch.setattr(llm, "DEADLINE", [None])
    with pytest.raises(RuntimeError):
        llm.ask_json("s", "u", light="check")
    assert asked == ["gemini-3.1-flash-lite", "gemini-3.6-flash"]
    monkeypatch.setattr(llm, "DEAD", {})
    asked.clear()
    with pytest.raises(RuntimeError):
        llm.ask_json("s", "u", light=True)
    assert asked == ["gemini-3.1-flash-lite", "openai/gpt-oss-120b", "gemini-3.6-flash"]
    assert 'llm.ask_json(CHECK, user, light="check")' in (ROOT / "research_free" / "run.py").read_text(encoding="utf-8")


def test_flash_lite_is_waited_for_a_minute_not_paid_for(monkeypatch):
    clock, slept, answers = [1000.0], [], ["429", "429", '{"a": 1}']

    def lite(m, system, user, key):
        a = answers.pop(0)
        if a == "429":
            raise RuntimeError(f"gemini {m} 429: quota exceeded, limit per minute")
        return a

    def groq(m, system, user, key):
        raise RuntimeError(f"groq {m} 413: Request too large")
    monkeypatch.setattr(llm.time, "time", lambda: clock[0])
    monkeypatch.setattr(llm.time, "sleep", lambda s: (slept.append(s), clock.__setitem__(0, clock[0] + s)))
    monkeypatch.setattr(llm, "chain", lambda: [("gemini", "gemini-3.1-flash-lite", lite, "k"), ("groq", "openai/gpt-oss-120b", groq, "k")])
    monkeypatch.setattr(llm, "DEAD", {})
    monkeypatch.setattr(llm, "_CALLS", {})
    monkeypatch.setattr(llm, "CLAUDE_FIRST", False)
    monkeypatch.setattr(llm, "DEADLINE", [None])
    assert llm.ask_json("s", "u")[0] == {"a": 1} and max(slept) <= llm.LITE_PAUSE + 1


def test_calls_to_flash_lite_are_spread_over_the_minute(monkeypatch):
    clock, slept = [5000.0], []
    monkeypatch.setattr(llm.time, "time", lambda: clock[0])
    monkeypatch.setattr(llm.time, "sleep", lambda s: (slept.append(s), clock.__setitem__(0, clock[0] + s)))
    monkeypatch.setattr(llm, "_CALLS", {})
    for _ in range(llm.LITE_PER_MIN):
        llm._slot("gemini-3.1-flash-lite")
    assert slept == []
    llm._slot("gemini-3.5-flash-lite")      # each model has its own minute
    assert slept == []
    llm._slot("gemini-3.1-flash-lite")
    assert slept == [60.0]


def test_a_draft_of_another_shape_is_put_right_or_asked_again():
    spec = {"hl1": "a", "slides": [{"title": "t"}]}
    d = run._shape([{"slides_spec": [dict(spec)], "caption": ["a", "b"], "reel_script": ["x.", "y."]}])
    assert d["slides_spec"] == spec and d["caption"] == "a\nb" and d["reel_script"] == "x. y."
    for bad in ([{"title": "t"}, {"title": "u"}], "text", {"hl1": "a", "slides": ["x", "y"]}):
        with pytest.raises(ValueError):
            run._shape({"slides_spec": bad})
    src = (ROOT / "research_free" / "run.py").read_text(encoding="utf-8")
    assert "autofix(_obj(" not in src and src.count("autofix(_shape(d)") == 3
