"""owner 29 Dec: ONE news score learned from the reels of all 7 district pages together (Namakkal, Salem, Erode, Karur, Trichy, Tiruppur,
Coimbatore). A page alone has too few reels of one kind of news to learn its headline words; the seven together have about 4,400 in 35 days.
Backtest on the news that can be a reel or a poster (no crime / accident / power cut), learned on older reels and tested on later ones:
rank match with the real views 0.11 -> 0.45 (14-19 Dec, 525 reels) and 0.17 -> 0.36 (20-27 Dec, 649 reels); the 57% kept as reels had
12-17% more views. poster/post.py uses it for 'reel or poster' and for the order of the ready news (learned.news_score); the pick from the
papers' own headlines keeps the page's own engine (not proven there).

How: views of a reel / the page's usual views (median of the 61 reels around it) -> logarithm -> a ridge fit on the headline's words
(first 6 letters of each Tamil word) and its topic. No AI, no key, no extra package. poster/insights.py calls update(): the page's own
history is read from this repository, the other six from their public repositories, at most every REFRESH_H hours; the result is
poster/insights/shared_score.json. Too little data or any error keeps the last file, and a file older than STALE_D days is not used
(the page's own engine decides then, as before). The same file in every repository."""
import datetime
import json
import math
import os
import pathlib
import re
import statistics

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "poster" / "insights" / "shared_score.json"
OWN = HERE.parent / "poster" / "insights" / "history.json"
RAW = "https://raw.githubusercontent.com/news360-tn/{}-autopost/main/poster/insights/history.json"
REPOS = {"news360": "namakkal", "salem360": "salem", "erode360": "erode", "karur360": "karur", "trichy360": "trichy",
         "tirupur360": "tirupur", "coimbatore360": "coimbatore"}
DAYS, MIN_AGE_H = 35, 48      # the reels learned: 2 to 35 days old
LAM, MIN_WORD = 12.0, 4       # the shrink of every effect; a word counts from 4 reels on
MIN_PAGES, MIN_REELS = 5, 1500
REFRESH_H, STALE_D = 12, 10
NOT_NEWS = re.compile(r"ராசி\s?பலன்|தங்கம்?,? (?:விலை|வெள்ளி)|தங்க விலை|டாப்\s?5|Top 5|GoldRate|Rasipalan", re.I)
_DATA = {}


def log(*a):
    print("shared news score:", *a, flush=True)


def words(head):
    """the headline's Tamil words as 6-letter stems ('கொள்ளையர்கள்' / 'கொள்ளை' meet), once each"""
    return sorted({w[:6] for w in re.findall(r"[\u0b80-\u0bff]{3,}", (head or "").split("\n")[0])})


def _when(t):
    return datetime.datetime.fromisoformat(str(t).replace("Z", "+00:00").replace("+0000", "+00:00"))


def reels(hist, page, now, days=DAYS):
    """a page's news reels of the learning window, oldest first: [(time, headline, log of views / the page's usual views)]"""
    got = []
    for r in hist.values():
        try:
            if r.get("page") != page or r.get("type", "REELS") != "REELS" or not (r.get("views") or 0) > 0:
                continue
            t = _when(r["t"])
            if not MIN_AGE_H <= (now - t).total_seconds() / 3600 <= days * 24:
                continue
            got.append((t, str(r.get("caption") or "").split("\n")[0].strip(), float(r["views"])))
        except Exception:
            continue
    got.sort()
    out = []
    for i, (t, h, v) in enumerate(got):
        near = [x[2] for x in got[max(0, i - 30):i + 31]]
        if len(near) >= 15 and h and not NOT_NEWS.search(h):
            out.append((t, h, max(-2.0, min(3.0, math.log(v / statistics.median(near))))))
    return out


def fit(rows, topic, sweeps=80, lam=None):
    """rows [(headline, target)] -> {"mu", "words", "topics"}: ridge regression, one effect after another until nothing moves"""
    feats = [["w" + w for w in words(h)] + ["t" + topic(h)] for h, _ in rows]
    count = {}
    for f in feats:
        for x in f:
            count[x] = count.get(x, 0) + 1
    where = {}
    for i, f in enumerate(feats):
        for x in f:
            if x[0] == "t" or count[x] >= MIN_WORD:
                where.setdefault(x, []).append(i)
    mu = sum(y for _, y in rows) / len(rows)
    left = [y - mu for _, y in rows]
    eff = dict.fromkeys(where, 0.0)
    for _ in range(sweeps):
        moved = 0.0
        for x, idx in where.items():
            old = eff[x]
            new = (sum(left[i] for i in idx) + len(idx) * old) / (len(idx) + (lam or LAM))
            d = new - old
            if d:
                eff[x] = new
                moved = max(moved, abs(d))
                for i in idx:
                    left[i] -= d
        if moved < 5e-4:
            break
    return {"mu": round(mu, 4), "words": {k[1:]: round(v, 3) for k, v in eff.items() if k[0] == "w" and abs(v) >= .001},
            "topics": {k[1:]: round(v, 3) for k, v in eff.items() if k[0] == "t"}}


def predict(model, head, topic):
    """how much more (+) or less (-) than usual a news of this headline is watched, as a logarithm; 0 = like the pages' average news"""
    w = model.get("words") or {}
    return round(sum(w.get(x, 0.0) for x in words(head)) + (model.get("topics") or {}).get(topic(head), 0.0), 3)


def build(hists, own, now, topic, days=DAYS):
    """hists {page: history} -> the saved block, or None with too little data"""
    data = {p: reels(h, p, now, days) for p, h in hists.items()}
    data = {p: v for p, v in data.items() if len(v) >= 60}
    rows = [(h, y) for p in sorted(data) for _, h, y in data[p]]
    if len(data) < MIN_PAGES or len(rows) < MIN_REELS or own not in data:
        return None
    return dict(fit(rows, topic), updated=now.isoformat(timespec="minutes"), reels=len(rows), pages={p: len(v) for p, v in sorted(data.items())})


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def _age_h(d, now):
    try:
        return (now - _when(d["updated"])).total_seconds() / 3600
    except Exception:
        return 1e9


def _read(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:
        return {}


def own_page(hist):
    """the district page this repository belongs to: the main page with the most reels in its own history"""
    n = {}
    for r in hist.values():
        n[r.get("page")] = n.get(r.get("page"), 0) + 1
    return max((p for p in REPOS.values() if p in n), key=n.get, default="")


def update(now=None, get=None, force=False):
    """called by poster/insights.py after the page's own history is saved. Never raises."""
    if os.environ.get("SHARED_SCORE_OFF") == "1":      # the tests: no download and no change to the real file
        return False
    try:
        now = now or _now()
        if not force and _age_h(_read(OUT), now) < REFRESH_H:
            return False
        import learned
        hist = _read(OWN)
        own = own_page(hist)
        if not own:
            return False
        hists = {own: hist}
        for repo, page in REPOS.items():
            if page == own:
                continue
            try:
                if get:
                    hists[page] = get(repo)
                else:
                    import requests
                    from pathlib import Path as _Here      # noqa: E402
                    from sys import path as _path      # noqa: E402
                    _path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
                    import safeerr      # noqa: E402,F401 - errors without the token (public logs)
                    r = requests.get(RAW.format(repo), timeout=40)
                    r.raise_for_status()
                    hists[page] = r.json()
            except Exception as e:
                log(repo, "not read:", type(e).__name__)
        d = build(hists, own, now, learned.topic)
        if not d:
            log("too little data, the last file stays")
            return False
        tmp = OUT.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, OUT)
        _DATA.clear()
        log(f"learned from {d['reels']} reels of {len(d['pages'])} pages, {len(d['words'])} words")
        return True
    except Exception as e:
        log("not updated, the last file stays:", type(e).__name__, str(e)[:120])
        return False


def load(now=None):
    """the saved score, {} when it is missing, too old or switched off (env SHARED_SCORE_OFF=1: the tests of the older rules)"""
    if os.environ.get("SHARED_SCORE_OFF") == "1":
        return {}
    if "d" not in _DATA:
        d = _read(OUT)
        _DATA["d"] = d if d.get("words") and _age_h(d, now or _now()) <= STALE_D * 24 else {}
    return _DATA["d"]


def score(head):
    """the score of a headline, None when there is no usable file"""
    d = load()
    if not d or not (head or "").strip():
        return None
    import learned
    return predict(d, head, learned.topic)
