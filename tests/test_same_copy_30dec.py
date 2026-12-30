"""owner 30 Dec: one event of two papers went out twice (Tirupur RN-1200 / RN-1205, RN-1195 / RN-1204) because an automatically picked news
passed by the duplicate check. A copy is stopped now; a different news with a like headline still goes out."""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import freshness  # noqa: E402
import post  # noqa: E402

BUS1 = {"headline_ta": "அவிநாசி அருகே பாதியில் நிறுத்தப்பட்ட தனியார் பஸ்: பாட்டு சத்தத்தை குறைக்கச் சொன்ன பயணிகளை இறக்கிவிட்ட ஊழியர்கள்",
        "reel_script": "அவிநாசி அருகே பயணிகளை பாதியில் இறக்கிவிட்ட தனியார் பஸ். கோவையில் இருந்து திருப்பூர் நோக்கி வந்த தனியார் பஸ்ஸில், டிரைவர் அதிக "
        "சத்தத்தில் பாட்டு ஒலிக்க வைத்தார். பயணிகள் பலமுறை சத்தத்தை குறைக்கக் கூறியும், டிரைவர் வேண்டுமென்றே சத்தத்தை அதிகரித்தார். இதனால் ஏற்பட்ட "
        "வாக்குவாதத்தில், தெக்கலூரில் பஸ்ஸை நிறுத்தி பயணிகளை கீழே இறக்கிவிட்டனர். இதையடுத்து வேறு பஸ்ஸில் அவிநாசி சென்ற பயணிகள் போலீசில் புகார் அளித்தனர்."}
BUS2 = {"headline_ta": "அவிநாசி அருகே பரபரப்பு: பாடல் சத்தத்தைக் குறைக்கச் சொன்ன பயணிகளை பாதியில் இறக்கிவிட்ட தனியார் பேருந்து",
        "reel_script": "அவிநாசி அருகே தெக்கலூரில் பாடல் சத்தத்தைக் குறைக்கச் சொன்ன பயணிகளைத் தனியார் பேருந்து ஊழியர்கள் பாதியிலேயே இறக்கிவிட்டனர். "
        "கோவையிலிருந்து திருப்பூர் நோக்கிச் சென்ற தனியார் பேருந்தில் டிசம்பர் 29ஆம் தேதி இந்தச் சம்பவம் நடந்தது. பேருந்தில் அதிக சத்தத்துடன் பாடல்கள் ஒலித்ததால் "
        "பயணிகள் ஓட்டுநர் மற்றும் நடத்துநரிடம் புகார் அளித்தனர். இதனால் ஏற்பட்ட வாக்குவாதத்தில் ஆத்திரமடைந்த ஊழியர்கள், பேருந்தை தெக்கலூரில் நிறுத்தி "
        "பயணிகளை வலுக்கட்டாயமாக கீழே இறக்கிவிட்டனர்."}
OLD1 = {"headline_ta": "உடுமலை அரசு கலைக்கல்லூரி: 23 ஆண்டுகளுக்குப் பின் சந்தித்த முன்னாள் மாணவர்கள் ரூ.2 லட்சம் மதிப்பிலான சேவைகள்",
        "reel_script": "உடுமலை அரசு கலைக்கல்லூரியில் 23 ஆண்டுகளுக்குப் பிறகு முன்னாள் மாணவர்கள் ரூ.2 லட்சம் மதிப்பிலான சேவைகளைச் செய்துள்ளனர். 2000 முதல் 2003 "
        "கல்வியாண்டில் பயின்ற முன்னாள் மாணவ, மாணவியர் தங்கள் குடும்பத்தினருடன் சந்திப்பு விழாவில் பங்கேற்றனர். இதையடுத்து பேராசிரியர்களைக் கவுரவித்த "
        "மாணவர்கள், கல்லூரிக்கு பீரோக்கள் மற்றும் பிரிண்டர் வழங்கினர். இந்நிலையில் பழைய நினைவுகளைப் பகிர்ந்து கொண்டு மகிழ்ச்சியுடன் விழாவைக் கொண்டாடினர்."}
OLD2 = {"headline_ta": "உடுமலை அரசு கல்லூரியில் முன்னாள் மாணவர்கள் சந்திப்பு: ரூ. 2 லட்சம் மதிப்பிலான உதவி",
        "reel_script": "உடுமலை அரசு கல்லூரியில் முன்னாள் மாணவர்கள் சந்திப்பு நடைபெற்றது. 2000-2003 ஆம் ஆண்டு பயின்ற மாணவர்கள் நீண்ட ஆண்டுகளுக்குப் பிறகு "
        "சந்தித்து நெகிழ்ச்சியுடன் நினைவுகளைப் பகிர்ந்து கொண்டனர். ஆசிரியர்களைக் கௌரவித்த மாணவர்கள், கல்லூரி வளர்ச்சிக்கு ரூ. 2 லட்சம் மதிப்பிலான "
        "அடிப்படை கட்டமைப்பு வசதிகளைச் செய்து கொடுத்தனர். ஆடல், பாடல் என நிகழ்வு மகிழ்ச்சியுடன் நிறைவடைந்தது."}
DRAIN1 = {"headline_ta": "திருப்பூர் வி.ஆர்.பி.நகரில் தூர்வாரப்படாத கழிவுநீர் கால்வாய்: துர்நாற்றத்தால் மக்கள் அவதி",
          "reel_script": "திருப்பூர் வி.ஆர்.பி.நகர் பகுதியில் கழிவுநீர் கால்வாய் தூர்வாரப்படாததால் பொதுமக்கள் கடும் அவதிக்குள்ளாகி வருகின்றனர். கால்வாயில் கழிவுநீர் "
          "தேங்கி நிற்பதால் அப்பகுதி முழுவதும் துர்நாற்றம் வீசுகிறது. மாநகராட்சி நிர்வாகம் உடனடியாக நடவடிக்கை எடுக்க வேண்டும் என்று மக்கள் கோரிக்கை விடுத்துள்ளனர்."}
DRAIN2 = {"headline_ta": "திருப்பூரில் ஆக்கிரமிப்பு, கழிவுநீர் தேக்கம், தெருவிளக்கு எரியாததால் மக்கள் அவதி",
          "reel_script": "கொங்கு மெயின் ரோடு எம்.எஸ். நகரில் ஆக்கிரமிப்பு கடைகள் அதிகரித்துள்ளன. மருதாசலபுரம், கோல்டன் நகர் பகுதிகளில் கால்வாய் அடைப்பால் கழிவுநீர் "
          "தேங்கியுள்ளது. வளம்பாலம், பாளையக்காடு பகுதிகளில் தெருவிளக்குகள் எரியவில்லை. பூலுவப்பட்டி சுகாதார அலுவலகம் முன் கழிவுநீர் தேங்கியுள்ளது."}
TRAIN1 = {"headline_ta": "சேலம் வழியாக மங்களூரு – எழும்பூர் சிறப்பு ரயில்: டிசம்பர் 21, 28 பயணம்",
          "reel_script": "சேலம் வழியாக மங்களூரு முதல் சென்னை எழும்பூர் வரை சிறப்பு ரயில் இயக்கப்படுகிறது. இந்த ரயில் டிசம்பர் 21 மற்றும் 28ஆம் தேதிகளில் மங்களூரு "
          "சென்ட்ரலில் மதியம் 3 மணி 45 நிமிடத்துக்குப் புறப்படும். சேலத்துக்கு அதிகாலை 3 மணி 17 நிமிடத்துக்கு வந்து சேரும்."}
TRAIN2 = {"headline_ta": "சேலம் வழியாக ஹூப்ளி–கொல்லம் வார சிறப்பு ரயில்: டிசம்பர் 21 முதல்",
          "reel_script": "சேலம் வழியாக ஹூப்ளியிலிருந்து கொல்லத்துக்கு சிறப்பு ரயில் இயக்கப்படுகிறது. டிசம்பர் 21ஆம் தேதி முதல் ஜனவரி 11ஆம் தேதி வரை, ஒவ்வொரு திங்கள் "
          "இரவும் ஹூப்ளியில் இரவு 8:30 மணிக்குப் புறப்படும். மறுநாள் காலை 8:37 மணிக்கு சேலம் வந்தடையும்."}
ALL = [BUS1, BUS2, OLD1, OLD2, DRAIN1, DRAIN2, TRAIN1, TRAIN2]
DF = freshness.event_df([x["reel_script"] for x in ALL])
IST = timezone(timedelta(hours=5, minutes=30))


def test_the_other_papers_copy_is_seen():
    assert freshness.same_copy(BUS1, BUS2, DF, 2) and freshness.same_copy(OLD1, OLD2, DF, 10)


def test_a_like_headline_of_another_news_is_no_copy():
    assert not freshness.same_copy(DRAIN1, DRAIN2, DF, 4)
    assert not freshness.same_copy(TRAIN1, TRAIN2, DF, 0)
    assert not freshness.same_copy(BUS1, OLD2, DF, 1)


def test_a_new_step_an_old_news_and_missing_text_are_no_copy():
    arrested = dict(BUS2, headline_ta="அவிநாசி அருகே பாடல் சத்தத்தைக் குறைக்கச் சொன்ன பயணிகளை பாதியில் இறக்கிவிட்ட தனியார் பேருந்து டிரைவர் கைது")
    assert not freshness.same_copy(BUS1, arrested, DF, 5)
    assert not freshness.same_copy(BUS1, BUS2, DF, 60)
    assert not freshness.same_copy({"headline_ta": BUS1["headline_ta"]}, BUS2, DF, 2)


def _rows(monkeypatch, tmp_path, status="Posted", ticked=False):
    page = (getattr(post, "PAGES", None) or ["namakkal"])[0]      # Namakkal posts two pages from one queue
    at = lambda h: (datetime.now(IST) - timedelta(hours=h)).strftime("%d %b %Y, %H:%M")
    old = dict(BUS1, story_id="RN-1", researched=at(5), post_status=status, post_to=page)
    new = dict(BUS2, story_id="RN-2", researched=at(2), post_status="Queued", post_to=page, source="https://www.example.com/a", images="x", caption=BUS2["headline_ta"])
    others = [dict(x, story_id=f"RN-{9 + i}", researched=at(9), post_status="Queued", post_to=page) for i, x in enumerate(ALL[2:])]
    monkeypatch.setattr(post, "ALL_ROWS", [new, old] + others)
    monkeypatch.setattr(post, "_EVENT_DF", None)
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    monkeypatch.setattr(post, "owner_picked", lambda r: True)
    monkeypatch.setattr(post, "owner_ticked", lambda r: ticked)
    monkeypatch.setattr(post, "pages_of", lambda r: [page])
    return page, new


def test_an_automatically_picked_copy_is_a_duplicate(monkeypatch, tmp_path):
    _, new = _rows(monkeypatch, tmp_path)
    assert post.picked_copy(new).startswith("duplicate of RN-1")
    monkeypatch.setattr(post, "picked_wrong_district", lambda r: "")
    monkeypatch.setattr(post, "politics_hold", lambda r: "")
    assert post._skip_reason_base(new).startswith("duplicate of RN-1")


def test_the_first_copy_not_posted_yet_stops_nothing(monkeypatch, tmp_path):
    page, new = _rows(monkeypatch, tmp_path, status="Queued")
    assert post.picked_copy(new) == ""
    (tmp_path / f"20261230-024054-{page}-RN-1.json").write_text(json.dumps({"story": "RN-1"}), encoding="utf-8")      # posted, the Sheet is late
    assert post.picked_copy(new).startswith("duplicate of RN-1")


def test_a_news_ticked_by_hand_always_goes_out(monkeypatch, tmp_path):
    _, new = _rows(monkeypatch, tmp_path, ticked=True)
    assert post.picked_copy(new) == ""


def test_the_writer_refuses_the_copy_too(monkeypatch):
    import collect
    now = datetime.now(IST).strftime("%d %b %Y, %H:%M")
    recent = [dict(x, story_id=f"RN-{i}", researched=now, source=f"https://www.example.com/{i}") for i, x in enumerate([BUS1, OLD1, DRAIN1, TRAIN1])]
    monkeypatch.setattr(freshness, "same_event", lambda *a: False)      # the event test missed this pair by one word
    d = {"tamil_headline": BUS2["headline_ta"], "reel_script": BUS2["reel_script"]}
    assert collect.is_dup({"url": "https://www.example.org/new", "title": "x", "published": now}, d, recent)
    d = {"tamil_headline": DRAIN2["headline_ta"], "reel_script": DRAIN2["reel_script"]}
    assert not collect.is_dup({"url": "https://www.example.org/new2", "title": "x", "published": now}, d, recent)
