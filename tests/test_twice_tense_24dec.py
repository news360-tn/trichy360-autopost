"""owner 24 Dec (Rasipuram RN-1456): the same verb in two tenses side by side is said once; no gap in the caption where the paper's name was."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _d in ("research_free", "poster"):
    sys.path.insert(0, str(ROOT / _d))
import names
import post


def test_two_tenses_side_by_side_become_one():
    assert names.undouble("பலகையும் வைக்கப்பட்டது வைக்கப்பட்டுள்ளது. அடுத்து") == "பலகையும் வைக்கப்பட்டுள்ளது. அடுத்து"
    assert names.undouble("பலர் பாதிக்கப்பட்டனர் பாதிக்கப்பட்டுள்ளனர்.") == "பலர் பாதிக்கப்பட்டுள்ளனர்."
    assert names.undouble("அவர்கள் ஆய்வு செய்தனர் செய்துள்ளனர்.") == "அவர்கள் ஆய்வு செய்துள்ளனர்."


def test_two_different_verbs_or_sentences_stay():
    for t in ("கடை மூடப்பட்டது. மூடப்பட்டுள்ளது என்றனர்.", "பலகை வைக்கப்பட்டது அகற்றப்பட்டுள்ளது.", "அவர் அளித்தனர் அளித்துள்ளார்."):
        assert names.undouble(t) == t


def test_no_gap_where_the_paper_name_was():
    row = {"caption": "இது குறித்து தினகரன் நாளிதழில் செய்தி வெளியானது.\n\n#Namakkal360 #Namakkal"}
    post.clean_caption(row)
    cap = row["caption"]
    assert "தினகரன்" not in cap and "குறித்து நாளிதழில்" in cap and "\n" in cap
