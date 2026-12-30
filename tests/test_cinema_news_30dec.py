"""owner 30 Dec (Coimbatore RN-1686): the cinema pages of the papers name our towns in passing; their news is ours only when it happens in a place of ours."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import allnews      # noqa: E402
import districtguard as g      # noqa: E402

OURS = tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",)))
CITY = {"நாமக்கல்": ("நாமக்கல்லில்", "Namakkal"), "கரூர்": ("கரூரில்", "Karur"), "சேலம்": ("சேலத்தில்", "Salem"), "ஈரோடு": ("ஈரோட்டில்", "Erode"),
        "திருச்சி": ("திருச்சியில்", "Trichy"), "திருப்பூர்": ("திருப்பூரில்", "Tiruppur"), "கோவை": ("கோவையில்", "Coimbatore")}
NAME = next(n for n in CITY if allnews.has_place(n))
THERE, EN = CITY[NAME]
WAGES = ("திரைப்படத் தொழிலாளர்களின் ஊதிய உயர்வு தொடர்பான பேச்சுவார்த்தைகள் நிறைவடைந்து, ஊதிய உயர்வு ஒப்பந்தங்கள் கையெழுத்தாகியுள்ளது. இந்த ஒப்பந்தங்கள் "
         "அடங்கிய புத்தகம் அச்சிடப்பட்டு ஜன. 2ம் தேதி வெளியிடப்பட உள்ளது. " + NAME + " சம்பவத்துக்கு சினிமாவை காரணமாக கூற முடியாது என்றார்.")
CINEMA = ("https://cinema.dinamalar.com/news/kollywood/a/1", "https://www.dinamani.com/cinema/cinema-news/2026/Nov/21/a", "https://tamil.samayam.com/tamil-cinema/movie-news/a")


def problem(url, title, text):
    return g.article_problem(url, title, text, OURS)


def test_a_film_news_that_names_our_town_in_passing_is_refused():
    for url in CINEMA:
        assert "cinema news" in problem(url, NAME + " சம்பவத்துக்கு சினிமா காரணமா?", WAGES), url


def test_a_film_news_that_happens_here_stays():
    here = THERE + " நடந்த படப்பிடிப்பில் நடிகர் பங்கேற்றார். ரசிகர்கள் திரண்டு வந்து அவரைப் பார்த்தனர். " + WAGES
    assert "cinema news" not in problem(CINEMA[0], "படப்பிடிப்பு", here)
    assert "cinema news" not in problem("https://timesofindia.indiatimes.com/entertainment/news/a", "Two actors got married in " + EN, "The wedding took place this morning. " * 8)


def test_other_pages_of_a_paper_are_not_touched():
    assert "cinema news" not in problem("https://www.dinamalar.com/news/tamil-nadu-news/a/1", NAME + " சம்பவம்", WAGES)
    assert not g.CINEMA_URL.search("https://cinema.vikatan.com/arts/age-no-barrier-salems-gunasekaran")
