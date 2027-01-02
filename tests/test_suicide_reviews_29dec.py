"""29 Dec: (1) a suicide news that never used the word தற்கொலை told the method and carried no helpline ('மின்விசிறியில் தூக்கிட்டு தொங்கியதை' in the caption of a
news that said only உயிரிழப்பு); the picker saw only the headline. (2) the review of a novel was written as a real event. All names here are invented."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import autofix      # noqa: E402
import collect      # noqa: E402
import known_issues      # noqa: E402
import legal      # noqa: E402
import reviews      # noqa: E402


def held(head, voice, caption=""):
    return "suicide_method" in [i for i, _ in known_issues.problems({"tamil_headline": head, "reel_script": voice, "caption": caption, "slides_spec": {}})]


# ---- the method without the word
@pytest.mark.parametrize("head, voice, caption", [
    ("நகரில் அரசுக் கல்லூரி விடுதியில் மாணவி உயிரிழப்பு", "விடுதியில் மாணவி உயிரிழந்தார். போலீசார் விசாரிக்கின்றனர்.",
     "📰 முழு விவரம்:\nசக மாணவிகள், அறையில் மின்விசிறியில் தூக்கிட்டு தொங்கியதை கண்டு அதிர்ச்சியடைந்தனர்."),
    ("தாய் கண்டித்ததால் மாணவி உயிரிழப்பு", "கோபித்துக்கொண்ட மாணவி வீட்டு அறையில் தூக்கிட்டுக்கொண்டார். சிகிச்சை பலனின்றி அவர் உயிரிழந்தார்.", ""),
    ("குடும்பத் தகராறில் இருவர் உயிரிழப்பு", "மனம் உடைந்த அவர் களைக்கொல்லி மருந்தைக் குடித்தார். மருத்துவமனையில் சேர்க்கப்பட்ட அவர் உயிரிழந்தார்.", ""),
    ("மதுபோதையில் விஷம் குடித்த தொழிலாளி உயிரிழப்பு", "வீட்டில் இருந்த பூச்சிமருந்தைக் குடித்த தொழிலாளி உயிரிழந்தார்.", ""),
    ("கூலித் தொழிலாளி விபரீத முடிவு", "வாக்குவாதத்தில் சாணிப்பவுடரைக் கலக்கிக் குடித்துவிட்டார். சிகிச்சை பலனின்றி உயிரிழந்தார்.", ""),
    ("நகரில் பெண்ணுக்குத் தீவிர சிகிச்சை", "பெண் ஒருவர் மண்ணெண்ணெய் ஊற்றித் தீ வைத்துக்கொண்டார். மருத்துவமனையில் அனுமதிக்கப்பட்டார்.", ""),
    ("ரயில் நிலையத்தில் இளைஞர் பலி", "ரயில் முன் பாய்ந்து இளைஞர் உயிரிழந்தார்.", "")])
def test_the_method_is_held_without_the_word_suicide(head, voice, caption):
    assert held(head, voice, caption)
    line = legal.caption_lines({"headline_ta": head, "reel_script": voice, "caption": caption}, {"kind": "death"})
    assert legal.SUICIDE_HELP_TA in line


@pytest.mark.parametrize("head, voice", [
    ("தடை செய்யப்பட்ட களைக்கொல்லி பறிமுதல்", "கடையில் இருந்த களைக்கொல்லி பறிமுதல் செய்யப்பட்டது. உயிரிழப்பு அபாயம் உள்ளதாக அதிகாரிகள் தெரிவித்தனர்."),
    ("விவசாயிகளுக்கு ஆலோசனை", "பூச்சிக்கொல்லி மருந்தைத் தெளிக்கும்போது கவனம் தேவை என வேளாண் துறை தெரிவித்தது."),
    ("ரோட்டில் தொங்கும் கேபிளுக்கு 15 நாள் கெடு", "மின்கம்பங்களில் தொங்கும் கேபிள்களால் விபத்தில் உயிரிழப்பு ஏற்படும் அபாயம் உள்ளது."),
    ("உப்பு என நினைத்து களைக்கொல்லி மருந்தை உட்கொண்ட 3 சிறுமிகள்", "உப்பு என நினைத்து களைக்கொல்லி மருந்தை உட்கொண்ட சிறுமிகள் மருத்துவமனையில் அனுமதிக்கப்பட்டனர்."),
    ("நகரில் இளைஞர் கொலை: இருவர் கைது", "மதுவில் விஷம் கலந்து கொடுத்து இளைஞரை கொலை செய்ததாக இருவர் கைது செய்யப்பட்டனர். விஷம் குடித்த இளைஞர் உயிரிழந்தார்."),
    ("நகரில் பெண் கொலை", "பெண்ணைக் கொன்று தூக்கில் தொங்கவிட்டதாக கணவர் கைது செய்யப்பட்டார். அவர் உயிரிழந்தது உறுதியானது."),
    ("ஏரியில் மூழ்கி இளைஞர் உயிரிழப்பு", "குளிக்கச் சென்ற இளைஞர் ஏரியில் குதித்து நீரில் மூழ்கி உயிரிழந்தார்."),
    ("கலெக்டர் அலுவலகத்தில் முதியவர் தீக்குளிக்க முயற்சி", "கலெக்டர் அலுவலகத்தில் மனு அளிக்க வந்த முதியவர் தீக்குளிக்க முயன்றார். போலீசார் தடுத்தனர்."),
    ("பட்டாசு வெடித்தபோது தீப்பிடித்து ஊழியர் பலி", "பட்டாசுக்கு தீ வைத்துக் கொண்டிருந்தபோது சட்டையில் தீப்பிடித்து ஊழியர் உயிரிழந்தார்.")])
def test_other_news_is_not_held(head, voice):
    assert not held(head, voice)
    assert not legal.is_suicide(head + "\n" + voice)


def test_a_held_story_is_written_again():
    assert "known issue suicide_method: x".startswith(autofix.FIXABLE_HOLDS) and "hospital" in autofix.advice_of("known issue suicide_method: x")


# ---- the article decides, not only its headline
NEUTRAL = ("அரசுக் கல்லூரி விடுதி சம்பவம்: போலீசார் விசாரணை", "நகரில் உள்ள கல்லூரி விடுதியில் மாணவி ஒருவர் மின்விசிறியில் தூக்கிட்டு தொங்கி கொண்டிருந்தார். அவர் உயிரிழந்துவிட்டதாக டாக்டர்கள் தெரிவித்தனர்.")


UNTOLD = (NEUTRAL[0].split(":")[0], re.sub(r"[^.]*(?:போலீ|காவல்)[^.]*\.?", "", NEUTRAL[1]))      # the same report without the police


def test_an_article_with_a_neutral_headline_is_a_suicide_news():
    assert legal.suicide_article(*NEUTRAL)
    assert legal.suicide_article("கல்லூரி மாணவி தற்கொ**: கடிதம் சிக்கியது")      # some papers print the word this way
    assert legal.suicide_article("கல்லூரி விடுதியில் மாணவி உயிரிழப்பு", "", "https://www.example.com/news/college_student_suicide/amp")
    assert not legal.suicide_article("இளைஞர் கொலை: 3 பேர் கைது", "தற்கொலை செய்து கொண்டதாக நாடகமாடிய 3 பேர் கைது செய்யப்பட்டனர்.")
    assert not legal.suicide_article("கோவிலில் கூட்ட நெரிசல்: பக்தர்கள் அவதி", "கோவிலில் கூட்டம் அதிகமாக உள்ளது. " * 20 + "இங்கு ஒருவர் தற்கொலை செய்து கொண்டார்.")
    assert not legal.suicide_article("கலெக்டர் ஆபீசில் பெண் தீக்குளிக்க முயற்சி", "மனு அளிக்க வந்த பெண் தீக்குளிக்க முயன்றார்.")


def test_the_picker_or_the_collector_leaves_it_out():
    """2 Jan 2027: only when the report tells nothing of the police"""
    assert legal.suicide_article(*UNTOLD) and legal.police_told(" ".join(NEUTRAL)) and not legal.police_told(" ".join(UNTOLD))
    if (ROOT / "research_free" / "pick.py").exists():
        import pick
        assert pick.auto_ok({"title": UNTOLD[0], "summary": UNTOLD[1], "url": ""}).startswith("suicide") and not pick.auto_ok({"title": NEUTRAL[0], "summary": NEUTRAL[1], "url": ""})
        assert pick.auto_ok({"title": UNTOLD[0], "suicide": True}).startswith("suicide")
        assert not pick.auto_ok({"title": "நகரில் லாரி மோதி 2 பேர் பலி", "summary": "லாரி மோதியதில் 2 பேர் உயிரிழந்தனர்.", "url": ""})
    else:
        assert collect.never_written(*UNTOLD).startswith("suicide") and not collect.never_written(*NEUTRAL)
        assert collect.never_written("மதுபோதையில் விஷம் குடித்த தொழிலாளி உயிரிழப்பு", "தொழிலாளி உயிரிழந்தார்.").startswith("suicide")


def test_the_helpline_is_added_when_only_the_article_tells_it():
    d = {"tamil_headline": "கல்லூரி விடுதியில் மாணவி உயிரிழப்பு", "reel_script": "மாணவி உயிரிழந்தார்.", "caption": "மாணவி உயிரிழப்பு\n\n📍 நகர்"}
    legal.add_helpline(d, NEUTRAL[0], NEUTRAL[1])
    assert d["caption"].count(legal.SUICIDE_HELP_TA) == 1
    legal.add_helpline(d, NEUTRAL[0], NEUTRAL[1])
    assert d["caption"].count(legal.SUICIDE_HELP_TA) == 1
    assert legal.SUICIDE_HELP_TA in legal.caption_lines(dict(d, headline_ta=d["tamil_headline"]), {"kind": "death"})      # the posted caption keeps it
    e = {"tamil_headline": "நகரில் லாரி மோதி ஒருவர் பலி", "reel_script": "ஒருவர் உயிரிழந்தார்.", "caption": "ஒருவர் பலி"}
    legal.add_helpline(e, "லாரி மோதி ஒருவர் பலி", "லாரி மோதியதில் ஒருவர் உயிரிழந்தார்.")
    assert legal.SUICIDE_HELP_TA not in e["caption"]


# ---- reviews
REVIEW = ("மலை-நாவல்; ஆசிரியர் பெயர்; பக். 270; ரூ. 320; பதிப்பகம் - சென்னை. நகரைச் சேர்ந்த பிரபல யூடியூபர்கள் இருவர் கிராமத்துக்கு வருகின்றனர். "
          "அவர்கள் கேட்கும் தகவல்களே முழு நாவலாக விரிகிறது.")


@pytest.mark.parametrize("title, url, text", [
    ("மலை-நாவல்", "", ""), ("கேரித் தீவு", "https://www.example.com/nool-aragam/2026/Dec/29/some-island", ""), ("பிரபல யூடியூபர்கள் இருவர்", "", REVIEW),
    ("புதிய படம் - திரை விமர்சனம்", "", ""), ("மர்மமும் திகிலும்", "https://www.example.com/cinema/a-blend-of-mystery-movie-review", ""),
    ("மரபைப் பாதுகாக்கும் ஆவணம் | நூல் அறிமுகம்", "", "")])
def test_a_review_is_not_news(title, url, text):
    assert reviews.why(title, url, text)


@pytest.mark.parametrize("title, url, text", [
    ("நகரில் புத்தகத் திருவிழா தொடக்கம்", "", "புத்தகத் திருவிழாவில் 200 பக்கங்கள் கொண்ட நூல் ரூ. 100 விலையில் விற்பனை செய்யப்படுகிறது."),
    ("கல்லூரியில் நூல் வெளியீட்டு விழா", "", "பேராசிரியர் எழுதிய நூல் வெளியிடப்பட்டது."),
    ("ஓவிய பயிற்சி முகாம், நாவல் போட்டி: விண்ணப்பிக்கலாம்", "https://www.example.com/painting-camp-and-tamil-novel-prize-competition", ""),
    ("சாலையோரம் 500 நாவல் மரக்கன்றுகள் நடவு", "", "நாவல் மரக்கன்றுகள் நடப்பட்டன."),
    ("சாலைப் பணிகள்: கலெக்டர் ஆய்வு", "https://www.example.com/district-news/road-works-collector-review", ""),
    ("ஆளுங்கட்சி மீது எதிர்க்கட்சி கடும் விமர்சனம்", "", "")])
def test_a_real_event_around_a_book_stays_news(title, url, text):
    assert reviews.why(title, url, text) == ""


def test_the_collector_asks_for_reviews():
    if hasattr(collect, "never_written"):
        assert "review" in collect.never_written("மலை-நாவல்", REVIEW)
    else:
        assert "feature" in collect.low_interest("மலை-நாவல்", "")
        src = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
        assert 'reviews.why(art["title"], art["url"], art["text"])' in src


def test_a_review_already_in_the_sheet_is_not_posted():
    import post
    row = {"story_id": "RN-1", "headline_ta": "ஒரு தீவின் வரலாற்றுத் தடம்", "reel_script": "s", "caption": "c", "location": "நகர், மாவட்டம்",
           "source": "https://www.example.com/nool-aragam/2026/Dec/29/some-island", "verification": "DRAFT"}
    assert "review" in post.news_hold(dict(row))
    assert "review" not in post.news_hold(dict(row, source="https://www.example.com/district/2026/Dec/29/some-island"))
    assert "review" not in post.news_hold(dict(row, notes="manual link (started by hand)"))
