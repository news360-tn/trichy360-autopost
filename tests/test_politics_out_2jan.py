"""owner 2 Jan 2027: Instagram's automated check for India blocked six of our posts (party politics, a by-election, a leader's visit, news of another state), the account
may be restricted if it goes on. So party politics, elections, statements and visits of leaders, any headline with a party's or a leader's name, and news of another state
are never posted by themselves: not by the collector, not by a manual link, not from the queue. A crime stays news, told without the party's name."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import post      # noqa: E402
import topicmix      # noqa: E402

BLOCKED = ["🚢 உலர் துறைமுகம் அமைய ஆதரவு: மத்திய மந்திரி நிர்மலா சீதாராமனை சந்தித்து துரை வைகோ எம்.பி. நன்றி",
           "கிழக்கு தொகுதி இடைத்தேர்தல்: திமுக - தவெக நேரடி மோதல்", "காஷ்மீர் கோவிலில் ராகுல், பிரியங்கா தரிசனம்"]
OUT = BLOCKED + ["புதிய சாலையை திமுக எம்எல்ஏ திறந்து வைத்தார்", "ஆளுங்கட்சியைக் கண்டித்து பாஜகவினர் ஆர்ப்பாட்டம்", "டெல்லியில் பனிமூட்டம்: விமான சேவை பாதிப்பு",
                 "முதல்வர் மு.க.ஸ்டாலின் நாளை வருகை: பலத்த பாதுகாப்பு", "சீமான் பேச்சு: பொதுக்கூட்டத்தில் பரபரப்பு"]
STAYS = ["மகளிர் உரிமைத் தொகை: புதிய விண்ணப்பம் நாளை முதல்", "முதல்வர் கோப்பை விளையாட்டுப் போட்டி: வீரர்கள் பதிவு செய்யலாம்", "சாலைப் பணிகள்: கலெக்டர் ஆய்வு",
         "மாநகராட்சி கூட்டம்: குடிநீர் பிரச்சினை குறித்து விவாதம்", "குடிநீர் கேட்டு பெண்கள் சாலை மறியல்", "வீட்டின் பூட்டை உடைத்து 20 பவுன் நகை திருட்டு",
         "நாளை மின்தடை செய்யப்படும் பகுதிகள்", "கனமழை: பள்ளிகளுக்கு நாளை விடுமுறை"]


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    c = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["topic_mix"]
    assert c["on"] is True and "politics" in c["drop"] and "politics" in topicmix.DEFAULTS["drop"]
    monkeypatch.setattr(topicmix, "cfg", lambda: dict(topicmix.DEFAULTS, **c))


@pytest.mark.parametrize("head", OUT)
def test_it_is_never_collected(head):
    assert topicmix.dropped(head)


@pytest.mark.parametrize("head", STAYS)
def test_schemes_offices_and_local_news_stay(head):
    assert not topicmix.dropped(head) and not topicmix.barred(head, ours=True)


def test_a_leader_with_a_road_or_a_temple_is_dropped_too():
    """the gap of the earlier switch: a civic word (port, road, temple) let a leader's news through"""
    assert topicmix.barred(BLOCKED[0]) and topicmix.barred(BLOCKED[2]) and topicmix.barred("புதிய மேம்பாலம்: அன்புமணி கோரிக்கை")


CRIME = "முன்விரோதத்தில் அதிமுக நிர்வாகி வெட்டிக்கொலை: 3 பேர் கைது"


def test_a_crime_stays_and_is_told_without_the_party():
    assert not topicmix.dropped(CRIME) and topicmix.barred(CRIME, ours=True)
    d = topicmix.no_party({"tamil_headline": CRIME, "reel_script": "அதிமுகவைச் சேர்ந்த நிர்வாகி கொல்லப்பட்டார்.", "caption": "திமுகவினர் சாலை மறியல்",
                           "slides_spec": {"s": ["அதிமுக நிர்வாகி கொலை"]}})
    text = json.dumps(d, ensure_ascii=False)
    assert not topicmix.PARTY_NAME.search(text) and "அரசியல் கட்சி நிர்வாகி வெட்டிக்கொலை" in d["tamil_headline"] and not topicmix.barred(d["tamil_headline"], ours=True)
    other = {"tamil_headline": "கோவிலில் திருவிழா", "caption": "x"}
    assert topicmix.no_party(dict(other)) == other


def held(**k):
    return post.politics_hold(dict({"story_id": "RN-20270102-120000-01", "headline_en": "x", "location": "x"}, **k))


def test_what_waits_in_the_queue_is_checked_before_posting():
    assert all("political" in held(headline_ta=h) or "headline has" in held(headline_ta=h) for h in OUT)
    assert all(held(headline_ta=h) == "" for h in STAYS + [CRIME])


def test_a_manual_link_is_no_way_round():
    """the temple visit of two national leaders came in as a manual link"""
    row = {"headline_ta": BLOCKED[2], "notes": "manual link (started by hand)"}
    assert post.is_manual(dict(row, story_id="RN-1")) and held(**row)
    src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
    assert "topicmix.dropped(" in src


def test_the_picker_leaves_it_out():
    if (ROOT / "research_free" / "pick.py").exists():
        import pick
        assert all("politics" in pick.auto_ok({"title": h, "url": ""}) for h in OUT)
    else:
        import collect
        assert all("politics" in collect.never_written(h, "") for h in OUT)


@pytest.mark.skipif(not (ROOT / "research_free" / "pick.py").exists(), reason="the Namakkal page collects in collect.py")
def test_a_political_news_of_the_district_is_kept_for_the_mail(monkeypatch):
    import collect
    import pick
    text = " ".join(f"{a}{b}ட்டம்" for a in "கசதபமவர" for b in ("", "ா", "ி", "ு", "ை", "ெ", "ோ", "ூ"))
    monkeypatch.setattr(pick.allnews, "article_any", lambda u: {"title": OUT[3], "text": text, "published": "2027-01-02T08:00:00+05:30"})
    for name, value in {"has_place": True, "local_ok": True, "other_district": "", "outside_district": "", "written_elsewhere": False}.items():
        monkeypatch.setattr(pick.allnews, name, lambda *a, value=value, **k: value)
    monkeypatch.setattr(collect, "tamil_source", lambda a: True)
    monkeypatch.setattr(collect, "_body_district", lambda a: "")
    it = {"url": "https://x.test/a"}
    assert pick.check_article(it, []) == (None, "politics (dropped)")
    assert it["_barred"]["title"] == OUT[3] and it["_barred"]["why"] == "politics"


def test_the_mail_gets_a_warning_line():
    assert "Instagram" in topicmix.WARN and "முடக்கலாம்" in topicmix.WARN


def test_the_switch():
    topicmix.cfg = lambda: dict(topicmix.DEFAULTS, on=True, drop=[])      # the fixture puts the real one back
    assert not any(topicmix.dropped(h) for h in OUT) and held(headline_ta=OUT[3]) == ""


def test_the_rules_tell_it():
    rules = (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
    assert "party news is told neutrally" not in rules and "NO NEWS NAMES A PARTY OR A LEADER" in rules
    assert "Instagram" in (ROOT / "PROJECT_CONTEXT.md").read_text(encoding="utf-8")
