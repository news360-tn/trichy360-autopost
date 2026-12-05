"""5 Dec: news filed more than 24 hours ago is never posted. Each one gets its own status 'expired' (not 'skipped' and not
'posted'), written to poster/expired/<platform>-<page>-<story>.json. Writing the marker never raises."""
import datetime as dt
import json
from pathlib import Path

DIR = Path(__file__).resolve().parent / "expired"


def mark(platform, page, key, why):
    try:
        DIR.mkdir(parents=True, exist_ok=True)
        f = DIR / f"{platform}-{page}-{key}.json"
        if f.exists():
            return
        f.write_text(json.dumps({"status": "expired", "platform": platform, "page": page, "story": key, "why": why,
                                 "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    except Exception:
        pass
