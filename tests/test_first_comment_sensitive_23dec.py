"""owner 26 Dec (was 23 Dec: sensitive news only): the first comment on every news except a power cut; how to ask for a correction, an update or
a removal only on sensitive news (death / accident with people, crime, court, sexual offence, missing person, politics)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "poster"))
import post  # noqa: E402

LINK = "https://www.dinamalar.com/news/tamil-nadu-district-news/x/4001"


def row(head, cat=""):
    return {"source": LINK, "headline_ta": head, "category": cat, "published": "2026-12-23T08:00:00+05:30"}


@pytest.fixture(autouse=True)
def _sensitive_only(monkeypatch):
    monkeypatch.delenv("FIRST_COMMENT_ALL_ON", raising=False)


@pytest.mark.parametrize("head", [
    "சேந்தமங்கலத்தில் மாடியில் இருந்து விழுந்து ஒருவர் பலி",
    "பாண்டமங்கலம் அருகே குட்கா விற்பனையாளர் கைது",
])
def test_sensitive_news_gets_the_comment(head):
    m = post.source_comment(row(head))
    lines = m.split("\n")
    assert lines[0].startswith("📰 Source: ") and lines[1].startswith("📅 Date: ") and lines[2] == "" and lines[3] == "🔗 " + LINK
    assert m.endswith("✉️ திருத்தம் / Update / நீக்கம் வேண்டுமா?\nநியூஸ் வீடியோ லிங்க் + உங்கள் கோரிக்கையை ஒரே DM-ல் அனுப்புங்கள்.")
    assert post.is_source_comment(m)


@pytest.mark.parametrize("head,cat", [
    ("ராசிபுரம் பகுதியில் நாளை மின்தடை", "மின் தடை"),
    ("மோகனூர் கோவில் திருவிழா கொடியேற்றத்துடன் தொடக்கம்", ""),
    ("குரூப் 4 தேர்வு: நாமக்கல்லில் 12 மையங்களில் நடக்கிறது", ""),
    ("ரேஷன் கடைகளில் பொங்கல் பரிசுத் தொகுப்பு வழங்கும் தேதி அறிவிப்பு", ""),
])
def test_normal_news_never_offers_a_removal(head, cat):
    m = post.source_comment(row(head, cat))
    assert (m == "") is ("மின்தடை" in head) and "நீக்கம்" not in m and "Update" not in m and "DM" not in m


def test_the_words_never_claim_what_we_cannot_keep():
    text = " ".join([*post.COMMENT_PURPOSE.values(), post.COMMENT_DM, post.RESPECT])
    for bad in ("ஊடகத் தகவலின்", "உடனடியாக நீக்க", "சட்டங்களையும் பின்பற்ற", "ஆதாரம் அனுப்ப"):
        assert bad not in text


@pytest.mark.parametrize("head,box,sorrow", [
    ("லாரி மோதி இளைஞர் பலி", True, True), ("கோவில் விழாவில் பட்டாசு வெடித்து 16 பேர் காயம்", True, False), ("கொலை வழக்கில் 10 ஆண்டு சிறை", True, False),
    ("குட்கா விற்பனையாளர் கைது", True, False), ("கோவில் திருவிழா கொடியேற்றம்", False, False), ("நாளை மின்தடை", False, False)])
def test_the_end_card(head, box, sorrow):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reel"))
    import reel4
    spec = {"dm_box": post.is_sensitive(post.comment_kind(row(head))), "mourn": post.mourns(row(head)), "hook": [head]}
    assert ("நியூஸ் வீடியோ லிங்க்" in reel4.end_box(spec)) is box and ("இரங்கல்" in reel4.end_ask(spec)) is sorrow


def test_caption_source_above_the_hashtags_and_the_apply_link_first():
    r = dict(row("குரூப் 4 தேர்வு: விண்ணப்பம் தொடக்கம்"), story_id="RN-1", caption="குரூப் 4 தேர்வு\n\nவிவரம்.\n\n#a #b\n\n📝 Apply: https://tnpsc.gov.in")
    cap = post.final_caption(r)
    assert cap.index("📝 Apply: https://tnpsc.gov.in\n\n📰 Source:") < cap.index("\n🔗 " + LINK) < cap.index("\n#")
    long = post.final_caption(dict(r, caption="தலைப்பு\n\n" + "ஒரு நீண்ட வரி இங்கே உள்ளது. " * 120 + "\n\n#a"))
    assert post.ig_len(long) <= post.CAPTION_LIMIT and "📰 Source:" in long and "🔗 " + LINK in long and "#" in long
    cut = post.final_caption(dict(row("நாளை மின்தடை: ராசிபுரம்", "மின் தடை"), story_id="RN-2", caption="நாளை மின்தடை\n\n#a"))
    assert "Source" not in cut and "http" not in cut


def test_the_writer_checks_are_soft_and_the_apply_link_is_the_articles_own():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research_free"))
    import viral
    art = "ராசிபுரம் அருகே உள்ள கிராமத்தில் நேற்று முன்தினம் இரவு நடந்த சம்பவத்தில் இரண்டு பேர் பலத்த காயம் அடைந்து மருத்துவமனையில் சேர்க்கப்பட்டனர் என்று போலீசார் கூறினர்"
    errs = viral.copy_problems({"caption": art}, art)
    assert errs and viral.hard(errs) == [] and viral.copy_problems({"caption": "இருவர் காயம். போலீசார் விசாரிக்கின்றனர்."}, art) == []
    kid = {"tamil_headline": "15 வயது சிறுவன் கார்த்திக் கைது"}
    errs = viral.child_problems(kid, "கார்த்திக் (15) என்ற சிறுவன்")
    assert errs and viral.hard(errs) == [] and viral.child_problems({"tamil_headline": "15 வயது சிறுவன் திருட்டு வழக்கில் கைது"}, "திருட்டு வழக்கில் சிறுவன்") == []
    d = {"tamil_headline": "குரூப் 4 தேர்வு", "caption": "விண்ணப்பம் தொடக்கம்"}
    viral.apply_link(d, "விண்ணப்பிக்க www.tnpsc.gov.in இணையதளம்.")
    assert d["caption"].endswith("📝 Apply: https://www.tnpsc.gov.in")
    d = {"tamil_headline": "குரூப் 4 தேர்வு", "caption": "விண்ணப்பம் தொடக்கம்"}
    viral.apply_link(d, "விவரம் www.example.com தளத்தில்.")
    assert "Apply" not in d["caption"]


def test_old_comment_still_known_to_the_comment_bot():
    assert post.is_source_comment("📰 News Source: தினமலர் - x\nதிருத்தம் / ஆட்சேபனை இருந்தால் DM மூலம் தெரிவிக்கலாம்.")

def test_no_condolence_on_the_release_of_an_accused():
    # live 26 Dec, Coimbatore RN-1532: "murder case: he is out of jail" closed with ஆழ்ந்த இரங்கல்
    m = lambda h: post.mourns({"headline_ta": h, "headline_en": "", "category": "Crime"})
    assert not m("கோவையில் IT பெண் கொலை வழக்கு: சஞ்சய் சிறையிலிருந்து விடுதலை")
    assert not m("சேலம் கொலை வழக்கில் கைதானவருக்கு ஜாமீன்")
    assert m("பவானியில் பைக் மோதி வாலிபர் பலி")
