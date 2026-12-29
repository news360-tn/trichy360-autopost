"""owner 27 Dec: right news held by our own checks (67 news never posted in 5 days) - the day words, the home towns, the day numbers"""
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import daynote as D
import post
import run
import validate as V

PUB = "2026-12-27T06:00:00+05:30"      # a Sunday
RANK = {"சேலம்": 3, "ஏற்காடு": 2, "சமயபுரம்": 2, "சிங்காநல்லூர்": 1}


def drops(problem, article):
    return D.fine(problem) or D.only_dates(problem, article, PUB)


def test_dates_the_article_gives_in_words():
    for p, art in (
            ("fact-check: The reel_script gives the incident date as டிசம்பர் 25 (December 25), but the article only says 'நேற்று முன்தினம்' (the day "
             "before yesterday) with no date stated; the date is invented.", "நேற்று முன்தினம் இரவு ஆடுகளை கடித்தன"),      # Namakkal RN-1521
            ("fact-check: The draft states the training took place on 26 December (டிசம்பர் 26), but the article only says 'நேற்று' (yesterday) with "
             "no date given; the date is not in the article.", "நேற்று காலை பயிற்சி நடந்தது"),      # Karur RN-801
            ("fact-check: The draft says the incident happened on டிசம்பர் 24 (December 24), but the article only says 'கடந்த 24-ஆம் தேதி' (the 24th "
             "of an unspecified month) and gives no month.", "கடந்த 24-ஆம் தேதி பாம்பு கடித்தது"),      # Erode RN-1069
            ("fact-check: the money was taken on 'டிசம்பர் 11 முதல் 18ஆம் தேதி' (December 11 to 18), but the article only says 11th to 18th with no "
             "month named; the month 'டிசம்பர்' (December) is an invented detail.", "கடந்த 11 முதல் 18-ஆம் தேதி வரை"),
            ("fact-check: The month 'December' in the caption is not present in the article (the article only states '23 தேதி').", "23 தேதி நடந்தது"),
            ("fact-check: the statement was made on 'டிசம்பர் 24ஆம் தேதி வியாழக்கிழமை', but the article gives only 'வியாழக்கிழமை' with no date; the "
             "date is an invented detail.", "வியாழக்கிழமை தெரிவித்தார்"),
            ("fact-check: The slides say 'டிசம்பர் 26' - consistent with the article, so no issue there.", "x")):
        assert drops(p, art), p


def test_wrong_facts_stay():
    for p, art in (
            ("fact-check: The date is டிசம்பர் 24 (December 24), but the article only says 'நேற்று முன்தினம்'; the date is invented.", "நேற்று முன்தினம் இரவு"),
            ("fact-check: The draft says டிசம்பர் 25, but the article only says 'நேற்று' (yesterday)", "நேற்று முன்தினம் வந்த அவர் நேற்று இறந்தார்"),
            ("fact-check: The specific date 'December 26' is not mentioned in the article.", "கடந்த வாரம் நடந்தது"),
            ("fact-check: The draft says 45 people were hurt on December 26, which is not in the article.", "நேற்று நடந்தது"),
            ("fact-check: The name of the accused and the date December 26 are not in the article.", "நேற்று நடந்தது"),
            ("fact-check: The accident was in Salem on December 26, but the article gives a different town.", "நேற்று நடந்தது"),
            ("fact-check: The headline is consistent, so no problem there. However, the caption says 5 people, the article 4.", "x")):
        assert not drops(p, art), p
    assert not D.only_dates("fact-check: The date December 26 is not in the article.", "நேற்று நடந்தது", "")      # published day not known


def test_checker_is_told_the_dates():
    seen = []
    art = {"title": "ஆடுகளை கடித்த நாய்கள்", "text": "நேற்று முன்தினம் இரவு ஆடுகளை கடித்தன.", "published": PUB}
    flag = "The date டிசம்பர் 25 is not in the article, which only says 'நேற்று முன்தினம்'; it is invented."

    def ask(system, user, **kw):
        seen.append(user)
        return {"ok": False, "problems": [flag, "The article says 3 goats, the draft 5."]}, "m"
    with mock.patch.object(run.llm, "ask_json", ask):
        assert run.factcheck({"reel_script": "டிசம்பர் 25"}, art) == ["fact-check: The article says 3 goats, the draft 5."]
    assert "'நேற்று முன்தினம்' = December 25" in seen[0] and seen[0].index("NOTE (verified") < seen[0].index("ARTICLE:")


def test_held_story_is_freed_without_a_rewrite():
    row = {"source": "https://x/1", "published": PUB, "reel_script": "டிசம்பர் 25ஆம் தேதி இரவு"}
    with mock.patch.object(post, "_article_text", return_value="நேற்று முன்தினம் இரவு ஆடுகளை கடித்தன."):
        assert post._relative_date_ok(row, "fact-check: the date டிசம்பர் 25 is not in the article, it only says 'நேற்று முன்தினம்'")
        assert post._numbers_still_missing(row, "numbers not found in the article: 25") == ""
        assert post._numbers_still_missing(dict(row, reel_script="25 பேர் கைது"), "numbers not found in the article: 25").endswith("25")


def test_day_numbers():
    art = "நேற்று முன்தினம் இரவு"
    assert D.date_number("25", "டிசம்பர் 25ஆம் தேதி", art, PUB)
    assert not D.date_number("25", "25 பேர் கைது", art, PUB)
    assert not D.date_number("25", "டிசம்பர் 25இல் 25 பேர் கைது", art, PUB)
    assert not D.date_number("24", "டிசம்பர் 24", art, PUB)


def flagged(head, art):
    return V.event_place_problems({"tamil_headline": head, "slides_spec": {}, "caption": "", "reel_script": ""}, art, RANK)


def test_people_words_are_no_home_town():
    end = " சேலம் குகை அருகே உடல் மீட்கப்பட்டது; கொலை நடந்த இடத்தில் போலீசார் விசாரித்தனர்."
    for head, art in (("ஏரியில் சிறுமி உடல் மீட்பு", "கொலை செய்யப்பட்ட சிறுமி விழுப்புரத்தைச் சேர்ந்தவர். சிறுமி விழுப்புரத்தை சேர்ந்த குமாரின் மகள்."),
                      ("ஆற்றில் மூழ்கி மாணவர் பலி", "ஆற்றில் மூழ்கி, கோவையைச் சேர்ந்த மாணவர் உயிரிழந்தார்."),
                      ("16 வயது மகளை கொன்ற தாய் கைது", "அவர் 16 வயது மகளுடன் வசித்து வந்தார்."),
                      ("மாணவர்கள் மோதல்: 3 பேர் காயம்", "மாணவர்கள் ஆறாம் வகுப்பை சேர்ந்த சிலர்."),
                      ("ஆண் நண்பர் கைது", "மகளை ஆண் நண்பருடன் சேர்ந்த தாய் தாக்கினார்."),
                      ("கிரேன் மோதி தொழிலாளி பலி", "கிரேன் ஓட்டுநரான திருச்செந்தூரைச் சேர்ந்த ராஜா கைது செய்யப்பட்டார்."),
                      ("திருட்டு வழக்கில் வாலிபர் கைது", "திருச்சியைச் சேர்ந்த வாலிபர் திருடியதாக கைது செய்யப்பட்டார்.")):
        assert flagged(head, art + end) == [], head


def test_real_home_towns_are_still_found():
    end = " குகை அருகே லாரி மோதி உயிரிழந்தார்."
    for head, art in (("சிங்காநல்லூரில் லாரி மோதி வாலிபர் பலி", "கோவை சிங்காநல்லூர் பகுதியைச் சேர்ந்த ராஜா."),
                      ("ஏற்காட்டில் லாரி மோதி வாலிபர் பலி", "ஏற்காட்டைச் சேர்ந்த ராஜா."),
                      ("விழுப்புரத்தில் லாரி மோதி வாலிபர் பலி", "விழுப்புரம் மாவட்டத்தைச் சேர்ந்த ராஜா."),
                      ("கரும்புக்கடையில் லாரி மோதி வாலிபர் பலி", "கரும்புகடை பகுதியை சேர்ந்த ராஜா."),
                      ("ஓலப்பாளையத்தில் லாரி மோதி வாலிபர் பலி", "ஓலப்பாளையம் காந்தி நகரைச் சேர்ந்த ராஜா."),
                      ("ஆத்தூரில் லாரி மோதி வாலிபர் பலி", "ஆத்தூரில் மனைவியுடன் வசித்து வந்த ராஜா."),
                      ("பள்ளிபாளையத்தில் லாரி மோதி வாலிபர் பலி", "பள்ளிபாளையத்தைச் சேர்ந்த ராஜா."),
                      ("பழநியில் லாரி மோதி வாலிபர் பலி", "ராஜா பைக்கில் பழநி நோக்கிச் சென்றார்.")):
        assert flagged(head, art + end), head


def test_voice_up_to_ten_percent_short_posts():
    def hold(n, need):
        return post.news_hold({"verification": f"NOT CLEAN - problems: reel_script has {n} words; need {need}-105 (the key facts once each, in about 40-45 seconds",
                               "location": "சேலம், சேலம்", "caption": "x", "reel_script": "y", "headline_ta": "சேலத்தில் விபத்து"})
    assert "too short" not in hold(54, 60) and "too short" not in hold(41, 45)
    assert "too short" in hold(53, 60) and "too short" in hold(40, 45)
