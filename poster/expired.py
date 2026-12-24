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


def headline(text):
    """owner 24 Dec: the headline of a caption = its first line that has words. A news is a power cut only when its HEADLINE says so -
    a body that only mentions மின்தடை (Erode 22 Dec "ரெப்போ வட்டி உயர்வு") sent a normal news to YouTube."""
    for ln in str(text or "").split("\n"):
        if re.search(r"[A-Za-z\u0b80-\u0bff]", ln):
            return ln
    return ""


POWER_CUT_STRICT = re.compile(r"மின்சார\S*\s*(நிறுத்த|தடை|வெட்டு)|மின்\s*(தடை|நிறுத்த|வெட்டு|விநியோக\S*\s*(நிறுத்த|தடை|துண்டி))|power\s*(cut|shut\s*down|outage)", re.I)


def power_cut_strict(text):
    """owner 17 Dec: a power-cut news only (மின்தடை / மின் நிறுத்தம் / மின்வெட்டு / power cut, also its cancellation or change) -
    unlike power_cut(), a news that only says ரத்து / cancel / postpone is NOT counted. Used for Facebook / YouTube.
    owner 24 Dec: read from the headline only."""
    return bool(POWER_CUT_STRICT.search(headline(text)))


def power_cut(text):
    """owner 5 Dec: a power cut, or its cancellation / postponement, is never dropped for age - it must be posted
    (owner 24 Dec: read from the headline only)"""
    return bool(POWER_CUT.search(headline(text))) or power_cut_strict(text)
