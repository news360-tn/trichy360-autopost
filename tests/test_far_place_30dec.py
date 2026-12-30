"""owner 30 Dec: Salem 360 told the rotting paddy of 'ஆத்தூர், செங்கல்பட்டு' as Salem's Attur (RN-1173), like eight 'கொளத்தூர், சென்னை' stories before
it: the other district did not stand right before the town, so the same-name check let it through. The story's own place line decides."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import allnews      # noqa: E402
import post      # noqa: E402
import samename      # noqa: E402

ME = samename.own()
OURS = samename.DISTRICTS[ME][0]
PLACES = [p for p in sorted(allnews.CANON_PLACES) if len(p) >= 6 and p.endswith(("பட்டி", "பாளையம்", "புரம்", "கோட்டை", "மலை")) and " " not in p
          and allnews.places_in(p) == {p}][:8]


def row(place, loc, caption="", script=None):
    return {"headline_ta": f"{place} சேமிப்பு கிடங்கில் 6 மாதமாக தேங்கி கிடக்கும் நெல் மூட்டைகள்: விவசாயிகள் வேதனை", "source": "", "location": "",
            "reel_script": script if script is not None else f"{place} கிராமத்தில் உள்ள திறந்தவெளி கிடங்கில் நெல் மூட்டைகள் வீணாகின்றன. மேலும் செய்திகளுக்கு {OURS} த்ரீ சிக்ஸ்டி பக்கத்தை பின்தொடருங்கள்.",
            "caption": caption + f"\n\n#{OURS}", "slides_spec": json.dumps({"loc": loc}, ensure_ascii=False)}


@pytest.mark.parametrize("place", PLACES)
def test_the_place_line_names_a_far_district(place):
    assert post.picked_wrong_district(row(place, f"{place}, செங்கல்பட்டு"))
    assert post.picked_wrong_district(row(place, "", caption=f"📍 இடம்: {place}, அச்சிறுபாக்கம் பகுதி, செங்கல்பட்டு மாவட்டம்"))


@pytest.mark.parametrize("place", PLACES)
def test_the_first_lines_name_a_far_district(place):
    head = row(place, "")["headline_ta"]
    assert samename.elsewhere(head, f"{place} கிடங்கில் நெல் வீணாகிறது. செங்கல்பட்டு மாவட்டத்தில் 150 கொள்முதல் நிலையங்கள் உள்ளன.")


@pytest.mark.parametrize("place", PLACES)
def test_our_own_news_stays(place):
    assert post.picked_wrong_district(row(place, f"{place}, {OURS}")) == ""
    assert post.picked_wrong_district(row(place, place)) == ""
    head = row(place, "")["headline_ta"]
    assert samename.elsewhere(head, f"{place} கிடங்கில் நெல் வீணாகிறது. {OURS} மாவட்டத்தில் விளைந்த நெல் செங்கல்பட்டு மாவட்டத்தில் விற்கப்படும்.") == ""
    assert samename.elsewhere(head, f"{place} கிடங்கில் திருட்டு. செங்கல்பட்டு மாவட்டம் மதுராந்தகத்தைச் சேர்ந்த ஒருவர் கைது.") == ""
    # a statement about us made in Chennai is ours
    assert samename.place_elsewhere(head, "", ("சென்னை",)) == ""


def test_vellore_of_namakkal_is_no_far_district():
    assert samename.place_elsewhere("பரமத்தி வேலூரில் பூக்கள் விலை உயர்வு", "", ("பரமத்தி வேலூர்",)) == ""
