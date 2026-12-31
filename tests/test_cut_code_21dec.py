"""owner 21 Dec (Trichy 360, 20-21 Dec: 5 power-cut checks failed - 'NOT POSTED ... the writer failed (all free models failed ... claude: anthropic 400
Your credit balance is too low)'): a power cut never depends on an AI writer.
  * the AI writers fail / give no story -> the notice's story is written by CODE (research_free/cut_code.py) in the same run, with every area,
    the day and the time, and it files like any story;
  * a merged notice ('url1||url2') is opened by the writer's own path (it was 'could not open ... 404' and never written);
  * a power cut that did not post is tried again every 15 minutes while its cut day is not over - never on Hold, never dropped."""
import datetime
import json
import sys
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import allnews  # noqa: E402
import collect  # noqa: E402
import cut_code  # noqa: E402
import cut_template  # noqa: E402
import post  # noqa: E402

D = datetime.date
TODAY = D(2026, 12, 21)
AREAS = ["பொன்னுசங்கம்பட்டி", "மேலகொத்தம்பட்டி", "ஆலம்பட்டி", "சோழமாதேவி", "கல்லக்குடி"]
# two time windows and a place list no known-place list knows: the strict template refuses it, the code writer must not
ART = {"title": "திருச்சி மாவட்டத்தில் நாளை (22.12.2026) மின்தடை: பொன்னுசங்கம்பட்டி உட்பட பல பகுதிகள்", "published": "2026-12-21T18:00:00+05:30",
       "url": "https://example.test/a1",
       "text": "பராமரிப்பு பணி காரணமாக நாளை காலை 9 மணி முதல் மதியம் 2 மணி வரை " + ", ".join(AREAS) + " ஆகிய பகுதிகளில் மின்தடை ஏற்படும். "
               "காலை 9 மணி முதல் மதியம் 2 மணி வரை மற்ற இடங்களிலும், மாலை 3 மணி முதல் 5 மணி வரை வேறு இடங்களிலும் மின்தடை. பொதுமக்கள் ஒத்துழைக்க வேண்டும்."}
WRITER_DOWN = RuntimeError("all free models failed: no usable answer from the models; claude: anthropic 400 Your credit balance is too low")


class _FakeDT(datetime.datetime):
    """'now' is 21 Dec 2026 20:00 IST - the notice's cut day (22 Dec) stays ahead whenever the test runs"""

    @classmethod
    def now(cls, tz=None):
        base = datetime.datetime(2026, 12, 21, 20, 0, tzinfo=datetime.timezone(timedelta(hours=5, minutes=30)))
        return base.astimezone(tz) if tz else base.replace(tzinfo=None)


@pytest.fixture(autouse=True)
def clock(monkeypatch, request):
    if request.node.name.startswith("test_failed_power_cut") or request.node.name.startswith("test_other_news"):
        return      # the posting tests use the real clock (their cut day is tomorrow)
    monkeypatch.setattr(datetime, "datetime", _FakeDT)


def test_strict_template_refuses_but_lenient_reads_the_notice():
    with mock.patch.object(allnews, "places_in", lambda t: []):
        assert cut_template.build({}, ART, 3, TODAY)[0] is None      # two time windows: the held-notice template stays strict
        fixed, why = cut_template.build({}, ART, 3, TODAY, lenient=True)
    assert fixed, why
    assert "காலை 9 மணி முதல் மதியம் 2 மணி வரை" in fixed["caption"]
    for a in AREAS:
        assert a in fixed["caption"] and a in fixed["reel_script"]


def test_writer_failure_gives_a_code_story_with_every_area():
    with mock.patch.object(allnews, "places_in", lambda t: []):
        got = collect.cut_rescue(ART, WRITER_DOWN, "N", [])
    assert len(got) == 1
    d = got[0]["res"][0]
    assert got[0]["res"][1].startswith("notice (code writer, no AI text)")
    voice, cap = d["reel_script"], d["caption"]
    for a in AREAS:      # every area name is read AND shown
        assert a in voice and a in cap, a
    assert "22" in d["tamil_headline"] and "மின்தடை" in d["tamil_headline"]
    assert "காலை 9 மணி முதல் மதியம் 2 மணி வரை" in cap
    assert d["category"] == "மின் தடை" and d["slides_spec"]["slides"]
    shown = " ".join(" ".join(s["lines"]) for s in d["slides_spec"]["slides"])
    for a in AREAS:
        assert a in shown


def test_code_story_files_and_is_not_held():
    with mock.patch.object(allnews, "places_in", lambda t: []):
        res = collect.cut_rescue(ART, WRITER_DOWN, "N", [])[0]["res"]
        story, why = collect.file_story(dict(ART, manual=True), res, [], [], scenes=["A TNEB lineman at work."])
    assert story, why
    for a in AREAS:
        assert a in story["reel_script"]
    row = dict(story, headline_ta=story["tamil_headline"], headline_en=story["english_headline"], slides_spec=json.dumps(story["slides_spec"], ensure_ascii=False))
    assert "மின்" in row["headline_ta"]


def test_cut_complete_turns_a_failed_writer_into_the_code_story():
    with mock.patch.object(allnews, "places_in", lambda t: []):
        res = collect.cut_complete(ART, WRITER_DOWN, [], "N")
    assert isinstance(res, tuple) and "code writer" in res[1]
    assert all(a in res[0]["reel_script"] for a in AREAS)


def test_a_story_the_writer_gave_is_kept():
    ok = ({"tamil_headline": "x", "reel_script": "y", "caption": "z", "scenes": ["s"]}, "free-model draft", [], 1)
    assert not collect.failed_story(ok)
    assert collect.failed_story(WRITER_DOWN) and collect.failed_story(None) and collect.failed_story(("x",))
    with mock.patch.object(collect, "cut_rescue", side_effect=AssertionError("the code writer must not run")):
        assert collect.cut_complete({"title": "கல்வி செய்தி", "text": "மின்தடை இல்லை"}, ok, [], "N") is ok


def test_not_a_power_cut_is_not_written_by_code():
    assert collect.cut_rescue({"title": "பள்ளியில் ஆண்டு விழா", "text": "மாணவர்கள் பங்கேற்றனர். " * 10, "published": "2026-12-21", "url": "https://x/9"},
                              WRITER_DOWN, "N", []) == []


def test_merged_notice_is_opened_and_written_part_by_part():
    a2 = dict(ART, url="https://example.test/a2", title="மின்தடை நாளை (22.12.2026)",
              text="நாளை காலை 9 மணி முதல் மாலை 4 மணி வரை புதுப்பட்டி, வடக்குப்பட்டி, தெற்குப்பட்டி ஆகிய பகுதிகளில் மின்தடை.")
    pages = {"https://example.test/a1": ART, "https://example.test/a2": a2}
    with mock.patch.object(collect, "open_article", side_effect=lambda n: dict(pages[n["url"]])):
        merged = collect.open_merged({"url": "https://example.test/a1||https://example.test/a2", "alts": [], "title": "", "published": ""})
    assert merged["url"] == "https://example.test/a1" and len(merged["_parts"]) == 2 and merged["merged"] == ["https://example.test/a2"]
    with mock.patch.object(allnews, "places_in", lambda t: []):
        got = collect.cut_rescue(merged, WRITER_DOWN, "N", [])
    voices = " ".join(g["res"][0]["reel_script"] for g in got)
    for a in AREAS + ["புதுப்பட்டி", "வடக்குப்பட்டி", "தெற்குப்பட்டி"]:
        assert a in voices, a


def test_writer_path_opens_a_merged_link():
    src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
    body = src[src.index("    def prepare(n, area):"):]
    body = body[:body.index("    def next_item")]
    assert '"||" in str(n.get("url")' in body and "open_merged(n)" in body      # 21 Dec: 'url1||url2' was 'could not open ... 404'
    assert "cut_rescue(art, res, area" in body                                 # the code writer runs in the same run


# ---------------------------------------------------------------- posting: a failed power cut is tried again until its cut is over
def _post_env(monkeypatch):
    store, sent, paused = {}, [], []
    monkeypatch.setattr(post, "_tries_load", lambda: json.loads(json.dumps(store)))
    monkeypatch.setattr(post, "_tries_save", lambda d: (store.clear(), store.update(d)))
    monkeypatch.setattr(post, "ig_pause", lambda *a, **k: paused.append(k.get("minutes")))
    monkeypatch.setattr(post, "bridge_post", lambda action, body: sent.append(action) or {"ok": True})
    monkeypatch.setattr(post, "alert", lambda *a, **k: None)
    try:
        import errnote
        monkeypatch.setattr(errnote, "note", lambda *a, **k: None)
    except ImportError:      # not every page has poster/errnote.py
        pass
    return store, sent, paused


def _cut_row(days=1):
    day = datetime.datetime.now(post.IST).date() + timedelta(days=days)
    return {"row": 5, "story_id": "RN-PC1", "headline_ta": f"திருச்சி மாவட்டத்தில் நாளை ({day.day} டிசம்பர்) மின்தடை",
            "headline_en": f"Power cut on {day:%d %B %Y}", "published": datetime.datetime.now(post.IST).date().isoformat()}


def test_failed_power_cut_post_is_tried_again_every_10_minutes_never_held(monkeypatch):
    store, sent, paused = _post_env(monkeypatch)
    row = _cut_row()
    for i in range(len(post.RETRY_PLAN_MIN) + 6):
        post.report_failure(row, "reel", "container ERROR")
    assert "error" not in sent      # never on Hold while its day is ahead
    v = store["RN-PC1:reel"]
    until = datetime.datetime.fromisoformat(v["until"])
    minutes = (until - datetime.datetime.now(datetime.timezone.utc)).total_seconds() / 60
    assert 0 < minutes <= post.CUT_RETRY_MIN + 0.5      # owner 31 Dec: 15 minutes (was 1 hour, then 10 minutes)
    assert post.CUT_RETRY_MIN == 15


def test_other_news_keeps_its_one_hour_wait_and_hold(monkeypatch):
    store, sent, paused = _post_env(monkeypatch)
    row = {"row": 6, "story_id": "RN-N", "headline_ta": "புதிய பேருந்து நிலையம் திறப்பு", "headline_en": "New bus stand"}
    for _ in range(len(post.RETRY_PLAN_MIN)):
        post.report_failure(row, "reel", "container ERROR")
    until = datetime.datetime.fromisoformat(store["RN-N:reel"]["until"])
    assert (until - datetime.datetime.now(datetime.timezone.utc)).total_seconds() / 60 > 50
    for _ in range(3):
        post.report_failure(row, "reel", "container ERROR")
    assert sent.count("error") >= 3
