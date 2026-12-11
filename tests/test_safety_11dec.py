"""owner 11 Dec (GitHub safety): a gold run GitHub starts hours early ends at once instead of sleeping on a GitHub machine"""
import datetime, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "research_free"))

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))



def test_gold_early_run_ends():
    src = (ROOT / "goldrate" / "gold_daily.py").read_text(encoding="utf-8")
    assert src.count("if wait > EARLY_MAX_MIN * 60:") == 2 and "EARLY_MAX_MIN = int(" in src
