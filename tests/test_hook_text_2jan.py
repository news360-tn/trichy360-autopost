"""owner 2 Jan: the first screen of a news (research_free/hooktext.py) - the small place of the event, the whole matter in 5-6 words, how many
people, the matter of a meeting, no hype; asked once, free, never a held story and never a paid call. The cover picture's request: words only."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import collect  # noqa: E402
import hooktext  # noqa: E402
import llm  # noqa: E402
import mend  # noqa: E402
import run  # noqa: E402
import viral  # noqa: E402

RANK = {"சேலம்": 3, "ஓமலூர்": 2, "காடையாம்பட்டி": 1}


def news(head, hl1, hl2="போலீசார் விசாரணை", script=""):
    return {"tamil_headline": head, "reel_script": script or head + ".", "slides_spec": {"v": 3, "hl1": hl1, "hl2": hl2, "slides": []}}


def said(d, article):
    return " | ".join(hooktext.problems(d, article, RANK))


def test_the_small_place_of_the_event_is_asked_for():
    art = "ஓமலூர் அருகே லாரி மோதியதில் தொழிலாளி உயிரிழந்தார். போலீசார் விசாரிக்கின்றனர்."
    assert "ஓமலூர் அருகே" in said(news("சேலத்தில் லாரி மோதி தொழிலாளி பலி", "சேலத்தில் லாரி மோதி தொழிலாளி பலி"), art)
    assert said(news("ஓமலூர் அருகே லாரி மோதி தொழிலாளி பலி", "ஓமலூர் அருகே லாரி மோதி தொழிலாளி பலி"), art) == ""


def test_the_home_of_a_person_is_never_asked_for():
    art = "சேலம் பஸ் ஸ்டாண்டில் பைக் திருடிய வாலிபர் கைது செய்யப்பட்டார். ஓமலூர் அருகே உள்ள காடையாம்பட்டியைச் சேர்ந்த அவர் சிறையில் அடைக்கப்பட்டார்."
    assert hooktext.place_problem(news("சேலத்தில் பைக் திருடிய வாலிபர் கைது", "சேலத்தில் பைக் திருடிய வாலிபர் கைது"), art, RANK) == ""


@pytest.mark.parametrize("head", ["சேலத்தில் மாணவிக்கு பாலியல் தொல்லை: ஒருவர் கைது", "சேலத்தில் தொழிலாளி தற்கொலை"])
def test_a_sexual_offence_or_a_suicide_is_not_made_more_exact(head):
    art = head + ". ஓமலூர் அருகே சம்பவம் நடந்தது. 3 பேர் கைது செய்யப்பட்டனர்."
    assert said(news(head, "சேலத்தில் ஒருவர் கைது"), art) == ""


def test_hl1_holds_the_whole_matter():
    art = "ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயம் அடைந்தனர்."
    assert "only the subject" in said(news("ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயம்", "ஓமலூர் அருகே விபத்து"), art)
    assert said(news("ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயம்", "ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயம்"), art) == ""
    long = "காடையாம்பட்டி அருகே சொகுசு கார் விபத்து"      # first round after the push: long enough, but who was hurt stood only in hl2
    assert "only the subject" in said(news("காடையாம்பட்டி அருகே கார் விபத்து: 4 பேர் காயம்", long, "4 பேர் காயம்"), art)


def test_how_many_people_only_when_the_article_gives_it():
    d = news("ஓமலூர் அருகே லாரி மோதி விபத்து", "ஓமலூர் அருகே லாரி மோதி பஸ் கவிழ்ந்தது", "மருத்துவமனையில் சிகிச்சை")
    assert "7 பேர்" in said(d, "ஓமலூர் அருகே லாரி மோதி பஸ் கவிழ்ந்தது. இதில் 7 பேர் காயம் அடைந்தனர்.")
    assert said(d, "ஓமலூர் அருகே லாரி மோதி பஸ் கவிழ்ந்தது. பலர் காயம் அடைந்தனர்.") == ""


def test_the_matter_of_a_meeting_comes_first():
    art = "ஓமலூர் பேரூராட்சி கூட்டத்தில் 65 தீர்மானங்கள் நிறைவேற்றப்பட்டன. 800 தெருவிளக்குகள் எரியவில்லை என கவுன்சிலர்கள் புகார் கூறினர்."
    assert "meeting" in said(news("ஓமலூர் பேரூராட்சி கூட்டத்தில் 65 தீர்மானங்கள்", "ஓமலூர் பேரூராட்சியில் 65 தீர்மானங்கள்"), art)
    assert said(news("ஓமலூரில் 800 தெருவிளக்குகள் எரியவில்லை என புகார்", "ஓமலூரில் 800 தெருவிளக்குகள் எரியவில்லை"), art) == ""
    assert "meeting" not in said(news("ஓமலூரில் நாளை விவசாயிகள் குறைதீர் கூட்டம்", "ஓமலூரில் நாளை விவசாயிகள் குறைதீர் கூட்டம்"), art)      # a service
    assert "meeting" not in said(news("ஓமலூர் கோவிலில் அலைமோதிய பக்தர்கள் கூட்டம்", "ஓமலூர் கோவிலில் பக்தர்கள் கூட்டம்"), art)      # a crowd


def test_no_hype_and_no_question_bait():
    art = "ஓமலூர் அருகே லாரி மோதியதில் மின்கம்பம் சாய்ந்தது."
    assert "பரபரப்ப" in said(news("ஓமலூர் அருகே லாரி மோதி மின்கம்பம் சாய்ந்ததால் பரபரப்பு", "ஓமலூர் அருகே லாரி மோதி சாய்ந்த மின்கம்பம்"), art)
    assert "question" in said(news("ஓமலூரில் சிறப்பு பஸ்கள்: எந்தெந்த ஊர்களுக்கு?", "ஓமலூரில் இருந்து கூடுதல் சிறப்பு பஸ்கள்"), art)
    assert "question" not in said(news("ஓமலூர் பணி நியமனத்தில் முறைகேடு?", "ஓமலூர் பணி நியமனத்தில் முறைகேடு என புகார்"), art)      # says: not proved


def test_a_power_cut_is_left_alone_and_nothing_raises():
    assert said(news("சேலத்தில் நாளை மின்தடை", "ஓமலூர் மின்தடை"), "ஓமலூர் அருகே 3 பேர் கைது") == ""
    assert hooktext.problems(None, None) == [] and hooktext.problems({"slides_spec": "x"}, None) == []
    assert hooktext.picture(None, None) == ""


def test_the_remark_is_soft_everywhere():
    one = f"{hooktext.PREFIX} hl1 is only the subject"
    assert hooktext.PREFIX == viral.SCREEN_PREFIX == mend.SCREEN
    assert viral.hard([one, "x"]) == ["x"] and mend.serious([one]) == [] and mend.weight([one]) == (0, 0)
    assert hooktext.soft_only([one]) and not hooktext.soft_only([one, "x"]) and not hooktext.soft_only([])
    assert not run._better(("d", "m", ["a wrong fact"]), ("d", "m", [one], 1))      # a repair that brings a mistake is not taken


def loop(monkeypatch, answers, facts=()):
    """run.write with a short hl1 that no model puts right: (result, free calls, paid calls)"""
    free, paid, facts = [], [], list(facts)
    monkeypatch.setattr(run, "validate", lambda d, text, published=None: [])
    monkeypatch.setattr(run, "day_problems", lambda d, art: [])
    monkeypatch.setattr(run, "autofix", lambda d, published=None: d)
    monkeypatch.setattr(run, "_shape", lambda d: d)
    monkeypatch.setattr(run, "_norm", lambda d, key="": d)
    monkeypatch.setattr(run, "_day_of", lambda art: None)
    monkeypatch.setattr(run, "prompt", lambda art, today, errors=None: "write it")
    monkeypatch.setattr(run, "proofread", lambda best, art: best)
    monkeypatch.setattr(run, "hl1_finished", lambda best: best)
    monkeypatch.setattr(run, "factcheck", lambda d, art: facts.pop(0) if facts else [])
    monkeypatch.setattr(run.draftfix, "settle", lambda d, errs, art: errs)
    monkeypatch.setattr(run.time, "sleep", lambda s: None)
    monkeypatch.setattr(llm, "claude_available", lambda: True)
    monkeypatch.setattr(llm, "ask_claude", lambda *a, **k: paid.append(1) or ({}, "paid"))

    def ask(system, user, light=False):
        free.append(light)
        return answers[min(len(free), len(answers)) - 1], "free"
    monkeypatch.setattr(llm, "ask_json", ask)
    art = {"title": "ஓமலூர் அருகே பஸ் மோதி விபத்து", "text": "ஓமலூர் அருகே பஸ் மோதி மின்கம்பம் சாய்ந்தது.", "published": ""}
    return run.write(art, "2027-01-02"), free, paid


def test_one_free_try_then_the_news_goes_out(monkeypatch):
    d = news("ஓமலூர் அருகே பஸ் மோதி மின்கம்பம் சாய்ந்தது", "ஓமலூர் அருகே விபத்து")
    res, free, paid = loop(monkeypatch, [d, {"nothing": 1}])
    assert res[0]["slides_spec"]["hl1"] == "ஓமலூர் அருகே விபத்து" and not res[2]
    assert len(free) == 2 and not paid      # the draft and ONE repair


def test_the_repair_is_taken(monkeypatch):
    d = news("ஓமலூர் அருகே பஸ் மோதி மின்கம்பம் சாய்ந்தது", "ஓமலூர் அருகே விபத்து")
    good = {"slides_spec": {"v": 3, "hl1": "ஓமலூர் அருகே பஸ் மோதி சாய்ந்த மின்கம்பம்"}}
    res, free, paid = loop(monkeypatch, [d, good])
    assert res[0]["slides_spec"]["hl1"] == good["slides_spec"]["hl1"] and len(free) == 2 and not paid


SCENE = ("A long wide view of a village road with dark street lights in the evening, people walk home with small torches, coconut trees stand along the "
         "road, a tea shop with one lamp, two women carry water pots, the sky is deep blue, the concrete poles carry broken lamps, a dog sleeps near "
         "the wall, the road is wet after rain and the council street looks dark and empty in the late evening light with mud on both sides")


def test_the_cover_request_shows_the_matter_not_the_hall(monkeypatch):
    hall = "Council members are seated around a long table in the meeting hall about the dark street lights. " + SCENE
    d = dict(news("ஓமலூரில் 800 தெருவிளக்குகள் எரியவில்லை என புகார்", "ஓமலூரில் 800 தெருவிளக்குகள் எரியவில்லை"), english_headline="Street lights dark in council area")
    asked, paid = [], []
    monkeypatch.setattr(collect, "pictures_per_reel", lambda: 1)
    monkeypatch.setattr(llm, "claude_available", lambda: True)
    monkeypatch.setattr(llm, "ask_claude", lambda *a, **k: paid.append(1) or ({"scenes": [SCENE]}, "paid"))
    monkeypatch.setattr(llm, "ask_json", lambda s, u, **k: asked.append(u) or ({"scenes": [hall if len(asked) == 1 else SCENE]}, "free"))
    assert collect.image_scenes({"text": "x"}, d) == [SCENE]
    assert len(asked) == 2 and "never a meeting" in asked[1]

    def once(s, u, **k):
        asked.append(u)
        if len(asked) > 1:
            raise RuntimeError("no free model answered")
        return {"scenes": [hall]}, "free"
    asked.clear()
    monkeypatch.setattr(llm, "ask_json", once)
    assert collect.image_scenes({"text": "x"}, d) == [hall] and not paid      # the first answer stays: no paid call for the wording


def test_the_vehicle_of_the_news_is_in_the_cover_request():
    d = news("ஓமலூர் அருகே லாரி மோதி மின்கம்பம் சாய்ந்தது", "ஓமலூர் அருகே லாரி மோதி சாய்ந்த மின்கம்பம்")
    assert "the lorry" in hooktext.picture("A broken electric pole lies on a village road.", d)
    assert hooktext.picture("A lorry stands beside a broken electric pole.", d) == ""
    town = news("ஓமலூரில் புதிய குடிநீர் திட்டம் தொடக்கம்", "ஓமலூரில் புதிய குடிநீர் திட்டம் தொடக்கம்")
    assert "never a meeting" in hooktext.picture("Officials stand around a table in the town.", town)
    assert hooktext.picture("Police officers stand behind a wooden table with seized bottles.", town) == ""


def test_the_writer_is_told():
    rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
    assert rules.count("- FIRST SCREEN (owner 2 Jan") == 1 and "hl1 is 3-6 words" not in rules
    assert "officials at a table in a government hall" not in collect.BRIEF_SYSTEM and "stands LARGE in" in collect.BRIEF_SYSTEM


def test_the_first_sentence_ends_with_the_event():
    bad = news("ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயம்", "ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயம்", script="ஓமலூர் அருகே சாலை விபத்து ஏற்பட்டுள்ளது. 9 பேர் காயமடைந்தனர்.")
    good = news("ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயம்", "ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயம்", script="ஓமலூர் அருகே பஸ் மோதி 9 பேர் காயமடைந்தனர். விபத்து நேற்று ஏற்பட்டது.")
    assert "sentence 1" in said(bad, "x") and "sentence 1" not in said(good, "x")
    assert hooktext.soft_only([p for p in hooktext.problems(bad, "x", RANK) if "sentence 1" in p])      # soft: never a held news
