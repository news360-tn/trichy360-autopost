"""owner 2 Jan 2027, the check of the first day after the restart: a child that can be known, the house of the accused person, places given to news posting refuses, an advice article,
a deleted Instagram post asked for every 5 minutes, text faults, a public list with a link of a held news. Same file on all 7 pages; every person, village and street is invented."""
import datetime
import inspect
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import autofix  # noqa: E402
import collect  # noqa: E402
import crimehome  # noqa: E402
import known_issues  # noqa: E402
import norms  # noqa: E402
import pocso  # noqa: E402
import post  # noqa: E402
import reviews  # noqa: E402
import rulegate as G  # noqa: E402
import samenews  # noqa: E402
import tidy  # noqa: E402
import viral  # noqa: E402
import willpost  # noqa: E402

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
NOW = datetime.datetime(2027, 1, 2, 14, 0, tzinfo=IST)


def news(head, script, caption=None, cards=(), loc="", **k):
    spec = {"v": 3, "loc": loc, "slides": [{"lines": list(cards) or [head]}]}
    return dict({"story_id": "RN-T1", "headline_ta": head, "headline_en": "", "reel_script": script, "caption": caption if caption is not None else f"{head}\n\n📰 முழு விவரம்:\n{script}",
                 "slides_spec": json.dumps(spec, ensure_ascii=False), "category": "", "location": loc, "source": "", "published": "", "researched": "02 Jan 2027, 13:00"}, **k)


# ---------------------------------------------------------------- 1 a child that can be known, and no model that answers
CHILD = [
    ("பெரியபட்டியில் பிளஸ் 2 மாணவி மாயம்: போலீசார் தேடல்", "பெரியபட்டியைச் சேர்ந்த பழனியப்பன் மகள் வீட்டை விட்டுச் சென்றார். 17 வயது மாணவி மாயமானதாக அவரது தந்தை பழனியப்பன் போலீசில் புகார் அளித்தார்."),
    ("17 வயது சிறுவன் மாயம்: போலீசில் புகார்", "கூலித் தொழிலாளி மாரியப்பன் என்பவரின் மகன் 17 வயது சிறுவன் வீடு திரும்பவில்லை. போலீசார் விசாரிக்கின்றனர்."),
]


@pytest.mark.parametrize("head, script", CHILD)
def test_a_child_that_can_be_known_is_held_by_the_words_alone(head, script):
    assert pocso.child_known(head, script)
    why = pocso.problems({"tamil_headline": head, "reel_script": script, "caption": script, "slides_spec": "{}"})
    assert any("Child can be known" in w for w in why)
    assert G.of("held: " + "; ".join(why))["rule"] == "child"
    hold = post.news_hold(news(head, script, loc="நகரம்"))
    assert hold.startswith("held: Child") and "பழனியப்பன்" not in hold and "மாரியப்பன்" not in hold      # the log is public
    assert hold.startswith(autofix.FIXABLE_HOLDS)      # written again without it, not lost


@pytest.mark.parametrize("head, script", [
    ("நாமக்கல் அருகே பிளஸ் 2 மாணவி மாயம்", "நாமக்கல் அருகே 17 வயது மாணவி மாயமானார். பெற்றோர் அளித்த புகாரில் போலீசார் தேடி வருகின்றனர்."),
    ("மாநில போட்டியில் 12 வயது சிறுமி முதலிடம்", "பெரியபட்டி அரசுப் பள்ளியில் படிக்கும் 12 வயது சிறுமி மாநில ஓட்டப் போட்டியில் முதலிடம் பிடித்தார். அவரது தந்தை பழனியப்பன் மகிழ்ச்சி தெரிவித்தார்."),
    ("நகரில் 45 வயது விவசாயி மாயம்", "நகரில் 45 வயது விவசாயி மாயமானார். அவரது மகன் முருகன் புகார் அளித்தார்."),
])
def test_other_news_of_children_and_adults_pass(head, script):
    assert not pocso.child_known(head, script)


def _down(s, u):
    raise RuntimeError("no model")


def test_without_a_model_a_sensitive_news_waits_and_the_others_go_on(tmp_path):
    grave = news("நகரில் வாலிபர் கைது", "நகரில் பைக் திருடியதாக வாலிபரை போலீசார் கைது செய்தனர்.")
    assert G.second_look(grave, ask=_down) == dict(G.held("unread", "no model answered"), wait=True)
    assert G.second_look(news("நகரில் மலர் கண்காட்சி", "நகரில் மலர் கண்காட்சி தொடங்கியது. மக்கள் பார்வையிட்டனர்."), ask=_down) is None
    assert G.second_look(news("நகரில் நாளை மின்தடை", "நகரில் நாளை காலை 9 மணி முதல் மின்தடை. கைது என்ற ஊரிலும் மின்தடை."), ask=_down) is None
    f = tmp_path / "wait.json"
    assert G.tried_again("RN-1", NOW, f) is True and "waits" in G.waits("RN-1", NOW + datetime.timedelta(minutes=5), f)
    assert G.waits("RN-1", NOW + datetime.timedelta(minutes=G.WAIT_MIN + 1), f) == "" and G.waits("RN-2", NOW, f) == ""
    tries = 1
    while G.tried_again("RN-1", NOW + datetime.timedelta(minutes=21 * tries), f):
        tries += 1
    assert tries + 1 == G.WAIT_TRIES      # bounded: then it is held and the 4 PM mail tells it
    G.tried_again("RN-3", NOW, f)
    assert G.tried_again("RN-3", NOW + datetime.timedelta(hours=G.WAIT_HOURS, minutes=1), f) is False


def test_the_posting_run_goes_on_with_the_next_news(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "HELD", tmp_path / "held.json")
    monkeypatch.setattr(G, "WAIT", tmp_path / "wait.json")
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setattr(post, "is_power_cut", lambda r: False)
    monkeypatch.setattr(G, "second_look", lambda r, c="": dict(G.held("unread", "x"), wait=True))
    grave = news("நகரில் வாலிபர் கைது", "நகரில் பைக் திருடியதாக வாலிபரை போலீசார் கைது செய்தனர்.", source="https://x.test/1")
    assert post.rule_stop(grave, grave["caption"], "x") is True and not (tmp_path / "held.json").exists()      # waits, is not held
    assert post.skip_reason(grave).startswith("waits:")
    yml = (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")
    assert yml.count("git add -f poster/rule_wait.json") == 2


# ---------------------------------------------------------------- 2 the accused person's own house
GANJA = news("சத்தியமங்கலம் அருகே புதுப்பெரியூரில் வீட்டில் கஞ்சா செடி வளர்த்த தொழிலாளி கைது",
             "சத்தியமங்கலம் அருகே புதுப்பெரியூரில் வீட்டில் கஞ்சா செடி வளர்த்த கட்டடத் தொழிலாளி கைது செய்யப்பட்டுள்ளார். புதுப்பெரியூர் மாரியம்மன் கோவில் வீதியில் உள்ள ஒரு வீட்டில் 9 கஞ்சா செடிகள் வளர்க்கப்படுவதாக "
             "போலீசாருக்கு தகவல் கிடைத்தது. சத்தியமங்கலம் போலீசார் செடிகளைப் பறிமுதல் செய்தனர்.",
             "⚡ சத்தியமங்கலம் அருகே வீட்டில் கஞ்சா செடி வளர்த்த தொழிலாளி கைது\n📍 இடம்: புதுப்பெரியூர், சத்தியமங்கலம்\n\n📰 முழு விவரம்:\nபுதுப்பெரியூர் மாரியம்மன் கோவில் வீதியில் உள்ள வீட்டில் 9 செடிகள் பறிமுதல் செய்யப்பட்டன.\n\n"
             "📍 புதுப்பெரியூர், சத்தியமங்கலம் | 02 ஜனவரி 2027\n#புதுப்பெரியூர் #சத்தியமங்கலம்",
             ["புதுப்பெரியூரில் வீட்டில் கஞ்சா செடி", "9 செடிகள் பறிமுதல்"], "புதுப்பெரியூர், சத்தியமங்கலம்")
FAMILY = news("சங்ககிரி அருகே குடும்பத் தகராறு: தந்தையை கத்தியால் வெட்டிய மகன் மீது வழக்கு",
              "சங்ககிரி அருகே குடும்பத் தகராறில் தந்தையை கத்தியால் வெட்டிய மகன் மீது வழக்குப்பதிவு. மேட்டுப்பட்டி தனலட்சுமி நகரில் வெள்ளிக்கிழமை இந்தச் சம்பவம் நடந்தது. வீட்டில் இருந்த இயந்திரத்தை இயக்குவது தொடர்பாக வாக்குவாதம் ஏற்பட்டது.",
              "⚖️ சங்ககிரி அருகே தந்தையை வெட்டிய மகன் மீது வழக்கு\n📍 இடம்: மேட்டுப்பட்டி தனலட்சுமி நகர், சங்ககிரி\n\n📰 முழு விவரம்:\nமேட்டுப்பட்டி தனலட்சுமி நகரில் வசிக்கும் தொழிலாளிக்கும் மகனுக்கும் மோதல் ஏற்பட்டது.",
              ["மேட்டுப்பட்டி தனலட்சுமி நகரில் மோதல்"], "மேட்டுப்பட்டி, சங்ககிரி")


@pytest.mark.parametrize("story, gone, stays", [(GANJA, ("புதுப்பெரியூர", "மாரியம்மன்", "வீதி"), ("சத்தியமங்கலம் அருகே", "9 கஞ்சா செடிகள்", "சத்தியமங்கலம் போலீசார்")),
                                                (FAMILY, ("மேட்டுப்பட்டி", "தனலட்சுமி", "நகரில்"), ("சங்ககிரி அருகே", "வெள்ளிக்கிழமை", "இயந்திரத்தை"))])
def test_a_crime_in_the_accused_persons_own_house_tells_only_the_town(story, gone, stays):
    assert crimehome.told(known_issues.texts(story))
    assert any(i == "accused_own_house" for i, _ in known_issues.problems(story))
    assert G.check(story, story["caption"])["rule"] == "named"      # the gate holds it when nothing put it right
    out = known_issues.repair(story)
    everything = " ".join(str(out.get(k) or "") for k in ("headline_ta", "reel_script", "caption", "slides_spec", "location"))
    assert not [w for w in gone if w in everything], everything
    for w in stays:
        assert w in everything
    assert json.loads(out["slides_spec"])["loc"] == out["location"] == ("சத்தியமங்கலம்" if story is GANJA else "சங்ககிரி")
    assert not crimehome.told(known_issues.texts(out)) and "  " not in out["reel_script"]


NORMAL = [      # the place of the crime is not the home of the one who did it: village, street and landmark are told
    ("ஓமலூர் அருகே மேட்டுப்பட்டியில் வீட்டில் 5 பவுன் நகை திருட்டு", "ஓமலூர் அருகே மேட்டுப்பட்டி காமராஜர் நகரில் ஒரு வீட்டின் பூட்டை உடைத்து 5 பவுன் நகை திருடப்பட்டது."),
    ("கரூர் காந்திகிராமத்தில் மூதாட்டியிடம் செயின் பறிப்பு", "கரூர் காந்திகிராமம் 2வது தெருவில் நடந்து சென்ற மூதாட்டியிடம் 3 பவுன் செயின் பறிக்கப்பட்டது."),
    ("ஈரோடு பஸ் ஸ்டாண்ட் அருகே கஞ்சா விற்ற வாலிபர் கைது", "ஈரோடு பஸ் ஸ்டாண்ட் அருகே நின்று கஞ்சா விற்ற வாலிபரை போலீசார் கைது செய்தனர்."),
    ("பெருந்துறை அருகே ரோட்டில் மது விற்றவர் கைது", "பெருந்துறை அருகே பெரியபட்டி ரோட்டில் மது விற்ற ஒருவரை போலீசார் கைது செய்தனர்."),
    ("குளித்தலையில் பைக் திருட்டு: வாலிபர் கைது", "குளித்தலை காவிரி நகரில் வீட்டின் முன் நிறுத்தியிருந்த பைக் திருடப்பட்டது. வாலிபரை போலீசார் கைது செய்தனர்."),
    ("மேட்டூர் அருகே லாரியில் கடத்திய 2 டன் ரேஷன் அரிசி பறிமுதல்", "மேட்டூர் அருகே புதுப்பட்டி சோதனைச்சாவடியில் வாகன சோதனையில் லாரியில் கடத்திய 2 டன் ரேஷன் அரிசி பறிமுதல் செய்யப்பட்டது."),
    ("திருச்சி உறையூரில் தொழிலதிபர் வீட்டில் கொள்ளை", "திருச்சி உறையூர் சாலைரோட்டில் தொழிலதிபர் வீட்டில் 20 பவுன் நகை கொள்ளையடிக்கப்பட்டது."),
    ("கோவை சிங்காநல்லூரில் மருந்துக்கடையில் போதை மாத்திரை பறிமுதல்", "கோவை சிங்காநல்லூர் மெயின் ரோட்டில் உள்ள மருந்துக்கடையில் போதை மாத்திரைகள் பறிமுதல் செய்யப்பட்டன."),
    ("நாமக்கல் அருகே டீக்கடையில் குட்கா விற்றவர் கைது", "நாமக்கல் அருகே புதுச்சத்திரம் டீக்கடையில் குட்கா விற்ற ஒருவர் கைது செய்யப்பட்டார்."),
    ("துறையூர் அருகே கோவில் உண்டியல் உடைத்து திருட்டு", "துறையூர் அருகே பெரியபட்டி மாரியம்மன் கோவில் உண்டியலை உடைத்து பணம் திருடப்பட்டது."),
    ("பவானியில் நகைக்கடையில் 10 பவுன் மோசடி: 2 பேர் கைது", "பவானி மேட்டூர் ரோட்டில் உள்ள நகைக்கடையில் 10 பவுன் மோசடி செய்த 2 பேர் கைது."),
    ("லால்குடி அருகே வாலிபர் கொலை: 3 பேர் கைது", "லால்குடி அருகே ஆற்றங்கரையில் வாலிபர் கொலை செய்யப்பட்டார். 3 பேரை போலீசார் கைது செய்தனர்."),
    ("கோபியில் சீட்டாடிய 6 பேர் கைது", "கோபி அருகே பெரியபட்டி தென்னந்தோப்பில் பணம் வைத்து சீட்டாடிய 6 பேர் கைது."),
    ("ஆத்தூர் அருகே மணல் கடத்தல்: டிராக்டர் பறிமுதல்", "ஆத்தூர் அருகே வசிஷ்ட நதியில் மணல் கடத்திய டிராக்டர் பறிமுதல் செய்யப்பட்டது."),
    ("கரூர் அருகே பெட்ரோல் பங்கில் பணம் பறிப்பு", "கரூர் அருகே தோட்டக்குறிச்சி பெட்ரோல் பங்கில் கத்தியைக் காட்டி பணம் பறிக்கப்பட்டது."),
    ("பொள்ளாச்சியில் தம்பதியை தாக்கி நகை கொள்ளை", "பொள்ளாச்சி மகாலிங்கபுரம் 3வது தெருவில் தம்பதியைத் தாக்கி 8 பவுன் நகை கொள்ளையடிக்கப்பட்டது."),
    ("திருச்செங்கோடு அருகே ஆடு திருடிய 2 பேர் கைது", "திருச்செங்கோடு அருகே பெரியபட்டி கிராமத்தில் ஆடு திருடிய 2 பேரை பொதுமக்கள் பிடித்தனர்."),
    ("மணப்பாறையில் ஏ.டி.எம். உடைக்க முயற்சி", "மணப்பாறை திண்டுக்கல் சாலையில் உள்ள ஏ.டி.எம். மையத்தை உடைக்க முயன்ற வாலிபரை போலீசார் தேடுகின்றனர்."),
    ("சேலம் அருகே வேலைக்காரப் பெண் நகை திருட்டு: கைது", "சேலம் அழகாபுரம் பகுதியில் டாக்டர் வீட்டில் நகை திருடிய வேலைக்காரப் பெண்ணை போலீசார் கைது செய்தனர்."),
    ("அந்தியூர் சந்தையில் கள்ள நோட்டு மாற்றியவர் கைது", "அந்தியூர் வாரச்சந்தையில் கள்ள நோட்டு மாற்ற முயன்ற ஒருவரை வியாபாரிகள் பிடித்தனர்."),
    ("அரவக்குறிச்சி அருகே பஸ்சில் பெண்ணிடம் பணம் திருட்டு", "அரவக்குறிச்சி அருகே பள்ளப்பட்டி பஸ் நிறுத்தத்தில் பெண்ணிடம் பணம் திருடப்பட்டது."),
]


def test_every_other_place_of_a_crime_stays_in_full():
    assert len(NORMAL) >= 20
    for head, script in NORMAL:
        s = news(head, script)
        assert crimehome.repair(s) is s and not crimehome.told(known_issues.texts(s)), head


# ---------------------------------------------------------------- 3 a place only for what posting takes
def _story(**k):
    return dict({"tamil_headline": "சாலையோரப் பூங்காவில் புதிய நடைபாதை திறப்பு", "english_headline": "", "category": "Civic", "location": "நகரம்", "reel_script": "பூங்காவில் புதிய நடைபாதை திறக்கப்பட்டது. மக்கள் மகிழ்ச்சி அடைந்தனர்.",
                 "caption": "பூங்காவில் புதிய நடைபாதை", "slides_spec": {"v": 3, "slides": []}, "source": "https://x.test/1", "published": "2027-01-02T08:00:00+05:30", "verification": "DRAFT (x) - fact-check: no problems found", "note": ""}, **k)


def test_posting_is_asked_before_the_place_is_given(monkeypatch):
    seen = []
    monkeypatch.setattr(post, "told_before", lambda row, rows=None: "")
    monkeypatch.setattr(post, "skip_reason", lambda row: seen.append((row, list(post.ALL_ROWS))) or "not this district's news (the headline names another district / town)")
    before = post.ALL_ROWS
    recent = [{"story_id": "RN-8", "headline_ta": "வேறு செய்தி", "post_status": "posted", "researched": "02 Jan 2027, 09:00"}]
    assert willpost.refused(_story(), recent, NOW).startswith("not postable: not this district's news")
    assert seen[0][1] == recent and post.ALL_ROWS is before and seen[0][0]["headline_ta"].startswith("சாலையோரப்")
    monkeypatch.setattr(post, "skip_reason", lambda row: "held: location is only the district - the town from the article is missing")
    assert willpost.refused(_story(), recent, NOW) == ""      # the repair step finds the town (Karur RN-923, Trichy RN-820 were posted so)
    monkeypatch.setattr(post, "skip_reason", lambda row: "known issue rule_sexual_detail: words")
    assert willpost.refused(_story(), [], NOW) in ("", "not postable: held: a rule that protects a person")      # no words of it in the public files
    monkeypatch.setattr(post, "skip_reason", lambda row: 1 / 0)
    assert willpost.refused(_story(), [], NOW) == ""      # a fault of the check refuses nothing
    monkeypatch.setattr(post, "skip_reason", lambda row: "stale: old")
    assert willpost.refused(_story(tamil_headline="நகரில் நாளை மின்தடை"), [], NOW) == "" and willpost.refused(_story(), [], NOW) == "stale: old"


def test_the_same_event_is_looked_for_in_the_queue_too(monkeypatch):
    monkeypatch.setattr(post, "skip_reason", lambda row: "")
    monkeypatch.setattr(post, "script_of", lambda o: o.get("reel_script") or "")
    kept = {"k": "attempt_murder", "p": ["ஊர்"], "f": ["abcd1234"]}
    monkeypatch.setattr(samenews, "event", lambda t, text="", url="": {"t": t, "e": dict(kept) if "தந்தையை" in t else {}})
    one = dict(story_id="RN-5", headline_ta="தந்தையை வெட்டிய மகன் மீது வழக்கு", researched="02 Jan 2027, 12:00", source="https://a.test/1")
    new = _story(tamil_headline="இயந்திர சத்தத்தால் தகராறு: தந்தையை வெட்டிய மகனுக்கு வலை", source="https://b.test/2")
    assert "RN-5" in willpost.refused(new, [dict(one, post_status="Images ready")], NOW)
    assert willpost.refused(new, [dict(one, post_status="Images ready", researched="28 Dec 2026, 12:00")], NOW) == ""      # not of the last two days
    assert willpost.refused(new, [dict(one, post_status="Expired")], NOW) == ""      # never posted: the new report may take its place


def test_a_family_crime_told_by_two_papers_is_one_event():
    a, b = ({"t": t, "e": dict({"k": "attempt_murder", "p": ["சங்ககிரி"]}, r=samenews._pair(t))} for t in ("குடும்பத் தகராறு: தந்தையை வெட்டிய மகன் மீது வழக்கு", "துணி நாடா இயந்திர சத்தத்தால் தகராறு தந்தையை வெட்டிய மகனுக்கு வலை"))
    assert a["e"]["r"] == "father<son" and samenews.same(a, b) == "the same place and family"
    b["e"]["p"] = ["ஓமலூர்"]
    assert samenews.same(a, b) == ""
    assert samenews._pair("மனைவியை தாக்கிய கணவர் கைது") == "wife<husband" and samenews._pair("நகரில் வாலிபர் கைது") == ""


def test_a_refused_news_makes_room_for_the_next_one():
    src = inspect.getsource(collect.main)
    i, j = src.index("willpost.refused("), src.index('n["status"] = "not filed: " + why')
    assert i < j and "next_item()" in src
    st = {}
    assert collect.refusal_verdict("not postable: x", st) == "" and collect.refusal_verdict("not postable: x", st)
    assert collect.refusal_verdict("duplicate: the same event as RN-5", {}) == "dup"
    assert "willpost.elsewhere(" in inspect.getsource(collect._body_district)


def test_a_report_from_another_districts_town_is_not_written():
    url = "https://www.dinamalar.com/news/x/y/1"
    far = "ராமேஸ்வரம்: ராமேஸ்வரத்தில், பைக் திருட முயன்றவரை போலீசார் கைது செய்தனர். ராமநாதபுரம் மாவட்டம் முழுவதும் சோதனை நடக்கிறது."
    assert willpost.elsewhere(url, "பைக் திருட முயன்றவர் கைது", far)
    assert willpost.elsewhere(url, "நகரில் மின்தடை", far) == "" and willpost.elsewhere(url, "பைக் திருட முயன்றவர் கைது", "பைக் திருட முயன்றவரை போலீசார் கைது செய்தனர்.") == ""


def test_the_pick_compares_with_the_queue(monkeypatch):
    pick = pytest.importorskip("pick")
    monkeypatch.setattr(samenews, "posted", lambda *a, **k: [])
    monkeypatch.setattr(samenews, "event", lambda t, text="", url="": {"t": t, "e": {"k": "theft", "f": ["abcd1234"]}})
    rows = [dict(story_id="RN-5", headline_ta="நகரில் திருட்டு", post_status="Images ready", researched="02 Jan 2027, 12:00")]
    monkeypatch.setattr(pick, "recent_rows", lambda: rows)
    items = [{"id": "a", "title": "திருடியவர் சிக்கினார்", "event": {"k": "theft", "f": ["abcd1234"]}}, {"id": "b", "title": "பூங்கா திறப்பு", "event": {"k": "", "p": ["x"]}}]
    keep, out = pick.one_event_once(items, {"pool": {}, "rounds": {}}, NOW)
    assert [x["id"] for x in keep] == ["b"] and "RN-5" in out[0][1]
    monkeypatch.setattr(pick, "recent_rows", lambda: 1 / 0)
    assert len(pick.one_event_once(items, {"pool": {}, "rounds": {}}, NOW)[0]) == 2      # the queue could not be read: the round goes on


# ---------------------------------------------------------------- 4 advice is no news
DAMP = ("வீட்டுச் சுவர் ஈரமாவது பலரும் சந்திக்கும் பிரச்னையாக இருக்கும். சுவரின் அடிப்பகுதியில் ஈரத்தடுப்பு அமைப்பது அவசியம். வெளிப்புற விரிசல்களைச் சரிசெய்ய வேண்டும். குழாய்களில் கசிவு உள்ளதா என பரிசோதனை செய்யலாம். "
        "அறைகளில் போதிய காற்றோட்டம் இருக்க வேண்டும். மொட்டை மாடியில் நீர் தேங்காமல் பார்த்துக்கொள்வது நல்லது. பெயின்ட் அடிப்பதற்கு முன் சுவர் காய வேண்டும்.")


@pytest.mark.parametrize("title, text", [("வீட்டுச் சுவர்களில் ஈரப்பதம், பூஞ்சை தொல்லையா? நிரந்தரத் தீர்வு காண பொறியாளர் ஆலோசனை", ""), ("அடித்தளத்தில் ஈரத்தடுப்பு அவசியம் தவறினால் கருப்பு பூஞ்சை படரும்", DAMP),
                                         ("சுவையான ஆப்பிள் அல்வா தயாரிப்பது எப்படி?", ""), ("காலையில் எழுந்ததும் கவனிக்க வேண்டிய 7 அறிகுறிகள்", ""), ("பயணம் பற்றி | ஊர் ஓசை - 51", ""),
                                         ("வீடு, கட்டடங்களின் அசல் மதிப்பை கணக்கிடுவது எப்படி?: பொறியாளர்கள் விளக்கம்", "")])
def test_an_advice_article_is_not_news(title, text):
    why = reviews.why(title, "https://x.test/1", text)
    assert why.startswith("feature / ")      # pick.check_article drops what begins so


@pytest.mark.parametrize("title, text", [
    ("நாமக்கல்லில் தனியார் வேலைவாய்ப்பு முகாம்: விண்ணப்பிப்பது எப்படி?", ""), ("முதியோர் உதவித்தொகைக்கு விண்ணப்பிக்க வேண்டிய வழிமுறைகள்: கலெக்டர் அறிவிப்பு", DAMP),
    ("வாக்காளர் பட்டியலில் பெயர் சேர்ப்பது எப்படி?", ""), ("கனமழை எச்சரிக்கை: பொதுமக்கள் கவனிக்க வேண்டிய 5 விஷயங்கள்", ""), ("தென்னையில் பூச்சித் தாக்குதல்: விவசாயிகளுக்கு தோட்டக்கலைத்துறை ஆலோசனை", DAMP),
    ("கோவையில் வீடு கட்ட இலவச ஆலோசனை: இன்று கண்காட்சி", ""), ("பனியால் விபத்து: வாகன ஓட்டிகளுக்கு போலீசார் ஆலோசனை", ""),
    ("பூங்கா சீரமைப்பு பணி தொடக்கம்", "நேற்று பணி தொடங்கியது. அதிகாரிகள் பார்வையிட்டனர். ஒரு மாதத்தில் பணி முடியும். மக்கள் மாற்று வழியில் செல்ல வேண்டும். குப்பை கொட்டக் கூடாது. நடைபாதை அகலமாக இருக்கும்."),
])
def test_jobs_schemes_and_public_notices_stay_news(title, text):
    assert reviews.why(title, "https://x.test/1", text) == ""


# ---------------------------------------------------------------- 5 a deleted Instagram post is asked for once
def test_a_deleted_instagram_post_is_noted_once_and_never_asked_again(tmp_path, monkeypatch):
    import facebook
    page = next(iter(post.LABEL))
    monkeypatch.setattr(facebook, "STATE", tmp_path)
    monkeypatch.setattr(facebook, "creds", lambda p: ("1", "t") if p == page else None)
    monkeypatch.setattr(facebook, "gate", lambda *a, **k: "")
    monkeypatch.setattr(facebook, "views_due", lambda p: [], raising=False)
    monkeypatch.setattr(post, "DRY", False)
    monkeypatch.setattr(post, "quiet_now", lambda: False)
    monkeypatch.setattr(post, "bridge_get", lambda *a, **k: {"token": "t"})
    calls = []

    def ig(method, path, token, **k):
        calls.append(path)
        raise RuntimeError(f"Instagram {path}: {{'message': \"Unsupported get request. Object with ID '{path}' does not exist, cannot be loaded due to missing permissions, or does not support this operation\", 'code': 100, 'error_subcode': 33}}")
    monkeypatch.setattr(post, "ig", ig)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    monkeypatch.setattr(facebook, "next_waiting", lambda p, exclude=(): next((d for d in [json.loads(f.read_text(encoding="utf-8")) for f in tmp_path.glob("*.json")] if d["status"] == "waiting" and d["story"] not in exclude), None))
    facebook._save(page, "RN-1", "reel", dict(status="waiting", ig_media="99", caption="x", waiting_since=now, rank={}))
    for _ in range(4):
        post.facebook_catchup()
    got = json.loads(next(tmp_path.glob("*RN-1*")).read_text(encoding="utf-8"))
    assert calls == ["99"] and got["status"] == "skipped" and "gone" in got["why"]


def test_another_read_error_is_a_try_and_ends(tmp_path, monkeypatch):
    assert post.IG_GONE.search("{'code': 100, 'error_subcode': 33}") and not post.IG_GONE.search("{'code': 190, 'error_subcode': 463}") and not post.IG_GONE.search("read timed out")
    src = inspect.getsource(post.facebook_catchup)
    assert src.index("ig_gone(") < src.index('d["tries"] = int(d.get("tries", 0)) + 1')
    assert "ig_gone(" in inspect.getsource(post.fb_judge_views)


# ---------------------------------------------------------------- 6 faults of the finished text
def test_the_times_stay_under_their_label():
    cap = ("🚆 சிறப்பு ரயில் இயக்கம்\n🗓️ நாள்: ஜனவரி 3\n🕘 நேரம் (எழும்பூர் - மதுரை):\nபுறப்பாடு: காலை 5:30 மணி\nவருகை: பகல் 11:50 மணி\n🕘 நேரம் (மதுரை - எழும்பூர்):\nபுறப்பாடு: மாலை 4:00 மணி\n\n📰 முழு விவரம்:\nசிறப்பு ரயில் இயக்கப்படுகிறது.\n"
           "📍 நகரம் | 2 ஜனவரி 2027\n#News")
    out = viral.caption(cap, "ரயில் பயணம் திட்டமிட்டுள்ள உங்கள் குடும்பத்தினருக்கு இந்த தகவலை அனுப்புங்கள்.")
    lines = out.split("\n")
    i = lines.index("🕘 நேரம் (எழும்பூர் - மதுரை):")
    assert lines[i + 1:i + 3] == ["புறப்பாடு: காலை 5:30 மணி", "வருகை: பகல் 11:50 மணி"] and lines[i + 4] == "புறப்பாடு: மாலை 4:00 மணி"
    assert viral.caption(out, "ரயில் பயணம் திட்டமிட்டுள்ள உங்கள் குடும்பத்தினருக்கு இந்த தகவலை அனுப்புங்கள்.") == out


def test_a_train_has_no_road():
    train = {"tamil_headline": "நகரில் நின்று செல்லும் வந்தே பாரத் சிறப்பு ரயில்: நாளை இயக்கம்", "reel_script": "சிறப்பு ரயில் நாளை இயக்கப்படுகிறது."}
    assert viral.topic(train) == "train" and "சாலை" not in viral.send_line(train) and set(viral.SEND) >= {t[0] for t in viral.TOPICS}
    assert viral.topic({"tamil_headline": "நகரில் சாலை விபத்து: பைக் மோதி ஒருவர் காயம்"}) == "accident" and viral.topic({"tamil_headline": "நகரில் போக்குவரத்து மாற்றம்: மாற்றுப்பாதை அறிவிப்பு"}) == "traffic"


def test_empty_fields_second_sentences_and_a_wrong_send_line_go_and_the_news_stays():
    s = news("நின்று செல்லும் சிறப்பு ரயில்: நாளை இயக்கம்", "நாளை சிறப்பு ரயில் இயக்கப்படுகிறது. இந்த ரயில் மூன்று ஊர்களில் நிற்கும். முன்பதிவு இன்று தொடங்கியது. தினமும் அந்தச் சாலையில் பயணிப்பவர்களுக்கு இதை முன்கூட்டியே அனுப்புங்கள்.",
             "🚆 சிறப்பு ரயில்\n🕘 நேரம் (காலை):\n🕘 நேரம் (மாலை):\n📢 தினமும் அந்தச் சாலையில் பயணிப்பவர்களுக்கு இதை முன்கூட்டியே அனுப்புங்கள்.\n\n📰 முழு விவரம்:\nநாளை ரயில் இயக்கப்படுகிறது.\n\n📍 நகரம்")
    assert tidy.told(known_issues.texts(s))
    out = known_issues.repair(s)
    assert "நேரம்" not in out["caption"] and "சாலையில்" not in out["caption"] + out["reel_script"] and "📰 முழு விவரம்:" in out["caption"] and "முன்பதிவு இன்று" in out["reel_script"]
    assert not tidy.told(known_issues.texts(out))
    s = news("அனுமதியின்றி மது விற்பனை: 5 பேர் கைது", "அனுமதியின்றி மது விற்ற 5 பேர் கைது செய்யப்பட்டனர். போலீசாருக்குத் தகவல் கிடைத்தது. 5 பேர் கைது செய்யப்பட்டனர். 53 பாட்டில்கள் பறிமுதல் செய்யப்பட்டன.")
    assert tidy.repair(s)["reel_script"].count("5 பேர் கைது செய்யப்பட்டனர்") == 1
    road = news("நகரில் சாலை விபத்து: பைக் மோதி ஒருவர் காயம்", "நகரில் பைக் மோதி ஒருவர் காயமடைந்தார். போலீசார் விசாரிக்கின்றனர். தினமும் அந்தச் சாலையில் பயணிப்பவர்களுக்கு, கவனமாக இருக்க இதை அனுப்புங்கள்.")
    assert tidy.repair(road) is road
    cut = news("நகரில் நாளை மின்தடை", "நகரில் நாளை மின்தடை. காந்தி நகர் பகுதியில் மின்தடை. காந்தி நகர் பகுதியில் மின்தடை.", "📍 பகுதிகள்:\n\nகாந்தி நகர்")
    assert tidy.repair(cut) is cut      # a power cut has its own checks
    plain = news("கோவையில் போட்டி", "எஸ்.எஸ்.வி.எம். பள்ளியில் போட்டி நடந்தது. எஸ்.எஸ்.வி.எம். மாணவர்கள் வென்றனர். பரிசு வழங்கப்பட்டது. பெற்றோர் பாராட்டினர்.")
    assert tidy.repair(plain) is plain


def test_the_state_of_a_body_is_not_told_and_the_news_stays():
    s = news("நகர் அருகே ஆற்றில் முதியவர் சடலம் மீட்பு", "நகர் அருகே ஆற்றில் முதியவர் சடலம் மீட்கப்பட்டது. லுங்கி அணிந்திருந்த அந்த முதியவர் உடல் அழுகிய நிலையில் காணப்பட்டார். போலீசார் விசாரித்து வருகின்றனர்.",
             cards=["ஆற்றில் சடலம் மீட்பு", "உடல் அழுகிய நிலையில் இருந்தது", "போலீசார் விசாரணை"])
    assert norms.gore(known_issues.texts(s))
    out = known_issues.repair(s)
    assert "அழுகிய" not in json.dumps(out, ensure_ascii=False) and "உயிரிழந்த நிலையில் காணப்பட்டார்" in out["reel_script"]
    assert json.loads(out["slides_spec"])["slides"][0]["lines"] == ["ஆற்றில் சடலம் மீட்பு", "போலீசார் விசாரணை"] and not norms.gore(known_issues.texts(out))
    egg = news("சத்துணவில் அழுகிய முட்டை: பெற்றோர் புகார்", "சத்துணவில் 4 முட்டைகள் அழுகிய நிலையில் இருந்தன. உடனே மாற்றப்பட்டன. உயிரிழப்பு இல்லை.")
    assert norms.repair(egg)["reel_script"] == egg["reel_script"] and not norms.gore(known_issues.texts(egg))


# ---------------------------------------------------------------- 7 the public list of held news
def test_the_public_list_has_no_link_of_a_protected_news(tmp_path):
    f = tmp_path / "held.json"
    url = "https://www.example.test/news/a-missing-child/123"
    G.note(news(CHILD[0][0], CHILD[0][1], source=url), "x", G.held("child"), last=True, now=NOW, path=f)
    G.note(news("நகரில் 15 வயது சிறுமிக்கு பாலியல் தொந்தரவு", "x", source=url + "4", story_id="RN-T2"), "x", G.held("cruel"), last=True, now=NOW, path=f)
    G.note(news("நகரில் மோதல்", "x", source=url + "5", story_id="RN-T3"), "x", G.held("enmity"), last=True, now=NOW, path=f)
    got = json.loads(f.read_text(encoding="utf-8"))
    assert set(got["RN-T1"]) == {"page", "day", "at", "rule", "mark", "last"} and got["RN-T1"]["mark"] == G.mark(url) and "source" not in got["RN-T2"]
    assert got["RN-T3"]["source"] == url + "5" and "example.test" not in json.dumps([got["RN-T1"], got["RN-T2"]])


def test_an_older_entry_loses_its_link_with_the_next_one(tmp_path):
    f = tmp_path / "held.json"
    f.write_text(json.dumps({"RN-1": {"page": "x", "day": "2027-01-02", "at": "12:49", "rule": "child", "source": "https://www.example.test/1", "last": True},
                             "RN-2": {"page": "x", "day": "2027-01-02", "at": "12:50", "rule": "enmity", "source": "https://www.example.test/2", "last": True}}), encoding="utf-8")
    G.note(news("நகரில் மோதல்", "x", source="https://www.example.test/3", story_id="RN-3"), "x", G.held("enmity"), last=True, now=NOW, path=f)
    got = json.loads(f.read_text(encoding="utf-8"))
    assert got["RN-1"]["mark"] == G.mark("https://www.example.test/1") and "source" not in got["RN-1"] and got["RN-2"]["source"]


def test_the_log_of_the_round_shows_no_headline_of_a_protected_news():
    assert G.personal("skipped RN-1: held: Child can be known: x") and G.personal("skipped RN-1: rule child: held on its final words") and not G.personal("skipped RN-1: duplicate of RN-2")
    pick = pytest.importorskip("pick")
    src = inspect.getsource(pick.cmd_verify)
    assert src.index("_personal(v)") < src.index("SKIPPED {k}: {v[:160]}")


def test_the_mail_still_names_the_news(monkeypatch):
    if not (ROOT / "poster" / "evening.py").exists():
        pytest.skip("the 4 PM mail is made in one repository")
    import evening
    url = "https://www.example.test/news/a-missing-child/123"
    until = datetime.datetime(2027, 1, 2, 16, 0, tzinfo=IST)
    held = {"RN-T1": {"page": "erode", "day": "2027-01-02", "at": "12:49", "rule": "child", "mark": G.mark(url), "last": True}}
    monkeypatch.setattr(evening, "_json", lambda repo, path, other: held if path.endswith("rule_held.json") else other)
    monkeypatch.setattr(evening, "filed_rows", lambda *a: [(url, "நகரில் மாணவி மாயம்")])
    d = evening.with_rules({"posted": [], "waiting": [], "left": [], "ready": []}, "erode360", "erode", until - datetime.timedelta(days=1), until)
    assert d["held"][0]["u"] == url and d["held"][0]["t"] == "நகரில் மாணவி மாயம்"      # the mail is private


def test_a_village_that_ends_in_the_name_of_another_town():
    """Karur RN-910: 'நத்தம்' (Dindigul) was found inside 'ஈசநத்தம்', a village of Karur"""
    import districtguard as g
    for w in ("ஈசநத்தத்தில்", "அலங்காநத்தம்", "குரால்நத்தம்", "கீரநத்தத்தில்"):
        assert not g.other_place(w), w
    assert g.other_place("நத்தத்தில் விபத்து") or "நத்தம்" not in g._allnews().OTHER_PLACES
    assert g.other_place("திண்டுக்கல் மாவட்டம் நத்தம் அருகே")
