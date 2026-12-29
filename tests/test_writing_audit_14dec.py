"""owner 14 Dec: regression tests from the 7-day post audit (day words, event place, news_hold, abbreviations, screen cuts, repeats)"""
import sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
import daydate
import post
import validate as V

RULES = (Path(__file__).resolve().parent.parent / "research_free" / "rules.md").read_text(encoding="utf-8")


def test_rules_text():
    assert "EVENT PLACE FIRST" in RULES and "POPULAR PLACE FIRST" not in RULES
    assert "DAY WORDS AS DATES" in RULES and "HEADLINE MUST MATCH" in RULES and "கள் இயக்கம்" in RULES and "TENSE" in RULES


def test_birthday_nalai_is_not_tomorrow():      # salem RN-726
    t = "அவரது 144வது பிறந்த நாளை ஒட்டி மரியாதை"
    assert daydate.written(t, date(2026, 12, 12)) == t
    assert post.fix_relative_days(t, date(2026, 12, 10), today=date(2026, 12, 14)) == t
    assert post.fix_relative_days("நினைவு நாளை முன்னிட்டு", date(2026, 12, 10), today=date(2026, 12, 14)) == "நினைவு நாளை முன்னிட்டு"


def test_night_words_become_dates():
    out = post.fix_relative_days("நேற்றிரவு விபத்து நடந்தது.", date(2026, 12, 12), today=date(2026, 12, 14))
    assert out == "டிசம்பர் 11ஆம் தேதி இரவு விபத்து நடந்தது."


def test_every_field_gets_dates(monkeypatch):      # all stories, all fields, from the PUBLISHED day
    row = {"story_id": "x", "headline_ta": "ஈரோட்டில் நேற்று விபத்து", "caption": "நேற்று விபத்து நடந்தது", "reel_script": "நேற்றிரவு விபத்து. நாளை விசாரணை.",
           "slides_spec": '{"hl1": "நேற்று விபத்து", "slides": [{"title": "இன்று", "lines": ["நாளை முகாம்"]}], "date": "x"}',
           "published": "2026-12-10T08:00:00+05:30", "researched": "11 Dec 2026, 09:00", "category": "Accident"}
    monkeypatch.setattr(post, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: __import__("datetime").datetime(2026, 12, 14, 9, tzinfo=post.IST)),
                                                         "__call__": None}) if False else post.datetime)
    r = post.fix_row_days(dict(row))
    blob = r["headline_ta"] + r["caption"] + r["reel_script"] + r["slides_spec"]
    for w in ("நேற்று", "இன்று", "நாளை", "நேற்றிரவு"):
        assert w not in blob.replace("டிசம்பர்", "")
    assert "டிசம்பர் 9ஆம் தேதி" in r["headline_ta"] and "டிசம்பர் 11ஆம் தேதி" in r["reel_script"]


def test_abbreviations_do_not_split():
    for t in ("ஜன. 5ஆம் தேதி முதல் வகுப்பு. அடுத்த செய்தி.", "டிச. 14 அன்று கூட்டம். முடிவு.", "அக். 3 அன்று நடந்தது. பிறகு.", "நெ. 4 சாலை பழுது. பணி.",
              "மார்க்சிஸ்ட் கம்யூ. கட்சி போராட்டம். முடிவு.", "எஸ்.பி. ராஜன் தெரிவித்தார். வழக்கு.", "மா.கம்யூ. நிர்வாகி பேசினார். முடிவு."):
        s = post.split_sentences(t)
        assert len(s) == 2, s


def test_phone_only_sentence():
    assert post._phone_only("தொடர்புக்கு 94437 12345.")
    assert not post._phone_only("இந்த செய்தி 94437 12345 எண்ணில் வந்த புகாரின் அடிப்படையில் நடந்தது.")


def _draft(**kw):
    d = {"tamil_headline": "சங்ககிரி அருகே விபத்து", "reel_script": "சங்ககிரி அருகே விபத்து நடந்தது.", "caption": "x #a",
         "slides_spec": {"hl1": "விபத்து", "hl2": "", "slides": [{"title": "t", "lines": ["a b", "c d"]}]}}
    d.update(kw)
    return d


def test_bare_day_word_rejected_and_repaired():
    d = _draft(reel_script="நாளை கூட்டம் நடக்கிறது. இன்று முகாம்.")
    assert any("day word" in x for x in V.relative_day_problems(d, "", "2026-12-10T08:00:00+05:30"))
    V.repair_day_words(d, "2026-12-10T08:00:00+05:30")
    assert d["reel_script"] == "டிசம்பர் 11ஆம் தேதி கூட்டம் நடக்கிறது. டிசம்பர் 10ஆம் தேதி முகாம்."
    assert not V.relative_day_problems(d, "", "2026-12-10T08:00:00+05:30")


def test_nalai_date_is_published_plus_one():
    d = _draft(tamil_headline="முகாம் நாளை (டிசம்பர் 14) நடக்கிறது")
    p = V.relative_day_problems(d, "முகாம் நாளை நடக்கிறது", "2026-12-12T08:00:00+05:30")
    assert p and "டிசம்பர் 13" in p[0]
    d = _draft(tamil_headline="முகாம் நாளை (டிசம்பர் 13) நடக்கிறது")
    assert not V.relative_day_problems(d, "முகாம் நாளை நடக்கிறது", "2026-12-12T08:00:00+05:30")


def test_month_and_count_must_be_in_article():
    art = "சங்ககிரி அருகே டிசம்பர் 12ஆம் தேதி விபத்து நடந்தது."
    import datetime      # a month far from today and from the article (today's own month +-3 days is always allowed, so a fixed month fails once a year)
    far = next(m for m in ((datetime.date.today().month + k) % 12 for k in (5, 4)) if m != 11)
    assert V.article_fact_problems(_draft(reel_script=f"{V._MON_TA[far]} 5ஆம் தேதி விபத்து நடந்தது."), art, "2026-12-12")
    assert not V.article_fact_problems(_draft(reel_script="டிசம்பர் 12ஆம் தேதி விபத்து."), art, "2026-12-12")
    assert V.article_fact_problems(_draft(reel_script="மூன்று பேர் கைது செய்யப்பட்டனர்."), art, "2026-12-12")


def test_screen_cut_keeps_negation():      # salem RN-763
    line = "வசிஷ்ட நதி பகுதிக்கு இயற்கை உபாதை, கால்நடை மேய்ச்சலுக்கு செல்ல வேண்டாம்"
    assert V._safe_cut(line, 60) == line
    assert V._safe_cut("இயற்கை உபாதைக்கு நதிக்கரைக்கு பொதுமக்கள் எவரும் சென்று திரும்பிப் பார்த்தனர்", 40).count("சென்று") <= 1


def test_repeats_collapsed():      # erode RN-653, salem RN-752
    assert V.collapse_repeats("அறிக்கை தெரிவித்துள்ளது தெரிவித்துள்ளது.") == "அறிக்கை தெரிவித்துள்ளது."
    assert V.collapse_repeats("அனுமதிக்கப்பட்டனர் அனுமதிக்கப்பட்டனர்.") == "அனுமதிக்கப்பட்டனர்."
    assert V.collapse_repeats("போலீசார் உள்ளனர் பணியில் உள்ளனர்.") == "போலீசார் பணியில் உள்ளனர்."
    assert V.repeat_problems([("x", "சேர்க்கப்பட்டார் சேர்க்கப்பட்டார்.")])


def test_lead_place_not_in_article():      # salem RN-687: headline opened with a place the article never names
    rank = {"சென்னை": 3, "சேலம்": 3, "ஆத்தூர்": 2}
    d = _draft(tamil_headline="சென்னையில் ஆத்தூர் பெண் கைது", reel_script="சென்னையில் பெண் கைது.")
    assert V._lead_not_in_article(d, "ஆத்தூர் அருகே பெண் கைது செய்யப்பட்டார்", rank)
    assert not V._lead_not_in_article(_draft(tamil_headline="ஆத்தூரில் பெண் கைது", reel_script="ஆத்தூரில் பெண் கைது."), "ஆத்தூர் அருகே பெண் கைது", rank)


def test_event_place_checks_voice_and_hashtags():      # trichy RN-478
    art = "சமயபுரத்தைச் சேர்ந்த குடும்பத்தினர் பழைய பால்பண்ணை அருகே லாரி மோதி உயிரிழந்தனர்."
    d = _draft(tamil_headline="பழைய பால்பண்ணை அருகே லாரி மோதி 3 பேர் பலி", reel_script="சமயபுரத்தில் லாரி மோதி 3 பேர் பலி.", caption="x #சமயபுரம்")
    ps = V.event_place_problems(d, art, {})
    assert any("voice sentence 1" in x for x in ps) and any("hashtags" in x for x in ps)


def test_lead_places_only_for_power_cut():
    rank = {"சேலம்": 3, "மன்னம்பாளையம்": 1}
    assert V.lead_places(_draft(tamil_headline="மன்னம்பாளையத்தில் விபத்து", reel_script="மன்னம்பாளையத்தில் விபத்து."), rank) == []


def test_news_hold_fact_flags():
    def held(v):
        return post.news_hold({"verification": "NOT CLEAN - problems: " + v, "location": "சேலம், சேலம்", "caption": "x", "reel_script": "y"})
    assert held("fact-check: the accused count is unclear, article says 3 arrested")      # names a count despite 'unclear'
    assert held("fact-check: the role of the person is incorrect")
    assert held("fact-check: month is wrong - article says December")
    assert not held("fact-check: sentence is incomplete")      # a pure format flag still posts
    assert not held("fact-check: word count too short")
