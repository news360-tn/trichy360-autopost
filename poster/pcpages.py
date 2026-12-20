"""owner 20 Dec: three POWER-CUT-ONLY pages - Madurai 360, Ranipet 360, Kallakurichi 360 - run from this repository (no new repository).

For each page that is switched on (poster/pcpages.json "on" and the page's "on") AND has its GitHub secrets - either
IG_TOKEN_<PAGE> (Instagram only: the Instagram-login token, 60 days, refreshed every run) or FB_PAGE_ID_<PAGE> + FB_TOKEN_<PAGE> (the
Facebook page id and its page token: Instagram + Facebook; the Instagram account linked to that Facebook page is found with it) - this job:
  1. finds the power-cut notices of the page's district (Google News / Bing searches + the district's Dinamalar page),
  2. reads each notice laid out by day and substation (research_free/cutsplit.py, the same reader as the 7 pages), keeps only the
     substations of THIS district, and only the cuts of today (before "same_day_until_hour") or a later day that are not posted yet,
  3. writes the story with EVERY area name (cutsplit: split by substation when one reel would pass 88 s, never an area left out),
  4. makes the same power-cut reel as Trichy 360 (poster/post.py + reel/reel4.py: same sound, effects, colour, the owner's power-cut
     pictures) with the page's own logo, name and follow line,
  5. posts it to the page's Instagram (the file, Instagram API with Facebook login) and Facebook (video_reels).
The posted cuts are kept in poster/pcpages_state/<page>.json (the workflow commits it), so a cut is never posted twice.

  python poster/pcpages.py live           # live=<n>: the pages switched on that have their secrets (the workflow stops at 0)
  python poster/pcpages.py find [page]    # the notices it would post now (nothing made, nothing posted)
  python poster/pcpages.py run [page]     # make + post (PCPAGES_DRY=1: make the reel only, post nothing)
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _d in (HERE, ROOT / "research_free"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

CFG_FILE = HERE / "pcpages.json"
STATE_DIR = HERE / "pcpages_state"
OUT = ROOT / "out" / "pcpages"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
PAPERS = ("dinamalar.com", "dinamani.com", "dailythanthi.com", "maalaimalar.com", "hindutamil.in", "tamil.news18.com", "tamil.samayam.com")
DRY = os.environ.get("PCPAGES_DRY", "") in ("1", "true", "yes")


def log(*a):
    print(datetime.datetime.now(IST).strftime("%H:%M:%S"), "[pcpages]", *a, flush=True)


def cfg():
    return json.loads(CFG_FILE.read_text(encoding="utf-8"))


def now_ist():
    return datetime.datetime.now(IST)


# ---------------------------------------------------------------- which pages run
def creds(key):
    import facebook
    return facebook.creds(key)


IG_HOST = "https://graph.instagram.com"


def ig_token(key):
    """owner 20 Dec ("today Instagram only"): the page's Instagram-login token (GitHub secret IG_TOKEN_<PAGE>) - no Facebook page needed"""
    return os.environ.get("IG_TOKEN_" + re.sub(r"[^A-Z0-9]", "_", key.upper()), "").strip()


def page_state(key, c=None):
    """('live' | 'off' | 'no secrets', why) of one page"""
    c = c or cfg()
    p = (c.get("pages") or {}).get(key)
    if not p:
        return "off", "not a page of poster/pcpages.json"
    if not c.get("on") or not p.get("on"):
        return "off", "switched off in poster/pcpages.json (the owner switches it on after adding the secrets)"
    if not creds(key) and not ig_token(key):
        k = key.upper()
        return "no secrets", f"neither IG_TOKEN_{k} (Instagram only) nor FB_PAGE_ID_{k} + FB_TOKEN_{k} (Instagram + Facebook) is set"
    return "live", ""


def live_pages(only=None, c=None):
    c = c or cfg()
    out = []
    for key in c.get("pages") or {}:
        if only and key != only:
            continue
        st, why = page_state(key, c)
        log(f"{key}: {st}{' - ' + why if why else ''}")
        if st == "live":
            out.append(key)
    return out


# ---------------------------------------------------------------- the district (what cutsplit needs to tell our substations)
def _sq(t):
    return re.sub(r"[\s.]+", "", str(t or ""))


class District:
    """the small district object cutsplit.own_sub / own_district read (has_place, other_district, SECTION_NAMES)"""

    def __init__(self, key, p):
        self.key = key
        self.p = p
        self.SECTION_NAMES = tuple(p.get("section_names") or [p["district_ta"]])
        self.towns = [t for t in (p.get("towns_ta") or []) + [p["district_ta"]] if t]
        import allnews
        own = set(self.SECTION_NAMES) | {p["district_ta"]}
        self.others = [d for d in allnews.TN_DISTRICTS if d not in own and not any(d.startswith(o) or o.startswith(d) for o in own)]

    def has_place(self, text):
        t = _sq(text)
        return any(_sq(w) and _sq(w) in t for w in self.towns)

    def names_other(self, text):
        t = _sq(text)
        return any(_sq(d) in t for d in self.others)

    def other_district(self, text):
        """names another district, or a town of the 7 pages' districts / the towns allnews knows elsewhere (Manapparai, Udumalai ...),
        and no town of ours"""
        if self.has_place(text):
            return False
        if self.names_other(text):
            return True
        import allnews
        t = _sq(text)
        return bool(allnews.has_place(text)) or any(_sq(w) and _sq(w) in t for w in allnews.OTHER_PLACES)

    def article_ours(self, url, title, text=""):
        """the article is this district's own notice (owner 20 Dec: the WHOLE district, not only the listed towns): the paper's page of this
        district, or its headline - else the opening lines of the notice - names this district and no other"""
        u = str(url or "").lower()
        if any(w in u for w in self.p.get("url_words") or []) or (self.p.get("dinamalar") and self.p["dinamalar"] in u):
            return True
        for t in (title, str(text or "")[:300]):
            if any(_sq(n) in _sq(t) for n in self.SECTION_NAMES) and not self.names_other(t):
                return True
        return False


def our_blocks(art, dist, today):
    """[(block, [our substations])] of one article: a notice laid out by day / substation (Dinamalar, Dinamani) or by district (Samayam)"""
    import cutsplit
    title, text = art.get("title") or "", art.get("text") or ""
    out = []
    blocks = cutsplit.parse_notice(f"{title}\n{text}", today)
    if blocks:
        ours = dist.article_ours(art.get("url"), title, text)
        for b in blocks:
            if ours:      # the district's own notice: every substation, except one whose office / areas are another district's
                mine = [s for s in b["subs"] if not dist.other_district(" ".join([s.get("name") or "", s.get("office") or ""]))]
            else:
                mine = [s for s in b["subs"] if cutsplit.own_sub(s, dist)]
            if mine:
                out.append((b, mine))
        return out
    for b in cutsplit.parse_districts(text, title, today):
        if cutsplit.own_district(b["district"], dist):
            out.append((b, list(b["subs"])))
    return out


def cut_fresh(day, today, now=None, c=None):
    """a cut of a later day, or of today before the hour in pcpages.json same_day_until_hour (14:00) - never a cut that is over"""
    now = now or now_ist()
    c = c or cfg()
    if day > today:
        return True
    return day == today and now.hour < int(c.get("same_day_until_hour") or 14)


# ---------------------------------------------------------------- what is posted (poster/pcpages_state/<page>.json)
def state_file(key):
    return STATE_DIR / f"{key}.json"


def load_state(key):
    try:
        return json.loads(state_file(key).read_text(encoding="utf-8"))
    except Exception:
        return {"posted": [], "tries": {}}


def save_state(key, st):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    cut = (now_ist() - datetime.timedelta(days=20)).date().isoformat()
    st["posted"] = [r for r in st.get("posted") or [] if str(r.get("day") or "") >= cut]
    state_file(key).write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def filed_rows(st):
    """the rows cutsplit.sub_covered reads: (cut days, squashed areas + headline, squashed headline)"""
    import cutsplit
    rows = []
    for r in st.get("posted") or []:
        try:
            d = datetime.date.fromisoformat(r["day"])
        except Exception:
            continue
        areas = " ".join(a for s in r.get("subs") or [] for a in s.get("areas") or [])
        rows.append(({d}, cutsplit._squash(f"{r.get('headline', '')} {areas}"), cutsplit._squash(r.get("headline", ""))))
    return rows


def posted_today(st, today=None):
    today = (today or now_ist().date()).isoformat()
    return sum(1 for r in st.get("posted") or [] if str(r.get("at") or "")[:10] == today and (r.get("ig") or r.get("fb")))


def story_id(key, day, subs):
    h = hashlib.sha1(json.dumps([[s.get("name"), s.get("areas")] for s in subs], ensure_ascii=False).encode()).hexdigest()[:6]
    return f"{key.upper()}-PC-{day:%Y%m%d}-{h}"


# ---------------------------------------------------------------- finding the notices
def queries(p):
    d = p["district_ta"]
    q = [f"{d} மின்தடை", f"{d} நாளை மின்தடை", f"{d} மின் நிறுத்தம்", f"{d} மாவட்டம் மின்தடை பகுதிகள்"]
    q += [f"{t} மின்தடை" for t in (p.get("towns_ta") or [])[1:4]]
    q += [f"{p['district_en']} power shutdown"]
    return q


def find_links(key, p):
    """[{url, title, source, published}] power-cut links of this district (searches + the district's Dinamalar page)"""
    import allnews
    import cutsplit
    import freshness
    items = []
    if p.get("dinamalar"):
        try:
            h = allnews._get(f"https://www.dinamalar.com/news/{p['dinamalar']}").text
            for m in re.finditer(r'(?:https://www\.dinamalar\.com)?(/news/[a-z0-9-]+/(?:\d{6,}/[a-z0-9-]+|[a-z0-9-]+/\d{6,}))', h):
                u = "https://www.dinamalar.com" + m.group(1)
                if cutsplit.power_slug(u):
                    items.append({"url": u, "title": "", "source": "தினமலர்", "published": ""})
        except Exception as e:
            log(f"{key}: Dinamalar page not read: {str(e)[:100]}")
    for q in queries(p):
        for fn in (allnews.from_google, allnews.from_bing):
            try:
                items += [x for x in fn(q) if freshness.is_power_cut(x.get("title", ""))]
            except Exception as e:
                log(f"{key}: {fn.__name__} '{q}' failed: {str(e)[:80]}")
    out, seen = [], set()
    for it in items:
        u = it.get("url") or ""
        if "news.google.com" in u:
            try:
                u = allnews.resolve(u)
            except Exception:
                continue
        u = u.split("#")[0]
        if not any(d in u for d in PAPERS) or u in seen:
            continue
        seen.add(u)
        out.append(dict(it, url=u))
    log(f"{key}: {len(out)} power-cut link(s)")
    return out


def notices(key, p, st=None, today=None, links=None, read=None):
    """[(day, block, substations, article)] - this district's cuts not posted yet, soonest first; every substation of a day once"""
    import allnews
    import cutsplit
    today = today or now_ist().date()
    st = st if st is not None else load_state(key)
    dist = District(key, p)
    rows = filed_rows(st)
    read = read or allnews.article_any
    taken = []      # substations taken from an earlier article in this run (two papers print the same notice)
    out = []
    for it in (links if links is not None else find_links(key, p)):
        try:
            art = read(it["url"]) or {}
        except Exception as e:
            log(f"{key}: not opened {it['url'][:90]}: {str(e)[:80]}")
            continue
        art = dict(art, url=it["url"], title=art.get("title") or it.get("title") or "", source=it.get("source") or art.get("source") or "")
        got = our_blocks(art, dist, today)
        log(f"{key}: {it['url'][:80]} - {len(got)} cut day(s) of this district: "
            + (", ".join(f"{b['day']:%d %b} {len(m)} substation(s)" + ("" if cut_fresh(b["day"], today) else " (over)") for b, m in got) or "none"))
        for b, mine in got:
            if not cut_fresh(b["day"], today):
                continue
            fresh = [s for s in mine if not cutsplit.sub_covered(b["day"], s, rows + taken)]
            if not fresh:
                continue
            for s in fresh:
                taken.append(({b["day"]}, cutsplit._squash(" ".join(s["areas"])), ""))
            out.append((b["day"], b, fresh, art))
    out.sort(key=lambda x: x[0])
    return out


# ---------------------------------------------------------------- the story, the reel, the caption
def stories(key, p, day, block, subs, art, today=None):
    """[row] - one per group of substations that fits one reel (cutsplit.pack_subs: never inside a substation's list)"""
    import cutsplit
    import cutshare
    today = today or now_ist().date()
    rows = []
    for mine in cutsplit.pack_subs(block, subs, today):
        d = cutsplit._draft(block, mine, p["district_ta"], p["follow"], today, cutshare)
        rows.append({"story_id": story_id(key, day, mine), "headline_ta": d["tamil_headline"], "headline_en": d["english_headline"],
                     "category": "மின் தடை", "location": d["location"], "reel_script": d["reel_script"], "caption": d["caption"],
                     "slides_spec": d["slides_spec"], "source": art.get("url") or "", "source_name": art.get("source") or "",
                     "published": art.get("published") or "", "researched": now_ist().isoformat(timespec="seconds"),
                     "_day": day.isoformat(), "_subs": d["_cut_subs"]})
    return rows


def caption(p, row):
    src = row.get("source_name") or ""
    lines = [row["caption"].replace("உள்ளூர் செய்திகளுக்கு Follow செய்யுங்கள் 🙏", f"{p['label']} - மின்தடை அறிவிப்புகளுக்கு Follow செய்யுங்கள் 🙏")]
    if src:
        lines += ["", f"📰 ஆதாரம்: {src}"]
    lines += ["", " ".join(p.get("hashtags") or [])]
    return "\n".join(lines)[:2200]


def make_reel(key, p, row):
    """the Trichy power-cut reel with this page's logo / name / follow line; returns the mp4 path"""
    import post
    post.PAGE = key
    post.FOLLOW_LINE = p["follow"]
    post.PROMO_NOW = None
    post.CONFIG = dict(post.CONFIG, map_intro=False)      # the opening zoom is the Trichy map - never on another district's reel
    os.environ["REEL_OUTRO_EN"] = p["outro_en"]
    os.environ["REEL_NO_MAP"] = "1"
    work = OUT / row["story_id"]
    work.mkdir(parents=True, exist_ok=True)
    images = post.owner_cut_files(row, work)
    if not images:
        raise RuntimeError("the owner's power-cut pictures (reel/assets/powercut) were not found")
    spec = dict(row["slides_spec"], date=post.chip_date(row))
    return post.render_reel(row, spec, images, work)


# ---------------------------------------------------------------- posting (Instagram file upload, Facebook video_reels)
def _host(key):
    def up(path, kind="video"):
        import r2host
        return r2host.put_file(path, kind, key)
    return up


def _ig(method, path, tok, **data):
    import requests
    ver = os.environ.get("IG_API_VERSION", "v23.0")
    data = dict(data, access_token=tok)
    r = requests.request(method, f"{IG_HOST}/{ver}/{path}", params=data if method == "GET" else None,
                         data=data if method == "POST" else None, timeout=120)
    try:
        j = r.json()
    except ValueError:
        j = {"error": r.text[:200]}
    if r.status_code >= 400 or "error" in j:
        raise RuntimeError(f"Instagram {path.split('/')[-1]}: {str(j.get('error', j))[:250]}")
    return j


def ig_token_days(key, tok):
    """the Instagram-login token lives 60 days: refreshed once a run (Meta extends it); the days left are logged, a warning under 10"""
    try:
        import requests
        r = requests.get(f"{IG_HOST}/refresh_access_token", params={"grant_type": "ig_refresh_token", "access_token": tok}, timeout=60)
        days = int((r.json() or {}).get("expires_in") or 0) // 86400 if r.status_code == 200 else None
    except Exception:
        days = None
    if days is not None:
        log(f"{key}: Instagram token valid for about {days} more days" + (" - RENEW IG_TOKEN_" + key.upper() + " SOON" if days < 10 else ""))
    return days


def post_instagram_login(key, path, cap):
    """(media id, link) with the Instagram-login token: Meta takes only a LINK here, so the reel goes to R2 first"""
    tok = ig_token(key)
    ig_token_days(key, tok)
    me = _ig("GET", "me", tok, fields="user_id,username")
    uid = me.get("user_id") or me.get("id")
    log(f"{key}: Instagram account @{me.get('username')}")
    url = _host(key)(path)
    cid = _ig("POST", f"{uid}/media", tok, media_type="REELS", video_url=url, caption=cap, share_to_feed="true", thumb_offset="900")["id"]
    end = time.time() + 600
    while time.time() < end:
        time.sleep(10)
        s = _ig("GET", cid, tok, fields="status_code").get("status_code")
        if s == "FINISHED":
            break
        if s in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the reel ({s})")
    else:
        raise RuntimeError("Instagram still processing after 10 minutes")
    mid = _ig("POST", f"{uid}/media_publish", tok, creation_id=cid)["id"]
    try:
        link = _ig("GET", mid, tok, fields="permalink").get("permalink") or ""
    except Exception:
        link = ""
    return mid, link


def post_instagram(key, path, cap):
    """(media id, link): the reel FILE to the Instagram account linked to the page's Facebook page; the R2 link when the file is refused"""
    import facebook
    import igdirect
    import localmedia
    if not creds(key):      # Instagram only (no Facebook page yet)
        return post_instagram_login(key, path, cap)
    d = igdirect.ready(key, fresh=True)
    if not d:
        raise RuntimeError("the Facebook page is not linked to an Instagram professional account, or the token lacks instagram_basic / "
                           "instagram_content_publish")
    ig_id, tok = d
    prm = dict(media_type="REELS", caption=cap, share_to_feed="true", thumb_offset="900")
    try:
        c = facebook._call("POST", f"{ig_id}/media", tok, upload_type="resumable", **prm)
        cid = c["id"]
        uri = str(c.get("uri") or "")
        localmedia.send(uri if uri.startswith("https://rupload.facebook.com/") else igdirect.upload_url(cid), tok, str(path))
    except Exception as e:
        log(f"{key}: Instagram file upload not used ({str(e)[:150]}) - the R2 link is sent")
        c = facebook._call("POST", f"{ig_id}/media", tok, video_url=_host(key)(path), **prm)
        cid = c["id"]
    end = time.time() + 600
    while time.time() < end:
        time.sleep(10)
        s = facebook._call("GET", cid, tok, fields="status_code,status").get("status_code")
        if s == "FINISHED":
            break
        if s in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the reel ({s})")
    else:
        raise RuntimeError("Instagram still processing after 10 minutes")
    mid = facebook._call("POST", f"{ig_id}/media_publish", tok, creation_id=cid)["id"]
    try:
        link = facebook._call("GET", mid, tok, fields="permalink").get("permalink") or ""
    except Exception:
        link = ""
    return mid, link


def post_facebook(key, path, cap):
    import facebook
    import localmedia
    pid, tok = creds(key)
    localmedia.set_uploader(_host(key))
    return facebook.publish_reel(pid, tok, localmedia.ref(path), cap)


# ---------------------------------------------------------------- the run
def run_page(key, c=None, today=None, dry=None):
    c = c or cfg()
    dry = DRY if dry is None else dry
    p = c["pages"][key]
    st = load_state(key)
    if posted_today(st) >= int(c.get("daily_max") or 10):
        log(f"{key}: {c.get('daily_max')} power cuts posted today - the next ones tomorrow")
        return 0
    done = 0
    for day, block, subs, art in notices(key, p, st, today):
        for row in stories(key, p, day, block, subs, art, today):
            if done >= int(c.get("max_per_run") or 2):
                return done
            sid = row["story_id"]
            if int((st.get("tries") or {}).get(sid) or 0) >= 3:
                log(f"{key}: {sid} failed 3 times - left out")
                continue
            log(f"{key}: {sid} {row['headline_ta']} ({sum(len(s['areas']) for s in row['_subs'])} areas)")
            try:
                mp4 = make_reel(key, p, row)
            except Exception as e:
                log(f"{key}: reel not made: {str(e)[:200]}")
                st.setdefault("tries", {})[sid] = int(st.get("tries", {}).get(sid) or 0) + 1
                save_state(key, st)
                continue
            if dry:
                log(f"{key}: DRY - reel made, nothing posted: {mp4}")
                done += 1
                continue
            cap = caption(p, row)
            rec = {"story": sid, "day": row["_day"], "headline": row["headline_ta"], "subs": row["_subs"], "source": row["source"],
                   "at": now_ist().isoformat(timespec="seconds"), "ig": "", "fb": "", "errors": []}
            try:
                mid, link = post_instagram(key, mp4, cap)
                rec["ig"] = link or mid
                log(f"{key}: Instagram posted {rec['ig']}")
            except Exception as e:
                rec["errors"].append("instagram: " + str(e)[:200])
                log(f"{key}: Instagram not posted: {str(e)[:200]}")
            try:
                if creds(key):      # Instagram only until the page's Facebook secrets are added
                    vid, link = post_facebook(key, mp4, cap)
                    rec["fb"] = link or vid
                    log(f"{key}: Facebook posted {rec['fb']}")
            except Exception as e:
                rec["errors"].append("facebook: " + str(e)[:200])
                log(f"{key}: Facebook not posted: {str(e)[:200]}")
            if rec["ig"] or rec["fb"]:
                st.setdefault("posted", []).append(rec)      # never posted twice (a platform that failed is told in the log)
                done += 1
            else:
                st.setdefault("tries", {})[sid] = int(st.get("tries", {}).get(sid) or 0) + 1
            save_state(key, st)
    return done


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "run"
    only = argv[2] if len(argv) > 2 else None
    c = cfg()
    if cmd == "status":
        for key in c["pages"]:
            print(key, *page_state(key, c))
        return 0
    if cmd == "live":      # the workflow's gate: nothing is installed or made while no page is live
        print(f"live={len(live_pages(only, c))}")
        return 0
    if cmd == "find":
        for key in ([only] if only else list(c["pages"])):
            for day, block, subs, art in notices(key, c["pages"][key], today=None):
                print(key, day, art.get("url"), "|", "; ".join(f"{s['name']}: {len(s['areas'])}" for s in subs))
        return 0
    keys = ([only] if only and DRY else live_pages(only, c))
    if not keys:
        log("no power-cut page is live - nothing to do")
        return 0
    for key in keys:
        try:
            run_page(key, c)
        except Exception as e:
            log(f"{key}: run failed: {str(e)[:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
