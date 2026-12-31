"""owner 31 Dec: every news of the district found in a round is remembered here (headline, link, paper), also the ones that are not written. The 5 PM e-mail
(news360 poster/evening.py) lists the ones that were not posted, so that the owner can make them by hand. Kept 3 days; never raises.
Same file on all 7 pages."""
import datetime
import hashlib
import json
from pathlib import Path

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
FILE = Path(__file__).resolve().parent / "archive" / "day_list.json"
KEEP_DAYS = 3


def key_of(url):
    return hashlib.sha1(str(url or "").strip().encode()).hexdigest()[:12]


def add(items, file=None, now=None):
    """items: dicts with url, title and (when known) source, published. A news seen before keeps its first time."""
    try:
        f, now = Path(file or FILE), now or datetime.datetime.now(IST)
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            d = {}
        for it in items or []:
            url, title = str(it.get("url") or "").strip(), " ".join(str(it.get("title") or "").split())
            if url.startswith("http") and len(title) > 8:
                d.setdefault(key_of(url), {"t": title[:220], "u": url, "s": str(it.get("source") or "")[:60], "p": str(it.get("published") or "")[:16],
                                           "at": now.isoformat(timespec="seconds")})
        cut = (now - datetime.timedelta(days=KEEP_DAYS)).isoformat()
        d = {k: v for k, v in d.items() if str(v.get("at") or "") >= cut}
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        return len(d)
    except Exception as e:
        print("the day's news list was not saved:", str(e)[:120], flush=True)
        return 0
