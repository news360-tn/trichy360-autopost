"""Facebook Pages (owner 2 Nov): everything posted on Instagram also goes to the page's own Facebook page, with a Facebook story.

  news reel / owner ready reel  -> Facebook Reel  + Facebook video story
  news carousel / rasipalan     -> multi-photo post + Facebook photo story (first slide)

Secrets per page: FB_PAGE_ID_<PAGE> and FB_TOKEN_<PAGE> (never-expiring Page token), e.g. FB_PAGE_ID_RASIPURAM.
A page without both secrets is skipped quietly. A Facebook problem NEVER stops, undoes or repeats the Instagram post.

Every post gets one small record poster/fb_posted/<page>-<story>-<kind>.json (committed by the workflows):
  posted  -> never posted to Facebook again (link kept)
  failed  -> the post.yml check step tries it again, at most 2 more times, within 24 hours
  skipped -> the Facebook daily reel limit was reached (not tried again)
"""
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
import safeerr      # noqa: E402,F401 - errors without the token (public logs)

import localmedia      # owner 21 Nov: reels / stories sent as FILES (no Cloudinary)

HERE = Path(__file__).resolve().parent
STATE = HERE / "fb_posted"
VER = os.environ.get("FB_GRAPH_VER", "v26.0")      # the version the owner's Graph API Explorer uses
GRAPH = "https://graph.facebook.com"
MAX_TRIES = 7            # owner 27 Nov: first try + 5 retries 10 minutes apart + 1 last retry 1 hour later (was 3)
RETRY_HOURS = 24
RETRY_WAIT_MIN = 15      # owner 31 Dec: 15 minutes, as on Instagram. owner 25 Nov: a failed Facebook post waits 10 minutes before it is tried again
LAST_WAIT_MIN = 60       # owner 27 Nov: after 5 failed retries, one last try 1 hour later


def retry_wait_min(tries):
    """minutes to wait after the given number of failed tries (owner 27 Nov: 10 minutes, 5 times; then 1 hour, once)"""
    return LAST_WAIT_MIN if int(tries) >= MAX_TRIES - 1 else RETRY_WAIT_MIN
REEL_CAP = int(os.environ.get("FB_DAILY_CAP", "30") or 30)      # Facebook allows about 30 API reels a day per page
WAIT_READY_S = int(os.environ.get("FB_WAIT_S", "300") or 300)
FB_TAGS = 3              # Facebook: town + topic + page tag (many hashtags do not help there)
# owner 11 Nov: from 7 Nov Facebook refused most reels (error 368 "we limit how often you can post") - new pages, 13-17 API reels a day.
# Facebook now gets only the TOP news (urgent, or a topic the page's insights rank best), few a day, spaced; a 368 pauses the page 24 h.
TOP_PER_DAY = int(os.environ.get("FB_TOP_PER_DAY", "20") or 20)      # owner 21 Nov: every news on Facebook too - up to 25 a day      # owner 20 Nov: 15-20 news a day per Facebook page (Facebook allows 30 API reels)
TOP_ONLY = os.environ.get("FB_TOP_ONLY", "0") == "1"      # owner 20 Nov: every news goes (1 = only the top news, as from 11 Nov)
GAP_MIN = int(os.environ.get("FB_GAP_MIN", "60") or 60)      # owner 21 Nov: 30 min (a news that comes sooner WAITS, it is not dropped)      # owner 20 Nov: 18 a day fit in the day with 45 min between posts
URGENT_GAP_MIN = int(os.environ.get("FB_URGENT_GAP_MIN", "60") or 0)      # owner 29 Nov (safe first): urgent news passed the gap, so several went out minutes apart right after a block - on the pages Meta limited they now keep this many minutes too (0 = as before)
MIN_WEIGHT = float(os.environ.get("FB_MIN_WEIGHT", "0.4") or 0.4)
RECHECK_MIN = int(os.environ.get("FB_RECHECK_MIN", "15") or 15)      # owner 1 Dec: no fixed wait - when Meta gives no time, look again in 15 minutes and post as soon as Facebook allows
BLOCK_PAUSE_H = float(os.environ.get("FB_BLOCK_PAUSE_H", "24") or 24)      # owner 31 Dec: 24 hours. owner 9 Dec: a Facebook limit (368) with no stated time pauses the page 6 hours - the 15-minute re-check tried again every 15-20 minutes and kept Erode, Karur, Tirupur and Trichy limited all day
PAUSE_HOURS = 24      # owner 28 Nov: a Facebook block with no stated time waits 24 hours again - with 2 hours (27 Nov) five pages tried every 2 hours, were refused each time (368) and stayed blocked
# owner 20 Nov (more Facebook views): the article link goes in the FIRST COMMENT, not the post text (Facebook shows posts with an outside
# link to fewer people); if the comment is refused (no pages_manage_engagement yet) the link goes into the text as before.
# Hashtags stay at FB_TAGS = 3 (town + topic + page): Facebook allows ~30, but 1-3 relevant tags reach the most people.
LINK_IN_COMMENT = os.environ.get("FB_LINK_IN_COMMENT", "1") != "0"


def log(*a):
    print("[facebook]", *a, flush=True)


def creds(page):
    import guard      # owner 31 Dec: a page Instagram suspended posts nothing on Facebook either; an account error stops Facebook too
    if guard.is_off(page) or guard.stopped():
        log(page, "is off or everything is stopped - nothing on Facebook")
        return None
    k = re.sub(r"[^A-Z0-9]", "_", page.upper())
    pid, tok = os.environ.get("FB_PAGE_ID_" + k, "").strip(), os.environ.get("FB_TOKEN_" + k, "").strip()
    return (pid, tok) if pid and tok else None


FB_STORIES = os.environ.get("FB_STORIES", "0") == "1"      # owner 23 Nov: no Facebook stories (the owner posts important ones by hand)


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _file(page, sid, kind):
    return STATE / f"{page}-{re.sub(r'[^A-Za-z0-9_.-]', '_', str(sid))}-{kind}.json"


def state(page, sid, kind):
    try:
        return json.loads(_file(page, sid, kind).read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(page, sid, kind, data):
    STATE.mkdir(parents=True, exist_ok=True)
    data = dict(data, page=page, story=sid, kind=kind, updated=_now().isoformat(timespec="seconds"))
    _file(page, sid, kind).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def posted_last_day(page, kind="reel"):
    cut = _now() - dt.timedelta(hours=24)
    n = 0
    for f in STATE.glob(f"{page}-*-{kind}.json") if STATE.exists() else []:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("status") == "posted" and dt.datetime.fromisoformat(d.get("posted_at", "")) > cut:
                n += 1
        except Exception:
            pass
    return n


def limited():
    """owner 12 Dec: config "facebook_limited" when it is on for this page, else {} (Meta limited the page: important news only, few a day)"""
    if os.environ.get("FB_LIMITED_OFF") == "1":      # the older tests check the normal rules (tests/conftest.py sets it)
        return {}
    try:
        d = json.loads((HERE / "config.json").read_text(encoding="utf-8")).get("facebook_limited") or {}
    except Exception:
        return {}
    return d if d.get("on") else {}


IMPORTANT_ONLY = "only important news on Facebook on this page for now"
POWER_ONLY = "only power cut news, rasipalan and the morning gold rate on Facebook (owner 17 Dec)"


def power_only():
    """owner 17 Dec: config "power_cut_only": {"facebook": true} - Facebook gets ONLY power cut news, the daily rasipalan and the
    morning gold rate (once a day); no other news, no carousel, no afternoon gold update. Instagram is not changed."""
    if os.environ.get("FB_POWER_ONLY_OFF") == "1":      # the older tests check the normal rules (tests/conftest.py sets it)
        return False
    try:
        d = json.loads((HERE / "config.json").read_text(encoding="utf-8")).get("power_cut_only") or {}
    except Exception:
        return False
    return bool(d.get("facebook"))


IMPORTANT_NEWS = "only power cut, rasipalan, morning gold rate and important news on Facebook (owner 24 Dec)"


def important_only():
    """owner 24 Dec: config "important_news_only": {"facebook": true} - Facebook gets power cuts, the daily rasipalan, the morning gold rate
    and IMPORTANT news (urgent / must topic at once, other news only with top Instagram views - share()), at most fb_daily_max a day; no
    carousel and no afternoon gold update"""
    if os.environ.get("FB_POWER_ONLY_OFF") == "1":      # the older tests check the normal rules (tests/conftest.py sets it)
        return False
    try:
        d = json.loads((HERE / "config.json").read_text(encoding="utf-8")).get("important_news_only") or {}
    except Exception:
        return False
    return bool(d.get("facebook"))


def is_cut(rank, caption=""):
    """a power cut news: the queue row says so (rank) or its headline does - never the body (owner 24 Dec)"""
    import expired
    return bool((rank or {}).get("power_cut") or expired.power_cut_strict(caption))


def power_only_gate(sid, caption, rank=None, always=False):
    """'' when this post may go to Facebook under the power-cut-only rule (17 Dec) or the important-news rule (24 Dec), else why not"""
    import calmnews
    why = "" if str(sid).startswith(("rasipalan", "goldrate")) else calmnews.keep_off("facebook", caption)      # owner 31 Dec: no sensitive news on Facebook
    if why:
        return why + " - not on Facebook"
    cuts_only = power_only()
    if not cuts_only and not important_only():
        return ""
    rule = POWER_ONLY if cuts_only else IMPORTANT_NEWS
    s = str(sid)
    if s.startswith("goldrate-pm"):
        return rule + " - the gold rate goes once a day, in the morning"
    if s.startswith(("rasipalan", "goldrate")):      # the daily rasipalan and the morning gold rate still go
        return ""
    if always:
        return rule + " - no carousel"
    if not cuts_only:      # the news itself is judged later: urgent / must topic at once, else by its Instagram views
        return ""
    import expired
    if (rank or {}).get("power_cut") or expired.power_cut_strict(caption):
        return ""
    return POWER_ONLY


def same_day(ts, now=None):
    """owner 12 Dec: True when ts (ISO time) is TODAY in IST; unknown time -> False (a limited page posts only today's news)"""
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    try:
        t = dt.datetime.fromisoformat(str(ts))
    except ValueError:
        return False
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(ist).date() == (now or _now()).astimezone(ist).date()


def calm_general():
    """owner 31 Dec: with "calm_only" on, any general useful news may go to a limited page too (the sensitive ones are refused before), inside the day's number"""
    import calmnews
    return calmnews.on("facebook")


def limited_gate(page, rank, always=False):
    """'' or why not (owner 12 Dec): on a limited page only important news (power cut / urgent, the page's best topics, the owner's own
    news) goes to Facebook, at most per_day a day; rasipalan / gold / carousel (always=True) not at all. A normal news past the
    day's number is not kept (no backlog for tomorrow); urgent news waits (the word 'limit' makes it wait)."""
    lim = limited()
    if not lim:
        return ""
    if always and lim.get("daily_posts"):      # owner 24 Dec: the daily rasipalan and the morning gold rate go on every page (carousels are refused before)
        return ""
    if is_cut(rank):      # owner 24 Dec: a power cut goes also after this number (31 Dec: up to fb_daily_max, daily_max_gate)
        return ""
    if always:
        return IMPORTANT_ONLY + " (rasipalan / gold / carousel stay on Instagram)"
    r = rank or {}
    if not (r.get("urgent") or r.get("best") or r.get("owner") or r.get("views_ok") or r.get("power_cut") or r.get("must") or calm_general()):
        return IMPORTANT_ONLY + f" (power cut / urgent / best topic) - {r.get('topic') or 'other topic'}"
    n = int(lim.get("per_day") or 5)
    if news_posted_today(page) >= n:
        if r.get("urgent"):
            return f"Facebook daily limit {n} reached on this page - urgent news waits"
        return f"{IMPORTANT_ONLY}: {n} a day already posted today"
    return ""


def views_cfg():
    """owner 12 Dec: config "facebook_views" when it is on, else {} - Facebook only for news that did well on Instagram"""
    if os.environ.get("FB_VIEWS_OFF") == "1":      # the older tests check the normal rules (tests/conftest.py sets it)
        return {}
    try:
        d = json.loads((HERE / "config.json").read_text(encoding="utf-8")).get("facebook_views") or {}
    except Exception:
        return {}
    return d if d.get("on") else {}


VIEWS_WAIT = "waits for its Instagram views"      # wait_reason() keeps such a news waiting


def views_ready(d, now=None):
    """a news waiting for its views may be judged once it has been on Instagram after_min minutes"""
    if not d.get("views_pending"):
        return True
    try:
        since = dt.datetime.fromisoformat(d.get("waiting_since") or d.get("updated"))
    except Exception:
        return True
    return ((now or _now()) - since).total_seconds() >= float(views_cfg().get("after_min") or 120) * 60


def _views_file(page):
    return STATE / f"_views-{page}.json"


def views_samples(page, now=None):
    """the views (read at about after_min) of this page's news of the last `days` days"""
    try:
        rows = json.loads(_views_file(page).read_text(encoding="utf-8")).get("samples") or []
    except Exception:
        return []
    cut = (now or _now()) - dt.timedelta(days=float(views_cfg().get("days") or 3))
    out = []
    for r in rows:
        try:
            if dt.datetime.fromisoformat(r["at"]) >= cut:
                out.append(r)
        except Exception:
            pass
    return out


def views_threshold(samples):
    """the views a news needs to be in the page's top share (0.3 = top 30%) - None when there are too few samples (then every news
    passes: a new page has no history yet). With 3-7 samples the median is used."""
    cfg = views_cfg()
    v = sorted(int(s.get("views") or 0) for s in samples)
    if len(v) < 3:
        return None
    if len(v) < int(cfg.get("min_samples") or 8):
        return v[len(v) // 2]
    share = float(cfg.get("top_share") or 0.3)
    k = min(len(v) - 1, max(0, int(round(len(v) * (1 - share)))))
    return v[k]


def judge_views(page, sid, views, now=None):
    """(ok, why): records this news's views among the page's samples and says whether it is in the top share"""
    now = now or _now()
    samples = views_samples(page, now)
    need = views_threshold(samples)
    rows = [s for s in samples if s.get("story") != sid] + [{"at": now.isoformat(timespec="seconds"), "story": sid, "views": int(views)}]
    STATE.mkdir(parents=True, exist_ok=True)
    _views_file(page).write_text(json.dumps({"samples": rows[-300:]}, indent=1), encoding="utf-8")
    if need is None:
        return True, f"{views} Instagram views (too few earlier news to compare - posted)"
    if views >= need:
        return True, f"{views} Instagram views (top news: needs {need})"
    return False, f"only {views} Instagram views in {int(float(views_cfg().get('after_min') or 120))} min (the page's top news had {need}+) - Instagram only"


def _blocked(e):
    return " 368/" in str(e) or "limit how often" in str(e).lower()


def _pause_file(page):
    return STATE / f"_paused-{page}.json"


def paused(page):
    """'' or why this page's Facebook posting is paused (Facebook limited it - posting again too soon makes it longer)"""
    try:
        d = json.loads(_pause_file(page).read_text(encoding="utf-8"))
        if dt.datetime.fromisoformat(d["until"]) > _now():
            return f"Facebook limited this page - paused until {d['until'][:16]} UTC"
    except Exception:
        pass
    return ""


def _pause(page, why):
    import blockwait      # owner 27 Nov: wait the time Facebook states for the block; owner 28 Nov: else 24 hours (PAUSE_HOURS)
    stated = blockwait.stated_hours(why)      # owner 1 Dec: Meta's own time when it gives one, else the short re-check (no 24 h wait)
    hours = stated if stated else BLOCK_PAUSE_H      # owner 9 Dec: 6 hours (was RECHECK_MIN / 60 = 15 minutes)
    if not stated:      # owner 11 Dec (Erode / Karur / Tirupur / Trichy limited again right after each 6-hour pause): a limit that comes
        try:            # back within 12 h of the last pause doubles the wait, up to 24 h - fewer refused tries, less risk for the page
            prev = json.loads(_pause_file(page).read_text(encoding="utf-8"))
            if dt.datetime.fromisoformat(prev["until"]) > _now() - dt.timedelta(hours=12):
                hours = min(max(float(prev.get("hours") or BLOCK_PAUSE_H), BLOCK_PAUSE_H) * 2,
                            float(limited().get("max_block_h") or 24))      # owner 12 Dec: 48 h on a limited page
        except Exception:
            pass
    STATE.mkdir(parents=True, exist_ok=True)
    until = (_now() + dt.timedelta(hours=hours)).isoformat(timespec="seconds")
    _pause_file(page).write_text(json.dumps({"until": until, "why": str(why)[:300], "hours": hours}, indent=1), encoding="utf-8")
    log(f"Facebook limited {page} - Facebook posting paused for {hours:g} h (until {until[:16]} UTC); Instagram goes on")


def _last_posted(page):
    last = None
    for f in STATE.glob(f"{page}-*.json") if STATE.exists() else []:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            t = dt.datetime.fromisoformat(d["posted_at"]) if d.get("status") == "posted" else None
            if t and (last is None or t > last):
                last = t
        except Exception:
            pass
    return last


def top_news(rank):
    """rank = {"urgent": bool, "weight": insights topic weight, "best": topic is among the page's best topics, "topic": name}"""
    if not rank:
        return True, "no rank given"
    if not TOP_ONLY:
        return True, "every news goes to Facebook (owner 20 Nov)"
    if rank.get("urgent"):
        return True, "urgent"
    if rank.get("best"):
        return True, f"top topic for this page ({rank.get('topic')})"
    if float(rank.get("weight") or 0) >= MIN_WEIGHT:
        return True, f"strong topic ({rank.get('topic')} {rank.get('weight')})"
    return False, f"not a top news on this page's insights ({rank.get('topic')} {rank.get('weight')})"


def news_posted_today(page, now=None):
    """owner 23 Nov: Facebook NEWS posts of TODAY (IST calendar day) - yesterday evening's posts and the daily rasipalan / gold rate
    do not use one of the day's 15"""
    return posted_today(page, now, daily=False)


def posted_today(page, now=None, daily=True):
    """owner 24 Dec: every Facebook post of today (IST) - the rasipalan and the gold rate count in the day's 10; daily=False: the news only"""
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    today = (now or _now()).astimezone(ist).date()
    n = 0
    for f in STATE.glob(f"{page}-*.json") if STATE.exists() else []:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            sid = str(d.get("story") or f.name)
            if d.get("status") == "posted" and (daily or not sid.startswith(("rasipalan", "goldrate"))) and \
                    dt.datetime.fromisoformat(d.get("posted_at", "")).astimezone(ist).date() == today:
                n += 1
        except Exception:
            pass
    return n


def _cfg_int(key, default):
    try:
        v = json.loads((HERE / "config.json").read_text(encoding="utf-8")).get(key, default)
        return max(0, int(v))
    except Exception:
        return default


def daily_max():
    """owner 22 Dec: HARD maximum of Facebook news a day on one page (config "fb_daily_max", 10) - Facebook restricts new pages fast, so
    Instagram may post 24 but Facebook never more than this, not even an urgent news; 0 / FB_DAILY_MAX_OFF=1 = off.
    owner 24 Dec: the 10 are all posts of the day (news + rasipalan + gold rate).
    owner 31 Dec evening: the 10 are the limit for a power cut too - the last fb_cut_reserve places of the day are kept for power cuts"""
    if os.environ.get("FB_DAILY_MAX_OFF") == "1":      # the older tests check the earlier rules (tests/conftest.py sets it)
        return 0
    return _cfg_int("fb_daily_max", 10)


def cut_reserve():
    """owner 22 Dec: the last fb_cut_reserve of the day's fb_daily_max places are kept for power cuts (31 Dec: 3 - no page had more than 3
    power cuts on one day in December)"""
    return min(_cfg_int("fb_cut_reserve", 0), max(0, daily_max() - 1))


def daily_max_gate(page, rank):
    """'' or why not. owner 31 Dec evening: never more than fb_daily_max posts a day on Facebook, a power cut included; the other news
    stop fb_cut_reserve places earlier, so a power cut always finds a place. The word 'limit' makes the news wait (a news that waits
    past its freshness is dropped by too_old, as before)."""
    hmax = daily_max()
    if not hmax:
        return ""
    n = posted_today(page)
    if n >= hmax:
        return f"Facebook daily limit {hmax} reached on this page (config fb_daily_max)"
    res = 0 if is_cut(rank) else cut_reserve()
    if res and n >= hmax - res:
        return f"Facebook daily limit: the last {res} of the {hmax} a day are kept for power cuts (config fb_cut_reserve)"
    return ""


def day_full(page):
    """owner 22 Nov: this page has posted its TOP_PER_DAY Facebook news TODAY (owner 23 Nov: the calendar day, not the last 24 hours)"""
    return news_posted_today(page) >= TOP_PER_DAY


def gate(page, rank, always=False):
    """'' when this post may go to Facebook now, else why not (owner 11 Nov: top news only, few a day, spaced)"""
    why = paused(page)
    if why:
        return why
    why = limited_gate(page, rank, always)      # owner 12 Dec: Meta-limited page - important news only, few a day
    if why:
        return why
    if always:      # the daily rasipalan (owner 31 Dec: not above the day's maximum either)
        return daily_max_gate(page, {"power_cut": True})      # no place is kept back from it, only the hard maximum counts
    why = daily_max_gate(page, rank)      # owner 22 Dec: hard daily maximum + the slots kept for power cuts
    if why:
        return why
    ok, why = top_news(rank)
    if not ok:
        return why
    fast = bool((rank or {}).get("urgent")) or is_cut(rank)
    if day_full(page) and not fast:      # owner 3 Dec: the day's limit stops normal news only; urgent news still posts - the rest goes to the owner's e-mail
        return f"Facebook top-news limit {TOP_PER_DAY} a day reached"
    last = _last_posted(page)
    if last and (_now() - last).total_seconds() < GAP_MIN * 60 and not fast:
        return f"less than {GAP_MIN} min since the last Facebook post"
    if last and URGENT_GAP_MIN and (_now() - last).total_seconds() < URGENT_GAP_MIN * 60:      # owner 29 Nov: urgent news is spaced too
        return f"less than {URGENT_GAP_MIN} min since the last Facebook post (urgent news waits this long too)"
    return ""


MAX_WAIT_HOURS = 24      # owner 3 Dec: a waiting news older than this is given up - the queue never posts news from days ago
WAIT_HOURS = 24      # owner 21 Nov: a news waits for Facebook at most 24 hours (older news is not worth posting)

FRESH_HOURS = 24      # owner 5 Dec: a news filed more than 24 hours ago is never posted - on any page, to Instagram or Facebook


def too_old(filed):
    """True when the news was filed more than FRESH_HOURS ago. filed: datetime, ISO text, or empty (unknown -> not old)."""
    if not filed:
        return False
    if isinstance(filed, str):
        try:
            filed = dt.datetime.fromisoformat(filed)
        except ValueError:
            return False
    if filed.tzinfo is None:
        filed = filed.replace(tzinfo=dt.timezone.utc)
    return (_now() - filed).total_seconds() > FRESH_HOURS * 3600


def wait_reason(why):
    """the gate said 'not now' (gap / day's limit / page paused) - the news waits instead of being dropped"""
    w = str(why or "")
    return w.startswith("less than") or "limit" in w or "paused" in w or "limited" in w or VIEWS_WAIT in w


def priority(rank):
    """owner 22 Nov ("Facebook priority based"): urgent news first, then this page's best topics, then the topic weight"""
    r = rank or {}
    return (bool(r.get("power_cut")), bool(r.get("owner")), bool(r.get("urgent")), bool(r.get("best")))      # owner 29 Nov: a news the owner added in the backend goes first; owner 3 Dec: topic weight no longer decides - ties go to the OLDEST waiting news


def views_due(page, limit=6):
    """owner 13 Dec (review): EVERY news whose Instagram views are due (after_min after the post), oldest first - judged together in one
    check. Before, one news a check was looked at (the most important waiting one), so while it waited for the Facebook gap the others'
    views were read hours late (13 Dec Coimbatore RN-1158: posted 06:34, judged 12:52 IST) against a threshold made from 2-hour views."""
    out = []
    for f in sorted(STATE.glob(f"{page}-*.json")) if STATE.exists() else []:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if d.get("status") == "waiting" and d.get("views_pending") and d.get("ig_media") and views_ready(d):
            out.append(d)
    out.sort(key=lambda d: str(d.get("waiting_since") or d.get("updated") or ""))
    return out[:limit]


def next_waiting(page, exclude=()):
    """the MOST IMPORTANT news waiting for this page's Facebook (owner 22 Nov: priority, then the oldest);
    (owner 3 Dec: nothing is given up by age any more). owner 14 Dec: exclude = stories passed over in this check (views not read)"""
    best = None      # owner 3 Dec: a waiting news is NOT given up after 24 h - it waits its turn in the priority order
    for f in sorted(STATE.glob(f"{page}-*.json")) if STATE.exists() else []:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("status") != "waiting" or d.get("story") in exclude:
                continue
            since = dt.datetime.fromisoformat(d.get("waiting_since") or d.get("updated"))
            if not views_ready(d):      # owner 12 Dec: its Instagram views are read 2 h after the post - not before
                continue
        except Exception:
            continue
        import expired      # owner 5 Dec: power cut news (incl. cancellation / postponement) is never dropped for age
        keep = expired.power_cut(d.get("caption"))
        old = not keep and (too_old(d.get("filed")) or since < _now() - dt.timedelta(
            hours=float(limited().get("max_wait_h") or MAX_WAIT_HOURS)))      # owner 12 Dec: 12 h on a limited page
        if limited() and not same_day(d.get("filed") or d.get("waiting_since")):      # owner 12 Dec: a limited page posts only
            old = True                                                                    # TODAY's news (no backlog after a block)
        if int(d.get("tries", 0)) >= MAX_TRIES or old:
            tried_out = int(d.get("tries", 0)) >= MAX_TRIES
            why = (f"Facebook failed {MAX_TRIES} times - not tried again" if int(d.get("tries", 0)) >= MAX_TRIES
                   else f"filed more than {FRESH_HOURS} h ago - too old to post")
            d.update(status="skipped" if tried_out else "expired", why=why)
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            continue
        key = (priority(d.get("rank")), -since.timestamp())
        if best is None or key > best[0]:
            best = (key, d)
    return best[1] if best else None


TAMIL_TAG = {"namakkal": "#நாமக்கல்", "rasipuram": "#இராசிபுரம்", "coimbatore": "#கோவை", "erode": "#ஈரோடு", "karur": "#கரூர்",
             "salem": "#சேலம்", "tirupur": "#திருப்பூர்", "trichy": "#திருச்சி"}      # owner 25 Nov: Tamil viewers search in Tamil too
FB_SHORT_LINES = 3      # owner 25 Nov: Facebook shows about 125 characters before "See more" - headline + 3 short lines + source


def _short(text):
    """owner 25 Nov: the Facebook news caption - the headline (place + key fact) first, then the first 3 lines of the news and the
    source line; the rest of the Instagram caption is left out (Facebook readers do not open long texts)"""
    lines = [l for l in text.split("\n")]
    src = [l for l in lines if l.strip().startswith("📰") and not re.match(r"📰\s*முழு விவரம்", l.strip())]      # owner 29 Nov: the "📰 முழு விவரம்:" heading is not the source line - every Facebook news ended with that heading and named no source
    rest = [l for l in lines if l.strip() and not l.strip().startswith("📰")]
    out = rest[:1 + FB_SHORT_LINES]
    return "\n".join(out[:1] + ([""] if len(out) > 1 else []) + out[1:] + ([""] + src[:1] if src else []))


def _owner_tags(cap=""):
    """owner 6 Dec: the same 5 tags as Instagram (hashtag_set.py); None when the rule is off"""
    try:
        cfg = json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
    except Exception:
        return None
    import hashtag_set
    return hashtag_set.owner_set(cfg.get("reach") or {}, cap)


def fb_caption(cap, page_tag, tags=None, short=False, tamil_tag=""):
    """the Instagram caption (location line first, full news) with only 3 hashtags at the end.
    Instagram's tag line is: area, town, topic, Tamil place, page -> Facebook keeps town + topic + page tag.
    owner 25 Nov: news (short=True) gets the short Facebook text and the page's Tamil district tag as well."""
    own = _owner_tags(cap)
    found, body, kw_line = [], [], ""
    for l in (cap or "").split("\n"):
        if l.strip().startswith("🔎"):      # owner 26 Nov: the keyword line stays LAST, after the hashtags
            kw_line = l.strip()
            continue
        if l.strip().startswith(("🔗", "📩", "📝 Apply:")):      # owner 26 Dec: the link lines of the Instagram caption
            continue
        l = re.sub(r"\s*:?\s*https?://\S+", "", l)      # owner 24 Nov: no outside link in the Facebook post text (Facebook shows such posts to far
        #                                                fewer people) - the article link is in the first comment; "📰 Source: <paper> (<date>)" stays
        t = re.findall(r"#[^\s#]+", l)
        rest = re.sub(r"#[^\s#]+", "", l).rstrip()
        found += t
        if not t or rest.strip():
            body.append(rest)
    if tags is None:
        seen, others = {page_tag.lower()}, []
        for t in found:
            t = t.rstrip(".,!")
            if t.lower() not in seen:
                seen.add(t.lower())
                others.append(t)
        tags = others[1:FB_TAGS] if len(others) >= FB_TAGS else others[:FB_TAGS - 1]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(body)).strip()
    if short:
        text = _short(text)
    if own:      # owner 4 Dec: the same 5 tags as Instagram - district, #News, #BreakingNews, #Trending, #Viral
        return (text + "\n\n" + " ".join(own) + (("\n\n" + kw_line) if kw_line else "")).strip()
    tl, seen = [], {page_tag.lower()}      # owner 28 Nov: a hashtag is never repeated (the top 5 reel gave the page tag twice)
    for t in tags:
        if t and t.lower() not in seen and len(tl) < FB_TAGS - 1:
            seen.add(t.lower())
            tl.append(t)
    if tamil_tag and tamil_tag.lower() not in {t.lower() for t in tl + [page_tag]}:
        tl.append(tamil_tag)
    return (text + "\n\n" + " ".join(tl + [page_tag]) + (("\n\n" + kw_line) if kw_line else "")).strip()


def _err(r):
    try:
        e = r.json().get("error") or {}
        return f"{r.status_code} {e.get('code', '')}/{e.get('error_subcode', '')} {e.get('message', '')}"[:300]
    except Exception:
        return f"{r.status_code} {r.text[:200]}"


def _no_quick_retry():
    try:
        import errnote
        return errnote.strict()
    except Exception:
        return False


def _call(method, path, token, **data):
    url = f"{GRAPH}/{VER}/{path}"
    data = dict(data, access_token=token)
    for i in range(3):
        try:
            r = requests.request(method, url, data=data if method == "POST" else None,
                                 params=data if method == "GET" else None, timeout=90)
        except requests.RequestException as e:
            if i == 2 or (method == "POST" and _no_quick_retry()):      # owner 26 Nov: a failed post waits 10 min, no repeat at once
                raise RuntimeError(f"Facebook not reachable: {str(e)[:150]}")
            time.sleep(5 * (i + 1))
            continue
        if r.status_code >= 500 and i < 2 and not (method == "POST" and _no_quick_retry()):
            time.sleep(5 * (i + 1))
            continue
        if r.status_code != 200:
            import guard      # owner 31 Dec: an account warning on Facebook stops everything too (a normal posting limit, 368, pauses this page only)
            if not _blocked(" " + _err(r)):
                guard.saw("a Facebook page", _err(r))
            raise RuntimeError(safeerr.clean("Facebook " + path.split("/")[-1] + ": " + _err(r)))
        return r.json()


def _hosted_upload(token, vid, video_url, upload_url=""):
    """owner 21 Nov: the video FILE is sent when this job has it (no Cloudinary); otherwise Facebook fetches the hosted link itself"""
    up = upload_url or f"https://rupload.facebook.com/video-upload/{VER}/{vid}"
    path = localmedia.get(video_url)      # this job's own file
    if path:
        try:
            localmedia.send(up, token, path)
            log("video sent as a file (direct upload, no Cloudinary)")
            return
        except Exception as e:
            log("direct upload not used - Facebook fetches the link as before:", str(e)[:150])
    r = requests.post(up, headers={"Authorization": "OAuth " + token, "file_url": localmedia.hosted(video_url, "video")}, timeout=180)
    if r.status_code != 200:
        raise RuntimeError(safeerr.clean("Facebook upload: " + _err(r)))
    try:
        ok = (r.json() or {}).get("success", True)
    except Exception:
        ok = True
    if not ok:
        raise RuntimeError(safeerr.clean("Facebook upload refused: " + r.text[:200]))


def _link(token, obj_id, fallback):
    try:
        p = (_call("GET", obj_id, token, fields="permalink_url") or {}).get("permalink_url") or ""
        if p:
            return p if p.startswith("http") else "https://www.facebook.com" + p
    except RuntimeError:
        pass
    return fallback


def ai_label_must():
    """owner 31 Dec (config "ai_label_must"): nothing is posted without its AI label"""
    try:
        return bool(json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8")).get("ai_label_must", True))
    except Exception:
        return True


def publish_reel(page_id, token, video_url, caption):
    """Page video_reels flow: start -> hosted upload -> finish (published); returns (video_id, link)"""
    st = _call("POST", f"{page_id}/video_reels", token, upload_phase="start")
    vid = st.get("video_id")
    if not vid:
        raise RuntimeError(f"Facebook reel start: no video id ({str(st)[:150]})")
    _hosted_upload(token, vid, video_url, st.get("upload_url", ""))
    fin = dict(upload_phase="finish", video_id=vid, video_state="PUBLISHED", description=caption[:2200])
    try:      # owner 8 Dec: Meta's "AI info" label, set at posting time only (config.json "meta_ai_label": false switches it off)
        label = bool(json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8")).get("meta_ai_label", True))
    except Exception:
        label = True
    try:
        _call("POST", f"{page_id}/video_reels", token, **(dict(fin, is_ai_generated="true") if label else fin))
    except Exception as e:
        low = str(e).lower()
        if not label or ai_label_must() or not ("is_ai_generated" in low or "invalid parameter" in low or "(#100)" in low or "'code': 100" in low):
            raise
        _call("POST", f"{page_id}/video_reels", token, **fin)      # the label never stops a reel
        log("Facebook refused the AI label - reel published without it:", str(e)[:200])
    end = time.time() + WAIT_READY_S
    last = {}
    while time.time() < end:
        time.sleep(10)
        try:
            last = (_call("GET", vid, token, fields="status") or {}).get("status") or {}
        except RuntimeError as e:
            log("status not read yet:", str(e)[:120])
            continue
        if last.get("video_status") == "error" or any((last.get(p) or {}).get("status") == "error"
                                                      for p in ("uploading_phase", "processing_phase", "publishing_phase")):
            raise RuntimeError("Facebook processing failed: " + json.dumps(last)[:300])
        if (last.get("publishing_phase") or {}).get("status") == "complete" or last.get("video_status") == "published":
            break
    else:
        log("still processing after", WAIT_READY_S, "s - Facebook publishes it by itself when ready:", json.dumps(last)[:200])
    return vid, _link(token, vid, f"https://www.facebook.com/reel/{vid}")


def _photo(page_id, token, url):
    return _call("POST", f"{page_id}/photos", token, url=url, published="false")["id"]


def publish_photos(page_id, token, image_urls, caption):
    """multi-photo page post (all carousel slides, in order); returns (post_id, link, first_photo_id)"""
    ids = [_photo(page_id, token, u) for u in image_urls[:10]]
    if not ids:
        raise RuntimeError("Facebook photos: no pictures")
    data = {f"attached_media[{i}]": json.dumps({"media_fbid": p}) for i, p in enumerate(ids)}
    pid = _call("POST", f"{page_id}/feed", token, message=caption[:5000], is_ai_generated="true", **data)["id"]      # owner 31 Dec: the AI label on picture posts too
    return pid, _link(token, pid, f"https://www.facebook.com/{pid}"), ids[0]


def story_video(page_id, token, video_url):
    st = _call("POST", f"{page_id}/video_stories", token, upload_phase="start")
    vid = st.get("video_id")
    if not vid:
        raise RuntimeError(f"Facebook story start: no video id ({str(st)[:150]})")
    _hosted_upload(token, vid, video_url, st.get("upload_url", ""))
    r = _call("POST", f"{page_id}/video_stories", token, upload_phase="finish", video_id=vid)
    return r.get("post_id") or vid


def story_photo(page_id, token, image_url="", photo_id=""):
    """owner 4 Nov (3 Nov rasipalan: 400 Invalid parameter 2522009): the photo inside the feed post is already published and
    Facebook refuses it for a story - the story gets its own fresh unpublished upload of the first slide"""
    photo_id = photo_id or _photo(page_id, token, image_url)
    r = _call("POST", f"{page_id}/photo_stories", token, photo_id=photo_id)
    return r.get("post_id") or photo_id


def with_link(cap, link):
    """the 11 Nov way: the article link in the post text, just above the hashtags"""
    link = str(link or "").strip().split("#", 1)[0]      # owner 13 Dec: no '#fragment' (Instagram / Facebook read it as a hashtag)
    if not link or link in cap:
        return cap
    return cap.replace("\n\n#", f"\n🔗 {link}\n\n#", 1) if "\n\n#" in cap else cap + f"\n🔗 {link}"


def first_comment_on():
    """owner 12 Dec: config first_comment false = no source comment on Facebook either (the 📰 Source line stays in the text)"""
    if os.environ.get("FB_FIRST_COMMENT_ON") == "1":      # the older tests check the comment rules (tests/conftest.py sets it)
        return True
    try:
        return bool(json.loads((HERE / "config.json").read_text(encoding="utf-8")).get("first_comment", True))
    except Exception:
        return True


def source_comment(page_id, tok, obj, kind, caption, link, comment=""):
    """the first comment: the SAME source comment as on Instagram (post.source_comment: paper + link, news date, the line for the kind of
    news, the DM line; no Follow line on a death) - or just the link when that text is not known. If Facebook refuses the comment, the
    link is added to the post text instead (never lost). -> where it went"""
    try:
        _call("POST", f"{obj}/comments", tok, message=comment or f"📰 Source: {str(link).split('#', 1)[0]}")
        return "comment"
    except Exception as e:
        log("source comment not added - the link goes into the post text instead:", str(e)[:150])
    if not link:
        return ""
    try:
        _call("POST", obj, tok, **{("description" if kind == "reel" else "message"): with_link(caption, link)})
        return "text"
    except Exception as e:
        log("source link not added:", str(e)[:150])
        return ""


def _attempt(page, sid, kind, media, caption, prev, story=True, link="", comment=""):
    why_p = power_only_gate(sid, caption, (prev or {}).get("rank"))      # owner 17 Dec: a news that waited from before is not posted either
    if why_p:
        _save(page, sid, kind, dict(prev or {}, status="skipped", why=why_p))
        log(f"Facebook: {sid} not posted ({why_p}) - Instagram only")
        return ""
    story = story and FB_STORIES      # owner 23 Nov: reels only - no Facebook story
    if link and str(link).startswith("http") and not first_comment_on() and link not in (caption or ""):
        caption, link, comment = with_link(caption, link), "", ""      # owner 13 Dec: a waiting/retried post also carries the article link in its text
    src = link
    pid, tok = creds(page)
    tries = int(prev.get("tries", 0)) + 1
    try:
        if kind == "reel":
            obj, link = publish_reel(pid, tok, media[0], caption)
            first = ""
        else:
            obj, link, first = publish_photos(pid, tok, media, caption)
    except Exception as e:
        if _blocked(e):      # Facebook limited the page: pause it, and this post is not tried again (a retry extends the limit)
            try:
                import errnote
                errnote.note("Facebook", sid, "page limited by Facebook (paused): " + str(e), 0, page)
            except Exception:
                pass
            _pause(page, e)
            # owner 1 Dec: a blocked news is NOT dropped - it waits, and facebook_catchup() posts it as soon as Facebook allows again
            # only a news with its Instagram video can be posted later (the catch-up reads the video back from Instagram)
            _save(page, sid, kind, {"status": "waiting" if prev.get("ig_media") else "skipped",
                                    "why": "Facebook limited the page - posted when it allows again: " + str(e)[:200],
                                    "media": media, "caption": caption, "link": link, "comment": comment, "ig_media": prev.get("ig_media", ""),
                                    "with_story": story, "filed": prev.get("filed", ""), "waiting_since": prev.get("waiting_since") or _now().isoformat(timespec="seconds"),
                                    "rank": prev.get("rank") or {}})
            return ""
        _save(page, sid, kind, {"status": "failed", "tries": tries, "error": str(e)[:400], "media": media, "caption": caption, "link": src, "comment": comment,
                                "ig_media": prev.get("ig_media", ""),      # owner 22 Nov: for the share-from-Instagram e-mail
                                "first_try": prev.get("first_try") or _now().isoformat(timespec="seconds")})
        log(f"NOT posted to Facebook ({page} {sid} {kind}, try {tries}/{MAX_TRIES}; Instagram is fine):", str(e)[:250])
        try:      # owner 26 Nov: every posting error is noted at once; the next try is after RETRY_WAIT_MIN minutes
            import errnote
            errnote.note("Facebook", sid, e, RETRY_WAIT_MIN if tries < MAX_TRIES else 0, page)
        except Exception:
            pass
        return ""
    rec = {"status": "posted", "tries": tries, "id": obj, "link": link, "media": media, "posted_at": _now().isoformat(timespec="seconds")}
    _save(page, sid, kind, rec)
    log(f"posted to Facebook ({page} {sid} {kind}):", link)
    # owner 23 Dec: only a sensitive news' comment (post.source_comment) - a bare link only in the older tests (tests/conftest.py)
    if (comment or (src and os.environ.get("FIRST_COMMENT_ALL_ON") == "1")) and first_comment_on():      # owner 20 Nov: the source comment as the first comment; owner 12 Dec: off
        rec["source_in"] = source_comment(pid, tok, obj, kind, caption, src, comment)
        _save(page, sid, kind, rec)
    if story:      # the Facebook story of the same post (a story problem never changes the post record to failed)
        try:
            rec["fb_story"] = story_video(pid, tok, media[0]) if kind == "reel" else story_photo(pid, tok, image_url=media[0])
            log(f"Facebook story made ({page} {sid}):", rec["fb_story"])
        except Exception as e:
            rec["story_error"] = str(e)[:300]
            log(f"Facebook story not made ({page} {sid}; the post itself is fine):", str(e)[:200])
        _save(page, sid, kind, rec)
    return link


def share(page, sid, kind, media, caption, page_tag, dry=False, tags=None, story=True, rank=None, always=False, source_link="", comment="",
          ig_media="", filed=None):
    """kind 'reel' (media = [video url]) or 'photos' (media = image urls). Called right after the Instagram post is published.
    Never raises. Returns the Facebook link or ''."""
    try:
        media = [m for m in (media or []) if m]
        if not creds(page):
            log(f"Facebook not set up for {page} (secrets FB_PAGE_ID_{page.upper()} / FB_TOKEN_{page.upper()}) - skipped")
            return ""
        if not media:
            return ""
        if not always and is_cut(rank, caption):      # owner 24 Dec: the headline says power cut - kept in the rank, so the catch-up knows it too
            rank = dict(rank or {}, power_cut=True, urgent=True)
        why_p = power_only_gate(sid, caption, rank, always)      # owner 17 Dec: Facebook = power cut news only
        if why_p:
            if not dry:
                _save(page, sid, kind, {"status": "skipped", "why": why_p, "media": media})
            log(f"Facebook: {sid} not posted ({why_p}) - Instagram only")
            return ""
        prev = state(page, sid, kind)
        if prev.get("status") == "posted":
            log(f"already on Facebook ({page} {sid} {kind}) - not posted again:", prev.get("link"))
            return prev.get("link", "")
        import expired      # owner 5 Dec: a power cut (or its cancellation / postponement) is never expired by age
        if expired.power_cut(caption):
            filed = None
        filed_s = filed.isoformat(timespec="seconds") if hasattr(filed, "isoformat") else str(filed or "")
        if filed_s:
            prev = dict(prev, filed=filed_s)
        if too_old(filed_s):      # owner 5 Dec: old news is not posted to Facebook either
            if not dry:
                _save(page, sid, kind, {"status": "expired", "why": f"filed more than {FRESH_HOURS} h ago - not posted", "media": media, "filed": filed_s})
            log(f"Facebook: {sid} is older than {FRESH_HOURS} h - not posted")
            return ""
        news = str(sid).startswith("RN-")      # owner 25 Nov: news gets the short text + Tamil tag; rasipalan / gold stay as they are
        cap = fb_caption(caption, page_tag, tags, short=news, tamil_tag=TAMIL_TAG.get(page, "") if news else "")
        src = source_link if source_link and source_link not in cap else ""      # owner 11 Nov: the article, so readers can check the news
        if not LINK_IN_COMMENT or not first_comment_on():      # owner 13 Dec: first comments are off - the article link goes in the post text
            cap, src, comment = with_link(cap, src), "", ""
        if views_cfg() and not dry and not always and kind == "reel" and ig_media and not (rank or {}).get("power_cut") \
                and not (rank or {}).get("owner"):      # owner 12 Dec: Facebook only for news that did well on Instagram
            now_ = important_only() and ((rank or {}).get("urgent") or (rank or {}).get("must"))      # owner 24 Dec: urgent / must topic at once
            if not now_:      # a power cut never waits for views - it goes at once (never missed)
                if limited() and filed_s and not same_day(filed_s):
                    _save(page, sid, kind, {"status": "skipped", "why": IMPORTANT_ONLY + " - only today's news", "media": media})
                    return ""
                _save(page, sid, kind, {"status": "waiting", "why": VIEWS_WAIT, "views_pending": True, "ig_media": ig_media,
                                        "caption": cap, "link": src, "comment": comment, "with_story": story, "filed": filed_s,
                                        "waiting_since": _now().isoformat(timespec="seconds"), "rank": rank})
                log(f"Facebook: {sid} waits {int(float(views_cfg().get('after_min') or 120))} min for its Instagram views")
                return ""
        why = gate(page, rank, always)
        if not why and limited() and filed_s and not same_day(filed_s):      # owner 12 Dec: a limited page posts only TODAY's news
            why = IMPORTANT_ONLY + " - only today's news (this one was filed on an earlier day)"
        if why and not dry and kind == "reel" and ig_media and wait_reason(why):
            # owner 21 Nov: every news goes to Facebook too - it waits and post.py's facebook_catchup() posts it when the gap allows
            _save(page, sid, kind, {"status": "waiting", "why": why, "ig_media": ig_media, "caption": cap, "link": src, "comment": comment,
                                    "with_story": story, "filed": filed_s, "waiting_since": _now().isoformat(timespec="seconds"), "rank": rank})
            log(f"Facebook: {sid} waits ({why}) - posted when the gap allows")
            return ""
        if not why and not dry and not always and kind == "reel" and ig_media and not (rank or {}).get("urgent"):
            w = next_waiting(page)      # owner 22 Nov: a more important news is waiting - it goes first, this one waits its turn
            if w and w.get("story") != sid and priority(w.get("rank")) >= priority(rank):      # owner 3 Dec: same priority -> the older waiting news goes first
                _save(page, sid, kind, {"status": "waiting", "why": f"a more important news ({w.get('story')}) goes to Facebook first",
                                        "ig_media": ig_media, "caption": cap, "link": src, "comment": comment, "with_story": story, "filed": filed_s,
                                        "waiting_since": _now().isoformat(timespec="seconds"), "rank": rank})
                log(f"Facebook: {sid} waits - the more important {w.get('story')} goes first")
                return ""
        if why:
            if not dry:
                _save(page, sid, kind, {"status": "skipped", "why": why, "media": media})
            log(f"Facebook: {sid} not posted ({why}) - Instagram only")
            return ""
        if dry:
            log(f"DRY RUN - not posting to Facebook ({page} {sid} {kind}, {len(media)} file(s)); caption would be:\n{cap}")
            return ""
        if kind == "reel" and posted_last_day(page, "reel") >= REEL_CAP:
            if ig_media:      # owner 24 Nov (Coimbatore: 9 news silently skipped): it waits - posted when the 24 h limit allows, else e-mailed
                _save(page, sid, kind, {"status": "waiting", "why": f"Facebook 24-hour reel limit {REEL_CAP} reached", "ig_media": ig_media,
                                        "caption": cap, "link": src, "comment": comment, "with_story": story, "filed": filed_s,
                                        "waiting_since": _now().isoformat(timespec="seconds"), "rank": rank})
                log(f"Facebook 24-hour reel limit {REEL_CAP} reached for {page} - {sid} waits (posted later, or e-mailed to the owner)")
                return ""
            _save(page, sid, kind, {"status": "skipped", "why": f"Facebook daily reel limit {REEL_CAP} reached", "media": media})
            log(f"Facebook daily reel limit {REEL_CAP} reached for {page} - {sid} stays Instagram only")
            return ""
        if ig_media:
            prev = dict(prev, ig_media=ig_media)      # owner 22 Nov: kept with a failed post (the share-from-Instagram e-mail)
        return _attempt(page, sid, kind, media, cap, prev, story, src, comment)
    except Exception as e:      # never let Facebook break the Instagram run
        log("Facebook step skipped:", str(e)[:200])
        return ""


def retry_failed(limit=2):
    """post.yml check step: failed Facebook posts of the last 24 h are tried again (at most MAX_TRIES in total)"""
    cut = _now() - dt.timedelta(hours=RETRY_HOURS)
    done = 0
    for f in sorted(STATE.glob("*.json")) if STATE.exists() else []:
        if done >= limit:
            break
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("status") != "failed" or int(d.get("tries", 0)) >= MAX_TRIES or _blocked(d.get("error", "")):
                continue
            if dt.datetime.fromisoformat(d.get("first_try") or d.get("updated")) < cut:
                continue
            if d.get("updated") and _now() - dt.datetime.fromisoformat(d["updated"]) < dt.timedelta(minutes=retry_wait_min(d.get("tries", 0))):
                continue      # owner 27 Nov: after an error wait 10 minutes (5 times), then 1 hour before the last try
            page, sid, kind = d["page"], d["story"], d.get("kind", "reel")
            if str(sid).startswith(("rasipalan", "goldrate")) and os.environ.get("DAILY_FB", "0") != "1":
                continue      # owner 9 Dec: rasipalan + gold no longer go to Facebook - an old failed one is not tried again
            if any(localmedia.is_ref(x) for x in d.get("media") or []):      # owner 21 Nov: it went as a file - no copy is left to try again
                d.update(status="skipped", why="sent as a file (no Cloudinary copy) - not tried again")
                f.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
                continue
            if not creds(page) or paused(page) or (kind == "reel" and posted_last_day(page, "reel") >= REEL_CAP):
                continue
            log(f"trying Facebook again: {page} {sid} {kind} (try {int(d.get('tries', 0)) + 1}/{MAX_TRIES})")
            _attempt(page, sid, kind, d["media"], d["caption"], d, link=d.get("link", ""), comment=d.get("comment", ""))
            done += 1
        except Exception as e:
            log("retry skipped for", f.name, str(e)[:150])
    return done


def status(pages):
    """which pages are set up (never prints a token) and which Facebook page each id points to"""
    for page in pages:
        c = creds(page)
        if not c:
            print(f"{page}: NOT set up (FB_PAGE_ID_{page.upper()} / FB_TOKEN_{page.upper()} missing)")
            continue
        try:
            d = _call("GET", c[0], c[1], fields="id,name")
            print(f"{page}: OK -> Facebook page '{d.get('name')}' ({d.get('id')})")
        except Exception as e:
            print(f"{page}: token/page problem - {str(e)[:200]}")


def recent(pages, n=20):      # owner 22 Nov: 20 (10 missed earlier shares)
    """owner 22 Nov: the page's latest Facebook posts and reels (time IST, first words, link) - read only, never prints a token"""
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    for page in pages:
        c = creds(page)
        if not c:
            print(f"{page}: NOT set up")
            continue
        seen = {}
        for edge, text in (("posts", "message"), ("videos", "description")):
            try:
                for x in (_call("GET", f"{c[0]}/{edge}", c[1], fields=f"created_time,{text},permalink_url", limit=n) or {}).get("data", []):
                    t = dt.datetime.strptime(x["created_time"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone(ist)
                    link = x.get("permalink_url") or ""
                    link = link if link.startswith("http") else "https://www.facebook.com" + link
                    seen.setdefault(link, (t, (x.get(text) or "").split("\n")[0][:70]))
            except Exception as e:
                print(f"{page}: {edge} not read - {str(e)[:150]}")
        print(f"{page}: latest Facebook posts")
        for link, (t, head) in sorted(seen.items(), key=lambda kv: kv[1][0], reverse=True)[:n]:
            print(f"  {t:%d %b %I:%M %p}  {head}  {link}")


def views(pages, n=25):
    """owner 24 Nov ("some Facebook news have 0 views"): the page's latest reels / videos - time, first words, Facebook's processing
    status, whether published, and the play / view counts Facebook gives. Read only, never prints a token."""
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    for page in pages:
        c = creds(page)
        if not c:
            print(f"{page}: NOT set up")
            continue
        try:
            vids = (_call("GET", f"{c[0]}/videos", c[1], fields="created_time,description,published,status,length,permalink_url",
                          limit=n) or {}).get("data", [])
        except Exception as e:
            print(f"{page}: videos not read - {str(e)[:200]}")
            continue
        print(f"{page}: latest {len(vids)} Facebook videos / reels")
        for v in vids:
            t = dt.datetime.strptime(v["created_time"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone(ist)
            st = (v.get("status") or {})
            got = {}
            for m in ("fb_reels_total_plays", "blue_reels_play_count", "post_video_views", "total_video_views", "post_impressions_unique"):
                try:
                    d = (_call("GET", f"{v['id']}/video_insights", c[1], metric=m) or {}).get("data", [])
                    if d:
                        got[m] = (d[0].get("values") or [{}])[0].get("value")
                except Exception as e:
                    got.setdefault("_err", str(e)[:80])
            plays = next((got[k] for k in ("fb_reels_total_plays", "blue_reels_play_count", "total_video_views", "post_video_views") if k in got), "?")
            print(f"  {t:%d %b %I:%M %p} plays={plays} reach={got.get('post_impressions_unique', '?')} status={st.get('video_status', '?')}"
                  f"/{(st.get('publishing_phase') or {}).get('status', '?')} published={v.get('published')} len={v.get('length')}s"
                  f"  {(v.get('description') or '').splitlines()[0][:55] if v.get('description') else ''}"
                  f"{'  [' + got['_err'] + ']' if '_err' in got and plays == '?' else ''}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "retry":
        retry_failed()
    elif cmd == "status":
        status(sys.argv[2:])
    elif cmd == "recent":
        recent(sys.argv[2:])
    elif cmd == "views":
        views(sys.argv[2:])
    else:
        print("usage: facebook.py retry | status <page> [<page>...] | recent <page> [<page>...]")
