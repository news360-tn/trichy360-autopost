"""5 Dec: news filed more than 24 hours ago is never posted. Each one gets its own status 'expired' (not 'skipped' and not
'posted'), written to poster/expired/<platform>-<page>-<story>.json. Writing the marker never raises."""
import datetime as dt
import json
import re
from pathlib import Path

DIR = Path(__file__).resolve().parent / "expired"


def mark(platform, page, key, why):
    """True when the story is marked now, False when it was marked before (owner 9 Dec: the Sheet is told once)"""
    try:
        DIR.mkdir(parents=True, exist_ok=True)
        f = DIR / f"{platform}-{page}-{key}.json"
        if f.exists():
            return False
        f.write_text(json.dumps({"status": "expired", "platform": platform, "page": page, "story": key, "why": why,
                                 "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}, ensure_ascii=False, indent=1),
                     encoding="utf-8")
        return True
    except Exception:
        return False


POWER_CUT = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்த|மின்\s*வெட்டு|power\s*(cut|shut)|ரத்து|ரத்தா|ஒத்தி\s*வை|நிறுத்தி\s*வைப்பு|"
                       r"தள்ளி\s*வை|நடைபெறாது|postpone|cancel|rescheduled", re.I)


def power_cut(text):
    """owner 5 Dec: a power cut, or its cancellation / postponement, is never dropped for age - it must be posted"""
    return bool(POWER_CUT.search(str(text or "")))
