"""owner 30 Dec: (1) a town name that exists twice - Coonoor's கொல்லிமலை on Namakkal 360 (RN-1599), Kerala's சிவகிரி on Erode 360 (RN-1164), the Chennai seat
கொளத்தூர் on Salem 360 (RN-1182); (2) a news our own fact check refuses never stops the page (Trichy RN-774); (3) the checker does not judge the
article with its own old knowledge."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import allnews      # noqa: E402
import daynote      # noqa: E402
import districtguard as g      # noqa: E402
import post      # noqa: E402
import samename      # noqa: E402

OURS = tuple(getattr(allnews, "DISTRICT_SLUGS", ("namakkal",)))
CASES = {      # town: (the other place, our own place)
    "கொல்லிமலை": ("குன்னுார் கொல்லிமலையில் கோத்தர் இன மக்கள் வரல்தாவ் நிகழ்ச்சி நடத்தினர்.", "கொல்லிமலையில் வல்வில் ஓரி விழா நடந்தது. நீலகிரி, கொல்லிமலை மலைப்பகுதிகளில் மழை பெய்தது."),
    "சிவகிரி": ("வர்கலாவில் உள்ள சிவகிரி மடத்தில் கேரள முதல்வர் புனிதப் பயணத்தை தொடங்கி வைத்தார்.", "சிவகிரி அருகே தோட்டத்து வீட்டில் நகை திருட்டு நடந்தது. போலீசார் விசாரிக்கின்றனர்."),
    "கொளத்தூர்": ("கொளத்தூர், அம்பாசமுத்திரம் தொகுதிகளில் இடைத்தேர்தல் நடக்க உள்ளது.", "கொளத்தூர் அருகே காவிரி ஆற்றில் மூழ்கி வாலிபர் உயிரிழந்தார். போலீசார் விசாரிக்கின்றனர்."),
    "ஆத்தூர்": ("அச்சிறுபாக்கம் அருகே ஆத்தூரில் நெல் மூட்டைகள் தேங்கின.", "ஆத்தூரில் மரவள்ளி விலை உயர்ந்தது. விவசாயிகள் மகிழ்ச்சி அடைந்தனர்.")}


@pytest.mark.parametrize("town", list(CASES))
def test_a_name_that_exists_twice(town):
    other, own = CASES[town]
    assert town[:-1] not in samename.without_doubles(["", other])[1]
    assert samename.without_doubles([own])[0] == own
    if allnews.has_place(town):      # the page this town belongs to
        url = "https://www.example.com/news/1"
        assert g.no_place_of_ours(url, (other,), OURS) is True
        assert g.no_place_of_ours(url, (own,), OURS) is False


def test_a_place_line_outside_the_state():
    town = next((t for t in CASES if allnews.has_place(t)), None)
    if not town:
        pytest.skip("no such town on this page")
    assert "outside the state" in samename.place_elsewhere(f"{town} கால்வாய் திட்டம்", "பணிகள் நடக்கின்றன.", (f"{town}, கேரளா",))
    assert samename.place_elsewhere(f"{town} கால்வாய் திட்டம்", "பணிகள் நடக்கின்றன.", (town,)) == ""


def test_the_page_name_with_the_whole_state_is_no_place():
    assert g.bare_page_place("Salem district and Tamil Nadu") and g.bare_page_place("Erode district")
    assert not g.bare_page_place("Bhavani, Erode district")


@pytest.mark.parametrize("flag,drop", [
    ("The article states that the Tamilaga Vettri Kazhagam (TVK) party is in power, which is a significant factual error as the article does not mention this and it contradicts the current political reality of the state.", True),
    ("The article mentions that the TVK party is in power, which is a factual error as the article does not state this and it contradicts current real-world facts.", True),
    ("The reel_script says 5 people died, but the article states 3.", False),
    ("The draft contradicts the actual facts of the article: the article says the bus was empty.", False),
    ("The caption claims the minister opened the bridge; the article mentions the collector.", False)])
def test_the_checker_uses_the_article_and_not_its_own_knowledge(flag, drop):
    assert daynote.fine(flag) is drop


def test_the_checker_is_told_so():
    import run
    assert "only source of truth" in run.CHECK


@pytest.fixture
def failing(monkeypatch, tmp_path):
    paused = []
    monkeypatch.setattr(post, "CACHE", tmp_path)
    monkeypatch.setattr(post, "ig_pause", lambda *a, **k: paused.append(a))
    monkeypatch.setattr(post, "log", lambda *a, **k: None)
    monkeypatch.setattr(post, "is_power_cut", lambda r: False)
    monkeypatch.setitem(sys.modules, "errnote", type(sys)("errnote"))
    sys.modules["errnote"].note = lambda *a, **k: None
    return paused


@pytest.mark.parametrize("why", ["Fact check: could not correct fact-check: the number differs", "Reel check failed: no voice",
                                 "Instagram 1/media: {'message': 'The caption was too long.', 'code': 36004}"])
def test_one_refused_news_does_not_stop_the_page(failing, why):
    post.report_failure({"story_id": "RN-1", "row": 1}, "reel", why)
    assert failing == []
    assert post.retry_waits("RN-1") and not post.retry_waits("RN-2")


def test_an_instagram_error_still_pauses_the_page(failing):
    post.report_failure({"story_id": "RN-1", "row": 1}, "reel", "upload refused (HTTP 400): ProcessingFailedError")
    assert len(failing) == 1
