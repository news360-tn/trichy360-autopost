"""owner 2 Jan 2027, after a hand check of the news score: a type is decided by what happened and not by one word, a few lucky posts do not take the top of the table,
news that is no politics is not refused as politics (and politics still stays out), and news people can use has a fair chance at the bar.
The same file in all 7 repositories; names are invented."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
import topicmix      # noqa: E402
import typescore as ts      # noqa: E402

NOW = dt.datetime(2027, 1, 2, 6, 0, tzinfo=dt.timezone.utc)


# ---------------------------------------------------------------- 1. what happened decides
@pytest.mark.parametrize("head, kind", [
    ("சீருடை அணிந்து வந்து டாஸ்மாக் ஊழியர்கள் ஆர்ப்பாட்டம்", "protest"), ("ஐ.டி.ஐ., படிப்பில் சேர விண்ணப்பிக்கலாம்", "exam"),
    ("கால் மாற்றி ஆப்பரேஷன் 2 டாக்டர்கள் சஸ்பெண்ட்", "hospital"), ("டெஸ்ட் டிரைவ் செய்வதாக கூறி பைக்குடன் கம்பி நீட்டிய இளைஞர்", "vehicle_theft"),
    ("சடலம் கொண்டு செல்ல வழியில்லாததால் சாலை மறியல்", "protest"), ("அதிவேக பைக்கை தட்டிக்கேட்டவர் மீது தாக்குதல்: 2 பேர் காயம்", "assault"),
    ("எருமை மாடுகளை கடத்தியவர் கைது", "livestock_theft"), ("ஆராய்ச்சி மையத்தில் வேலை: யாரெல்லாம் விண்ணப்பிக்கலாம்?", "gov_job"),
    ("வைகுண்ட ஏகாதசி: பக்தர்களுக்கு இலவச அனுமதிச் சீட்டு", "temple"), ("வீட்டில் கஞ்சா செடி வளர்த்தவர் கைது", "ganja"),
    ("புதிய மின்சார ஆட்டோ வாங்க 50 % மானியம்", "scholarship_aid"), ("கிராம சாலையில் ஆக்கிரமிப்பு, விவசாயிகள் அவதி", "encroachment"),
    ("நியாய விலைக் கடையில் ரேஷன் பொருட்கள் வினியோகம்", "ration"), ("நீட் தேர்வு முடிவு வெளியீடு", "exam"), ("லாரி மோதி தொழிலாளி உயிரிழப்பு", "truck_accident"),
    ("போலீஸ் கமிஷனர் பொறுப்பேற்பு", "transfer"), ("லாரி உரிமையாளர் வீட்டில் வருமான வரித்துறையினர் சோதனை", "raid"), ("மதுபாட்டில் பதுக்கி விற்றவர் கைது", "liquor")])
def test_what_happened_decides_the_type(head, kind):
    assert ts.kind(head) == kind


def test_the_first_rules_name_types_that_exist():
    assert {k for k, _, _ in ts.FIRST} <= {k[0] for k in ts.KINDS}


# ---------------------------------------------------------------- 2. a few lucky posts
def own(kind, ys, step=3.5):
    return [{"t": NOW - dt.timedelta(days=1 + step * i), "kind": kind, "y": y} for i, y in enumerate(ys)]


PLAIN = own("road_bridge", [0.0] * 60, 1)


def points(kind, ys):
    return ts.points(ts.effects(PLAIN + own(kind, ys), {}, NOW)[kind][0])


def test_few_posts_stay_behind_a_type_that_is_strong_again_and_again():
    """three posts with seven times the usual views and twelve posts with four times"""
    lucky, proved = points("drowning", [2.0] * 3), points("ganja", [1.4] * 12)
    assert lucky < proved and lucky <= 75


def test_a_strong_type_still_climbs_to_the_top():
    steps = [points("drowning", [2.0] * n) for n in (1, 3, 5, 8, 12)]
    assert steps == sorted(steps) and steps[0] < 60 and steps[-1] >= 84


def test_a_weak_type_is_not_buried_by_few_posts_either():
    assert points("drowning", [-1.5] * 3) > points("drowning", [-1.5] * 12)


def test_a_group_with_few_posts_gives_no_high_start_value():
    e = ts.effects(PLAIN + own("drowning", [2.0] * 2), {}, NOW)
    assert ts.points(e["electrocution"][0]) < 60      # no post of its own, two lucky ones in its group


# ---------------------------------------------------------------- 3. politics
@pytest.fixture(autouse=True)
def settings(monkeypatch):
    c = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["topic_mix"]
    monkeypatch.setattr(topicmix, "cfg", lambda: dict(topicmix.DEFAULTS, **c))


@pytest.mark.parametrize("head", [
    "ஸ்ரீரங்கம் வைகுண்ட ஏகாதசி.. இலவச அனுமதிச் சீட்டுகள் வழங்குவதில் புதிய நடைமுறை.. அமைச்சர் பேட்டி", "மளிகை தொகுப்பு விற்பனை அமைச்சர் துவக்கி வைப்பு",
    "200 மாணவர்களுக்கு பெங்களூரில் சுற்றுலா", "நீதிமன்ற வழக்கறிஞர்கள் சங்கத் தேர்தல்: புதிய செயலாளர் வெற்றி", "பணம் கேட்டு மிரட்டிய கட்சி நிர்வாகி உள்பட 5 பேர் மீது வழக்கு"])
def test_this_is_no_politics(head):
    assert not topicmix.dropped(head) and topicmix.barred(head) == ""


@pytest.mark.parametrize("head", [
    "அமெரிக்காவை கண்டித்து இடதுசாரிகள் மனிதச் சங்கிலி", "பிரிட்டன் அரசியலில் அதிரடி மாற்றம்", "வளர்ந்த பாரதத்திற்கான பாஜவின் திட்டம்", "செமிகான் திட்டம் தொடக்கம்: அஸ்வினி வைஷ்ணவ் தகவல்",
    "நில விவகாரம்; இதற்கு விளக்கம் அளிக்க வேண்டியது முதல்வர்", "கேரள முதல்வர் நாளை ஆலோசனை", "சட்டமன்றத் தேர்தல்: வேட்பாளர் பட்டியல் வெளியீடு", "புதிய நடைமுறைக்கு கண்டனம்: அமைச்சர் பேட்டி",
    "ஆர்.எஸ்.எஸ். அணிவகுப்பு: பலத்த பாதுகாப்பு"])
def test_this_stays_out(head):
    assert topicmix.dropped(head)


def test_words_that_only_look_like_politics():
    assert not topicmix.dropped("அரசியலமைப்பு தின உறுதிமொழி ஏற்பு") and not topicmix.dropped("கூட்டுறவு சங்கத் தேர்தல் தேதி அறிவிப்பு")
    assert topicmix.dropped("கூட்டுறவு சங்கத் தேர்தல்: திமுக வெற்றி")


def test_a_wrongly_treated_flag_is_left_to_the_owner():
    """Prevention of Insults to National Honour Act 1971, section 2: a picture of it counts too"""
    assert "flag" in topicmix.barred("தேசியக் கொடியை தலைகீழாக ஏற்றிய தலைமை ஆசிரியர் சஸ்பெண்ட்") and topicmix.dropped("தேசியக் கொடியை தலைகீழாக ஏற்றிய தலைமை ஆசிரியர் சஸ்பெண்ட்")
    assert not topicmix.dropped("கலெக்டர் அலுவலகத்தில் தேசியக் கொடி ஏற்றி மரியாதை")


def test_the_mail_says_why_the_flag_news_was_left_out():
    sys.path.insert(0, str(ROOT / "poster"))
    if not (ROOT / "poster" / "evening.py").exists():
        pytest.skip("the 4 PM mail is made in one repository")
    import evening
    head = "தேசியக் கொடியை தலைகீழாக ஏற்றிய தலைமை ஆசிரியர் சஸ்பெண்ட்"
    assert evening.care(head) == topicmix.FLAG_WARN and "கொடி" in evening.why_not({"t": head, "w": "politics"})
    assert evening.care("சட்டமன்றத் தேர்தல்: வேட்பாளர் பட்டியல் வெளியீடு") == topicmix.WARN


# ---------------------------------------------------------------- 4. the bar
def table(bar=50, **scores):
    return {"kinds": {k: {"score": v, "n": 20, "rank": i} for i, (k, v) in enumerate(dict({"other": 62, "advice": 62}, **scores).items(), 1)}, "words": {}, "bar": bar}


def test_news_people_can_use_passes_a_little_under_the_bar():
    d = table(scholarship_aid=43, temple=43, free_scheme=35)
    r = ts.rate("புதிய மின்சார ஆட்டோ வாங்க 50 % மானியம்", "", d)
    assert r["score"] == ts.bar(d) == 50 and r["order"] == 43      # it passes, its place in the order stays behind the better ones
    assert ts.rate("கோவிலில் சிறப்பு வழிபாடு இன்று நடந்தது", "", d)["score"] == 43
    assert ts.rate("இலவச தையல் இயந்திரம் பெற பெண்கள் விண்ணப்பிக்கலாம்", "", d)["score"] < 50      # far under the bar: the page does not watch it
    assert ts.rate("மானியம் வேண்டும்", "", d)["score"] == 43      # two words are no news


def test_no_type_is_no_merit_and_advice_is_no_news():
    d = table()
    assert ts.rate("மழலையர் மகிழ்ச்சி", "", d)["score"] == ts.OTHER_MAX
    assert ts.rate("அடித்தளத்தில் ஈரத்தடுப்பு அவசியம்", "", d)["score"] < ts.BAR_LOW


def test_pages_that_are_never_posted_do_not_raise_the_bar():
    found = {str(i): {"at": "2027-01-01T08:00:00+05:30", "t": t} for i, t in enumerate(["2022 Hyundai Alcazar", "Palayamkottai Central Jail", "கோவிலில் சிறப்பு வழிபாடு"])}
    assert ts.found_days(found, table(temple=43)) == {"2027-01-01": [43]}
