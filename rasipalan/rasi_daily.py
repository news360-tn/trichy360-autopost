"""Daily rasipalan carousel - collects at 7:31 AM IST, writes, checks, renders and posts at once (one post per page per day).

  PAGE=trichy python rasipalan/rasi_daily.py   -> திருச்சி 360, calendar design, no collaborator
  DRY_RUN=1 -> everything except publishing (slides kept in out/rasipalan for review)
Environment: BRIDGE_URL, BRIDGE_KEY (page tokens), CLOUDINARY_CLOUD, CLOUDINARY_PRESET, model keys (see research_free/llm.py)."""
import json, os, sys, time
from datetime import datetime, timedelta
from pathlib import Path

import requests
from pathlib import Path as _Here      # noqa: E402
from sys import path as _path      # noqa: E402
_path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
import safeerr      # noqa: E402,F401 - errors without the token (public logs)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import rasi_panchang as P      # noqa: E402
import rasi_festivals as festivals, rasi_sources as sources, rasi_writer as writer, rasi_render as render      # noqa: E402

PAGE = os.environ.get("PAGE", "namakkal")
REEL = os.environ.get("RASI_REEL", "1") != "0"      # owner 20 Nov: the rasipalan goes out as a REEL (the carousel only when the reel fails)
DRY = os.environ.get("DRY_RUN", "") in ("1", "true", "yes")
START_AT = os.environ.get("START_AT", "02:20")      # owner 14 Dec night: the கிளி ஜோசியம் is BUILT from 02:20 (Daily Thanthi publishes about 01:00,
# Maalaimalar about 02:15) and published at PUBLISH_AT - was: start 05:00 and post when built (it went out 06:50-07:45)
PUBLISH_AT = os.environ.get("PUBLISH_AT", "05:00")      # owner 14 Dec night: the rasipalan goes out every morning at 5:00 AM IST
# owner 1 Nov: never miss a day - post as soon as the sources have it. 2 sources wanted; after ONE_SOURCE_AT one source is enough;
# trying continues until GIVE_UP_AT (only then the run fails and GitHub e-mails the owner)
ONE_SOURCE_AT = os.environ.get("ONE_SOURCE_AT", "04:30")      # owner 14 Dec night: one source is enough from 04:30, so 5:00 is kept (was 08:00)
# owner 19 Nov: rasipalan must be posted before 9 AM
GIVE_UP_AT = os.environ.get("GIVE_UP_AT", "09:00")
MIN_SOURCES = int(os.environ.get("MIN_SOURCES", "2"))
REPOST = os.environ.get("REPOST", "") == "1"      # by hand: today's post was deleted by the owner - post it again (state file ignored)
FORCE_DATE = os.environ.get("RASI_DATE", "")      # testing only: YYYY-MM-DD
PAGES = {
    "rasipuram": {"brand": "இராசிபுரம் 360", "town": "இராசிபுரம்", "design": "temple", "logo": "logo_rasipuram.png",
                  "collab": "namakkal360.official", "tags": ["#ராசிபலன்", "#RasiPalan", "#இன்றையராசிபலன்", "#Namakkal360", "#Rasipuram360"]},
    "trichy": {"brand": "திருச்சி 360", "town": "திருச்சி", "design": "calendar", "logo": "logo_trichy.png",      # SALEM: add kit/logo_trichy.png
              "collab": "", "tags": ["#ராசிபலன்", "#RasiPalan", "#இன்றையராசிபலன்", "#Trichy", "#Trichy360"]},
}
FEST_TAG = {"diwali": "#Deepavali", "pongal": "#Pongal", "christmas": "#Christmas", "islamic": "#Eid", "murugan": "#Murugan",
            "karthigai": "#KarthigaiDeepam", "newyear": "#NewYear", "tamilnewyear": "#TamilNewYear", "vinayagar": "#VinayagarChathurthi",
            "navaratri": "#AyudhaPooja", "perumal": "#Perumal", "shiva": "#Shivaratri", "krishna": "#KrishnaJayanthi", "national": "#India"}
STATE = HERE / "state" / f"{PAGE}.json"
OUT = ROOT / "out" / "rasipalan" / PAGE
IG = "https://graph.instagram.com"
_RUN_START = datetime.now(P.IST)      # owner 14 Dec night: when this run began (the invite wait stays inside the job's time limit)


def log(*a):
    print(datetime.now(P.IST).strftime("%H:%M:%S"), *a, flush=True)

DAILY_FB = os.environ.get("DAILY_FB", "0") == "1"      # owner 9 Dec: rasipalan + gold no longer go to Facebook


def fb_share(*a, **k):
    """owner 9 Dec ("Rasipalan and gold rate do not post facebook now stop that"): no Facebook share for the daily rasipalan /
    gold rate. DAILY_FB=1 turns it back on (no workflow sets it). Instagram, YouTube and the collab are not touched."""
    if not DAILY_FB:
        log("Facebook: rasipalan / gold rate no longer go to Facebook (owner 9 Dec) - not shared")
        return None
    sys.path.insert(0, str(ROOT / "poster"))
    import facebook
    return facebook.share(*a, **k)



def bridge_get(action, **params):
    if action == "token":
        _guard().check(params.get("page"))
    r = requests.get(os.environ["BRIDGE_URL"], params={"action": action, "key": os.environ["BRIDGE_KEY"], **params}, timeout=120)
    r.raise_for_status()
    d = r.json()
    if not d.get("ok"):
        raise RuntimeError(f"bridge {action}: {d.get('error')}")
    return d


AI_LABEL = [None]      # owner 8 Dec: Meta's "AI info" label on every post, set at posting time only (None = read config.json)


def _ai_label_on():
    if AI_LABEL[0] is None:
        try:
            AI_LABEL[0] = bool(json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("meta_ai_label", True))
        except Exception:
            AI_LABEL[0] = True
    return AI_LABEL[0]


def _label_must():
    """config "ai_label_must" (owner 31 Dec)"""
    if os.environ.get("DAILY_POSTS_ON") == "1":      # the older tests
        return False
    try:
        return bool(json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("ai_label_must", True))
    except Exception:
        return True


def ig(method, path, token, **params):
    """the post's container gets is_ai_generated (never a carousel picture or a story); refused -> the same post once more without it"""
    if (method == "POST" and path.endswith("/media") and params.get("media_type") != "STORIES" and not params.get("is_carousel_item")
            and "is_ai_generated" not in params and _ai_label_on()):
        try:
            return _ig_raw(method, path, token, is_ai_generated="true", **params)
        except RuntimeError as e:
            low = str(e).lower()
            if not ("is_ai_generated" in low or "invalid parameter" in low or "(#100)" in low or "'code': 100" in low):
                raise      # only a refused parameter is tried again without the label - every other error as before
            if _label_must():      # owner 31 Dec: never posted without its AI label
                raise
            d = _ig_raw(method, path, token, **params)
            AI_LABEL[0] = False
            print("Instagram refused the AI label - posted without it:", str(e)[:200], flush=True)
            return d
    return _ig_raw(method, path, token, **params)


def _guard():
    """31 Dec: poster/guard.py - the pages that are off, the stop of every page"""
    import sys
    p = str(Path(__file__).resolve().parent.parent / "poster")
    if p not in sys.path:
        sys.path.insert(0, p)
    import guard
    return guard


def _ig_raw(method, path, token, **params):
    _guard().check("")
    params["access_token"] = token
    for attempt in range(6):
        r = requests.request(method, f"{IG}/{path}", params=params if method == "GET" else None, data=params if method == "POST" else None, timeout=120)
        d = r.json()
        # 19 Nov: Instagram sometimes answers 9007 "media is not ready for publishing" just after the container said FINISHED.
        # Nothing was posted then, so waiting and publishing again is safe (never a double post).
        err = d.get("error") if isinstance(d.get("error"), dict) else {}
        if path.endswith("/media_publish") and err.get("code") == 9007 and attempt < 5:
            time.sleep(10)
            continue
        break
    if r.status_code >= 400 or "error" in d:
        _guard().saw("a page (daily posts)", d.get("error", d))
        raise RuntimeError(safeerr.clean(f"Instagram {path}: {d.get('error', d)}"))
    return d


def wait_ready(cid, token, minutes=6):
    end = time.time() + minutes * 60
    while time.time() < end:
        st = ig("GET", cid, token, fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"container {cid} {st}")
        time.sleep(5)
    raise RuntimeError(f"container {cid} not ready")


def upload(path):
    """owner 24 Nov: Cloudinary first; when it refuses, the image is kept in the page's GitHub repository (poster/githost.py)"""
    sys.path.insert(0, str(ROOT / "poster"))
    import githost
    return githost.fallback(lambda: _upload_cloudinary(path), path, "image", log=lambda *a: print(*a, flush=True))


def _upload_cloudinary(path):
    for attempt in range(3):      # 19 Nov: Cloudinary sometimes refuses once (400 / 5xx) - try again and log its reason
        with open(path, "rb") as f:
            r = requests.post(f"https://api.cloudinary.com/v1_1/{os.environ['CLOUDINARY_CLOUD']}/image/upload",
                              data={"upload_preset": os.environ["CLOUDINARY_PRESET"], "folder": "trichy360"}, files={"file": f}, timeout=300)
        if r.ok:
            break
        print(f"cloudinary upload {r.status_code} (try {attempt + 1}/3): {r.text[:300]}", flush=True)
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    return r.json()["secure_url"]


def upload_video(path):
    """owner 24 Nov: Cloudinary first; when it refuses, the video is kept in the page's GitHub repository (poster/githost.py)"""
    sys.path.insert(0, str(ROOT / "poster"))
    import githost
    return githost.fallback(lambda: _upload_video_cloudinary(path), path, "video", log=lambda *a: print(*a, flush=True))


def _upload_video_cloudinary(path):
    """the rasipalan reel -> Cloudinary (this page's own folder: the 6-hourly clean-up removes it after 48 h)"""
    for attempt in range(3):
        with open(path, "rb") as f:
            r = requests.post(f"https://api.cloudinary.com/v1_1/{os.environ['CLOUDINARY_CLOUD']}/video/upload",
                              data={"upload_preset": os.environ["CLOUDINARY_PRESET"], "folder": "trichy360"}, files={"file": f}, timeout=600)
        if r.ok:
            break
        print(f"cloudinary video upload {r.status_code} (try {attempt + 1}/3): {r.text[:300]}", flush=True)
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    return r.json()["secure_url"]


HANDLES = {"trichy": "trichy360.official", "namakkal": "namakkal360.official", "rasipuram": "rasipuram360.official",      # owner 28 Nov: the real
           "coimbatore": "coimbatore360.official", "erode": "erode360.official", "salem": "salem360.official",      # usernames when Instagram
           "karur": "karur360.official", "tirupur": "tiruppur360.official", "madurai": "madurai360.official",
           "ranipet": "ranipet360.official", "kallakurichi": "kallakurichi360.official"}      # does not answer (never a made-up Tamil name)

# owner 9 Dec: ONE rasipalan reel per group on Instagram. The owner page posts it with its collaborators (owner 27 Dec: no
# rasipalan and no gold rate on Rasipuram 360, and not yet on Madurai / Ranipet / Kallakurichi 360 - the same groups as poster/collab.py)
# and each collaborator page ACCEPTS the invite instead of posting its own, so the same reel shows on all pages and the views
# add up on one reel. A collaborator page that sees no invite by COLLAB_WAIT_UNTIL (or cannot read its invites) posts its own as
# before - a day is never missed. Facebook is unchanged (each page still shares its own reel there). RASI_COLLAB=0 switches it off.
COLLAB_GROUPS = {"namakkal": ["salem", "karur"], "coimbatore": ["erode", "tirupur", "trichy"]}
COLLAB_OWNER = {c: o for o, cs in COLLAB_GROUPS.items() for c in cs}
COLLAB_ON = os.environ.get("RASI_COLLAB", "1") == "1"
COLLAB_WAIT_UNTIL = os.environ.get("COLLAB_WAIT_UNTIL", "08:30")
ACCEPT_HERE = {"trichy": ["madurai", "ranipet", "kallakurichi"]}      # pages whose login this job has (same repository) and that post none of their own
_JOINED = [False]      # the wait for an invite happens once per run


def collab_for(cfg):
    """the collaborators the post invites: the group's pages for an owner page, else the page's own setting"""
    if COLLAB_ON and PAGE in COLLAB_GROUPS:
        return [HANDLES[c] for c in COLLAB_GROUPS[PAGE]]
    return cfg.get("collab") or ""


def _invites(page, method, **params):
    """GET / POST <ig-user>/collaboration_invites for page. Meta serves it only with the Facebook login (graph.facebook.com
    and the page's Facebook token); the Instagram login is tried too in case it is added there later."""
    errs = []
    k = page.upper()
    pid, tok = os.environ.get("FB_PAGE_ID_" + k, "").strip(), os.environ.get("FB_TOKEN_" + k, "").strip()
    if pid and tok:
        try:
            g = "https://graph.facebook.com/" + os.environ.get("FB_GRAPH_VER", "v26.0")
            r = requests.get(f"{g}/{pid}", params={"fields": "instagram_business_account", "access_token": tok}, timeout=60).json()
            igid = ((r or {}).get("instagram_business_account") or {}).get("id")
            if not igid:
                raise RuntimeError("the Facebook page has no Instagram account linked: " + str(r.get("error", r))[:150])
            q = dict(params, access_token=tok)
            r = requests.request(method, f"{g}/{igid}/collaboration_invites", params=q if method == "GET" else None,
                                 data=q if method == "POST" else None, timeout=60).json()
            if "error" in r:
                raise RuntimeError(safeerr.clean(str(r["error"].get("message", r["error"]))[:200]))
            return r
        except Exception as e:
            errs.append("facebook login: " + str(e)[:200])
    try:
        itok = bridge_get("token", page=page)["token"]
        uid = ig("GET", "me", itok, fields="user_id")["user_id"]
        return ig(method, f"{uid}/collaboration_invites", itok, **params)
    except Exception as e:
        errs.append("instagram login: " + str(e)[:200])
    raise RuntimeError("; ".join(errs))


def _todays_invite(invites, p, owner_handle):
    """the invite of today's rasipalan from the group's owner page: (media_id, permalink) or None"""
    mark = f"இன்றைய ராசி பலன் | {p['date_ta']},"
    for inv in invites or []:
        mid = str(inv.get("media_id") or inv.get("id") or "")
        who = str(inv.get("media_owner_username") or inv.get("owner_username") or inv.get("username") or "")
        cap = inv.get("caption") or inv.get("media_caption")
        if not mid or (who and who.lower() != owner_handle.lower()):
            continue
        if cap is None or mark in cap:
            return mid, str(inv.get("permalink") or inv.get("media_url") or "")
    return None


def join_collab(day, p, token=None, sleep=None, now=None):
    """collaborator page: accept today's rasipalan invite from the group's owner page instead of posting its own.
    (media_id, link) when accepted; None -> post its own as before (no invite by COLLAB_WAIT_UNTIL, or invites cannot be read)"""
    owner = COLLAB_OWNER.get(PAGE)
    if DRY or not COLLAB_ON or not owner or _JOINED[0]:
        return None
    _JOINED[0] = True
    sleep, now = sleep or time.sleep, now or (lambda: datetime.now(P.IST))
    oh = HANDLES[owner]
    until = clock(COLLAB_WAIT_UNTIL, day)
    if sleep is time.sleep:      # owner 14 Dec night: a real run started at 02:20 must not reach the job's
        until = min(until, _RUN_START + timedelta(minutes=300))       # 340-minute limit while waiting - it posts its own before that
    while True:
        try:
            hit = _todays_invite(_invites(PAGE, "GET").get("data"), p, oh)
        except Exception as e:
            log(f"collaboration invites cannot be read ({str(e)[:250]}) - this page posts its own rasipalan as before")
            return None
        if hit:
            try:
                _invites(PAGE, "POST", media_id=hit[0], accept="true")
            except Exception as e:
                log(f"{oh}'s rasipalan invite not accepted ({str(e)[:250]}) - this page posts its own rasipalan as before")
                return None
            log(f"accepted {oh}'s rasipalan as collaborator - the same reel shows on this page (nothing posted separately)")
            return hit
        if now() >= until:
            log(f"no rasipalan invite from {oh} by {COLLAB_WAIT_UNTIL} - this page posts its own rasipalan as before")
            return None
        log(f"waiting for {oh}'s rasipalan invite (until {COLLAB_WAIT_UNTIL}) - checking again in 2 minutes")
        sleep(120)


def reel_cfg(cfg, token):
    """the reel's page settings: town, name (without " 360"), the page's real Instagram username, the logo"""
    p = {"town": cfg["town"], "name1": cfg["brand"].replace(" 360", "").strip(), "logo": ROOT / "kit" / cfg["logo"],
         "handle": cfg.get("handle") or HANDLES.get(PAGE) or cfg["brand"].replace(" ", "").lower()}
    if token:
        try:
            p["handle"] = ig("GET", "me", token, fields="username").get("username") or p["handle"]
        except Exception as e:
            log("Instagram username not read for the reel:", str(e)[:120])
    return p


def reel_caption(cap):
    return cap.replace("👉 ஸ்வைப் செய்து உங்கள் ராசியின் முழு பலனைப் பாருங்கள்.", "👉 உங்கள் ராசியின் முழு பலனை Reel-ல் பாருங்கள்.")


def hold_until_publish(day=None):
    """owner 14 Dec night: a rasipalan built before PUBLISH_AT (5:00 AM) is published at PUBLISH_AT - the Instagram container is made and
    processed first, so only the publish call waits. A run that is late (after 5:00), a dry run or a test date posts at once."""
    if DRY or FORCE_DATE:
        return
    now = datetime.now(P.IST)
    at = clock(PUBLISH_AT, day or now.date())
    if now < at:
        log(f"built and ready - publishing at {PUBLISH_AT} ({int((at - now).total_seconds())} s)")
        time.sleep(max(0, (at - now).total_seconds()))


def publish_reel(token, url, cap, collab):
    import rasi_reel
    uid = ig("GET", "me", token, fields="user_id")["user_id"]
    prm = dict(media_type="REELS", video_url=url, caption=cap, share_to_feed="true", thumb_offset=str(rasi_reel.COVER_MS))
    mid, invited = send(uid, token, collab, 15, **prm)
    return mid, ig("GET", mid, token, fields="permalink").get("permalink", ""), bool(invited)


def send(uid, token, collab, minutes, **prm):
    """(media id, usernames invited) - poster/collab.py publish(); a post that is ready before 5:00 AM waits (owner 14 Dec night)"""
    sys.path.insert(0, str(ROOT / "poster"))
    import collab as groups

    def ready(cid):
        wait_ready(cid, token, minutes)
        hold_until_publish()
    return groups.publish(ig, uid, token, collab if isinstance(collab, list) else [collab] if collab else [], ready, log, **prm)


def clock(hhmm, day):
    h, m = map(int, hhmm.split(":"))
    return datetime(day.year, day.month, day.day, h, m, tzinfo=P.IST)


def date_line(p):
    return f"இன்றைய ராசி பலன் | {p['date_ta']}, {p.get('weekday_full') or p['weekday'] + 'க்கிழமை'} ({p['tamil_month']} {p['tamil_day']})"


def already_posted(day, p, token=None):
    try:
        if REPOST:
            raise ValueError("repost: state file ignored")
        st = json.loads(STATE.read_text(encoding="utf-8"))
        if st.get("date") == day.isoformat() and st.get("media_id"):
            return f"state file: posted {st.get('permalink')}"
    except Exception:
        pass
    if token:
        try:
            uid = ig("GET", "me", token, fields="user_id")["user_id"]
            for m in ig("GET", f"{uid}/media", token, fields="caption,timestamp,permalink", limit=15).get("data", []):
                if f"இன்றைய ராசி பலன் | {p['date_ta']}," in (m.get("caption") or ""):      # (day-name spelling changed 1 Nov)
                    return f"Instagram already has today's post {m.get('permalink')}"
        except Exception as e:
            log("could not read recent posts:", str(e)[:150])
    return ""


def hook(rs, day=""):
    best = [rs[i]["rasi"] for i in writer.lucky(rs, day)]      # owner 26 Dec: the same rasis as the reel's cover and voice
    return "இன்று அதிர்ஷ்டம்: " + ", ".join(best) if best else "12 ராசிகளுக்கும் இன்றைய பலன்"


CAROUSEL_BRAND = "360 ராசிபலன்"      # owner 10 Dec: no page name
RASI_TAGS = ["#ராசிபலன்", "#RasiPalan", "#இன்றையராசிபலன்", "#கிளிஜோசியம்", "#DailyHoroscope"]


def caption(cfg, p, fest, notes, rs):
    L = [f"🔆 {date_line(p)}"]
    if fest:
        L.append(f"🪔 {render.greeting(fest)}!" if fest["theme"] not in render.SOLEMN else f"🕊️ {fest['name']}")
    L.append(f"⭐ {hook(rs, p['date'])}")
    L.append(f"⚠️ சந்திராஷ்டமம்: {p['chandrashtamam']}")
    if notes:
        L.append("📿 இன்று: " + " · ".join(notes))
    L.append("")
    for i, r in enumerate(rs):
        L.append(f"{render.GLYPH[i]} {r['rasi']} {'⭐' * r['stars']} – {r['work']}")
    L += ["", f"✨ நல்ல நேரம்: காலை {p['nalla_morning']}, மாலை {p['nalla_evening']}" if p.get("nalla_morning") else "",
          f"🕘 ராகு காலம் {p['rahu']} | எமகண்டம் {p['emagandam']} | குளிகை {p['kuligai']}",
          "👉 ஸ்வைப் செய்து உங்கள் ராசியின் முழு பலனைப் பாருங்கள். குடும்பத்தினருடன் பகிருங்கள்.",
          f"Today Rasi Palan in Tamil | {datetime.fromisoformat(p['date']).strftime('%d %B %Y')} | Daily Horoscope", ""]
    tags = list(RASI_TAGS)      # owner 10 Dec: one post for all pages (collab) - no page name tag
    if fest and FEST_TAG.get(fest["theme"]):
        tags = tags[:2] + [FEST_TAG[fest["theme"]]] + tags[3:]      # Instagram: at most 5 tags (owner rule); page tag stays last
    L.append(" ".join(tags[:5]))
    return "\n".join(L)


def publish(token, urls, cap, collab):
    uid = ig("GET", "me", token, fields="user_id")["user_id"]
    kids = []
    for i, u in enumerate(urls, 1):
        kids.append(ig("POST", f"{uid}/media", token, image_url=u, is_carousel_item="true")["id"])
    for k in kids:
        wait_ready(k, token)
    prm = dict(media_type="CAROUSEL", children=",".join(kids), caption=cap)
    mid, invited = send(uid, token, collab, 6, **prm)
    link = ig("GET", mid, token, fields="permalink").get("permalink", "")
    return mid, link, bool(invited)


def accept_others(p):
    """owner 27 Dec, best effort: Madurai / Ranipet / Kallakurichi 360 have no rasipalan job - Trichy's job accepts their owner page's invite
    for them. Instagram allows that only with the page's Facebook login (FB_PAGE_ID_<PAGE> / FB_TOKEN_<PAGE>); without it the page
    accepts in the app. Never raises and never waits."""
    if DRY or not COLLAB_ON:
        return
    for pg in ACCEPT_HERE.get(PAGE, []):
        if pg not in COLLAB_OWNER:      # not in a group yet
            continue
        oh = HANDLES[COLLAB_OWNER[pg]]
        try:
            hit = _todays_invite(_invites(pg, "GET").get("data"), p, oh)
            if not hit:
                log(f"{pg}: no rasipalan invite from {oh} now")
                continue
            _invites(pg, "POST", media_id=hit[0], accept="true")
            log(f"{pg}: accepted {oh}'s rasipalan as collaborator")
        except Exception as e:
            log(f"{pg}: the rasipalan invite is accepted in the app ({str(e)[:200]})")


def daily_post_on(what):
    """owner 31 Dec: config "daily_posts" {"rasipalan": false, "gold": false} - both are off until the owner wants them again"""
    import json as _json
    if os.environ.get("DAILY_POSTS_ON") == "1":      # the older tests
        return True
    try:
        return bool((_json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8")).get("daily_posts") or {}).get(what, True))
    except Exception:
        return False


def ig_paused_page(pg):
    """owner 21 Nov: the posting job paused this page after an Instagram block / limit (poster/prebuilt/_ig_paused_<page>.json)"""
    import json as _json
    from datetime import datetime as _dt, timezone as _tz
    try:
        d = _json.loads((ROOT / "poster" / "prebuilt" / f"_ig_paused_{pg}.json").read_text(encoding="utf-8"))
        return _dt.fromisoformat(d["until"]) > _dt.now(_tz.utc)
    except Exception:
        return False


SHARE_FROM = (("news360-autopost", "namakkal"), ("erode360-autopost", "erode"), ("salem360-autopost", "salem"), ("karur360-autopost", "karur"),
              ("tirupur360-autopost", "tirupur"), ("trichy360-autopost", "trichy"), ("coimbatore360-autopost", "coimbatore"))


def borrowed_rasis(day):
    """owner 24 Nov: today's 12 rasi texts already written by another 360 page (public repositories), or None"""
    import requests
    for repo, pg in SHARE_FROM:
        if pg == PAGE:
            continue
        try:
            r = requests.get(f"https://raw.githubusercontent.com/news360-tn/{repo}/main/rasipalan/state/rasis_{pg}_{day.isoformat()}.json", timeout=30)
            if r.status_code == 200:
                rs = r.json()
                if rs:
                    log(f"rasipalan text taken from {pg} (today's, same 12 signs)")
                    return rs
        except Exception:
            continue
    return None


def main():
    if PAGE == "rasipuram":      # owner 27 Dec: only news on Rasipuram 360 (a taluk page; its readers see the rasipalan on Namakkal 360)
        log("no rasipalan on Rasipuram 360 (owner 27 Dec) - nothing to do")
        return 0
    if not DRY and not daily_post_on("rasipalan"):
        log("the rasipalan is off (poster/config.json daily_posts, owner 31 Dec) - nothing to do")
        return 0
    cfg = PAGES[PAGE]
    if not DRY and ig_paused_page(PAGE):      # owner 21 Nov: a paused page is not tried (that makes the block / limit longer)
        log(f"Instagram posting is paused on {PAGE} (a block / limit) - no rasipalan try now; it is started again after the pause")
        return 0
    now = datetime.now(P.IST)
    day = datetime.fromisoformat(FORCE_DATE).date() if FORCE_DATE else now.date()
    p = P.compute(day, PAGE)
    log(f"{cfg['brand']} - {date_line(p)}{' (DRY RUN)' if DRY else ''}")
    token = None
    if not DRY:
        token = bridge_get("token", page=PAGE)["token"]
    done = already_posted(day, p, token)
    if done and REPOST:      # wait (max 2 hours) until the owner has deleted the old post, then post again
        for _ in range(60):
            log("REPOST: waiting for the old post to be deleted -", done)
            time.sleep(120)
            done = already_posted(day, p, token)
            if not done:
                break
    if done:
        log("already posted today -", done)
        return 0
    start = clock(START_AT, day)
    if not FORCE_DATE and datetime.now(P.IST) < start:
        wait = (start - datetime.now(P.IST)).total_seconds()
        log(f"waiting {int(wait)} s until {START_AT}")
        time.sleep(max(0, wait))
    got = []
    while True:
        log("collecting today's rasipalan")
        got = sources.collect(day, log)
        t = datetime.now(P.IST)
        need = MIN_SOURCES if t < clock(ONE_SOURCE_AT, day) else 1
        if len(got) >= need or (FORCE_DATE and got):
            break
        if FORCE_DATE or t >= clock(GIVE_UP_AT, day):
            raise SystemExit(f"no source had today's rasipalan by {GIVE_UP_AT} - nothing posted")
        log(f"only {len(got)} source(s) so far (need {need}) - trying again in 4 minutes")
        time.sleep(240)
    if len(got) < MIN_SOURCES:
        log(f"posting with {len(got)} source - the others did not publish today's rasipalan in time")
    art = sources.panchang_article(day, log)
    sources.panchang_extras(art, p, log)
    sources.panchang_vakya(art, p, log)      # owner 1 Nov: திதி / நட்சத்திரம் as Tamil daily calendars print them
    fest, notes, why = festivals.today(day, p, art)
    if why:
        log(why)
    if festivals.table_runs_out_soon(day):
        log("NOTE: festivals.py OFFICIAL table ends soon - add next year's Tamil Nadu Government holiday list")
    try:
        rs = writer.write(got, p["chandrashtamam"], log)
    except Exception as e:      # owner 24 Nov ("2"): every free writer busy - the same day's rasipalan another page already wrote
        rs = borrowed_rasis(day)
        if not rs:
            raise
        log("the AI writers are busy (" + str(e)[:120] + ") - using today's rasipalan text written for another 360 page")
    try:      # kept for the other pages (same 12 signs, same day); committed with rasipalan/state
        (HERE / "state" / f"rasis_{PAGE}_{day.isoformat()}.json").write_text(json.dumps(rs, ensure_ascii=False, indent=1), encoding="utf-8")
        for old in (HERE / "state").glob(f"rasis_{PAGE}_*.json"):
            if old.stem < f"rasis_{PAGE}_{(day - timedelta(days=3)).isoformat()}":
                old.unlink()
    except Exception as e:
        log("rasipalan text not kept:", str(e)[:120])
    # owner 10 Dec: no page name on the rasipalan - the carousel (used only when the reel cannot be made) shows the 360 logo + "360"
    logo360 = ROOT / "kit" / "logo_360_round.png"
    ctx = {"p": p, "fest": fest, "rasis": rs, "logo": f"file://{logo360 if logo360.exists() else ROOT / 'kit' / cfg['logo']}",
           "brand": CAROUSEL_BRAND, "hook": hook(rs, p["date"]), "prows": render.panchang_rows(p, "தமிழ்நாடு")}
    jpgs = render.render(cfg["design"], ctx, OUT)
    cap = caption(cfg, p, fest, notes, rs)
    (OUT / "caption.txt").write_text(cap, encoding="utf-8")
    (OUT / "content.json").write_text(json.dumps({"sources": [g["url"] for g in got], "festival": fest, "notes": notes, "rasis": rs,
                                                  "panchang": p}, ensure_ascii=False, indent=1), encoding="utf-8")
    log("caption:\n" + cap)
    reel = None      # owner 20 Nov: the REEL first; the carousel only when the reel could not be made or posted (a day is never missed)
    if REEL:
        try:
            import rasi_reel
            parrot, rcap = False, reel_caption(cap)
            try:      # owner 28 Nov: the parrot rasipalan (கிளி ஜோசியம்) on every page; the usual reel only when it cannot be made
                import rasi_parrot
                mp4 = rasi_parrot.make(reel_cfg(cfg, token), ctx, OUT / "parrot", log, stills=())
                rcap, parrot = rasi_parrot.with_times(rcap, rasi_parrot.LAST.get("times", "")), True
            except Exception as e:
                log("parrot rasipalan not made - the usual rasipalan reel instead:", str(e)[:300])
                mp4 = rasi_reel.make(reel_cfg(cfg, token), ctx, OUT / "reel", log)
            if DRY:
                log(f"DRY RUN: the reel {mp4} (and {len(jpgs)} backup carousel slides) in {OUT} - not posted")
                return 0
            if already_posted(day, p, token):      # another run finished meanwhile
                log("already posted meanwhile - stop")
                return 0
            vurl = upload_video(mp4)
            joined = join_collab(day, p, token)      # owner 9 Dec: a collaborator page accepts the group's reel instead of its own
            if joined:
                (mid, link), collab_ok, parrot = joined, False, False
            else:
                mid, link, collab_ok = publish_reel(token, vurl, rcap, collab_for(cfg))
            reel = (vurl, rcap)
            if parrot:
                try:      # owner 28 Nov: the first comment asks for the viewer's rasi (Instagram's API cannot pin a comment)
                    ig("POST", f"{mid}/comments", token, message=rasi_parrot.LAST.get("comment", ""))
                except Exception as e:
                    log("first comment not posted:", str(e)[:150])
            log("the rasipalan went out as a REEL")
        except Exception as e:
            log("rasipalan REEL not posted - the carousel goes out instead:", str(e)[:300])
    if not reel:
        if DRY:
            log(f"DRY RUN: {len(jpgs)} slides in {OUT} - not posted")
            return 0
        if already_posted(day, p, token):      # another run finished meanwhile (or the reel was published after all)
            log("already posted meanwhile - stop")
            return 0
        urls = [upload(j) for j in jpgs]
        joined = join_collab(day, p, token)
        if joined:
            (mid, link), collab_ok = joined, False
        else:
            mid, link, collab_ok = publish(token, urls, cap, collab_for(cfg))
    log(f"POSTED {link} (collaborator {'invited' if collab_ok else 'none'})")
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"date": day.isoformat(), "media_id": mid, "permalink": link, "posted_at": datetime.now(P.IST).isoformat(),
                                 "festival": fest, "sources": [g["name"] for g in got]}, ensure_ascii=False, indent=1), encoding="utf-8")
    accept_others(p)
    try:      # owner 2 Nov: the same carousel + a story also go to the page's Facebook page (never touches the Instagram post)
        if reel:      # owner 20 Nov: the reel goes to Facebook as a reel
            fb_share(PAGE, f"rasipalan-{day.isoformat()}", "reel", [reel[0]], reel[1], cfg["tags"][-1], tags=cfg["tags"][:2], always=True)      # owner 11 Nov: the daily rasipalan always goes to Facebook
        else:
            fb_share(PAGE, f"rasipalan-{day.isoformat()}", "photos", urls, cap, cfg["tags"][-1], tags=cfg["tags"][:2], always=True)      # owner 11 Nov: the daily rasipalan always goes to Facebook
    except Exception as e:
        log("Facebook step skipped:", str(e)[:150])
    return 0


if __name__ == "__main__":
    sys.exit(main())
