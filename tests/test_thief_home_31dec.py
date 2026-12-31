"""owner 31 Dec: two arrests in other districts were told because the thief comes from ours - a theft at Sembatti, Dindigul (Madurai 360) and a chain
snatched at Rajapalayam (Salem 360). The paper's dateline carried the day ('நிலக்கோட்டை, டிச. 31: ...'), so it was not read as one"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import allnews      # noqa: E402
import districtguard as g      # noqa: E402

OURS = tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",)))
HOME = next(w for w in ("நாமக்கல்", "கரூர்", "சேலம்", "ஈரோடு", "திருச்சி", "திருப்பூர்", "கோவை") if g.own_place(w + " பெண்") and not g.far_town(w, allnews))
PAPER = "https://www.dinakaran.com/district/%s_301226_2"
REPORT = ("ராஜபாளையம், டிச.30: ராஜபாளையம் அருகே சோழாபுரம் பகுதியை சேர்ந்த மூதாட்டி (65) பஸ்சில் சென்ற போது தங்க செயினை காணவில்லை என்பதை அறிந்தார். "
          "தெற்கு காவல் நிலையத்தில் 30 கிராம் எடையுள்ள செயினை யாரோ பறித்து விட்டார்கள் என்று புகார் செய்தார். இன்ஸ்பெக்டர் வழக்குப்பதிவு செய்து விசாரணை நடத்தினார். "
          "இந்நிலையில் நேற்று போலீசார் %s பகுதியை சேர்ந்த பெண்ணை கைது செய்தனர்." % HOME)


def test_the_day_in_the_dateline():
    for t in ("நிலக்கோட்டை, டிச. 31: திண்டுக்கல்", "நிலக்கோட்டை, டிச.31: திண்டுக்கல்", "நிலக்கோட்டை, டிசம்பர் 31: திண்டுக்கல்", "நிலக்கோட்டை: திண்டுக்கல்"):
        assert g.undated(t) == "நிலக்கோட்டை: திண்டுக்கல்"
    for t in ("கடந்த டிச.17ம் தேதி நடந்தது: போலீசார்", "ரூ.10, டிச", ""):
        assert g.undated(t) == t


def test_the_home_of_a_thief_does_not_make_it_our_news():
    title = f"ராஜபாளையத்தில் பஸ்சில் நகை பறித்த {HOME} பெண் கைது"
    assert g.article_problem(PAPER % "viruthunagar", title, REPORT, OURS)


def test_our_own_news_stays():
    title = f"{HOME} பகுதியில் பஸ்சில் நகை பறித்த பெண் கைது"
    text = f"{HOME}, டிச.30: {HOME} பஸ் நிலையத்தில் மூதாட்டி அணிந்திருந்த தங்க செயினை பறித்த பெண்ணை போலீசார் கைது செய்தனர். " + "அவரிடம் இருந்து 30 கிராம் எடையுள்ள செயின் பறிமுதல் செய்யப்பட்டது. " * 3
    assert g.article_problem(PAPER % OURS[0], title, text, OURS) == ""
    # somebody from here who died elsewhere: only the news of a thief or an arrest is judged this way
    assert HOME in g.event_title(f"கார் மோதி {HOME} வாலிபர் பலி") and HOME not in g.event_title(f"நகை திருடிய {HOME} வாலிபர் கைது")


def test_madurai_does_not_tell_the_theft_of_dindigul():
    f = ROOT / "poster" / "pcpages.json"
    if not f.exists():
        return
    import pcnews
    import pcpages
    pages = json.loads(f.read_text(encoding="utf-8"))
    page = (pages.get("pages") or pages).get("madurai")
    if not page or not hasattr(pcnews, "relevant"):
        return
    d = pcpages.District("madurai", page)
    art = {"url": "https://www.dinakaran.com/district/madurai_311226_2", "title": "17 பவுன் நகை திருட்டு மதுரையை சேர்ந்த ராணுவ வீரர் உள்பட 2 பேர் கைது",
           "text": "நிலக்கோட்டை, டிச. 31: திண்டுக்கல் மாவட்டம் செம்பட்டி அருகே கோடாங்கிபட்டியை சேர்ந்தவர் டிரைவர் (45). கடந்த டிச.17ம் தேதி வேலைக்கு சென்று விட்டார். "
                   "மாலையில் வீட்டில் 20 பவுன் நகை திருடு போனது தெரிந்தது. போலீசார் மதுரை மாவட்டம் அங்காடிமங்களத்தை சேர்ந்தவரை கைது செய்தனர்."}
    assert not pcnews.relevant(d, art)
    assert pcnews.relevant(d, dict(art, title="மதுரையில் 17 பவுன் நகை திருட்டு", text="மதுரை, டிச. 31: மதுரை அண்ணாநகரில் வீட்டின் பூட்டை உடைத்து 17 பவுன் நகை திருடப்பட்டது."))
