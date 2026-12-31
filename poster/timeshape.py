"""owner 21 Dec (insights of all 7 pages, ~5,700 posts): WHEN a news posts decides its views - the same file on all 7 pages.

  median views by IST block, all news:   00-06h 1,640 | 06-09h 1,094 (1,823 posts, the most crowded) | 09-12h 941 | 12-15h 977
                                          15-18h 936 | 18-21h 1,042 | 21-24h 1,142
  median views by IST block, power cuts: 21-24h 2,682 | 15-18h 2,450 | 00-06h ~2,400 | worst 06-09h 1,514 and 12-15h 1,578

Rules, all read from config.json "time_shape" (owner 21 Dec: the plan is 24 hours a day, normal news per IST block 3 / 4 / 3 / 1 / 3 / 4 / 3 =
21 a day; block_caps = the quota of each block, per_hour = no burst; a power cut is outside the count):

  1. block_caps    at most `max` NORMAL news of a page post inside a block (06:00-09:00: 4). The 5:45 backlog of the night used to go out
                   as one crowd; the rest of it waits for the later hours / the evening reserve. Never held: a power cut, a priority /
                   must-go / manual / owner-ticked news, a news about TODAY, a news that has already waited `release_hours`
                   (same-day freshness - the cap only ever delays a news inside its block, it ends at the block's end).
  2. predawn       a NORMAL news filed the evening before (after `filed_after` yesterday) and still younger than `max_age_hours` may post
                   from `from` to the normal start (04:30-05:45), at most `max` a night and `gap_min` apart. Pre-dawn is the best
                   hour block of the day (1,640); a news about TODAY never goes then (it would read stale).
  3. cut_gap_min   two power-cut reels of ONE page / district are never posted within 30 minutes of each other (they compete with
                   each other). A power cut still posts at once; only the second waits for the gap, never longer than
                   `cut_hold_hours` after it was filed - nothing is dropped.

The total number of posts a day does not change (DAILY_CAP / DAILY_MAX / evening_reserve are untouched); this file only moves them.
Pure functions: post.py gives them the clock and the posting times."""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
_NOT_NEWS = re.compile(r"rasipalan|gold|-CAR-", re.I)      # the same files news_today() leaves out
CUT_HEAD = re.compile(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்தம்|மின்\s?வெட்டு|power\s*(cut|shut)", re.I)


def cfg(config):
    """the time_shape settings, {} when switched off (config "time_shape": {"on": false}) or absent"""
    c = (config or {}).get("time_shape") or {}
    return c if c.get("on") else {}


def _m(hm):
    h, m = str(hm).split(":")
    return int(h) * 60 + int(m)


def _clock(now):
    return now.hour * 60 + now.minute


def stamp_of(name):
    """the UTC time of a posted record file name '20261221-114531-trichy-RN-623.json' as an IST datetime, None when not one"""
    try:
        return datetime.strptime(name[:15], "%Y%m%d-%H%M%S").replace(tzinfo=timezone.utc).astimezone(IST)
    except (ValueError, TypeError):
        return None


def news_times(posted_dir, page, day, skip_cuts=False):
    """IST datetimes of the NORMAL news (no rasipalan / gold / carousel) posted on `page` on the IST calendar `day` (a date);
    skip_cuts: the power-cut reels are left out too (a power cut is outside the block quotas)"""
    out = []
    posted_dir = Path(posted_dir)
    if not posted_dir.exists():
        return out
    for f in posted_dir.glob(f"*-{page}-*.json"):
        if _NOT_NEWS.search(f.name):
            continue
        t = stamp_of(f.name)
        if t is None or t.date() != day:
            continue
        if skip_cuts:
            try:
                if CUT_HEAD.search(str(json.loads(f.read_text(encoding="utf-8")).get("headline") or "")):
                    continue
            except Exception:
                pass
        out.append(t)
    return sorted(out)


def cut_times(posted_dir, page, since):
    """IST datetimes (>= since) of the power-cut reels posted on `page`, read from the posted records' headline"""
    out = []
    posted_dir = Path(posted_dir)
    if not posted_dir.exists():
        return out
    for f in posted_dir.glob(f"*-{page}-*.json"):
        t = stamp_of(f.name)
        if t is None or t < since or _NOT_NEWS.search(f.name):
            continue
        try:
            head = str(json.loads(f.read_text(encoding="utf-8")).get("headline") or "")
        except Exception:
            continue
        if CUT_HEAD.search(head):
            out.append(t)
    return sorted(out)


# ---------------------------------------------------------------- 1. block caps
def block_hold(config, now, times):
    """'' = a normal news may post now; else why it waits. For the block of `now`: it already has its `max` normal news, or `per_hour`
    normal news went out in the last 60 minutes (no burst of 3-6 reels in 15 minutes when a block opens).
    `times` = IST datetimes of the normal news this page posted today."""
    c = cfg(config)
    for b in c.get("block_caps") or []:
        a, z = _m(b["from"]), _m(b["to"])
        if not a <= _clock(now) < z:
            continue
        n = sum(1 for t in times if a <= _clock(t) < z)
        if n >= int(b.get("max", 99)):
            return (f"time shape: {n} news already went out {b['from']}-{b['to']} IST (at most {b['max']} in that block - the "
                    f"crowded morning hours get fewer views); it waits for {b['to']} and the evening")
        ph = int(b.get("per_hour", 0) or 0)
        if ph and sum(1 for t in times if timedelta(0) <= now - t < timedelta(minutes=60)) >= ph:
            return f"time shape: {ph} news already went out in the last hour ({b['from']}-{b['to']} IST: at most {ph} an hour) - it waits"
    return ""


def plan_hold(config, now, n, day_max, urgent=False):
    """owner 31 Dec (15 news a day, one hour apart): the day's news is spread, so an evening news still finds a place. time_shape.day_plan =
    [["06:00", 3], ["09:00", 6], ...]: until that hour at most so many normal news of the day; a place not used in the morning stays free for
    later. `n` = the page's normal news today, `day_max` = the day's maximum (15; the first days after a stop 10: the plan shrinks with it).
    `urgent` (an accident, a warning, a news about today): may go `ahead` (2) in front of the plan. '' = may post now, else why it waits."""
    c = cfg(config)
    plan = c.get("day_plan") or []
    if not plan or not day_max:
        return ""
    top = max(int(x[1]) for x in plan)
    small = lambda k: min(int(day_max), max(1, round(int(k) * min(1.0, float(day_max) / top))))      # noqa: E731
    evening = next((small(k) for until, k in plan if _m(until) == _m(c.get("evening_from", "18:00"))), int(day_max))
    for until, most in plan:
        if _clock(now) < _m(until):
            most = small(most)
            last = evening if _clock(now) < _m(c.get("evening_from", "18:00")) else int(day_max)      # the evening's places are not taken by the day, whatever is urgent (a power cut never asks here)
            if n >= min(last, most + (int(c.get("ahead", 2)) if urgent else 0)):
                return f"day plan: {n} news today, {most} until {until} IST - it waits, so the evening keeps its places"
            return ""
    return ""


def release_hours(config):
    return float(cfg(config).get("release_hours", 10))


# ---------------------------------------------------------------- 2. pre-dawn
def predawn_window(config):
    """(from, to) minutes after midnight of the pre-dawn posting window, None when off"""
    p = cfg(config).get("predawn") or {}
    if not p.get("on"):
        return None
    return _m(p["from"]), _m(p["to"])


def predawn_open(config, now, times, filed, today_word=False):
    """True when a NORMAL news may post now in the pre-dawn window: inside it, the night's quota and gap are free, the news was filed the
    evening before (filed_after yesterday) and is younger than max_age_hours, and it is not about TODAY"""
    c = cfg(config)
    w = predawn_window(config)
    if not w or today_word or filed is None:
        return False
    if not w[0] <= _clock(now) < w[1]:
        return False
    p = c["predawn"]
    if (now - filed).total_seconds() / 3600 > float(p.get("max_age_hours", 12)):
        return False
    hh = _m(p.get("filed_after", "17:00"))
    since = datetime(now.year, now.month, now.day, tzinfo=IST) - timedelta(days=1) + timedelta(minutes=hh)
    if filed < since:
        return False
    tonight = [t for t in times if w[0] <= _clock(t) < w[1]]
    if len(tonight) >= int(p.get("max", 3)):
        return False
    gap = float(p.get("gap_min", 30))
    return not tonight or (now - max(tonight)).total_seconds() / 60 >= gap


# ---------------------------------------------------------------- 3. power-cut gap
def cut_gap_left(config, now, cut_posts):
    """minutes still to wait before another power-cut reel may post on this page (0 = free); `cut_posts` = IST times of its cut reels"""
    c = cfg(config)
    gap = float(c.get("cut_gap_min", 0))
    if gap <= 0 or not cut_posts:
        return 0.0
    left = gap - (now - max(cut_posts)).total_seconds() / 60
    return max(0.0, left)


def cut_hold_hours(config):
    """a power cut is never held longer than this after it was filed (nothing is dropped, the gap gives way)"""
    return float(cfg(config).get("cut_hold_hours", 3))
