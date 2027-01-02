"""owner 2 Jan 2027, the check of the first two days: another district's power cut (Salem RN-1220), a power cut held for five hours (Karur RN-908), a victim's
name in the headline (Coimbatore RN-1733), the exact area in a sexual offence (Erode RN-1205), a health tip as news (Coimbatore RN-1750), three news too many
(Namakkal, 2 January) and the closing line of the LINK answer. Same file on all 7 pages."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import allnews, dayplan, districtguard, factgate, noname, pocso, post, powercut  # noqa: E401,E402

PAGE = post.PAGES[0]
OURS = tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",)))
TIRUPUR_CUT = "https://www.dinamani.com/all-editions/edition-coimbatore/tiruppur/2026/Dec/31/power-outage-tomorrow-veerapandi-cg-pudur-andipalayam"
TIRUPUR_TEXT = ("திருப்பூா் மின்பகிா்மான வட்டத்துக்கு உள்பட்ட வீரபாண்டி, சி.ஜி.புதூா், ஆண்டிபாளையம் துணை மின் நிலையங்களில் பராமரிப்பு பணிகள் நடைபெறவுள்ளதால் சனிக்கிழமை "
                "(ஜனவரி 2) காலை 10 மணி முதல் மதியம் 3 மணி வரை மின் விநியோகம் இருக்காது என மின்வாரியத்தினா் தெரிவித்துள்ளனா்.")


@pytest.fixture(autouse=True)
def _link_ask(monkeypatch):
    monkeypatch.setitem(post.CONFIG, "link_ask", True)


def notice(monkeypatch, url, title, text):
    now = dt.datetime(2027, 1, 1, 8, 0, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))
    monkeypatch.setattr(allnews, "article_any", lambda u: {"title": title, "text": text, "published": "2026-12-31T21:00:00+05:30"})
    return powercut.check({"url": url, "title": title}, now.date(), now)


def test_a_shared_village_name_does_not_make_a_power_cut_ours(monkeypatch):
    got, why = notice(monkeypatch, TIRUPUR_CUT, "நாளைய மின்தடை: வீரபாண்டி, சி.ஜி.புதூா், ஆண்டிபாளையம்", TIRUPUR_TEXT)
    row = {"headline_ta": "திருப்பூர் மாநகரப் பகுதிகளில் நாளை (ஜனவரி 2) மின்தடை: வீரபாண்டி உள்ளிட்ட பகுதிகளில் காலை 10 மணி முதல் மதியம் 3 மணி வரை",
           "source": TIRUPUR_CUT, "reel_script": "திருப்பூர் மாநகரப் பகுதிகளில் நாளை மின்தடை. வீரபாண்டி, சி.ஜி.புதூர், ஆண்டிபாளையம்.", "caption": ""}
    if PAGE == "tirupur":
        assert got and not districtguard.wrong_district(row, OURS)
    else:
        assert got is None and "district" in why and districtguard.wrong_district(row, OURS)


def test_our_own_cut_on_another_district_s_page_stays(monkeypatch):
    if PAGE == "tirupur":      # the paper files Udumalai under Coimbatore
        got, why = notice(monkeypatch, "https://www.dinamalar.com/news/tamil-nadu-district-news-coimbatore/power-cut/4418600", "நாளைய மின்தடை: உடுமலை, கொழுமம்",
                          "உடுமலை, கொழுமம் துணை மின் நிலையங்களில் பராமரிப்பு பணிகள் நடைபெறுவதால் நாளை (ஜனவரி 2) காலை 9 மணி முதல் மதியம் 2 மணி வரை மின் வினியோகம் இருக்காது.")
        assert got, why
    if PAGE == "salem":      # our own Veerapandi
        got, why = notice(monkeypatch, "https://www.dinamani.com/all-editions/edition-dharmapuri/salem/2026/Dec/31/power-cut-x", "நாளைய மின்தடை: வீரபாண்டி, ஆட்டையாம்பட்டி",
                          "சேலம் மாவட்டம் வீரபாண்டி, ஆட்டையாம்பட்டி துணை மின் நிலையங்களில் பராமரிப்பு பணிகள் நடைபெறுவதால் நாளை (ஜனவரி 2) காலை 9 மணி முதல் மதியம் 2 மணி வரை மின் வினியோகம் இருக்காது.")
        assert got, why
    assert not districtguard.cut_elsewhere("https://x.in/a", "நாளைய மின்தடை: வீரபாண்டி", TIRUPUR_TEXT, OURS)      # no district in the link: judged as before


def test_the_main_town_of_the_areas_is_no_mistake():
    import cuttown
    if not any("அரவக்குறிச்சி" == t["ta"] for d in cuttown.data()["districts"].values() for t in d["towns"]):
        pytest.skip("the town is not in this page's list")
    row = {"headline_ta": "அரவக்குறிச்சி பகுதியில் நாளை (ஜனவரி 2) மின்தடை"}
    title, text = "கரூர் மாவட்டத்தில் 02-01-2027 மின்தடை: தென்னிலை மற்றும் அதனைச் சுற்றியுள்ள பகுதிகள்", "தென்னிலை துணை மின் நிலையத்தில் பராமரிப்பு. 02-01-2027 காலை 9 மணி முதல் மாலை 5 மணி வரை."
    place = "The draft incorrectly identifies the location as 'Aravakurichi' which is not mentioned in the article"
    others = ["The time 9 AM to 5 PM in Aravakurichi is wrong: the article says 2 PM", "The date for Aravakurichi is wrong", "The draft names Salem"]
    assert factgate.town_known([place, *others], row, title, text) == others
    assert factgate.town_known([place], {"headline_ta": "அரவக்குறிச்சியில் 2 பேர் கைது"}, title, text) == [place]      # only for power cuts
    assert factgate.town_known([place], row, title, "கிருஷ்ணராயபுரம் துணை மின் நிலையத்தில் பராமரிப்பு.") in ([place], [])      # 'தென்னிலை' still stands in the title
    assert factgate.town_known([place], row, "மின்தடை", "கிருஷ்ணராயபுரம் துணை மின் நிலையத்தில் பராமரிப்பு.") == [place]      # a town that has nothing to do with the areas


@pytest.mark.parametrize("head,crime", [
    ("கோவை கொடூரம்: சுவாதியின் ஆண் நண்பரிடம் போலீசார் தீவிர விசாரணை", True), ("பெண் இறப்பில் சந்தேகம்: கணவரிடம் போலீசார் விசாரணை", True),
    ("கோவை சுங்கம் மேம்பாலத்தில் கார் மோதி கொடூர விபத்து: பிளஸ் 2 மாணவர்கள் 2 பேர் பலி", False), ("குட்டையில் மூழ்கி பெண் உயிரிழப்பு: போலீசார் விசாரணை", False),
    ("மேல்நிலைப் பள்ளியில் ஆண்டு விழா: மாணவர்களுக்குப் பரிசு", False)])
def test_a_police_question_is_crime_news(head, crime):
    assert noname.is_crime(head) is crime


def test_the_victim_s_name_is_found():
    head = "கோவை கொடூரம்: சுவாதியின் ஆண் நண்பரிடம் போலீசார் தீவிர விசாரணை"
    s = {"headline": head, "headline_ta": head, "caption": head, "reel_script": "கோவையில் சுவாதி என்பவர் கொலை செய்யப்பட்ட வழக்கில் அவரது ஆண் நண்பரிடம் போலீசார் விசாரணை நடத்தி வருகின்றனர்."}
    assert "சுவாதி" in noname.named(s)
    assert "சுவாதி" not in noname.repair(dict(s))["headline_ta"]


def test_filming_a_woman_in_secret_is_told_with_the_town_only():
    head = "ஈரோடு பழைய பாளையத்தில் பெண் குளிப்பதை மொபைலில் படம் எடுத்த டிரைவர் கைது"
    s = {"headline_ta": head, "reel_script": head + " செய்யப்பட்டார்.", "slides_spec": '{"loc": "பழைய பாளையம், ஈரோடு"}',
         "caption": head + "\n📍 இடம்: பழைய பாளையம், ஈரோடு\n\nDriver arrested in Erode Palaiya Palayam for filming woman\n📍 Palaiya Palayam, Erode\n\n#Erode #PalaiyaPalayam #TamilNadu"}
    got = json.dumps(pocso.town_only(s), ensure_ascii=False)
    assert "பாளைய" not in got and "alayam" not in got and "ஈரோட்டில் பெண்" in got and "Erode" in got and "#TamilNadu" in got
    calm = {"headline_ta": "ஈரோடு பழைய பாளையத்தில் பெண்களுக்கு வீடியோ எடிட்டிங் பயிற்சி", "caption": "📍 இடம்: பழைய பாளையம், ஈரோடு", "reel_script": ""}
    assert pocso.town_only(calm) == calm
    assert pocso._english("📍 Gobichettipalayam, Erode") == "📍 Gobichettipalayam, Erode"      # a town keeps its name


def test_a_health_tip_is_no_news():
    tip = {"headline_ta": "காலையில் நாக்கில் வெள்ளைப் படலமா? அலட்சியப்படுத்தாதீர்கள் - இதற்கான காரணங்கள் மற்றும் தீர்வுகள்", "reel_script": "", "caption": "",
           "source": f"https://www.dinakaran.com/tidbits/{OURS[0]}/white-tongue"}
    assert "tip" in districtguard.wrong_district(tip, OURS)
    assert not districtguard.health_tip("https://x.in/health/camp", "அரசு மருத்துவமனையில் இலவச இதய பரிசோதனை முகாம்")


def test_a_news_without_pictures_has_its_place():
    rows = [{"headline_ta": "ஒன்று"}, {"headline_ta": "நேற்றைய செய்தி"}, {"headline_ta": "நாளை மின்தடை: பகுதிகள்"}]
    assert dayplan.no_pictures_yet(rows, {"ஒன்று", "நாளை மின்தடை: பகுதிகள்"}) == 1
    if PAGE == "namakkal":
        t = (ROOT / "research_free" / "collect.py").read_text(encoding="utf-8")
        assert 'used_ += dayplan.no_pictures_yet(bridge("autoPending")' in t


# ---- the closing line of the LINK answer
INFO, CIVIC, DEATH, FAIR = "ℹ️", "📢 மக்கள் பிரச்சனை", "🙏 பாதிக்கப்பட்ட", "⚖️ நிரூபிக்கப்படும்"


def line(head, cat="", **kw):
    return post.link_info(dict({"headline_ta": head, "category": cat, "source": "https://www.dinamalar.com/a/1"}, **kw))["line"]


@pytest.mark.parametrize("head,cat,want", [
    ("திருச்சி மன்னார்புரம் ரவுண்டானாவில் பழைய டயர்களால் உருவாக்கப்பட்ட கலைப்படைப்புகள் திறப்பு", "Civic Issues", INFO),
    ("திருச்சி கோட்டத்தில் ஜனவரி 1 முதல் புதிய ரயில் கால அட்டவணை அமல்: நேரங்கள் மற்றும் எண்கள் மாற்றம்!", "Roads & Transport", INFO),
    ("சேலம்: புத்தாண்டு விடுமுறைக்காக ஜனவரி 4 வரை சிறப்பு பஸ்கள் இயக்கம் - எந்தெந்த ஊர்களுக்கு?", "Roads & Transport", INFO),
    ("பள்ளிப்பாளையம் அருகே 5 மணி நேரத்தில் ரயில்வே சுரங்கப்பாதை அமைப்பு: 100 ஊழியர்கள் சாதனை", "Roads & Transport", INFO),
    ("கோவையில் ரூ.80 கோடியில் வெள்ளலூர் பஸ் ஸ்டாண்ட் பணி: 29ம் தேதி டெண்டர் திறப்பு", "Civic Issues", INFO),
    ("திருச்சி: 146 பயணிகளுடன் மலேசிய விமானத்தில் பறவை மோதல் - திருச்சியில் அவசர தரையிறக்கம்", "", INFO),
    ("துறையூர் அருகே ஆடுகளைக் கொல்லும் மர்ம விலங்கு: இறந்த ஆடுகளுடன் கிராம மக்கள் ஆர்ப்பாட்டம்", "", INFO),
    ("ஈரோடு மாவட்டத்தில் 12 போலீஸ் இன்ஸ்பெக்டர்கள் திடீர் இடமாற்றம்: டி.ஐ.ஜி. அதிரடி உத்தரவு", "Crime & Safety", INFO),
    ("துடியலூரில் மாயமான 11, 3 வயது சிறுமிகள்: திருச்செந்தூர் முருகன் கோயிலில் போலீசாரால் மீட்பு", "Crime & Safety", INFO),
    ("கோபி மாவட்ட சிறையில் 3 அடி அகல முள் கம்பி வேலி: கைதிகள் தப்புவதை தடுக்க நடவடிக்கை", "Crime & Safety", INFO),
    ('கோவையில் சிறப்பு டெட் தேர்வு: "பிட் அடிக்கக் கூடாது" என ஆசிரியர்களுக்கு வந்த உத்தரவால் சர்ச்சை', "Education", INFO),
    ("நாமக்கல் உழவர் சந்தையில் 2026-ஆம் ஆண்டில் ரூ.53.96 கோடிக்கு காய்கறி, பழங்கள் விற்பனை", "Weather & Agriculture", INFO),
    ("எலச்சிபாளையம் அகரம் கிராமத்தில் டிசம்பர் 31 வேளாண் கண்காட்சி: கல்லூரி மாணவர்கள் அசத்தல்", "Weather & Agriculture", INFO),
    ("திருச்சியில் பொங்கல் கரும்புக்கு ரூ. 50 விலை வழங்க விவசாயிகள் கோரிக்கை", "Weather & Agriculture", CIVIC),
    # the other way round nothing gets weaker
    ("அரவக்குறிச்சி அருகே குடிநீர் தட்டுப்பாடு: ஊராட்சி அலுவலகத்தை முற்றுகையிட்ட மக்கள்", "Civic Issues", CIVIC),
    ("ஈரோடு-பெருந்துறை சாலையில் குமலன்குட்டை அருகே புழுதி பறக்கும் மண் சாலை: வாகன ஓட்டிகள் அவதி", "Roads & Transport", CIVIC),
    ("பவானிசாகர் அணை நீர்மட்டம் 77.03 அடியாக சரிவு: பாசனத்திற்கு 600 கன அடி நீர் திறப்பு", "Weather & Agriculture", "🌧️"),
    ("டிஎன்பிஎஸ்சி குரூப் 4 தேர்வு: விண்ணப்பிக்கலாம்", "Education", "🎓"),
    ("நெகமம் அருகே ரோட்டில் விழுந்த தொழிலாளி பலி", "", DEATH), ("காட்டெருமை தாக்கி ஒருவர் பலி", "", DEATH), ("மின்சாரம் தாக்கி விவசாயி, 2 மாடுகள் பலி", "", DEATH),
    ("ஆத்தூர் அருகே லாரி மீது பஸ் மோதி விபத்து: 9 பேர் படுகாயம்", "", DEATH),
    ("சேலம் மத்திய சிறையில் டிவி ரிமோட் பேட்டரிகளை விழுங்கிய திருநங்கை கைதி: அரசு மருத்துவமனையில் அனுமதி", "Crime & Safety", FAIR),
    ("கோபி சிறையில் கேமரா உடைப்பு: கைதிகள் 2 பேர் மீது வழக்கு", "Crime & Safety", FAIR), ("ஈரோட்டில் பெண் ஊழியரை கல்லால் தாக்கிய ரயில்வே ஊழியர் கைது", "Civic Issues", FAIR),
    ("கோவை கொடூரம்: சுவாதியின் ஆண் நண்பரிடம் போலீசார் தீவிர விசாரணை", "Crime & Safety", FAIR),
    ("சிறுமுகை அருகே சுருக்கு கம்பியில் சிக்கி புலி உயிரிழப்பு: 2 பேர் கைது", "", FAIR)])
def test_the_line_fits_the_news(head, cat, want):
    assert line(head, cat).startswith(want), line(head, cat)


@pytest.mark.parametrize("head,cat", [("கரூரில் வீட்டின் முன் நிறுத்தியிருந்த டூவீலர் திருட்டு: முகமூடி அணிந்த மர்ம நபர்கள் கைவரிசை", "Crime & Safety"),
                                      ("ராசிபுரம் அருகே பள்ளி மாணவி மாயம்: போலீசார் தேடுதல்", "Crime & Safety"), ("தூய்மைப் பணியாளர் மீது தாக்குதல்: பணி புறக்கணிப்பு", "Civic Issues")])
def test_nobody_is_sent_to_the_police(head, cat):
    """owner 2 Jan 2027: 'contact the nearest police station' is not wanted any more"""
    got = line(head, cat)
    assert got == post.our_aim(PAGE) and "காவல்" not in got
    assert not any("காவல் நிலைய" in v for v in post.COMMENT_PURPOSE.values())
    assert "{" not in post.purpose_line({"headline_ta": head, "category": cat}, post.comment_kind({"headline_ta": head, "category": cat}))


def test_every_page_says_its_own_district():
    want = {"namakkal": "நாமக்கல்", "rasipuram": "நாமக்கல்", "karur": "கரூர்", "salem": "சேலம்", "erode": "ஈரோடு", "trichy": "திருச்சி", "tirupur": "திருப்பூர்", "coimbatore": "கோவை",
            "madurai": "மதுரை", "ranipet": "ராணிப்பேட்டை", "kallakurichi": "கள்ளக்குறிச்சி"}
    for p, d in want.items():
        assert post.our_aim(p) == f"📢 {d} மாவட்டச் செய்திகளை மக்களுக்குத் தெரிவித்து, விழிப்புணர்வு ஏற்படுத்துவதே எங்கள் நோக்கம்."
    assert post.our_aim("news360tn") == "📢 தமிழ்நாட்டுச் செய்திகளை மக்களுக்குத் தெரிவித்து, விழிப்புணர்வு ஏற்படுத்துவதே எங்கள் நோக்கம்."
    import linkdm
    old = {"u": "https://a.b/c", "l": "🚨 தகவல் தெரிந்தால் அருகிலுள்ள காவல் நிலையத்தைத் தொடர்புகொள்ளுங்கள்."}
    for p in [*want, "news360tn"]:      # saved with the posts of the last days: the old text becomes the new one, a line of another page its own
        for saved in (old["l"], post.our_aim("karur")):
            got = linkdm.words(dict(old, l=saved), p)
            assert post.our_aim(p) in got and "காவல்" not in got and got.count("📢") == 1
    assert CIVIC in linkdm.words(dict(old, l=post.COMMENT_PURPOSE["civic"]), "salem")      # the other 📢 line stays
