"""31 Dec (15 posts a day, at most 3 of them crime - the same file on all 7 pages): HOW MANY news a collection round writes.

  places      the day's news follow config news_poster.round_top ("0=2,4=4,8=3,12=2,16=2,20=2" = 15 a day). A round may write what is still
              open up to its own time and one more (a draft may be refused); the news posted today and the news still waiting are counted
              (taken). So the best news of a round is out 15 minutes apart, nothing waits for hours behind older news and the evening has its
              places. Simulated with 15 minutes between posts: written to posted 15 minutes in the middle; without counting the waiting news
              the 15 places were full at 10 in the morning and the evening's news waited for the next day.
  crime       at most crime_max (3) crime news a day are posted, so only one more than that is written (at most 2 a round). Before, EVERY crime
              news was written on top of the round's count: a simulated Coimbatore day wrote 13 crime news of 18 and could post 5 in all.
  must        a must topic (most views on the page) still goes first, but inside the round's count and in at most half of its places.
Switched on with news_poster.on + posting.gap_for_all in poster/config.json."""
import datetime
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def plan():
    """the news_poster settings while the 15-a-day plan is on, else {}"""
    try:
        c = json.loads((HERE.parent / "poster" / "config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}
    p = c.get("news_poster") or {}
    on = (os.environ.get("NEWS_POSTER") or str(int(p.get("on") is True))) == "1" and (c.get("posting") or {}).get("gap_for_all")
    return p if on and p.get("round_top") else {}


def is_crime(title):
    try:
        import noname
        return bool(noname.is_crime(str(title or "")))
    except Exception:
        return False


def taken(rows, page, now=None):
    """places of today that are used: the news posted today on `page` and the ready news of the last 24 hours still waiting for its turn (`rows` = the
    bridge's queue); power cuts are left out, and a news that is held or already posted does not wait. None = not known (then: written today)"""
    try:
        sys.path.insert(0, str(HERE.parent / "poster"))
        import post
        now = now or datetime.datetime.now(post.IST)
        n = post.news_today(page, now) - post.cuts_today(page, now)
        for r in rows:
            at = post.filed_at(r)
            if not at or not 0 <= (now - at).total_seconds() <= 24 * 3600 or r.get(page + "_link") or page not in post.pages_of(r):
                continue
            if post.is_power_cut(r) or list(post.POSTED_DIR.glob(f"*-{page}-{r.get('story_id')}.json")) or post.skip_reason(r):
                continue
            n += 1
        return n
    except Exception as e:
        print("day plan: the waiting news not counted:", str(e)[:120])
        return None


def no_pictures_yet(rows, today=(), now=None):
    """how many of today's news still wait for their pictures (`rows` = the bridge's autoPending; today's = its headline is one of `today`, or with `now` it was
    filed on this day): they will be posted today but are not in the bridge's queue yet. A power cut is left out, as in taken()"""
    sys.path.insert(0, str(HERE.parent / "poster"))
    import post

    def filed(r):
        at = post.filed_at(r) if now else None
        return bool(at and at.date() == now.date())
    return sum(1 for r in rows if (str(r.get("headline_ta") or "") in today or filed(r)) and not post.is_power_cut(r))


def places(p, hour, written):
    """how many news may still be written up to this hour of the day (IST); `written` = the places used today (taken), power cuts left out"""
    slots = [(int(h), int(n)) for h, n in (x.split("=") for x in str(p["round_top"]).split(",") if x.strip())]
    open_ = sum(n for h, n in slots if h <= hour)
    return max(0, open_ + 1 - int(written)) if open_ else 0


def crime_left(p, written):
    """crime news that may still be written today; None = no limit"""
    return None if p.get("crime_max") is None else max(0, int(p["crime_max"]) + 1 - int(written))


def hold_crime(rest, left, crime=lambda x: is_crime(x.get("title")), a_round=2):
    """(the news of the round without the crime news over the limit, those left out) - the order stays, the best-ranked crime news are kept"""
    if left is None:
        return list(rest), []
    room, keep, held = min(left, a_round), [], []
    for x in rest:
        if crime(x):
            if room <= 0:
                held.append(x)
                continue
            room -= 1
        keep.append(x)
    return keep, held


def with_must(rest, top, must):
    """the round's `top` news: the best ones, the must-topic news that did not make it take at most half of the places"""
    first = list(rest[:top])
    more = [x for x in must if x not in first][:max(0, (top + 1) // 2 - sum(1 for x in first if x in must))]
    return first[:top - len(more)] + more if more else first


def today(rounds, day):
    """(news, crime news) chosen by today's rounds of pick.py, power cuts left out"""
    n = c = 0
    for rid, r in (rounds or {}).items():
        d = (r or {}).get("decided") or {}
        if not str(rid).startswith(day) or not d:
            continue
        cuts = sum(1 for t in (d.get("topics") or {}).values() if t == "power_cut")
        n += max(0, len(d.get("ids") or []) - cuts)
        c += int(d["crime"]) if d.get("crime") is not None else sum(1 for t in (d.get("topics") or {}).values() if t == "crime")
    return n, c
