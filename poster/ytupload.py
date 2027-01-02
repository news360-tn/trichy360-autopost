"""owner 21 Nov: news reels go to each page's YouTube channel as Shorts AUTOMATICALLY (YouTube Data API v3, the official way).

A page uploads only when its YouTube keys are in GitHub Secrets (one Google Cloud project per page - each project gets
10,000 quota units a day and one upload costs 1,600, so about 6 uploads a day):
  YT_CLIENT_ID_<PAGE>, YT_CLIENT_SECRET_<PAGE>, YT_REFRESH_TOKEN_<PAGE>   (e.g. YT_REFRESH_TOKEN_NAMAKKAL)
Without them nothing happens for that page (the twice-a-day YouTube e-mail stays as it is).
Rules (config.json "youtube_upload"):
  per_day        the important news reels of the day first (power cuts / alerts, then the page's best topics); a power cut still goes
                 after this number, but never more than yt_daily_max (10) uploads a day in all (owner 31 Dec)
  gap_min 90     never a burst: at least 90 minutes between two uploads on one channel
  hours 9-21     IST, only in the day
  privacy        "private" until Google approves the project's YouTube API audit (Google keeps uploads of an unaudited project
                 private anyway); then "public"
The video is read from the Instagram post (no Cloudinary); title / description / tags as in the YouTube e-mail (youtube.py).
Called by post.py's posting check - at most ONE upload per page per run. Records: poster/yt_uploaded/<page>.json (committed).
Never raises."""
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import safeerr      # noqa: E402,F401 - errors without the token (public logs)

HERE = Path(__file__).resolve().parent
STATE = HERE / "yt_uploaded"
IST = timezone(timedelta(hours=5, minutes=30))
TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"


LIMIT_WAIT_H = 6      # owner 29 Nov (safe first): the wait after an upload-limit refusal when none of our uploads is in the last 24 hours (was 2 for every refusal - each refused try uses the API allowance); otherwise limit_until() below
RETRY_WAIT_MIN = 15      # owner 31 Dec: 15 minutes, as on Instagram. owner 25 Nov: a failed upload waits 10 minutes before the next try
LAST_WAIT_MIN = 60       # owner 27 Nov: after 5 failed retries, one last try 1 hour later
POWER_GAP_MIN = 15      # owner 7 Dec: power cut news must go to YouTube - it waits at most 15 min after the last upload
FAIL_TRIES = 7           # owner 27 Nov: first try + 5 retries + 1 last retry; then this reel is given up (the next reel goes on)


def log(*a):
    print(datetime.now(IST).strftime("%H:%M:%S"), "  youtube upload:", *a, flush=True)


def keys(page):
    k = re.sub(r"[^A-Z0-9]", "_", page.upper())
    vals = [os.environ.get(f"YT_{n}_{k}", "").strip() for n in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN")]
    return vals if all(vals) else None


def settings(config):
    s = dict({"enabled": True, "per_day": 5, "gap_min": 90, "hours": [9, 21], "privacy": "private"}, **((config or {}).get("youtube_upload") or {}))
    s["per_day"] = min(int(s["per_day"]), 35)      # owner 25 Nov: up to 35 a day, the same as Instagram      # owner 23 Nov: uploads now have their own 100-a-day API allowance (was 6 x 1,600 units); 30 keeps the channel safe
    s["yt_daily_max"] = 0 if os.environ.get("YT_DAILY_MAX_OFF") == "1" else max(0, int(((config or {}).get("yt_daily_max") or 0)))      # owner 22 Dec: HARD maximum of uploads a day on one channel (config yt_daily_max, 10), daily videos included; owner 31 Dec: a power cut too
    s["power_cut_only"] = bool(((config or {}).get("power_cut_only") or {}).get("youtube")) and os.environ.get("YT_POWER_ONLY_OFF") != "1"      # owner 17 Dec (tests/conftest.py sets the OFF switch for the older tests)
    s["important_only"] = bool(((config or {}).get("important_news_only") or {}).get("youtube")) and os.environ.get("YT_POWER_ONLY_OFF") != "1"      # owner 24 Dec: important news only
    return s


def _state(page):
    try:
        return json.loads((STATE / f"{page}.json").read_text(encoding="utf-8"))
    except Exception:
        return {"uploads": []}


def _save(page, d):
    STATE.mkdir(parents=True, exist_ok=True)
    cut = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    d["uploads"] = [u for u in d.get("uploads", []) if u.get("at", "") >= cut]
    (STATE / f"{page}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def now_test():
    """owner 7 Dec: a manual 'youtube_now' run - one top news per page now, also outside the upload hours (every other limit stays)"""
    return os.environ.get("YT_NOW", "") in ("1", "true", "yes")


BROKEN_LOGIN = re.compile(r"disabled_client|invalid_client|unauthorized_client|invalid_grant|deleted_client")


def key_mark(page):
    """a short fingerprint of the page's YouTube keys (never the keys) - new keys clear a 'login broken' switch-off"""
    import hashlib
    k = keys(page) or ["", "", ""]
    return hashlib.sha256("|".join(k).encode()).hexdigest()[:12]


def login_off(page, st_=None):
    """owner 7 Dec ("not working do not retry again, disable it"): the Google login of this channel was refused for good
    (client disabled / token revoked) - no more tries until new YouTube keys are saved"""
    off = (st_ if st_ is not None else _state(page)).get("login_broken") or {}
    return off if off and off.get("keys") == key_mark(page) else None


def due(page, s, now, daily=False, gap=None, cut=False):
    """'' when this channel may upload now, else why not. owner 25 Nov: the daily rasipalan / gold rate (daily=True) never count
    for the day's news limit and still go when it is reached - but not after YouTube itself refused (quota / upload limit).
    owner 24 Dec: cut=True (only a power cut may go): the day's news number and our own 24-hour cap do not hold it - YouTube's refusal
    does, and (owner 31 Dec) the hard maximum yt_daily_max too"""
    ist = now.astimezone(IST)
    off = login_off(page)
    if off:
        return f"switched off - the channel's Google login was refused ({off.get('why', '')}); set new YouTube keys to turn it back on"
    if not cut and not (s["hours"][0] <= ist.hour < s["hours"][1]) and not now_test():      # owner 24 Dec: a power cut is never missed - it goes at night too
        return "outside the upload hours"
    st_ = _state(page)
    lim = st_.get("limit_until")
    if lim and now < datetime.fromisoformat(lim):
        return f"this channel's YouTube upload limit was reached - tried again after {datetime.fromisoformat(lim).astimezone(IST):%H:%M} IST"
    cap = int(s.get("channel_cap_24h") or 0)      # owner 29 Nov (safe first): a new channel may upload about 10 videos in a rolling 24 hours (daily videos included) - never ask for more
    if cap and not cut:
        ats = _last_day(st_, now)
        if len(ats) >= cap:
            free = ats[len(ats) - cap] + timedelta(hours=24)
            return f"{len(ats)} uploads in the last 24 hours - this channel's YouTube allowance ({cap}); the next one fits after {free.astimezone(IST):%H:%M} IST"
    ups = st_.get("uploads", [])
    day = ist.strftime("%Y-%m-%d")
    today = [u for u in ups if u.get("day") == day]
    ymax = int(s.get("yt_daily_max") or 0)
    if ymax:      # owner 22 Dec: the hard maximum stops every upload (also the daily video), owner 31 Dec: a power cut too; no "day's limit" words - that would let the daily video go
        used = [u for u in today if u.get("title") != "limit"]
        if len(used) >= ymax:
            return f"{len(used)} uploads today - the hard maximum of {ymax} a day (config yt_daily_max)"
    if daily:
        if any(u.get("title") == "limit" for u in today):
            return "YouTube's own daily limit was reached (quota) - no more uploads today"
    else:
        news = [u for u in today if not u.get("daily")]
        if len(news) >= s["per_day"]:
            return f"{len(news)} uploads today - the day's limit"
    stt = _state(page)
    err = stt.get("failed_at")
    wait = LAST_WAIT_MIN if int(stt.get("fail_n", 0)) >= FAIL_TRIES - 1 else RETRY_WAIT_MIN      # owner 27 Nov: 10 min x 5, then 1 hour once
    if err and (now - datetime.fromisoformat(err)).total_seconds() < wait * 60:
        return f"an upload error less than {wait} min ago - tried again after {wait} minutes"
    last = max((u.get("at", "") for u in ups), default="")
    g = s["gap_min"] if gap is None else gap
    if last and (now - datetime.fromisoformat(last)).total_seconds() < g * 60:
        return f"less than {g} min since the last upload"
    return ""


def limit_until(st, now, stated=None):
    """owner 29 Nov (safe first): YouTube refused for the channel's upload limit. That limit counts a ROLLING 24 hours, so the next
    upload fits when the oldest upload of the last 24 hours is a day old (+10 minutes; never sooner than 1 hour) - trying earlier only
    gets refused again and uses the API allowance. The wait YouTube itself states wins; LIMIT_WAIT_H when no upload of ours is in the window."""
    if stated:
        return now + timedelta(hours=stated)
    ats = _last_day(st, now)
    if ats:
        return max(ats[0] + timedelta(hours=24, minutes=10), now + timedelta(hours=1))
    return now + timedelta(hours=LIMIT_WAIT_H)


def _last_day(st, now):
    """the times of this channel's uploads of the last 24 hours, oldest first"""
    out = []
    for u in st.get("uploads", []):
        try:
            t = datetime.fromisoformat(u.get("at", ""))
        except Exception:
            continue
        if u.get("youtube") and timedelta(0) <= now - t < timedelta(hours=24):
            out.append(t)
    return sorted(out)


API = "https://www.googleapis.com/youtube/v3"
PLAYLIST_TOPIC = {"power_cut": "power cut news", "accident": "accident news", "crime": "crime news", "jobs": "jobs news",
                  "weather": "weather news", "temple": "temple news", "politics": "politics news"}


def _playlist_name(cap):
    """the topic playlist of a Short: rasipalan / gold rate / power cut / accident / crime / jobs / ... / other news"""
    if re.search(r"ராசிபலன்", cap or ""):
        return "rasi palan"
    if re.search(r"தங்கம்.{0,25}விலை|Gold rate|GoldRate", cap or "", re.I):
        return "gold rate"
    try:
        import sys as _s
        _s.path.insert(0, str(HERE.parent / "research_free"))
        import learned
        return PLAYLIST_TOPIC.get(learned.topic(cap or ""), "news")
    except Exception:
        return "news"


def extras(page, tok, vid, comment, cap, now=None):
    """owner 25 Nov: after an upload - (1) the Instagram source comment as the Short's first comment, (2) the Short into its topic
    playlist (created once per channel). Both need the channel's login WITH the youtube.force-ssl permission; with the upload-only login
    YouTube refuses (403) and both are switched off for a day (no repeated refused calls). YouTube's API cannot PIN a comment.
    Never raises: the upload itself is already done."""
    now = now or datetime.now(timezone.utc)
    st = _state(page)
    off = st.get("extras_off_until")
    if off and now < datetime.fromisoformat(off):
        return
    head = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}

    def refused(r, what):
        if r.status_code == 403 and ("insufficient" in r.text.lower() or "permission" in r.text.lower() or "scope" in r.text.lower()):
            st["extras_off_until"] = (now + timedelta(days=1)).isoformat(timespec="seconds")
            _save(page, st)
            log(f"{page}: {what} not added - the channel login needs the extra YouTube permission (youtube.force-ssl); tried again tomorrow")
            return True
        log(f"{page}: {what} not added ({r.status_code}): {r.text[:200]}")
        return r.status_code == 403
    try:
        if comment:
            r = requests.post(f"{API}/commentThreads", params={"part": "snippet"}, headers=head, timeout=60, data=json.dumps(
                {"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": comment.strip()[:9000]}}}}, ensure_ascii=False).encode("utf-8"))
            if r.status_code < 300:
                log(f"{page}: first comment added (pin it in YouTube Studio if you want it on top)")
            elif refused(r, "first comment"):
                return
        import youtube
        name = youtube.PAGE_EN.get(page, page.title())
        topic = _playlist_name(cap)
        lists = st.setdefault("playlists", {})
        pid = lists.get(topic)
        if not pid:
            r = requests.post(f"{API}/playlists", params={"part": "snippet,status"}, headers=head, timeout=60, data=json.dumps(
                {"snippet": {"title": f"{name} {topic} | {name} 360", "description": f"Daily {name} {topic} - {name} 360",
                             "defaultLanguage": "ta"}, "status": {"privacyStatus": "public"}}, ensure_ascii=False).encode("utf-8"))
            if r.status_code >= 300:
                refused(r, "playlist")
                return
            pid = lists[topic] = r.json()["id"]
            _save(page, st)
            log(f"{page}: playlist made: {name} {topic}")
        r = requests.post(f"{API}/playlistItems", params={"part": "snippet"}, headers=head, timeout=60, data=json.dumps(
            {"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}}).encode("utf-8"))
        if r.status_code < 300:
            log(f"{page}: added to the playlist '{name} {topic}'")
        else:
            if r.status_code == 404:      # the playlist was deleted on YouTube - made again next time
                lists.pop(topic, None)
                _save(page, st)
            refused(r, "playlist item")
    except Exception as e:
        log(f"{page}: comment / playlist skipped:", str(e)[:200])


CHANNEL_NAMES = {"namakkal": ["namakkal", "நாமக்கல்"], "rasipuram": ["rasipuram", "ராசிபுரம்", "இராசிபுரம்"],
                 "coimbatore": ["coimbatore", "kovai", "கோவை", "கோயம்புத்தூர்"], "erode": ["erode", "ஈரோடு"], "karur": ["karur", "கரூர்"],
                 "salem": ["salem", "சேலம்"], "tirupur": ["tirupur", "tiruppur", "திருப்பூர்"], "trichy": ["trichy", "tiruchi", "திருச்சி"]}


def channel_ok(page, tok, s, now=None):
    """owner 25 Nov (other pages' Shorts appeared on the Namakkal channel - their logins were made on the wrong channel): with
    "verify_channel" on, a page uploads ONLY when YouTube confirms the login's channel name is this page's (e.g. 'Karur 360').
    Needs the login with the youtube.force-ssl permission; until then the page does not upload. Checked once a day. ('' = ok)"""
    if not s.get("verify_channel"):
        return ""
    now = now or datetime.now(timezone.utc)
    day = now.astimezone(IST).strftime("%Y-%m-%d")
    st = _state(page)
    v = st.get("channel_check") or {}
    if v.get("day") == day and v.get("ok"):
        return ""
    if v.get("day") == day and v.get("checked_at") and (now - datetime.fromisoformat(v["checked_at"])).total_seconds() < 3600:
        return v.get("why") or "channel not confirmed"
    why, title = "", ""
    try:
        r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                         headers={"Authorization": "Bearer " + tok}, timeout=60)
        if r.status_code == 200 and (r.json().get("items") or []):
            title = r.json()["items"][0]["snippet"].get("title", "")
            low = title.lower()
            mine = CHANNEL_NAMES.get(page, [page])
            others = [w for pg, ws in CHANNEL_NAMES.items() if pg != page for w in ws if not any(w in m or m in w for m in mine)]
            if not any(w in low for w in mine) or any(w in low for w in others):
                why = f"the login is for the channel '{title}', not this page's channel - NOT uploaded (make the login again on the right channel)"
        elif r.status_code == 403:
            body = str(getattr(r, "text", "") or "")      # owner 29 Nov: four channels were stopped a whole morning with the wrong reason - YouTube's own reason is kept
            said = re.search(r'"reason"\s*:\s*"([^"]+)"', body)
            if "quota" in body.lower():
                why = "YouTube's daily API allowance for this channel is used up - uploads go on after it resets (13:30 IST)"
            else:
                why = "the channel cannot be confirmed - the login needs the extra permission (youtube.force-ssl); not uploaded until then" + (f" [YouTube says: {said.group(1)}]" if said else "")
        else:
            why = f"the channel could not be read ({r.status_code}) - not uploaded this hour"
    except Exception as e:
        why = f"the channel could not be read ({str(e)[:80]}) - not uploaded this hour"
    st["channel_check"] = {"day": day, "ok": not why, "why": why, "title": title, "checked_at": now.isoformat(timespec="seconds")}
    _save(page, st)
    if not why:
        log(f"{page}: channel confirmed: {title}")
    return why


def access_token(page):
    cid, sec, ref = keys(page)
    r = requests.post(TOKEN_URL, data={"client_id": cid, "client_secret": sec, "refresh_token": ref, "grant_type": "refresh_token"}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(safeerr.clean(f"YouTube login refused ({r.status_code}): {r.text[:200]}"))
    return r.json()["access_token"]


SYNTHETIC = [True]      # set from config youtube "synthetic_media" (default on) in catchup()


def upload(token, path, title, description, tags, privacy):
    """resumable upload (YouTube Data API v3 videos.insert); returns the video id"""
    meta = {"snippet": {"title": title[:100], "description": description[:4900], "tags": [t.strip() for t in tags.split(",") if t.strip()][:15],
                        "categoryId": "25", "defaultLanguage": "ta", "defaultAudioLanguage": "ta"},      # 25 = News & Politics; owner 25 Nov: Tamil
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False,
                       # owner 16 Dec: every reel has an AI voice and AI / illustrated pictures - YouTube's altered or synthetic content
                       # disclosure (support.google.com/youtube/answer/14328491); config youtube "synthetic_media": false switches it off
                       "containsSyntheticMedia": SYNTHETIC[0]}}
    size = os.path.getsize(path)
    r = requests.post(UPLOAD_URL, params={"uploadType": "resumable", "part": "snippet,status"},
                      headers={"Authorization": "Bearer " + token, "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)},
                      data=json.dumps(meta, ensure_ascii=False).encode("utf-8"), timeout=60)
    if r.status_code != 200 or not r.headers.get("Location"):
        raise RuntimeError(safeerr.clean(f"YouTube upload not started ({r.status_code}): {r.text[:300]}"))
    with open(path, "rb") as f:
        u = requests.put(r.headers["Location"], headers={"Authorization": "Bearer " + token, "Content-Type": "video/mp4"}, data=f, timeout=600)
    if u.status_code not in (200, 201):
        raise RuntimeError(f"YouTube upload refused ({u.status_code}): {u.text[:300]}")
    return u.json()["id"]


LATE_SKIP = re.compile(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்த|டாப்\s*5|power\s*(cut|shut)", re.I)      # a day later these are over


def choose(news, late, daily, s, daily_only=False, power_only=False):
    """owner 7 Dec: the reel to upload now - the day's most important news (power cut first), at most per_day (5) a day; power cut
    news always goes, even after the 5 (power_only / daily_only); rasipalan / gold rate only when "daily_videos" is on"""
    import youtube
    import expired
    import calmnews
    if calmnews.on("youtube"):      # owner 31 Dec: no sensitive news on YouTube; power cuts and general useful news only
        news, late = [[x for x in some if not calmnews.keep_off("youtube", x.get("caption"))] for some in (news, late)]
        s = dict(s, important_only=False)
    if s.get("power_cut_only"):      # owner 17 Dec: YouTube = power cut news + the daily rasipalan / morning gold rate; no other news
        power = [x for x in list(news) + list(late) if expired.power_cut_strict(x.get("caption"))]
        if power_only:      # only a power cut may go now (after the day's number / before the gap)
            return youtube.pick(power, 1)
        return (daily[:1] if s.get("daily_videos", True) else []) or youtube.pick(power, 1)
    if not s.get("daily_videos", True):
        daily = []
    if s.get("important_only"):      # owner 24 Dec: power cuts, rasipalan, morning gold rate and important news only
        news, late = [x for x in news if youtube.important(x.get("caption"))], [x for x in late if youtube.important(x.get("caption"))]
    power = [x for x in news if expired.power_cut_strict(x.get("caption"))] if s.get("power_cut_always") else []
    if power_only:
        return youtube.pick(power, 1)
    if daily_only:
        return daily[:1] or youtube.pick(power, 1)
    if now_test():      # owner 7 Dec: the manual check uploads the top NEWS (power cut first), not the rasipalan / gold rate
        return youtube.pick(power, 1) or youtube.pick(news, 1) or youtube.pick(late, 1) or daily[:1]
    return daily[:1] or youtube.pick(news, 1) or youtube.pick(late, 1)


def catchup(post, now=None):
    """one upload per page per run, for every page with its YouTube keys"""
    import localmedia
    import youtube
    now = now or datetime.now(timezone.utc)
    s = settings(post.CONFIG)
    if not s["enabled"] or post.DRY:
        return
    for page in post.LABEL:
        m = None
        try:
            if not keys(page):
                continue
            why = due(page, s, now)
            daily_only = False
            if "the day's limit" in why:      # owner 25 Nov: the news limit is reached - the rasipalan / gold rate may still go
                why, daily_only = due(page, s, now, daily=True), True
            power_only = False
            if why and s.get("power_cut_always") and due(page, s, now, daily=True, gap=POWER_GAP_MIN, cut=True) == "":
                waited, why, power_only = why, "", True      # owner 7 Dec: only a power cut reel may go now (after the day's number / before the gap)
            if why:
                log(f"{page}: waits ({why})")
                continue
            if s.get("verify_channel"):      # owner 25 Nov: never upload to another page's channel
                bad = channel_ok(page, access_token(page), s, now)
                if bad:
                    log(f"{page}: {bad}")
                    continue
            st = _state(page)
            done = {u.get("ig") for u in st.get("uploads", [])} | set(st.get("given_up", []))      # owner 27 Nov: a reel given up after 7 tries
            token = post.bridge_get("token", page=page)["token"]
            uname = post.ig_account(token)[1]
            day = now.astimezone(IST).strftime("%Y-%m-%d")
            feed = post.ig("GET", "me/media", token, fields="id,caption,media_type,permalink,timestamp,media_url", limit=40).get("data") or []
            vids = [m for m in feed if m.get("media_type") == "VIDEO" and m.get("id") not in done and m.get("timestamp")]
            todays = [m for m in vids if youtube.when(m["timestamp"]).strftime("%Y-%m-%d") == day]
            # owner 28 Nov ("creating all the video must post"): a news reel that was not uploaded on its own day (the channel's limit, an
            # error) goes up the next day, after today's news - never yesterday's rasipalan / gold rate / top 5 / power cut
            yday = (now.astimezone(IST) - timedelta(days=1)).strftime("%Y-%m-%d")
            late = [m for m in vids if youtube.when(m["timestamp"]).strftime("%Y-%m-%d") == yday
                    and not youtube.SKIP.search(m.get("caption") or "") and not LATE_SKIP.search(m.get("caption") or "")]
            daily = [m for m in todays if youtube.SKIP.search(m.get("caption") or "")]      # owner 25 Nov: rasipalan / gold rate on YouTube too, first
            import expired
            news = [m for m in todays if not youtube.SKIP.search(m.get("caption") or "")]
            # owner 24 Dec: a power cut posted just before midnight still goes after midnight
            news += [m for m in vids if m not in todays and expired.power_cut_strict(m.get("caption")) and (now - youtube.when(m["timestamp"])).total_seconds() <= 6 * 3600]
            # owner 5 Dec: news older than 24 h is never uploaded - marked expired
            def _fresh(x):
                if expired.power_cut(x.get("caption")):      # owner 5 Dec: power cut news is never dropped for age
                    return True
                return (now - youtube.when(x["timestamp"])).total_seconds() <= 24 * 3600
            for x in [x for x in news + late if not _fresh(x)]:
                expired.mark("youtube", page, x.get("id"), "Instagram post older than 24 h - not uploaded")
            news = [x for x in news if _fresh(x)]
            late = [x for x in late if _fresh(x)]
            best = choose(news, late, daily, s, daily_only, power_only)
            if not best:
                log(f"{page}: " + (f"waits ({waited})" if power_only else "no new news reel to upload"))
                continue
            m = best[0]
            path = localmedia.download(m.get("media_url") or "", "youtube.mp4") if m.get("media_url") else None
            if not path:
                log(f"{page}: the reel's video could not be read - tried again in a later run")
                continue
            d = youtube.details(m, page, uname)
            src = post.comment_for(m.get("id")) if hasattr(post, "comment_for") else ""
            if src:      # owner 25 Nov: the Instagram first comment (source + link) at the top, after the 3 hashtags line
                tagline, _, rest = d["description"].partition("\n")
                d["description"] = (tagline + "\n\n" + src.strip() + "\n" + rest)[:4900]
            tok = access_token(page)
            SYNTHETIC[0] = bool(s.get("synthetic_media", True))
            vid = upload(tok, path, d["title"], d["description"], d["tags"], s["privacy"])
            st.setdefault("uploads", []).append({"ig": m["id"], "youtube": vid, "day": day, "at": now.isoformat(timespec="seconds"),
                                                 "title": d["title"], **({"daily": True} if m in daily else {})})
            for k in ("failed_at", "fail_n", "fail_ig"):
                st.pop(k, None)
            _save(page, st)
            log(f"{page}: uploaded to YouTube ({s['privacy']}) https://youtube.com/shorts/{vid} - {d['title'][:60]}")
            extras(page, tok, vid, src, m.get("caption") or "")      # owner 25 Nov: first comment + topic playlist (needs the extra permission)
        except Exception as e:
            log(f"{page}: not uploaded (tried again in {RETRY_WAIT_MIN} minutes):", str(e)[:250])
            try:      # owner 26 Nov: every posting error is noted at once
                import errnote
                errnote.note("YouTube", (m.get("id") if "m" in locals() and isinstance(m, dict) else ""), e, RETRY_WAIT_MIN, page)
            except Exception:
                pass
            try:      # owner 27 Nov: after an error wait 10 minutes (5 times), then 1 hour once; then this reel is given up
                st = _state(page)
                st["failed_at"] = now.isoformat(timespec="seconds")
                mid = (m or {}).get("id", "")
                if re.search(r"exceeded the number of videos|uploadLimitExceeded|quotaExceeded", str(e)):
                    mid = ""      # a channel limit / day quota is a block (its own wait below), not this reel's fault - never gives it up
                bad = BROKEN_LOGIN.search(str(e))
                if bad and "login refused" in str(e):      # owner 7 Dec: a disabled / revoked login is never retried
                    st["login_broken"] = {"at": now.isoformat(timespec="seconds"), "why": bad.group(0), "keys": key_mark(page)}
                    log(f"{page}: YouTube switched off for this page - the Google login says '{bad.group(0)}'; set new YouTube keys to turn it back on")
                    mid = ""
                st["fail_n"] = int(st.get("fail_n", 0)) + 1 if mid and st.get("fail_ig") == mid else 1
                st["fail_ig"] = mid
                if mid and st["fail_n"] >= FAIL_TRIES:
                    log(f"{page}: reel {mid} not uploaded after {FAIL_TRIES} tries - given up, the next reel goes on")
                    st["given_up"] = (st.get("given_up", []) + [mid])[-200:]
                    for k in ("failed_at", "fail_n", "fail_ig"):
                        st.pop(k, None)
                _save(page, st)
            except Exception:
                pass
            if "exceeded the number of videos" in str(e) or "uploadLimitExceeded" in str(e):      # owner 25 Nov: this CHANNEL's own upload limit
                try:      # (new / unverified channels: a few Shorts per 24 h) - older uploads age out, so wait 2 hours, not the whole day
                    st = _state(page)
                    import blockwait      # owner 27 Nov: the wait YouTube states, else 2 hours
                    st["limit_until"] = limit_until(st, now, blockwait.stated_hours(e)).isoformat(timespec="seconds")      # owner 29 Nov: when the rolling 24 hours free a place
                    _save(page, st)
                except Exception:
                    pass
            elif "quotaExceeded" in str(e):      # the project's API quota for the day: no more tries today
                st = _state(page)
                st.setdefault("uploads", []).extend({"ig": "", "youtube": "", "day": now.astimezone(IST).strftime("%Y-%m-%d"),
                                                     "at": now.isoformat(timespec="seconds"), "title": "limit"} for _ in range(int(s["per_day"])))      # owner 24 Nov: the whole day's allowance (was 6 - with 20 a day it kept trying after the quota)
                _save(page, st)
