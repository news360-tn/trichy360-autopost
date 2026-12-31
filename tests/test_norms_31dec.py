"""owner 31 Dec: the Press Council's Norms of Journalistic Conduct 2026 in code (research_free/norms.py): no confession to the police, no cruel detail, no name of a
person who is mentally ill, the three facts of an abandoned baby, no judge's name in a case, respectful words for a disability"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import autofix  # noqa: E402
import known_issues  # noqa: E402
import legal  # noqa: E402
import norms  # noqa: E402


def story(head, script="", caption="", **k):
    return dict({"headline_ta": head, "reel_script": script, "caption": caption or head}, **k)



@pytest.mark.parametrize("name", ["confession_told", "cruel_detail", "mental_person_named"])
def test_the_checks_know_the_bad_and_the_good_story(name):
    _, _, check, bad, good = next(x for x in known_issues.ISSUES if x[0] == name)
    assert check(known_issues.texts(bad)) and not check(known_issues.texts(good))
    assert any(h.startswith("known issue " + name) for h in autofix.FIXABLE_HOLDS) and autofix.advice_of("known issue " + name + ": x")


def test_a_statement_to_a_magistrate_is_no_confession():
    for s in ("மாஜிஸ்திரேட் பாதிக்கப்பட்டவரிடம் வாக்குமூலம் பெற்றார்.", "அவர் மரண வாக்குமூலம் அளித்தார்."):
        assert not norms.confession(known_issues.texts(story("நகரில் கொலை வழக்கு", s)))
    assert not norms.confession(known_issues.texts(story("கொலை வழக்கில் ஒருவருக்கு ஆயுள் தண்டனை", "அவர் குற்றத்தை ஒப்புக்கொண்டார்.")))      # a verdict


def test_the_sentence_with_the_confession_goes():
    script = "நகரில் பெண் ஒருவர் கொலை செய்யப்பட்டார். இந்த வழக்கில் ஒருவர் கைது செய்யப்பட்டார். அவர் போலீசாரிடம் வாக்குமூலம் அளித்தார். நீதிமன்றம் அவரை சிறையில் அடைக்க உத்தரவிட்டது."
    out = norms.repair(story("நகரில் பெண் கொலை: ஒருவர் கைது", script, "நகரில் பெண் கொலை\n\n" + script))
    assert "வாக்குமூல" not in out["reel_script"] + out["caption"] and "சிறையில் அடைக்க" in out["reel_script"]
    more = script + " தலையை மறைத்தால் தாமதமாகும் என நினைத்ததாக அவர் கூறினார்."
    assert norms.repair(story("நகரில் பெண் கொலை: ஒருவர் கைது", more))["reel_script"] == more      # the rest still tells it: the writer writes again
    told = norms.repair(story("நகரில் பெண் கொலை: கைதானவர் வாக்குமூலம்", script, "நகரில் பெண் கொலை: கைதானவர் வாக்குமூலம்\n\n" + script))
    assert told["caption"].startswith("நகரில் பெண் கொலை: கைதானவர் வாக்குமூலம்\n") and norms.confession(known_issues.texts(told))


@pytest.mark.parametrize("old,new", [("விவசாயி தலை துண்டித்துக் கொலை", "விவசாயி கொலை"), ("சுமதியைத் தலை துண்டித்துக் கொலை செய்ததாக", "சுமதியைக் கொலை செய்ததாக"),
                                     ("ரத்த வெள்ளத்தில் பலத்த காயங்களுடன் பெண் மீட்பு", "பலத்த காயங்களுடன் பெண் மீட்பு"), ("ரத்த வெள்ளத்தில் கிடந்தார்", "படுகாயங்களுடன் கிடந்தார்"),
                                     ("ஊனமுற்றோர் அடையாள அட்டை", "மாற்றுத்திறனாளிகள் அடையாள அட்டை")])
def test_kind_words(old, new):
    assert norms.kind_words(old) == new


@pytest.mark.parametrize("old,new", [
    ("வழக்கை விசாரித்த நீதிபதி சுரேஷ்குமார் தீர்ப்பு அளித்தார்.", "வழக்கை விசாரித்த நீதிபதி தீர்ப்பு அளித்தார்."),
    ("தடை கோரிய வழக்கில் தலைமை நீதிபதி எஸ்.ஏ.தர்மாதிகாரி மற்றும் நீதிபதி ஜி.அருள்முருகன் அமர்வு தீர்ப்பளித்தது.", "தடை கோரிய வழக்கில் நீதிபதிகள் அமர்வு தீர்ப்பளித்தது."),
    ("இந்த வழக்கில் நடுவர் விஜயலட்சுமி குப்புசாமிக்கு 6 மாதங்கள் சிறை தண்டனை விதித்தார்.", None),      # the second name is the convict: nothing is guessed
    ("நீதிபதி சுரேஷ்குமார் மருத்துவ முகாமை தொடங்கி வைத்தார்.", None)])
def test_only_the_court_is_named_in_a_case(old, new):
    assert norms.judge_out(old) == (new or old)


def test_a_mentally_ill_person_is_not_named():
    s = story("ஆத்தூரில் ரயில் மோதி மனநலம் பாதித்தவர் உயிரிழப்பு", "மனநலம் பாதித்த பூபதி என்பவர் ரயில் மோதி உயிரிழந்தார். போலீசார் விசாரிக்கின்றனர்.")
    assert norms.mental_named(known_issues.texts(s))
    out = known_issues.repair(s)
    assert "பூபதி" not in str(out) and "மனநலம் பாதித்த ஒருவர் ரயில் மோதி" in out["reel_script"]
    lost = story("மனநலம் பாதித்த முதியவர் மாயம்: தகவல் தெரிந்தால் கூறலாம்", "மனநலம் பாதித்த பூபதி என்பவர் நேற்று முதல் காணவில்லை.")
    assert not norms.mental_named(known_issues.texts(lost)) and "பூபதி" in known_issues.repair(lost)["reel_script"]      # an appeal for a missing person


def test_an_abandoned_baby_carries_the_three_facts():
    row = {"headline_ta": "முசிறி அருகே பையில் வீசப்பட்ட பச்சிளம் குழந்தை மீட்பு"}
    line = next(x for x in legal.caption_lines(row, {"kind": "crime"}) if "1098" in x)
    assert "குற்றம்" in line and "தத்தெடுப்பு மைய" in line and "சட்டப்படி ஒப்படைக்கலாம்" in line
    for head in ("மகனை விட்டுவிட்டு வெளிநாடு சென்ற காவலாளி மாயம்", "அரசு மருத்துவமனையில் பிறந்த குழந்தைக்கு தங்க மோதிரம்", "குப்பை கிடங்கில் தீ"):
        assert not norms.abandoned(head)


def test_the_number_of_wounds_is_not_told():
    assert norms.gore(known_issues.texts(story("நகரில் ஊழியர் கொலை: உடலில் 25 இடங்களில் வெட்டுக்காயங்கள்")))
    assert not norms.gore(known_issues.texts(story("நகரில் 3 இடங்களில் திருட்டு: ஒருவர் கைது")))


def test_after_a_verdict_the_comment_has_the_appeal_line(monkeypatch):
    import post
    monkeypatch.setitem(post.CONFIG, "link_ask", True)
    row = {"headline_ta": "கூட்டுறவு சங்க மோசடி: முன்னாள் தலைவருக்கு ஓராண்டு சிறை", "caption": "நீதிமன்றம் 1 ஆண்டு சிறை தண்டனை விதித்து தீர்ப்பளித்தது.", "reel_script": "x",
           "source": "https://www.dinamalar.com/news/a/1", "published": "2026-12-30"}
    said = post.source_comment(row)
    assert legal.COURT_TA in said and post.FAIR_LINE not in said
    row = dict(row, headline_ta="நகரில் மோசடி: ஒருவர் கைது", caption="போலீசார் விசாரிக்கின்றனர்.")
    assert post.FAIR_LINE in post.source_comment(row) and legal.COURT_TA not in post.source_comment(row)


def test_the_writer_knows_the_norms():
    assert "PRESS COUNCIL NORMS (owner 31 Dec)" in (ROOT / "research_free" / "rules.md").read_text(encoding="utf-8")
