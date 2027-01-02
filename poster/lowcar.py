"""owner 10 Dec ("the categories with very low views and low audience - post them this way"; 23:40 "morning one time, evening the
remaining news - two times a day"): the NEWS CAROUSEL. The low-interest news of the day (poster/lowinterest.py: this page's weakest
kinds of news in config.json lowcar.groups + sports / awareness / welfare aid) is not made into reels; it waits (post.carousel_hold)
and goes out together in ONE carousel at each carousel time (lowcar.at, default 09:00 and 18:00 IST):
  1 news     -> one picture post on the owner's single-news template (cover_1)
  2-7 news   -> cover with the numbered list (cover_N) + one slide per news (news.jpg)
  8+ news    -> split into even carousels of at most 7 (lowcar.max)
Every slide is a short video with the day's music (reel/music.py, a different mood and melody each day; config lowcar.music) - a
picture carousel cannot carry music through the API. A video carousel that fails goes out as a picture carousel.
Each news row is then marked posted in the Sheet (reel_link "<page>: <carousel link>"), so it is never made into a reel.
A carousel that does not go out within release_min (90 min) never keeps news back: post.carousel_hold lets it go as normal reels.
  PAGE=<page> python poster/lowcar.py      (DRY_RUN=1: make the slides only, nothing posted)"""
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import safeerr      # noqa: E402,F401 - errors without the token (public logs)

ROOT = Path(__file__).resolve().parent.parent
for d in ("research_free", "reel", "goldrate", "poster"):
    sys.path.insert(0, str(ROOT / d))
import post as P      # noqa: E402  (the Sheet rows, checks, upload, Instagram and Facebook posting)
import lowinterest as L      # noqa: E402
import lowcar_render as R      # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
DRY = os.environ.get("DRY_RUN", "") == "1"
PAGE = P.PAGE
CFG = P.CONFIG.get("lowcar") or {}
STATE = ROOT / "poster" / "lowcar_state" / f"{PAGE}.json"
OUT = ROOT / "out" / "lowcar" / PAGE
MOODS = ("bright", "uplift", "pulse")
SLIDE_S = 6.0      # each slide video: 6 seconds (the cover too)
TAMIL_MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]


def log(*a):
    print(*a, flush=True)


def tdate(d):
    return f"{d.day} {TAMIL_MONTHS[d.month - 1]} {d.year}"


def page_info():
    """brand, town and logo of this page (rasipalan/rasi_daily.py PAGES - the same settings the rasipalan and top 5 use)"""
    import ast      # read the settings without importing the rasipalan code (it needs the astrology library)
    tree = ast.parse((ROOT / "rasipalan" / "rasi_daily.py").read_text(encoding="utf-8"))
    pages = next(ast.literal_eval(n.value) for n in tree.body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PAGES")
    c = pages[PAGE]
    return {"brand": c["brand"], "town": c["town"], "logo": str(ROOT / "kit" / c["logo"])}


def rupee(t):
    return re.sub(r"ரூ\.?\s*(?=\d)", "₹", str(t or ""))


def spec_of(row):
    try:
        s = json.loads(row.get("slides_spec") or "{}")
        return s if isinstance(s, dict) else {}
    except Exception:
        return {}


def short_head(row, spec, limit=38):
    """the cover row text for 5-7 news: the writer's short headline (hl1), else the headline up to its first ':' / '-'"""
    h = str(spec.get("hl1") or "").strip()
    if not h:
        full = str(row.get("headline_ta") or "")
        h = re.split(r"\s*[:–—-]\s+", full)[0] if len(full) > limit else full
    return rupee(h)


def item(row, img):
    k = P.carousel_type(row) or ""
    spec = spec_of(row)
    label, _, icon = L.GROUPS.get(k, ("செய்தி", "", "news"))
    secs = [{"title": rupee(s.get("title", "")), "lines": [rupee(x) for x in (s.get("lines") or [])]} for s in spec.get("slides", [])]
    return {"story": row.get("story_id"), "hl": rupee(row.get("headline_ta")), "short": short_head(row, spec), "cat": label, "icon": icon,
            "img": str(img) if img else "", "loc": str(spec.get("loc") or str(row.get("location") or "").split(",")[0]).strip(),
            "secs": secs, "sdate": P.news_day(row) or tdate(datetime.now(IST)), "kind": k,
            "ai": ai_picture(row)}      # owner 13 Dec: an AI-made picture carries the "AI Illustration" label on the slide too


def ai_picture(row):
    """True when the news's first picture (the one the slide shows) was made by the AI - its link carries the "#ai" mark"""
    try:
        imgs = json.loads(row.get("images") or "[]") if isinstance(row.get("images"), str) else (row.get("images") or [])
    except Exception:
        imgs = [x for x in re.split(r"[\s,]+", str(row.get("images") or "")) if x.startswith("http")]
    first = next((str(u) for u in imgs if str(u).startswith("http")), "")
    return bool(first) and first.endswith(getattr(P, "AI_MARK", "#ai"))


def candidates(rows, slot, now, st=None):
    """the low-interest news waiting for THIS carousel, still not posted, passing every check the reels pass (post.ready) and the text
    check (no paper's name, photo-format key points). Oldest first. owner 13 Dec ("no news lost"): a news waits for the carousel
    lowinterest.target gives it - its own carousel time, or the next one when an earlier carousel left it over (fewer than 5 news, or
    past 7) while it is fresh (at most 24 hours old); the news over the day's reel limit come in too (filed in the last 24 hours)."""
    out = []
    fresh = timedelta(hours=float(CFG.get("fresh_hours", 24)))
    for r in rows:
        f = P.filed_at(r)
        if not f or f >= slot or slot - f > fresh:
            continue
        typ = P.carousel_type(r)
        if typ:
            try:
                t = L.target(f, CFG, r.get("story_id"), st)
            except Exception:
                t = L.slot_for(f, CFG)
            if t is None or t != slot:
                continue
        elif not over_reel_limit(r):      # owner 12 Dec: also the news over the day's reel limit
            continue
        if not P.ready(r):
            continue
        if P.politics_hold(r):      # owner 21 Dec: political news is dropped - not in a carousel either
            continue
        spec = spec_of(r)
        bad = [p for p in P.check_text(r, spec) if not p.startswith("empty reel script")]
        if bad:
            log("not in the carousel (text):", r.get("story_id"), bad[:2])
            continue
        out.append(r)
    return sorted(out, key=lambda r: P.filed_at(r))


def take(cand, cfg=None):
    """owner 13 Dec: ONE carousel post of lowcar.min..max news (5-7, the oldest first) -> (posted now, left over for the next carousel).
    Fewer than min: nothing now, all left over."""
    cfg = CFG if cfg is None else cfg
    need, most = int(cfg.get("min", 5) or 1), int(cfg.get("max", 7) or 7)
    if len(cand) < need:
        return [], list(cand)
    return list(cand[:most]), list(cand[most:])


def remember_left(st, slot, rows):
    """owner 13 Dec: the news this carousel time did not take wait for the next one (post.carousel_hold reads this)"""
    st.setdefault("left", {})[f"{slot:%Y-%m-%d %H:%M}"] = [r.get("story_id") for r in rows if r.get("story_id")]


def over_reel_limit(row):
    """owner 12 Dec: a news the day's reel limit keeps back (post.cap_wait: 20 normal news, 25 in all) goes in the carousel instead"""
    try:
        return bool(getattr(P, "cap_wait", lambda r, p: "")(row, PAGE))
    except Exception:
        return False


def chunks(rows, size):
    """at most `size` news a carousel, split evenly (9 news -> 5 + 4, never 7 + 2)"""
    n = len(rows)
    if not n:
        return []
    k = math.ceil(n / size)
    base, extra = divmod(n, k)
    out, i = [], 0
    for j in range(k):
        m = base + (1 if j < extra else 0)
        out.append(rows[i:i + m])
        i += m
    return out


def picture(row, work):
    """the news's picture (the row's first image - the wide carousel picture made when the news was written), saved locally"""
    try:
        imgs = json.loads(row.get("images") or "[]") if isinstance(row.get("images"), str) else (row.get("images") or [])
    except Exception:
        imgs = [x for x in re.split(r"[\s,]+", str(row.get("images") or "")) if x.startswith("http")]
    url = next((str(u).split("#", 1)[0] for u in imgs if str(u).startswith("http")), "")      # owner 11 Dec: without the "#ai" mark
    if not url:
        return None
    f = work / f"{row.get('story_id')}.jpg"
    try:
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        f.write_bytes(r.content)
        return f
    except Exception as e:
        log("picture not read for", row.get("story_id"), str(e)[:120])
        return None


def caption(items, info, day):
    n = len(items)
    reach = P.CONFIG.get("reach") or {}
    nums = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣"]
    if n == 1:
        it = items[0]
        lines = [f"📍 {info['town']} | {it['hl']}", ""]
        for s in it["secs"][:3]:
            lines += [f"▪️ {re.sub(r'<[^>]+>', '', x)}" for x in s["lines"][:3]]
    else:
        lines = [f"📍 {info['town']} | ஒரே பார்வையில் இன்றைய {n} செய்திகள் 👉", ""]
        lines += [f"{nums[i]} {it['hl']}" for i, it in enumerate(items)]
        lines += ["", "➡️ ஒவ்வொரு செய்தியின் முழு விவரமும் அடுத்தடுத்த slide-களில் - Swipe செய்து பாருங்கள்."]
    save = getattr(P, "SAVE_LINE", "") or f"{info['town']} செய்திகளைத் தவறவிடாமல் இருக்க Save செய்து Follow செய்யுங்கள் 📌"
    lines += ["", save, P.AI_LINE]
    import hashtag_set
    tags = hashtag_set.owner_set(reach, "\n".join(lines)) or [P.TAG, "#TamilNews"]
    lines += ["", " ".join(dict.fromkeys(tags))]
    cap = "\n".join(lines)
    for o in P.OUTLETS:      # never a paper's name in the post (the first comment carries the sources)
        if o != "ஆதாரம்":
            cap = cap.replace(o, "")
    return cap[:2150]


def with_sources(cap, rows):
    """owner 13 Dec (first_comment off): the caption ends with one 📰 Source line per news - its paper and article link, as on the
    reels; a too-long caption is cut in its news text, never in the sources"""
    import sourcelink
    lines = []
    for i, r in enumerate(rows, 1):
        src = str(r.get("source") or "").strip()
        names = ", ".join(P.source_names(r)) or (sourcelink.site_name(src) if src.startswith("http") else "")
        if not names:
            continue
        lines.append(f"{i}. {names}" + (f": {sourcelink.shown(src)}" if src.startswith("http") else ""))
    if not lines:
        return cap
    tail = "📰 Source:\n" + "\n".join(lines)
    room = 2150 - len(tail) - 2
    return (cap[:max(0, room)].rstrip() + "\n\n" + tail)[:2150]


def comment(rows):
    """ONE first comment for the carousel: every news's paper, date and article link (a power cut names none), then the kind lines once"""
    import sourcelink
    rows = [r for r in rows if P.has_comment(P.comment_kind(r)) and P.source_names(r)]
    if not rows:
        return ""
    if len(rows) == 1:
        return P.source_comment(rows[0])

    def build(links):
        out = ["📰 Source:"]
        for i, r in enumerate(rows, 1):
            link, day = str(r.get("source") or "").strip(), P.news_day(r)
            out.append(f"{i}. {', '.join(P.source_names(r))}" + (f" ({day})" if day else "")
                       + (f"\n🔗 {sourcelink.shown(link)}" if links and re.fullmatch(r"https?://\S+", link) else ""))
        hot = any(P.is_sensitive(P.comment_kind(r)) for r in rows)
        accused = any(P.comment_kind(r)["kind"] == "crime" or P.comment_kind(r)["not_guilty"] for r in rows)
        return "\n\n".join(["\n".join(out)] + ([P.NOT_GUILTY] if accused else []) + ([P.RESPECT, P.COMMENT_DM] if hot else [P.COMMENT_PURPOSE["other"]]))
    msg = build(True)
    return (msg if len(msg) <= P.COMMENT_MAX else build(False))[:P.COMMENT_MAX]      # very long links: the papers' names are kept


def slide_videos(jpgs, work, day, seed_extra=0):
    """each slide -> a 6-second 1080x1350 MP4 with its part of ONE music track (the day's mood; a new melody each day), so the music
    carries on as people swipe"""
    sys.path.insert(0, str(ROOT / "reel"))
    import music
    import gold_reel
    mood = MOODS[day.toordinal() % len(MOODS)]
    seed = day.toordinal() * 7 + seed_extra
    total = SLIDE_S * len(jpgs)
    wav = work / "music.wav"
    music.main(str(wav), total, seed, mood)
    ff = gold_reel.ffmpeg()
    out = []
    for k, j in enumerate(jpgs):
        mp4 = work / f"slide_{k + 1:02d}.mp4"
        t0 = k * SLIDE_S
        subprocess.run([ff, "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(j), "-ss", f"{t0:.2f}",
                        "-t", f"{SLIDE_S:.2f}", "-i", str(wav), "-map", "0:v", "-map", "1:a", "-t", f"{SLIDE_S:.2f}",
                        "-vf", "scale=1080:1350,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                        "-r", "30", "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
                        "-af", f"afade=t=in:d=0.25,afade=t=out:st={SLIDE_S - 0.35:.2f}:d=0.35", "-movflags", "+faststart", str(mp4)],
                       check=True)
        out.append(mp4)
    log(f"music: {mood} (seed {seed}), {len(out)} slide videos")
    return out


def publish_video_carousel(token, vurls, cap):
    uid, _ = P.ig_account(token)
    kids = [P.ig("POST", f"{uid}/media", token, media_type="VIDEO", video_url=u, is_carousel_item="true")["id"] for u in vurls]
    for k in kids:
        P.wait_ready(k, token, 10)
    form = P.with_ai_label(dict(media_type="CAROUSEL", children=",".join(kids), caption=cap))      # owner 29 Dec: Meta's AI label, as on every other post
    try:
        cid = P.ig("POST", f"{uid}/media", token, **form)["id"]
    except RuntimeError as e:
        if P.CONFIG.get("ai_label_must", True) or not form.pop("is_ai_generated", None) or P.ig_limit_kind(e) or not P.label_refused(e):
            raise
        log("Instagram refused the AI label - posted without it:", str(e)[:200])
        cid = P.ig("POST", f"{uid}/media", token, **form)["id"]
    P.wait_ready(cid, token, 5)
    mid = P.ig("POST", f"{uid}/media_publish", token, creation_id=cid)["id"]
    try:        # the post is out: a failed link lookup must never make the picture carousel go out a second time
        return mid, P.ig("GET", mid, token, fields="permalink").get("permalink", "")
    except Exception as e:
        log("posted, but the link was not read:", str(e)[:150])
        return mid, ""


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    cut = (datetime.now(IST) - timedelta(days=3)).date().isoformat()
    st["posts"] = [x for x in st.get("posts", []) if str(x.get("day", "")) >= cut]
    st["left"] = {k: v for k, v in (st.get("left") or {}).items() if str(k) >= cut}
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def post_one(rows, info, now, slot, part, st):
    sid = f"CAR-{now:%Y%m%d}-{slot:%H%M}-{part}"
    work = OUT / sid
    work.mkdir(parents=True, exist_ok=True)
    items = []
    for r in rows:
        img = picture(r, work)
        if img is None:      # no picture (NOIMAGE): the designed news background the reels use (poster/newsbg.py)
            try:
                import newsbg
                img = Path(newsbg.make(r, work / f"{r.get('story_id')}_bg.jpg"))
            except Exception as e:
                log("background not made for", r.get("story_id"), str(e)[:120])
        items.append(item(r, img))
    jpgs = R.render(items, work, info, tdate(now), log=log)
    cap = caption(items, info, now.date())
    com = comment(rows)
    if not P.CONFIG.get("first_comment", False):      # owner 13 Dec: no first comment - the 📰 Source lines go in the caption
        cap = with_sources(cap, rows)
        com = ""
    (work / "caption.txt").write_text(cap + "\n\n---- first comment ----\n" + com, encoding="utf-8")
    log(f"{sid}: {len(rows)} news -", [r.get("story_id") for r in rows])
    log("caption:\n" + cap)
    if DRY:
        log(f"DRY RUN: {work} - not posted")
        return True
    token = P.bridge_get("token", page=PAGE)["token"]
    urls = [P.upload(j, "image") for j in jpgs]
    mid = link = ""
    if len(jpgs) > 1 and CFG.get("music", True):
        try:
            vids = slide_videos(jpgs, work, now.date(), part)
            vurls = [P.upload(v, "video") for v in vids]
            mid, link = publish_video_carousel(token, vurls, cap)
            log("carousel (with music) posted:", link)
        except Exception as e:
            if P.is_limit_error(e):
                raise
            log("the music carousel did not go out - the picture carousel is posted instead:", str(e)[:200])
    if not mid:
        mid, link, _, _ = P.publish_carousel(token, urls, cap, "", f"{info['brand']} - today's news in one post")
        log("posted:", link)
    st.setdefault("posts", []).append({"day": now.date().isoformat(), "slot": f"{slot:%H:%M}", "id": sid, "media_id": mid,
                                       "permalink": link, "stories": [r.get("story_id") for r in rows]})
    save_state(st)
    for r in rows:      # each news is done for this page: never made into a reel
        try:
            P.bridge_post("posted", {"row": r["row"], "page": PAGE, "kind": "reel", "permalink": link, "media_id": mid,
                                     "caption": cap, "quiet": True, "checks": f"news carousel {sid}"})
        except Exception as e:      # owner 14 Dec: shown as an error - an unmarked news could be posted again as a reel
            log("Sheet not marked for", r.get("story_id"), str(e)[:150])
            P.alert("Sheet not marked", f"news carousel {sid}: {r.get('story_id')} posted in the carousel but not marked in the Sheet ({str(e)[:150]})")
    if com:
        try:
            P.ig("POST", f"{mid}/comments", token, message=com)
            log("source comment added")
        except Exception as e:
            log("source comment not added (post itself is fine):", str(e)[:200])
    P.record_posted(sid, {"headline_ta": " | ".join(i["hl"] for i in items)[:200]}, link, "post" if len(rows) == 1 else "carousel", mid, cap)
    if com:
        P.remember_comment(mid, com)
    try:
        import facebook
        facebook.share(PAGE, sid, "photos", urls, cap, P.TAG, always=True, comment=com)
    except Exception as e:
        log("Facebook step skipped:", str(e)[:150])
    return True


def main():
    now = datetime.now(IST)
    at = os.environ.get("LOWCAR_AT", "").strip()
    if DRY and re.fullmatch(r"\d{1,2}:\d{2}", at):      # a dry run only: make today's slides as if it were this time
        h, m = map(int, at.split(":"))
        now = now.replace(hour=h, minute=m, second=0, microsecond=0)
        log(f"dry run as if at {now:%H:%M} IST")
    if not CFG.get("on"):
        log("the news carousel is switched off (config.json lowcar.on)")
        return 0
    if not P.live_allowed():
        return 0
    slot = L.current_slot(CFG, now)
    # start only in the first 50 minutes after a slot, so the post is out well before the 90-minute release to reels
    if slot is None or now > slot + timedelta(minutes=min(50, int(CFG.get("release_min", 90)) - 30)):
        log(f"no carousel time now ({now:%H:%M} IST; carousel times {CFG.get('at')}) - nothing to do")
        return 0
    st = load_state()
    today = now.date().isoformat()
    posted = [x for x in st.get("posts", []) if x.get("day") == today]
    done = {x.get("slot") for x in posted}
    if f"{slot:%H:%M}" in done and not DRY:
        log(f"the {slot:%H:%M} carousel is already posted today")
        return 0
    if len({x.get("slot") for x in posted}) >= L.per_day(CFG) and not DRY:      # owner 13 Dec: at most 2 carousels a day
        log(f"already {len(done)} carousel(s) today (at most {L.per_day(CFG)})")
        return 0
    if not DRY:
        why = P.ig_paused(PAGE)
        if why:
            log(f"Instagram posting is paused on {PAGE} ({why}) - the news goes out as reels after the hold")
            return 0
    rows = P.bridge_get("queue").get("rows", [])
    cand = candidates(rows, slot, now, st)
    if not cand:
        log(f"no low-interest news waiting for the {slot:%H:%M} carousel")
        return 0
    now_rows, left = take(cand)      # owner 13 Dec: one post of 5-7 news; the rest wait for the next carousel (while fresh)
    if left and not DRY:
        remember_left(st, slot, left)
        save_state(st)
        log(f"{len(left)} news wait for the next carousel:", [r.get("story_id") for r in left])
    if not now_rows:
        log(f"only {len(cand)} news for the {slot:%H:%M} carousel (at least {int(CFG.get('min', 5))}) - no carousel now")
        return 0
    if not DRY and (P.CONFIG.get("posting") or {}).get("gap_for_all") and P.gap_not_over({"story_id": f"carousel {slot:%H:%M}"}, PAGE):
        return 0      # 31 Dec: the gap after every post and the day's 15, for the carousel too
    info = page_info()
    try:
        post_one(now_rows, info, now, slot, 1, st)
    except Exception as e:
        log("carousel not posted:", str(e)[:300], "- its news goes out as reels after the hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
