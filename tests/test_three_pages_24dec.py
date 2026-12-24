"""owner 24 Dec: Madurai / Ranipet / Kallakurichi - the job starts on time, no other district's court case on Madurai, a right fact holds no story."""
import datetime as d
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("poster", "research_free"):
    sys.path.insert(0, str(ROOT / _d))
import pcnews
import pcpages
import watchdog as W


def ist(h, m=0):
    return d.datetime(2026, 12, 24, h, m, tzinfo=W.IST).astimezone(d.timezone.utc)


def test_job_starts_every_half_hour_by_day_and_two_hourly_at_night():
    ago = lambda now, m, s="completed": [(s, now - d.timedelta(minutes=m))]
    assert W.pcpages_due(ist(10), ago(ist(10), 31)) and not W.pcpages_due(ist(10), ago(ist(10), 20))
    assert not W.pcpages_due(ist(10), ago(ist(10), 50, "in_progress"))
    assert not W.pcpages_due(ist(1), ago(ist(1), 60)) and W.pcpages_due(ist(1), ago(ist(1), 121))
    assert not W.pcpages_due(ist(10), None)      # the other repositories have no pcpages.yml
    assert 'todo.append("pcpages.yml")' in (ROOT / "poster" / "watchdog.py").read_text(encoding="utf-8")


def _rel(key, title, text):
    p = pcpages.cfg()["pages"][key]
    return pcnews.relevant(pcpages.District(key, p), {"title": title, "text": text, "url": "https://www.dailythanthi.com/news/x"})


def test_madurai_court_order_about_another_town_is_not_madurai_news():
    text = "திருச்சி மாவட்டம் திருவெறும்பூரை சேர்ந்த ஒருவர் மீது வழக்கு பதிவு செய்யப்பட்டது. " * 4
    for t in ("போக்சோ வழக்குகளில் தேவையற்ற கேள்விகள் கேட்கக்கூடாது: மதுரை ஐகோர்ட்டு உத்தரவு", "சிறுமி வழக்கு: மதுரைக் கிளை உத்தரவு",
              "சிறுமி வழக்கில் மதுரை உயர் நீதிமன்ற கிளை தீர்ப்பு"):
        assert not _rel("madurai", t, text), t
    assert _rel("madurai", "மதுரையில் ஜவுளிக்கடையில் தீ விபத்து", "மதுரை மேலமாசி வீதியில் உள்ள கடையில் தீப்பிடித்தது. " * 4)
    assert _rel("madurai", "மேலூர் கொலை வழக்கு: மதுரை ஐகோர்ட்டு உத்தரவு", "மேலூர் அருகே நடந்த கொலை வழக்கு. " * 6)


def test_only_real_mistakes_hold_a_story():
    fine = ["fact-check: The caption states the visit came first, which matches the article, so no error there.",
            "fact-check: It is consistent with the district context, so this is not an error.",
            "fact-check: The omission of the ration shop is not a wrong claim.",
            'fact-check: Slide 2 line "படுகாயமடைந்த சீனிவாசன் மருத்துவமனையில்" is an incomplete Tamil sentence lacking a verb, making its meaning unclear']
    bad = ["fact-check: The draft says 5 people died, the article says 3.",
           "fact-check: The date is no error, but the hospital name is wrong.",
           "fact-check: slides_spec hl1 contains an incomplete/unclear Tamil phrase",
           "fact-check: Slide 1 line \"5 பேர் பலி\" is incomplete and wrong: the article says 3", "fact-check: could not be run"]
    assert pcnews.real_problems(fine) == [] and pcnews.real_problems(bad) == bad
