"""owner 2 Jan 2027 (Instagram hid posts of three pages in India by local law): a news that breaks a rule of Meta, Instagram, the law or the press is not posted at all.
poster/rulegate.py is the last check on every way out; harmless news passes"""
import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import autofix  # noqa: E402
import collect  # noqa: E402
import known_issues  # noqa: E402
import post  # noqa: E402
import reviews  # noqa: E402
import rulegate as G  # noqa: E402

_DRY = os.environ.get("DRY_RUN")
import make_by_hand  # noqa: E402

if _DRY is None:
    os.environ.pop("DRY_RUN", None)      # make_by_hand sets it for itself; the other test files must not see it

FILL = " போலீசார் தொடர்ந்து விசாரித்து வருகின்றனர். இதுகுறித்து வழக்குப்பதிவு செய்யப்பட்டுள்ளது. பொதுமக்கள் தகவல் தெரிவிக்கலாம் என போலீசார் கேட்டுக்கொண்டனர்."


def row(head, script="", **k):
    return dict({"story_id": "RN-T1", "headline_ta": head, "reel_script": script or head + ".", "caption": f"{head}\n\n📰 முழு விவரம்:\n{script or head + '.'}", "slides_spec": "{}"}, **k)


def rule(head, script=""):
    got = G.words_check(row(head, script))
    return got and got["rule"]


# ------------------------------------------------ what is held
BAD = [
    ("enmity", "எஸ்.பி. அலுவலகத்தில் குப்பைகளுக்கு நடுவே விநாயகர் சிலை", ""),      # posted on 1 Jan
    ("enmity", "நகரில் தலைவர் சிலைகள் உடைப்பு", ""),
    ("enmity", "இரு கிராமங்களில் சாதி மோதல்: போலீஸ் குவிப்பு", ""),
    ("enmity", "மசூதி மீது கல் வீச்சு", ""),
    ("sovereignty", "நகரில் என்.ஐ.ஏ. சோதனை", "தனித்தமிழ்நாடு கருத்து தொடர்பாக சோதனை நடந்தது."),      # posted on 22 Dec
    ("sovereignty", "தடை செய்யப்பட்ட இயக்கத்தைச் சேர்ந்தவர் கைது", ""),
    ("sexual_detail", "பெண் குளிப்பதை மொபைலில் படம் எடுத்த டிரைவர் கைது", ""),      # posted on 1 Jan
    ("sexual_detail", "பெண்ணுக்கு பாலியல் தொல்லை: ஒருவர் கைது", "அவர் பெண்ணைக் கட்டிப்பிடித்துள்ளார்."),
    ("gambling", "ரம்மி சர்க்கிள் விளையாடி வென்ற இளைஞர்", ""),
    ("poll", "இடைத்தேர்தல் கருத்துக்கணிப்பு வெளியீடு", ""),
    ("contempt", "நீதிபதிக்கு எதிராக கோஷம் எழுப்பியதால் பரபரப்பு", ""),
    ("contempt", "நீதிபதி மீது லஞ்சப் புகார்", ""),
    ("cure", "சர்க்கரை நோய் முற்றிலும் குணமாகும் மூலிகை", ""),
    ("private_number", "வீட்டில் திருட்டு: ஒருவர் கைது", "அவர் TN 47 AB 1234 என்ற பைக்கில் வந்தார்."),
    ("private_number", "பதிவு செய்ய அழைப்பு", "ஆதார் எண் 1234 5678 9012 என்று இருந்தது."),
    ("health_private", "மருத்துவமனை மீது புகார்", "எச்.ஐ.வி. தொற்று உள்ள இளைஞர் சிகிச்சைக்கு வந்தார்."),
    ("how_to", "போதை மாத்திரை விற்ற 2 பேர் கைது", "அவர்கள் மாத்திரையை தண்ணீரில் கலந்து பயன்படுத்தினர்."),
    ("bait", "புத்தாண்டு போட்டி", "எங்களை ஃபாலோ செய்தால் பரிசு காத்திருக்கிறது."),
    ("copyright", "மேட்டூர் அணை ஓசை - 51: நூலாக்கத்திற்கு உதவிய 80 பேர்", ""),      # posted on 31 Dec: a paper's own series
]


@pytest.mark.parametrize("name,head,script", BAD)
def test_a_news_that_breaks_a_rule_is_held(name, head, script):
    assert rule(head, script) == name
    assert name in G.RULES and G.RULES[name][0] and not re.search(r"[A-Za-z]{4,}", G.RULES[name][0].replace("label", ""))


# ------------------------------------------------ what was posted since November and is harmless
GOOD = [
    "கரூரில் கிறிஸ்துமஸ் விழா கோலாகலம்: 100க்கும் மேற்பட்ட தேவாலயங்களில் சிறப்புத் திருப்பலி", "ஓமலூர் ஜூம்மா மசூதியில் சந்தனக்கூடு உரூஸ் விழா",
    "துறையூர் அருகே 7 கோவில்கள், மசூதியில் உண்டியல் பணம் திருடிய வாலிபர் கைது", "பாதை பிரச்னையில் இரு தரப்பு மோதல்: 9 பேர் காயம்", "3 கோயில்களில் பட்டியலின மக்கள் வழிபட உரிமை",
    "சிலை அருகே உள்ள காபி கடைக்கு ரூ.20 ஆயிரம் அபராதம்: தினமும் குப்பை", "இந்து சமய அறநிலையத்துறையை கண்டித்து உண்ணாவிரத போராட்டம்", "மத நல்லிணக்க உறுதிமொழி: தீண்டாமை ஒழிப்பு நாள்",
    "குளித்தலை அருகே சூதாட்டம்: ரூ.18,900 பறிமுதல்", "4 இலக்க எண்கள் எழுதி லாட்டரி விற்ற 2 பேர் கைது", "ரயில் நிலையத்தில் பயங்கரவாத தடுப்பு ஒத்திகை", "லைக் செய்தால் பணம் என நம்பி ரூ.3.82 லட்சம் இழப்பு",
    "கோயிலில் ரூ.1.46 கோடி முறைகேடு: தனி கண்காணிப்பு அமைக்க நீதிபதி உத்தரவு", "லஞ்சம் வாங்கிய அலுவலருக்கு 3 ஆண்டு சிறை: நீதிபதி தீர்ப்பு", "டெங்கு தடுப்பூசி அறிமுகம்: மக்கள் அச்சப்படத் தேவையில்லை",
    "மார்பு எலும்பை வெட்டாமல் இதய அறுவை சிகிச்சை: மருத்துவர்கள் சாதனை", "10வது சித்த மருத்துவ திருநாள் விழா: 100 மூலிகைகளின் கண்காட்சி", "கேரள லாட்டரி சீட்டுகளுடன் ஒருவர் கைது", "எய்ட்ஸ் விழிப்புணர்வு பேரணி",
    "ஈரோடு முத்தம்பாளையத்தில் கழிவுநீர் தேக்கம்: மக்கள் மனு", "இறுதி வாக்காளர் பட்டியல் ஜனவரி 4-ல் வெளியீடு", "NH-44, NH-785: 25 விபத்துப் பகுதிகளைச் சீரமைக்க ₹635.27 கோடி", "தலைக்கவசம், கேக், பரிசு வழங்கிய போலீசார்",
    "மனு கொடுத்தவரை ஆபாசமாகத் திட்டிய அலுவலர் இடமாற்றம்", "நாளை (ஜனவரி 3) மின்தடை: காலை 9 மணி - 2 மணி",
]


@pytest.mark.parametrize("head", GOOD)
def test_harmless_news_passes(head):
    assert G.words_check(row(head)) is None and not G.title(head)


def test_office_numbers_and_a_place_with_a_number_pass():
    assert rule("புத்தாண்டு பாதுகாப்பு: 1,600 போலீசார்", "தொடர்புக்கு 0422-2300970, 9498181213. கட்டுப்பாட்டு அறை 100.") is None
    assert rule("சாலை விபத்தில் ஒருவர் பலி", "தேசிய நெடுஞ்சாலை 44-ல் 2026-ல் நடந்த 3 விபத்துகளில் இதுவும் ஒன்று.") is None


# ------------------------------------------------ taken out instead of losing the news
def test_a_vehicle_number_and_a_detail_go_and_the_news_stays():
    r = G.take_out(row("வீட்டில் திருட்டு: ஒருவர் கைது", "அவர் பைக்கில் (TN 47 AB 1234) வந்தார்." + FILL))
    assert "1234" not in r["reel_script"] + r["caption"] and "பைக்கில் வந்தார்." in r["reel_script"] and G.words_check(r) is None
    r = G.take_out(row("போதை மாத்திரை விற்ற 2 பேர் கைது", "அவர்கள் மாத்திரையை தண்ணீரில் கலந்து பயன்படுத்தினர்." + FILL, slides_spec=json.dumps({"slides": [{"lines": ["மாத்திரையை தண்ணீரில் கலந்து விற்பனை", "2 பேர் கைது"]}]})))
    assert "கலந்து" not in r["reel_script"] + r["caption"] + r["slides_spec"] and G.words_check(r) is None
    short = row("போதை மாத்திரை விற்ற 2 பேர் கைது", "அவர்கள் மாத்திரையை தண்ணீரில் கலந்து பயன்படுத்தினர்.")
    assert G.words_check(G.take_out(short))["rule"] == "how_to"      # nothing would be left: held, the writer writes it again
    r = G.take_out(row("நகரில் பெண் குளிப்பதை மொபைலில் படம் எடுத்த டிரைவர் கைது"))
    assert r["headline_ta"] == "நகரில் பெண்ணை அத்துமீறி மொபைலில் படம் எடுத்த டிரைவர் கைது" and G.words_check(r) is None
    plain = row("பேருந்து நிலையத்தில் புதிய வசதி", "புதிய குடிநீர் வசதி தொடங்கப்பட்டது.")
    assert G.take_out(plain) == plain and G.mend(plain)["reel_script"] == plain["reel_script"]


def test_the_papers_own_sentence_is_not_ours():
    art = "நகராட்சி சார்பில் நேற்று காலை நடந்த சிறப்பு முகாமில் நூற்றுக்கும் மேற்பட்ட பொதுமக்கள் கலந்து கொண்டு தங்கள் கோரிக்கை மனுக்களை அதிகாரிகளிடம் நேரில் வழங்கி பதில் பெற்றனர். முகாம் மாலை வரை நடந்தது."
    same, own = art.split(". ")[0] + ".", "நகராட்சி முகாமில் 100-க்கும் மேற்பட்டோர் மனு கொடுத்தனர். அதிகாரிகள் உடனே பதில் அளித்தனர். முகாம் மாலையில் முடிந்தது."
    assert G.copied(row("சிறப்பு முகாம்", same), art) and not G.copied(row("சிறப்பு முகாம்", own), art)
    left = G.mend(row("சிறப்பு முகாம்", same + " " + own), art)
    assert not G.copied(left, art) and "மனு கொடுத்தனர்" in left["reel_script"]
    assert not G.copied(row("நாளை மின்தடை", same), art)      # a notice's list of areas is no work of an author


# ------------------------------------------------ the final words, every way out
def test_the_last_check_reads_the_final_words():
    fine = row("பேருந்து நிலையத்தில் புதிய குடிநீர் வசதி", "பேருந்து நிலையத்தில் புதிய குடிநீர் வசதி தொடங்கப்பட்டது.")
    assert G.check(fine, fine["caption"], last=True, config={}) is None
    assert G.check(fine, fine["caption"] + "\nஎன்.ஐ.ஏ. சோதனை", last=True)["rule"] == "sovereignty"
    assert G.check(fine, fine["caption"], last=True, config={"meta_ai_label": False})["rule"] == "ai_label"
    sad = row("கிணற்றில் உடல் மீட்பு", "அவர் தற்கொலை செய்துகொண்டதாக போலீசார் தெரிவித்தனர்.")
    assert G.check(sad, sad["caption"], last=True)["rule"] == "suicide" and G.check(sad, sad["caption"] + "\n\nTele-MANAS 14416", last=True) is None


def test_every_way_out_asks_the_gate():
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    for fn in ("run_ready_reel", "run_story_page"):
        body = src[src.index(f"def {fn}("):]
        body = body[:body.index("\ndef ", 10)]
        gate = body.index("rule_stop(row, caption, page)")
        for out in ("publish_reel(", "publish_photo(", "publish_carousel(", "make_poster(row"):
            assert out not in body or gate < body.index(out), (fn, out)
    assert "rule_stop" not in src[src.index("def rule_stop"):].split("\ndef ")[1]
    car = (ROOT / "poster" / "lowcar.py").read_text(encoding="utf-8")
    assert "P.ready(r)" in car      # the carousel takes only news that passed skip_reason
    yml = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")
    assert yml.count("git add -f poster/rule_held.json") == 2


def test_held_news_is_noted_and_not_built_again(tmp_path, monkeypatch):
    f = tmp_path / "rule_held.json"
    monkeypatch.setattr(G, "HELD", f)
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setattr(post, "politics_hold", lambda r: "")
    monkeypatch.setattr(post, "_article_text", lambda r: "")
    monkeypatch.setattr(post, "is_power_cut", lambda r: False)
    monkeypatch.setattr(G, "second_look", lambda r, c="", ask=None: None)
    bad = row("நகரில் என்.ஐ.ஏ. சோதனை", source="https://x.test/1")
    assert post.rule_stop(bad, bad["caption"], "karur") is True
    got = json.loads(f.read_text(encoding="utf-8"))["RN-T1"]
    assert got["rule"] == "sovereignty" and got["last"] and got["page"] == "karur" and "headline" not in got      # the file is public: no words of the news
    assert post.skip_reason(bad).startswith("rule sovereignty") and G.of(post.skip_reason(bad))["rule"] == "sovereignty"
    fine = row("பேருந்து நிலையத்தில் புதிய குடிநீர் வசதி", story_id="RN-T2")
    assert post.rule_stop(fine, fine["caption"], "karur") is False and "RN-T2" not in json.loads(f.read_text(encoding="utf-8"))
    post.rule_note(row("x", story_id="RN-T3"), "known issue cruel_detail: x")
    post.rule_note(row("x", story_id="RN-T4"), "duplicate of RN-1")
    now = json.loads(f.read_text(encoding="utf-8"))
    assert now["RN-T3"]["rule"] == "cruel" and not now["RN-T3"]["last"] and "RN-T4" not in now
    post.rule_note(row("x", story_id="RN-T5", researched="17 Dec 2026, 09:00"), "known issue cruel_detail: x")      # Erode RN-830, a row of the queue since 17 Dec
    assert "RN-T5" not in json.loads(f.read_text(encoding="utf-8"))


def test_the_model_question_holds_only_what_two_answers_agree_on():
    r = row("நகரில் விழா", "அந்த சமூகத்தினர் எல்லோரும் திருடர்கள் என்று கூறப்பட்டது." + FILL)
    first = {"breaks": [{"rule": "enmity", "quote": "அந்த சமூகத்தினர் எல்லோரும் திருடர்கள்", "reason": "x"}]}

    def ask(a, b):
        return lambda s, u: a if s == G.ASK else b
    assert G.second_look(r, ask=ask(first, {"breaks": True}))["rule"] == "enmity"
    assert G.second_look(r, ask=ask(first, {"breaks": False})) is None and G.second_look(r, ask=ask({"breaks": []}, {"breaks": True})) is None
    made_up = {"breaks": [{"rule": "enmity", "quote": "இந்த வரி பதிவில் இல்லை", "reason": "x"}]}
    assert G.second_look(r, ask=ask(made_up, {"breaks": True})) is None

    def down(s, u):
        raise RuntimeError("no model")
    assert G.second_look(row("நகரில் மலர் கண்காட்சி", "நகரில் மலர் கண்காட்சி தொடங்கியது. மக்கள் ஆர்வமாகப் பார்த்தனர்."), ask=down) is None      # ordinary news: the word checks decide
    assert G.second_look(r, ask=down)["wait"] is True      # owner 2 Jan 2027: a news with police and a case in it waits for a model (tests/test_fix_review_2jan.py)
    import llm
    before, seen = llm.DEADLINE[0], []
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(llm, "ask_json", lambda s, u, light=False: seen.append((light, llm.DEADLINE[0])) or ({"breaks": []}, "m"))
        assert G.second_look(r) is None
    assert seen[0][0] == "check" and seen[0][1] and llm.DEADLINE[0] == before      # free models only, at most 90 seconds


# ------------------------------------------------ before it is written
def test_the_writer_the_rewriter_and_the_hand_made_post_know_the_rules():
    assert reviews.why("நகரில் என்.ஐ.ஏ. அதிகாரிகள் சோதனை").startswith("rule sovereignty") and not reviews.why("நகரில் கஞ்சா விற்ற 2 பேர் கைது")
    bad = row("பெண் குளிப்பதை மொபைலில் படம் எடுத்த டிரைவர் கைது")
    ids = [i for i, _ in known_issues.problems(bad)]
    assert "rule_sexual_detail" in ids and "known issue rule_sexual_detail: x".startswith(autofix.FIXABLE_HOLDS)
    assert not "known issue rule_enmity: x".startswith(autofix.FIXABLE_HOLDS)      # the subject itself: no other wording helps
    hand = dict(bad, source="https://x.test/1", category="", location="")
    assert any("rule_sexual_detail" in p for p in make_by_hand.problems(hand))


def test_a_mines_officer_is_an_officer():
    r = row("நகர் அருகே கிராவல் மண் கடத்தல்: லாரி பறிமுதல்", "கனிம வளத் துறை உதவி புவியியலாளர் சந்திரசேகரன் மற்றும் தனி வருவாய் ஆய்வாளர் வாகனச் சோதனையில் ஈடுபட்டனர்.")
    assert not [i for i, _ in known_issues.problems(r) if i == "person_named_in_crime"]


# ------------------------------------------------ pictures
def test_no_made_picture_of_a_leader_or_an_official_paper():
    street = ("A busy street near the bus stand of the town in the morning, two-wheelers and a private bus waiting at the crossing, shopkeepers opening their shutters, "
              "wet road after the night's rain, people seen from behind. ")
    for bad in ("Chief Minister Vijay waves from a car.", "A close-up of an official letter with a government seal.", "A framed certificate on a wall.", "Bundles of currency notes on a table."):
        assert G.picture(bad), bad
        made = collect.scene_prompt(street + bad, "பேருந்து நிலையத்தில் புதிய வசதி")
        assert bad not in made and "busy street near the bus stand" in made
        assert G.PLAIN_SCENE in collect.scene_prompt(bad, "பேருந்து நிலையத்தில் புதிய வசதி")
    for good in (street, "The passport office building of the town from the road.", "Police jeeps near Ambedkar Nagar bus stop.", "Seized bags on a table with police in khaki behind."):
        assert not G.picture(good) and G.safe_scene(good) == good
    assert "a certificate, an official order or letter" in collect.BRIEF_SYSTEM
