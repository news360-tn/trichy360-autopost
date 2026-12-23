"""owner 23 Dec (Coimbatore): on the cut day the posting-time fact check rewrote the town-led power-cut headline
'<town> பகுதியில் இன்று (date) மின்தடை' into '<district> மாவட்டம் பல பகுதிகளில் நாளைய மின்தடை' (the notice, written a day earlier, says
'tomorrow'). The code-built headline, cover line and opening sentence stay; the reel hook also reads the district-only form."""
import datetime
import json
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import allnews      # noqa: E402
import cuttown as T      # noqa: E402
import factgate as G      # noqa: E402
import llm      # noqa: E402
import run      # noqa: E402

TODAY = datetime.datetime.now(G.IST).date()
WHEN = f"இன்று ({G.MONTHS[TODAY.month - 1]} {TODAY.day})"
HEAD = f"கோவை வெங்கிட்டாபுரம் பகுதியில் {WHEN} மின்தடை: காலை 10 மணி முதல் மதியம் 3 மணி"
OPEN = f"கோவை வெங்கிட்டாபுரம் உட்பட 10 பகுதிகளில் {WHEN} மின்தடை."
BAD = "கோயம்புத்தூர் மாவட்டம் பல பகுதிகளில் நாளைய மின்தடை"
ART = {"title": "நாளைய மின்தடை: கோயம்புத்தூர்", "text": "வெங்கிட்டாபுரம், சிட்ரா பகுதிகளில் நாளை மின்தடை. " * 10,
       "published": f"{TODAY - datetime.timedelta(days=1)}T16:59:00+05:30"}
ROW = {"headline_ta": HEAD, "reel_script": OPEN + " வெங்கிட்டாபுரம், சிட்ரா.", "caption": "⚡ " + HEAD + "\nவெங்கிட்டாபுரம், சிட்ரா",
       "slides_spec": json.dumps({"v": 3, "hl1": f"கோவை வெங்கிட்டாபுரம் பகுதியில் {WHEN} மின்தடை", "hl2": "காலை 10 – மாலை 3"}, ensure_ascii=False),
       "source": "https://x/1", "published": ART["published"]}
REWRITTEN = {"tamil_headline": BAD, "reel_script": BAD + ". வெங்கிட்டாபுரம், சிட்ரா.", "caption": "⚡ " + BAD + "\nவெங்கிட்டாபுரம், சிட்ரா",
             "slides_spec": {"v": 3, "hl1": BAD, "hl2": "காலை 10 – மாலை 3"}}


def fixed(row):
    with mock.patch.object(allnews, "article_any", return_value=ART), mock.patch.object(llm, "ask_json", return_value=(REWRITTEN, "m")), \
            mock.patch.object(run, "factcheck", return_value=[]) as fc:
        return G.fix(row, ["the article says tomorrow, many areas"]), fc


def test_fact_fix_keeps_town_and_day_word():
    out, fc = fixed(ROW)
    assert out["headline_ta"] == HEAD
    assert json.loads(out["slides_spec"])["hl1"] == json.loads(ROW["slides_spec"])["hl1"]
    assert out["reel_script"].startswith(OPEN)
    assert out["caption"].split("\n")[0] == "⚡ " + HEAD
    assert fc.call_args[0][1]["text"].startswith("NOTE")


def test_fact_check_is_told_the_day():
    with mock.patch.object(allnews, "article_any", return_value=ART), mock.patch.object(run, "factcheck", return_value=[]) as fc, \
            mock.patch.dict("os.environ", {"GROQ_API_KEY": "x"}):
        assert G.check(ROW) == []
    assert fc.call_args[0][1]["text"].startswith("NOTE")


def test_wrong_date_or_district_headline_gets_no_protection():
    later = TODAY + datetime.timedelta(days=3)
    wrong = HEAD.replace(f"{G.MONTHS[TODAY.month - 1]} {TODAY.day}", f"{G.MONTHS[later.month - 1]} {later.day}")
    assert G.cut_note(dict(ROW, headline_ta=wrong), ART["title"], ART["text"]) == ""
    out, _ = fixed(dict(ROW, headline_ta=f"கோவை மாவட்டத்தில் {WHEN} மின்தடை"))
    assert out["headline_ta"] == BAD


def test_reel_hook_reads_the_district_only_form():
    assert T.district_lead(BAD) == "coimbatore"
    assert T.retitle(BAD, "வெங்கிட்டாபுரம் பகுதியில்") == "வெங்கிட்டாபுரம் பகுதியில் நாளை மின்தடை"
    assert T.district_lead(HEAD) == ""


def test_reel_hook_never_says_the_english_district_key():
    sys.path.insert(0, str(ROOT / "reel"))
    import reel4
    sents = [{"say": BAD + "."}, {"say": "வெங்கிட்டாபுரம், சின்னியம்பாளையம், மயில்பட்டி."}]
    hook = reel4.town_hook({"cat": "மின் தடை", "hook": [BAD, "காலை 10 – மாலை 3"]}, sents)
    assert hook[0].startswith("கோவை ") and "மாவட்டம்" not in hook[0]
    assert "coimbatore" not in hook[0] + sents[0]["say"]
