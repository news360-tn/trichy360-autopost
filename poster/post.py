"""Trichy 360 Instagram poster (runs in GitHub Actions) - photo reel flow.

Flow: the research task queues a story (text + ONE image prompt) -> the picture is made automatically (free models first) ->
the Apps Script bridge saves the image and sets the story to "Queued" -> this job builds the reel and posts it to திருச்சி 360.
One page only (no second page, no collaborator), reels only (no carousel).

  python poster/post.py check   # prints ready=<n> (for the workflow); decides whether the heavy job must run
  python poster/post.py run     # posts the top ready story (reel); one story per run

Environment (GitHub Secrets): BRIDGE_URL, BRIDGE_KEY, CLOUDINARY_CLOUD, CLOUDINARY_PRESET.  DRY_RUN=1 -> render + upload, no publishing.
"""
import base64, json, os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import safeerr      # noqa: E402,F401 - errors without the token (public logs)
import localmedia      # owner 21 Nov: reels / stories sent as FILES (no Cloudinary) wherever Meta allows it
import igdirect       # owner 21 Nov: the Instagram file upload (Instagram API with Facebook login)
import pacing         # owner 28 Nov: the common posting day - the pause in the weakest hours, the best hours, every written news posted
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "kit"
REEL = ROOT / "reel"
OUT = ROOT / "out"
IST = timezone(timedelta(hours=5, minutes=30))
CONFIG = json.loads((Path(__file__).resolve().parent / "config.json").read_text())
sys.path.insert(0, str(Path(__file__).resolve().parent))
import newsposter      # noqa: E402 - owner 27 Dec: a part of the news as posters (one switch: config.json news_poster)
CONFIG = newsposter.day_plan(CONFIG)      # the poster day (30 a day, evenly spaced) while the switch is on; unchanged when it is off

BRIDGE_URL = os.environ.get("BRIDGE_URL", "")
BRIDGE_KEY = os.environ.get("BRIDGE_KEY", "")
CLOUD = os.environ.get("CLOUDINARY_CLOUD", "")
PRESET = os.environ.get("CLOUDINARY_PRESET", "")
START = time.time()
DRY = os.environ.get("DRY_RUN", "") in ("1", "true", "yes")
PREBUILD = os.environ.get("PREBUILD", "") in ("1", "true", "yes")   # build + upload only; the posting run then publishes at once
CACHE = ROOT / "poster" / "prebuilt"
IG_HOST = "https://graph.instagram.com"
IG_VER = os.environ.get("IG_API_VERSION", "")

# ---- the page (Trichy 360; placeholders until the owner decides - change them HERE only)
PAGE = "trichy"
PAGES = ("trichy",)      # the only page (no collab)
ALL_ROWS = []      # every row of the queue (set in main) - used to spot the same news posted before
READY_N = [0]      # owner 14 Dec: ready news of this run (main) - the gap right before publishing is worked out with it
ALERT_FILE = ROOT / ".post_alert"      # owner 14 Dec: 'published but not recorded' / ERROR lines - the workflow turns the run red at the very end
LOGO = KIT / "logo_trichy.png"
TAG = "#Trichy360"
PAGE_EN = "Trichy 360"      # post_to value in the Sheet
FOLLOW_LINE = "மேலும் செய்திகளுக்கு திருச்சி த்ரீ சிக்ஸ்டி பக்கத்தை பின்தொடருங்கள்."
SAVE_LINE = "திருச்சி செய்திகளைத் தவறவிடாமல் இருக்க Save செய்து Follow செய்யுங்கள் 📌"
DISTRICTS = ('trichy', 'tiruchirappalli', 'trichirappalli', 'tiruchi', 'tiruchy')      # allnews.url_district values that are our district
IMPORTANCE = {"High": 0, "Medium": 1, "Low": 2}
MAX_AGE_H = 48
AI_LINE = "📌 படங்கள் செய்தியை விளக்க AI மூலம் உருவாக்கப்பட்ட பிரதிநிதித்துவப் படங்கள்."

# news outlets must never appear on a post, a slide or in a reel
OUTLETS = ["தினமலர்", "தினத்தந்தி", "தினமணி", "மாலைமலர்", "தினகரன்", "இந்து தமிழ்", "தி இந்து", "புதிய தலைமுறை", "நியூஸ்18",
           "நியூஸ் 18", "பாலிமர்", "சன் நியூஸ்", "நியூஸ்7", "நியூஸ் 7", "கலைஞர் செய்திகள்", "விகடன்", "ஒன்இந்தியா", "வே2நியூஸ்",
           "டாப் தமிழ்", "தமிழ் மணி", "டைம்ஸ் ஆஃப் இந்தியா", "டி.டி. நெக்ஸ்ட்",
           "dinamalar", "dinamani", "dinathanthi", "daily thanthi", "maalaimalar", "dinakaran", "the hindu", "hindu tamil", "times of india",
           "toi", "dt next", "indian express", "news18", "polimer", "sun news", "news7", "vikatan", "oneindia", "way2news", "puthiya thalaimurai",
           "kalaignar", "toptamilnews", "tamil mani", "ஆதாரம்", "source:"]


def log(*a):
    print(datetime.now(IST).strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- bridge (Apps Script)
import guard      # owner 31 Dec: pages Instagram suspended are never tried; one account error stops every page (poster/guard.py)


def bridge_get(action, **params):
    if action == "token":      # every Instagram call starts with the page's token
        guard.check(params.get("page"))
    # 4 Nov: Apps Script sometimes answers after more than 120 s and the whole post job failed before posting.
    # A read is safe to repeat, so slow / failed answers are retried before giving up.
    for k in range(3):
        try:
            r = requests.get(BRIDGE_URL, params={"action": action, "key": BRIDGE_KEY, **params}, timeout=120 + 60 * k)      # owner 24 Nov: a busy sheet gets 2, 3, then 4 minutes (Erode crashed 3 times on 120 s)
            if r.status_code < 500:
                break
            err = f"HTTP {r.status_code}"
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            if k == 2:
                raise
            err = str(e)[:150]
        log(f"bridge get '{action}' failed (try {k + 1}):", err)
        time.sleep(20 * (k + 1))
    r.raise_for_status()
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"bridge {action}: {data.get('error')}")
    if action in ("queue", "recent"):
        apply_fixes(data.get("rows") or [])
    return data


FIXED_DIR = ROOT / "poster" / "fixed"
FIXED_FIELDS = ("headline_ta", "headline_en", "caption", "reel_script", "slides_spec", "location", "verification")


def apply_fixes(rows):
    """owner 24 Nov: a news the fact-check held is written again by research_free/autofix.py (its problems told to the writer, checked
    again); the corrected text in poster/fixed/<story>.json replaces the sheet's text here, so the news posts with it. Never raises."""
    try:
        if not FIXED_DIR.exists():
            return rows
        for r in rows:
            f = FIXED_DIR / f"{r.get('story_id')}.json"
            if not f.exists():
                continue
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("source") and d["source"] == r.get("source"):
                r.update({k: d[k] for k in FIXED_FIELDS if d.get(k)})
    except Exception as e:
        log("corrected texts not read:", str(e)[:120])
    return rows


def bridge_post(action, payload):
    if action == "posted":      # a published post that is not recorded would be posted again: retry
        for k in range(4):
            try:
                return _bridge_post(action, payload)
            except Exception as e:
                if EMAIL_QUOTA in str(e):      # 14 Nov: the sheet row is already saved - only the owner's email (the bridge's last step) hit Gmail's daily limit
                    log("bridge 'posted' saved; the owner email was skipped (Gmail daily email limit reached)")
                    return {"ok": True, "email_skipped": True}
                log(f"bridge 'posted' failed (try {k + 1}):", str(e)[:150])
                time.sleep(15 * (k + 1))
        return _bridge_post(action, payload)
    # owner 13 Dec: an Apps Script timeout / HTTP 500 is tried once more; a note that still fails (error / expire / setImages) is logged and
    # the run goes on - it never stops the posting run
    for k in range(2):
        try:
            return _bridge_post(action, payload)
        except Exception as e:
            soft = isinstance(e, (requests.exceptions.Timeout, requests.exceptions.ConnectionError)) or \
                (isinstance(e, requests.exceptions.HTTPError) and getattr(e.response, "status_code", 0) >= 500)
            if k == 0 and soft:
                log(f"bridge '{action}' failed (try 1, tried again):", str(e)[:150])
                time.sleep(20)
                continue
            log(f"bridge '{action}' failed - the run goes on:", str(e)[:200])
            return {"ok": False, "error": str(e)[:300]}


EMAIL_QUOTA = "Service invoked too many times for one day: email"


def bridge_must(action, payload):
    """owner 14 Dec: bridge_post for a caller that must know of a failure (the soft bridge_post returns {"ok": False} since 13 Dec
    instead of raising): raises RuntimeError with the bridge's error"""
    r = bridge_post(action, payload)
    if isinstance(r, dict) and r.get("ok") is False:
        raise RuntimeError(f"bridge {action}: {r.get('error') or 'failed'}")
    return r


def _bridge_post(action, payload):
    r = requests.post(BRIDGE_URL, params={"key": BRIDGE_KEY},
                      data=json.dumps({"action": action, **payload}, ensure_ascii=False).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, timeout=120)
    r.raise_for_status()
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"bridge {action}: {data.get('error')}")
    return data


# ---------------------------------------------------------------- selection
# ---- prime time (owner 27 Oct): non-urgent reels go out in the high-view hours; urgent news never waits; nothing is dropped
URGENT = re.compile(r"மின்\s*தடை|மின்தடை|power\s*(cut|shut)|விபத்து|மோதி|உயிரிழ|பலி|accident|died|கனமழை|மழை\s*எச்சரிக்கை|எச்சரிக்கை|"
                    r"alert|warning|flood|வெள்ள|ஆட்சியர்|கலெக்டர்|collector|அறிவிப்பு|announce|முகாம்|camp|வேலைவாய்ப்பு|ஆட்சேர்ப்பு|"
                    r"recruit|job|விண்ணப்ப|apply|கடைசி\s*நாள்|last\s*date|deadline|இன்று|நாளை|today|tomorrow|தேர்வு|exam|result|"
                    r"தீ\s*விபத்து|fire|காணவில்லை|missing|சாலை\s*மறியல்|traffic\s*diversion|போக்குவரத்து\s*மாற்றம்", re.I)


POWER_CUT = re.compile(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்தம்|power\s*(cut|shut)", re.I)


def prime_urgent(row):
    """time-sensitive news (power cut, accident, rain warning, Collector / Govt notice, jobs, exam, today / tomorrow) never waits"""
    return bool(URGENT.search(f"{row.get('headline_ta', '')} {row.get('headline_en', '')} {row.get('category', '')}"))


def in_prime_time(now=None):
    now = now or datetime.now(IST)
    hm = now.strftime("%H:%M")
    return any(a <= hm < b for a, b in (CONFIG.get("prime_time") or {}).get("windows", []))


def quiet_now(now=None):
    """owner 21 Nov: nothing is posted on Instagram from 00:00 to 05:00 IST (config prime_time.quiet_ist) - not even power cuts"""
    q = (CONFIG.get("prime_time") or {}).get("quiet_ist") or []
    if len(q) != 2:
        return ""
    hm = (now or datetime.now(IST)).strftime("%H:%M")
    return f"night: nothing is posted {q[0]}-{q[1]} IST (owner 21 Nov)" if q[0] <= hm < q[1] else ""


def prime_wait(row, now=None):
    """'' = post now. Otherwise why this reel waits. owner 13 Nov: news is collected every 4 hours; a story waits for the first posting
    START time (config prime_time.starts) after it was filed, then posts with all the other waiting news - there is NO end time and
    nothing is skipped. Only power cuts post at once; a story that has waited max_wait_hours goes out whatever the hour."""
    night = quiet_now(now)
    if night:      # owner 21 Nov: before every other rule
        return night
    pt = CONFIG.get("prime_time") or {}
    if not pt.get("enabled"):
        return ""
    if pt.get("immediate") == "priority":      # owner 27 Nov: 06:00-22:00 every reel posts as soon as it is ready; at night only urgent news
        if is_priority_news(row) or is_manual(row) or in_prime_time(now):      # owner 28 Nov: a news started by hand never waits
            return ""
        if pacing.between(now, pt.get("windows", [])) and (prime_urgent(row) or is_urgent(row)):
            return ""      # owner 28 Nov: in the daytime pause time-sensitive news (an accident, a rain warning, a notice, High) does not wait 3 hours
        return pacing.why_outside(now, pt.get("windows", []))      # owner 28 Nov: 'night', or 'pause' between the two posting windows
    if pt.get("immediate") == "power_cut":      # owner 13 Nov: ONLY power cuts post at once (found by category or headline)
        now_ok = is_shutdown(row) or bool(POWER_CUT.search(f"{row.get('headline_ta', '')} {row.get('headline_en', '')}"))
        hold = cut_night_hold(now or datetime.now(IST))
        if now_ok and hold and not is_manual(row):      # a power cut the owner started by hand still goes at once
            return hold
    else:
        now_ok = prime_urgent(row) or is_urgent(row)
    if now_ok:
        return ""
    now = now or datetime.now(IST)
    if not in_prime_time(now) and predawn_ok(row, now):      # owner 21 Dec: pre-dawn (04:30-05:45) is the best block - a fresh news of the evening before
        return ""
    waited = age_hours(row)
    if (waited is not None and waited >= float(pt.get("max_wait_hours", 12))
            and (pt.get("starts") or not pt.get("windows") or in_prime_time(now))):
        return ""      # owner 14 Dec: a long-waiting news skips only the posting-start wait, never the night window (news held all day posted at 00:05)
    if pt.get("starts"):
        start = posting_start(row, pt["starts"], float(pt.get("grace_min", 60)))
        return "" if start is None or now >= start else f"waits for posting start ({start:%H:%M} IST)"
    if in_prime_time(now):
        return ""
    nxt = next((a for a, b in sorted(pt.get("windows", [])) if a > now.strftime("%H:%M")), (pt.get("windows") or [["09:00"]])[0][0])
    return f"waits for prime time ({nxt} IST)"


def cut_night_hold(now):
    """owner 22 Dec (power-cut insights: 74 of 256 power cuts went out between 00:00 and 05:00, when the page's viewers sleep, and got
    the fewest views): a power cut found in config power_cut.night_hold (default 00:00-05:45 IST) waits for its end, then goes first.
    '' = post now; [] in the config = no hold (as before). Owner 22 Dec evening: OFF ([]) - the 7 pages' insights show power cuts posted
    00-05 IST get the MOST views (median 2,966 before 13 Dec, 2,351 after) and 06-09 the fewest (1,957 / 1,236)."""
    w = (CONFIG.get("power_cut") or {}).get("night_hold", ["00:00", "05:45"])
    try:
        if not w or len(w) != 2:
            return ""
        t = now.astimezone(IST).strftime("%H:%M")
        return f"power cut waits for {w[1]} IST (night)" if w[0] <= t < w[1] else ""
    except Exception:
        return ""


def posting_start(row, starts, grace_min=60):
    """the posting start time of a story: the first start (e.g. 08:00 / 12:00 / 18:00 IST) at or after it was filed minus grace_min
    (a batch whose writing runs past its start still belongs to that start). None = filed time unknown (posts at once)."""
    f = filed_at(row)
    if f is None:
        return None
    ref = f - timedelta(minutes=grace_min)
    for day in (0, 1):
        for st in sorted(starts):
            h, mi = (int(x) for x in st.split(":"))
            cand = datetime(ref.year, ref.month, ref.day, h, mi, tzinfo=ref.tzinfo) + timedelta(days=day)
            if cand >= ref:
                return cand
    return None


def age_hours(row):
    for key in ("researched", "published"):
        v = (row.get(key) or "").lstrip("'").replace(" IST", "").strip()
        for fmt in ("%d %b %Y, %H:%M", "%d %b %Y %H:%M", "%d %b %Y"):
            try:
                t = datetime.strptime(v, fmt).replace(tzinfo=IST)
                return (datetime.now(IST) - t).total_seconds() / 3600
            except ValueError:
                pass
    return 0.0


REEL_MAX_S = 46.0      # owner 22 Dec: every reel at most 45 s (the reel is made to 45 s; 1 s for the encoder's rounding)
LAST_REEL_META = {}


def views_test_on():
    """owner 26 Nov: poster/config.json "views_test" (Trichy) - short reels, two voices, Share line, variant kept with each post"""
    return bool((CONFIG.get("views_test") or {}).get("enabled"))


CUT_WORDS = re.compile(r"மின்\s?தடை|மின்\s?நிறுத்த|மின்\s?வெட்டு|மின்\s?விநியோகம்\s?(?:நிறுத்த|இருக்காது|தடை)|power\s?(?:cut|shut|outage)", re.I)      # owner 20 Dec: power-cut reels keep every area


def is_shutdown(row):
    import freshness      # owner 30 Oct: a power cut is found by its headline too, not only by the category the writer chose
    return ("மின் தடை" in (row.get("category") or "") or "shutdown" in (row.get("category") or "").lower()
            or freshness.is_power_cut(row.get("headline_ta"), row.get("headline_en")))


LABEL = {"trichy": "திருச்சி 360"}      # must match PAGE_LABEL in apps_script/Code.gs (reel_link lines are "<label>: <link>")


def pages_of(row):
    """the ONE page that posts this story: always Trichy 360 (post_to "Trichy 360"; there is no second page)"""
    return ["trichy"]


def collab_page(row, page):
    """no collaborator page for Trichy 360 (collab is always off)"""
    return ""


def backend_format(row):
    """owner 28 Nov: the format the owner chose for a news added in the News360 Backend - "post" (ONE poster: the cover slide) or
    "carousel" (2 or more slides in one post); '' = the normal reel. It is written in the row's notes.
    A picture post goes to Instagram and Facebook; it has no reel, so nothing goes to YouTube."""
    m = re.search(r"backend format (post|carousel)", str((row or {}).get("notes") or "").lower())
    return m.group(1) if m else ""


_POSTER = {}      # the page's learned cut score, read once per run


def poster_cut():
    """owner 28 Dec: (score of a headline, the score from which a news is a reel) from this page's own insights; (None, None) = not measured yet"""
    if "cut" not in _POSTER:
        try:
            import learned
            data = learned.load()
            score = lambda h: learned.news_score(h, data)[0]      # noqa: E731      # owner 29 Dec: learned from all 7 pages (sharedscore.py)
            hist = json.loads((ROOT / "poster" / "insights" / "history.json").read_text(encoding="utf-8"))
            mine = newsposter.pages(CONFIG)
            rows = [r for r in hist.values() if r.get("page") in mine]
            ready = score("மின்தடை") is not None
            _POSTER["cut"] = (score, newsposter.cut_score(rows, score, learned.topic, float(newsposter.settings(CONFIG).get("reel_share", .57)))) if ready else (None, None)
        except Exception as e:
            log("the page's learned score is not read (posters by topic):", str(e)[:120])
            _POSTER["cut"] = (None, None)
    return _POSTER["cut"]


def formats_today(page, now=None):
    """(reels, posters) of news posted on this page's Instagram today (IST), without the power cuts"""
    now = now or datetime.now(timezone.utc)
    start = now.astimezone(IST).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc).strftime("%Y%m%d-%H%M%S")
    reels = posters = 0
    for f in POSTED_DIR.glob(f"*-{page}-*.json") if POSTED_DIR.exists() else []:
        if f.name[:15] < start or re.search(r"rasipalan|gold|-CAR-", f.name, re.I):
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            d = {}
        if POWER_CUT.search(str(d.get("headline") or "")):      # a power cut is outside the day's count
            continue
        poster = d.get("kind") == "poster"
        posters, reels = posters + poster, reels + (not poster)
    return reels, posters


def poster_format(row):
    """owner 28 Dec (30 news a day: 15-20 reels, the rest posters): True when this news goes out as a 1-4 page poster instead of a reel - not a power
    cut / urgent / must-see news, not one the owner started or chose a format for, no death / arrest / accident; of the others the news this page's
    viewers are likely to watch stay reels (newsposter.decide). In the Sheet it is recorded like a reel, so nothing is ever posted twice."""
    _POSTER["why"] = ""      # owner 30 Dec: the reason of the choice stands in the log of every post
    if not newsposter.on(CONFIG) or MANUAL or any(p not in newsposter.pages(CONFIG) for p in pages_of(row)):
        return False
    try:
        blocked = bool(is_priority_news(row) or is_must_topic(row) or is_manual(row) or backend_format(row) or is_ready_reel(row)
                       or any(collab_page(row, p) for p in pages_of(row)))
        if str(ROOT / "research_free") not in sys.path:
            sys.path.insert(0, str(ROOT / "research_free"))
        import learned
        head = newsposter.no_drug_slogan(str(row.get("headline_ta") or ""))      # an awareness event is no drug crime (RN-727)
        always = blocked or newsposter.sensitive(head)
        score, cut = (None, None) if always else poster_cut()
        poster, _POSTER["why"] = newsposter.decide(head, learned.topic(head), CONFIG, blocked=always, score=score(head) if score else None, cut=cut,
                                                   today=(0, 0) if always else formats_today(pages_of(row)[0]))
        return poster
    except Exception as e:
        log("poster choice not made (a reel is made):", str(e)[:120])
        return False


def poster_picture(row, work):
    """the poster's news picture: the first picture of the row (library / free AI / the owner's), as a file; None = a picture of the topic, else a design without a photo"""
    try:
        if (json.loads(row.get("images") or "[]") or ["NOIMAGE"])[0] == "NOIMAGE":
            return None, False
        files = fetch_images(row, work)
        return (files[0], ai_pictures(row, files[:1])) if files else (None, False)
    except Exception as e:
        log("poster picture not read:", str(e)[:120])
        return None, False


def poster_paper(row):
    """'தினமலர்' of the row's source link, as on the reels ('' when the page shows no source on the video)"""
    try:
        if CONFIG.get("reel_source_label") is False or CONFIG.get("reel_source", True) is False:
            return ""
        if str(REEL) not in sys.path:
            sys.path.append(str(REEL))
        import source360
        return source360.name_for(row.get("source"))
    except Exception:
        return ""


LAST_DESIGN = {}      # the design of the poster this run made (record_posted keeps it with the post)


def recent_designs(keep=4):
    """owner 29 Dec ("not the same design for every news"): the designs of this page's last posters, the newest first"""
    out = []
    for f in sorted(POSTED_DIR.glob("*.json"), reverse=True)[:120]:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if r.get("design") and r.get("page") == PAGE:
            out.append(r["design"])
            if len(out) == keep:
                break
    return out


def make_poster(row, spec, caption, work):
    """the poster pictures of a news ([] = could not be made well: the usual reel is made). The text is the checked caption's own sentences,
    shortened by a FREE AI model only (never the paid one) and checked again (newsposter.checked)."""
    try:
        ask = None
        if not DRY:
            import llm
            ask = lambda s, u: llm.ask_json(s, u, light=True)      # noqa: E731
        import learned
        head = str(row.get("headline_ta") or "")
        c = newsposter.content(head, caption, str(spec.get("loc") or ""), newsposter.date_of(caption, str(spec.get("date") or "")) or chip_date(row),
                               str(row.get("story_id") or ""), str(spec.get("cat") or ""), learned.topic(head), ask, page=PAGE, paper=poster_paper(row))
        pic, ai = poster_picture(row, work)
        if pic and not DRY:      # owner 30 Dec: also a picture made when the news was collected must show this news; a wrong one is worse than none
            import imagegen
            if not imagegen.matches(Path(pic).read_bytes(), str(row.get("headline_en") or ""), poster=True):
                log("poster: the picture does not show this news - not used")
                pic = None
        if not pic:      # owner 29 Dec: his own topic pictures when the news has none
            pic, ai = newsposter.topic_picture(head, row.get("story_id"), work), True
        if pic:
            c["pic"], c["oy"] = newsposter.photo(pic)
            c["ai"] = bool(ai and CONFIG.get("reel_ai_tag"))
        c["recent"] = recent_designs()
        jpgs = newsposter.render(c, work / "poster")
        LAST_DESIGN.update(story=str(row.get("story_id") or ""), design=c.get("design") or "")
        log(f"poster made: {len(jpgs)} page(s), {len(c['points'])} key points, text from {c['how']}, look {c['layout']} ({c.get('design') or '-'}), {'with a picture' if pic else 'no photo'}")
        return jpgs
    except Exception as e:
        log("poster not made - the usual reel is made:", str(e)[:250])
        return []


def page_done(row, page):
    car_ok = bool(row.get(page + "_link")) or not spec_has_carousel(row)
    reel_ok = LABEL[page] in (row.get("reel_link") or "") or bool(backend_format(row))      # owner 28 Nov: a picture post of the backend has no reel
    return car_ok and reel_ok


def spec_has_carousel(row):
    """stories written in the reel-first plan carry "carousel": false in slides_spec when only a reel is wanted (older stories: both)"""
    if backend_format(row):      # owner 28 Nov: the owner chose a poster / carousel for this news in the backend
        return True
    return False      # Trichy 360: reels only, never a carousel (config.json "carousel": false)


_SKIPPED = set()
_EXPIRE_OFF = []      # owner 9 Dec: the bridge does not know 'expire' yet - not asked again in this run


_EVENT_DF = None
_SCRIPTS = None


def script_of(o):
    """the reel script of an earlier story: from the row, else from its saved prebuilt file (the bridge's 'recent' rows carry
    no script)"""
    global _SCRIPTS
    if o.get("reel_script"):
        return o["reel_script"]
    if _SCRIPTS is None:
        _SCRIPTS = {}
        for f in CACHE.glob("RN-*.json"):
            try:
                sid = f.stem.split("_")[0]
                s = json.loads(f.read_text(encoding="utf-8")).get("reel_script") or ""
                if s:      # 30 Oct: RN-x.json has no script - it must not hide the one in RN-x_trichy_text.json (21 of 46 stories were missed)
                    _SCRIPTS.setdefault(sid, s)
            except Exception:
                pass
    return _SCRIPTS.get(o.get("story_id") or "", "")


_PICKED = None


def owner_picked(row):
    """owner 1 Nov (Trichy pick flow): a news the owner ticked (or the automatic top 12) is posted - no freshness / duplicate /
    place check may hold it back (31 Oct articles picked at 9 AM on 1 Nov were held as 'stale: not today')"""
    global _PICKED
    if _PICKED is None:
        _PICKED = set()
        try:
            st = json.loads((ROOT / "research_free" / "archive" / "pick_state.json").read_text(encoding="utf-8"))
            for r in (st.get("rounds") or {}).values():
                _PICKED |= set(r.get("written") or []) | set((r.get("decided") or {}).get("ids") or [])
        except Exception:
            pass
        try:      # owner 1 Nov: power-shutdown notices are posted at once, without a tick (research_free/powercut.py)
            _PICKED |= set(json.loads((ROOT / "research_free" / "archive" / "powercut_state.json").read_text(encoding="utf-8")).get("done", {}))
        except Exception:
            pass
    u = str(row.get("source") or "").strip()
    if not u or not _PICKED:
        return False
    import hashlib
    forms = {u, u.replace("://www.dinamalar", "://l-www.dinamalar"), u.replace("://l-www.dinamalar", "://www.dinamalar"),
             u.replace("/amp/story/", "/"), u.rstrip("/")}
    return any("C" + hashlib.sha1(x.encode()).hexdigest()[:7] in _PICKED for x in forms)


_TICKED = None


def owner_ticked(row):
    """owner 10 Dec: a news the OWNER ticked by hand (a round decided "owner ticked ..", or a tick after the automatic pick - written
    but not in the round's decision). The automatic top-N of a pick round is not a tick: owner_picked() counts those too."""
    global _TICKED
    if _TICKED is None:
        _TICKED = set()
        try:
            st = json.loads((ROOT / "research_free" / "archive" / "pick_state.json").read_text(encoding="utf-8"))
            for r in (st.get("rounds") or {}).values():
                d = r.get("decided") or {}
                ids = set(d.get("ids") or [])
                if str(d.get("how") or "").startswith("owner ticked"):
                    _TICKED |= ids
                _TICKED |= set(r.get("written") or []) - ids
        except Exception:
            pass
    u = str(row.get("source") or "").strip()
    if not u or not _TICKED:
        return False
    import hashlib
    forms = {u, u.replace("://www.dinamalar", "://l-www.dinamalar"), u.replace("://l-www.dinamalar", "://www.dinamalar"),
             u.replace("/amp/story/", "/"), u.rstrip("/")}
    return any("C" + hashlib.sha1(x.encode()).hexdigest()[:7] in _TICKED for x in forms)


def picked_wrong_district(row):
    """owner 23 Nov: a picked news (the automatic round pick or the owner's tick) skips the freshness / duplicate checks, but NEVER the
    district check - news of another district picked before a filter fix went out (Rasipuram and Kallakurichi news on Salem 360)"""
    head = row.get("headline_ta") or ""
    if not head:
        return ""
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import allnews
        import districtguard
        if allnews.other_district(districtguard.no_leaders(districtguard.event_head(head, row.get("source"), DISTRICTS))):
            return "not this district's news (the headline names another district / town)"
        # owner 11 Dec: a picked / manual-link news is checked by its link and its place too
        return districtguard.wrong_district(row, DISTRICTS)
    except Exception as e:
        # Picked / manual-link stories bypass some normal queue checks; a failed
        # district check must therefore hold them, not silently let them through.
        return f"held: district validation could not complete ({type(e).__name__})"


def power_cut_day_passed(row, nd=None):
    """owner 27 Nov (Tirupur RN-259, a 25 Nov cut posted on 27 Nov): a power cut is judged by its CUT day on every path - also a
    'manual' link (the power-cut job files its notices as manual links, and a manual link skipped the age check). '' = not over."""
    import freshness
    head = f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}"
    if not re.search(r"மின்\s*தடை|மின்தடை|மின்\s*நிறுத்த|மின்\s*வெட்டு|power\s*(cut|shut)", head, re.I):
        return ""
    pub = row.get("published") or (nd.isoformat() if nd else "")
    if hasattr(freshness, "cut_day"):
        day, _ = freshness.cut_day(head, pub)
    else:      # Namakkal's freshness.py: the date in the headline, else the day after publishing for 'நாளை', else the publish day
        p_ = freshness.pub_date(pub)
        ds = list(freshness.dates_in(head, p_ or datetime.now(IST).date()))
        for d_, m_, y_ in re.findall(r"(?<![\d.])(\d{1,2})[./-](\d{1,2})[./-](20\d\d|\d\d)(?![\d.])", head):
            try:
                ds.append(datetime(int(y_) + (2000 if len(y_) == 2 else 0), int(m_), int(d_)).date())
            except ValueError:
                pass
        ds = [d for d in ds if not p_ or abs((d - p_).days) < 300]
        ds = ds or freshness._cutdate().day_only_dates(head, p_ or datetime.now(IST).date())      # owner 11 Dec: '11ம் தேதி'
        day = max(ds) if ds else (p_ + timedelta(days=1) if p_ and re.search(r"நாளை|tomorrow", head, re.I) else p_)
    if day and day < datetime.now(IST).date():
        return f"stale: the power cut was on {day:%d %b} - over"
    return ""


def picked_copy(row):
    """owner 30 Dec (Tirupur: the Avinashi bus news twice in 3 hours): every pick round is automatic, so owner_picked() is true for every news and
    the duplicate checks below never ran. An automatically picked news that is another paper's copy of a news already on this page is a duplicate
    (freshness.same_copy). A news the owner ticked by hand, an owner reel and a power cut (own rules) are never stopped here."""
    try:
        if owner_ticked(row) or is_ready_reel(row) or is_power_cut(row):
            return ""
        import freshness
        global _EVENT_DF
        mine, script = filed_at(row), script_of(row)
        if not script:
            return ""
        out = set()
        for f in POSTED_DIR.glob("*.json"):
            m = re.search(r"-([a-z]+)-(RN-\d+)\.json$", f.name)
            if m:
                out.add((m.group(1), m.group(2)))
        for o in ALL_ROWS:
            sid = o.get("story_id")
            same_pages = set(pages_of(o)) & set(pages_of(row))
            if not sid or sid == row.get("story_id") or not same_pages:
                continue
            if not (str(o.get("post_status") or "").lower().startswith(("posted", "partly")) or any((p, sid) in out or o.get(p + "_link") for p in same_pages)):
                continue
            theirs = filed_at(o)
            hours = (mine - theirs).total_seconds() / 3600 if mine and theirs else None
            if hours is None or abs(hours) > freshness.COPY_HOURS:
                continue
            if _EVENT_DF is None:
                _EVENT_DF = freshness.event_df([script_of(x) for x in ALL_ROWS])
            if freshness.same_copy(dict(o, reel_script=script_of(o)), dict(row, reel_script=script), _EVENT_DF, hours):
                return f"duplicate of {sid} (same news, other paper)"
    except Exception as e:
        log("copy check of a picked news skipped:", str(e)[:120])
    return ""


def _skip_reason_base(row):
    """'' = fine to post. Otherwise why this story must not go out: its announced date has passed (power cut, job fair, 'today' news ...),
    or the same news was already posted under another story id."""
    import freshness
    if not is_ready_reel(row):      # owner 29 Oct: an issue found once never goes out again (research_free/known_issues.py)
        sys.path.insert(0, str(ROOT / "research_free"))
        import known_issues, verify
        fixed = known_issues.repair(dict(row, **{k: verify.clean_text(row.get(k) or "") for k in ("headline_ta", "reel_script", "caption")}))      # what the post will really say (repairable issues fixed)
        ki = known_issues.problems(fixed)
        if ki:
            return f"known issue {ki[0][0]}: {ki[0][1]}"
    pol = politics_hold(row)
    if pol:      # owner 21 Dec: political news is not posted
        return pol
    if link_hold(row):      # owner 21 Nov: every news only with its source link (an owner pick too - add the link to post it)
        return link_hold(row)
    if owner_picked(row):      # owner 17 Dec (Namakkal RN-1268: a 16 Dec cut posted on 17 Dec): a fast-lane power cut whose day is over is never posted
        return power_cut_day_passed(row) or picked_wrong_district(row) or picked_copy(row)      # owner 23 Nov: the district check is never skipped; 30 Dec: nor the copy check
    f = filed_at(row)
    same_day = bool(f and f.date() == datetime.now(IST).date())      # filed today: it goes out today, whatever the clock says
    nd = freshness.news_date(row.get("published"), row.get("source"), f)
    manual = "manual" in " ".join(str(row.get(k) or "") for k in ("notes", "batch", "review", "source")).lower()
    max_age = int(os.environ.get("POST_MAX_AGE_DAYS", "1") or 1)
    over = power_cut_day_passed(row, nd)
    if over:
        return over      # owner 29 Oct 18:29: Trichy 0 = only news published TODAY
    if not manual and max_age == 0 and not nd:
        return "stale: no publish date known - today's news only"
    if (nd and not manual and (datetime.now(IST).date() - nd).days > max_age      # owner: only today's (or yesterday's) news is posted
            and not freshness.power_cut_ahead(f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}", nd.isoformat())):      # owner 30 Oct: a power cut by its CUT day
        return f"stale: published {nd:%d %b}, " + ("not today" if max_age == 0 else "older than yesterday")      # (27 Oct: a 25 Oct story went out two days late)
    why = freshness.power_cut_over(row.get("headline_ta") or "", row.get("headline_en") or "", row.get("published") or (nd.isoformat() if nd else ""),
                                     extra=row.get("caption") or "")      # owner 14 Dec: the cut time is in the caption since the headline has none
    if why:
        return "stale: " + why
    if not is_ready_reel(row):      # owner 29 Oct (RN-189): never post a story that only says the article has no details
        try:
            spec_ = json.loads(row.get("slides_spec") or "{}")
        except Exception:
            spec_ = {}
        why = freshness.no_news(" ".join([row.get("headline_ta") or "", str(spec_.get("hl1", "")), str(spec_.get("hl2", ""))]),
                                row.get("reel_script") or "", row.get("caption") or "")
        if why:
            return why
        why = freshness.old_event((row.get("headline_ta") or "") + " " + (row.get("reel_script") or ""))
        if why:      # owner 29 Oct (RN-29): an old event re-told in a new article
            return why
        if row.get("reel_script"):      # owner 29 Oct (RN-13/RN-24): the same event from another outlet, in other words
            global _EVENT_DF
            if _EVENT_DF is None:
                _EVENT_DF = freshness.event_df([script_of(o) for o in ALL_ROWS])
            mine = freshness.pub_date(row.get("researched"))
            for o in ALL_ROWS:
                went = o.get("rasipuram_link") or o.get("namakkal_link") or o.get("reel_link") or str(o.get("post_status") or "").lower().startswith(("posted", "partly"))
                if o.get("story_id") == row.get("story_id") or not went or not script_of(o):
                    continue
                od = freshness.pub_date(o.get("researched"))
                if mine and od and abs((mine - od).days) > 1:
                    continue
                if freshness.same_event(script_of(o), row["reel_script"], _EVENT_DF) and not freshness.follow_up(o, row):
                    return f"duplicate of {o.get('story_id')} (same event, other outlet)"
    why = "" if is_manual(row) or is_power_cut(row) else told_before(row)      # owner 2 Jan 2027: one event is posted once, also when another paper tells it in other words
    if why:
        return "duplicate: " + why
    why = "" if same_day else freshness.stale_reason(row.get("headline_ta") or "", row.get("headline_en") or "", row.get("category") or "", row.get("published") or "")
    if why:
        return "stale: " + why
    why = not_trichy(row)
    if why:
        return why
    for o in ALL_ROWS:
        went_out = o.get("trichy_link") or o.get("reel_link") or str(o.get("post_status") or "").lower().startswith(("posted", "partly"))
        if o.get("story_id") == row.get("story_id") or not went_out:
            continue
        if (freshness.similar(o.get("headline_ta") or "", row.get("headline_ta") or "", 0.62, o.get("researched"))
                or freshness.similar((o.get("headline_en") or "").lower(), (row.get("headline_en") or "").lower(), 0.65, o.get("researched"))
                or freshness.same_power_cut(o.get("headline_ta"), o.get("published") or o.get("researched"),      # owner 30 Oct: same cut day + same place
                                            row.get("headline_ta"), row.get("published") or row.get("researched"))
                or freshness.same_cut_areas(o.get("headline_ta") or "", script_of(o) or "", o.get("published") or o.get("researched"),      # owner 11 Dec:
                                            row.get("headline_ta") or "", row.get("reel_script") or "", row.get("published") or row.get("researched"))):      # same areas
            if freshness.follow_up(o, row):
                continue
            return f"duplicate of {o.get('story_id')}"
    return ""


def not_trichy(row):
    """last gate (ONLY Trichy-district news): a story whose source link is filed under another district, or whose headline
    and caption name no Trichy-district place, is not posted. Stories e-mailed by the owner are not checked."""
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import allnews
    except Exception:
        return ""
    src, head = (row.get("source") or "").strip(), row.get("headline_ta") or ""
    if not src.startswith("http"):
        return ""
    if getattr(allnews, "is_listing", lambda u: False)(src):      # 29 Oct RN-194: a topic page, not one article
        return "not one news article (the source is a topic / listing page)"
    import districtguard      # owner 11 Dec: filed under another district / the story's place is elsewhere (Tirupur RN-609, Erode RN-640)
    why = districtguard.wrong_district(row, DISTRICTS)
    if why:
        return why
    cap = (row.get("caption") or "")[:600]
    if allnews.other_district(head):
        return "not Trichy district news (the headline names another district)"
    loc = row.get("location") or ""
    paper_page = (allnews.url_district(src) or "").lower() in DISTRICTS
    if loc and not allnews.has_place(loc) and re.search(r"தமிழ்நாடு|தமிழகம்|மாநில|Tamil Nadu", loc) and (not paper_page or "உள்ளிட்ட" in head):
        return f"not Trichy city news (state-wide: {loc[:40]})"      # 29 Oct RN-8 TNEB promotions, RN-20 prison staffing
    town = allnews.outside_city(head, loc)
    if town:      # owner 29 Oct: Trichy city only for now (CITY_ONLY=0 for the whole district)
        return f"not Trichy city news ({town})"
    if allnews.has_place(head):
        return ""
    d = (allnews.url_district(src) or "").lower()
    if d in DISTRICTS:      # the paper's own Trichy page (same rule as the collector)
        return ""
    if d:
        return f"not Trichy district news (source filed under {d})"
    if not allnews.has_place(cap) and not allnews.has_place(row.get("location") or ""):
        return "not Trichy district news (no Trichy-district place in the headline or caption)"
    return ""


not_namakkal = not_trichy      # old name (same call site as the Namakkal project)


def is_ready_reel(row):
    try:
        return bool(json.loads(row.get("slides_spec") or "{}").get("ready_reel"))
    except Exception:
        return False


def published_before_today(row, now=None):
    """owner 22 Nov: True when the news' own published date (IST) is before YESTERDAY - today's news and yesterday's pending news are
    posted (yesterday's outside the day's 30); older news never. No / unreadable date: False (posted as before)."""
    if re.search(r"மின்\s*தடை|power", str(row.get("category") or ""), re.I):
        return False      # a power-cut notice from yesterday is about today's cut: still posted
    p = str(row.get("published") or "").strip()
    if not re.match(r"\d{4}-\d{2}-\d{2}", p):
        return False
    try:
        t = datetime.fromisoformat(p.replace("Z", "+00:00"))
        d = (t.astimezone(IST) if t.tzinfo else t).date()
    except Exception:
        try:
            d = datetime.strptime(p[:10], "%Y-%m-%d").date()
        except Exception:
            return False
    return d < (now or datetime.now(IST)).astimezone(IST).date() - timedelta(days=1)


def stale_24h(row):
    """owner 5 Dec: a news filed more than 24 hours ago is never posted - on any page, to Instagram or Facebook.
    An upcoming power cut (its cut day is still ahead) is not old news. Unknown filing time: not old."""
    f = filed_at(row)
    if not f or (datetime.now(IST) - f).total_seconds() <= 24 * 3600:
        return False
    import expired      # owner 5 Dec: power cut / cancellation / postponement news is never dropped for age
    if expired.power_cut(f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}") or is_power_cut(row):
        return False
    try:
        import freshness
        nd = freshness.news_date(row.get("published"), row.get("source"), f)
        if nd and freshness.power_cut_ahead(f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}", nd.isoformat()):
            return False
    except Exception:
        pass
    return True


def expire_stuck(rows):
    """owner 11 Dec (Erode RN-668, Tirupur RN-707 stayed 'Awaiting images' all day): a news still waiting for pictures 24 h after
    filing is never posted - its Sheet row is set to Expired ONCE (the marker is saved between runs), so it stops showing as waiting.
    Needs the row number in the bridge's 'recent' list (apps_script/Code.gs recent_ - after the owner redeploys)."""
    n = 0
    for r in rows or []:
        if str(r.get("post_status") or "").strip() != "Awaiting images" or not str(r.get("row") or "").strip() or not stale_24h(r):
            continue
        try:
            import expired
            if not expired.mark("instagram", "+".join(pages_of(r)), r.get("story_id"), "still waiting for pictures 24 h after filing"):
                continue
        except Exception:
            continue
        log("EXPIRE", r.get("story_id"), "still 'Awaiting images' 24 h after filing - the Sheet row is set to Expired")
        if _EXPIRE_OFF:
            continue
        try:
            bridge_must("expire", {"row": r["row"], "story_id": r.get("story_id")})
            n += 1
        except Exception as e:
            log("Sheet status not set to Expired:", str(e)[:120])
            if "unknown action" in str(e):
                _EXPIRE_OFF.append(1)
    return n


def expired_before(row):
    """owner 14 Dec: a news marked expired before (poster/expired, saved by the check job) and filed more than 24 h ago is passed by
    without a word - it was logged 'SKIP ... stale' every 5 minutes for weeks"""
    try:
        import expired
        return age_hours(row) > 24 and (expired.DIR / f"instagram-{'+'.join(pages_of(row))}-{row.get('story_id')}.json").exists()
    except Exception:
        return False


def expire_stale(row, why):
    """owner 14 Dec (Trichy RN-45 / RN-109, Coimbatore RN-46 / RN-483 of 17 Nov - 7 Dec were logged 'SKIP ... stale' every 5 minutes):
    a stale news filed more than 24 h ago is marked expired ONCE (the existing expiry marker) and the check job sets its Sheet row to
    Expired, so the queue stops listing it. True when it is expired (now or before); False = a fresh news, judged as before."""
    if age_hours(row) <= 24:
        return False
    try:
        import expired
        if not expired.mark("instagram", "+".join(pages_of(row)), row.get("story_id"), why[:200]):
            return True
    except Exception:
        return False
    log("EXPIRE", row.get("story_id"), why[:120], "- filed more than 24 h ago: marked expired, not checked again")
    if sys.argv[1:2] == ["check"] and not DRY and not _EXPIRE_OFF and str(row.get("row") or "").strip():
        try:
            bridge_must("expire", {"row": row["row"], "story_id": row.get("story_id")})
        except Exception as e:
            log("Sheet status not set to Expired:", str(e)[:120])
            if "unknown action" in str(e):
                _EXPIRE_OFF.append(1)
    return True


def ready(row):
    if (row.get("review") or "").strip().lower() == "hold":
        return False
    if expired_before(row):      # owner 14 Dec: expired once = never checked (or logged) again
        return False
    if stale_24h(row):      # owner 5 Dec: old news is never posted (any page, Instagram or Facebook) - it is marked skipped
        if row.get("story_id") not in _SKIPPED:
            _SKIPPED.add(row.get("story_id"))
            import expired
            # owner 9 Dec: the marker is saved between runs, so each old story is logged and sent to the Sheet ONCE (it was every run,
            # every 4 minutes); after the bridge refuses 'expire' (Apps Script not redeployed yet) it is not asked again in this run
            if expired.mark("instagram", "+".join(pages_of(row)), row.get("story_id"), "filed more than 24 h ago - not posted"):
                log("SKIP", row.get("story_id"), "filed more than 24 h ago - not posted to any page or platform")
                if not _EXPIRE_OFF:
                    try:      # owner 5 Dec: the Sheet row shows 'Expired' (queue_ no longer lists it, so this is sent once per story)
                        bridge_must("expire", {"row": row["row"], "story_id": row.get("story_id")})
                    except Exception as e:
                        log("Sheet status not set to Expired:", str(e)[:120])
                        if "unknown action" in str(e):
                            _EXPIRE_OFF.append(1)
        return False
    if not row.get("images") or not row.get("slides_spec"):
        return False
    pg = pages_of(row)
    if all(page_done(row, p) for p in pg):
        return False
    if retry_waits(row.get("story_id")):      # owner 27 Nov: its 1-hour wait after 5 failed tries is not over
        return False
    why = news_hold(row) if is_ready_reel(row) else skip_reason(row)    # owner reels: no news checks, but the fact-check / location hold always applies
    if why:
        if row.get("story_id") not in _SKIPPED:
            _SKIPPED.add(row.get("story_id"))
            if why.startswith("stale") and expire_stale(row, why):      # owner 14 Dec: old stale news is expired once, then quiet
                return False
            log("SKIP", row.get("story_id"), why)
            rule_note(row, why)
            if why.startswith("held") and age_hours(row) <= 24:      # owner 2 Nov: a run that posts nothing must not look like a plain success
                print(f"::warning title=Held from posting {row.get('story_id')}::{why[:300]}", flush=True)
        return False
    # a story that already went out on one page is only carried over to its other page while it is still fresh (same day);
    # an older one is never posted again later (stale news, e.g. yesterday's power cut)
    if any(page_done(row, p) or row.get(p + "_link") for p in pg) and age_hours(row) > 20:
        return False
    if not is_ready_reel(row) and published_before_today(row):      # owner 22 Nov: news older than yesterday is never posted
        if row.get("story_id") not in _SKIPPED:
            _SKIPPED.add(row.get("story_id"))
            if not expire_stale(row, "stale: published before yesterday"):      # owner 14 Dec: expired once, then quiet
                log("SKIP", row.get("story_id"), "published before yesterday - only today's and yesterday's pending news is posted")
        return False
    return True      # a story with its images is never dropped for age or time of day: it posts as soon as its set has started


def _starts():
    """the three daily posting start times (IST minutes after midnight) from config.json post_windows_ist ("06:30-09:30" -> 06:30)"""
    try:
        cfg = json.loads((Path(__file__).parent / "config.json").read_text())
    except Exception:
        cfg = {}
    out = []
    for w in cfg.get("post_windows_ist") or []:
        a = w.split("-")[0]
        out.append(int(a[:2]) * 60 + int(a[3:5]))
    return sorted(out)


def filed_at(row):
    """IST datetime the story was filed ('22 Oct 2026, 10:26' in the researched column), or None"""
    import re as _re
    from datetime import datetime, timedelta, timezone
    m = _re.search(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4}),?\s+(\d{1,2}):(\d{2})", str(row.get("researched") or ""))
    if not m:
        return None
    mon = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"].index(m.group(2).lower()) + 1
    return datetime(int(m.group(3)), mon, int(m.group(1)), int(m.group(4)), int(m.group(5)), tzinfo=timezone(timedelta(hours=5, minutes=30)))


def set_started(row, now=None):
    """Every story belongs to the posting set (morning / afternoon / evening) it was written for: the first start time that is not
    earlier than 90 min before it was filed. From that start time on it posts as soon as it is ready - a late image reply is posted at
    once, it never waits for (or is pushed into) the next set. Manual runs ignore this."""
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" or True:     # owner (23 Oct): no fixed posting times - a story posts the moment its images are in
        return True
    from datetime import datetime, timedelta, timezone
    starts = _starts()
    f = filed_at(row)
    if not starts or f is None:
        return True
    now = now or datetime.now(timezone(timedelta(hours=5, minutes=30)))
    # the set of a story = the latest start time that is not later than 2 h after it was filed (a round that runs late still belongs to the set
    # whose start has already passed, so its stories post as soon as their images are in; a round before a start waits for that start)
    hi = f + timedelta(minutes=120)
    best = None
    for day in (-1, 0):
        for st in starts:
            cand = datetime(hi.year, hi.month, hi.day, st // 60, st % 60, tzinfo=hi.tzinfo) + timedelta(days=day)
            if cand <= hi and (best is None or cand > best):
                best = cand
    return True if best is None else now >= best


def is_urgent(row):
    return is_shutdown(row) or (row.get("importance") or "").strip() == "High"


def insight_weight(row, _w={}):
    """owner 25 Nov ("priority based on insights"): how well this news's topic does on THIS page (research_free/learned.json,
    written by poster/insights.py from the page's own Instagram views). Higher = posted earlier. 0 when unknown."""
    try:
        if "learned" not in _w:
            sys.path.insert(0, str(ROOT / "research_free"))
            import learned
            _w["learned"] = learned
            _w["weights"] = learned.load().get("topic_weight") or {}
        t = _w["learned"].topic(str(row.get("headline_ta") or ""))
        w = _w["weights"].get(t)
        return float(w) if w is not None else float(_w["learned"].PRIOR.get(t, 0.0))
    except Exception:
        return 0.0


def is_power_cut(row):
    return is_shutdown(row) or bool(POWER_CUT.search(f"{row.get('headline_ta', '')} {row.get('headline_en', '')}"))


def is_manual(row):
    """owner 28 Nov ("manually trigger news only immediate create and post it"): a news the owner started by hand - the
    research_free.yml run with one article link; research_free/collect.py writes "manual link" into its note - is made and
    posted at once: no pause in the weak hours, no gap, at any hour. The automatic rounds are never marked."""
    t = " ".join(str(row.get(k) or "") for k in ("notes", "batch", "review")).lower()
    return "manual link" in t or "manual backend news" in t      # owner 29 Nov: a news added in the News360 Backend is started by hand too (Coimbatore RN-806 waited in line)


def is_priority_news(row):
    """owner 27 Nov: urgent news - posts at any hour (also 22:00-06:00) and after the day's 30 news. It is an upcoming power cut
    (planned / monthly shutdown / maintenance; a cut that is over is stopped before this by freshness.py) or news of a topic whose
    reels on this page often pass 10,000 views (research_free/learned.json urgent_topics, written by poster/insights.py)"""
    if is_power_cut(row):
        return True
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import learned
        return learned.urgent_topic(str(row.get("headline_ta") or ""))
    except Exception:
        return False


def news_today(page, now=None):
    """owner 27 Nov: news posted on this page's Instagram TODAY (IST calendar day) - the daily rasipalan / gold rate do not count"""
    now = now or datetime.now(timezone.utc)
    start = now.astimezone(IST).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc).strftime("%Y%m%d-%H%M%S")
    if not POSTED_DIR.exists():
        return 0
    other = r"rasipalan|gold" if (CONFIG.get("posting") or {}).get("gap_for_all") else r"rasipalan|gold|-CAR-"      # owner 31 Dec: at most 15 POSTS a day - a carousel is one of them
    return sum(1 for f in POSTED_DIR.glob(f"*-{page}-*.json") if f.name[:15] >= start and not re.search(other, f.name, re.I))      # owner 13 Dec: a news carousel is not a reel (the cap counts reels)


DAY_MAX = int(os.environ.get("DAILY_MAX", "25") or 25)      # owner 12 Dec: nothing after 25 news a day (only a power cut)
if newsposter.on(CONFIG):      # owner 28 Dec: the poster day (30 news, a few more only with must-go news)
    DAY_MAX = int(newsposter.settings(CONFIG).get("hard_max", 33))


def high_signal(row, pt=None):
    """owner 12 Dec (from Kovai Minnal, owner 25 Nov there): (score, why) when this page's learned engine (research_free/learned.engine_score,
    from the page's own Instagram insights) rates the news at least config prime_time.high_signal_min (0.3); None otherwise (also when
    the engine is not ready or fails). Kovai 22-25 Nov: 9 of 19 news at >= 0.3 reached 2,000 views."""
    pt = (CONFIG.get("prime_time") or {}) if pt is None else pt
    try:
        th = float(pt.get("high_signal_min"))
    except (TypeError, ValueError):
        return None
    head = str(row.get("caption") or "").split("\n")[0].strip() or str(row.get("headline_ta") or "")
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import learned
        s, why = learned.engine_score(head)
    except Exception:
        return None
    return (s, why) if isinstance(s, (int, float)) and s >= th else None


def is_must_topic(row):
    """owner 13 Dec: a news of a topic this page's insights show gets the most views (research_free/learned.py must_topics) - never missed"""
    try:
        if str(ROOT / "research_free") not in sys.path:
            sys.path.insert(0, str(ROOT / "research_free"))
        import learned
        return learned.is_must(str(row.get("headline_ta") or "") + " " + str(row.get("category") or ""))
    except Exception:
        return False


def is_boost_topic(row):
    """owner 21 Dec: a crime / accident / civic / weather news is a reel of its own, never an item of the low-interest carousel
    (research_free/topicmix.py boost topics)"""
    try:
        if str(ROOT / "research_free") not in sys.path:
            sys.path.insert(0, str(ROOT / "research_free"))
        import learned, topicmix
        return bool(topicmix.on() and learned.topic(str(row.get("headline_ta") or "")) in (topicmix.cfg().get("boost") or {}))
    except Exception:
        return False


def politics_hold(row):
    """owner 21 Dec: political news is dropped (research_free/topicmix.py) - '' = fine, else why it is not posted. owner 2 Jan 2027 (Instagram blocked six such posts
    in India): a news started or ticked by hand too, and no party's or leader's name in any headline"""
    try:
        if str(ROOT / "research_free") not in sys.path:
            sys.path.insert(0, str(ROOT / "research_free"))
        import topicmix
        head = topicmix.no_party({"headline_ta": str(row.get("headline_ta") or "")})["headline_ta"]      # as it will be posted (known_issues.repair)
        if topicmix.dropped(head):
            return f"skipped: political news is dropped (topic_mix{': ' + topicmix.barred(head) if topicmix.barred(head) else ''})"
        why = topicmix.barred(head, ours=True) if topicmix.on() and "politics" in topicmix.cfg()["drop"] else ""
        return f"skipped: the headline has {why} (topic_mix)" if why else ""
    except Exception:
        return ""


def must_go(row):
    """owner 12 Dec: news 21-25 of the day only when it must go and will be viral - a power cut, or a news this page's insights engine rates
    high (high_signal). The writer's own 'High' label alone is not enough. owner 13 Dec: also a news of a MUST topic (is_must_topic)."""
    return bool(is_power_cut(row) or high_signal(row) or is_must_topic(row))


def evening_cfg():
    """owner 13 Dec (deep analysis: 21:00-23:00 news gets the most views; Coimbatore used its 20 normal reels by 16:52): config.json
    "evening_reserve" {"on", "until" (IST, default 17:00), "reserve" (normal reels kept for the evening, default 6)}; None = off.
    EVENING_RESERVE_OFF=1 switches it off (the older cap tests)."""
    cfg = CONFIG.get("evening_reserve") or {}
    if not cfg.get("on") or os.environ.get("EVENING_RESERVE_OFF") == "1":
        return None
    return cfg


def evening_hold(row, page, n=None, now=None):
    """owner 13 Dec: '' = may post; else why a NORMAL news waits for the evening. Before config evening_reserve.until (17:00 IST) at most
    DAILY_CAP - reserve (20 - 6 = 14) news post; the rest of the normal news stays queued and the best of it (pick order: insights rank)
    posts after 17:00. Never held: a power cut, a must-go / must-topic / insights-viral news, a priority (urgent topic) news, a news
    started by hand / in the backend / ticked by the owner, and a news about TODAY ("இன்று" in the headline - it would be stale by evening)."""
    cfg = evening_cfg()
    if not cfg:
        return ""
    now = (now or datetime.now(timezone.utc)).astimezone(IST)
    try:
        hh, mm = (int(x) for x in str(cfg.get("until") or "17:00").split(":"))
        reserve = int(cfg.get("reserve", 6))
    except (TypeError, ValueError):
        return ""
    if now.hour * 60 + now.minute >= hh * 60 + mm or reserve <= 0:
        return ""
    limit = max(0, SOFT_CAP - reserve)
    n = news_today(page) if n is None else n
    if n < limit:
        return ""
    if (is_power_cut(row) or is_priority_news(row) or must_go(row) or is_manual(row) or owner_ticked(row) or backend_format(row)
            or "இன்று" in str(row.get("headline_ta") or "")):
        return ""
    return (f"{page} already has {n} news before {hh:02d}:{mm:02d} (evening reserve: {reserve} of the {SOFT_CAP} normal news are kept "
            f"for {hh:02d}:{mm:02d}-23:30, when news gets the most views) - waits for the evening")


def cuts_today(page, now=None):
    """owner 21 Dec: power-cut reels posted on `page` today (IST) - they are outside the day's count of normal news (time_shape on; else 0)"""
    import timeshape
    if not timeshape.cfg(CONFIG):
        return 0
    day = (now or datetime.now(timezone.utc)).astimezone(IST).date()
    return len(timeshape.news_times(POSTED_DIR, page, day)) - len(timeshape.news_times(POSTED_DIR, page, day, True))


def block_wait(row, page, now=None):
    """owner 21 Dec (insights of all 7 pages: 06:00-09:00 is the most crowded block with only 1,094 median views; 00-06h 1,640, evening
    1,042-1,142): '' = may post; else why a NORMAL news waits because its block (config time_shape.block_caps, 05:45-09:00) already has its
    news. The same exemptions as the evening reserve (power cut, priority, must-go, hand-started, owner-ticked, backend, a news about TODAY),
    and a news that has already waited time_shape.release_hours is never held - the cap only delays a news to the end of its block."""
    import timeshape
    if not timeshape.cfg(CONFIG).get("block_caps"):
        return ""
    now = (now or datetime.now(timezone.utc)).astimezone(IST)
    plan = bool((CONFIG.get("posting") or {}).get("gap_for_all") and timeshape.cfg(CONFIG).get("day_plan"))      # owner 31 Dec: 15 a day
    if plan and (is_power_cut(row) or is_manual(row)):
        return ""
    if plan:
        soon = bool(is_priority_news(row) or must_go(row) or backend_format(row) or "இன்று" in str(row.get("headline_ta") or "")
                    or prime_urgent(row))
        return timeshape.plan_hold(CONFIG, now, news_today(page, now) - cuts_today(page, now), SOFT_CAP, soon)
    if (is_power_cut(row) or is_priority_news(row) or must_go(row) or is_manual(row) or owner_ticked(row) or backend_format(row)
            or "இன்று" in str(row.get("headline_ta") or "")):
        return ""
    if prime_urgent(row) or (age_hours(row) or 0) >= timeshape.release_hours(CONFIG):      # time-sensitive news (accident, warning, notice, today / tomorrow) posts at once
        return ""
    return timeshape.block_hold(CONFIG, now, timeshape.news_times(POSTED_DIR, page, now.date(), True))


def predawn_ok(row, now=None):
    """owner 21 Dec: True when this NORMAL news may post in the pre-dawn window (config time_shape.predawn): filed the evening before and
    still fresh, not about TODAY, the night's quota (3) and the 30-minute gap are free on every page it goes to"""
    import timeshape
    if not timeshape.predawn_window(CONFIG):
        return False
    now = (now or datetime.now(timezone.utc)).astimezone(IST)
    today_word = "இன்று" in str(row.get("headline_ta") or "") or bool(re.search(r"\btoday\b", str(row.get("headline_en") or ""), re.I))
    filed = filed_at(row)
    return all(timeshape.predawn_open(CONFIG, now, timeshape.news_times(POSTED_DIR, p, now.date(), True), filed, today_word) for p in pages_of(row))


def cut_gap_wait(row, pages, now=None, run_cuts=()):
    """owner 21 Dec (insights: two power-cut reels of one district compete with each other): '' = a power cut may post now; else why it waits.
    A power-cut reel of the same page is never posted within time_shape.cut_gap_min (30) minutes of the last one (Instagram feed and the
    posted records, and the cuts chosen earlier in this run). It still posts at once when the gap is free, and a cut is never held longer
    than time_shape.cut_hold_hours after it was filed - nothing is dropped."""
    import timeshape
    if not is_power_cut(row) or not timeshape.cfg(CONFIG).get("cut_gap_min"):
        return ""
    if (age_hours(row) or 0) >= timeshape.cut_hold_hours(CONFIG):
        return ""
    now = (now or datetime.now(timezone.utc)).astimezone(IST)
    worst, who = 0.0, ""
    for p in pages:
        if p in run_cuts:
            return f"another power cut of {p} goes out in this run - it waits {timeshape.cfg(CONFIG)['cut_gap_min']} minutes (time shape)"
        times = timeshape.cut_times(POSTED_DIR, p, now - timedelta(hours=2))
        try:      # the page's own Instagram feed too (a cut posted by hand / by another repository run)
            for ts, cap in ig_recent(p):
                if ts and POWER_CUT.search(cap.strip().split("\n")[0]):
                    times.append(datetime.fromisoformat(ts.replace("+0000", "+00:00")).astimezone(IST))
        except Exception:
            pass
        left = timeshape.cut_gap_left(CONFIG, now, times)
        if left > worst:
            worst, who = left, p
    if worst > 0:
        return f"a power cut was posted on {who} less than {timeshape.cfg(CONFIG)['cut_gap_min']} minutes ago - waits {worst:.0f} more (time shape)"
    return ""


def quota_keep(row):
    """owner 28 Dec (30 news a day): Instagram takes only 50 posts of a page in 24 hours (IG_LIMIT). The last ones are kept for power cuts,
    the rasipalan and the gold rate: a normal news waits when only config quota_keep (6) are left, an urgent news when 3 are left."""
    if is_power_cut(row) or is_manual(row):
        return 0
    keep = int(CONFIG.get("quota_keep", 6))
    return min(3, keep) if is_urgent(row) else keep


def cap_wait(row, page, now=None):
    """owner 12 Dec: '' = may post; else why it waits. 20 normal news a day (DAILY_CAP), then up to DAILY_MAX (25) only must-go news, after
    that only a power cut (never missed). owner 13 Dec: before 17:00 a normal news also waits once 14 are out (evening_hold).
    owner 21 Dec: a block that already has its news (05:45-09:00) also holds a normal news (block_wait)."""
    n = news_today(page)
    nn = n - cuts_today(page, now)      # owner 21 Dec: a power cut is outside the count of normal news (the day's 21)
    cw = crime_wait(row, page, now)
    if cw:
        return cw
    ev = evening_hold(row, page, nn, now)
    if ev:
        return ev
    bw = block_wait(row, page, now)
    if bw:
        return bw
    if nn >= DAY_MAX and not is_power_cut(row):      # owner 31 Dec: 15 news without the power cuts
        return f"{page} already has {nn} news today (at most {DAY_MAX}; after that only a power cut)"
    if nn >= SOFT_CAP and not must_go(row):
        return f"{page} already has {nn} news today (after {SOFT_CAP} only a power cut or a news our insights rate viral, at most {DAY_MAX})"
    return ""


def carousel_type(row):
    """owner 10 Dec: the low-interest news type of this news ('' = a normal reel) - poster/lowinterest.py with this page's types
    (config.json lowcar). Urgent, priority, power-cut, hand-started, owner-ticked, backend, ready-made and collaborator news never go in (the
    automatic pick of a round is not a tick - nearly every news is picked that way on the pick-flow pages)."""
    cfg = CONFIG.get("lowcar") or {}
    if not cfg.get("on"):
        return ""
    try:
        if (is_urgent(row) or is_priority_news(row) or is_power_cut(row) or is_must_topic(row) or is_boost_topic(row) or is_manual(row) or owner_ticked(row)
                or backend_format(row) or is_ready_reel(row) or any(collab_page(row, p) for p in pages_of(row))):
            return ""      # a news that invites a collaborator page (Rasipuram 360) keeps its own reel: the carousel has no collaborator
        import lowinterest
        keys = []
        for p in pages_of(row):
            keys += [k for k in lowinterest.keys_for(cfg, p) if k not in keys]
        return lowinterest.group(row.get("headline_ta"), keys)
    except Exception as e:
        log("carousel type not read (a normal reel):", str(e)[:120])
        return ""


def carousel_hold(row, now=None):
    """owner 10 Dec ("low-view news in one carousel post"; 23:40 "morning one time, evening the remaining news"): a low-interest
    news waits for the next carousel of its day (poster/lowcar.py, lowcar.at) instead of a reel; 90 minutes after that time it is
    released (a failed carousel never loses news). News filed after the day's last carousel is a normal reel."""
    if not carousel_type(row):
        return False
    import lowinterest
    return lowinterest.waits(filed_at(row), CONFIG.get("lowcar"), now, row.get("story_id"), lowcar_left())


def lowcar_left():
    """owner 13 Dec ("no news lost"): the news each carousel time left over (poster/lowcar_state/<page>.json "left", written by
    poster/lowcar.py) - they wait for the next carousel while fresh instead of becoming reels"""
    out = {}
    try:
        for f in (Path(__file__).resolve().parent / "lowcar_state").glob("*.json"):
            try:
                for k, v in (json.loads(f.read_text(encoding="utf-8")).get("left") or {}).items():
                    out.setdefault(k, [])
                    out[k] += [x for x in v if x not in out[k]]
            except Exception:
                continue
    except Exception:
        pass
    return {"left": out}


def pick_all(rows):
    """every ready story whose set has started (urgent ones always). Order: power cut / shutdown news first, then a MUST topic
    (owner 13 Dec), then the oldest ready news first. owner 14 Dec (Coimbatore RN-1203 went out while the older RN-1201 / RN-1202
    waited): the writer's 'High' label and the topic's insight weight no longer push a newer news in front of an older one
    (was owner 25 Nov: High, then insight weight, then Medium before Low, then oldest).
    owner 22 Dec: news ready less than post_order.overdue_h (3) hours goes by its learned score, best first; a news that waited longer
    still goes first, oldest first (post_order.by_score false = oldest first for all, as 14 Dec).
    owner 10 Dec: low-interest news waiting for its carousel is left out (carousel_hold)"""
    c = [r for r in rows if ready(r) and (set_started(r) or is_urgent(r)) and not carousel_hold(r)]
    po = CONFIG.get("post_order") or {}
    over = float(po.get("overdue_h", 3))
    by_score = po.get("by_score", True) is not False
    few = bool((CONFIG.get("posting") or {}).get("gap_for_all"))
    scored = type_score_on()      # owner 2 Jan 2027: the score of its news type decides alone (typescore.py), no topic goes before a better score
    def key(r):
        a = age_hours(r) or 0.0
        if few and by_score:      # owner 31 Dec: 15 places for ~18-20 written news - the best ones get them; an hour of waiting counts a little, what is left at 24 h is dropped
            return (0 if is_power_cut(r) else 1, 0 if scored or is_must_topic(r) else 1, 0, -(_plan_score(r) + float(po.get("age_weight", .02)) * a), str(r.get("story_id") or ""))
        late = a >= over or not by_score      # owner 14 Dec rule kept for a news that waited: the oldest first
        return (0 if is_power_cut(r) else 1, 0 if is_must_topic(r) else 1,      # owner 13 Dec: MUST topics right after power cuts
                0 if late else 1, -a if late else -row_score(r), str(r.get("story_id") or ""))
    c.sort(key=key)      # owner 22 Dec ("the news with the higher score first"): the learned score orders the fresh news
    return c


_SCORE_CACHE = {}


def row_score(row):
    """owner 22 Dec: this page's learned score of a news (research_free/learned.engine_score - topic, place and headline words its viewers
    watched, re-learned twice a day from the views); 0.0 when the engine is not ready or cannot be read"""
    h = str(row.get("headline_ta") or "")
    if h in _SCORE_CACHE:
        return _SCORE_CACHE[h]
    v = 0.0
    try:
        rf = str(ROOT / "research_free")
        if rf not in sys.path:
            sys.path.insert(0, rf)
        import learned
        e = learned.news_score(h)[0]      # owner 29 Dec: all 7 pages together, else this page's own engine
        v = float(e) if e is not None else 0.0
    except Exception:
        pass
    _SCORE_CACHE[h] = v
    return v


def type_score_on():
    """owner 2 Jan 2027: this page has a usable score per news type (research_free/typescore.py)"""
    try:
        if str(ROOT / "research_free") not in sys.path:
            sys.path.insert(0, str(ROOT / "research_free"))
        import typescore
        return typescore.on()
    except Exception:
        return False


def _plan_score(row):
    """owner 31 Dec: the score that also chose the news for writing (learned.pick_score; 2 Jan 2027: the score of its news type)"""
    k = "plan|" + str(row.get("headline_ta") or "")
    if k not in _SCORE_CACHE:
        row_score(row)      # puts research_free on the path
        try:
            import learned
            _SCORE_CACHE[k] = float(learned.pick_score(str(row.get("headline_ta") or ""))[0] or 0.0)
        except Exception:
            _SCORE_CACHE[k] = row_score(row)
    return _SCORE_CACHE[k]


def gap_exempt(row):
    """owner 14 Dec (Coimbatore RN-1203, an ordinary footpath news the writer marked High, posted 12 minutes after RN-1200 while two
    older news waited for the 26-minute gap): only a power cut / shutdown, a topic this page's insights mark urgent (learned.json
    urgent_topics) or a news started by hand skips the gap between two reels - the writer's 'High' label alone does not.
    owner 31 Dec (config posting.gap_for_all): "after a post wait, no post at once" - nothing skips the gap any more (gap_min: how long it is)"""
    return not (CONFIG.get("posting") or {}).get("gap_for_all") and goes_first(row)


def gap_min(row, spacing):
    """owner 31 Dec, night ("news must be out first"): the gap this news keeps after the page's last post - posting.spacing_min (15), for a power cut too;
    posting.urgent_gap_min (15) can be made shorter for a power cut, an urgent topic, an accident, a warning or a news about today"""
    p = CONFIG.get("posting") or {}
    u = float(p.get("urgent_gap_min") or 0)
    return min(spacing, u) if p.get("gap_for_all") and u > 0 and (goes_first(row) or prime_urgent(row)) else spacing


def goes_first(row):
    """the news that is tried first when the gap is over: a power cut, an urgent topic, a news the owner started; with the score per news type (2 Jan 2027) only a
    power cut and the owner's news, the others in the order of their score"""
    return bool((is_power_cut(row) if type_score_on() else is_priority_news(row)) or is_manual(row))


def is_crime_news(headline):
    try:
        if str(ROOT / "research_free") not in sys.path:
            sys.path.insert(0, str(ROOT / "research_free"))
        import noname
        return noname.is_crime(str(headline or ""))
    except Exception:
        return False


def crime_wait(row, page, now=None):
    """'' = may post. owner 2 Jan 2027: no limit for crime news; only with news_poster.crime_max in the config at most so many a day on a page"""
    most = newsposter.settings(CONFIG).get("crime_max") if newsposter.on(CONFIG) else None
    if most is None or is_power_cut(row) or is_manual(row) or not is_crime_news(row.get("headline_ta")):
        return ""
    day, n = (now or datetime.now(timezone.utc)).astimezone(IST).date(), 0
    import timeshape
    for f in POSTED_DIR.glob(f"*-{page}-*.json") if POSTED_DIR.exists() else ():
        t = timeshape.stamp_of(f.name)
        if t and t.date() == day:
            try:
                n += is_crime_news(json.loads(f.read_text(encoding="utf-8")).get("headline"))
            except Exception:
                pass
    return f"{page} already has {n} crime news today (at most {most})" if n >= int(most) else ""


def pick(rows):
    c = pick_all(rows)
    return c[0] if c else None


# ---------------------------------------------------------------- checks before posting
TAMIL_MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]


def tamil_date_today():
    d = datetime.now(IST)
    return f"{d.day} {TAMIL_MONTHS[d.month - 1]} {d.year}"


def chip_date(row):
    """owner 13 Dec (RN-1181's chip read '13 டிசம்பர் 2026' on a cut of 14 and 15 Dec): a POWER CUT's date chip shows the CUT day(s) -
    '14, 15 டிசம்பர் 2026'; any other news (or a cut whose day is not found) shows the posting date"""
    try:
        if is_power_cut(row):
            sys.path.insert(0, str(ROOT / "research_free"))
            import cutshare
            d = {"tamil_headline": row.get("headline_ta"), "reel_script": row.get("reel_script"), "caption": row.get("caption")}
            day, _ = cutshare.cut_date(d, datetime.now(IST).date())
            if day and day >= datetime.now(IST).date():
                days = cutshare.cut_days(d, day)
                same = all(x.month == day.month and x.year == day.year for x in days)
                if same:
                    return f"{', '.join(str(x.day) for x in days)} {TAMIL_MONTHS[day.month - 1]} {day.year}"
                return f"{day.day} {TAMIL_MONTHS[day.month - 1]} {day.year}"
    except Exception as e:
        log("power-cut date chip skipped (posting date shown):", str(e)[:100])
    return tamil_date_today()


def all_text(row, spec):
    parts = [row.get("caption") or "", row.get("reel_script") or "", spec.get("hl1", ""), spec.get("hl2", ""), spec.get("cat", ""), spec.get("loc", "")]
    for s in spec.get("slides", []):
        parts.append(s.get("title", ""))
        parts += s.get("lines", [])
    return "\n".join(parts)


def clean_caption(row):
    """caption fixes instead of rejects: outlet names and links removed, hashtags capped at 30, length capped at 2150 characters"""
    cap = row.get("caption") or ""
    orig = cap
    # owner 29 Dec: the official portal of a job / scheme / exam news stays (every link was cut: '📝 Apply:' went out empty, Namakkal RN-1528)
    cap = "\n".join(l if l.strip().startswith(("📝 Apply:", "🌐")) else re.sub(r"https?://\S+", "", l) for l in cap.split("\n")
                    if l.strip() != "📝 Apply:")
    cap = cap.replace("\ufffd", "")
    for o in OUTLETS:
        if o == "ஆதாரம்":      # owner 29 Nov (Coimbatore RN-806): the word also means EVIDENCE ("குற்றச்சாட்டுக்கு ஆதாரம் இல்லை") - only the source LABEL is removed
            cap = re.sub(r"ஆதாரம்\s*[:\-\u2013\u2014]\s*", "", cap)
            continue
        cap = cap.replace(o, "")
    cap = re.sub(r"(?<=\S) {2,}(?=\S)", " ", cap)      # owner 24 Dec: no gap where the paper's name was (RN-1456)
    lines = [l for l in cap.split("\n")]
    tags = [w for w in cap.split() if w.startswith("#")]
    if len(tags) > 30:
        extra = set(tags[30:])
        cap = "\n".join(" ".join(w for w in l.split() if w not in extra) for l in lines)
    import verify      # 29 Oct: this name was not imported here - every post job crashed (NameError) from 13:00 UTC
    cap = fit_caption(_drop_optional(verify.clean_text(cap), 2150), 2150)      # owner 29 Oct: letters of other scripts fixed; owner 22 Dec: no hard cut - hashtags and source stay
    if not cap.strip():
        cap = (row.get("headline_ta") or "") + "\n" + (row.get("location") or "")
    row["caption"] = cap.strip()
    return cap != orig


CAP_OPTIONAL = re.compile(r"^\s*(?:📢|👥|💡|🔔|👉|🙏)|Follow\s+(?:செய்|பண்ண|us|@)|பின்தொடருங்கள்|Tag\s+பண்ண|ஷேர்\s+(?:பண்ண|செய்)")      # owner 22 Dec (review): CTA phrases only - 'பின்தொடர்ந்து' in the news stays


def _drop_optional(cap, most=2150):
    """owner 22 Dec (Trichy RN-505: 111 areas, the caption was cut at 2150 letters - no hashtags, list cut mid-word): before any cut, a long
    caption drops its optional lines (share / tag / follow asks) so the area list keeps as many names as possible; fit_caption() then
    cuts at a whole item and keeps the hashtags, the source and the legal lines"""
    if ig_len(cap) <= most:
        return cap
    lines = cap.split("\n")
    for i in range(len(lines) - 1, 0, -1):
        if ig_len("\n".join(lines)) <= most:
            break
        keep = lines[i].lstrip().startswith(("#", "\u2696", "\U0001F499", "📰", "🔗", "📝")) or lines[i] == AI_LINE or "AI மூலம்" in lines[i]
        if CAP_OPTIONAL.search(lines[i]) and not keep:      # the AI line, legal lines, source and hashtags always stay
            lines.pop(i)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines))


def check_text(row, spec):
    cap = row.get("caption") or ""
    problems = []
    if not cap.strip():
        problems.append("empty caption")
    if len(cap) > 2150:
        problems.append(f"caption too long ({len(cap)})")
    if cap.count("#") > 30:
        problems.append("more than 30 hashtags")
    if re.search(r"https?://", cap):
        problems.append("caption contains a link")
    if "�" in cap:
        problems.append("broken characters in caption")
    low = all_text(row, spec).lower()
    hits = [o for o in OUTLETS if (re.search(r"ஆதாரம்\s*[:\-\u2013\u2014]", low) if o == "ஆதாரம்" else o.lower() in low)]      # owner 29 Nov: "ஆதாரம்" as a source label only
    if hits:
        problems.append("a news source name appears in the post text: " + ", ".join(hits[:3]))
    if spec.get("v") != 3 or not spec.get("slides"):
        problems.append("slides spec is not the photo format (v3)")
    if not (row.get("reel_script") or "").strip():
        problems.append("empty reel script")
    return problems


def _digits_in_spec(spec):
    """numbers/times/dates shown as digits (10 மணி, 11ஆம் தேதி), never as Tamil words"""
    sys.path.insert(0, str(REEL))
    from digits import to_digits
    for k in ("hl1", "hl2", "cat", "loc"):
        if spec.get(k):
            spec[k] = to_digits(spec[k])
    for sl in spec.get("slides", []):
        sl["title"] = to_digits(sl.get("title", ""))
        sl["lines"] = [to_digits(x) for x in sl.get("lines", [])]


TOPIC_SUFFIX = {"accident": "Accident", "jobs": "Jobs", "crime": "Crime", "education": "Education", "weather": "Rain",
                "power_cut": "PowerCut"}      # owner 13 Dec (viral pattern): the 3rd tag is #<City><Topic>, else #<City>News


def hashtags_for(row, cap, reach, prof):
    """owner 2 Nov (hashtag review): the writer's own tags gave #AndagalurGate (5 views), #Trichy on a Namakkal reel, Namakkal page tags
    on Rasipuram reels and two spellings of one town. Now every tag comes from config: page, area, the town the story names
    (the earliest one in the headline; a village maps to its town tag), the local topic (rain / power cut) else the page's news tag,
    and the Tamil place tag. Always exactly 5."""
    sys.path.insert(0, str(ROOT / "research_free"))
    import learned
    head = str(row.get("headline_ta") or "")
    where = head + " " + str(row.get("location") or "") + " " + (cap.split("\n")[0] if cap else "")
    hits = []
    for k, t in (reach.get("place_tags") or {}).items():
        i = where.find(k)
        if i >= 0 and t.lower() not in (prof["page"].lower(), prof["area"].lower()):
            hits.append((i, -len(k), t))
    place = min(hits)[2] if hits else ""
    if not place and cap:      # owner 13 Dec (RN-1181 got #Kovai): a district-first headline names no town - the town tag the writer /
        known = {t.lower(): t for t in (reach.get("place_tags") or {}).values()}      # the power-cut step already put in the caption
        place = next((known[t.lower()] for t in re.findall(r"#[^\s#]+", cap) if t.lower() in known
                      and t.lower() not in (prof["page"].lower(), prof["area"].lower())), "")
    tp = learned.topic(head)
    topic = (prof.get("topic") or {}).get(tp, "")
    if not topic and tp in TOPIC_SUFFIX and re.fullmatch(r"#[A-Za-z]+", prof["area"] or ""):      # owner 13 Dec: #<City><Topic>
        topic = prof["area"] + TOPIC_SUFFIX[tp]
    topic = topic or prof["news"]
    out, seen = [], set()
    for t in (prof["page"], prof["area"], topic, place or prof["fallback"], prof["tamil"], prof["news"], prof["fallback"]):
        if t and t.lower() not in seen and len(out) < 5:
            seen.add(t.lower()); out.append(t)
    return out


# owner 11 Nov: viewers called some news "fake" - every news now names its source (paper + publish date) on the reel and in the captions
SOURCE_NAMES = [("dinamalar.com", "தினமலர்"), ("dinamani.com", "தினமணி"), ("dailythanthi.com", "தினத்தந்தி"), ("maalaimalar.com", "மாலைமலர்"),
                ("dinakaran.com", "தினகரன்"), ("hindutamil.in", "இந்து தமிழ்"), ("puthiyathalaimurai.com", "புதிய தலைமுறை"),
                ("news18.com", "நியூஸ்18 தமிழ்"), ("vikatan.com", "விகடன்"), ("oneindia.com", "ஒன்இந்தியா"), ("polimernews.com", "பாலிமர் நியூஸ்"),
                ("sunnews.in", "சன் நியூஸ்"), ("news7tamil.live", "நியூஸ்7 தமிழ்"), ("kalaignarseithigal.com", "கலைஞர் செய்திகள்"),
                ("thehindu.com", "The Hindu"), ("timesofindia", "Times of India"), ("dtnext.in", "DT Next"),
                ("newindianexpress.com", "The New Indian Express"),
                ("abplive.com", "ABP நாடு"), ("samayam.com", "சமயம் தமிழ்"),
                ("thanthitv.com", "தந்தி டிவி"), ("tamil.indianexpress.com", "இந்தியன் எக்ஸ்பிரஸ் தமிழ்"),      # owner 23 Nov: new outlets      # owner 13 Nov: the state-wide power-cut lists
                ("tnebltd", "மின்வாரியம்"), ("tangedco", "மின்வாரியம்"), ("tnpdcl", "மின்வாரியம்")]


def source_names(row):
    """the papers this news came from, in Tamil, main source first (unknown sites are left out - never a guessed name)"""
    out = []
    for u in [str(row.get("source") or "")] + re.split(r"[\s,]+", str(row.get("other_sources") or row.get("other_source") or "")):
        n = next((t for d, t in SOURCE_NAMES if d in u.lower()), "")
        if n and n not in out:
            out.append(n)
    return out[:2]


def news_day(row):
    """the news date in Tamil ("18 நவம்பர் 2026") from the paper's publish time, in India time - '' when unknown (never guessed).
    owner 19 Nov: a publish time stamped in UTC ("...Z") showed the day before for news published between 00:00 and 05:30 IST"""
    try:
        d = datetime.fromisoformat(str(row.get("published") or "").replace("Z", "+00:00"))
    except Exception:
        return ""
    if d.tzinfo:
        d = d.astimezone(IST)
    return f"{d.day} {TAMIL_MONTHS[d.month - 1]} {d.year}"


def source_credit(row):
    """(short for the reel header, full line for the end card / caption) - ('', '') when the source site is unknown"""
    names = source_names(row)
    if not names:
        return "", ""
    pre = "மின்வாரிய அறிவிப்பு • " if is_shutdown(row) and "மின்வாரியம்" not in names else ""
    day = news_day(row)
    full = pre + ", ".join(names) + (f" ({day})" if day else "")
    short = {"The New Indian Express": "Indian Express", "Times of India": "TOI", "நியூஸ்18 தமிழ்": "நியூஸ்18", "நியூஸ்7 தமிழ்": "நியூஸ்7"}
    return short.get(names[0], names[0]), full      # the reel header has little room - the end card / caption carry the full name


PAGE_REPOS = ("news360-autopost", "coimbatore360-autopost", "erode360-autopost", "karur360-autopost", "salem360-autopost",
              "tirupur360-autopost", "trichy360-autopost")      # all 7 pages e-mail from ONE Gmail account (about 100 e-mails a day)
POSTED_EMAIL_MAX = 60      # owner 25 Nov (option B): a separate e-mail per post, but at most 60 a day for ALL pages together
_EMAILS = {}


def _ist_day(name):
    """poster/posted/<YYYYmmdd-HHMMSS UTC>-<page>-<story>.json -> its IST date (YYYY-mm-dd), or ''"""
    try:
        t = datetime.strptime(name[:15], "%Y%m%d-%H%M%S").replace(tzinfo=timezone.utc)
        return t.astimezone(IST).strftime("%Y-%m-%d")
    except ValueError:
        return ""


def posts_today_all_pages(now=None):
    """posts recorded today (IST) by all 7 pages = per-post e-mails sent today (every post before the cap had one).
    This page: its own folder (includes the post just made); the others: their poster/posted folder on GitHub. Unreadable -> 0."""
    day = (now or datetime.now(timezone.utc)).astimezone(IST).strftime("%Y-%m-%d")
    total = sum(1 for f in POSTED_DIR.glob("*.json") if _ist_day(f.name) == day) if POSTED_DIR.exists() else 0
    me = (os.environ.get("GITHUB_REPOSITORY") or "").split("/")[-1]
    head = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GH_MEDIA_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GH_MEDIA_TOKEN"]
    for repo in PAGE_REPOS:
        if repo == me:
            continue
        if (repo, day) not in _EMAILS:      # other pages are read once per run
            try:
                r = requests.get(f"https://api.github.com/repos/news360-tn/{repo}/contents/poster/posted", headers=head, timeout=20)
                _EMAILS[(repo, day)] = sum(1 for x in (r.json() if r.status_code == 200 else []) if _ist_day(str(x.get("name", ""))) == day)
            except Exception:
                _EMAILS[(repo, day)] = 0
        total += _EMAILS[(repo, day)]
    return total


def combined_mode():
    """owner 25 Nov: config posted_email "combined" - no e-mail at the Instagram post; ONE e-mail later with all three links.
    Needs the Promo Hub (PROMO_URL / PROMO_KEY) that sends it; without it the old per-post e-mail stays."""
    if CONFIG.get("posted_email") != "combined" or DRY:
        return False
    try:
        import promo
        return promo.enabled()
    except Exception:
        return False


def posted_quiet():
    """owner 20 Nov: no e-mail per posted reel once the twice-a-day YouTube details e-mail runs (config posted_email "digest" and the
    Promo Hub set up) - Gmail's daily limit was reached with ~200 e-mails a day. Problem e-mails stay instant.
    owner 25 Nov (option B): with posted_email "each", every post has its own e-mail until 60 posts a day on ALL pages together;
    after that the posts are only in the daily summary (00:10 IST) - so Hold / manual-post / YouTube e-mails always have room."""
    if CONFIG.get("posted_email") == "off":      # owner 12 Dec: no e-mail per posted news at all (the daily summary lists them)
        return True
    if CONFIG.get("posted_email") == "digest" and bool(os.environ.get("PROMO_URL") and os.environ.get("PROMO_KEY")):
        return True
    if combined_mode():
        return True      # owner 25 Nov: the combined e-mail (Instagram + Facebook + YouTube) is sent later by combined_email.py
    if DRY:
        return False
    try:
        n = posts_today_all_pages()
    except Exception:
        return False
    if n > int(CONFIG.get("posted_email_max") or POSTED_EMAIL_MAX):
        log(f"per-post e-mail skipped: {n - 1} posts e-mailed today on all pages (limit {CONFIG.get('posted_email_max') or POSTED_EMAIL_MAX}) "
            "- this post is in the daily summary e-mail")
        return True
    return False


# owner 26 Nov: SEARCH KEYWORDS - the best keywords go LAST (right after the hashtags, before the source line) on Instagram, Facebook and
# YouTube. The place comes first (people search "<town> news"), then the topic, then general Tamil Nadu words. Sensitive news (a death,
# an accused, a court case, a safety / crime report) gets only the place words, never a topic word. Switch off: config.json "keywords": false.
PAGE_KW = {"namakkal": ("நாமக்கல்", "Namakkal"), "rasipuram": ("இராசிபுரம்", "Rasipuram"), "coimbatore": ("கோவை", "Coimbatore"),
           "salem": ("சேலம்", "Salem"), "erode": ("ஈரோடு", "Erode"), "karur": ("கரூர்", "Karur"), "tirupur": ("திருப்பூர்", "Tiruppur"),
           "trichy": ("திருச்சி", "Trichy")}
KIND_KW = {"power_cut": ("மின்தடை", "power cut today"), "politics": ("அரசியல் செய்திகள்", "politics news"), "jobs": ("வேலைவாய்ப்பு", "job alert"),
           "govt": ("அரசு அறிவிப்பு", "government notice"), "admin": ("அரசு செய்திகள்", "district administration"), "education": ("கல்வி செய்திகள்", "education news"),
           "health": ("மருத்துவம்", "health news"), "business": ("விலை நிலவரம்", "price today"), "civic": ("மக்கள் பிரச்சினை", "civic issue"),
           "roads": ("போக்குவரத்து", "traffic update"), "events": ("நிகழ்ச்சி", "local events"), "wildlife": ("வனவிலங்கு", "wildlife news"),
           "fire": ("தீ விபத்து", "fire safety")}
SENSITIVE_KW_KINDS = ("death", "crime", "court", "safety")


def keywords_for(row, limit=170):
    """the keyword line (without the 🔎) for this news, at most `limit` characters; '' when there is nothing sensible to add"""
    ta, en = PAGE_KW.get(PAGE, (PAGE.title(), PAGE.title()))
    words = [f"{ta} செய்திகள்", f"{en} news"]      # owner 26 Nov: place + topic before the district phrases (a shorter line keeps the topic)
    rn = globals().get("is_rasipuram_news")
    if rn and rn(row):
        words[:0] = ["ராசிபுரம் செய்திகள்", "Rasipuram news"]
    loc = re.split(r"[,|/]", str(row.get("location") or ""))[0].strip()
    if 2 < len(loc) < 30 and loc.lower() not in (ta.lower(), en.lower(), "unknown", "தெரியவில்லை") and "district" not in loc.lower() and "மாவட்டம்" not in loc:
        words.insert(0, f"{loc} செய்திகள்" if re.search(r"[\u0B80-\u0BFF]", loc) else f"{loc} news")
    kind = comment_kind(row)["kind"]
    if kind not in SENSITIVE_KW_KINDS:
        if kind == "weather_agri":
            head = str(row.get("headline_ta") or "")
            words += ["மழை எச்சரிக்கை", "weather update"] if "மழை" in head else ["விவசாயம்", "farmers news"]
        else:
            words += list(KIND_KW.get(kind, ()))
    words += [f"{ta} மாவட்ட செய்திகள்", f"{en} district news", "Tamil Nadu local news", "இன்றைய செய்திகள்", f"{en} 360"]
    out, seen = [], set()
    for w in words:
        k = w.lower()
        if k in seen or not w.strip():
            continue
        if len(", ".join(out + [w])) > limit:
            continue      # a phrase that does not fit is skipped (a later, shorter one may still fit)
        seen.add(k)
        out.append(w)
    return ", ".join(out)


SEARCH_TOPIC = {"power_cut": "power cut", "accident": "accident", "crime": "crime news", "weather": "rain update", "jobs": "jobs",
                "education": "school news", "temple": "temple", "sports_culture": "sports", "poultry_agri": "agriculture"}


def search_line(row, body=""):
    """owner 22 Dec (Instagram search matches the words of a caption, and people search in English: "srirangam news",
    "trichy power cut"): English headline | <town> news | <district> news | <district> <topic>. Empty when switched off
    (reach.english_search_line) or when the caption already has the page's search words"""
    R = CONFIG.get("reach") or {}
    suffix = str(R.get("search_suffix") or "news")
    if not R.get("english_search_line") or suffix.lower() in (body or "").lower():
        return ""
    parts = []
    en = re.sub(r"\s+", " ", str(row.get("headline_en") or "")).strip()
    try:      # owner 31 Dec: an English headline of a crime news can carry a name - only the search words stay
        sys.path.insert(0, str(ROOT / "research_free"))
        import noname
        en = "" if noname.is_crime(str(row.get("headline_ta") or "")) else en
    except ImportError:
        pass
    if en:
        parts.append(en if len(en) <= 90 else en[:90].rsplit(" ", 1)[0].rstrip(" ,;:-"))      # never cut a word in the middle
    dist = re.sub(r"\s*news$", "", suffix, flags=re.I).strip()
    town = re.sub(r"\s+(?:town|village|city|taluk|area|district|block|municipality)$", "", str(row.get("location") or "").split(",")[0].strip(), flags=re.I).strip()
    if re.fullmatch(r"[A-Za-z][A-Za-z .'-]{2,29}", town) and town.lower() not in ("unknown", dist.lower()):
        parts.append(f"{town} news")
    parts.append(suffix)
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import learned
        tk = SEARCH_TOPIC.get(learned.topic(row.get("headline_ta") or ""), "")
    except Exception:
        tk = ""
    if tk and dist:
        parts.append(f"{dist} {tk}")
    return " | ".join(parts)


def with_source(cap, row):
    """owner 26 Dec: the source and its link stand just ABOVE the hashtags (was the last line), the official apply link of the article first;
    a power cut names no source:
        📝 Apply: <link>  /  📰 Source: <paper> (<date>)  /  🔗 <article link>"""
    lines = cap.split("\n")
    apply = [l.strip() for l in lines if l.strip().startswith("📝 Apply:")][:1]
    lines = [l for l in lines if not l.strip().startswith("📝 Apply:")]
    block = apply
    if comment_kind(row)["kind"] != "power_cut":
        _, src_full = source_credit(row)
        src = str(row.get("source") or "").strip()
        import sourcelink      # owner 11 Dec: every caption carries its Source line - an unknown paper by its site name
        if not src_full and src.startswith("http"):
            src_full = sourcelink.site_name(src)
        if src_full:
            block = apply + ([""] if apply else []) + [f"📰 Source: {src_full}"] + ([f"🔗 {sourcelink.shown(src)}"] if src.startswith("http") else [])
        if CONFIG.get("link_ask"):      # owner 31 Dec: no public article link; LINK -> private message
            block = [l for l in block if not l.startswith("🔗")]
            if link_ask(row) and LINK_LINE not in cap:
                block = [LINK_LINE, ""] + block
    if not block:
        return "\n".join(lines)
    i = next((n for n, l in enumerate(lines) if l.strip().startswith("#")), len(lines))
    head, tail = "\n".join(lines[:i]).rstrip(), "\n".join(lines[i:]).strip("\n")
    return head + "\n\n" + "\n".join(block) + ("\n\n" + tail if tail else "")


def final_caption(row):
    sys.path.insert(0, str(REEL))
    from digits import to_digits
    cap = to_digits((row.get("caption") or "").strip())
    if not is_power_cut(row):      # owner 14 Dec: every story's caption, not only a power cut's
        cap = fix_relative_days(cap, day_base(row), cut=False)
    if is_power_cut(row):      # owner 11 Dec (power cut day words): posted on the cut day = இன்று, never நாளை after midnight
        cap = fix_relative_days(cap, day_base(row, True), cut=True)
        try:      # owner 13 Dec 21:53: never an officer's name / contact line in a power cut (research_free/cutsplit.py)
            sys.path.insert(0, str(ROOT / "research_free"))
            import cutsplit
            cap = cutsplit.strip_officers(cap)
        except Exception as e:
            log("officer lines not removed:", str(e)[:100])
    cap = "\n".join(l for l in cap.split("\n") if "கமெண்டி" not in l)      # owner: never ask people to comment
    # Instagram allows at most 5 hashtags: keep #Trichy360 + the first 4 others, as ONE line at the end
    tags, seen = [], set()
    for t in [TAG] + re.findall(r"#[^\s#]+", cap):
        k = t.lower().rstrip(".,!")
        if k not in seen:
            seen.add(k); tags.append(t.rstrip(".,!"))
    tags = [TAG] + [t for t in tags if t != TAG][:4]
    reach = CONFIG.get("reach") or {}
    import hashtag_set      # owner 6 Dec: the 5 tags per page (district EN, district Tamil, district news, #TamilNadu, topic)
    own5 = hashtag_set.owner_set(reach, cap)
    rule_set = own5 is not None
    if rule_set:
        tags = own5
    prof = None if rule_set else (reach.get("hashtag_profiles") or {}).get(TAG.lower())
    if prof:      # owner 2 Nov: 5 tags from fixed lists only - page + area + town + local topic + Tamil place
        try:
            tags = hashtags_for(row, cap, reach, prof)
        except Exception as e:
            log("hashtag profile skipped (old pattern used):", e)
            prof = None
    if not prof and not rule_set and reach.get("hashtag_pattern"):      # owner 29 Oct: page + district + town/area + topic + broad tag (no junk tags)
        try:
            sys.path.insert(0, str(ROOT / "research_free"))
            import learned
            where = " ".join(str(row.get(k) or "") for k in ("headline_ta", "location", "headline_en")) + " " + cap.split("\n")[0]
            place = next((t for k, t in (reach.get("place_tags") or {}).items() if k in where), "")
            topic = (reach.get("topic_tags") or {}).get(learned.topic(row.get("headline_ta") or ""), "") or (reach.get("topic_tags") or {}).get("other", "")
            own = [t for t in tags[1:] if re.fullmatch(r"#[A-Za-z][A-Za-z0-9]{2,}", t)]      # the writer's clean English tags as fillers
            want = [TAG, reach.get("district_tag", ""), place, topic, reach.get("broad_tag", "")] + own + [reach.get("extra_tag", "")]
            seen2, tags = set(), []
            for t in want:
                if t and t.lower() not in seen2 and len(tags) < 5:
                    seen2.add(t.lower()); tags.append(t)
        except Exception as e:
            log("hashtag pattern skipped (the writer's tags are used):", e)
    body = "\n".join(re.sub(r"#[^\s#]+", "", l).rstrip() for l in cap.split("\n")).rstrip()
    line = search_line(row, body)      # owner 29 Oct: people search in English too; owner 22 Dec: + town, district, topic keywords
    if line:
        bl = body.split("\n")
        k = min(1, len(bl))      # owner 22 Dec: line 2, right under the headline (Instagram search weighs the first lines; was above the 📍 line)
        bl[k:k] = [line]
        body = "\n".join(bl)
    share = str((CONFIG.get("reach") or {}).get("share_line") or "").strip()
    if share and views_test_on() and share not in body:      # owner 26 Nov: sends per reach is Instagram's strongest signal for new viewers
        bl = body.split("\n")
        k = next((i for i, l in enumerate(bl) if "Follow" in l), len(bl))
        bl[k:k] = [share]
        body = "\n".join(bl)
    body = re.sub(r"\n{3,}", "\n\n", body)
    tail = tags if (rule_set or prof) else tags[1:] + [TAG]      # owner 13 Dec: #<Page>360 first, then city, topic, area, Tamil
    cap = body + "\n\n" + " ".join(tail)
    if CONFIG.get("ai_label", True) and row_has_ai_pictures(row) and "AI" not in cap.split("#")[0][-300:]:      # owner 16 Dec: only a story with AI pictures
        lines = cap.split("\n")
        idx = max([i for i, l in enumerate(lines) if l.strip().startswith("#")] or [len(lines)])
        if idx < len(lines):
            lines[idx:idx] = [AI_LINE, ""]
        else:
            lines += ["", AI_LINE]
        cap = "\n".join(lines)
    if CONFIG.get("legal_caption_line", True):      # owner 16 Dec (legal audit): the presumption of innocence / appeal / helpline line
        try:                                         # in the caption itself, just above the hashtags (research_free/legal.py)
            sys.path.insert(0, str(ROOT / "research_free"))
            import legal
            add = [l for l in legal.caption_lines(row, comment_kind(row)) if l not in cap]
            if add:
                lines = cap.split("\n")
                idx = max([i for i, l in enumerate(lines) if l.strip().startswith("#")] or [len(lines)])
                lines[idx:idx] = add + [""]
                cap = "\n".join(lines)
        except Exception as e:
            log("legal caption line skipped:", str(e)[:100])
    if CONFIG.get("keywords", True):      # owner 26 Nov: the best keywords last - after the hashtags, before the source line
        try:
            kw = keywords_for(row, int((CONFIG.get("reach") or {}).get("keywords_max_chars") or 170))      # owner 26 Nov: a short line, not a keyword list
            if kw and "🔎" not in cap:
                cap = cap.rstrip() + "\n\n🔎 " + kw
        except Exception as e:
            log("keywords skipped:", str(e)[:100])
    if CONFIG.get("political_assets"):      # owner 27 Nov evening: credit the free Wikimedia flag / leader photos the reel shows
        try:
            if str(REEL) not in sys.path:
                sys.path.insert(0, str(REEL))
            import political
            fl, ld = political.for_reel(body)
            cl = political.credit_line([f["key"] for f in fl], [x["key"] for x in ld[:2]])
            if cl and cl not in cap:
                cap = cap.rstrip() + "\n\n" + cl
        except Exception as e:
            log("photo credit skipped:", str(e)[:100])
    return fit_caption(_drop_optional(with_source(cap, row), CAPTION_LIMIT))      # owner 22 Dec: share / tag / follow lines go before any area


CAPTION_LIMIT = 2190      # Instagram refuses a caption over 2,200 (counted in UTF-16 units: an emoji counts 2)


def ig_len(text):
    return len(text.encode("utf-16-le")) // 2


def fit_caption(cap, limit=CAPTION_LIMIT):
    """20 Nov (Erode RN-163, a power-cut list: 2,356 characters, Instagram refused the reel 3 times): the long text is cut at its last
    whole item / sentence and ends with "…"; the English search line, the hashtags and the source line always stay"""
    if ig_len(cap) <= limit:
        return cap
    lines = cap.split("\n")
    j = next((i for i, l in enumerate(lines) if l.strip().startswith("#")), len(lines))      # the hashtags and everything after stay
    while j > 0 and (not lines[j - 1].strip() or (re.search(r"[A-Za-z]{3,}", lines[j - 1]) and not re.search(r"[\u0B80-\u0BFF]", lines[j - 1]))
                     or lines[j - 1].startswith(("\u2696\uFE0F", "\U0001F499", "📰 Source:", "🔗", "📩", "📝 Apply:")) or lines[j - 1] == AI_LINE):
        j -= 1      # the English search line and the legal lines (owner 16 Dec, research_free/legal.py) just above the hashtags stay too
    body = "\n".join(lines[:j]).rstrip()
    tail = "\n".join(lines[j:]).strip("\n")
    room = limit - ig_len(tail) - 3
    cut = body
    while cut and ig_len(cut) > room:
        cut = cut[:max(0, len(cut) - max(1, ig_len(cut) - room))]
    k = max(cut.rfind(", "), cut.rfind(". "), cut.rfind("\n"))
    if k > len(cut) * 0.6:
        cut = cut[:k]
    cut = cut.rstrip(" ,.\n") + "…"
    return (cut + "\n\n" + tail) if tail else cut


# ---------------------------------------------------------------- images
AI_MARK = "#ai"      # owner 11 Dec: a picture the AI made carries "#ai" at the end of its link (research_free/collect.py, auto_images)


def ai_link(url):
    """the link of a picture the AI made, marked (real photos, the owner's pictures and NOIMAGE are never marked)"""
    url = str(url)
    return url if url.endswith(AI_MARK) or not url.startswith("http") else url + AI_MARK


def bare_link(url):
    """the picture's real address (the "#ai" mark removed) - what is downloaded or sent anywhere"""
    return str(url).split("#", 1)[0]


def row_has_ai_pictures(row):
    """owner 16 Dec (AI label on): the story's pictures include one the AI made (its link carries "#ai"), or it is a power cut with the
    owner's pictures (labelled "AI Illustration" in the reel since 13 Dec) - then the caption and carousel carry the AI line"""
    if is_power_cut(row):
        return True
    try:
        urls = json.loads(row.get("images") or "[]")
    except Exception:
        return False
    return any(str(u).endswith(AI_MARK) for u in urls if isinstance(u, str))


def ai_pictures(row, images):
    """owner 11 Dec: True when the reel really shows a picture the AI made - a downloaded img<i>.jpg whose row link carries "#ai";
    never for real photos, the owner's pictures or the designed plain background (then the reel has no "AI Illustration" label)"""
    if any(re.fullmatch(r"own\d+\.jpg", Path(str(p)).name) for p in images or []):
        return True      # owner 13 Dec: the "AI Illustration" label stays on the owner's power-cut pictures
    try:
        urls = json.loads(row.get("images") or "[]")
    except Exception:
        return False
    for p in images or []:
        m = re.fullmatch(r"img(\d+)\.jpg", Path(str(p)).name)
        if m and 0 < int(m.group(1)) <= len(urls) and str(urls[int(m.group(1)) - 1]).endswith(AI_MARK):
            return True
    return False


def owner_cut_files(row, work):
    """owner 13 Dec 21:36 (Coimbatore RN-1181 showed AI pictures: the power-cut job had already made an AI picture when it filed the
    notice, so the owner's pictures were never set): a POWER CUT reel always takes 5 of the owner's pictures straight from this
    repository (reel/assets/powercut/), whatever pictures the row has - no upload, no AI picture. [] when the folder is empty."""
    try:
        import powercut_pics
        pics = powercut_pics.choose(row.get("story_id"))
    except Exception as e:
        log("owner's power-cut pictures not read:", str(e)[:120])
        return []
    if not pics:
        return []
    work.mkdir(parents=True, exist_ok=True)
    out = []
    for i, src in enumerate(pics, 1):
        try:
            im = Image.open(src).convert("RGB")
            if im.width < 2160:
                f = 2160 / im.width
                im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)
            dst = work / f"own{i}.jpg"
            im.save(dst, "JPEG", quality=95)
            out.append(dst)
        except Exception as e:
            log("owner's picture left out:", src.name, str(e)[:100])
    if out:
        log("power cut: the owner's pictures:", row.get("story_id"), ", ".join(p.stem for p in pics[:len(out)]))
    return out


def fetch_images(row, work):
    """Trichy 360: ONE picture per reel (the reel makes its scenes from different moves / crops of it)"""
    per = int((CONFIG.get("free_images") or {}).get("pictures_per_reel", 1))
    if is_power_cut(row):      # owner 13 Dec: a power cut shows all of the owner's 5 pictures (poster/powercut_pics.py)
        per = max(per, 5)
        own = owner_cut_files(row, work)
        if own:
            return own
    urls = json.loads(row["images"])[:per]      # owner 30 Oct: 2 per reel
    work.mkdir(parents=True, exist_ok=True)
    if urls and urls[0] == "NOIMAGE":
        return plain_background(work, 1, row)
    out = []
    for i, u in enumerate(urls, 1):
        try:
            r = requests.get(bare_link(u), timeout=120)
            r.raise_for_status()
        except requests.HTTPError as e:      # owner 21 Nov (Coimbatore RN-502: a picture on the old, disabled Cloudinary account blocked the page)
            code = e.response.status_code if e.response is not None else 0
            if code in (401, 403, 404, 410):
                log(f"picture {i} cannot be downloaded ({code}) - left out; the reel is made without it")
                continue
            raise
        raw = work / f"raw{i}"
        raw.write_bytes(r.content)
        im = Image.open(raw).convert("RGB")
        if im.width < 2160:  # upscale small AI images so zooming and cropping stay sharp
            f = 2160 / im.width
            im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)
        # enhance: gentle denoise, local contrast, colour, sharpening (keeps the look natural)
        im = im.filter(ImageFilter.MedianFilter(3)) if im.width * im.height < 6_000_000 else im
        im = ImageOps.autocontrast(im, cutoff=0.4)
        im = ImageEnhance.Contrast(im).enhance(1.06)
        im = ImageEnhance.Color(im).enhance(1.08)
        im = im.filter(ImageFilter.UnsharpMask(radius=2.0, percent=60, threshold=2))
        im = im.filter(ImageFilter.UnsharpMask(radius=0.8, percent=45, threshold=2))
        im.thumbnail((2600, 4000))
        dst = work / f"img{i}.jpg"
        im.save(dst, "JPEG", quality=96, subsampling=0)
        raw.unlink()
        out.append(dst)
    if not out:      # owner 21 Nov: no picture could be downloaded - the designed background, never a blocked page
        log("no picture could be downloaded - the reel is made on the designed background")
        return plain_background(work, 1, row)
    return out


# ---------------------------------------------------------------- rendering
def render_carousel(row, spec, work):
    (work / "spec.json").write_text(json.dumps(spec, ensure_ascii=False))
    raw, final = work / "raw", work / "final"
    cmd = [sys.executable, str(KIT / "render_photo.py"), str(work / "spec.json"), str(work), str(raw)]
    if CONFIG.get("ai_label", True) and row_has_ai_pictures(row):      # owner 16 Dec: the label only on AI pictures
        cmd.append("--ai-label")
    subprocess.run(cmd, check=True)
    subprocess.run([sys.executable, str(KIT / "overlay_logo_v2.py"), str(LOGO), str(raw), str(final)], check=True)
    jpgs = []
    for png in sorted(final.glob("*.png"), key=lambda p: int(re.search(r"slide(\d+)", p.name).group(1))):
        jpg = png.with_suffix(".jpg")
        Image.open(png).convert("RGB").save(jpg, "JPEG", quality=92, optimize=True)
        jpgs.append(jpg)
    if not 2 <= len(jpgs) <= 10:
        raise RuntimeError(f"{row['story_id']}: {len(jpgs)} slides (Instagram allows 2-10)")
    return jpgs


_KEY_FACT = re.compile(r"\d|கைது|வழக்கு|உயிரிழ|பலி|காயம்|மீட்|பறிமுதல்|அபராதம்|சிறை|உத்தரவு|நடவடிக்கை|புகார்|உறுதி|விடுவி|மின்\s*தடை|"
                       r"நேரம்|மணி|தேதி|ரூ\.|லட்சம்|கோடி|ஆயிரம்")


_ONE_LETTER = r"[அ-ஹ](?:[\u0bbe-\u0bcc]|[அ-ஹ]\u0bcd|\u0bcd)?"
_INITIALS = re.compile(r"^\(?(?:" + _ONE_LETTER + r"\.){1,}$")      # 'ஆர்.வி.', 'எம்.எம்.', 'அக்.' - the dot is not a sentence end


# owner 14 Dec (audit: sentences split at "ஜன.", "டிச.", "அக்.", "நெ.", "கம்யூ.", "எஸ்.பி."): a dot after these short forms is not a sentence end
_ABBR = {"ஜன", "பிப்", "ஏப்", "ஆக", "செப்", "அக்", "நவ", "டிச", "நெ", "கம்யூ", "எஸ்", "பி", "டி", "ரூ", "கி.மீ", "திரு", "டாக்", "செல்வி", "திருமதி",
         "மா.கம்யூ", "இ.கம்யூ", "எஸ்.பி", "டி.எஸ்.பி", "ஆர்.டி.ஓ", "டி.ஆர்.ஓ", "ஏ.டி.எஸ்.பி", "எம்.எல்.ஏ", "எம்.பி", "ஐ.ஜி", "டி.ஜி.பி", "கோ", "மு", "செ.மீ"}


def _is_abbr(tok):
    t = tok.lstrip("(\"'“‘").rstrip(".")
    return tok.endswith(".") and (t in _ABBR or t.split(".")[-1] in {"கம்யூ", "எஸ்", "பி"} and len(t) <= 12)


def split_sentences(txt):
    """19 Nov: the sentences of a script. A dot after Tamil initials / short forms (ஆர்.வி. ஜெயக்குமார், 300 எம்.எம். குழாய், கே.கே. நகர்)
    no longer ends the sentence - the voice stopped in the middle of a name and the next card started with the surname."""
    out, cur = [], ""
    for part in re.split(r"(?<=[.!?\u0964])\s+", (txt or "").strip()):
        part = part.strip()
        if not part:
            continue
        cur = f"{cur} {part}" if cur else part
        if _INITIALS.match(cur.split()[-1]) or _is_abbr(cur.split()[-1]):
            continue      # joined with the next part
        out.append(cur)
        cur = ""
    if cur:
        out.append(cur)
    return out


_REL_DAYS = (("நேற்று முன்தினம்", -2), ("நாளை மறுநாள்", 2), ("நேற்றிரவு", -1), ("இன்றிரவு", 0), ("நேற்று", -1), ("இன்று", 0), ("நாளை", 1))      # owner 14 Dec: also நேற்றிரவு / இன்றிரவு
_REL_K = dict(_REL_DAYS)
_REL_RE = re.compile(r"(?<![\u0B80-\u0BFF])(?<!பிறந்த\s)(?<!நினைவு\s)(?:" + "|".join(w.replace(" ", r"\s+") for w, _ in _REL_DAYS) + r")(?![\u0B80-\u0BFF])")      # longest first


# owner 31 Dec (Tirupur RN-1246: 'இன்று (டிசம்பர் 31)' of a report published on 30 Dec went out as 'டிசம்பர் 30ஆம் தேதி (டிசம்பர் 31)'): a day word
# that has its own date beside it is that date, whatever day the report was published
_DAY_PAIR = re.compile(r"(?P<w>" + _REL_RE.pattern + r")[\s,]*(?P<b><b>\s*)?(?P<o>\()?(?:(?P<m>" + "|".join(TAMIL_MONTHS) + r")\s+(?P<d>\d{1,2})(?!\d)"
                       r"(?P<v>\s*-?\s*(?:ஆம்|ம்|ந்)\s*தேதி)?|(?P<d2>\d{1,2})(?P<v2>\s*-?\s*(?:ஆம்|ம்|ந்)\s*தேதி))(?P<c>\))?")


def _pair_day(m, near):
    """(the date beside the day word, how many days the word counts) - None when that date belongs to something else ('இன்று ஜனவரி 20 வரை நீட்டிப்பு')"""
    k = _REL_K[re.sub(r"\s+", " ", m.group("w"))]
    if m.group("m"):
        d = _cut_date(m.group("m"), m.group("d"), near)
    else:
        d = next((x for i in range(16) for x in (near + timedelta(days=k + i), near + timedelta(days=k - i)) if x.day == int(m.group("d2"))), None)
    if not d or (not (m.group("o") and m.group("c")) and abs((d - near).days - k) > 2):
        return None
    return d, k


def _paired_base(row, near):
    """the day the writer counted from, by its own pairs: 'இன்று (டிசம்பர் 31)' and 'நாளை, ஜனவரி 1' = 31 December; None without a pair or when two disagree"""
    got = set()
    for key in ("headline_ta", "reel_script", "caption", "slides_spec"):
        for m in _DAY_PAIR.finditer(str(row.get(key) or "")):
            p = _pair_day(m, near)
            if p:
                got.add(p[0] - timedelta(days=p[1]))
    return got.pop() if len(got) == 1 else None


def day_base(row, cut=False):
    """owner 14 Dec (audit): the day the story's இன்று / நேற்று / நாளை are counted from - the article's PUBLISHED day (a power cut: the filing day,
    its own format), never later than the filing day"""
    filed = (filed_at(row) or datetime.now(IST)).date()
    if cut:
        return filed
    try:
        import freshness
        pub = freshness.pub_date(row.get("published"))
    except Exception:
        pub = None
    base = min(pub, filed) if pub else filed
    own = _paired_base(row, filed)      # owner 31 Dec: published last night, written today with 'இன்று (டிசம்பர் 31)': its other day words count from today too
    return own if own and own <= filed and (own - base).days == 1 else base


def fix_row_days(row):
    """owner 14 Dec (audit 35+ stale day words; Coimbatore RN-1101/1103 said நாளை on the cut day): EVERY text of a story - headline,
    caption, screen lines, voice - gets its day words as dates before posting, not only the power-cut caption"""
    cut = is_power_cut(row)
    base = day_base(row, cut)
    cut_d = cut_day_of(row) if cut else None      # owner 22 Dec: the cut's own date decides நாளை / இன்று (also when written the same day)
    today_ = datetime.now(IST).date()
    def fx(t):
        t = fix_relative_days(t, base, cut=cut)
        return fix_cut_day_words(t, cut_d, today_) if cut_d else t
    for k in ("headline_ta", "reel_script", "caption"):
        if isinstance(row.get(k), str) and row[k]:
            row[k] = fx(row[k])
    try:
        sp = json.loads(row.get("slides_spec") or "{}")
    except Exception:
        return row
    def walk(x, key=""):
        if isinstance(x, str):
            return x if key in ("date", "v", "cat_en", "logo") else fx(x)
        if isinstance(x, list):
            return [walk(i) for i in x]
        if isinstance(x, dict):
            return {k: walk(v, k) for k, v in x.items()}
        return x
    if isinstance(sp, dict) and sp:
        row["slides_spec"] = json.dumps(walk(sp), ensure_ascii=False)
    return row


_CUT_DATE = re.compile(r"\((?P<m>" + "|".join(TAMIL_MONTHS) + r")\s+(?P<d>\d{1,2})\)|(?P<m2>" + "|".join(TAMIL_MONTHS)
                       + r")\s+(?P<d2>\d{1,2})\s*(?:ஆம்\s*தேதி|அன்று|ம்\s*தேதி)")
_CUT_DAY_DATED = re.compile(r"(?<![\u0B80-\u0BFF])(?:நாளை\s+மறுநாள்|நாளை|இன்று)\s*\((?P<m>" + "|".join(TAMIL_MONTHS) + r")\s+(?P<d>\d{1,2})\)"
                            r"|\((?P<m2>" + "|".join(TAMIL_MONTHS) + r")\s+(?P<d2>\d{1,2})\)\s*நாளை\s+மறுநாள்")
_CUT_DAY_BARE = re.compile(r"(?<![\u0B80-\u0BFF])(?:நாளை\s+மறுநாள்|நாளை|இன்று)(?![\u0B80-\u0BFF])")


def _cut_date(mon, day, near):
    """the date of 'MONTH D' nearest to the day `near` (a January cut written in December), None when not a date"""
    try:
        m = TAMIL_MONTHS.index(mon) + 1
        best = [datetime(near.year + k, m, int(day)).date() for k in (-1, 0, 1)]
        return min(best, key=lambda x: abs((x - near).days))
    except (ValueError, TypeError):
        return None


def cut_day_of(row, today=None):
    """owner 22 Dec (audit: Tirupur 21 Dec 10:45 said 'நாளை (டிசம்பர் 21)' on 21 Dec - a paper's 'tomorrow' copied on the cut day): the cut's
    date, from the first dated mention in the headline, then the voice, then the caption. None when no date is written."""
    today = today or datetime.now(IST).date()
    for k in ("headline_ta", "reel_script", "caption"):
        m = _CUT_DATE.search(str(row.get(k) or ""))
        if m:
            return _cut_date(m.group("m") or m.group("m2"), m.group("d") or m.group("d2"), today)
    return None


def fix_cut_day_words(text, cut_d, today):
    """owner 22 Dec: a power cut's day words counted from the POSTING day: 'நாளை (டிசம்பர் 21)' posted on 21 Dec -> 'இன்று (டிசம்பர் 21)',
    and every bare நாளை / இன்று / நாளை மறுநாள் (they all mean the cut day in a power-cut story) -> the right word for cut_d.
    A cut already over or more than 2 days away is left as it is (the freshness checks deal with it)."""
    if not text or not cut_d or not 0 <= (cut_d - today).days <= 2:
        return text
    kept = []
    def dated(m):
        d = _cut_date(m.group("m") or m.group("m2"), m.group("d") or m.group("d2"), today)
        if d is None or not 0 <= (d - today).days <= 2:
            return m.group(0)
        kept.append(cut_day_words(d, today))
        return f"\x01{len(kept) - 1}\x01"
    text = _CUT_DAY_DATED.sub(dated, text)
    text = _CUT_DAY_BARE.sub(lambda m: cut_day_words(cut_d, today, dated=False), text)
    for i, w in enumerate(kept):
        text = text.replace(f"\x01{i}\x01", w)
    return text


def fix_relative_days(text, written, today=None, cut=False):
    """19 Nov: a reel posted on a LATER day than it was written must not say இன்று / நேற்று / நாளை about the writing day (the audit
    found 'நேற்று' in a reel written on 12 Nov and posted on 15 Nov). Those words then become the date ('நவம்பர் 12ஆம் தேதி'),
    which stays right for everyone who watches the reel later. Same day: unchanged.
    owner 11 Dec (power cut day words): for a POWER CUT (cut=True) the word is counted again from the posting day - a 'நாளை' cut posted
    on its own day (after midnight too) says இன்று, never நாளை."""
    today = today or datetime.now(IST).date()
    if not text or not written:
        return text
    pairs = []
    if not cut:      # owner 31 Dec: the date beside the word is the right one; the word stays only while it is true on the posting day
        def pair(m):
            p = _pair_day(m, written)
            if not p:
                return m.group(0)
            if (p[0] - today).days == p[1]:
                pairs.append(m.group(0))
            else:
                whole = m.group("o") and m.group("c")
                date = (f"{m.group('m')} {m.group('d')}{m.group('v') or ''}" if m.group("m") else m.group("d2") + m.group("v2"))
                date += "ஆம் தேதி" if whole and not (m.group("v") or m.group("v2")) and not re.match(r"\s*(?:முதல்|வரை|அன்று)", m.string[m.end():]) else ""
                date += " இரவு" if m.group("w") in ("நேற்றிரவு", "இன்றிரவு") else ""
                pairs.append((m.group("b") or "") + ("" if whole else m.group("o") or "") + date + ("" if whole else m.group("c") or ""))
            return f"\x02{len(pairs) - 1}\x02"
        text = _DAY_PAIR.sub(pair, text)
    def put_back(t):
        for i, phrase in enumerate(pairs):
            t = t.replace(f"\x02{i}\x02", phrase)
        return t
    if today <= written:
        return put_back(text)
    kept = []
    if cut:      # owner 14 Dec: the owner's power-cut headline / voice opening is rebuilt in its own form for the posting day
        text = _CUT_OPENING.sub(lambda m: _cut_opening(m, written, today, kept), text)
    def day_word(m):      # owner 14 Dec: ONE pass - a word just written (நாளை மறுநாள் -> நாளை) is never replaced a second time
        w_ = re.sub(r"\s+", " ", m.group(0))
        d = written + timedelta(days=_REL_K[w_])
        night = " இரவு" if w_ in ("நேற்றிரவு", "இன்றிரவு") else ""      # நேற்றிரவு -> 'டிசம்பர் 13ஆம் தேதி இரவு'
        if cut and d == today:
            return "இன்று" + night
        if cut and d == today + timedelta(days=1):
            return "நாளை" + night
        return f"{TAMIL_MONTHS[d.month - 1]} {d.day}ஆம் தேதி" + night
    text = _REL_RE.sub(day_word, text)
    for i, phrase in enumerate(kept):
        text = text.replace(f"\x00{i}\x00", phrase)
    return put_back(text)


_CUT_M = "|".join(TAMIL_MONTHS)
# owner 14 Dec (power-cut format): "<district> மாவட்டத்தில் நாளை (டிசம்பர் 15) மின்தடை", "... (டிசம்பர் 16) நாளை மறுநாள் மின்தடை",
# "... இன்று (டிசம்பர் 14) மின்தடை", "... டிசம்பர் 18 மின்தடை"; the voice opening "<district> மாவட்டத்தில் நாளை மின்தடை" has no date
_CUT_OPENING = re.compile(r"மாவட்டத்தில்\s+(?:நாளை\s+\((?P<m1>" + _CUT_M + r")\s+(?P<d1>\d{1,2})\)"
                          r"|\((?P<m2>" + _CUT_M + r")\s+(?P<d2>\d{1,2})\)\s+நாளை\s+மறுநாள்"
                          r"|இன்று\s+\((?P<m3>" + _CUT_M + r")\s+(?P<d3>\d{1,2})\)"
                          r"|(?P<w>நாளை\s+மறுநாள்|நாளை|இன்று))\s+மின்தடை")


def cut_day_words(d, today, dated=True):
    """owner 14 Dec: the words between 'மாவட்டத்தில்' and 'மின்தடை' for a cut on day d, seen on day today - with its date in brackets
    (headline) or without it (the voice opening); a later day (or a day already over) is the plain date"""
    date = f"{TAMIL_MONTHS[d.month - 1]} {d.day}"
    gap = (d - today).days
    if gap == 0:
        return f"இன்று ({date})" if dated else "இன்று"
    if gap == 1:
        return f"நாளை ({date})" if dated else "நாளை"
    if gap == 2:
        return f"({date}) நாளை மறுநாள்" if dated else "நாளை மறுநாள்"
    return date


def _cut_opening(m, written, today, kept):
    mon = m.group("m1") or m.group("m2") or m.group("m3")
    if mon:
        day = int(m.group("d1") or m.group("d2") or m.group("d3"))
        year = written.year + (1 if TAMIL_MONTHS.index(mon) + 1 < written.month else 0)      # a January cut written in December
        try:
            d = datetime(year, TAMIL_MONTHS.index(mon) + 1, day).date()
        except ValueError:
            return m.group(0)
        words = cut_day_words(d, today)
    else:
        w = re.sub(r"\s+", " ", m.group("w"))
        d = written + timedelta(days={"இன்று": 0, "நாளை": 1, "நாளை மறுநாள்": 2}[w])
        words = cut_day_words(d, today, dated=False)
    kept.append(f"மாவட்டத்தில் {words} மின்தடை")
    return f"\x00{len(kept) - 1}\x00"


# 19 Nov: a sentence that only says the news caused a stir carries no fact - it is not read (the writer's rules already forbid it)
FILLER_ONLY = re.compile(r"^(?:இந்த(?:ச்)?|இச்)\s*சம்பவ[ம்த்][^.]*?(?:பரபரப்ப|அதிர்ச்சி|சோகத்த)[^.]*\.?$")


def shorten_script_detail(txt, ratio):
    """owner 2 Nov (review): a reel over 90 s loses the LEAST informative sentences first (no number, no outcome, no time/place fact),
    never the first one (the one-line story); returns (script, dropped sentences in story order)"""
    sents = [s.strip() for s in re.split(r"(?<=[.!?\u0964])\s+", (txt or "").strip()) if s.strip()]
    follow = [s for s in sents[-1:] if "பின்தொடரு" in s or "Follow" in s]
    body = sents[:-1] if follow else sents
    if len(body) <= 2:
        return txt, []
    budget = sum(len(s) for s in body) * max(0.3, min(ratio, 0.95))
    order = sorted(range(1, len(body)), key=lambda i: (len(_KEY_FACT.findall(body[i])) > 0, len(_KEY_FACT.findall(body[i])), i))
    drop, total = set(), sum(len(s) for s in body)
    for i in order:
        if total <= budget or len(body) - len(drop) <= 2:
            break
        drop.add(i)
        total -= len(body[i])
    if not drop:
        drop.add(order[0])
    keep = [s for i, s in enumerate(body) if i not in drop]
    return " ".join(keep + follow), [body[i] for i in sorted(drop)]


def add_to_caption(caption, sentences):
    """the sentences a long reel could not say go into the caption (before the hashtags) unless the caption already tells them"""
    cap = caption or ""
    def stems(t):
        return {w[:4] for w in re.findall(r"[\u0B80-\u0BFF]{4,}", t)}
    have = stems(cap)
    extra = [x for x in sentences if stems(x) and len(stems(x) - have) / len(stems(x)) > 0.5]
    if not extra:
        return cap
    i = cap.find("\n#")
    add = "\n" + "\n".join(extra)
    return (cap[:i] + add + cap[i:]) if i >= 0 else cap + add


def shorten_script(txt, ratio):
    """owner 28 Oct: a reel longer than 90 s is shortened, never skipped. Keeps the first sentence (the one-line story),
    then the next sentences in order while they fit in ratio x the original length; the follow line stays last.
    Always keeps at least 2 news sentences (+ the follow line), so reel_spec still has its 3 sentences."""
    sents = split_sentences(txt)
    follow = [s for s in sents[-1:] if "பின்தொடரு" in s or "Follow" in s]
    body = sents[:-1] if follow else sents
    if len(body) <= 2:
        return txt
    budget = sum(len(s) for s in body) * max(0.3, min(ratio, 0.95))
    keep, used = [], 0
    for i, s in enumerate(body):
        if i >= 2 and used + len(s) > budget:
            continue
        keep.append(s)
        used += len(s)
    if len(keep) == len(body):      # nothing could be dropped by the budget: drop the last news sentence
        keep = keep[:-1]
    return " ".join(keep + follow)


_CONTACT_W = re.compile(r"தொடர்புக்கு|தொடர்பு\s*கொள்ளவும்|தொடர்பு|தகவலுக்கு|அழைக்கவும்|அழைக்க|எண்ணில்|எண்கள்|எண்|தொலைபேசி|செல்போன்|மொபைல்|போன்|புகார்|உதவி|ஹெல்ப்லைன்|மற்றும்|அல்லது")


def _phone_only(s):
    s = str(s or "")
    if len(re.sub(r"\D", "", s)) < 6:
        return False
    return not re.search(r"[\u0B80-\u0BFF]{3,}", _CONTACT_W.sub(" ", s))


# owner 24 Dec: every reel ends the same way - only "Follow <page> Three Sixty for more local news." is spoken after the news; a share
# request stays in the caption and on the end card, it is never read out (also in scripts written before this rule)
SPOKEN_SHARE = re.compile(r"\s*(?:உங்கள்\s+ஊரா\s*[?,.]?\s*(?:ஷேர்\s+பண்ணுங்க(?:ள்)?)?|ஷேர்\s+பண்ணுங்க(?:ள்)?|உங்கள்\s+பகுதி\s+குடும்பத்தினர்,?\s+நண்பர்களுக்கு\s+இந்த\s+தகவலை\s+ஷேர்\s+செய்யுங்கள்)\s*[.!?]*\s*")


def paper_name(row):
    """the paper this news is based on, for the end card and the first comment"""
    import sourcelink
    link = str(row.get("source") or "").strip()
    return ", ".join(source_names(row)) or (sourcelink.site_name(link) if link.startswith("http") else "")


def reel_spec(row, spec, images):
    txt = (row.get("reel_script") or "").strip()
    sentences = split_sentences(txt)
    _ph = [s for s in sentences if _phone_only(s)]      # owner 14 Dec: a sentence that is only a phone number is never read out
    if _ph and len(sentences) - len(_ph) >= 3:
        sentences = [s for s in sentences if s not in _ph]
    if len(sentences) > 4:
        sentences = [s for s in sentences if not FILLER_ONLY.match(s)]
    if len(sentences) < 3:
        raise RuntimeError(f"{row['story_id']}: reel script needs at least 3 sentences")
    sentences = [s for s in sentences if not SPOKEN_SHARE.fullmatch(s)]
    # every reel ends with the same follow line (spoken in English by the system)
    STD = FOLLOW_LINE
    if "பின்தொடரு" in sentences[-1] or "Follow" in sentences[-1]:
        sentences = sentences[:-1]
    sentences.append(STD)
    body, last = sentences[:-1], sentences[-1]
    # an on-screen fact is shown ONLY while the sentence it matches is spoken (matched by shared word stems);
    # the old code cycled slide lines in order, so the chip often showed a different fact than the voice said.
    def _stems(t):
        return {w[:4] for w in re.findall(r"[\u0B80-\u0BFF]{4,}", re.sub(r"<[^>]+>", "", t))}
    pool = [re.sub(r"<[^>]+>", "", ln) for sl in spec.get("slides", []) for ln in sl.get("lines", [])]
    used, sents = set(), []
    for i, sent in enumerate(body):
        best, bs = "", 1
        st = _stems(sent)
        for j, ln in enumerate(pool):
            sc = len(st & _stems(ln))
            if j not in used and sc > bs and len(ln) <= (60 if CONFIG.get("reel_design") == "v4" else 48) and not re.search(r"(க்|ச்|த்|ப்)$", ln.strip(" .,;:")):
                best, bs, bj = ln, sc, j
        if best and i >= 1:
            used.add(bj)
        sents.append({"say": sent, "caption": sent, "fact": best if i >= 1 else ""})
    hook = [(spec.get("hl1") or "").strip(), (spec.get("hl2") or "").strip()]
    written = day_base(row, is_power_cut(row))      # 19 Nov: இன்று / நேற்று / நாளை as dates when posted on a later day (owner 14 Dec: from the article's published day)
    for s in sents:
        for k in ("say", "caption", "fact"):
            s[k] = fix_relative_days(s[k], written, cut=is_power_cut(row))
    hook = [fix_relative_days(h, written, cut=is_power_cut(row)) for h in hook]
    return {"v": 3, "story": row["story_id"], "date": spec["date"], "cat": (spec.get("cat") or "").strip(),
            "location": (spec.get("loc") or "திருச்சி")[:60], "voice": "male", "hook": hook,
            "mini": fix_relative_days((row.get("headline_ta") or "").strip(), written, cut=is_power_cut(row)), "source": source_credit(row)[0], "source_full": source_credit(row)[1],
            "kind": comment_kind(row)["kind"], "dm_box": end_card(row), "mourn": mourns(row),      # owner 26 Dec: the end card (reel/reel4.py)
            "source_url": str(row.get("source") or "").strip(),      # owner 14 Dec: reel/source360.py names the paper of any source site
            "images": [str(p) for p in images], "sentences": sents, "outro": {"say": last}, "link_card": end_card(row) and link_ask(row),      # owner 31 Dec: shown, never spoken
            "link_paper": paper_name(row),
            "scenes": [{"caption": x["caption"]} for x in sents] + [{"caption": last}]}


def render_reel(row, spec, images, work, voice_file=None):
    rs = reel_spec(row, spec, images)
    rs["ai_pics"] = ai_pictures(row, images)
    if CONFIG.get("reel_source_label") is False:      # owner 13 Dec: no paper's name on the video (the caption keeps the 📰 Source line)
        rs["source"] = rs["source_full"] = ""      # owner 11 Dec: the small "AI Illustration" label (reel/reel4.py) on AI pictures only
    (work / "reel.json").write_text(json.dumps(rs, ensure_ascii=False))
    env = dict(os.environ)
    if voice_file:
        env["VOICE_FILE"] = str(voice_file)
    try:      # owner 13 Dec: the news music's mood (from the news) and its track (by the news id)
        sys.path.insert(0, str(REEL))
        import newsmusic
        env.setdefault("REEL_MUSIC_MOOD", newsmusic.mood_for(" ".join(str(x or "") for x in (
            row.get("category"), spec.get("cat"), row.get("headline_ta"), spec.get("hl1"), spec.get("hl2"), row.get("reel_script")))))
        env.setdefault("REEL_MUSIC_ID", str(row.get("story_id") or ""))
    except Exception as e:
        log("music mood not set:", str(e)[:120])
    if PROMO_NOW:      # owner 20 Nov: the approved sponsor ad (reel/promo360.py: bottom, during the news only)
        try:
            import promo
            pj = work / "promo.json"
            pj.write_text(json.dumps(promo.reel_promo(PROMO_NOW, work), ensure_ascii=False), encoding="utf-8")
            env["PROMO_JSON"] = str(pj)
        except Exception as e:
            log("promotion not added to the reel:", str(e)[:150])
    mp4 = work / f"{row['story_id']}_reel.mp4"
    design = "reel4.py" if CONFIG.get("reel_design") == "v4" else "reel3.py"      # v4: full-detail design (safe zone, 5W cards, summary, send CTA)
    subprocess.run([sys.executable, str(REEL / design), str(work / "reel.json"), str(mp4), PAGE], check=True, env=env)
    if CONFIG.get("map_intro"):      # owner 28 Nov (Trichy only): the first 2.6 s zoom the district map to the news town (poster/mapintro.py)
        import mapintro
        mapintro.apply(mp4, spec.get("loc") or "", row.get("headline_ta") or "", work, log)
    global LAST_REEL_META
    try:      # owner 26 Nov (views test): voice / seconds / words of this reel, saved with the post by record_posted
        LAST_REEL_META = dict(json.loads(mp4.with_suffix(".meta.json").read_text()), story=row.get("story_id"))
    except Exception:
        LAST_REEL_META = {}
    return mp4


# ---------------------------------------------------------------- hosting + Instagram
def upload(path, kind):
    """owner 24 Nov: a picture Cloudinary refuses is kept in the page's GitHub repository (githost); a video raises as before -
    publish_reel then sends the reel directly to Instagram, and the GitHub link is only the last resort"""
    if kind == "video":
        import r2host      # owner 25 Nov: Cloudflare R2 first; Cloudinary only when R2 is not set up or refuses
        import githost
        if r2host.enabled() and not r2host.full_today():      # owner 14 Dec: R2 full today - not listed again before every reel
            try:
                return r2host.put_file(path, "video")
            except Exception as e:
                log("Cloudflare R2 refused the reel - trying Cloudinary:", str(e)[:160])
        why = githost.cloudinary_skip(log)      # owner 14 Dec: Cloudinary at 100 % of its credits is skipped (publish_reel goes on)
        if why:
            raise RuntimeError(f"Cloudinary skipped today: {why}")
        try:
            return upload_cloudinary(path, kind)
        except Exception as e:
            githost.cloudinary_refused(e)
            raise
    import githost
    return githost.fallback(lambda: upload_cloudinary(path, kind), path, "image", log=log)


def upload_cloudinary(path, kind):
    url = f"https://api.cloudinary.com/v1_1/{CLOUD}/{'video' if kind == 'video' else 'image'}/upload"
    with open(path, "rb") as f:
        r = requests.post(url, data={"upload_preset": PRESET, "folder": "trichy360"}, files={"file": f}, timeout=600)
    r.raise_for_status()
    link = r.json()["secure_url"]
    if kind == "video":
        localmedia.remember(link, path)      # owner 21 Nov: Facebook gets the file, not the link
    return link


localmedia.set_uploader(lambda path, kind: upload(path, kind))      # owner 21 Nov: Cloudinary only when a file could not go directly


def cache_key(row, spec, caption):
    import hashlib
    raw = json.dumps([row.get("reel_script"), row.get("slides_spec"), caption, row.get("images"), spec.get("date"), row.get("post_to")]
                     + ["reel-r7"], ensure_ascii=False)      # r7 (20 Nov 19:10 IST): reels made in reel3 while config reel_design was overwritten are made again      # r6 (13 Nov 23:10): waiting premium-look reels are made again in the Namakkal design      # r2 (27 Oct): reels built before the <b>-tag fix are made again
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def cache_path(sid, page=None):
    page = page or PAGE
    return CACHE / (f"{sid}.json" if page == "trichy" else f"{sid}_{page}.json")


def load_cache(sid, key):
    try:
        d = json.loads(cache_path(sid).read_text(encoding="utf-8"))
        if d.get("key") == key and d.get("reel") and (d.get("carousel") or d.get("reel_only")):
            if not links_alive(d):
                log("prebuilt files were removed from Cloudinary (clean-up) - made and uploaded again")
                return None
            return d
    except Exception:
        pass
    return None


def links_alive(media):
    """owner 12 Nov: poster/cloudclean.py deletes old Cloudinary files; a cached link that is gone (404) means: upload again.
    A network error is not proof of a deleted file, so the cache is still used then."""
    urls = [media.get("reel"), media.get("cover"), media.get("story")] + list(media.get("carousel") or [])
    for u in [u for u in urls if u]:
        try:
            if requests.head(u, timeout=20, allow_redirects=True).status_code in (404, 410):
                return False
        except Exception:
            pass
    return True


def save_cache(sid, key, media, checks):
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        extra = {"variant": LAST_REEL_META} if LAST_REEL_META and LAST_REEL_META.get("story") == sid else {}      # owner 27 Nov: a prebuilt reel keeps its voice / design for the views test
        cache_path(sid).write_text(json.dumps(dict(media, key=key, checks=checks, reel_only=not media.get("carousel"), **extra), ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        log("cache not saved:", e)


VIA_FB = [False]      # owner 21 Nov: True while a reel / story goes to Instagram as a FILE (Instagram API with Facebook login)
LAST_CONTAINER = {}      # owner 21 Nov: the last container Instagram made - a file upload's address ("uri") comes with it


def ig_url(path):
    if VIA_FB[0]:
        return f"{igdirect.facebook.GRAPH}/{igdirect.facebook.VER}/{path}"
    return f"{IG_HOST}/{IG_VER + '/' if IG_VER else ''}{path}"


def ig(method, path, token, **params):
    guard.check("")      # owner 31 Dec: after an account error not one more call, also not in this run
    params["access_token"] = token
    r = requests.request(method, ig_url(path), params=params if method == "GET" else None,
                         data=params if method == "POST" else None, timeout=120)
    try:
        data = r.json()
    except ValueError:
        r.raise_for_status()
        raise
    if r.status_code >= 400 or "error" in data:
        guard.saw(PAGE, data.get("error", data))
        raise RuntimeError(safeerr.clean(f"Instagram {path}: {data.get('error', data)}"))
    return data


def wait_ready(cid, token, minutes=10):
    end = time.time() + minutes * 60
    while time.time() < end:
        st = ig("GET", cid, token, fields="status_code,status").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram container {cid} {st}")
        time.sleep(10)
    raise RuntimeError(f"Instagram container {cid} not ready after {minutes} min")


def ig_account(token):
    me = ig("GET", "me", token, fields="user_id,username")
    return me.get("user_id") or me.get("id"), me.get("username")


PROMO_NOW = None      # owner 20 Nov: the approved promotion whose ad goes on the reel being made (poster/promo.py)
LOC_ID = ""   # Instagram location (place) id for the story being posted; set in run_story


def verified_locations():
    """location ids the ig-probe workflow found valid (poster/probe/locations_ok.json); none until it has run - then no location is tried
    (Namakkal 30-31 Oct: 30 of 30 tries refused with old Instagram explore ids)"""
    try:
        return {str(x) for x in json.loads((Path(__file__).resolve().parent / "probe" / "locations_ok.json").read_text())}
    except Exception:
        return set()


def pick_location(row, spec):
    """Instagram place id from config.json "locations" (keyword -> id).
    The place named FIRST in the Tamil headline wins, then the English headline, then the story's location fields;
    the district-wide 'trichy' tags are used only when no town, temple or hill is named.
    Trichy 360: config.json has no location ids yet, so this returns ''. 31 Oct: an id is used only after the ig-probe check accepted it."""
    ok = verified_locations()
    locs = {k: v for k, v in (CONFIG.get("locations") or {}).items() if str(v).strip() in ok}
    generic = {"trichy", "திருச்சி"}
    fields = [row.get("headline_ta", ""), row.get("headline_en", ""), spec.get("loc", ""), row.get("location", "")]
    for specific_only in (True, False):
        for f in fields:
            low = (f or "").lower()
            best = None
            for key, pid in locs.items():
                if key == "default" or not str(pid).strip().isdigit():
                    continue
                if specific_only and key in generic:
                    continue
                i = low.find(key.lower())
                if i >= 0 and (best is None or (i, -len(key)) < best[0]):
                    best = ((i, -len(key)), str(pid).strip())
            if best:
                return best[1]
    d = str(locs.get("default", "")).strip()
    return d if d.isdigit() else ""


COLLAB = ""      # page invited as collaborator for the story being posted (set in run_story_page)


def collab_user():
    """the account invited as collaborator: none for Trichy 360 (config.json collab_username is empty, collab_page() is always '')"""
    return CONFIG.get("collab_username", "")


def label_refused(e):
    """owner 8 Dec: Meta refused a parameter (error 100 / 'Invalid parameter' / names is_ai_generated) - only then the same post is
    sent once more without the AI label; every other error is handled exactly as before (never a second try)"""
    low = str(e).lower()
    return "is_ai_generated" in low or "invalid parameter" in low or "(#100)" in low or "'code': 100" in low or '"code": 100' in low


AI_LABEL_REFUSED = [False]


def ai_label_on():
    """owner 8 Dec: every automatic Instagram / Facebook post carries Meta's "AI info" label (the pictures are AI-made), set at posting
    time only - config.json "meta_ai_label": false switches it off. ("ai_label" is the older, separate switch for the visible AI line in
    the caption / stamp on the picture - the owner keeps that one off.)"""
    return bool(CONFIG.get("meta_ai_label", True)) and not AI_LABEL_REFUSED[0]


def with_ai_label(params):
    """the post's container with the AI label (Instagram API is_ai_generated; never on carousel children or stories)"""
    p = dict(params)
    if ai_label_on() and p.get("media_type") != "STORIES" and not p.get("is_carousel_item"):
        p["is_ai_generated"] = "true"
    return p


def create_with_collab(uid, token, params, collab):
    """Create the media container with the location tag and the collaborator invite; if either is refused, retry without it (and say so)."""
    params = with_ai_label(params)
    base = dict(params)
    if LOC_ID:
        base["location_id"] = LOC_ID

    def attempt(extra, p):
        try:
            try:
                r = ig("POST", f"{uid}/media", token, **extra, **p)
            except RuntimeError as e:
                if CONFIG.get("ai_label_must", True) or not p.get("is_ai_generated") or ig_limit_kind(e) or not label_refused(e):
                    raise      # owner 31 Dec: a post never goes out without Instagram's AI label
                p.pop("is_ai_generated", None)      # owner 8 Dec: the label never stops a post - the same post once more without it
                r = ig("POST", f"{uid}/media", token, **extra, **p)
                AI_LABEL_REFUSED[0] = True      # it worked without the label: no label for the rest of this run
                log("Instagram refused the AI label - posted without it:", str(e)[:200])
            LAST_CONTAINER.clear()
            LAST_CONTAINER.update(r)
            return r["id"]
        except RuntimeError as e:
            if ig_limit_kind(e) or is_transient(e):      # owner 21 Nov: a limit is never tried again at once without the collaborator / location; owner 31 Dec: a temporary error neither (it waits 15 minutes)
                raise IgLimit(str(e)) from None
            raise

    for use_loc in ([True, False] if LOC_ID else [False]):
        p = dict(base) if use_loc else dict(params)
        if collab and collab_user():
            try:
                return attempt(dict(collaborators=json.dumps([collab_user()])), p), True, ("" if use_loc or not LOC_ID else "location refused")
            except RuntimeError as e:
                log("container refused with collaborator" + (" + location" if use_loc and LOC_ID else "") + ":", e)
                try:
                    return attempt({}, p), False, str(e)[:300]
                except RuntimeError as e2:
                    log("container refused:", e2)
                    if not (use_loc and LOC_ID):
                        raise
                    continue
        try:
            return attempt({}, p), False, ""
        except RuntimeError as e:
            log("container refused:", e)
            if not (use_loc and LOC_ID):
                raise
    raise RuntimeError("could not create the media container")


def publish_photo(token, url, caption, collab):
    """owner 28 Nov: ONE picture as a normal Instagram post (the backend's "Post" format: one poster)"""
    uid, _ = ig_account(token)
    cid, collab_ok, why = create_with_collab(uid, token, dict(image_url=url, caption=caption), collab)
    wait_ready(cid, token, 5)
    mid = ig("POST", f"{uid}/media_publish", token, creation_id=cid)["id"]
    return mid, ig("GET", mid, token, fields="permalink").get("permalink", ""), collab_ok, why


def publish_carousel(token, urls, caption, collab, alt=""):
    if len(urls) == 1:      # owner 28 Nov: one picture is a normal post (Instagram's carousel needs 2-10)
        return publish_photo(token, urls[0], caption, collab)
    uid, _ = ig_account(token)

    def kid(u, i):
        # alt text helps Instagram understand the picture (search / accessibility); dropped if the API refuses it
        if alt:
            try:
                return ig("POST", f"{uid}/media", token, image_url=u, is_carousel_item="true", alt_text=f"{alt} - slide {i}")["id"]
            except Exception as e:
                if ig_limit_kind(e) or is_transient(e):      # owner 31 Dec: never a second try at once
                    raise
                log("alt text refused, posting without it:", e)
        return ig("POST", f"{uid}/media", token, image_url=u, is_carousel_item="true")["id"]
    kids = [kid(u, i) for i, u in enumerate(urls, 1)]
    for k in kids:
        wait_ready(k, token, 5)
    cid, collab_ok, why = create_with_collab(uid, token, dict(media_type="CAROUSEL", children=",".join(kids), caption=caption), collab)
    wait_ready(cid, token, 5)
    mid = ig("POST", f"{uid}/media_publish", token, creation_id=cid)["id"]
    return mid, ig("GET", mid, token, fields="permalink").get("permalink", ""), collab_ok, why


class IgLimit(Exception):
    """owner 21 Nov: Instagram refused because of a limit - never tried again at once in another way (without the cover / collaborator)"""


def _ig_direct(d, prm, path, collab, page=None):
    """owner 21 Nov: the reel / story goes to Instagram as a FILE - the container is made with upload_type=resumable on the Instagram
    API with Facebook login (the only way Meta allows a file; the Instagram login said "video_url is required"), the file is sent to
    rupload.facebook.com and Instagram processes it. No Cloudinary. Raises on any problem before publishing (the caller uses the link)."""
    ig_id, tok = d
    p = {k: v for k, v in prm.items() if k not in ("video_url", "cover_url")}
    p["upload_type"] = "resumable"
    try:
        VIA_FB[0] = True
        try:
            cid, collab_ok, why = create_with_collab(ig_id, tok, p, collab)
        finally:
            VIA_FB[0] = False
        uri = str(LAST_CONTAINER.get("uri") or "") if str(LAST_CONTAINER.get("id")) == str(cid) else ""
        localmedia.send(uri if uri.startswith("https://rupload.facebook.com/") else igdirect.upload_url(cid), tok, path)
        VIA_FB[0] = True
        try:
            wait_ready(cid, tok, 15)
        finally:
            VIA_FB[0] = False
    except Exception as e:
        if igdirect.is_permission_error(e) and not ig_limit_kind(e):
            igdirect.off(page or PAGE, e)
        raise
    return cid, collab_ok, why


def _publish_direct(d, cid, link=True):
    """publish a container made by _ig_direct (graph.facebook.com); (media id, permalink)"""
    VIA_FB[0] = True
    try:
        mid = ig("POST", f"{d[0]}/media_publish", d[1], creation_id=cid)["id"]
        url = ""
        if link:
            try:
                url = ig("GET", mid, d[1], fields="permalink").get("permalink", "")
            except Exception:
                url = ""
    finally:
        VIA_FB[0] = False
    return mid, url


COVER_AT_MS = 900      # owner 21 Nov: a file has no cover link - Instagram takes the cover frame at 0.9 s (reel4.py's cover moment)


def publish_reel(token, video_url, caption, collab, cover_url=""):
    uid, _ = ig_account(token)
    prm = dict(media_type="REELS", caption=caption, share_to_feed="true")
    path = localmedia.get(video_url)      # this job's own file; None for a reel made in an earlier run (it goes by its link)
    d = igdirect.ready(PAGE, uid) if path else None
    if d:      # owner 21 Nov: the file goes straight to Instagram - no Cloudinary
        cid = None
        try:
            cid, collab_ok, why = _ig_direct(d, dict(prm, thumb_offset=str(COVER_AT_MS)), path, collab)
        except Exception as e:
            if ig_limit_kind(e) or is_transient(e):
                raise      # owner 21 Nov: a limit waits - never a second try by the link at once; owner 31 Dec: a temporary error too (15 minutes)
            import errnote
            if errnote.strict():      # owner 26 Nov: no second try at once - the next try (after 10 min) goes by the link
                igdirect.off(PAGE, e)
                raise
            log("direct upload not used - posting with the link as before:", str(e)[:200])
        if cid:      # the file is on Instagram: publish it; from here on NO fallback (a reel is never posted twice)
            mid, link = _publish_direct(d, cid)
            log("reel sent as a file (direct upload, no Cloudinary)")
            igdirect.worked(PAGE)
            return mid, link, collab_ok, why
    try:
        vurl = localmedia.hosted(video_url, "video")
    except Exception as e:      # owner 24 Nov: Cloudinary refused the reel (credits used up / disabled) - never stop posting
        if not path or ig_limit_kind(e):
            raise
        log("Cloudinary refused the reel - sending the file directly to Instagram (fresh check):", str(e)[:200])
        d = igdirect.ready(PAGE, uid, fresh=True)
        import githost
        if d:
            cid = None
            try:
                cid, collab_ok, why = _ig_direct(d, dict(prm, thumb_offset=str(COVER_AT_MS)), path, collab)
            except Exception as e2:      # owner 14 Dec: a second ProcessingFailedError used to end the reel here - the GitHub link was never tried
                if ig_limit_kind(e2) or is_transient(e2) or not githost.enabled():
                    raise
                log("direct upload refused again - the GitHub link is tried:", str(e2)[:160])
            if cid:      # the file is on Instagram: publish it; from here on NO fallback (a reel is never posted twice)
                mid, link = _publish_direct(d, cid)
                log("reel sent as a file (direct upload, Cloudinary not needed)")
                igdirect.worked(PAGE)
                return mid, link, collab_ok, why
        if not githost.enabled():
            raise
        vurl = githost.host_file(path, "video")
        log("direct upload not possible either - the reel goes by its GitHub link (last resort)")
    prm = dict(media_type="REELS", video_url=vurl, caption=caption, share_to_feed="true")
    nocover = CACHE / f"_nocover_{PAGE}.json"
    try:
        if cover_url and datetime.fromisoformat(json.loads(nocover.read_text())["until"]) > datetime.now(timezone.utc):
            cover_url = ""      # owner 26 Nov: Instagram refused the cover in the last hours - Instagram picks a frame
    except Exception:
        pass
    if cover_url:
        try:
            prm["cover_url"] = localmedia.hosted(cover_url, "image")   # chosen cover photo (sharp frame with the hook headline)
        except Exception as e:
            log("cover not uploaded - Instagram picks a frame:", str(e)[:120])
    try:
        cid, collab_ok, why = create_with_collab(uid, token, prm, collab)
    except RuntimeError as e:
        if not prm.get("cover_url"):
            raise
        import errnote
        if errnote.strict():      # owner 26 Nov: no second try at once - the next try (after 10 min) is made without the cover
            try:
                CACHE.mkdir(parents=True, exist_ok=True)
                nocover.write_text(json.dumps({"until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(timespec="seconds"), "why": str(e)[:200]}))
            except Exception:
                pass
            raise
        log("reel refused with the cover, posting with Instagram's own cover:", e)
        prm.pop("cover_url", None)
        cid, collab_ok, why = create_with_collab(uid, token, prm, collab)
    wait_ready(cid, token, 15)
    mid = ig("POST", f"{uid}/media_publish", token, creation_id=cid)["id"]
    return mid, ig("GET", mid, token, fields="permalink").get("permalink", ""), collab_ok, why


# owner 19 Nov: viewers called some news fake and families were hurt - the page's OWN first comment on every news post gives the source
# (paper + article link) and the news date, a line for its kind of news (owner 19 Nov: every category has its own line) and that a
# correction / objection can come by DM. Made automatically from each news (no owner approval); it never asks people to comment.
# No source -> no comment (never guessed).
_TA = "஀-௿"
# someone died (Tamil headline only - English headlines add words such as "murders" to political statements)
_DEATH_TA = re.compile(rf"உயிரிழ(?!ப்பு?(?:களை|களைத்|கள்|ை|ைத்)?\s*(?:தடு|குறை))|உயிர்\s*இழ|உயிர்ப்?\s*பலி|(?<!திருப்)பலியா|(?<!திருப்)பலி(?![{_TA}])|மரண|இறந்த|இறப்பு|காலமான|மறைவால்|மறைவுக்கு|மறைந்தார்|சடல|"
                       r"தற்கொலை|சாவு|மூளைச்சாவு|கொலை(?!\s*(?:மிரட்ட|முயற்சி|வெறி))|உடல்\s*(?:(?:கிணற்றில்|ஆற்றில்|குளத்தில்|ஏரியில்|கால்வாயில்|காவிரியில்|அணையில்|புதரில்|வீட்டில்)\s*)?(?:மிதந்த|மீட்பு|கண்டெடுப்பு|கண்டுபிடிப்பு)")
# an accident - counted only when people are in it (a shop fire with only goods burnt is not); "frequent accidents" on a road is a civic story
_ACCIDENT_TA = re.compile(r"(?<!அடிக்கடி )விபத்தில்|விபத்துக்குள்ளா|(?<!அடிக்கடி )விபத்து\s*(?:[:;,!|\-–—]|$)|(?<!பிரதமர் )(?<!நரேந்திர )மோதி(?!ர)|"
                          r"மோதல்|கவிழ்ந்|(?:கடைக்குள்|வீட்டுக்குள்|பள்ளத்தில்|கால்வாயில்|குளத்தில்)\s*பாய்ந்த|தவறி\s*விழு|மின்சாரம்\s*தாக்கி|"
                          r"வெடித்து|வெடி\s*விபத்து|தீப்பிடித்து|தீக்காய|"
                          r"(?:கிணற்றில்|தொட்டியில்|குளத்தில்|ஆற்றில்|கால்வாயில்|பள்ளத்தில்|குண்டத்தில்|மாடியிலிருந்து|மாடியில்\s*இருந்து)\s*(?:தவறி\s*)?விழு")
_INJURY = re.compile(r"காய|பலி|உயிர்|சிகிச்சை|மருத்துவமனை")
_ANIMAL = re.compile(rf"யானை|சிறுத்தை|புலி(?![{_TA}])|கரடி(?![{_TA}])|கரடிகள்|மாடு|பசு(?![{_TA}])|பசுக்கள்|எருமை|ஆடு(?![{_TA}])|ஆடுகள்|"
                     rf"நாய்|மயில்(?![{_TA}])|மயில்கள்|மான்(?![{_TA}])|மான்கள்|காட்டெருமை|குரங்கு(?![{_TA}])|குரங்குகள்|கால்நடை")
_PERSON = re.compile(rf"பேர்|நபர்|மாணவ|பெண்|ஆண்(?![{_TA}])|சிறுவன்|சிறுவர்|சிறுமி|முதியவர்|மூதாட்டி|இளைஞர்|வாலிபர்|குழந்தை|கணவ|மனைவி|"
                     r"தொழிலாளி|தொழிலாளர்|விவசாயி|டிரைவர்|ஓட்டுநர்|பயணி|தாய்|தந்தை|மகன்|மகள்|போலீஸ்|காவலர்|ஊழியர்|ஆசிரியர்|தொழிலதிபர்")
# someone arrested / booked / accused / in a court case (a missing-person report is not)
_ACCUSED_TA = re.compile(r"கைது|பிடிபட்டனர்|பிடிபட்டார்|பிடிபட்டான்|வழக்கு|குற்றம்\s*சாட்ட|குற்றஞ்சாட்ட|போக்சோ|சஸ்பெண்ட்|பணியிடை\s*நீக்க|சிறையில்|சிறைக்கு|ஜாமீன்|"
                         r"மோசடி|லஞ்ச|தலைமறைவ|குண்டர்\s*(?:தடுப்பு|சட்ட)")
_ACCUSED_EN = re.compile(r"\b(?:arrest(?:ed|s)?|booked\s+(?:for|under|on)|held\s+(?:for|with)|accused|pocso|jailed|nabbed|detained|absconding)\b",
                         re.I)
_CONVICTED = re.compile(r"\d+\s*(?:ஆண்டு|ஆண்டுகள்|மாதம்|மாத)\s*(?:கடுங்காவல்\s*)?(?:சிறை|தண்டனை)|ஆயுள்\s*(?:சிறை|தண்டனை)|மரண\s*தண்டனை|"
                        r"தண்டனை\s*விதி|(?:நீதிமன்ற|நீதிபதி|கோர்ட்)(?:[^.\n]|\.(?=\d)){0,120}அபராதம்\s*விதி|அபராதம்\s*விதி[^.\n]{0,60}(?:நீதிமன்ற|நீதிபதி|கோர்ட்)|\b(?:convicted|sentenced|life\s+imprisonment)\b", re.I)
_SEXUAL = re.compile(r"பாலியல்|போக்சோ|பலாத்கார|\b(?:pocso|sexual(?:ly)?|rape[ds]?|molest(?:ed|ation)?)\b", re.I)
_POLITICS_TA = re.compile(r"திமுக|அதிமுக|தவெக|பாஜக|காங்கிரஸ்|பாமக|நாதக|விசிக|மதிமுக|தேமுதிக|அமமுக|கம்யூனிஸ்ட்|கட்சி|தேர்தல்|வேட்பாளர்|"
                          r"வாக்குப்பதிவு")
_POLITICS_EN = re.compile(r"\b(?:dmk|aiadmk|tvk|bjp|pmk|ntk|vck|mdmk|dmdk|ammk|congress|bypolls?|by-elections?|elections?|polls?)\b", re.I)
_JOBS = re.compile(r"வேலை\s*வாய்ப்பு\s*முகாம்|வேலைவாய்ப்பு\s*முகாம்|காலிப்\s*பணி|காலிப்பணி|பணியிடங்கள்|ஆட்சேர்ப்பு|"
                   r"\b(?:job\s*fair|recruitment|vacanc(?:y|ies))\b", re.I)
# a notice people act on: a camp, a scheme, applications, a deadline, free / subsidised items, a new rule
_GOVT = re.compile(r"முகாம்|விண்ணப்ப|திட்டம்|திட்டத்தி|உதவித்தொகை|கடைசி\s*(?:நாள்|தேதி)|இலவச|மானிய|பதிவு\s*செய்ய|டோக்கன்|ரேஷன்|"
                   r"கட்டாயம்|குறைதீர்")
_WILD = re.compile(rf"யானை|சிறுத்தை|புலி(?![{_TA}])|கரடி(?![{_TA}])|கரடிகள்|காட்டெருமை|காட்டுப்\s*பன்றி|மலைப்பாம்பு|பாம்பு|முதலை|"
                   r"\b(?:elephants?|leopards?|tigers?|bison|gaur|wild\s*boars?|pythons?|snakes?|crocodiles?)\b", re.I)
_FIRE = re.compile(r"தீ\s*விபத்து|தீப்பிடித்து|தீ\s*பற்றி|வீட்டில்\s*தீ|எரிந்து\s*(?:நாசம்|சேதம்|சாம்பல்)")
_CATEGORY_KIND = ((("wildlife", "forest"), "wildlife"), (("water", "irrigation", "dam"), "weather_agri"),
                  (("tourism", "entertainment", "cinema", "சுற்றுலா"), "events"),
                  (("crime", "safety", "குற்ற"), "safety"), (("government", "service", "அரசு"), "admin"), (("education", "கல்வி"), "education"),
                  (("health", "சுகாதார", "மருத்துவ"), "health"), (("weather", "agri", "வானிலை", "விவசாய"), "weather_agri"),
                  (("business", "price", "வணிக", "விலை"), "business"), (("civic",), "civic"), (("road", "transport", "போக்குவரத்து"), "roads"),
                  (("temple", "event", "கோவில்", "கோயில்"), "events"))


def comment_kind(row):
    """owner 19 Nov (every category gets its own line): {"kind", "not_guilty", "no_follow", "needs_link"} of a news.
    The Tamil headline's words decide first - a power cut, a death / an accident with people, someone convicted / accused, politics,
    jobs, a notice to act on - then the writer's category; "other" = the owner's own line.
    no_follow: a death / accident or sexual-offence news has no "Follow" line. needs_link: a death / accident / crime / court /
    missing-person / sexual-offence news is posted ONLY with its source link (owner 19 Nov)."""
    head = str(row.get("headline_ta") or "")
    ta = re.sub(rf"(?<=[{_TA}])\.", "", head)      # அ.தி.மு.க. -> அதிமுக (the headline only: a caption line can add other words)
    en = str(row.get("headline_en") or "")
    cat = str(row.get("category") or "")
    sexual = bool(_SEXUAL.search(ta + " " + en))
    out = {"kind": "other", "not_guilty": False, "no_follow": sexual, "needs_link": sexual}
    if "மின் தடை" in cat or "shutdown" in cat.lower() or POWER_CUT.search(head + " " + en):
        return dict(out, kind="power_cut")
    convicted = bool(_CONVICTED.search(ta + " " + en))
    accused = bool(_ACCUSED_TA.search(ta) or _ACCUSED_EN.search(en))
    people = not (_ANIMAL.search(ta) and not _PERSON.search(ta))      # an animal's death alone is not a family's loss
    if people and (_DEATH_TA.search(ta) or (_ACCIDENT_TA.search(ta) and (_INJURY.search(ta) or _PERSON.search(ta)))):
        return dict(out, kind="death", not_guilty=accused and not convicted, no_follow=True, needs_link=True)
    if convicted:
        return dict(out, kind="court", needs_link=True)
    if accused:
        return dict(out, kind="crime", needs_link=True)
    if _POLITICS_TA.search(ta) or _POLITICS_EN.search(en):
        return dict(out, kind="politics")
    if _JOBS.search(ta + " " + en):
        return dict(out, kind="jobs")
    if _GOVT.search(ta):
        return dict(out, kind="govt")
    if _WILD.search(ta + " " + en):
        return dict(out, kind="wildlife")
    if _FIRE.search(ta + " " + en):
        return dict(out, kind="fire")
    low = cat.lower()
    kind = next((k for keys, k in _CATEGORY_KIND if any(w in low for w in keys)), "other")
    if kind == "safety" and _ANIMAL.search(ta) and not _PERSON.search(ta):
        kind = "other"      # a cow rescued from a well: the owner's own line
    return dict(out, kind=kind, needs_link=out["needs_link"] or kind == "safety")


# owner 26 Dec: the first comment on EVERY news except a power cut (config "first_comment_all"; false = sensitive news only, as on 23 Dec):
# source, date, link, one line for its kind of news - a blank line between the parts. Only sensitive news (SENSITIVE_KINDS and a sexual
# offence) also says how to ask for a correction, an update or a removal (COMMENT_DM). Never "based on media reports", never a promise.
SOURCE_COMMENT = "📰 Source: {paper}\n📅 Date: {date}\n\n🔗 {link}\n\n{purpose}"
COMMENT_DM = "✉️ திருத்தம் / Update / நீக்கம் வேண்டுமா?\nநியூஸ் வீடியோ லிங்க் + உங்கள் கோரிக்கையை ஒரே DM-ல் அனுப்புங்கள்."
SENSITIVE_KINDS = {"death", "crime", "court", "safety", "politics"}
NOT_GUILTY = "⚖️ நிரூபிக்கப்படும் வரை குற்றம் சாட்டப்பட்டவர்கள்\nகுற்றவாளிகள் அல்ல."      # crime, and a death with someone accused (not convicted)
RESPECT = "🙏 அனைவரின் உணர்வுகளையும் மதிக்கிறோம்.\nஉள்ளூர் மக்களுக்குச் செய்தி சேர்ப்பதே எங்கள் நோக்கம்."
_INFO = "ℹ️ பொதுமக்களின் தகவலுக்காகப் பகிரப்படுகிறது."
_OFFICIAL = "🏛️ பொதுமக்களின் தகவலுக்காகப் பகிரப்படுகிறது.\nவிவரங்களை அதிகாரப்பூர்வ அறிவிப்பில் உறுதி செய்யுங்கள்."
_CIVIC = "📢 மக்கள் பிரச்சனையை உரியவர்களின் கவனத்துக்குக் கொண்டு செல்வதே நோக்கம்; யாருக்கும் எதிரானது அல்ல."
# owner 2 Jan 2027: never again "contact the police station if you know something" - what the page is for, with its district (our_aim)
OUR_AIM = "📢 {of} செய்திகளை மக்களுக்குத் தெரிவித்து, விழிப்புணர்வு ஏற்படுத்துவதே எங்கள் நோக்கம்."
AIM_DISTRICT = {"namakkal": "நாமக்கல்", "rasipuram": "நாமக்கல்", "karur": "கரூர்", "salem": "சேலம்", "erode": "ஈரோடு", "trichy": "திருச்சி", "tirupur": "திருப்பூர்", "coimbatore": "கோவை",
                "madurai": "மதுரை", "ranipet": "ராணிப்பேட்டை", "kallakurichi": "கள்ளக்குறிச்சி"}
COMMENT_PURPOSE = {      # the line per kind of news (comment_kind, line_kind)
    "other": _INFO,
    "death": "🙏 பாதிக்கப்பட்ட குடும்பத்தினரின் உணர்வுகளை மதிக்கிறோம்.\nஉள்ளூர் மக்களுக்குச் செய்தி சேர்ப்பதே எங்கள் நோக்கம்.",
    "crime": NOT_GUILTY + "\n\n" + RESPECT,
    "court": "⚖️ தீர்ப்பு மேல்முறையீட்டுக்கு உட்பட்டது.\n\n" + RESPECT,
    "safety": OUR_AIM + "\n\n" + RESPECT,
    "power_cut": "⚡ பணிகளைப் பொறுத்து நேரம் மாறலாம்.",
    "politics": "🗳️ அனைவரின் கருத்துகளையும் மதிக்கிறோம்.\nஎந்தக் கட்சிக்கும் ஆதரவோ எதிர்ப்போ இல்லை.",
    "jobs": "💼 வேலை தருவதாகப் பணம் கேட்பவர்களிடம் எச்சரிக்கையாக இருங்கள்.\nவிவரங்களை அதிகாரப்பூர்வ அறிவிப்பில் உறுதி செய்யுங்கள்.",
    "govt": _OFFICIAL,
    "admin": _INFO,
    "education": _INFO,
    "exam": "🎓 விண்ணப்பிக்கும் முன் தேதி, தகுதி விவரங்களை அதிகாரப்பூர்வ இணையதளத்தில் உறுதி செய்யுங்கள்.",
    "health": "🩺 இது பொதுவான தகவல் மட்டுமே.\nசிகிச்சைக்கு மருத்துவரை அணுகுங்கள்.",
    "weather_agri": "🌧️ நிலவரம் மாறலாம்.\nஅதிகாரப்பூர்வ அறிவிப்புகளைத் தொடர்ந்து கவனியுங்கள்.",
    "business": "💰 விலைகள் இடத்துக்கு இடம், நேரத்துக்கு நேரம் மாறலாம்.",
    "civic": _CIVIC,
    "roads": _CIVIC,
    "events": _INFO,
    "wildlife": "🐘 வனவிலங்கு நடமாட்டம் தெரிந்தால் வனத்துறைக்குத் தெரிவியுங்கள்.",
    "fire": "🔥 தீ விபத்து என்றால் உடனே 101 அழையுங்கள்.",
}
_EXAM = re.compile(r"தேர்வு|நுழைவு|விண்ணப்ப|மாணவர்\s*சேர்க்கை|\b(?:exam|tnpsc|neet|trb|admission|apply)\b", re.I)
COMMENT_MAX = 2000      # Instagram allows 2,200 characters in a comment


def _norm_src(u):
    u = str(u or "").strip().split("?")[0].split("#")[0].rstrip("/")
    return re.sub(r"/amp$", "", u.replace("://l-www.", "://www.").replace("/amp/story/", "/"))


def told_before(row, rows=None):
    """owner 2 Jan 2027 (Salem RN-1218 / RN-1221 and RN-1232 / RN-1233 were one event each, told by two papers): '' or which news of the last two days tells the same
    event (research_free/samenews.py). rows = [(id, row)] to compare with instead of what was posted on this page"""
    try:
        if str(ROOT / "research_free") not in sys.path:
            sys.path.insert(0, str(ROOT / "research_free"))
        import samenews
        now = datetime.now(IST)
        ev = lambda r: samenews.event(r.get("headline_ta"), r.get("reel_script"), r.get("source"))      # noqa: E731
        others = [(i, ev(r), now) for i, r in rows] if rows else [x for x in samenews.posted(POSTED_DIR, PAGE, now) if x[0] != row.get("story_id")]
        return samenews.told(ev(row), others, now)
    except Exception as e:
        log("same-event check skipped:", str(e)[:120])
        return ""


def same_source_event(a, b):
    """owner 11 Dec (Erode RN-574 / RN-575 went out 37 s apart from parallel jobs): the same source link AND the same event (a summary
    page carries several news - those stay apart)"""
    import freshness
    if not a or not b or a.get("story_id") == b.get("story_id"):
        return False
    sa, sb = _norm_src(a.get("source")), _norm_src(b.get("source"))
    if not sa.startswith("http") or sa != sb:
        return False
    ha, hb = (a.get("headline_ta") or "").strip(), (b.get("headline_ta") or "").strip()
    if ha and ha == hb:
        return True
    return bool(freshness.similar(ha, hb, 0.62) or freshness.similar((a.get("headline_en") or "").lower(), (b.get("headline_en") or "").lower(), 0.65))


def same_news_this_run(a, b):
    """owner 13 Dec (deep check): two DIFFERENT outlets' copies of one news chosen in the same run went out together from parallel jobs
    (Erode RN-695 / RN-696 47 s apart; Coimbatore's 11 Dec power cut twice at 00:41 / 00:42) - neither was on Instagram yet for the
    other's duplicate check. Same source link, a near-same headline, the same power cut (day + areas) or the same event in the script =
    one news: only the first goes out now; the next run holds the other as a duplicate. A cancellation / change of a cut, and a real
    follow-up, stay separate news."""
    if same_source_event(a, b):
        return True
    import freshness
    if not a or not b or a.get("story_id") == b.get("story_id"):
        return False
    if not is_power_cut(a) and not is_power_cut(b) and told_before(b, [(a.get("story_id"), a)]):      # owner 2 Jan 2027: one event once
        return True
    ha, hb = (a.get("headline_ta") or "").strip(), (b.get("headline_ta") or "").strip()
    try:
        if hasattr(freshness, "cancel_differs") and freshness.cancel_differs(ha or script_of(a) or "", hb or script_of(b) or ""):
            return False
        if freshness.follow_up(a, b) or freshness.follow_up(b, a):
            return False
        if ha and hb and freshness.similar(ha, hb, 0.62):
            return True
        if ha and hb and (freshness.same_step(ha, script_of(a), hb) or freshness.same_step(hb, script_of(b), ha)):      # owner 30 Dec
            return True
        ea, eb = (a.get("headline_en") or "").strip().lower(), (b.get("headline_en") or "").strip().lower()
        if ea and eb and freshness.similar(ea, eb, 0.65):
            return True
        pa, pb = a.get("published") or a.get("researched"), b.get("published") or b.get("researched")
        if is_power_cut(a) and is_power_cut(b):
            if hasattr(freshness, "same_power_cut") and freshness.same_power_cut(ha, pa, hb, pb):
                return True
            if hasattr(freshness, "same_cut_areas") and freshness.same_cut_areas(ha, script_of(a) or "", pa, hb, script_of(b) or "", pb):
                return True
            return False
        sa, sb = script_of(a) or "", script_of(b) or ""
        if sa and sb:
            global _EVENT_DF
            if _EVENT_DF is None:
                _EVENT_DF = freshness.event_df([script_of(o) for o in (ALL_ROWS or [a, b])])
            return bool(freshness.same_event(sa, sb, _EVENT_DF))
    except Exception as e:
        log("same-news check in this run skipped:", str(e)[:120])
    return False


# owner 31 Dec (viewers write every day "why did you name him"): the public article link is gone from the caption and the first comment; who wants the full
# report comments LINK and gets it as a private message (poster/linkdm.py, config "link_ask"). The caption, the first comment and
# the reel's end card say so; the voice says only the follow line (owner 31 Dec, evening).
# the owner's words of 31 Dec: the first comment names the paper the news is based on, says how to get the full report and how to ask for a correction
BASED_ON = "📰 {paper} இணையதளத்தில்{day} வெளியான செய்தியின் அடிப்படையில் இந்த நியூஸ் உருவாக்கப்பட்டது."
# owner 31 Dec, evening: LINK is asked as a comment, and what is offered is the paper's own report ("we do not have the full details, the source link has them").
# A message with LINK gets the same answer and the line says so: Meta's spam rule forbids content that can be had ONLY for a like, share or other public engagement.
LINK_LINE = "📩 இந்த செய்தியின் source link வேணுமா? LINK என்று comment பண்ணுங்க (DM-லயும் கேட்கலாம்). முழு விவரம் அந்த link-ல் இருக்கும்."
FIX_LINE = "✉️ திருத்தம் / நீக்கம் வேணுமா? இந்த post link + உங்கள் கோரிக்கையை DM பண்ணுங்க. சரிபார்த்து திருத்துவோம் அல்லது நீக்குவோம்."
FAIR_LINE = "⚖️ நிரூபிக்கப்படும் வரை குற்றம் சாட்டப்பட்டவர்கள் குற்றவாளிகள் அல்ல."
_SUICIDE = re.compile(r"தற்கொலை|உயிரை\s*மாய்|விபரீத\s*முடிவு|தூக்கிட்|தூக்கில்|விஷம்\s*(?:குடி|அருந்)|தீக்குளி")


def link_ask(row):
    """this news offers its article by private message: every news with a source link (owner 31 Dec: "all news, also POCSO and crime"). Never a power cut
    (everything is in the post) or a suicide. Who asks for the link of one of those gets it too (link_known)"""
    if not link_known(row):
        return False
    k = comment_kind(row)
    text = f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}"
    return k["kind"] != "power_cut" and not _SUICIDE.search(text)


def link_known(row):
    """owner 31 Dec, night: 'whoever asks for the link gets it, whatever the news is' - every post with a source link"""
    return bool(CONFIG.get("link_ask") and re.fullmatch(r"https?://\S+", str((row or {}).get("source") or "").strip()))


def child_shown(row):
    """True when the paper's report of a sexual offence prints the child's own name (POCSO Act s.23, BNS s.72): only then the
    link does not stand in our own public comment (YouTube, Facebook). Who asks for it by LINK gets it (owner 31 Dec, night)"""
    src = str(row.get("source") or "").strip()
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import allnews
        import pocso
        if src not in _ARTICLE_TEXT:
            _ARTICLE_TEXT[src] = ""
            _ARTICLE_TEXT[src] = allnews.article_any(src).get("text") or ""
        return bool(pocso.child_names(_ARTICLE_TEXT[src]))
    except Exception as e:
        log("the report of a child's case was not readable:", str(e)[:80])
        return False


def end_card(row):
    """owner 31 Dec: the end card with the paper's name, LINK and the correction line only on a sensitive news, also a slightly
    sensitive one: a theft in a temple yes, a temple festival, an exam, a job no"""
    k = comment_kind(row)
    return k["kind"] != "power_cut" and (is_sensitive(k) or is_crime_news(row.get("headline_ta")))


_SITE = re.compile(r"(?<![\w@.-])(?:https?://)?((?:[a-z0-9-]+\.)+(?:gov|nic|ac|edu|res)\.in(?:/[^\s,)]*)?|(?:[a-z0-9-]+\.)*(?:indianrailways|ibps|sbi)\.(?:gov\.)?(?:in|co\.in))", re.I)


def official_site(row):
    """the official website a job, exam or scheme news names ('' = none): it goes into the private message too"""
    text = str(row.get("caption") or "") + "\n" + str(row.get("reel_script") or "")
    m = re.search(r"📝 Apply:\s*(https?://\S+)", text)
    if m:
        return m.group(1)
    m = _SITE.search(text)
    return "https://" + m.group(1).rstrip(".") if m else ""


def is_sensitive(k):
    """owner 23 Dec: a death / accident with people, crime, court, sexual-offence, missing-person or politics news (comment_kind)"""
    return k.get("kind") != "power_cut" and (k.get("kind") in SENSITIVE_KINDS or bool(k.get("needs_link")))


def mourns(row):
    """the end card says ஆழ்ந்த இரங்கல் only when someone DIED (never for injured / saved people, an attempt, a verdict, or an
    accused person's release or bail)"""
    head = str(row.get("headline_ta") or "")
    return (comment_kind(row)["kind"] == "death" and not _CONVICTED.search(head) and not re.search(r"தப்பி|தப்பின|முயற்சி|முயன்ற|மிரட்டல்|விடுதலை|ஜாமீன்|பிணை(?:யில்|\s)|குற்றப்பத்திரிக?கை", head)
            and bool(_DEATH_TA.search(head)))


def has_comment(k):
    """owner 26 Dec: every news except a power cut"""
    return k.get("kind") != "power_cut" and (bool(CONFIG.get("first_comment_all", True)) or is_sensitive(k))


def our_aim(page=""):
    """what the page is for, with the name of its district (news360.tn: the whole state)"""
    district = "" if page == "news360tn" else AIM_DISTRICT.get(page) or AIM_DISTRICT[PAGES[0]]
    return OUR_AIM.format(of=f"{district} மாவட்டச்" if district else "தமிழ்நாட்டுச்")


# owner 2 Jan 2027: the category alone gave "we bring the people's problem to the authorities" to a new train timetable, "respect for the family" to a bird that hit
# a plane and "not guilty until proven" to a prison fence. The headline must fit the line too; when unsure the neutral line
_COMPLAINT = re.compile(r"கோரிக்கை|கோரி(?![஀-௿])|புகார்|மனு(?![஀-௿])|அவதி|தட்டுப்பாடு|பற்றாக்குறை|சேத|சேறு|சகதி|குண்டும்|பள்ள(?:ம்|ங்)|குழி|அபாய|முற்றுகை|மறியல்|போராட்ட|ஆர்ப்பாட்ட|வலியுறுத்த|எதிர்ப்பு|தேங்கி|குப்பை|கழிவு|"
                        r"துர்நாற்ற|ஆக்கிரமிப்பு|முடங்க|கிடப்பில்|பயன்பாடின்றி|சிரம|அச்ச|பீதி|பாதிப்பு|பாதிக்க|அதிருப்தி|மோச|உடைந்த|உடைப்பு|அரைகுறை|அலட்சிய|கண்டுகொள்ளாத|படாமல்|படாத|தாமத|எப்போது|ஏமாற்ற|வேதனை|கண்டன|பழுத")
_WEATHER = re.compile(r"மழை|வெயில்|வெப்ப|புயல்|வானிலை|அணை|நீர்\s*மட்ட|நீர்\s*வரத்து|நீர்\s*இருப்பு|(?:நீர்|தண்ணீர்)\s*திறப்பு|வெள்ள(?!ி|ரி|ைப்)|வறட்சி|கன\s*அடி|பனி(?:ப்|மூட்ட|யால்|\s)|மின்னல்|பாசன|நிரம்பி|உபரி\s*நீர்|காற்றழுத்த|சூறாவளி|ஏரி|குளம்")
_PRICE = re.compile(r"விலை\S*\s*(?:கணிசமாக\s*)?(?:உயர்|சரி|குறை|வீழ்|அதிகரி|நிர்ணய)|(?:கிலோ|குவிண்டால்|டன்)\s*ரூ")
_POLICE_OFFICE = re.compile(r"இடமாற்ற|இட\s*மாற்ற|பணியிட\s*மாற்ற|பதவி\s*உயர்வு|நியமன|பொறுப்பேற்|ஒத்திகை|விழிப்புணர்வு|பாராட்டு|(?:மாயமான|காணாமல்\s*போன)[^.]*(?:மீட்பு|மீட்கப்பட்ட|கண்டுபிடிப்பு|ஒப்படைப்பு)")
_APPLY = re.compile(r"விண்ணப்ப|சேர்க்கை|நுழைவுத்|அறிவிப்பு|கடைசி\s*(?:நாள்|தேதி)|ஹால்\s*டிக்கெட்|அட்டவணை|டிஎன்பிஎஸ்சி|குரூப்|நீட்(?![஀-௿])|\b(?:tnpsc|trb|neet|admission|apply)\b", re.I)
_PRISON = re.compile(r"சிறை(?:யில்|க்கு)[^.]{0,60}(?:வேலி|சுவர்|மதில்|கட்டட|கேமரா|நூலக|ஆய்வு|வசதி)")
_BEAST = r"(?:ஆடு|ஆட்டு|மாடு|மாட்டு|பசு|கோழி|நாய்|கால்நடை|யானை|புலி|சிறுத்தை|மான்|மயில்|குரங்கு|மீன்|எருமை|கன்று|குதிரை|காட்டெருமை|கரடி)[஀-௿]*"
_BEAST_DIED = re.compile(rf"(?:இறந்த|உயிரிழந்த|செத்த|பலியான)\s+(?:\d+\s+)?{_BEAST}|{_BEAST}\s+(?:\d+\s+|திடீர்\s+|மர்ம[஀-௿]*\s+|பரிதாப[஀-௿]*\s+|அடுத்தடுத்து\s+)*(?:பலி|உயிரிழ|இறப்பு|இறந்த|சாவு|மரண)")
_HURT = re.compile(r"காய(?:ம|ங்)|பலி|உயிரிழ|சிகிச்சை|மருத்துவமனை")
_NOT_HURT = re.compile(r"(?:காய|உயிர்ச்?\s*சேத|உயிரிழப்ப|பாதிப்ப)[஀-௿]*\s+(?:[஀-௿]+\s+){0,3}?(?:இல்லை|ஏற்படவில்லை|இன்றி|தவிர்க்கப்பட்ட)")


# '... மிரட்டியதாக கட்சி நிர்வாகி மீது பெண் புகார்': a complaint or a case against a person (not against an office, a road or a wild animal)
_BLAMED = re.compile(r"(?:மிரட்டி|தாக்கி|ஏமாற்றி|மோசடி\s*செய்|திருடி|பறித்|கடத்தி|அவதூறு|தொல்லை\s*(?:கொடு|அளி)|அத்துமீறி|கொலை\s*செய்)\S*தாக\s+(?:\S+\s+){1,5}மீது\s+(?:\S+\s+){0,2}(?:புகார்|வழக்கு|குற்றச்சாட்டு)")


def _questioned(head):
    """the police question a person the headline points at (RN-1733): as good as accused"""
    sys.path.insert(0, str(ROOT / "research_free"))
    import noname
    return bool(noname.QUESTIONED.search(head) and not noname.NO_CASE.search(head))


def line_kind(row, k):
    """the kind of news whose line fits this headline (comment_kind decides everything else)"""
    sys.path.insert(0, str(ROOT / "research_free"))
    import noname
    kind, head = k["kind"], str(row.get("headline_ta") or "")
    if kind == "crime" and _PRISON.search(head) and not _ACCUSED_TA.search(re.sub(r"சிறை(?:யில்|க்கு)", "", head)):
        return "other"      # a fence for the prison: nobody is accused
    if kind == "death":
        if _DEATH_TA.search(head):      # a human death keeps its line
            return "other" if _BEAST_DIED.search(head) and not _PERSON.search(head) and "ஒருவ" not in head else kind
        return kind if _HURT.search(_NOT_HURT.sub(" ", head + "\n" + str(row.get("reel_script") or ""))) else "other"
    if kind == "wildlife" and _DEATH_TA.search(head) and not _BEAST_DIED.search(head):
        return "death"      # an animal killed a person
    if kind in ("civic", "roads") and not _COMPLAINT.search(head):
        return "safety" if noname.is_crime(head) else "other"
    if kind == "safety" and _POLICE_OFFICE.search(head) and not noname.is_crime(head):
        return "other"
    if kind == "weather_agri" and not _WEATHER.search(head):
        return "business" if _PRICE.search(head) else "civic" if _COMPLAINT.search(head) else "other"
    return kind


def purpose_line(row, k):
    """the comment's line for this kind of news"""
    kind = line_kind(row, k)
    if kind in ("education", "govt", "other", "admin") and k["kind"] == kind and _EXAM.search(f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}"):
        both = f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}"
        if kind != "education" and not re.search(r"தேர்வு|exam", both, re.I):
            kind = "govt"
        elif _APPLY.search(both) and not re.search(r"சர்ச்சை|முறைகேடு|முடிவுகள்|தேர்ச்சி", both):      # owner 2 Jan 2027: 'before you apply' not on an order to the teachers who sit the exam
            kind = "exam"
    line = COMMENT_PURPOSE.get(kind, COMMENT_PURPOSE["other"])
    if kind == "safety":
        line = our_aim() + line[len(OUR_AIM):]
    if k["not_guilty"]:
        line = NOT_GUILTY + "\n\n" + line
    elif is_sensitive(k) and k["kind"] not in SENSITIVE_KINDS:      # a sexual-offence news under another kind
        line = RESPECT
    return line


def fair_line(row, k):
    """the legal line of this news ('' = none): after a verdict the appeal line, else 'not guilty until proven' """
    sys.path.insert(0, str(ROOT / "research_free"))
    import legal
    if legal.COURT_TA in legal.caption_lines(row, k):      # owner 31 Dec: after a verdict 'not guilty until proven' is wrong - the same line as in the caption
        return legal.COURT_TA
    if _BLAMED.search(str(row.get("headline_ta") or "")):      # owner 2 Jan (Salem RN-1231): somebody is accused, also when the news counts as politics
        return FAIR_LINE
    if k["not_guilty"] or k["kind"] == "crime":
        return FAIR_LINE if k["not_guilty"] or line_kind(row, k) == "crime" else ""
    return FAIR_LINE if _questioned(str(row.get("headline_ta") or "")) else ""


_OLD_SAFETY = "🚨 தகவல் தெரிந்தால்"      # the line of a police news until 2 January 2027


def line_again(head, line):
    """owner 2 Jan 2027: the closing line saved with a post before the lines had to fit the headline, chosen again: its kind of news is read from the saved line, the
    rest is decided as for a new post ('நிலவரம் மாறலாம்' under an exhibition becomes the neutral line, 'not guilty until proven' under a theft stays)"""
    if not head or not line:
        return line
    kind = "safety" if line.startswith(_OLD_SAFETY) else "crime" if line == FAIR_LINE.strip().split("\n")[0] else \
        next((k for k, v in COMMENT_PURPOSE.items() if k != "exam" and v.strip().split("\n")[0] == line), "")
    if not kind and line != COMMENT_PURPOSE["exam"].split("\n")[0]:
        return line
    row, k = {"headline_ta": head}, {"kind": kind or "education", "not_guilty": False, "no_follow": False, "needs_link": False}
    return (fair_line(row, k) or purpose_line(row, k)).strip().split("\n")[0]


def link_info(row):
    """owner 31 Dec, night ("not the bare link: paper, date, link, our video and one line for this kind of news"): what the LINK answer tells
    (poster/linkdm.py words). {} = no source link"""
    if not link_known(row):
        return {}
    import sourcelink
    src, k = str(row["source"]).strip(), comment_kind(row)
    line = fair_line(row, k) or purpose_line(row, k)
    return {"source": src, "apply": official_site(row), "paper": ", ".join(source_names(row)) or sourcelink.site_name(src) or "",
            "day": news_day(row), "line": line.strip().split("\n")[0]}


def source_comment(row, link_shown=None):
    """the first comment for this news: the paper, the news date, the article link, the line for its kind of news and - on sensitive news
    only - how to ask for a correction / update / removal. '' = none: a power cut, or the source is not known. An unknown date or
    link leaves its line out. owner 31 Dec (config link_ask): the LINK line instead of the article link; link_shown=True = with the link (YouTube, Facebook:
    no private message is sent there)"""
    if link_shown is None:
        link_shown = not CONFIG.get("link_ask")
    link = str(row.get("source") or "").strip()
    link = link if re.fullmatch(r"https?://\S+", link) else ""
    import sourcelink      # owner 11 Dec: an unknown paper by its site name; a 'news in a few lines' page is marked
    paper = ", ".join(source_names(row)) or (sourcelink.site_name(link) if link else "")
    k = comment_kind(row)
    if not paper or not has_comment(k):
        return ""
    if CONFIG.get("link_ask"):      # owner 31 Dec: based on which paper's report, the full report by message, how to ask for a correction
        day = news_day(row)
        lines = [BASED_ON.format(paper=paper, day=f" ({day})" if day else "")]
        if link_shown and link and not (_SEXUAL.search(str(row.get("headline_ta") or "")) and child_shown(row)):
            lines.append("🔗 " + sourcelink.shown(link))
        elif link_ask(row) and not link_shown:
            lines.append(LINK_LINE)
        lines.append(FIX_LINE)
        if fair_line(row, k):
            lines.append(fair_line(row, k))
        msg = "\n\n".join(lines)
        return msg if len(msg) <= COMMENT_MAX else "\n\n".join(l for l in lines if not l.startswith("🔗"))
    parts = SOURCE_COMMENT.format(paper=paper, date=news_day(row), link=sourcelink.shown(link), purpose=purpose_line(row, k))
    if is_sensitive(k):
        parts += "\n\n" + COMMENT_DM
    if not link_shown:
        parts = re.sub(r"(?m)^🔗[^\n]*$", LINK_LINE if link_ask(row) else "", parts, count=1)
    msg = re.sub(r"\n{3,}", "\n\n", "\n".join(l for l in parts.split("\n") if l.strip() not in ("📅 Date:", "🔗")))
    if len(msg) > COMMENT_MAX:      # a very long link: the paper's name is kept, the link left out
        msg = re.sub(r"\n🔗[^\n]*\n", "", msg)
    return msg if len(msg) <= COMMENT_MAX else ""


def is_source_comment(text):
    """True for the page's own automatic source comment, the older text too (comments.py never treats it as a viewer's comment)"""
    t = str(text or "").lstrip()
    if t.startswith("📰 News Source:"):
        return "DM மூலம் தெரிவிக்கலாம்" in t or "DM செய்யுங்கள்" in t
    if t.startswith("📰") and "செய்தியின் அடிப்படையில் இந்த நியூஸ்" in t:      # owner 31 Dec
        return True
    return t.startswith("📰 Source:") and any(x in t for x in ("📅 Date:", "🔗", "📩", "ஒரே DM-ல்"))


def link_hold(row):
    """owner 21 Nov: ONLY news with its source link is posted (19 Nov: only sensitive news needed it) - so every news reel carries the
    source comment with the article link. '' = fine. The owner's own ready reels are posted as they are."""
    if not is_ready_reel(row):
        import sourcelink
        if sourcelink.is_aggregator(row.get("source")):      # owner 11 Dec: an app / aggregator page is never the shown source
            return ("held: the source link is a news app / aggregator page (" + sourcelink.site_name(row.get("source")) +
                    ") - put the paper's own article link in the source column to post it")
    if is_ready_reel(row) or re.fullmatch(r"https?://\S+", str(row.get("source") or "").strip()):
        return ""
    if "backend owner text" in str(row.get("notes") or "").lower():      # owner 29 Nov: a news the owner typed in the News360 Backend (no link needed - Coimbatore RN-806 was held)
        return ""
    return "held: no source link (owner 21 Nov: only news with its source link is posted) - add the article link in the source column to post it"


POSTED_DIR = ROOT / "poster" / "posted"      # owner 21 Nov: one small record per posted news (the posted report reads them)


def record_posted(sid, row, link, kind="reel", media_id="", caption=""):
    """owner 21 Nov ("news posted e-mail not received - I don't know if news is posted"): every posted news leaves a tiny file
    poster/posted/<UTC time>-<page>-<story>.json (committed by post.yml); news360's posted_report.py e-mails ONE report for all
    pages 4 times a day. Files older than 3 days are removed. Never raises."""
    tries_clear(sid)      # owner 24 Nov: posted - its retry count starts again from 0
    try:      # owner 11 Dec: the same run's next story sees this post in the Instagram duplicate check (10 Dec Coimbatore RN-1101 and
              # RN-1103 - one Irugur / Sulur power cut - went out 52 s apart: the run's list of recent posts was read before either)
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
        for pg in pages_of(row):
            if pg in IG_RECENT:
                IG_RECENT[pg].insert(0, (ts, caption or row.get("caption") or row.get("headline_ta") or ""))
    except Exception:
        pass
    try:
        now = datetime.now(timezone.utc)
        POSTED_DIR.mkdir(parents=True, exist_ok=True)
        cut = (now - timedelta(days=3)).strftime("%Y%m%d")
        for f in POSTED_DIR.glob("*.json"):
            if f.name[:8] < cut:
                f.unlink()
        rec = {"page": PAGE, "story": sid, "kind": kind, "headline": str((row or {}).get("headline_ta") or "")[:200], "link": link or "",
               "at": now.isoformat(timespec="seconds")}
        if kind == "poster" and LAST_DESIGN.get("story") == str(sid):
            rec["design"] = LAST_DESIGN["design"]
        rec["media_id"] = str(media_id or "")      # owner 25 Nov: YouTube finds the source comment of this post by it
        if row and str(row.get("source") or "").startswith("http"):
            import hashlib
            rec["src"] = hashlib.sha1(_norm_src(row.get("source")).encode()).hexdigest()[:12]
        if row and link_known(row):      # owner 31 Dec: what a viewer who comments LINK gets (poster/linkdm.py)
            rec.update({a: b for a, b in link_info(row).items() if b})
        if kind == "reel" and LAST_REEL_META and LAST_REEL_META.get("story") == sid:      # never another story's numbers      # owner 26 Nov (views test): which voice / length this reel had
            rec["variant"] = dict(LAST_REEL_META, test=views_test_on())
        if combined_mode():      # owner 25 Nov: one e-mail with the Instagram, Facebook and YouTube links (poster/combined_email.py)
            rec.update(combined=True, caption=str(caption or "")[:2200])
        (POSTED_DIR / f"{now:%Y%m%d-%H%M%S}-{PAGE}-{sid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:
        log("posted record not saved:", str(e)[:120])


def remember_comment(media_id, msg):
    """owner 25 Nov: keep the Instagram source comment in the post's record (poster/posted) - YouTube puts it at the top of the
    Short's description (a YouTube comment needs a permission the channels do not have yet). Never raises."""
    try:
        for f in sorted(POSTED_DIR.glob("*.json"), reverse=True)[:60]:
            rec = json.loads(f.read_text(encoding="utf-8"))
            if rec.get("media_id") == str(media_id):
                rec["source_comment"] = str(msg)[:1500]
                f.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
                return
    except Exception as e:
        log("source comment not kept for YouTube:", str(e)[:120])


def comment_for(media_id):
    """the Instagram source comment of this post ('' when not known)"""
    try:
        for f in sorted(POSTED_DIR.glob("*.json"), reverse=True):
            rec = json.loads(f.read_text(encoding="utf-8"))
            if media_id and rec.get("media_id") == str(media_id):
                return rec.get("source_comment") or ""
    except Exception:
        pass
    return ""


def first_comment(token, media_id, sid, row):
    """owner 19 Nov: the source comment above, posted by the page right after the news post is recorded - automatically, no approval.
    owner 21 Nov: every news reel has it - only news with its source link is posted (link_hold); a refused comment is not sent again.
    Never raises: a comment problem never touches the post."""
    try:
        if not CONFIG.get("first_comment", False) or not media_id or not row:
            return
        msg = source_comment(row)
        if not msg:
            log("no first comment: a power cut, or its source is not known", sid)
            return
        remember_comment(media_id, source_comment(row, link_shown=True))      # owner 25 Nov: the same source text goes on YouTube (31 Dec: with its link)
        ig("POST", f"{media_id}/comments", token, message=msg)      # owner 31 Dec: one try - after an error nothing is sent again at once (the caption names the paper too)
        log("source comment added", sid, media_id)
    except Exception as e:
        k = ig_limit_kind(e)
        if k in ("block", "rate"):      # owner 21 Nov: too many requests - the page slows down
            ig_pause(PAGE, e, k)
        log("source comment not added (post itself is fine):", str(e)[:300])


def _story_room():
    """owner 1 Nov: EVERY post also goes to the story. Only the last few posts of Instagram's 24-hour limit are kept for news posts
    (config story_reserve, default 5); a story that has to wait is posted later by story_catchup() - never lost."""
    reserve = int(CONFIG.get("story_reserve", 5))
    LIMIT.pop(PAGE, None)      # owner 2 Nov (review): the count read when this job started is old - other jobs posted meanwhile
    try:
        limit_reached(PAGE)
    except Exception:
        pass
    if USED.get(PAGE) is None or PAGE not in TOTAL:
        return True
    return USED[PAGE] + 1 <= TOTAL[PAGE] - reserve


def urgent_stories_only():
    """owner 14 Nov (plan A): 24 news a day x 2 posts would use all 50 of Instagram's 24-hour posts - the story share is kept for
    power cuts / urgent news only (config stories_urgent_only; false = every post gets its story as before)"""
    return bool(CONFIG.get("stories_urgent_only", False))


def wants_story(row):
    return not urgent_stories_only() or row is None or is_urgent(row)


def publish_story(token, media_url, kind, row=None):
    """Instagram Story (image or video) on the same account. Never raises: a story problem must not undo the post."""
    try:
        if not CONFIG.get("post_stories", True):
            return ""
        if not wants_story(row):
            log("no story share: only power cuts / urgent news go to the story (owner 14 Nov)")
            return ""
        if not _story_room():
            log(f"story waits: {USED[PAGE]}/{TOTAL[PAGE]} posts in 24 h - posted by the story catch-up when the limit allows")
            return ""
        uid, _ = ig_account(token)
        prm = dict(media_type="STORIES")
        path = localmedia.get(media_url) if kind == "video" else None      # this job's own file
        d = igdirect.ready(PAGE, uid) if path else None
        if d:      # owner 21 Nov: the file goes straight to Instagram - no Cloudinary
            cid = None
            try:
                cid = _ig_direct(d, prm, path, False)[0]
            except Exception as e:
                if ig_limit_kind(e):
                    raise
                log("story: direct upload not used - the link is used:", str(e)[:150])
            if cid:
                mid = _publish_direct(d, cid, link=False)[0]
                USED[PAGE] = USED.get(PAGE, 0) + 1
                log("story posted", kind, mid, "(sent as a file)")
                return mid
        prm["video_url" if kind == "video" else "image_url"] = localmedia.hosted(media_url, kind)
        cid = ig("POST", f"{uid}/media", token, **prm)["id"]
        wait_ready(cid, token, 10)
        mid = ig("POST", f"{uid}/media_publish", token, creation_id=cid)["id"]
        USED[PAGE] = USED.get(PAGE, 0) + 1
        log("story posted", kind, mid)
        return mid
    except Exception as e:
        k = ig_limit_kind(e)
        if k in ("block", "create", "rate"):      # owner 21 Nov: a limit pauses the page (never tried every run)
            ig_pause(PAGE, e, k)
        log("story not posted (post itself is fine - the story catch-up tries again):", e)
        return ""


def _ts(s):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")
    except Exception:
        return None


SHARED = Path(__file__).resolve().parent / "story_shared.json"      # post id -> story id of the catch-up (committed by post.yml's check step)


def story_catchup(max_new=6):
    """owner 1 Nov: every post of the page - news reel, carousel, the daily rasipalan, a post made by any other job - also goes to the
    story. A post less than 20 hours old with no story made within 30 minutes after it gets its story now (while the 24-hour limit
    leaves room for news posts). Never raises."""
    if DRY or not CONFIG.get("post_stories", True):
        log("story catch-up off (test run or post_stories false)")
        return
    if quiet_now():      # owner 21 Nov: no Instagram posts at night, stories included
        log("story catch-up waits:", quiet_now())
        return
    reserve = int(CONFIG.get("story_reserve", 5))
    try:
        shared = json.loads(SHARED.read_text(encoding="utf-8"))
    except Exception:
        shared = {}
    cut = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    shared = {k: v for k, v in shared.items() if v.get("at", "") >= cut}
    tries_max = int(CONFIG.get("story_catchup_tries", 2))      # owner 21 Nov: a story that fails twice is given up (no endless tries)
    for pg in LABEL:
        try:
            why = ig_paused(pg)
            if why:      # owner 21 Nov: a paused page makes no story either
                log(f"story catch-up {pg} waits: {why}")
                continue
            token = bridge_get("token", page=pg)["token"]
            uid, _ = ig_account(token)
            me = ig("GET", "me", token, fields="id,user_id")
            mine = {str(x) for x in (uid, me.get("id"), me.get("user_id")) if x}      # 1 Nov: a post's owner id is the app id, not user_id
            q = (ig("GET", f"{uid}/content_publishing_limit", token, fields="quota_usage,config").get("data") or [{}])[0]
            used, total = int(q.get("quota_usage", 0)), min(int((q.get("config") or {}).get("quota_total", 50) or 50), IG_LIMIT)
            feed = ig("GET", f"{uid}/media", token, fields="id,media_type,media_url,timestamp,owner,caption,children{media_type,media_url}", limit=40).get("data", [])
            stories = sorted(t for t in (_ts(x.get("timestamp", "")) for x in ig("GET", f"{uid}/stories", token, fields="id,timestamp").get("data", [])) if t)
            now = datetime.now(timezone.utc)
            made = tries = 0
            log(f"story catch-up {pg}: quota {used}/{total}, {len(feed)} recent posts, {len(stories)} live stories, owner ids {sorted(mine)}")
            for m in sorted(feed, key=lambda x: x.get("timestamp", "")):
                t = _ts(m.get("timestamp", ""))
                if not t or str((m.get("owner") or {}).get("id") or uid) not in mine:
                    continue      # a collab post of the other page: that page shares it
                if urgent_stories_only():      # owner 14 Nov (plan A): only a power-cut post is caught up
                    import freshness
                    if not freshness.is_power_cut((m.get("caption") or "")[:300]):
                        continue
                tkey = f"t:{pg}:{t:%Y-%m-%dT%H:%M}"
                if not timedelta(minutes=20) <= now - t <= timedelta(hours=20) or m.get("id") in shared or tkey in shared:
                    continue      # (1 Nov: a late story is not inside the 30-minute window - the rasipalan got a 2nd story)
                hit = next((s for s in stories if t - timedelta(minutes=2) <= s <= t + timedelta(minutes=30)), None)
                if hit:
                    stories.remove(hit)      # one story belongs to one post
                    continue
                if str((shared.get(f"f:{m.get('id')}") or {}).get("at", "")) > (now - timedelta(minutes=RETRY_MIN)).isoformat():      # owner 31 Dec: 15 minutes after an error
                    continue
                if used + 1 > total - reserve:
                    log(f"story catch-up {pg}: {used}/{total} posts in 24 h - the rest waits for room")
                    break
                if made >= max_new:
                    break
                if m.get("media_type") == "CAROUSEL_ALBUM":
                    ch = ((m.get("children") or {}).get("data") or [{}])[0]
                    url, kind = ch.get("media_url"), ("video" if ch.get("media_type") == "VIDEO" else "image")
                else:
                    url, kind = m.get("media_url"), ("video" if m.get("media_type") == "VIDEO" else "image")
                if not url:
                    continue
                if tries >= max_new * 2:
                    break
                tries += 1
                try:
                    prm = dict(media_type="STORIES")
                    d = path = None
                    if kind == "video":      # 1 Nov: Instagram refuses its own CDN video link for a story - the file is sent again
                        path = localmedia.download(url, "story.mp4")
                        if not path:
                            raise RuntimeError("the post's video could not be read")
                        d = igdirect.ready(pg, uid)
                        if not d:      # no Facebook token for this page yet: hosted again on Cloudinary, as before
                            url = upload(Path(path), "video")
                    if d:      # owner 21 Nov: straight to Instagram as a file - no Cloudinary
                        cid = _ig_direct(d, prm, path, False, page=pg)[0]
                        sid = _publish_direct(d, cid, link=False)[0]
                    else:
                        prm["video_url" if kind == "video" else "image_url"] = url
                        cid = ig("POST", f"{uid}/media", token, **prm)["id"]
                        wait_ready(cid, token, 8)
                        sid = ig("POST", f"{uid}/media_publish", token, creation_id=cid)["id"]
                    used += 1
                    made += 1
                    shared[m.get("id")] = shared[tkey] = {"story": sid, "page": pg, "at": now.isoformat()}
                    log(f"story catch-up {pg}: story {sid} for the post of {t:%d %b %H:%M} UTC ({m.get('media_type')})")
                except Exception as e:
                    k = ig_limit_kind(e)
                    if k:      # owner 21 Nov (Trichy): a limit stops the catch-up - no more tries this run, the page pauses
                        if k != "quota":
                            ig_pause(pg, e, k)
                        log(f"story catch-up {pg}: Instagram limit ({k}) - no more story tries now:", str(e)[:150])
                        break
                    fk = f"f:{m.get('id')}"
                    n = int((shared.get(fk) or {}).get("n", 0)) + 1
                    shared[fk] = {"n": n, "page": pg, "at": now.isoformat()}
                    if n >= tries_max:      # owner 21 Nov: never tried every run (Trichy 20-21 Nov: 400+ tries made Instagram stop the page)
                        shared[m.get("id")] = shared[tkey] = {"story": "", "failed": str(e)[:150], "page": pg, "at": now.isoformat()}
                        log(f"story catch-up {pg}: post {m.get('id')} not shared ({str(e)[:150]}) - tried {n} times, given up")
                    else:
                        log(f"story catch-up {pg}: post {m.get('id')} not shared ({str(e)[:150]}) - tried again in a later run ({n}/{tries_max})")
        except Exception as e:
            log(f"story catch-up {pg} skipped:", str(e)[:200])
    try:
        SHARED.write_text(json.dumps(shared, indent=1), encoding="utf-8")
    except Exception as e:
        log("story list not saved:", e)


def story_image(jpg, dst):
    """9:16 story frame from a carousel slide: slide centred on a blurred, darkened copy of itself"""
    im = Image.open(jpg).convert("RGB")
    bg = im.resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    w = 1080
    h = round(im.height * w / im.width)
    if h > 1920:
        h = 1920
        w = round(im.width * h / im.height)
    fg = im.resize((w, h), Image.LANCZOS)
    bg.paste(fg, ((1080 - w) // 2, (1920 - h) // 2))
    bg.save(dst, "JPEG", quality=94)
    return dst


# ---------------------------------------------------------------- main flows
# owner 24 Nov: "any issue - retry 5 min after, max 3 times; still an issue - wait 15 min, retry 2 times" (then Hold + e-mail).
# The posting gap itself (5 minutes) is not changed. Instagram's own limits (daily 50, blocked, too many requests) keep their waits.
RETRY_MIN = 15      # owner 31 Dec: after ANY error nothing is tried again at once - the page waits 15 minutes (was 10)
CUT_RETRY_MIN = RETRY_MIN      # owner 21 Dec: a power cut that did not post is tried again every 15 minutes while its cut day is not over (the page keeps posting other news)
RETRY_PLAN_MIN = (RETRY_MIN,) * 5 + (60,)      # owner 27 Nov: after ANY error 5 tries 15 minutes apart (never at once), then one last try 1 hour later, then Hold


def _tries_file():
    return CACHE / f"_tries_{PAGE}.json"      # in poster/prebuilt: committed by the posting job


def _tries_load():
    try:
        return json.loads(_tries_file().read_text(encoding="utf-8"))
    except Exception:
        return {}


def _tries_save(st):
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        _tries_file().write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as x:
        log("tries not saved:", str(x)[:120])


def retry_waits(sid, now=None):
    """owner 27 Nov: a news in its 1-hour wait (after 5 failed tries 15 minutes apart) is not tried again before the hour is over"""
    now = now or datetime.now(timezone.utc)
    for f in CACHE.glob("_tries_*.json") if CACHE.exists() else []:
        try:
            st = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for k, v in st.items():
            if k.startswith(f"{sid}:") and v.get("until") and datetime.fromisoformat(v["until"]) > now:
                return True
    return False


def tries_clear(sid):
    st = _tries_load()
    if any(k.startswith(f"{sid}:") for k in st):
        _tries_save({k: v for k, v in st.items() if not k.startswith(f"{sid}:")})


# owner 30 Dec (Trichy RN-774, 27 times since 20 Dec on 6 pages): a news our own check refuses says nothing about Instagram - only this news waits,
# the page goes on with the next one (its pause also read 'Instagram's 24-hour post limit is used')
NEWS_ONLY = re.compile(r"^\s*(?:Fact check:|Reel check failed)|caption was too long", re.I)


def report_failure(row, kind, e):
    """owner 27 Nov: a news that could not be posted is tried again 15 minutes later, 5 times, then once more 1 hour later; only after
    that last try it goes on Hold (the sheet puts a story on Hold at its 3rd error report)"""
    sid = row.get("story_id")
    key = f"{sid}:{kind}"
    st = _tries_load()
    v = st.get(key) or {"n": 0}
    v["n"] = n = int(v.get("n", 0)) + 1
    if n <= len(RETRY_PLAN_MIN):
        wait = RETRY_PLAN_MIN[n - 1]
        until_min = CUT_RETRY_MIN if wait > RETRY_MIN and is_power_cut(row) and not power_cut_day_passed(row) else wait      # owner 21 Dec: a power cut whose day is not over waits 15 minutes, not 1 hour
        v.update(last=datetime.now(timezone.utc).isoformat(timespec="seconds"), error=str(e)[:300])
        own = bool(NEWS_ONLY.search(str(e)))
        if wait > RETRY_MIN or own:      # owner 27 Nov: the 1-hour wait is for THIS news only (retry_waits) - the page goes on posting other news
            v["until"] = (datetime.now(timezone.utc) + timedelta(minutes=until_min)).isoformat(timespec="seconds")
        st[key] = v
        _tries_save(st)
        if wait <= RETRY_MIN and not own:
            ig_pause(PAGE, e, "retry", minutes=wait)
        log(f"NOT POSTED {sid} {kind} (try {n} of {len(RETRY_PLAN_MIN) + 1}) - tried again in {until_min} minutes:", str(e)[:200])
        import errnote      # owner 26 Nov: every posting error is noted at once
        errnote.note("Instagram", sid, e, wait, PAGE)
        return
    if is_power_cut(row) and not power_cut_day_passed(row):
        # owner 17 Dec (Tirupur RN-813, the 17 Dec cut: Hold after 3 Instagram errors, and the next notice of the same cut was refused as its
        # duplicate - the cut was never posted): a power cut is never put on Hold while its day is not over - tried again every hour
        v.update(n=len(RETRY_PLAN_MIN), last=datetime.now(timezone.utc).isoformat(timespec="seconds"), error=str(e)[:300],
                 until=(datetime.now(timezone.utc) + timedelta(minutes=CUT_RETRY_MIN)).isoformat(timespec="seconds"))
        st[key] = v
        _tries_save(st)
        log(f"NOT POSTED {sid} {kind} (power cut, try {n}) - never on Hold before the cut day is over; tried again in {CUT_RETRY_MIN} minutes:", str(e)[:200])
        return
    st.pop(key, None)
    _tries_save(st)
    log(f"NOT POSTED {sid} {kind} after {n} tries - on Hold, the owner gets an e-mail:", str(e)[:200])
    import errnote
    errnote.note("Instagram", sid, f"on Hold after {n} tries: {e}", 0, PAGE)
    sent, res = 0, {}
    for _ in range(6):      # the sheet holds at its 3rd error report; owner 14 Dec: a report the bridge did not take is sent again
        res = bridge_post("error", {"row": row["row"], "page": PAGE, "kind": kind, "error": str(e)[:900]})
        if isinstance(res, dict) and res.get("ok") is False:
            time.sleep(15)
            continue
        sent += 1
        if sent >= 3:
            break
    if sent < 3:
        alert("Hold not saved", f"{sid} {kind}: the Sheet took {sent} of the 3 error reports ({str(res.get('error'))[:200]}) - "
              "the news is not on Hold and may be tried again")


def fail(row, kind, msg):
    log("NOT POSTED -", row["story_id"], msg)
    report_failure(row, kind, msg)


def still_needed(sid, page, kind):
    """last check right before publishing: the sheet may have changed while this slow job was building (row marked skipped / already posted),
    and another job may have posted the same news meanwhile (Instagram feeds of both pages and the Sheet are read again)"""
    try:
        rows = bridge_get("queue")["rows"]
    except Exception:
        try:
            time.sleep(20)
            rows = bridge_get("queue")["rows"]
        except Exception as e:      # owner 2 Nov (review): without the Sheet we cannot know it is not posted yet - wait for the next run
            log("Sheet not readable right before publishing - waits for the next run:", str(e)[:120])
            return False
    r = next((x for x in rows if x.get("story_id") == sid), None)
    if r is not None and kind == "reel":
        global ALL_ROWS
        try:
            fresh_rows = rows + [x for x in bridge_get("recent").get("rows", []) if x.get("story_id") not in {y.get("story_id") for y in rows}]
            ALL_ROWS = fresh_rows
        except Exception:
            pass
        IG_RECENT.clear()
        if not DRY:
            time.sleep(15)      # 14 Dec: Instagram's feed can lag a few seconds behind a post just made by a parallel job
        for pg in PAGES:      # the one page's Instagram feed is read again
            if r.get(pg + "_link") or LABEL[pg] in (r.get("reel_link") or ""):
                continue      # this story's own earlier post on that page is not a duplicate
            dup = ig_duplicate(r, pg)
            if dup:
                log(f"same news already on {LABEL[pg]} ({dup}) - not publishing", sid)
                return False
            if pg in IG_FEED_FAILED:      # owner 14 Dec: only the target page's feed holds a reel, at most FEED_FAIL_HOLD_MIN, never a power cut
                dup = local_duplicate(r, pg)
                if dup:
                    log(f"Instagram feed of {LABEL[pg]} not readable; the posted records have the same news ({dup}) - not publishing", sid)
                    return False
                if pg != page:
                    log(f"Instagram feed of {LABEL[pg]} not readable - checked by the posted records only (the reel is for {LABEL.get(page, page)})", sid)
                    continue
                waited = feed_failed_minutes(pg)
                if not is_power_cut(r) and waited < FEED_FAIL_HOLD_MIN:
                    log(f"Instagram feed of {LABEL[pg]} not readable for {waited:.0f} min - reel held, not posted blind "
                        f"(after {FEED_FAIL_HOLD_MIN} min it posts with the posted-records check)", sid)
                    return False
                if waited >= FEED_FAIL_HOLD_MIN:
                    alert("Instagram feed not readable", f"{LABEL[pg]}: the Instagram feed could not be read for {waited:.0f} min - {sid} "
                          "posted with the duplicate check from the posted records (poster/posted) only")
                else:
                    log(f"Instagram feed of {LABEL[pg]} not readable - power cut posted with the posted-records duplicate check", sid)
        why = skip_reason(r)
        if why.startswith("duplicate"):
            log(why, "- not publishing", sid)
            return False
    if r is None:
        return False
    if (r.get("review") or "").strip().lower() == "hold":
        return False
    if str(r.get("post_status") or "").strip().lower().startswith(("skipped", "expired")):
        return False
    if gap_not_over(r, page, fresh=kind == "reel"):
        return False
    if kind == "carousel":
        return not r.get(page + "_link")
    return LABEL[page] not in (r.get("reel_link") or "")


def gap_not_over(row, page, fresh=False):
    """owner 14 Dec (Coimbatore RN-1203 went out 12 minutes after RN-1200 with a 26-minute gap): the gap after the page's last post is
    checked AGAIN right before publishing - the check job chose this news minutes earlier and a parallel run may have posted since.
    Power cuts, urgent topics and news started by hand keep their bypass (gap_exempt). True = do not publish now (the next run posts it)."""
    if DRY or MANUAL or gap_exempt(row):
        return False
    try:
        spacing = gap_min(row, pacing.gap(None, max(1, READY_N[0]), CONFIG))
        if spacing <= 0:
            return False
        if not fresh:
            IG_RECENT.pop(page, None)      # the page's feed is read fresh, not from the check made before the build
        since = min(minutes_since_last_post(page), minutes_since_posted_record(page))
        if page in IG_FEED_FAILED and (CONFIG.get("posting") or {}).get("gap_for_all"):      # 31 Dec: a feed that is not readable tells nothing about the last post
            raise RuntimeError("the page's feed was not readable")
    except Exception as e:
        safe = bool((CONFIG.get("posting") or {}).get("gap_for_all"))      # owner 31 Dec: the hour is not known to be over - the next run looks again
        log("posting gap not checked again" + (" - not published now:" if safe else " (posting goes on):"), str(e)[:120])
        return safe
    if since < spacing:
        log(f"   {row.get('story_id')} gap not over right before publishing: last post on {page} {since:.0f} min ago, "
            f"gap {spacing:.0f} min - not published now, the next run posts it")
        return True
    why = cap_wait(row, page) if (CONFIG.get("posting") or {}).get("gap_for_all") else ""      # owner 31 Dec: the day's 15 too
    if why:
        log("  ", row.get("story_id"), "not published now:", why)
        return True
    return False


def minutes_since_posted_record(page):
    """minutes since the newest poster/posted record of this page in this checkout (1e9 when none) - a second source beside the feed"""
    try:
        every = bool((CONFIG.get("posting") or {}).get("gap_for_all"))      # 31 Dec: the gap is kept after EVERY post, a carousel or a gold rate too
        newest = max((f.name[:15] for f in POSTED_DIR.glob(f"*-{page}-*.json") if every or not re.search(r"rasipalan|gold|-CAR-", f.name, re.I)),
                     default="")
        if not newest:
            return 1e9
        t = datetime.strptime(newest, "%Y%m%d-%H%M%S").replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - t).total_seconds() / 60
    except Exception:
        return 1e9


def alert(title, msg):
    """owner 14 Dec: a reel published but not fully recorded, or an ERROR while posting, used to end in a green run. Shown as a red
    annotation at once and kept in ALERT_FILE; the workflow fails the run only at the very end, after every record is saved.
    Never raises."""
    msg = re.sub(r"\s+", " ", str(msg))[:300]
    print(f"::error title={title}::{msg}", flush=True)
    try:
        with open(ALERT_FILE, "a", encoding="utf-8") as f:
            f.write(f"{title}: {msg}\n")
    except Exception:
        pass


IG_LIMIT = int(os.environ.get("IG_DAILY_LIMIT", "50"))      # real Instagram limit per page per 24 h (feed posts AND stories count)
TOTAL = {}
SOFT_CAP = int(os.environ.get("DAILY_CAP", "24") or 24)      # owner 24 Dec: 24 on every district page. owner 14 Dec: the same 20 normal news a day as post.yml (DAILY_CAP) also where no workflow sets it (lowcar.yml: the carousel takes news 21-25 that cap_wait keeps back; the old default 44/25 never reached it)
if newsposter.on(CONFIG):      # owner 28 Dec: the poster day - 30 news
    SOFT_CAP = int(newsposter.settings(CONFIG).get("day_max", 30))
USED = {}


LIMIT = {}      # page -> True once Instagram's 24-hour publishing limit (50 posts per account) is reached


def ig_pause_file(page):
    return CACHE / f"_ig_paused_{page}.json"      # in poster/prebuilt: committed by the posting job, read by every later run


PAUSE_WHY = {"restricted": "Instagram restricted this account (check the Instagram app: Settings - Account status)", "block": "Instagram blocked publishing", "create": "Instagram's limit on new posts (too many made in 24 h)",
             "rate": "Instagram asked to slow down (too many requests)",
             "retry": "Instagram had a temporary error - posting again after 15 minutes"}


def ig_pause_kind(page):
    """the kind of this page's running pause ('' when none): block / create / rate / retry"""
    try:
        d = json.loads(ig_pause_file(page).read_text(encoding="utf-8"))
        if datetime.fromisoformat(d["until"]) > datetime.now(timezone.utc):
            return d.get("kind") or "block"
    except Exception:
        pass
    return ""


def ig_paused(page):
    """'' or why this page's Instagram publishing is paused (owner 21 Nov: a block, or one of Instagram's limits)"""
    try:
        d = json.loads(ig_pause_file(page).read_text(encoding="utf-8"))
        if datetime.fromisoformat(d["until"]) > datetime.now(timezone.utc):
            return f"{PAUSE_WHY.get(d.get('kind') or 'block', 'Instagram limit')} on {page} - paused until {d['until'][:16]} UTC"
    except Exception:
        pass
    return ""


def ig_pause(page, e, kind="block", minutes=None):
    """owner 21 Nov (Trichy: 5 reels in 3 minutes, then 'action is blocked' 2207051; later 400+ story tries, then 'Media Creation Limit
    Exceeded' 2207069): trying again every few minutes makes a block / limit longer - this page's Instagram posting waits
    (block: config ig_block_pause_hours 6; too many posts made: ig_create_pause_hours 6; too many requests: ig_rate_pause_min 60).
    Its news is posted after that, nothing is lost. A longer pause that is already running is never shortened."""
    try:
        import blockwait      # owner 27 Nov: a temporary block waits the time Instagram states, else 2 hours - no tries in between
        if kind == "retry":      # owner 23 Nov: a temporary error - wait, then post again (owner 27 Nov: 10 minutes x 5, then 1 hour, RETRY_PLAN_MIN)
            hours = float(minutes if minutes is not None else CONFIG.get("ig_retry_wait_min", RETRY_MIN)) / 60
        elif kind == "rate":
            hours = blockwait.wait_hours(e, float(CONFIG.get("ig_rate_pause_min", 120)) / 60)
        elif kind == "restricted":      # owner 24 Nov: checked again every 2 hours (a restriction can lift in hours)
            hours = blockwait.wait_hours(e, float(CONFIG.get("ig_restricted_pause_hours", 2)))
        elif kind == "create":
            hours = blockwait.wait_hours(e, float(CONFIG.get("ig_create_pause_hours", 2)))
        else:
            hours = blockwait.wait_hours(e, float(CONFIG.get("ig_block_pause_hours", 2)))
        until_dt = datetime.now(timezone.utc) + timedelta(hours=hours)
        try:
            old = json.loads(ig_pause_file(page).read_text(encoding="utf-8"))
            if datetime.fromisoformat(old["until"]) >= until_dt:
                LIMIT[page] = True
                return
        except Exception:
            pass
        until = until_dt.isoformat(timespec="seconds")
        CACHE.mkdir(parents=True, exist_ok=True)
        ig_pause_file(page).write_text(json.dumps({"until": until, "kind": kind, "why": str(e)[:300]}, indent=1), encoding="utf-8")
        LIMIT[page] = True
        word = "BLOCKED" if kind == "block" else "PAUSED"
        log(f"{word}: {PAUSE_WHY.get(kind, 'Instagram limit')} on {page} - its posting pauses {hours:g} h (until {until[:16]} UTC), news waits")
    except Exception as x:
        log("pause not saved:", str(x)[:150])


def is_blocked(e):
    t = str(e).lower()
    return "2207051" in t or "action is blocked" in t


def ig_limit_kind(e):
    """owner 21 Nov (Trichy 20-21 Nov: the story catch-up tried every run - 'Fatal', then 'Application request limit reached', then
    'Media Creation Limit Exceeded' 2207069 from 10:30 IST, after which no reel could be made): which Instagram limit refused this.
    '' not a limit | 'block' publishing blocked (2207051) | 'create' too many posts made in 24 h (2207069) |
    'quota' the 50 posts of 24 h are used (2207042) | 'rate' too many requests (code 4 / 9 / 17 / 32 / 613, 80002)"""
    t = str(e).lower()
    if "2207050" in t or "user access is restricted" in t or "account is restricted" in t:
        return "restricted"      # owner 24 Nov: from 05:13 IST Meta answered "The Instagram account is restricted" on 7 pages - every news
        #                          was tried 3 times and put on Hold (18 e-mails); now the page waits and its news stays in the queue
    if "2207051" in t or "action is blocked" in t:
        return "block"
    if "2207069" in t or "media creation limit" in t or "allowed to be created" in t:
        return "create"
    if "2207042" in t or "publish limit" in t or "publishing limit" in t or ("maximum number of" in t and "posts" in t):
        return "quota"
    if ("request limit reached" in t or "too many calls" in t or "too many actions" in t or "80002" in t
            or any(f"'code': {c}," in t for c in (4, 9, 17, 32, 613))):
        return "rate"
    return ""


def is_limit_error(e):
    k = ig_limit_kind(e)
    if k == "restricted":      # owner 24 Nov: not a limit - retried like any problem (RETRY_PLAN_MIN), then Hold
        return False
    if k in ("block", "create", "rate"):      # owner 21 Nov: these wait like the daily limit (never "tried again in the next run" every few minutes)
        ig_pause(PAGE, e, k)
    return bool(k)


def is_transient(e):
    """Instagram / network trouble that goes away by itself: the story is tried again in the next run, nothing is marked failed"""
    t = str(e).lower()
    return ("'is_transient': true" in t or "request limit reached" in t or "'code': 4," in t or "'code': 17," in t or "'code': 32," in t
            or "please retry" in t or "timed out" in t or ("connection" in t and "error" in t) or "server error" in t)


def limit_reached(page):
    """True when this page already used its 50 API posts of the last 24 h. The only reason a prepared story is held back (it is posted later,
    nothing is marked failed)."""
    if page in LIMIT:
        return LIMIT[page]
    why = ig_paused(page)
    if why:      # owner 21 Nov: the page's Instagram publishing is paused after a block
        log(why)
        LIMIT[page] = True
        return True
    LIMIT[page] = False
    if DRY:
        return False
    try:
        token = bridge_get("token", page=page)["token"]
        uid, _ = ig_account(token)
        d = ig("GET", f"{uid}/content_publishing_limit", token, fields="quota_usage,config")
        row = (d.get("data") or [{}])[0]
        used, total = int(row.get("quota_usage", 0)), int((row.get("config") or {}).get("quota_total", 50) or 50)
        total = min(total, IG_LIMIT)      # the API says 100, but Instagram blocked the Namakkal page at 50/100 (25 Oct)
        USED[page] = used
        TOTAL[page] = total
        log(f"publishing quota {page}: {used}/{total}")
        LIMIT[page] = used >= total
    except Exception as e:
        log("quota check failed (posting goes on):", e)
    return LIMIT[page]


IG_RECENT = {}   # page -> [(iso time, caption)] of the page's latest Instagram posts


def ig_recent(page):
    """last ~50 posts of the page read from Instagram itself (the sheet can miss posts made by hand or by an older run)"""
    if page in IG_RECENT:
        return IG_RECENT[page]
    IG_RECENT[page] = []
    if DRY:
        return []
    for attempt in (1, 2):      # 14 Dec: a failed read used to let the post go on blind (RN-1184 / RN-1193 - the same accident twice)
        try:
            token = bridge_get("token", page=page)["token"]
            uid, _ = ig_account(token)
            d = ig("GET", f"{uid}/media", token, fields="caption,timestamp", limit=50)
            IG_RECENT[page] = [(m.get("timestamp") or "", m.get("caption") or "") for m in d.get("data") or []]
            IG_FEED_FAILED.discard(page)
            feed_fail_note(page, False)
            log(f"instagram duplicate check {page}: {len(IG_RECENT[page])} recent posts read")
            return IG_RECENT[page]
        except Exception as e:
            log(f"instagram duplicate check {page} failed (try {attempt}):", str(e)[:160])
            if attempt == 1:
                time.sleep(20)
    IG_FEED_FAILED.add(page)      # the feed could not be read: a reel is held (not posted blind) - the next run checks again
    feed_fail_note(page, True)
    return IG_RECENT[page]


IG_FEED_FAILED = set()      # pages whose Instagram feed could not be read right before a publish
FEED_FAIL_HOLD_MIN = 30      # owner 14 Dec: a page's unreadable feed holds its normal reels at most 30 min, then they post (posted-records check + alert)


FEED_FAIL_DIR = CACHE      # in poster/prebuilt: committed by the posting job, read by the next runs


def feed_fail_file(page):
    return FEED_FAIL_DIR / f"_ig_feed_failed_{page}.json"


def feed_fail_note(page, failed):
    """owner 14 Dec: remember since when this page's Instagram feed cannot be read (a failure after an hour without one starts a new
    count); a read that works clears it. Never raises."""
    if os.environ.get("PYTEST_CURRENT_TEST") and FEED_FAIL_DIR == CACHE:
        return      # a test never writes into the real poster/prebuilt
    try:
        f = feed_fail_file(page)
        if not failed:
            if f.exists():
                f.unlink()
            return
        now = datetime.now(timezone.utc)
        try:
            st = json.loads(f.read_text(encoding="utf-8"))
            if (now - datetime.fromisoformat(st["last"])).total_seconds() > 3600:
                st = {"since": now.isoformat(timespec="seconds")}
        except Exception:
            st = {"since": now.isoformat(timespec="seconds")}
        st["last"] = now.isoformat(timespec="seconds")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(st), encoding="utf-8")
    except Exception:
        pass


def feed_failed_minutes(page):
    """minutes this page's Instagram feed has been unreadable without a break (0 when not known)"""
    try:
        st = json.loads(feed_fail_file(page).read_text(encoding="utf-8"))
        return max(0.0, (datetime.now(timezone.utc) - datetime.fromisoformat(st["since"])).total_seconds() / 60)
    except Exception:
        return 0.0


def local_duplicate(row, page):
    """owner 14 Dec: the duplicate check from this checkout's own posted records (poster/posted, last 3 days) when the page's Instagram
    feed cannot be read - the same rules as ig_duplicate. The story's own earlier record is not a duplicate."""
    recent = []
    try:
        for f in sorted(POSTED_DIR.glob("*.json"), reverse=True)[:120]:
            if re.search(r"rasipalan|gold|-CAR-", f.name, re.I):
                continue
            rec = json.loads(f.read_text(encoding="utf-8"))
            if rec.get("story") and rec.get("story") == row.get("story_id"):
                continue
            head = str(rec.get("headline") or "").strip()
            recent.append((rec.get("at") or "", (head + "\n" + str(rec.get("caption") or "")).strip()))
    except Exception:
        pass
    return ig_duplicate(row, page, recent) if recent else ""


def _ig_dup_for_check(row, page):
    """the same Instagram-duplicate rule as run_story (owner reels and a page's own earlier half-post are never duplicates)"""
    try:
        if json.loads(row.get("slides_spec") or "{}").get("ready_reel") or row.get(page + "_link") or row.get("reel_link"):
            return ""
        return ig_duplicate(row, page)
    except Exception:
        return ""


def minutes_since_last_post(page):
    """minutes since this page's newest Instagram post (1e9 when unknown) - owner 2 Nov: posts are spread, never a burst"""
    try:
        ts = max((t for t, _ in ig_recent(page) if t), default="")
        if not ts:
            return 1e9
        t = datetime.fromisoformat(ts.replace("+0000", "+00:00"))
        return (datetime.now(timezone.utc) - t).total_seconds() / 60
    except Exception:
        return 1e9


def _within_days(ts, days):
    """the post of time `ts` is at most `days` days old (unknown = yes)"""
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(str(ts).replace("+0000", "+00:00").replace("Z", "+00:00"))).total_seconds() <= days * 86400
    except Exception:
        return True


def checked_text(row, page):
    """the row with the text an earlier run already compared with its article (CACHE): what the post will really say. Owner 31 Dec (Trichy RN-784 = RN-785, one
    Srirangam power cut): the filed headline had the wrong cut day, the fact check put it right, and the double check still compared the filed one"""
    for p in dict.fromkeys([page] + list(pages_of(row) or [])):
        try:
            saved = json.loads((CACHE / f"{row['story_id']}_{p}_text.json").read_text(encoding="utf-8"))
            return dict(row, **{k: saved[k] for k in ("headline_ta", "reel_script", "caption") if saved.get(k)})
        except Exception:
            continue
    return row


def ig_duplicate(row, page, recent=None):
    """the story id/time of a recent Instagram post of this page that is the same news, else '' (recent: [(time, caption)] instead of
    the page's feed - local_duplicate)"""
    import freshness
    row = checked_text(row, page)      # owner 31 Dec
    if freshness.owner_follow_up(row):      # owner 28 Nov: a follow-up the owner added in the backend
        return ""
    ta, en = (row.get("headline_ta") or "").strip(), (row.get("headline_en") or "").strip().lower()
    for ts, cap in (ig_recent(page) if recent is None else recent):
        head = cap.strip().split("\n")[0]
        if hasattr(freshness, "cancel_differs") and freshness.cancel_differs(ta or row.get("caption") or "", head):
            continue      # owner 11 Nov: a power cut and its cancellation / change are different news
        if is_power_cut(row) and bool(POWER_CUT.search(head)) and len(str(row.get("reel_script") or row.get("caption") or "")) >= 40 and len(cap.strip()) >= 40:
            # owner 14 Dec (Coimbatore RN-1208, Sultanpet 15 Dec, never posted: 'already on Instagram' as RN-1198 / RN-1205): every cut
            # of a day now opens '<district> ... நாளை (டிசம்பர் 15) மின்தடை', so two power cuts are judged by cut day + AREAS only -
            # a notice that adds an area / substation is news (the same rule as the power-cut job, duplicates per area + day);
            # with no full text to compare (headline only) the old same-day + same-place check below still decides
            if freshness.same_cut_areas(head, cap, ts, ta, row.get("reel_script") or row.get("caption") or "",
                                        row.get("published") or row.get("researched")):
                return ts
            continue
        if ta and freshness.similar(head[:len(ta) + 8], ta, 0.62, ts):
            return ts
        if en and freshness.similar(cap.strip()[:len(en) + 8].lower(), en, 0.65, ts):
            return ts
        if ta and freshness.same_step(head, cap, ta) and _within_days(ts, 2):      # owner 30 Dec: the same step of a running case from another paper
            return ts
        if ta and freshness.same_power_cut(head, ts, ta, row.get("published") or row.get("researched")):      # owner 30 Oct: same cut day + same place
            return ts
        if ta and freshness.same_cut_areas(head, cap, ts, ta, row.get("reel_script") or row.get("caption") or "",
                                           row.get("published") or row.get("researched")):      # owner 11 Dec: the same areas, worded differently
            return ts
        # the whole caption of this story against the page's recent captions (stems of the first 40 words): same news worded differently
        mine = (row.get("caption") or "").strip()
        if len(mine) > 80 and len(cap.strip()) > 80 and not freshness._cutdate().both_cuts(mine, cap):      # owner 11 Dec: two power cuts = cut day + places only
            def stems(t):
                return {w[:5] for w in re.findall(r"[\u0B80-\u0BFF]{3,}", t)[:40]}
            a, b = stems(mine), stems(cap)
            if a and b and len(a & b) / min(len(a), len(b)) >= 0.7 and not freshness.different_numbers(ta or mine[:120], head):
                return ts
    return ""


MANUAL = os.environ.get("MANUAL", "") == "1"      # owner 22 Nov: this job e-mails the reel for a manual post instead of posting
MANUAL_PAGE = os.environ.get("MANUAL_PAGE", "").strip()
MANUAL_FILE = ROOT / "poster" / "manual_sent.json"      # page:story -> first seen ready / queued / sent (committed)
MANUAL_AFTER_H = 3      # a ready news not posted after 3 hours goes to the owner's e-mail
MANUAL_DAY_MAX = 20     # at most 20 such e-mails a day (Gmail's daily sending limit is about 100)


def manual_state():
    try:
        return json.loads(MANUAL_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def manual_save(st):
    try:
        cut = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
        st = {k: v for k, v in st.items() if str(v.get("first", "")) >= cut}
        MANUAL_FILE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:
        log("manual-post list not saved:", str(e)[:120])


def manual_due(rows, posting_now, now=None):
    """owner 22 Nov: ready news a page cannot post - Instagram paused / limit reached, or still not posted 3 hours after it was ready.
    [(story, page)] to e-mail now (at most 4 per run, 20 a day, each news once)."""
    if DRY or PREBUILD or quiet_now():
        return []
    if os.environ.get("GITHUB_ACTIONS") != "true" and MANUAL_FILE == ROOT / "poster" / "manual_sent.json":
        return []      # only the posting job keeps this list (a local test run never touches it)
    now = now or datetime.now(timezone.utc)
    day = now.astimezone(IST).strftime("%Y-%m-%d")
    st = manual_state()
    sent_today = sum(1 for v in st.values() if v.get("day") == day)
    out = []
    for r in pick_all(rows):
        sid = r.get("story_id")
        for p in pages_of(r):
            if page_done(r, p) or sid in posting_now:
                continue
            v = st.setdefault(f"{p}:{sid}", {"first": now.isoformat(timespec="seconds")})
            if v.get("sent") and (v.get("video", True) or v.get("resent")):      # owner 22 Nov: sent without its video - once more
                continue
            if int(v.get("tries", 0)) >= 3:
                continue
            if v.get("queued") and now - datetime.fromisoformat(v["queued"]) < timedelta(minutes=60):
                continue      # its e-mail job is running
            why = ("" if ig_pause_kind(p) == "retry" else ig_paused(p)) or ("Instagram's 24-hour post limit is reached" if LIMIT.get(p) else "")      # owner 23 Nov: a 10-minute wait is no reason for a manual e-mail
            if not why and now - datetime.fromisoformat(v["first"]) >= timedelta(hours=MANUAL_AFTER_H):
                why = f"ready for more than {MANUAL_AFTER_H} hours and still not posted"
            if why and sent_today + len(out) < MANUAL_DAY_MAX and len(out) < 4:
                v.update(queued=now.isoformat(timespec="seconds"), why=why)
                out.append((sid, p))
    manual_save(st)
    if out:
        log("manual post e-mail (the page cannot post them):", [f"{p}:{s}" for s, p in out])
    return out


def email_copy(path, limit=15 * 1024 * 1024):
    """owner 22 Nov: a full-quality reel is too big for an e-mail - a 720p copy that fits (same picture and sound); None if it cannot"""
    import shutil
    if not path or not os.path.exists(path):
        return None
    if os.path.getsize(path) <= limit:
        return path
    ff = shutil.which("ffmpeg")
    if not ff:
        return None
    for crf in (28, 32, 36):
        out = Path(path).with_name(Path(path).stem + f"_email{crf}.mp4")
        try:
            subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(path), "-vf", "scale=720:-2", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", str(crf), "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(out)], check=True, timeout=600)
        except Exception as e:
            log("e-mail copy of the reel not made:", str(e)[:150])
            return None
        if out.exists() and os.path.getsize(out) <= limit:
            return str(out)
    return None


def manual_email(row, sid, media, caption):
    """the reel file attached + caption with hashtags + first comment, to the owner's e-mail (Promo Hub). Never posts anything."""
    import base64
    import html as _h
    import promo
    st = manual_state()
    key = f"{PAGE}:{sid}"
    v = st.setdefault(key, {"first": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    try:
        reel = media.get("reel") or ""
        path = localmedia.get(reel) or (localmedia.download(reel, f"{sid}.mp4") if str(reel).startswith("http") else None)
        name = f"{PAGE.title()} 360"
        com = source_comment(row) if CONFIG.get("first_comment", False) else ""
        src = str(row.get("source") or "").strip()
        head = str(row.get("headline_ta") or sid)
        attach, note = None, "the reel video is attached to this e-mail"
        small = email_copy(path)      # owner 22 Nov: a 720p copy - the full reel is too big for an e-mail
        if small:
            attach = {"name": f"{PAGE}_{sid}.mp4", "type": "video/mp4", "data": base64.b64encode(Path(small).read_bytes()).decode()}
        else:
            note = "the reel video could not be attached (" + ("too large" if path else "not built") + ")"
        text = (f"Please post this news on {name} by hand - the page could not post it: {v.get('why') or 'not posted'}.\n\n"
                f"1. Video: {note}.\n\n2. Caption (copy all, hashtags included):\n\n{caption}\n\n"
                + (f"3. First comment (post it right after the reel):\n\n{com}\n\n" if com else "")
                + (f"Source: {src}\n" if src else "")
                + "\nAfter you post it, the automatic posting sees it on Instagram and will not post it again.")
        promo.hub_post("digest", {"subject": f"[{name} MANUAL POST] {sid} - {head}"[:180], "text": text,
                                  "html": "<pre style='white-space:pre-wrap;font-family:Arial,sans-serif;font-size:14px'>" + _h.escape(text) + "</pre>",
                                  "attachment": attach})
        v.update(sent=datetime.now(timezone.utc).isoformat(timespec="seconds"), day=datetime.now(IST).strftime("%Y-%m-%d"),
                 video=bool(attach), resent=bool(v.get("sent")))
        log("MANUAL POST e-mail sent:", PAGE, sid, "-", note)
    except Exception as e:
        v["tries"] = int(v.get("tries", 0)) + 1
        log("manual post e-mail not sent (tried again later):", str(e)[:200])
    manual_save(st)
    return [("manual", sid)]


def run_story(row):
    """every page named in post_to gets its own carousel + reel (own logo and follow line), one page after the other"""
    done = []
    for pg in pages_of(row):
        if page_done(row, pg):
            continue
        try:
            owner_reel = bool(json.loads(row.get("slides_spec") or "{}").get("ready_reel"))
        except Exception:
            owner_reel = False
        # owner-made reels (e-mailed) are posted without the duplicate check (owner decision, 24 Oct); own earlier half-post is not a duplicate
        dup = "" if (owner_reel or row.get(pg + "_link") or row.get("reel_link")) else ig_duplicate(row, pg)
        if dup:
            log("SKIP instagram duplicate:", row.get("story_id"), pg, "already posted", dup)
            continue
        if MANUAL and MANUAL_PAGE and pg != MANUAL_PAGE:      # owner 22 Nov: the manual-post e-mail is for this page only
            continue
        if limit_reached(pg) and not MANUAL:
            log("LIMIT: 24-hour Instagram post limit reached for", pg, "- ", row.get("story_id"), "waits")
            continue
        why_cap = "" if MANUAL or limit_reached(pg) is not False else cap_wait(row, pg)      # owner 12 Dec: 20 + 5 must-go, max 25
        if why_cap:
            log("CAP:", why_cap, "-", row.get("story_id"), "waits")
            continue
        done += run_story_page(row, pg) or []
    return done


def run_ready_reel(row, page):
    """a reel video + caption made by the owner: post it as it is (after the Instagram duplicate check in run_story). No rebuild, no voice."""
    global PAGE, LOGO, TAG
    PAGE = page
    LOGO = KIT / f"logo_{PAGE}.png"
    TAG = "#Trichy360"
    sid = row["story_id"]
    if PREBUILD:
        return []
    if LABEL[page] in (row.get("reel_link") or ""):
        return []
    try:
        url = bare_link(json.loads(row["images"])[0])
        # owner reels are posted as they are (owner decision, 24 Oct): no technical checks
        caption = (row.get("caption") or "").strip()     # the .md caption exactly as the owner wrote it
        if rule_stop(row, caption, page):
            return []
        if DRY:
            log("DRY RUN ready reel - not publishing", sid, url)
            bridge_post("posted", {"row": row["row"], "page": PAGE, "kind": "reel", "dry_run": True, "permalink": "", "media_urls": [url],
                                   "caption": caption, "voice": "ready-made", "collab": False, "checks": "ready reel"})
            return []
        if not still_needed(sid, PAGE, "reel"):
            log("ready reel no longer needed (sheet changed) - not publishing", sid, PAGE)
            return []
        token = bridge_get("token", page=PAGE)["token"]
        global COLLAB
        COLLAB = collab_page(row, PAGE)
        mid, link, collab_ok, why = publish_reel(token, url, caption, bool(COLLAB), "")
        log("ready reel posted", sid, link)
        record_posted(sid, row, link, "ready reel", mid, caption)      # owner 21 Nov: for the posted report
        try:
            publish_story(token, url, "video", row)
        except Exception as e:
            log("story not made (post itself is fine):", e)
        share_facebook(sid, "reel", [url], caption, row=row)
        bridge_post("posted", {"row": row["row"], "page": PAGE, "kind": "reel", "permalink": link, "media_id": mid, "media_urls": [url],
                               "caption": caption, "voice": "ready-made", "collab": False, "checks": "ready reel posted as received (owner verified; no duplicate check)",
                               "quiet": posted_quiet()})
        first_comment(token, mid, sid, row)      # owner 21 Nov: the owner's own reel gets the source comment too (when its source is known)
        return [("reel", link)]
    except Exception as e:
        if is_limit_error(e):
            LIMIT[PAGE] = True
            log("LIMIT: Instagram post limit hit while posting ready reel", sid, "- waits, not a failure")
        else:
            log("ERROR ready reel", sid, e)
            alert(f"ERROR ready reel {sid}", e)
            report_failure(row, "reel", e)
    return []


class _NoVoiceLookup(Exception):
    """owner 14 Dec: the v4 reel design always uses the voice model (no recorded voice is looked up)"""


def to_website(row, link):
    """owner 27 Oct: every posted story goes to the website at once - from a reel and (29 Dec) also from a poster or picture post, which has no reel
    that would send it: since the posters began on 28 Dec their news never reached the site. A website problem never stops posting."""
    try:
        import website
        k = comment_kind(row)      # owner 26 Nov: the website shows the same safe line as the source comment
        row["_safe_kind"] = k["kind"] + ("+not_guilty" if k["not_guilty"] else "")
        link = link if "/reel/" in str(link) else ""      # the site shows only a reel link: a poster keeps the reel link another page already has
        website.send(row, link)
    except Exception as e:
        log("website step skipped:", str(e)[:150])


def told_in_general(row, spec):
    """owner 2 Jan 2027: the checked text of an earlier run, and the text after the fact check and the proofread, goes through the code repairs once more (an
    accused person's area or age, a name); a text that changed gets a new voice and new cards, because the key of the made files is made from the text"""
    try:
        import known_issues
        new = known_issues.repair(known_issues.repair(row))      # a sentence put right by one rule can show the next one
        new = {k: new[k] for k in ("headline_ta", "reel_script", "caption", "slides_spec") if new.get(k) and new[k] != row.get(k)}
        if "slides_spec" in new and json.loads(new["slides_spec"]) == json.loads(row["slides_spec"]):
            del new["slides_spec"]      # only written in another way
        if new:
            log("told in general before posting:", ", ".join(new))
            row.update(new)
            day, spec = spec.get("date"), json.loads(row["slides_spec"])
            _digits_in_spec(spec)
            spec["date"] = day
    except Exception as e:
        log("last text repair skipped:", str(e)[:120])
    return spec


def run_story_page(row, page):
    """Build the carousel and the reel, run every check, and only then publish (carousel first, then reel)."""
    global PAGE, LOGO, TAG
    import verify
    sid = row["story_id"]
    sys.path.insert(0, str(ROOT / "research_free"))
    import names      # full place names + spoken words for the voice, also for stories written earlier
    row["reel_script"] = names.parties(names.full_places(row.get("reel_script") or ""))      # owner 14 Dec: roles are expanded only in the voice (reel4), never written back into the script or subtitles
    row["caption"] = names.parties(names.full_places(row.get("caption") or ""))      # owner 13 Dec: one undotted party name form
    row["slides_spec"] = names.parties(names.full_places(row["slides_spec"]), short=True)
    if row.get("headline_ta"):
        row["headline_ta"] = names.parties(row["headline_ta"])
    fix_row_days(row)      # owner 14 Dec: day words of every field as dates (published day)
    try:      # owner 30 Oct: repairable known issues (card cut mid-phrase, a sentence said twice, a sentence about 'the article') are fixed, not lost
        import known_issues
        rep = known_issues.repair(row)
        if any(rep.get(k) != row.get(k) for k in ("headline_ta", "reel_script", "caption", "slides_spec")):
            log("known issues repaired before posting")
        row.update({k: rep[k] for k in ("headline_ta", "reel_script", "caption", "slides_spec") if rep.get(k)})      # owner 31 Dec: the headline too (a name in it)
    except Exception as e:
        log("known-issue repair skipped:", e)
    spec = json.loads(row["slides_spec"])
    if spec.get("ready_reel"):
        return run_ready_reel(row, page)
    _digits_in_spec(spec)
    spec["date"] = chip_date(row)  # date shown on poster/reel = actual posting date (IST); a power cut shows its CUT day
    global LOC_ID
    LOC_ID = pick_location(row, spec) if CONFIG.get("location_tags", False) else ""
    if LOC_ID:
        log("location tag:", LOC_ID)
    # owner 25 Oct: text problems are fixed automatically, the story is never skipped for them
    clean_caption(row)      # fixes row['caption'] in place
    problems = check_text(row, spec)
    if problems:
        log("text fixed automatically:", "; ".join(problems))
    # the checked text of an earlier run (fact-check corrections + Tamil proofread) is reused, so a retry posts exactly the same words
    tc = CACHE / f"{sid}_{page}_text.json"
    text_done = False
    try:
        saved = json.loads(tc.read_text(encoding="utf-8"))
        row.update({k: saved[k] for k in ("headline_ta", "reel_script", "caption", "slides_spec") if saved.get(k)})
        spec = json.loads(row["slides_spec"])
        _digits_in_spec(spec)
        spec["date"] = chip_date(row)
        text_done = True
        log("checked text of an earlier run reused")
        spec = told_in_general(row, spec)
    except Exception:
        pass
    if not DRY and not text_done:
        try:
            import factgate
            notes = factgate.check(row)      # second fact check: only problems a second model can prove from the article are returned
            if notes:
                # a confirmed false / invented detail is corrected first; the story is held only when it cannot be corrected
                # (a correct story is never stopped; FACTGATE_HOLD=0 = post anyway, as before 26 Oct)
                log("fact-check problems:", str(notes)[:300])
                fixed = factgate.fix(row, notes)
                if fixed:
                    row.update(fixed)
                    row["reel_script"] = names.full_places(row["reel_script"])
                    row["caption"] = names.full_places(row["caption"])
                    row["slides_spec"] = names.full_places(row["slides_spec"])
                    spec = json.loads(row["slides_spec"])
                    _digits_in_spec(spec)
                    spec["date"] = chip_date(row)
                    clean_caption(row)
                    check_text(row, spec)
                    log("fact-check problems corrected automatically")
                elif os.environ.get("FACTGATE_HOLD", "1") != "0":
                    PAGE = page
                    return fail(row, "reel", "Fact check: could not correct " + "; ".join(notes)[:700])
                else:
                    log("fact-check problems not corrected (FACTGATE_HOLD=0, posting goes on)")
        except Exception as e:
            log("fact-check unavailable (posting goes on):", str(e)[:120])
    if not text_done:
        try:      # last Tamil spelling / grammar / sentence check of everything that goes out
            import tamilcheck
            if tamilcheck.proofread(row, log):
                spec = json.loads(row["slides_spec"])
                _digits_in_spec(spec)
                spec["date"] = chip_date(row)
        except Exception as e:
            log("Tamil proofread failed (posting goes on):", str(e)[:120])
        try:      # owner 29 Dec: the second fact check and the proofread changed the text - it is compared with its article once more (sourcematch.py)
            import sourcematch
            wrong = [] if "backend owner text" in str(row.get("notes") or "").lower() else sourcematch.last(row, log)
            if row.get("slides_spec"):
                spec = json.loads(row["slides_spec"])
                _digits_in_spec(spec)
                spec["date"] = chip_date(row)
            if wrong:
                log("not as in the article:", str(wrong)[:300])
                if not DRY and os.environ.get("FACTGATE_HOLD", "1") != "0":
                    PAGE = page
                    return fail(row, "reel", "Fact check: could not correct " + "; ".join(wrong)[:700])
        except Exception as e:
            log("source match check failed (posting goes on):", str(e)[:120])
        spec = told_in_general(row, spec)
        try:
            if DRY:
                raise RuntimeError("test run: not saved (the real run fact-checks first)")
            CACHE.mkdir(parents=True, exist_ok=True)
            tc.write_text(json.dumps({k: row.get(k) for k in ("headline_ta", "reel_script", "caption", "slides_spec")}, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            log("checked text not saved:", e)
        if not (DRY or PREBUILD or row.get(page + "_link") or row.get("reel_link")):      # owner 31 Dec: the corrected text may be a news that is already out
            dup = ig_duplicate(row, page)
            if dup:
                log("SKIP instagram duplicate (corrected text):", sid, page, "already posted", dup)
                return []
    PAGE = page
    LOGO = KIT / f"logo_{PAGE}.png"
    TAG = "#Trichy360"
    os.environ["PAGE_KEY"] = PAGE
    global COLLAB
    COLLAB = collab_page(row, PAGE)
    collab = bool(COLLAB)      # always False for Trichy 360 (no collaborator page)
    log(f"posting on {LABEL[PAGE]} with the {PAGE} logo" + (f", {LABEL[COLLAB]} invited as collaborator" if COLLAB else ""))
    if rule_mend(row):
        spec = json.loads(row["slides_spec"])
        _digits_in_spec(spec)
        spec["date"] = chip_date(row)
    caption = final_caption(row)
    if rule_stop(row, caption, page):
        return []
    global PROMO_NOW
    PROMO_NOW = None
    as_poster = poster_format(row) and LABEL[PAGE] not in (row.get("reel_link") or "")      # owner 27 Dec
    if _POSTER.get("why"):
        log(f"format: {'poster' if as_poster else 'reel'} - {_POSTER['why']}")
    try:      # owner 20 Nov: an APPROVED promotion for this page today puts its ad on this reel (no hub / no promotion: nothing changes)
        import promo
        PROMO_NOW = promo.active_for(PAGE, priority=promo.safe_bool(is_priority_news, row))
        if PROMO_NOW:
            caption = fit_caption(promo.with_line(caption, PROMO_NOW))      # the caption says it is an ad; its own cache key too
            log(f"promotion {PROMO_NOW.get('id')} ({PROMO_NOW.get('brand')}): its ad goes on this reel")
    except Exception as e:
        log("promotion check skipped:", str(e)[:150])
    work = OUT / sid
    key = cache_key(row, spec, caption)
    cached = None if PREBUILD else load_cache(sid, key)
    if PREBUILD and igdirect.ready(PAGE):      # owner 21 Nov: a page that sends files makes its reel right before posting
        log("prebuild skipped:", sid, "- this page sends its reels to Instagram as files (no Cloudinary copy is made ahead)")
        return []
    if as_poster and PREBUILD:
        log("prebuild skipped:", sid, "- a poster is made in seconds, right before posting")
        return []
    poster_jpgs = make_poster(row, spec, caption, work) if as_poster else []
    if poster_jpgs:
        cached = None      # owner 28 Dec: a reel made ahead (before the poster day) never takes the place of the poster; it is kept for when no poster can be made
    if cached:
        log("prebuilt carousel + reel found - publishing without rebuilding")
    as_poster = bool(poster_jpgs)
    images = [] if cached or as_poster else fetch_images(row, work)
    need_carousel, need_reel = False, LABEL[PAGE] not in (row.get("reel_link") or "")      # Trichy 360: reel only, no carousel
    picture_post = backend_format(row)      # owner 28 Nov: "post" (one poster) or "carousel" (2+ slides) chosen in the backend - no reel
    if as_poster:
        need_carousel, need_reel, picture_post = True, False, "poster"
    elif picture_post:
        need_carousel, need_reel = not row.get(PAGE + "_link"), False
        if not cached and len(images) == 1:      # the slide maker wants a second picture for the detail slides: the same one
            try:
                dup = images[0].with_name("img2.jpg")
                dup.write_bytes(images[0].read_bytes())
                images.append(dup)
            except Exception as e:
                log("second picture for the slides not made:", str(e)[:100])
    jpgs = mp4 = None
    reel_cover = None
    voice_file = None
    rs = None
    checks = []

    # 1. build everything (nothing is published yet)
    if cached:
        checks = list(cached.get('checks') or [])
    else:
        try:
            if need_reel and views_test_on() and not is_shutdown(row):      # owner 26 Nov (Trichy views test): short reels
                maxw = int((CONFIG.get("reach") or {}).get("script_max_words") or 75)
                sc_ = row.get("reel_script") or ""
                wc_ = len(sc_.split())
                if wc_ > maxw + 5:      # a story written before the test: the least important sentences move to the caption
                    shorter, dropped = shorten_script_detail(sc_, (maxw + 5) / wc_)
                    if shorter != sc_:
                        caption = add_to_caption(caption, dropped)
                        row["reel_script"] = shorter
                        log(f"views test: reel script shortened from {wc_} to {len(shorter.split())} words (the caption keeps every fact)")
                        checks.append(f"reel script shortened for the views test (was {wc_} words)")
            if need_reel and not is_power_cut(row) and not CUT_WORDS.search(" ".join(str(row.get(k) or "") for k in ("headline_ta", "headline_en", "tamil_headline", "category")) + " " + str(row.get("reel_script") or "")[:160]):      # owner 20 Dec: 40-45 s reels; a power cut keeps EVERY area
                maxw45 = int((CONFIG.get("reach") or {}).get("script_max_words") or 66)
                sc45 = row.get("reel_script") or ""
                for _ in range(2):      # a story written before (66-103 words): the least important sentences move to the caption
                    cur = row.get("reel_script") or ""
                    if len(cur.split()) <= maxw45 + 5:
                        break
                    shorter, dropped = shorten_script_detail(cur, (maxw45 + 3) / len(cur.split()))
                    if shorter == cur:
                        break
                    caption = add_to_caption(caption, dropped)
                    row["reel_script"] = shorter
                if row.get("reel_script") != sc45:
                    log(f"45 s reel: script shortened from {len(sc45.split())} to {len(row['reel_script'].split())} words (the caption keeps every fact)")
                    checks.append(f"reel script shortened to 40-45 s (was {len(sc45.split())} words)")
            if need_reel:
                rs = reel_spec(row, spec, images)
            spec = verify.clean_obj(spec)      # owner 25 Oct: broken Tamil is cleaned, never a reason to skip
            if rs:
                rs = verify.clean_obj(rs)
            probs = verify.check_texts(spec, [sc.get("caption", "") for sc in (rs or {}).get("scenes", [])])
            if probs:
                log("Tamil text auto-cleaned:", "; ".join(probs)[:300])
                checks.append("Tamil text cleaned automatically")
            else:
                checks.append("Tamil text and fonts OK")
            if need_carousel:
                jpgs = poster_jpgs or render_carousel(row, spec, work)
                if picture_post == "post":
                    jpgs = jpgs[:1]      # ONE poster: the cover slide (picture + headline); the full news is in the caption
                checks.append(f"{len(jpgs)} slides rendered, no clipped text")
            if need_reel:
                try:
                    if CONFIG.get("reel_design") == "v4":
                        raise _NoVoiceLookup()
                    v = bridge_get("voice", story=sid)
                    if v.get("found"):
                        voice_file = work / f"voice{v.get('ext', '.m4a')}"
                        voice_file.write_bytes(base64.b64decode(v["data"]))
                        log("using recorded human voice", v.get("name"))
                except _NoVoiceLookup:
                    pass      # owner 14 Dec: the v4 design always uses the voice model - not a failure, no log line every reel
                except Exception as e:
                    log("voice lookup failed, using the voice model:", e)
                for shrink in range(4):      # owner 28 Oct: too long -> the script is shortened automatically, the story is never held for length
                    mp4 = render_reel(row, spec, images, work, voice_file)
                    pc_ = is_power_cut(row) or bool(CUT_WORDS.search(" ".join(str(row.get(k) or "") for k in ("headline_ta", "headline_en", "category"))))
                    max_ = REEL_MAX_S
                    probs = verify.check_reel(mp4, [x["say"] for x in rs["sentences"]] + [rs["outro"]["say"]], max_)      # owner 22 Dec: every reel, a power cut too, 45 s at most
                    dur = verify.reel_duration(mp4)
                    if pc_ or not (probs and dur > REEL_MAX_S and not voice_file and all(f"outside 10-{max_:.0f}" in p for p in probs)):
                        break      # a power cut never loses a sentence: reel/reel4.py reads its lead areas, the screen panel and the caption keep every area
                    shorter, dropped = shorten_script_detail(row.get("reel_script") or "", (max_ - 4.0) / dur)
                    if shorter == row.get("reel_script"):
                        break
                    log(f"reel {dur:.1f}s is longer than {max_:.0f} s: script shortened from {len(row.get('reel_script') or '')} to {len(shorter)} characters")
                    for x in dropped:
                        log("   sentence moved to the caption only:", x[:120])
                    caption = add_to_caption(caption, dropped)      # owner 2 Nov: every fact stays available (the caption has the full news)
                    row["reel_script"] = shorter
                    rs = verify.clean_obj(reel_spec(row, spec, images))
                    checks.append(f"reel script shortened automatically (was {dur:.0f} s)")
                if probs:
                    return fail(row, "reel", "Reel check failed: " + "; ".join(probs))
                checks.append(f"reel 1080x1920, 10-{max_:.0f} s, voice present and fully pronounceable")
                cov = mp4.with_name(mp4.stem + "_cover.jpg")
                reel_cover = cov if cov.exists() else None
                if not reel_cover:
                    log("no cover image made, Instagram will pick a frame")
        except subprocess.CalledProcessError as e:
            return fail(row, "carousel", f"Build failed ({e.cmd[1].split('/')[-1]}, exit {e.returncode})")
        except Exception as e:
            return fail(row, "carousel", f"Build failed: {e}")
    checks.append("news marked verified: " + (row.get("verification") or "")[:60])
    note = "; ".join(checks)
    log("all checks passed:", note)

    # 1b. upload the finished files once and remember the links (a later run, or a retry after an Instagram error, publishes at once)
    if cached:
        media = cached
        caption = cached.get("caption") or caption      # a prebuilt long reel brings its extended caption
        if isinstance(cached.get("variant"), dict) and cached["variant"].get("story") == sid:      # owner 27 Nov: the views test sees prebuilt reels too
            global LAST_REEL_META
            LAST_REEL_META = dict(cached["variant"])
    else:
        media = {"carousel": [], "reel": "", "cover": "", "story": ""}
        try:
            if need_carousel and jpgs:
                media["carousel"] = [upload(j, "image") for j in jpgs]
                try:
                    media["story"] = "" if as_poster else upload(story_image(jpgs[0], work / "story_cover.jpg"), "image")
                except Exception as e:
                    log("story image not made (post itself is fine):", e)
            if need_reel and mp4:
                if not DRY and (MANUAL or igdirect.ready(PAGE)):      # owner 21 Nov: the file goes straight to Instagram / Facebook - no Cloudinary
                    media["reel"] = localmedia.ref(mp4)
                    media["cover"] = localmedia.ref(reel_cover) if reel_cover else ""      # uploaded only if the file cannot go directly
                else:
                    try:
                        media["reel"] = upload(mp4, "video")
                    except Exception as e:      # owner 14 Dec: R2 full + Cloudinary disabled - the reel is kept as this job's file and
                        if DRY or not localmedia.enabled():      # publish_reel sends it directly, else by its GitHub link (never lost)
                            raise
                        log("no host took the reel now - kept as a file; publishing sends it directly or by its GitHub link:", str(e)[:160])
                        media["reel"] = localmedia.ref(mp4)
                    try:
                        media["cover"] = upload(reel_cover, "image") if reel_cover else ""
                    except Exception as e:
                        log("cover upload failed:", e)
            if str(media["reel"]).startswith("http") and (media["carousel"] or not need_carousel):
                save_cache(sid, key, dict(media, caption=caption), checks)      # owner 2 Nov: the caption that goes with THIS reel
        except Exception as e:
            return fail(row, "carousel", f"Upload failed: {e}")
    if PREBUILD:
        log("PREBUILT (not posted):", sid, "carousel", len(media["carousel"]), "slides, reel", bool(media["reel"]))
        return [("prebuilt", sid)]
    if MANUAL:      # owner 22 Nov: the page cannot post - the reel, caption and first comment go to the owner's e-mail instead
        return manual_email(row, sid, media, caption)

    # stagger: stories of one run are published SLOT_MIN minutes apart (account reach is better than a burst of posts)
    try:
        slot = float(os.environ.get("SLOT_MIN", "0") or 0)
    except ValueError:
        slot = 0
    wait_s = START + slot * 60 - time.time()
    if slot and not DRY and wait_s > 0:
        log(f"waiting {wait_s / 60:.0f} min for this story's posting slot")
        time.sleep(wait_s)

    # 2. upload and publish
    done = []
    voice = "recorded" if voice_file else "voice model"
    if need_carousel:
        c_published = False
        try:
            urls = media["carousel"]
            if DRY:
                log("DRY RUN carousel - not publishing", urls)
                bridge_post("posted", {"row": row["row"], "page": PAGE, "kind": "carousel", "dry_run": True, "permalink": "",
                                       "media_urls": urls, "caption": caption, "slides": len(urls), "collab": collab, "checks": note})
                if not as_poster:      # owner 28 Dec: Facebook and YouTube stay as they are - posters are for Instagram only
                    share_facebook(sid, "photos", urls, caption, dry=True, row=row)
            elif not still_needed(sid, PAGE, "reel" if as_poster else "carousel"):      # a poster has the reel's full duplicate check
                log("carousel no longer needed (sheet changed) - not publishing", sid, PAGE)
            else:
                token = bridge_get("token", page=PAGE)["token"]
                mid, link, collab_ok, why = publish_carousel(token, urls, caption, collab, (row.get('headline_en') or '')[:200] + ' - ' + PAGE_EN + ' news')
                c_published = True
                log("carousel posted", sid, link)
                USED[PAGE] = USED.get(PAGE, 0) + 1
                bridge_post("posted", {"row": row["row"], "page": PAGE, "kind": "reel" if as_poster else "carousel", "permalink": link, "media_id": mid,
                                       "media_urls": urls, "caption": caption, "slides": len(urls), "collab": collab_ok, "checks": note,
                                       "quiet": posted_quiet()})
                first_comment(token, mid, sid, row)      # owner 19 Nov: the source comment, after the post is recorded (as for reels)
                done.append(("carousel", link))
                if picture_post:      # owner 28 Nov: counted and reported like every posted news
                    record_posted(sid, row, link, "poster" if as_poster else "post" if len(urls) == 1 else "carousel", mid, caption)
                try:
                    if media.get("story"):
                        publish_story(token, media["story"], "image", row)
                except Exception as e:
                    log("story image not made (post itself is fine):", e)
                if picture_post:      # a news without a reel; with a reel, the reel sends it
                    to_website(row, link)
                fb = "" if as_poster else share_facebook(sid, "photos", urls, caption, row=row)
                if fb:
                    done.append(("facebook", fb))
        except Exception as e:
            if c_published:      # owner 14 Dec: it IS on Instagram - never "tried again" (that would post it twice), only made visible
                log("ERROR after the carousel was published (it is on Instagram, NOT posted again):", sid, str(e)[:200])
                alert(f"Carousel {sid} published but not fully recorded", e)
            elif is_limit_error(e):
                LIMIT[PAGE] = True
                log("LIMIT: Instagram post limit hit while posting carousel", sid, "- waits, not a failure")
            elif is_transient(e):
                log("TEMPORARY Instagram problem while posting carousel", sid, str(e)[:200])
                report_failure(row, "carousel", e)
            else:
                log("ERROR carousel", sid, e)
                alert(f"ERROR carousel {sid}", e)
                report_failure(row, "carousel", e)
    if need_reel:
        published = False
        try:
            url = media["reel"]
            if DRY:
                log("DRY RUN reel - not publishing", url)
                bridge_post("posted", {"row": row["row"], "page": PAGE, "kind": "reel", "dry_run": True, "permalink": "",
                                       "media_urls": [url], "caption": caption, "voice": voice, "collab": collab, "checks": note})
                share_facebook(sid, "reel", [url], caption, dry=True, row=row)
            elif not still_needed(sid, PAGE, "reel"):
                log("reel no longer needed (sheet changed) - not publishing", sid, PAGE)
            else:
                token = bridge_get("token", page=PAGE)["token"]
                cover_url = media.get("cover") or ""
                mid, link, collab_ok, why = publish_reel(token, url, caption, collab, cover_url)
                published = True
                log("reel posted", sid, link)
                record_posted(sid, row, link, "reel", mid, caption)      # owner 21 Nov: for the posted report
                if PROMO_NOW:      # owner 20 Nov: counted for the promotion's reels-a-day limit
                    import promo
                    promo.mark_used(PROMO_NOW, PAGE, sid)
                USED[PAGE] = USED.get(PAGE, 0) + 1
                bridge_post("posted", {"row": row["row"], "page": PAGE, "kind": "reel", "permalink": link, "media_id": mid,
                                       "media_urls": [localmedia.shown(url) or link], "caption": caption, "voice": voice, "collab": collab_ok, "checks": note,
                                       "quiet": posted_quiet()})
                done.append(("reel", link))
                first_comment(token, mid, sid, row)
                publish_story(token, url, "video", row)
                to_website(row, link)
                fb = share_facebook(sid, "reel", [url], caption, row=row, ig_media=mid)      # owner 21 Nov: waits if the gap is not over
                if fb:
                    done.append(("facebook", fb))
        except Exception as e:
            if published:      # owner 2 Nov (review): it IS on Instagram - never "tried again in the next run"
                log("ERROR after the reel was published (it is on Instagram, NOT posted again):", sid, str(e)[:200])
                alert(f"Reel {sid} published but not fully recorded", e)      # owner 14 Dec: the run turns red at its end
            elif is_limit_error(e):
                LIMIT[PAGE] = True
                log("LIMIT: Instagram post limit hit while posting reel", sid, "- waits, not a failure")
            elif is_transient(e):
                log("TEMPORARY Instagram problem while posting reel", sid, str(e)[:200])
                report_failure(row, "reel", e)      # owner 31 Dec: a temporary error waits 15 minutes, then the news posts
            else:
                log("ERROR reel", sid, e)
                alert(f"ERROR reel {sid}", e)
                report_failure(row, "reel", e)
    return done


def fb_rank(row):
    """owner 11 Nov: Facebook gets only the top news - urgent, or a topic this page's insights rank best (research_free/learned.json)"""
    try:
        if json.loads(row.get("slides_spec") or "{}").get("ready_reel"):
            return {"urgent": False, "topic": "owner reel", "weight": 0, "best": True}      # the owner's own reel is always a top post
        sys.path.insert(0, str(ROOT / "research_free"))
        import learned
        head = str(row.get("headline_ta") or "")
        t = learned.topic(head)
        d = learned.load()
        ws = d.get("topic_weight") or {}
        best = set(d.get("best_topics") or sorted(ws, key=lambda k: -float(ws[k]))[:3])
        rank = {"urgent": bool(is_urgent(row)), "topic": t, "weight": round(learned.boost(head), 2), "best": t in best,
                "power_cut": bool(is_shutdown(row)), "must": bool(is_must_topic(row))}      # owner 12 Dec: a power cut never waits for Instagram views; owner 13 Dec: MUST topic
        if "manual backend news" in str(row.get("notes") or "").lower():      # owner 29 Nov: with 8 Facebook news a day the owner's own news (backend "Add news") must not lose its place
            rank["owner"] = True
        return rank
    except Exception as e:
        log("Facebook rank not read (treated as top news):", str(e)[:120])
        return None


def facebook_share_email(now=None):
    """owner 22 Nov ("Instagram posted, Facebook not - send me the link, I share it from Instagram"): a news that is on Instagram but
    still not on Facebook after 3 hours (waiting for the gap / Facebook limited the page / failed) goes to the owner's e-mail with
    its Instagram link and the steps; from then on it is the owner's (status 'manual' - never posted to Facebook automatically).
    ONE e-mail per page, at most every 3 hours, never at night. Never raises."""
    if DRY or quiet_now():
        return
    try:
        import facebook
        import promo
    except Exception:
        return
    now = now or datetime.now(timezone.utc)
    for pg in LABEL:
        try:
            if not facebook.creds(pg) or not facebook.STATE.exists():
                continue
            mark = facebook.STATE / f"_share_email_{pg}.json"
            try:
                last = datetime.fromisoformat(json.loads(mark.read_text(encoding="utf-8"))["at"])
                if now - last < timedelta(hours=1 if facebook.day_full(pg) else 3):      # owner 22 Nov: day's 15 done - every hour
                    continue
            except Exception:
                pass
            due = []
            for f in sorted(facebook.STATE.glob(f"{pg}-*.json")):
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                    since = datetime.fromisoformat(d.get("waiting_since") or d.get("first_try") or d.get("updated"))
                except Exception:
                    continue
                stuck = d.get("status") == "waiting" or (d.get("status") == "failed" and int(d.get("tries", 0)) >= facebook.MAX_TRIES)
                full = facebook.day_full(pg)      # owner 22 Nov: once the day's 15 are on Facebook, the rest goes to the e-mail at once
                if stuck and (d.get("ig_media") or d.get("ig_link")) and (full or timedelta(hours=3) <= now - since) and now - since <= timedelta(hours=24):
                    due.append((f, d))
            if not due:
                continue
            token = bridge_get("token", page=pg)["token"]
            items = []
            for f, d in due[:15]:
                try:
                    link = ig("GET", d["ig_media"], token, fields="permalink").get("permalink", "")
                except Exception as e:
                    if ig_gone(facebook, pg, d, e):
                        continue
                    link = ""
                link = link or d.get("ig_link", "")      # owner 24 Nov: a record that only knows the reel's Instagram link
                if not link:
                    continue
                head = str(d.get("caption") or d.get("headline") or d.get("story") or "").split("\n")[0][:120]
                items.append((head, link))
                d.update(status="manual", why="e-mailed to the owner to share from Instagram", emailed=now.isoformat(timespec="seconds"), ig_link=link)
                f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            if not items:
                continue
            name = f"{pg.title()} 360"
            steps = ("How to share each one to Facebook (1 minute each):\n"
                     "1. Open the Instagram link below in the Instagram app (on the " + name + " account).\n"
                     "2. Tap the 3 dots (...) on the reel.\n"
                     "3. Tap 'Share to' / 'Share to Facebook' and choose the " + name + " Facebook page.\n"
                     "4. Tap Share. (Space them out - a few minutes between each.)\n")
            lines = [f"{i}. {h}\n   {l}" for i, (h, l) in enumerate(items, 1)]
            text = (f"These {len(items)} news are on {name} Instagram but not on its Facebook page "
                    f"(the day's {facebook.TOP_PER_DAY} Facebook posts are done, or Facebook was waiting / limited the page).\n\n{steps}\n" + "\n".join(lines)
                    + "\n\nThe automatic Facebook posting will not post these again.")
            import html as _h
            promo.hub_post("digest", {"subject": f"[{name} FACEBOOK SHARE] {len(items)} news to share from Instagram", "text": text,
                                      "html": "<pre style='white-space:pre-wrap;font-family:Arial,sans-serif;font-size:14px'>" + _h.escape(text) + "</pre>"})
            mark.write_text(json.dumps({"at": now.isoformat(timespec="seconds"), "count": len(items)}), encoding="utf-8")
            log(f"Facebook share e-mail {pg}: {len(items)} news (Instagram links) sent to the owner")
        except Exception as e:
            log(f"Facebook share e-mail {pg} skipped:", str(e)[:200])


VIEWS_TRIES = 3      # owner 14 Dec: Facebook views reads of one news before it is skipped


IG_GONE = re.compile(r"does not exist|nonexisting|error_subcode['\"]: 33\b", re.I)


def ig_gone(facebook, pg, d, e):
    """owner 2 Jan 2027 (Namakkal RN-1610): the Instagram post was deleted by hand and its video was asked for again in every check, one failed call every 5 minutes. A post
    that Instagram no longer has is noted once and never asked for again"""
    if not IG_GONE.search(str(e)):
        return False
    d.update(status="skipped", why="the Instagram post is gone (deleted) - not asked for again")
    facebook._save(pg, d["story"], d.get("kind", "reel"), d)
    log(f"Facebook {pg}: {d.get('story')} - its Instagram post is gone, not asked for again")
    return True


def fb_judge_views(facebook, pg, d):
    """owner 12 Dec: 2 h after the Instagram post its views decide - only the page's top news go to Facebook. True = it may go on
    (judged and in the top share); False = not now (views not read: tried again in the next check) or skipped for good."""
    token = bridge_get("token", page=pg)["token"]
    try:
        data = ig("GET", f"{d['ig_media']}/insights", token, metric="views").get("data") or [{}]
        v = (data[0].get("values") or [{}])[0].get("value")
        if v is None and isinstance(data[0].get("total_value"), dict):
            v = data[0]["total_value"].get("value")
        views = int(v or 0)
    except Exception as e:
        if ig_gone(facebook, pg, d, e):
            return False
        # owner 14 Dec: an unreadable views count is a try - after VIEWS_TRIES the news is skipped (it blocked the queue 24 h)
        d["views_tries"] = int(d.get("views_tries", 0)) + 1
        if d["views_tries"] >= VIEWS_TRIES:
            d.update(status="skipped", why=f"Instagram views could not be read {VIEWS_TRIES} times ({str(e)[:120]})")
            log(f"Facebook views {pg}: {d.get('story')} views not read {VIEWS_TRIES} times - not posted to Facebook (Instagram only)")
        else:
            log(f"Facebook views {pg}: {d.get('story')} views not read ({str(e)[:120]}) - try {d['views_tries']}/{VIEWS_TRIES}, "
                "the next waiting news goes first")
        facebook._save(pg, d["story"], d.get("kind", "reel"), d)
        return False
    ok, vwhy = facebook.judge_views(pg, d["story"], views)
    d["views_pending"] = False
    d["views"] = views
    d["rank"] = dict(d.get("rank") or {}, views_ok=ok)
    if not ok:
        d.update(status="skipped", why=vwhy)
        facebook._save(pg, d["story"], d.get("kind", "reel"), d)
        log(f"Facebook {pg}: {d.get('story')} not posted - {vwhy}")
        return False
    d["why"] = vwhy
    facebook._save(pg, d["story"], d.get("kind", "reel"), d)
    log(f"Facebook {pg}: {d.get('story')} goes to Facebook - {vwhy}")
    return True


def facebook_catchup():
    """owner 21 Nov ("Facebook also posts all the news Instagram posts"): a news that came within the Facebook gap waits
    (poster/fb_posted status 'waiting'); here, in every posting check, the oldest one per page goes out once the gap has passed -
    its video is read back from the Instagram post (no Cloudinary) and sent to Facebook as a file. Never raises."""
    if DRY or quiet_now():
        return
    try:
        import facebook
    except Exception:
        return
    for pg in LABEL:
        try:
            if not facebook.creds(pg):
                continue
            unread = set()      # owner 14 Dec: a news whose views could not be read now does not hold the next one back
            for v_ in (facebook.views_due(pg) if hasattr(facebook, "views_due") else []):      # owner 13 Dec: every due news judged now
                if not fb_judge_views(facebook, pg, v_) and v_.get("views_pending") and v_.get("status") == "waiting":
                    unread.add(v_.get("story"))
            d = None
            for _ in range(4):
                d = facebook.next_waiting(pg, exclude=unread)
                if not d or not d.get("views_pending") or fb_judge_views(facebook, pg, d):
                    break
                unread.add(d.get("story"))
                d = None
            if not d:
                continue
            why = facebook.gate(pg, d.get("rank"))      # owner 22 Nov: the waiting news' own priority (urgent may pass the gap)
            if why and not facebook.wait_reason(why):      # owner 12 Dec: refused for good (a limited page: not important) - not kept waiting
                d.update(status="skipped", why=why)
                facebook._save(pg, d["story"], d.get("kind", "reel"), d)
                log(f"Facebook catch-up {pg}: {d.get('story')} not posted ({why}) - Instagram only")
                continue
            if why:
                log(f"Facebook catch-up {pg}: {d.get('story')} still waits ({why})")
                continue
            token = bridge_get("token", page=pg)["token"]
            try:
                url = (ig("GET", d["ig_media"], token, fields="media_url") or {}).get("media_url")
            except Exception as e:
                if ig_gone(facebook, pg, d, e):
                    continue
                url = ""
                log(f"Facebook catch-up {pg}: {d.get('story')} not read:", str(e)[:160])      # a try like any other: after MAX_TRIES it is given up
            path = localmedia.download(url, "facebook.mp4") if url else None
            if not path:
                d["tries"] = int(d.get("tries", 0)) + 1
                facebook._save(pg, d["story"], d.get("kind", "reel"), d)
                log(f"Facebook catch-up {pg}: the video of {d.get('story')} could not be read (try {d['tries']})")
                continue
            log(f"Facebook catch-up {pg}: {d.get('story')} goes to Facebook now (waited since {str(d.get('waiting_since'))[:16]} UTC)")
            facebook._attempt(pg, d["story"], d.get("kind", "reel"), [localmedia.ref(path)], d.get("caption", ""), d,
                              d.get("with_story", True), d.get("link", ""), d.get("comment", ""))
        except Exception as e:
            log(f"Facebook catch-up {pg} skipped:", str(e)[:200])


def share_facebook(sid, kind, media, caption, dry=False, row=None, ig_media=""):
    """owner 2 Nov: Instagram posts also go to this page's Facebook page with a story; owner 11 Nov: only the top news (fb_rank),
    with the article link. kind 'reel' or 'photos'. Never raises - Instagram is never touched."""
    try:
        import facebook
        src = str((row or {}).get("source") or "").strip()
        com = source_comment(row, link_shown=True) if row and CONFIG.get("first_comment", False) else ""      # owner 20 Nov: the Instagram first comment
        return facebook.share(PAGE, sid, kind, media, caption, TAG, dry=dry, rank=fb_rank(row) if row else None,
                              source_link=src if src.startswith("http") else "", comment=com, ig_media=ig_media,
                              filed=filed_at(row) if row else None)
    except Exception as e:
        log("Facebook step skipped:", str(e)[:150])
        return ""


def slow_start():
    """31 Dec: the first days after a stop have fewer news - on EVERY page, also when the owner started again in another repository (guard.started_day)"""
    global DAY_MAX, SOFT_CAP
    day = guard.started_day()
    if day and newsposter.on(CONFIG):
        os.environ["NEWS_RAMP_DAY"] = day
        s = newsposter.settings(CONFIG)
        DAY_MAX, SOFT_CAP = min(DAY_MAX, int(s.get("hard_max", DAY_MAX))), min(SOFT_CAP, int(s.get("day_max", SOFT_CAP)))


def live_allowed():
    if DRY:
        return True
    why = guard.stopped() or ("" if any(not guard.is_off(p) for p in PAGES) else "every page of this repository is off (poster/pages_off.json)")
    if why:      # owner 31 Dec: nothing is posted, read or built until the owner starts it again
        log("POSTING IS STOPPED:", why)
        return False
    slow_start()
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and not (ROOT / "LIVE").exists():
        log("Not live yet (no LIVE file in the repository) - scheduled posting is switched off.")
        return False
    return True


def missing_setup():
    for name, val in (("BRIDGE_URL", BRIDGE_URL), ("BRIDGE_KEY", BRIDGE_KEY), ("CLOUDINARY_CLOUD", CLOUD), ("CLOUDINARY_PRESET", PRESET)):
        if not val:
            log(f"Setup not finished: secret {name} is missing - nothing to do.")
            return True
    return False


def wide_news(r, full=None):
    """owner 10 Dec: True when a story still without pictures waits for a news carousel (carousel_hold on its full queue row)"""
    try:
        return carousel_hold(dict(r, **{k: v for k, v in ((full or {}).get(r.get("story_id")) or {}).items() if v not in (None, "")}))
    except Exception:
        return False


def owner_powercut_pictures(r):
    """owner 13 Dec: a POWER CUT story gets 5 of the owner's power-cut pictures (poster/powercut_pics.py, cover turning with the
    story number) instead of AI pictures - uploaded and set on the row like any picture, so the reel, the cover and Facebook use them.
    False (the usual AI pictures) when it is not a power cut, the folder is empty or the upload fails."""
    try:
        if not is_power_cut(r):
            return False
        import powercut_pics
        pics = powercut_pics.choose(r.get("story_id"))
        if not pics:
            return False
        try:
            urls = [ai_link(upload(p, "image")) for p in pics]      # the label stays (owner 13 Dec: "AI Illustration" kept on these)
        except Exception as e:      # owner 13 Dec (R2's daily limit): no upload -> the reel still takes the pictures from the repository
            log("owner's power-cut pictures not uploaded - the reel reads them from the repository:", str(e)[:120])
            urls = ["NOIMAGE"]
        res = bridge_post("setImages", {"row": r["row"], "story_id": r["story_id"], "images": urls})
        if isinstance(res, dict) and res.get("ok") is False:      # owner 14 Dec: not saved - the next run sets them again (no AI pictures)
            log("power cut: owner's pictures not saved in the Sheet - set again in the next run:", r["story_id"])
            return True
        log("power cut: owner's pictures queued:", r["story_id"], ", ".join(p.stem for p in pics))
        return True
    except Exception as e:
        log("owner's power-cut pictures not used (AI pictures instead):", r.get("story_id"), str(e)[:160])
        return False


class _ImageCap(Exception):
    """owner 14 Dec: the run's image credit cap is used up"""


AUTOIMG_DIR = CACHE / "_autoimg"      # owner 14 Dec: <story>.json (links / files made in an earlier run) + a picture no host took (never made twice)


def autoimg_state(sid):
    """owner 14 Dec: pictures of this story made / uploaded in an earlier run whose upload or setImages failed - {"urls": {k: link},
    "files": {k: path}}. Older than 1 day: forgotten."""
    try:
        d = json.loads((AUTOIMG_DIR / f"{sid}.json").read_text(encoding="utf-8"))
        if datetime.fromisoformat(d.get("at")) > datetime.now(timezone.utc) - timedelta(days=1):
            return {"urls": dict(d.get("urls") or {}), "files": dict(d.get("files") or {})}
    except Exception:
        pass
    return {"urls": {}, "files": {}}


def autoimg_save(sid, st):
    try:
        if st.get("urls") or st.get("files"):
            AUTOIMG_DIR.mkdir(parents=True, exist_ok=True)
            (AUTOIMG_DIR / f"{sid}.json").write_text(json.dumps(dict(st, at=datetime.now(timezone.utc).isoformat(timespec="seconds")),
                                                                 ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        log("made pictures not kept for the next run:", str(e)[:120])


def autoimg_keep_file(sid, k, f, st):
    """the picture is made but no host took it: the file is kept (poster/prebuilt/_autoimg) so the next run uploads it, never makes it again"""
    try:
        AUTOIMG_DIR.mkdir(parents=True, exist_ok=True)
        keep = AUTOIMG_DIR / f"{sid}_{k}.jpg"
        keep.write_bytes(Path(f).read_bytes())
        st["files"][str(k)] = str(keep.relative_to(ROOT)) if keep.is_relative_to(ROOT) else str(keep)
    except Exception as e:
        log("made picture not kept:", str(e)[:120])


def autoimg_drop(sid):
    for f in [AUTOIMG_DIR / f"{sid}.json"] + (list(AUTOIMG_DIR.glob(f"{sid}_*.jpg")) if AUTOIMG_DIR.exists() else []):
        try:
            f.unlink()
        except Exception:
            pass


def autoimg_sweep():
    """owner 14 Dec: kept pictures of a story whose state is gone or older than 1 day are removed (the folder never grows)"""
    try:
        for f in AUTOIMG_DIR.glob("*") if AUTOIMG_DIR.exists() else []:
            sid = f.stem if f.suffix == ".json" else f.stem.rsplit("_", 1)[0]
            st = autoimg_state(sid)
            if not (st["urls"] or st["files"]):
                f.unlink()
    except Exception:
        pass


def auto_images():
    """stories without a picture: exactly ONE new AI picture per story (free first - Cloudflare, NVIDIA - then FAL, inside
    imagegen.generate; earlier pictures are never reused); if no model works, the reel is made without pictures (setImages with NOIMAGE).
    Credit guard: at most IMG_MAX_PER_RUN (40) image-model calls per run - owner 14 Dec: every generate() call counts (up to 3 per
    picture), not the number of pictures, and a picture made in an earlier run whose upload / setImages failed is used again."""
    pend = bridge_get("autoPending").get("rows", [])
    if pend and not all(r.get("source") for r in pend):      # owner 2 Nov (review): the Apps Script list has no article link -
        try:                                                  # without it the real photo step never ran (AI pictures every time)
            srcs = {x.get("story_id"): x.get("source") for x in bridge_get("queue").get("rows", [])}
            for r in pend:
                r["source"] = r.get("source") or srcs.get(r.get("story_id")) or ""
        except Exception as e:
            log("article links for the real photos not read:", str(e)[:120])
    autoimg_sweep()
    if not pend:
        return
    budget = time.time() + int(os.environ.get("AUTO_IMG_SECONDS", "420"))      # the check job must finish; the rest waits for the next run
    giveup_h = float(os.environ.get("AUTO_IMG_GIVEUP_H", "0.5"))      # owner 29 Oct: free first, then FAL; if even FAL fails for 30 min, the plain background (urgent news never waits 3 h)
    sys.path.insert(0, str(ROOT / "research_free"))
    import imagegen
    cap = int(os.environ.get("IMG_MAX_PER_RUN", "40"))
    made_total = 0
    full = {}
    if (CONFIG.get("lowcar") or {}).get("on") or newsposter.on(CONFIG):      # the carousel check needs the row's importance and notes (not in autoPending)
        try:
            full = {x.get("story_id"): x for x in bridge_get("queue").get("rows", [])}
        except Exception as e:
            log("queue rows for the carousel check not read:", str(e)[:120])
    poster_news = set()
    for r in pend:
        if newsposter.on(CONFIG) and poster_format(dict(r, **{k: v for k, v in (full.get(r.get("story_id")) or {}).items() if v not in (None, "")})):
            poster_news.add(r.get("story_id"))      # owner 28 Dec: a poster shows ONE picture (library or a free service, never a paid one); without one a picture of its topic or a design without a photo is used
        if owner_powercut_pictures(r):      # owner 13 Dec: a power cut gets the owner's own pictures, no AI picture is made
            continue
        prompts = [p.strip() for p in str(r.get("prompts", "")).split("\n---\n") if p.strip()][:int((CONFIG.get("free_images") or {}).get("pictures_per_reel", 1))]      # owner 30 Oct: 2 per reel
        as_poster = r.get("story_id") in poster_news
        if as_poster:
            prompts = prompts[:1]
        if not prompts:
            continue
        if time.time() > budget:
            log("auto images: time for this run used up, the rest waits for the next run")
            break
        if made_total + len(prompts) > cap:
            log("auto images: credit cap reached for this run, the rest waits for the next run")
            break
        work = OUT / r["story_id"]
        work.mkdir(parents=True, exist_ok=True)
        # owner 16 Dec: the source article's photos are never used (copyright) - every story gets AI pictures only
        kept = autoimg_state(r["story_id"])      # owner 14 Dec: made / uploaded in an earlier run - used again, never made twice
        if wide_news(r, full) and not as_poster and not (kept["urls"] or kept["files"]):      # owner 10 Dec: a carousel news gets ONE wide carousel picture, not the reel's tall picture
            try:
                pr = imagegen.wide_prompt(prompts[0])
                made_total += 1      # owner 14 Dec: every model call counts against the cap
                data = imagegen.generate_wide(pr, seed=11)
                if not imagegen.matches(data, r.get("headline_en") or "") and made_total < cap:
                    try:
                        made_total += 1
                        again = imagegen.generate_wide(pr, seed=29, free_only=True)
                        data = again if imagegen.matches(again, r.get("headline_en") or "") else data
                    except Exception as e:
                        log("second wide try not made:", str(e)[:120])
                f = work / "wide_1.jpg"
                f.write_bytes(data)
                try:
                    u = ai_link(upload(f, "image"))
                except Exception:
                    autoimg_keep_file(r["story_id"], 1, f, kept)
                    autoimg_save(r["story_id"], kept)
                    raise
                try:
                    bridge_must("setImages", {"row": r["row"], "story_id": r["story_id"], "images": [u]})      # owner 14 Dec: a failure keeps u
                except Exception:
                    kept["urls"]["1"] = u
                    autoimg_save(r["story_id"], kept)
                    raise
                autoimg_drop(r["story_id"])
                log("carousel news: wide picture queued:", r["story_id"])
                continue
            except Exception as e:
                if kept["urls"] or kept["files"]:      # the wide picture is made: the next run sends it again (no new picture)
                    log("wide picture made but not saved for", r["story_id"], str(e)[:160], "- sent again in the next run")
                    continue
                log("wide picture not made for", r["story_id"], str(e)[:160], "- the normal picture is tried")
        sid = r["story_id"]
        try:
            urls = []
            import imagelib      # owner 26 Dec: a ready picture of the library only where one shows this news very closely; the rest is made new, as before
            ready = imagelib.plan(r.get("headline_ta"), r.get("headline_en"), r.get("post_to"), len(prompts),
                                  taken=[int(k) - 1 for k in {**kept["urls"], **kept["files"]}])
            for k, pr in enumerate(prompts, 1):
                if kept["urls"].get(str(k)):      # owner 14 Dec: uploaded in an earlier run (its setImages failed) - the same link again
                    urls.append(kept["urls"][str(k)])
                    continue
                f = work / f"auto_{k}.jpg"
                old = ROOT / kept["files"][str(k)] if kept["files"].get(str(k)) else None
                if old and old.is_file():      # owner 14 Dec: made in an earlier run, no host took it then - uploaded now, not made again
                    f.write_bytes(old.read_bytes())
                    log("picture", k, "of", sid, "made in an earlier run - uploaded again, not made again")
                elif k - 1 in ready:
                    f.write_bytes(ready[k - 1][1])
                else:
                    data = None
                    last_err = None
                    for attempt in range(2 if as_poster else 3):      # owner 25 Oct: a picture that does not show the news is generated again (up to 3 times)
                        if made_total >= cap:
                            if data is not None:
                                break      # the cap stops the re-tries; the picture already made is used
                            raise _ImageCap()
                        made_total += 1      # owner 14 Dec: every generate() call counts against the cap (was: pictures, up to 3 calls each)
                        try:
                            cand = imagegen.generate(pr[:1800], seed=k + 7 + attempt * 13, **({"free_only": True} if as_poster or data is not None else {}))      # free models first (order inside imagegen)
                        except Exception as e:
                            last_err = e
                            log("image attempt", attempt + 1, "failed:", str(e)[:140])
                            time.sleep(20 * (attempt + 1))
                            continue
                        data = cand
                        if imagegen.matches(cand, r.get("headline_en") or "", poster=as_poster):
                            break
                        if as_poster:      # owner 30 Dec: a poster stands still, a wrong picture is seen at once (a smiling woman on a water shortage): better none
                            data, last_err = None, "no picture shows this news"
                        log("picture does not match the news, generating again:", sid, k)
                    if data is None:
                        if urls:      # owner 30 Oct: the cover (and any picture already made) is kept - only the extra picture is missing
                            log("picture", k, "not made for", sid, "- the reel uses the", len(urls), "made:", str(last_err)[:120])
                            break
                        raise RuntimeError(str(last_err))
                    f.write_bytes(data)
                try:
                    u = ai_link(upload(f, "image"))
                except Exception:
                    autoimg_keep_file(sid, k, f, kept)      # owner 14 Dec: no host took it - kept, the next run uploads it
                    raise
                kept["urls"][str(k)] = u
                kept["files"].pop(str(k), None)
                if k - 1 in ready:
                    imagelib.mark(ready[k - 1][0], r.get("post_to"))
                urls.append(u)
            bridge_must("setImages", {"row": r["row"], "story_id": sid, "images": urls})      # owner 14 Dec: not saved -> kept for the next run, never dropped
            autoimg_drop(sid)
            log("automatic images queued:", sid, len(urls))
        except _ImageCap:
            autoimg_save(sid, kept)      # the pictures already made / uploaded for this story are used in the next run
            log("auto images: credit cap reached for this run, the rest waits for the next run")
            break
        except Exception as e:
            autoimg_save(sid, kept)      # owner 14 Dec: made / uploaded pictures are used again in the next run (never made twice)
            if kept["urls"] or kept["files"]:
                log("pictures made for", sid, "but not saved:", str(e)[:160], "- sent again in the next run (not made again)")
                continue
            if age_hours(r) < giveup_h and not as_poster:      # image models down for a while (credits / rate limit): tried again in the next run
                log("image models failed for", r["story_id"], str(e)[:160], f"- tried again in the next run (gives up after {giveup_h:g} h)")
                continue
            log("image models failed for", r["story_id"], str(e)[:160], "- the reel is made without pictures")
            bridge_post("setImages", {"row": r["row"], "story_id": r["story_id"], "images": ["NOIMAGE"]})


def plain_background(work, n, row=None):
    """owner 20 Nov: a reel with no picture gets a designed, realistic background (poster/newsbg.py: night-city lights coloured by the
    kind of news) - never the page logo. One file, used for every scene."""
    import newsbg
    work.mkdir(parents=True, exist_ok=True)
    return [newsbg.make(row, work / "plain_bg.jpg")] * n


def _area_key(t):
    return re.sub(r"[^\u0B80-\u0BFFa-z0-9]", "", str(t or "").lower())


def cut_missing_areas(row):
    """owner 25 Dec: (posted, missing) - does the page's Instagram already show this power cut? posted = a post of the SAME cut day shares an
    area with it; missing = the areas of this news that no post of that day names ([] = every area is out). Nothing to compare = (False, [])
    or everything missing: the alert is then sent as before (a real miss is never hidden)."""
    import difflib
    import freshness
    research = str(ROOT / "research_free")
    if research not in sys.path:
        sys.path.append(research)
    import cutshare
    cut_day = getattr(freshness, "cut_day", None)
    if cut_day is None:
        from powercut_compat import cut_day      # Namakkal: the power-cut helpers live in research_free
    head = str(row.get("headline_ta") or "")
    day = cut_day(head, row.get("published") or row.get("researched"))[0]
    lines = cutshare.list_lines(row.get("caption"))
    areas = list(dict.fromkeys(a for ln in lines for a in cutshare.split_areas(ln)))
    if not day or not areas:
        return False, []
    missing = set()
    for page in pages_of(row):
        if page_done(row, page):
            continue
        text, names = "", []
        for ts, cap in ig_recent(page):
            first = str(cap or "").strip().split("\n")[0]
            if not POWER_CUT.search(first) or freshness.cancel_differs(head, first) or cut_day(first, ts)[0] != day:
                continue
            text += " " + _area_key(cap)
            names += [_area_key(a) for ln in cutshare.list_lines(cap) for a in cutshare.split_areas(ln)]
        for a in areas:
            k = _area_key(a)
            if k and k not in text and not difflib.get_close_matches(k, names, 1, 0.85):
                missing.add(a)
    out = [a for a in areas if a in missing]
    return len(out) < len(areas), out


def powercut_alert(rows, now=None):
    """owner 5 Dec: a power cut is the 1st priority. A power-cut news filed 1 hour or more ago that is still NOT posted to
    Instagram (and within the last 24 hours) is e-mailed to the owner once, with the full posting details (caption, video link,
    picture link, source) so it can be posted by hand. Never raises."""
    try:
        import facebook
        import promo
    except Exception:
        return
    now = now or datetime.now(IST)
    pk_dir = Path(__file__).resolve().parent / "prebuilt"
    due = []
    for row in rows or []:
        try:
            if not is_power_cut(row):
                continue
            f = filed_at(row)
            if not f or not (3600 <= (now - f).total_seconds() <= 24 * 3600):
                continue
            sid = row.get("story_id")
            if not sid or any(page_done(row, p) for p in pages_of(row)):
                continue
            mark = facebook.STATE / f"_powercut_alert_{sid}.json"
            if mark.exists():
                continue
            try:      # owner 25 Dec: 15 of 38 alerts were for a cut whose every area was already posted as another news - no e-mail for those
                posted_, missing_ = cut_missing_areas(row)
            except Exception as e:
                posted_, missing_ = False, []
                log("power cut alert: posted areas not compared:", sid, str(e)[:120])
            if posted_ and not missing_:
                log(f"power cut {sid}: every area is already on Instagram for that day - no alert")
                continue
            try:
                # owner 14 Dec (RN-1208 e-mailed as 'waiting its turn' while every run refused it as 'already on Instagram'): the real reason
                ig_ = next((ts for p_ in pages_of(row) if not page_done(row, p_) for ts in [_ig_dup_for_check(row, p_)] if ts), "")
                why = (skip_reason(row) or news_hold(row) or (f"refused as already on Instagram (same as the post of {ig_[:16]})" if ig_ else "")
                       or "waiting its turn (not yet picked)")
            except Exception as e:
                why = f"could not read the reason: {str(e)[:80]}"
            if posted_:
                why += " | areas NOT in any post of that day: " + ", ".join(missing_[:15])
            caption, video, image = "", "", ""
            for c in sorted(pk_dir.glob(f"{sid}_*.json")) + sorted(pk_dir.glob(f"{sid}.json")):
                try:
                    d = json.loads(c.read_text(encoding="utf-8"))
                except Exception:
                    continue
                caption = caption or str(d.get("caption") or "")
                v = str(d.get("reel") or "")
                video = video or (re.search(r"https?://\S+", v).group(0) if re.search(r"https?://\S+", v) else "")
            video = video or str(row.get("reel_link") or "")
            m_img = re.search(r"https?://[^\s\"'#\],]+", str(row.get("images") or ""))
            image = m_img.group(0) if m_img else ""
            head = str(row.get("headline_ta") or row.get("headline_en") or "")[:160]
            due.append((sid, head, f, why, mark, {"caption": caption, "video": video, "image": image,
                                                   "source": str(row.get("source") or ""), "published": str(row.get("published") or "")}))
        except Exception:
            continue
    if not due:
        return
    parts = []
    for i, (sid, head, f, why, _m, det) in enumerate(due, 1):
        parts.append(
            f"{i}. {sid} - filed {f:%d %b %H:%M} IST\n"
            f"HEADLINE: {head}\n"
            f"WHY NOT POSTED: {why}\n"
            f"SOURCE: {det['source'] or '-'}  (published: {det['published'] or '-'})\n"
            f"VIDEO (download): {det['video'] or 'not made yet - the run will build it; check again later'}\n"
            f"PICTURE: {det['image'] or '-'}\n"
            f"CAPTION (post text, copy as is):\n{det['caption'] or '-'}\n")
    text = ("POWER CUT news filed 1 hour or more ago is still NOT posted on Instagram. Power cut is the first priority.\n\n"
            "To post by hand: download the VIDEO link, open Instagram, post the reel, paste the CAPTION, add the source comment.\n\n"
            + "\n".join(parts) + "\nThese are e-mailed once per story.")
    import html as _h
    try:
        promo.hub_post("digest", {"subject": f"[POWERCUT ALERT] {len(due)} power cut news not posted after 1 hour", "text": text,
                                  "html": "<pre style='white-space:pre-wrap;font-family:Arial,sans-serif;font-size:14px'>" + _h.escape(text) + "</pre>"})
    except Exception as e:
        log("power cut alert e-mail not sent:", str(e)[:200])
        return
    for sid, head, f, why, mark, det in due:
        try:
            mark.write_text(json.dumps({"story": sid, "alerted": now.isoformat(timespec="seconds"), "why": why}, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    log(f"POWER CUT alert e-mailed: {len(due)} news not posted after 1 hour")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    if mode == "run":
        try:
            ALERT_FILE.unlink()      # owner 14 Dec: only this job's own alerts turn its run red
        except Exception:
            pass
    if missing_setup() or not live_allowed():
        n = 0
        rows = []
    else:
        try:
            if mode == "check" and not PREBUILD and not DRY:      # once per cycle; the 12 posting jobs used to make the same pictures 12 times
                auto_images()
        except Exception as e:
            log("automatic images step failed (posting goes on):", e)
        global ALL_ROWS
        try:
            rows = bridge_get("queue")["rows"]
        except Exception as e:      # owner 13 Dec: the Apps Script bridge timed out / answered 500 after its retries - nothing posted this run, no crash
            log("bridge queue not available - nothing posted this run (the next run tries again):", str(e)[:200])
            rows = []
        ALL_ROWS = list(rows)
        try:      # recent rows of the Sheet (already posted ones included) so the same news is never posted twice
            ALL_ROWS += [r for r in bridge_get("recent").get("rows", []) if r.get("story_id") not in {x.get("story_id") for x in rows}]
        except Exception as e:
            log("recent rows not available (duplicate check uses the queue only):", e)
        if mode == "check" and not DRY:
            try:
                expire_stuck(ALL_ROWS)
            except Exception as e:
                log("stuck news not expired:", str(e)[:120])
        n = len(pick_all(rows))
    READY_N[0] = n      # owner 14 Dec: the gap is checked again right before publishing (still_needed)
    if mode == "check":
        story_catchup()      # owner 1 Nov: no post without its story
        facebook_catchup()      # owner 21 Nov: every news that is on Instagram also goes to Facebook
        if CONFIG.get("owner_emails", True):      # owner 27 Nov: no manual work - config.json owner_emails false = no Facebook-share e-mail
            facebook_share_email()      # owner 22 Nov: still not on Facebook after 3 h - the Instagram link to the owner
        powercut_alert(rows)      # owner 5 Dec: power cut first - a power cut not posted 1 hour after filing is e-mailed
        try:      # owner 21 Nov: the day's best news reels also go to the page's YouTube channel (only with its YT_* keys)
            import ytupload
            ytupload.catchup(sys.modules[__name__])
        except Exception as e:
            log("YouTube upload skipped:", str(e)[:150])
        try:      # owner 25 Nov: ONE e-mail per news with its Instagram, Facebook and YouTube links
            import combined_email
            combined_email.run(sys.modules[__name__])
        except Exception as e:
            log("combined posted e-mail skipped:", str(e)[:150])
        log(f"{len(rows)} stories in the queue, ready to post: {n}")
        held = [r.get("story_id") for r in rows if carousel_hold(r) and ready(r)]
        if held:      # owner 10 Dec: low-interest news waits for its carousel (09:00 or 18:00) (poster/lowcar.py)
            log("waiting for the news carousel (low-interest news):", held)
        if rows:
            log("  keys:", sorted(rows[0].keys()))
        for r in rows:
            log("  ", r.get("story_id"), "review=", repr(r.get("review")), "images=", len(r.get("images") or ""),
                "spec=", len(r.get("slides_spec") or ""), "pages=", pages_of(r), "links=", repr(r.get("trichy_link")), repr(r.get("reel_link")),
                "age_h=", round(age_hours(r), 1), "ready=", ready(r), "set_started=", set_started(r))
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a") as f:
                if PREBUILD:   # prebuild: every waiting story, built at once, nothing published
                    ids = [r["story_id"] for r in pick_all(rows)] if n else []
                    f.write(f"ready={1 if n else 0}\n")
                    f.write("matrix=" + json.dumps({"include": [{"story": i, "slot": 0} for i in ids]}) + "\n")
                else:
                    full = {p for p in PAGES if n and limit_reached(p)}
                    if full:
                        log("Instagram 24-hour limit reached for", sorted(full), "- their stories wait (nothing is dropped)")
                    # owner 2 Nov (review): a reel AND its Instagram story both count in the 50 posts of 24 h
                    per_story = 2 if CONFIG.get("post_stories", True) else 1
                    left = {p: TOTAL[p] - USED[p] for p in TOTAL if p in USED}      # posts this page may still make in the 24-hour window
                    # owner 2 Nov (review): no bursts and no hour-long runs - one story per page per run, at least spacing_min after
                    # the page's last post; the next run (every few minutes) posts the next one. Urgent news never waits.
                    spacing = pacing.gap(None, n, CONFIG)      # owner 28 Nov: wide in the ordinary hours, closer in the best hours, and never
                    # wider than what still lets every waiting news post today (was: posting.spacing_min, the lowest it can go now)
                    ids, waiting, slots = [], [], {}
                    cut_run = set()      # owner 21 Dec: pages that already get a power cut in this run
                    chosen = []      # owner 11 Dec: the news this run posts (parallel jobs) - one source link + one event goes out once
                    # owner 28 Nov: before a best block the weaker news goes first, so the best news is there when the block opens
                    for r in (pacing.order(pick_all(rows), None, CONFIG, goes_first, age_hours) if n else []):      # owner 14 Dec: gap_exempt (was is_urgent too)
                        twin = next((c for c in chosen if same_news_this_run(c, r)), None)
                        if twin:
                            log("  ", r["story_id"], "skipped: the same news goes out in this run as", twin.get("story_id"))
                            continue
                        todo = [p for p in pages_of(r) if not page_done(r, p)]
                        # owner 11 Nov: the post job skips news already on Instagram but nothing records it, so the check chose the
                        # same 3 (RN-220/236/295) every 5 minutes from 6 Nov and the 41 others waited - the same test runs here first
                        dups = [p for p in todo if _ig_dup_for_check(r, p)]
                        if todo and len(dups) == len(todo):
                            log("  ", r["story_id"], "skipped: already on Instagram", dups)
                            continue
                        ps = per_story if wants_story(r) else 1      # owner 14 Nov: no story share = 1 post for this news
                        need = ps + quota_keep(r)      # owner 28 Dec: the day's last posts are kept for power cuts
                        pg = [p for p in todo if p not in full and left.get(p, need) >= need
                              and not cap_wait(r, p)]      # owner 12 Dec: 20 + 5 must-go news a day, max 25      # owner 27 Nov: 30 news a day (rasipalan / gold not counted), then only urgent news
                        if todo and not pg:
                            capw = next((w for w in (cap_wait(r, p) for p in todo) if w), "")      # owner 13 Dec: say the real reason (daily cap / evening reserve)
                            log("  ", r["story_id"], "waits:", capw or f"Instagram's 24-hour post limit is (almost) used on {todo}")
                            continue
                        why = prime_wait(r)
                        if pg and why:
                            waiting.append(r["story_id"]); log("  ", r["story_id"], why)
                            continue
                        if not pg:
                            continue
                        cutw = cut_gap_wait(r, pg, None, cut_run)      # owner 21 Dec: two power cuts of one page never within 30 minutes
                        if cutw:
                            waiting.append(r["story_id"]); log("  ", r["story_id"], cutw)
                            continue
                        # owner 19 Nov: spacing_min 0 = no gap - every ready news of the window posts at once
                        busy = [] if spacing <= 0 else [p for p in pg if p in slots or minutes_since_last_post(p) < gap_min(r, spacing)]
                        if busy and not gap_exempt(r):      # owner 28 Nov: a news started by hand posts at once; owner 14 Dec: 'High' alone waits
                            waiting.append(r["story_id"])
                            log("  ", r["story_id"], f"waits for the {gap_min(r, spacing):.0f}-minute gap after the last post on {busy}")
                            continue
                        k = 0 if spacing <= 0 else max([slots.get(p, -1) for p in pg]) + 1      # urgent news of one run: 6 minutes apart
                        ids.append((r["story_id"], k * 6))
                        chosen.append(r)
                        if is_power_cut(r):
                            cut_run.update(pg)
                        for p in pg:
                            slots[p] = k
                            left[p] = left.get(p, 99) - per_story
                        if len(ids) >= 12:
                            break
                    if n and not ids and not waiting:      # owner 9 Dec: the workflow then waits the normal 7 minutes, not 2 (Trichy ran every 4 minutes)
                        log("nothing new to post now - the ready news is already on Instagram or waits for a limit")
                    inc = [{"story": i, "slot": sl, "prebuild": ""} for i, sl in ids]
                    try:      # owner 22 Nov: news a page cannot post go to the owner's e-mail, one by one, for a manual post
                        inc += [{"story": s, "slot": 0, "prebuild": "", "manual": "1", "page": p}
                                for s, p in (manual_due(rows, {i for i, _ in ids}) if CONFIG.get("owner_emails", True) else [])]      # owner 27 Nov: owner_emails false = no manual-post e-mail
                    except Exception as e:
                        log("manual post list skipped:", str(e)[:150])
                    ids = [i for i, _ in ids]
                    # stories whose set has not started yet: make the carousel/reel ahead, so they go out the moment it starts
                    urgent = set(ids)
                    pre = [r["story_id"] for r in rows if ready(r) and not carousel_hold(r) and r["story_id"] not in urgent and (not set_started(r) or r["story_id"] in waiting) and not all(cache_path(r["story_id"], p).exists() for p in pages_of(r) if not page_done(r, p)) and not all(igdirect.cached_ok(p) for p in pages_of(r) if not page_done(r, p))][:12]      # waiting reels are made ahead, so they go out the minute prime time starts
                    inc += [{"story": i, "slot": 0, "prebuild": "1"} for i in pre]
                    if pre:
                        log("prebuilding ahead of the set start:", pre)
                    f.write(f"ready={1 if inc else 0}\n")
                    f.write("matrix=" + json.dumps({"include": inc}) + "\n")
        return
    want = sys.argv[2] if len(sys.argv) > 2 else ""
    row = next((r for r in (rows if PREBUILD else pick_all(rows)) if r.get("story_id") == want and (not PREBUILD or ready(r))), None) if want else pick(rows)
    if not row:
        log("no story with images is waiting")
        return
    log("->", row["story_id"], row.get("headline_ta"))
    done = run_story(row)
    log("finished:", done or "nothing posted")




def _real_numbers(problem):
    """owner 2 Nov: 'numbers not found in the article: 02' was only the caption's date line ('📍 இடம் | 02 நவம்பர் 2026') - every story
    written on 1-9 Nov was held. A zero-padded day (01-09) or '000' is not a stray number; the others still hold the story."""
    m = re.match(r"(numbers not found in the article:\s*)(.*)$", problem)
    if not m:
        return problem
    left = [n.strip() for n in m.group(2).split(",") if n.strip() and not re.fullmatch(r"0+|0[1-9]", n.strip())]
    return m.group(1) + ", ".join(left) if left else ""


_ARTICLE_TEXT = {}


def _location_still_wrong(row, problem):
    """owner 2 Nov (RN-284 'பரமத்தி வேலூர்' vs the article's 'ப.வேலுார்'): a 'location not in the article' note saved before the check was
    fixed is judged again against the article with today's check. Article not readable -> the note stands (held)."""
    kind = next((k for k in ("not grounded: location", "not grounded: place word") if problem.startswith(k)), "")      # owner 27 Nov: place word too (RN-259)
    lead = next((f for f in ("tamil_headline", "reel_script") if problem.startswith("event place wrong") and f" in {f}:" in problem
                 and "the article never names it" in problem), "")      # owner 29 Dec (RN-1565): the opening place too
    if not kind and not lead:
        return True
    src = str(row.get("source") or "").strip()
    if not src.startswith("http"):
        return True
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import allnews, validate
        if src not in _ARTICLE_TEXT:
            _ARTICLE_TEXT[src] = ""      # a failed fetch is remembered too: ready() asks ~4 times per check
            _ARTICLE_TEXT[src] = allnews.article_any(src).get("text") or ""
        art = _ARTICLE_TEXT[src]
        if len(art) < 200:
            return True
        if lead:
            d_ = {"tamil_headline": row.get("headline_ta") or "", "reel_script": row.get("reel_script") or "", "category": row.get("category") or ""}
            now = [p for p in validate._lead_not_in_article(d_, art, validate._place_rank()) if f" in {lead}:" in p]
            if not now:
                log("hold lifted:", row.get("story_id"), "-", problem[:80], "- the place IS in the article (checked again)")
            return bool(now)
        sp = json.loads(row.get("slides_spec") or "{}")
        head = str(row.get("headline_ta") or "") if kind.endswith("word") else ""
        now = [p for p in validate.grounding_problems({"slides_spec": sp, "tamil_headline": head, "reel_script": "", "caption": ""}, art)
               if p.startswith(kind)]
        if not now:
            log("hold lifted:", row.get("story_id"), "-", problem[:80], "- the location IS in the article (checked again)")
        return bool(now)
    except Exception as e:
        log("location re-check failed (stays held):", row.get("story_id"), str(e)[:80])
        return True



_TA_SMALL = {1: ("ஒன்று", "ஒரு "), 2: ("இரண்டு", "இரு "), 3: ("மூன்று",), 4: ("நான்கு",), 5: ("ஐந்து",), 6: ("ஆறு",), 7: ("ஏழு",),
             8: ("எட்டு",), 9: ("ஒன்பது",), 10: ("பத்து",)}


def _number_in_article(n, art):
    """owner 3 Nov: the article writes many numbers in words or with commas ('10 ஆயிரம்', '1,000', 'ஆறு') - those are in the article"""
    if not art or not n.isdigit():
        return False
    v = int(n)
    forms = {f"{v:,}"}
    if v % 1000 == 0 and v < 100000:
        forms |= {f"{v // 1000} ஆயிரம்", f"{v // 1000}ஆயிரம்"} | ({"ஆயிரம்"} if v == 1000 else set())
    if v % 100000 == 0:
        forms |= {f"{v // 100000} லட்சம்", f"{v // 100000}லட்சம்"} | ({"லட்சம்"} if v == 100000 else set())
    if v in _TA_SMALL:
        forms |= set(_TA_SMALL[v])
    if n in {g.replace(",", "") for g in re.findall(r"\d[\d,]*\d|\d", art)}:
        return True      # owner 23 Nov: Indian grouping '29,86,950' is 2986950 (RN-785 was held for it)
    if any(f in art for f in forms):
        return True
    try:      # owner 13 Dec: numbers in words (நூறு, பத்தாயிரம்) and ranges ('7 முதல் 9') - research_free/validate.py
        sys.path.insert(0, str(ROOT / "research_free"))
        import validate
        return str(v) in validate.article_number_extras(art)
    except Exception:
        return False


def _numbers_still_missing(row, problem):
    """a 'numbers not found' note is judged again against the article: numbers it writes in words / with commas are dropped"""
    m = re.match(r"(numbers not found in the article:\s*)(.*)$", problem)
    if not m:
        return problem
    art = _article_text(row)
    if not art:
        return problem
    left = [n.strip() for n in m.group(2).split(",") if n.strip() and not _number_in_article(n.strip(), art)]
    try:      # owner 27 Dec: the day of a நேற்று / சனிக்கிழமை date is not a wrong number
        import daynote
        text = " ".join(str(row.get(k) or "") for k in ("headline_ta", "headline_en", "slides_spec", "reel_script")) + " " + str(row.get("caption") or "").split("#")[0]
        left = [n for n in left if not daynote.date_number(n, text, art, row.get("published") or row.get("researched"))]
    except Exception as e:
        log("day numbers not checked:", str(e)[:100])
    return m.group(1) + ", ".join(left) if left else ""


_WEEKDAY_TA = (("திங்க", "monday"), ("செவ்வாய்", "tuesday"), ("புதன்", "wednesday"), ("வியாழ", "thursday"), ("வெள்ளி", "friday"),
               ("சனி", "saturday"), ("ஞாயிற", "sunday"))
_EN_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")


def _relative_date_ok(row, problem):
    """owner 14 Dec (Coimbatore RN-1204 held 25 min: 'The article does not give the date டிசம்பர் 15 or the weekday செவ்வாய்க்கிழமை' -
    the article said நாளை): True when a fact-check note only says the article lacks a date / weekday that the article's own இன்று /
    நாளை / நாளை மறுநாள் gives, counted from its publish date"""
    p = str(problem or "")
    try:      # owner 27 Dec: also நேற்று, நேற்று முன்தினம், a weekday and a day number without its month (research_free/daynote.py)
        sys.path.insert(0, str(ROOT / "research_free"))
        import daynote
        if daynote.fine(p) or daynote.only_dates(p, _article_text(row), row.get("published") or row.get("researched")):
            return True
    except Exception as e:
        log("day words not checked:", str(e)[:100])
    if not re.search(r"not (?:give|mention|state|specify|say|contain|found|in the article)|doesn't|does not|no (?:date|weekday|day)|absent|unsupported|not grounded", p, re.I):
        return False
    t = p.lower()
    dates = [(TAMIL_MONTHS.index(m.group(1)) + 1, int(m.group(2))) for m in re.finditer(r"(" + "|".join(TAMIL_MONTHS) + r")\s*(\d{1,2})", p)]
    dates += [(_EN_MONTHS.index(m.group(1)) + 1, int(m.group(2))) for m in re.finditer(r"(" + "|".join(_EN_MONTHS) + r")\s+(\d{1,2})(?!\d)", t)]
    days = [i for i, (ta, en) in enumerate(_WEEKDAY_TA) if re.search(ta + r"[\u0B80-\u0BFF]*கிழமை", p) or en in t]
    if not dates and not days:
        return False
    art = _article_text(row)
    try:
        import freshness
        pub = freshness.pub_date(row.get("published") or row.get("researched"))
    except Exception:
        pub = None
    if not art or pub is None:
        return False
    offs = set()
    if re.search(r"நாளை\s*மறுநாள்", art):
        offs.add(2)
    if re.search(r"(?<![\u0B80-\u0BFF])நாளை(?![\u0B80-\u0BFF])(?!\s*மறுநாள்)", art):
        offs.add(1)
    if re.search(r"(?<![\u0B80-\u0BFF])இன்று(?![\u0B80-\u0BFF])", art):
        offs.add(0)
    near = [pub + timedelta(days=k) for k in offs]
    return bool(near) and all(any((d.month, d.day) == md for d in near) for md in dates) and all(any(d.weekday() == w for d in near) for w in days)


def _article_text(row):
    src = str(row.get("source") or "").strip()
    if not src.startswith("http"):
        return ""
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import allnews
        if src not in _ARTICLE_TEXT:
            _ARTICLE_TEXT[src] = ""
            _ARTICLE_TEXT[src] = allnews.article_any(src).get("text") or ""
        return _ARTICLE_TEXT[src]
    except Exception:
        return ""


def _town_in_story(row):
    """owner 3 Nov: a story written before the town fix may have 'district' alone as location while its own headline / text names
    the town - that story is fine"""
    try:
        sys.path.insert(0, str(ROOT / "research_free"))
        import allnews
        return bool(allnews.places_in(" ".join(str(row.get(k) or "") for k in ("headline_ta", "caption", "reel_script"))))
    except Exception:
        return False

_FACT_FLAG = re.compile(
    r"\d|ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்|நாளை|இன்று|நேற்று|கைது|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|"
    r"\b(?:date|month|day|age|aged|years?|number(?! of words)|arrest\w* count|count of|amount|rupees?|lakh|crore|arrest\w*|accused|victim|suspect|police|inspector|collector|minister|"
    r"officer|official|person|people|man|woman|boy|girl|name[ds]?|role|designation|place|location|town|village|district|area|street|killed|died|dead|injured|"
    r"invent\w*|made up|contradict\w*|not (?:in|found in|mentioned in|stated in|supported by) the article)\b", re.I)


def _fact_flag(p):
    """owner 14 Dec: does this fact-check flag name a number / month / date / place / person or role / arrest count?"""
    p = re.sub(r"\b(?:slide|line|hl|sentence|scene|card|slides)\s*\d+", " ", p, flags=re.I)      # "Slide 1 line 2" is a position, not a number
    return bool(_FACT_FLAG.search(p))


def rule_note(row, why):
    """owner 2 Jan 2027: a news a rule of Meta, the law or the press holds is told in the 4 PM mail with the rule's name (poster/rulegate.py)"""
    try:
        import rulegate
        got = rulegate.of(why)
        if got and not DRY and age_hours(row) <= 30:      # an old row of the queue is no news of today's mail
            rulegate.note(row, (pages_of(row) or [PAGE])[0], got)
    except Exception as e:
        log("held news not noted for the mail:", str(e)[:120])


def rule_mend(row):
    """owner 2 Jan 2027: the second fact check, the proofread and the source check changed the words after the rule checks: what may be taken out is taken out
    (names, cruel words, a vehicle number, a sentence that stands word for word in the paper). True = the words changed"""
    try:
        import rulegate
        new = rulegate.mend(row, "" if DRY or is_power_cut(row) else _article_text(row))
        keys = [k for k in ("headline_ta", "reel_script", "caption", "slides_spec") if new.get(k) and new.get(k) != row.get(k)]
        row.update({k: new[k] for k in keys})
        if keys:
            log("rule gate: put right before posting:", ", ".join(keys))
        return bool(keys)
    except Exception as e:
        log("rule gate: nothing put right:", str(e)[:120])
        return False


def rule_stop(row, caption, page):
    """owner 2 Jan 2027 (Instagram hid posts in India by local law): the last check, on the words that really go out - every reel, poster, picture post, ready reel and
    hand-given link. True = it breaks a rule of Meta, the law or the press and is not posted at all; the 4 PM mail names the rule"""
    import rulegate
    sid = str(row.get("story_id") or "")
    got = rulegate.held_before(sid)
    if got:
        log("NOT POSTED -", sid, "held before by the rule gate:", got.get("rule"))
        return True
    got = rulegate.check(row, caption, last=True, config=CONFIG) or (rulegate.of(politics_hold(row)) if not is_ready_reel(row) else None)
    if not got and not DRY and not is_power_cut(row):
        if rulegate.copied(row, "" if is_ready_reel(row) else _article_text(row), caption):
            got = rulegate.held("copyright", "sentences of the paper")
        else:
            asked = CACHE / f"{sid}_{page}_text.json"      # the model is asked once for the same words
            try:
                saved = json.loads(asked.read_text(encoding="utf-8"))
            except Exception:
                saved = {}
            if not saved.get("rule_ok"):
                got = rulegate.second_look(row, caption)
                if got and got.get("wait"):      # owner 2 Jan 2027: no model answered and the news is sensitive - it waits, the others go on
                    if rulegate.tried_again(sid):
                        log("NOT POSTED NOW -", sid, "rule gate: a sensitive news that no model has read yet - tried again in a later run")
                        return True
                    got = {k: v for k, v in got.items() if k != "wait"}
                if not got and saved:
                    asked.write_text(json.dumps(dict(saved, rule_ok=1), ensure_ascii=False), encoding="utf-8")
    if not got:
        log("rule gate:", sid, "passed")
        return False
    log("NOT POSTED -", sid, "rule gate:", got["rule"], "-", "(the words stay out of the public log)" if got["rule"] in rulegate.PRIVATE else got["why"][:200])
    if not DRY:
        rulegate.note(row, page, got, last=True)
    return True


def news_hold(row):
    """owner 2 Nov (RN-272): a story with any fact-check problem, or whose location is unknown or only a district, is held"""
    v_ = str(row.get("verification") or "")
    if "NOT CLEAN" in v_:
        # owner 2 Nov: only FACTUAL problems hold a story; formatting-only flags (word count, line length, cut-off slide text) do not
        probs_ = v_.split("problems:", 1)[1] if "problems:" in v_ else v_
        # owner 13 Dec: a voice script still SHORT of the 40-60 s rule (the validator asks for it only when the article has the material)
        # is held - autofix rewrites it with every key fact; older drafts (35-45 s wording) are left as they were
        short_ = re.search(r"reel_script has (\d+) words; need (\d+)-\d+ \(the key facts once each, in about 40-", probs_)
        # owner 27 Dec: 59 of 60 words held a news for good (9 in 5 days); owner 29 Dec: up to 10% short posts (54 of 60) - the writer is still asked
        # for the full length by the free models, never by a paid call (research_free/mend.py SHORT_OK)
        if short_ and int(short_.group(1)) < 0.9 * int(short_.group(2)) and not is_power_cut(row):      # owner 14 Dec: a small power cut's voice is short by design
            return f"held: voice script too short ({short_.group(1)} words, needs {short_.group(2)}+ for 40-45 s) - rewritten with every key fact"
        facts_ = [p.strip() for p in probs_.split("; ") if re.search(r"fact-check|numbers not found|not grounded|invented|made up|wrong|contradict", p, re.I)]      # owner 2 Nov: "caption misses facts" is a missing detail, not a wrong fact - it posts
        # owner 3 Nov: a "fact-check:" flag about cut-off text, line length or word count is formatting, not a wrong fact - it posts
        # owner 14 Dec (29 of 56 Trichy reels were flagged and posted): a flag that names a number, month, date, place, person / role or an arrest count
        # is a FACT flag even when it also says 'unclear' / 'incomplete' - it always holds
        facts_ = [p for p in facts_ if _fact_flag(p) or not re.search(r"cut off|mid-sentence|mid-phrase|longer than|too long|too short|characters|\d+ words|word count|incomplete sentence|ends abruptly|sentence fragment|incomplete|ungrammatical|unclear|awkward|spelling|grammar", p, re.I)]
        # 4 Nov (RN-334): the checker itself says the point is fine ("- acceptable", "not an error") - that is a note, not a problem
        facts_ = [p for p in facts_ if not re.search(r"[-—–,;:(]\s*(so\s+)?(acceptable|this is acceptable|is fine|not an error|not a problem|no (real )?(issue|problem)|ok)\.?\)?\s*$", p, re.I)]
        facts_ = [f for f in (_real_numbers(p) for p in facts_) if f]
        facts_ = [f for f in (_numbers_still_missing(row, p) for p in facts_) if f]
        # owner 3 Nov (RN-151): the district / city name itself (திருச்சிராப்பள்ளி vs the article's திருச்சி) is not an invented place
        facts_ = [p for p in facts_ if not re.match(r"not grounded: place word '(திருச்சிராப்பள்ளி|திருச்சி|நாமக்கல்|ராசிபுரம்)[^']*'", p)]
        facts_ = [f for f in facts_ if _location_still_wrong(row, f)]
        facts_ = [f for f in facts_ if not _relative_date_ok(row, f)]      # owner 14 Dec (Coimbatore RN-1204): நாளை -> its date / weekday
        if facts_:
            return "held: fact-check problems - " + "; ".join(facts_)[:200]
    try:      # owner 14 Dec (salem RN-740/762/765, erode RN-726): a POCSO story that names the accused / teacher / village / school never goes out
        sys.path.insert(0, str(ROOT / "research_free"))
        import pocso
        pp_ = pocso.problems({"tamil_headline": row.get("headline_ta") or "", "english_headline": row.get("headline_en") or "",
                              "reel_script": row.get("reel_script") or "", "caption": row.get("caption") or "",
                              "slides_spec": row.get("slides_spec") or "", "category": row.get("category") or "",
                              "location": row.get("location") or ""})
        if pp_:
            pp_ = [re.sub(r"\s*\([^()]*[\u0B80-\u0BFF][^()]*\)", "", x) for x in pp_]      # owner 2 Jan 2027: the log is public - never the name of a child in it
            return "held: " + "; ".join(pp_)[:200]
    except Exception as e:
        log("POCSO check not run:", str(e)[:120])
    if not is_manual(row):      # 29 Dec: the review of a book / film / story that is already in the Sheet never goes out as news
        try:
            import reviews
            why_ = reviews.why(row.get("headline_ta") or "", row.get("source") or "")
            if why_:
                return "held: " + why_
        except Exception as e:
            log("review check not run:", str(e)[:120])
    if not is_power_cut(row):      # owner 14 Dec: a 'will start / will be held' announcement whose day or hour is over is not posted
        import freshness
        if hasattr(freshness, "past_due"):
            why_ = freshness.past_due([row.get("headline_ta") or "", row.get("reel_script") or ""], row.get("published") or "")
            if why_:
                return "held: " + why_
    loc_ = str(row.get("location") or "").strip()
    if re.fullmatch(r"[^,]*\b(district|மாவட்டம்)\.?", loc_, re.I) and not _town_in_story(row):      # a district alone is not a place
        return "held: location is only the district - the town from the article is missing"
    txt_ = " ".join([str(row.get("caption") or ""), str(row.get("reel_script") or "")])
    if loc_.lower() in ("unknown", "தெரியவில்லை") or re.search(r"இடம்\W*தெரியவில்லை|Location unknown", txt_, re.I):
        return "held: location unknown"
    return ""


def skip_reason(row):
    """owner 2 Nov (RN-272): the usual checks first, then the news hold"""
    try:      # owner 2 Jan 2027: a news the last rule check held is not built again
        import rulegate
        before = rulegate.held_before(row.get("story_id"))
        later = "" if before else rulegate.waits(row.get("story_id"))
    except Exception:
        before, later = None, ""
    why = f"rule {before['rule']}: held on its final words" if before else later or _skip_reason_base(row)
    return why or news_hold(row) or change_hold(row)


def change_hold(row):
    """owner 11 Nov: a power-cut cancellation / postponement is posted ONLY when this page posted that power cut before.
    owner 27 Nov ("power shutdown already announced but cancelled - that news also post it"): every cancellation / change is posted
    (its cut day is checked like any power cut, power_cut_day_passed) - this hold is off."""
    return ""
    import freshness
    head = " ".join(str(row.get(k) or "") for k in ("headline_ta", "headline_en"))
    if not freshness.cut_change(head):
        return ""
    known = False
    for pg in pages_of(row):
        recent = ig_recent(pg)
        known = known or bool(recent)
        if any(freshness.change_of_posted(head, cap.strip().split("\n")[0]) for _, cap in recent):
            return ""
    if not known:
        return ""      # Instagram could not be read: never block on missing data
    return "skipped: a power-cut cancellation / change, but that power cut was never posted on this page"

if __name__ == "__main__":
    main()
