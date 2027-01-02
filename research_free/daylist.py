"""owner 31 Dec: every news of the district found in a round is remembered here (headline, link, paper), also the ones that are not written. The 4 PM e-mail
(news360 poster/evening.py) lists the ones that were not posted, so that the owner can make them by hand. Kept 3 days; never raises.
owner 2 Jan 2027: what leaves the list is kept in <list>_old.json until it is 10 days old (written once a day), and find() tells which news a post made by hand
is about, from its caption: who asks for the LINK there gets the paper's report too (poster/linkdm.py).
Same file on all 7 pages."""
import collections
import csv
import datetime
import hashlib
import json
import math
import re
from pathlib import Path

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
FILE = Path(__file__).resolve().parent / "archive" / "day_list.json"
KEEP_DAYS = 3
OLD_DAYS = 10


def key_of(url):
    return hashlib.sha1(str(url or "").strip().encode()).hexdigest()[:12]


def _read(f):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write(f, d):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


def old_file(f):
    return Path(f).with_name(Path(f).stem + "_old.json")


def add(items, file=None, now=None):
    """items: dicts with url, title and (when known) source, published. A news seen before keeps its first time."""
    try:
        f, now = Path(file or FILE), now or datetime.datetime.now(IST)
        d = _read(f)
        for it in items or []:
            url, title = str(it.get("url") or "").strip(), " ".join(str(it.get("title") or "").split())
            if url.startswith("http") and len(title) > 8:
                d.setdefault(key_of(url), {"t": title[:220], "u": url, "s": str(it.get("source") or "")[:60], "p": str(it.get("published") or "")[:16],
                                           "at": now.isoformat(timespec="seconds")})
                if it.get("event"):      # owner 2 Jan 2027: what the article says of the event (samenews.py), so that one event is posted once
                    d[key_of(url)]["e"] = it["event"]
        day = lambda n: f"{now - datetime.timedelta(days=n):%Y-%m-%d}"      # noqa: E731
        gone = {k: v for k, v in d.items() if str(v.get("at") or "")[:10] < day(KEEP_DAYS)}      # a whole day at once: the older file changes once a day
        if gone:
            _write(old_file(f), {k: v for k, v in {**_read(old_file(f)), **gone}.items() if str(v.get("at") or "")[:10] >= day(OLD_DAYS)})
        d = {k: v for k, v in d.items() if k not in gone}
        _write(f, d)
        return len(d)
    except Exception as e:
        print("the day's news list was not saved:", str(e)[:120], flush=True)
        return 0


def kept(file=None):
    """{key: news} of the last 10 days"""
    f = Path(file or FILE)
    return {**_read(old_file(f)), **_read(f)}


# ---- which news is this post about? Tried on 2 Jan 2027 with the 360 posts of 30 Dec to 2 Jan: no wrong link. A wrong link is worse than none
DAYS = 4          # a post is made from a news found at most so many days before it
HEAD = 400        # the start of the caption tells the news; the long text below has every common word
SCORE, TITLE, WORTH, SECOND = 1.1, .6, 12, .65      # together, share of the paper's headline found in the caption, rare words in common, the next news at most this part
_COUNT = {"இரு": "2", "இரண்டு": "2", "மூவ": "3", "மூன்று": "3", "நால்வ": "4", "நான்கு": "4", "ஐவ": "5", "ஐந்து": "5"}
_CUT = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்த")


def _words(t):
    """the beginnings of the words (a Tamil word changes at its end), numbers of two digits and more, English words; no hashtags, no links"""
    t = re.sub(r"#\S+|https?://\S+", " ", str(t or "").replace("ா்", "ர்"))
    return ({w[:5] if len(w) > 5 else w.rstrip("்") for w in re.findall(r"[\u0B80-\u0BFF]{3,}", t)}
            | {w.replace(",", "") for w in re.findall(r"\d[\d,.]*\d", t)} | {w.lower() for w in re.findall(r"[A-Za-z]{3,}", t)})


def _numbers(t):
    return set(re.findall(r"\d+", str(t or "").replace(",", "")))


def _same(a, b):
    """two papers' headlines of one event: the same words, and no other figure or place"""
    import allnews
    x, y, m, n, p, q = _words(a), _words(b), _numbers(a), _numbers(b), set(allnews.places_in(a)), set(allnews.places_in(b))
    return not (m and n and not m & n) and not (p and q and not p & q) and len(x & y) >= 3 and len(x & y) / min(len(x), len(y)) >= .7


def _agrees(title, caption):
    """every number and every place of the paper's headline stands in the caption"""
    import allnews
    told = _numbers(caption) | {n for w, n in _COUNT.items() if re.search(r"(?<![\u0B80-\u0BFF])" + w, caption)}
    return not _numbers(title) - told and not set(allnews.places_in(title)) - set(allnews.places_in(caption))


def _time(v):
    t = datetime.datetime.fromisoformat(re.sub(r"\+0000$|Z$", "+00:00", str(v).replace(" ", "T")))
    return t if t.tzinfo else t.replace(tzinfo=IST)


def _offered(f, posted):
    """{link: news + "heads"} found in the days before this post: the lists of the days and the written news of the month's archive (our own headline too)"""
    out = {}
    for v in kept(f).values():
        out.setdefault(v["u"], dict(v, heads=[]))["heads"].append(v["t"])
    for m in {f"{posted.astimezone(IST) - datetime.timedelta(days=n):%Y-%m}" for n in (0, DAYS)}:
        try:
            rows = list(csv.DictReader((f.parent / f"{m}.csv").read_text(encoding="utf-8").splitlines()))
        except OSError:
            continue
        for r in rows:
            if str(r.get("status") or "").startswith("filed") and str(r.get("url") or "").startswith("http"):
                made = "" if r.get("source") == "manual link" else r.get("source") or ""
                v = out.setdefault(r["url"], dict(u=r["url"], s=made, p=r.get("published") or "", at=r.get("collected_ist"), heads=[]))
                v["heads"] += [h for h in (r.get("story"), r.get("title")) if h and h not in v["heads"]]
    near = lambda v: -12 <= (posted - _time(v["at"])).total_seconds() / 3600 <= DAYS * 24      # noqa: E731
    return {u: v for u, v in out.items() if v["heads"] and v.get("at") and near(v)}


def find(caption, posted, file=None):
    """the news {t, u, s, p} a post is about, from its caption (`posted` = its time), or None when it is not clear: no news has most of its headline in the
    caption, a second news fits nearly as well, a number or a place of the headline is missing. Never for a power cut (every notice has the same words)"""
    try:
        caption, found = str(caption or ""), {}
        if len(caption) < 20 or _CUT.search(caption[:200]):
            return None
        found = _offered(Path(file or FILE), _time(posted))
        words = {u: [(h, _words(h)) for h in v["heads"]] for u, v in found.items()}
        df = collections.Counter(w for hs in words.values() for w in set().union(*(t for _, t in hs)))
        n = max(len(found), 150)
        worth = lambda ws: sum(math.log((n + 1) / (df.get(w, 0) + .5)) for w in ws)      # noqa: E731
        top = next((x for x in caption.split("\n") if x.strip()), "")
        mine, text, rank = _words(top), _words(caption[:HEAD]), []
        for u, hs in words.items():
            for h, t in hs:
                if len(t) >= 3 and mine:
                    a, b, c = worth(t & text) / worth(t), worth(mine & t) / worth(mine), worth(mine & t) / worth(t)
                    rank.append((a + (2 * b * c / (b + c) if b + c else 0), a, worth(t & text), h, u))
        rank.sort(key=lambda x: -x[0])
        if not rank:
            return None
        score, share, rare, head, url = rank[0]
        second = next((x[0] for x in rank if x[4] != url and not (_same(head, x[3]) and _agrees(x[3], caption))), 0)
        if score < SCORE or share < TITLE or rare < WORTH or second > SECOND * score or not _agrees(head, caption):
            return None
        if "news.google." in url:      # the paper's own address of the same report, when it is in the list too
            url = next((x[4] for x in rank if "news.google." not in x[4] and x[0] >= .9 * score and _same(head, x[3]) and _agrees(x[3], caption)), url)
        return {k: found[url].get(k) or "" for k in ("u", "s", "p")} | {"t": head}
    except Exception as e:
        print("the news of a post made by hand was not looked up:", str(e)[:100], flush=True)
        return None
