"""Trichy 360 - owner 1 Nov: POWER-SHUTDOWN news is posted at once, WITHOUT the owner's tick (every other news waits for the
6 AM / 4 PM pick e-mail).

Every hour 6 AM - 10 PM IST (.github/workflows/powercut.yml):
  find    Dinamani + Dinamalar Trichy pages (main) and Covai Mail (backup) -> power-cut notices of Trichy district whose cut day
          is today (and not over) or later -> research_free/results/powercut_urls.txt (written by collect.py, then posted at once)
  verify  exit 0 when every power cut written today is on Instagram, exit 3 when one is not (the workflow retries, then fails loudly)

Never twice: the same cut day + the same place (Dinamani, Dinamalar and Covai Mail print the same notice) is written once, and a cut
already in the Sheet is skipped. Never late: a cut whose day has passed, or that ends within the hour, is skipped.
"""
import datetime, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import allnews      # noqa: E402

# ---- the only part that differs between the Trichy and the Namakkal copy of this file
QUERIES = ["திருச்சி மின்தடை", "திருச்சிராப்பள்ளி மின்தடை", "நாளைய மின்தடை திருச்சி", "மணப்பாறை மின்தடை", "ஸ்ரீரங்கம் மின்தடை", "லால்குடி மின்தடை",
           "முசிறி மின்தடை", "துறையூர் மின்தடை", "திருச்சி மின் நிறுத்தம்"]
SITES = ("dinamani.com", "dinamalar.com")      # order = preference when two papers print the same cut
# owner 11 Dec: more papers (the order is the credit when two print the same cut); News18 only while its galleries can be read
MAIN_SITES = SITES
SITES = SITES + ("dailythanthi.com", "maalaimalar.com", "hindutamil.in", "tamil.news18.com")
_D = QUERIES[0].split()[0]
NEW_QUERIES = [q for q in (f"{_D} நாளை மின்தடை", f"{_D} மின் நிறுத்தம்", f"மின்விநியோகம் இருக்காது {_D}") if q not in QUERIES]
NEWS18 = "tamil.news18.com"
NEWS18_SLUG = "trichy"      # News18's own district path: /photogallery/<slug>/ or /<slug>/
NEWS18_SAMPLE = "https://tamil.news18.com/photogallery/salem/tnpdcl-announced-tomorrow-power-shutdown-in-some-area-of-salem-sek-mkn-29-local18-2271120.html"
DISTRICT_URL = ("district-news-trichirappalli", "edition-trichy/trichy")      # a link of the district's own page
# ----
# owner 13 Nov: the daily STATE-WIDE lists name every district's areas - a cut is often printed only there. Only OUR district's part
# is used (allnews.district_section); a list without a Trichy part is refused as 'not this district'.
STATE_SITES = ("tamil.abplive.com", "tamil.samayam.com", "tamil.news18.com")      # owner 11 Dec: News18 back (its galleries are read), only while they can be read
MULTI_QUERIES = ["நாளைய மின்தடை துணை மின் நிலையம்", "நாளை மின்தடை பகுதிகள் துணை மின்நிலையம்"]
STATE_QUERIES = ["தமிழகத்தில் நாளை மின்தடை", "தமிழ்நாட்டில் நாளை மின்தடை பகுதிகள்"]

STATE = HERE / "archive" / "powercut_state.json"
URLS = HERE / "results" / "powercut_urls.txt"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DRY = os.environ.get("POWERCUT_DRY", "") == "1"


def pid(url):
    """the same id as poster/post.py owner_picked() uses"""
    import hashlib
    return "C" + hashlib.sha1(url.encode()).hexdigest()[:7]


def pid_forms(url):
    u = str(url or "").strip()
    forms = {u, u.replace("://www.dinamalar", "://l-www.dinamalar"), u.replace("://l-www.dinamalar", "://www.dinamalar"),
             u.replace("/amp/story/", "/"), u.rstrip("/")}
    forms.add(norm(u) if u else "")      # owner 14 Dec: '.../4403124/slug' and '.../slug/4403124' are one article
    return {pid(x) for x in forms if x}


def bridge_get(action):
    import collect
    return collect.bridge(action)


def recent_rows():
    rr = bridge_get("recent")
    if not rr.get("ok"):
        raise RuntimeError(f"bridge recent: {rr}")
    return rr["rows"]


def status(ids, rows):
    """{id: 'posted' | 'queued RN-x (...)' | 'not written'}"""
    by = {}
    for r in rows:
        for i in pid_forms(r.get("source")):
            by.setdefault(i, r)
    out = {}
    alias = _aliases()      # owner 13 Dec: a notice merged into another one's story has that story's status
    for i in ids:
        r = by.get(i) or by.get(alias.get(i, ""))
        if not r:
            out[i] = "not written"
        elif any(str(v).startswith("http") for k, v in r.items() if k.endswith("_link")) or str(r.get("post_status") or "").lower().startswith(("posted", "partly")):
            out[i] = "posted"
        else:
            out[i] = f"queued {r.get('story_id')} ({r.get('post_status') or 'no status'})"
    return out


def log(*a):
    print(datetime.datetime.now(IST).strftime("%H:%M:%S"), *a, flush=True)


def fr():
    sys.path.insert(0, str(HERE.parent / "poster"))
    import freshness
    return freshness


def load():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"seen": {}, "done": {}}


def save(st):
    cut = (datetime.datetime.now(IST) - datetime.timedelta(days=4)).isoformat()
    st["seen"] = {u: v for u, v in st.get("seen", {}).items() if v.get("at", "") >= cut}      # 4 days of opened links
    st["done"] = {k: v for k, v in st.get("done", {}).items() if v.get("at", "") >= cut}
    st["retried"] = {k: v for k, v in st.get("retried", {}).items() if v.get("at", "") >= cut}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


DM_ID_FIRST = re.compile(r"(dinamalar\.com/news/[a-z0-9-]+)/(\d{6,})/([a-z0-9-]+)$")


def norm(u):
    """one key per article: no '#...' (allnews.SECTION_MARK, '#district-section', is a READING mark - powercut adds it after norm), no
    '?...' (utm_* and other tracking), no 'amp/story' / 'l-www' / id-slug order. owner 14 Dec (Coimbatore RN-1101 / RN-1103, 11 Dec
    00:41 / 00:42: one ABP article posted twice, once plain, once with '#district-section')"""
    u = str(u or "").strip().split("#")[0].split("?")[0].rstrip("/").replace("dinamani.com/amp/story/", "dinamani.com/").replace("://l-www.dinamalar.com", "://www.dinamalar.com")
    return DM_ID_FIRST.sub(r"\1/\3/\2", u)      # owner 14 Dec: Dinamalar's '<id>/<slug>' and '<slug>/<id>' links of one article = one item


def news18_on(st, today=None):
    """owner 11 Dec: News18 Tamil is used again only while its photo galleries can be read - checked once a day on a sample
    gallery (title, 2+ different captions, a power-cut text). Off = its links are left out, as before."""
    if st is None:
        return False
    today = (today or datetime.datetime.now(IST).date()).isoformat()
    p = st.get("news18") or {}
    if p.get("day") == today:
        return bool(p.get("ok"))
    ok, why = False, ""
    try:
        art = allnews.article_any(NEWS18_SAMPLE)
        lines = [x for x in (art.get("text") or "").splitlines() if x.strip()]
        ok = bool(art.get("title")) and len(lines) >= 2 and len(set(lines)) == len(lines) and "மின்" in (art.get("text") or "")
        why = f"title {art.get('title', '')[:50]!r}, {len(lines)} captions, {len(art.get('text') or '')} characters"
    except Exception as e:
        why = str(e)[:120]
    st["news18"] = {"day": today, "ok": ok, "why": why}
    log(f"News18 gallery check: {'ON' if ok else 'OFF'} ({why})")
    return ok


def news18_ours(u):
    """a News18 link filed under OUR district (/photogallery/<slug>/ or /<slug>/)"""
    return bool(re.search(rf"tamil\.news18\.com/(?:photogallery/)?{NEWS18_SLUG}/", u))


def links(st=None, extra_queries=()):
    """article links: the two papers' own district pages (every link, opened once and remembered) + news searches for power cuts
    (only results whose HEADLINE is a power cut are kept - 1 Nov: resolving every search result took over 20 minutes)"""
    items = []
    try:
        items += allnews.from_dinamalar_list()
    except Exception as e:
        log(f"Dinamalar list failed: {str(e)[:120]}")
    try:
        for cfg in json.loads((HERE / "sources.json").read_text(encoding="utf-8")):
            if "dinamani.com" in cfg["url"] and not cfg.get("sibling"):      # owner 13 Dec: a neighbour district's list is for the news pick only
                items += allnews.from_listing(dict(cfg, limit=80))
    except Exception as e:
        log(f"Dinamani list failed: {str(e)[:120]}")
    try:      # owner 13 Dec 22:32: the NEIGHBOURING districts' pages too - their notices often carry OUR district's substations (a Coimbatore-filed
        import cutsplit   # Dinamalar notice with an Udumalai section). Only power-cut links (by their slug); our own part is cut out in check().
        import sources
        for name, url in cutsplit.neighbour_pages(getattr(sources, "DISTRICT", "") or getattr(sources, "LIST_URL", "")):
            try:
                h = sources._get(url)
            except Exception as e:
                log(f"neighbour page {name} not read: {str(e)[:60]}")
                continue
            got = 0
            for m in re.finditer(r'(?:https://www\.dinamalar\.com)?(/news/[a-z0-9-]+/(?:\d{6,}/[a-z0-9-]+|[a-z0-9-]+/\d{6,}))', h):
                u = "https://www.dinamalar.com" + m.group(1)
                if cutsplit.power_slug(u) and not any(x["url"] == u for x in items):
                    items.append({"key": u, "url": u, "title": "", "source": "தினமலர்", "published": "", "via": "neighbour-list", "query": name, "snippet": ""})
                    got += 1
            if got:
                log(f"neighbour page {name}: {got} power-cut link(s)")
    except Exception as e:
        log(f"neighbour pages skipped: {str(e)[:100]}")
    F = fr()
    n18 = news18_on(st)
    more = [d for d in SITES if d not in MAIN_SITES and (d != NEWS18 or n18)]
    any_site = "(" + " OR ".join(f"site:{d}" for d in more) + ")"
    for q in QUERIES[:2] + NEW_QUERIES + list(extra_queries):      # owner 11 Dec: the other papers - one search for all of them
        for fn in (allnews.from_google, allnews.from_bing):
            try:
                items += [x for x in fn(f"{q} {any_site}") if any(d in (x.get("site", "") + x.get("url", "")) for d in more)
                          and F.is_power_cut(x.get("title", ""))]
            except Exception as e:
                log(f"{fn.__name__} '{q}' other papers failed: {str(e)[:80]}")
    for q in QUERIES + NEW_QUERIES:
        for dom in MAIN_SITES:
            for fn in (allnews.from_google, allnews.from_bing):
                try:
                    items += [x for x in fn(f"{q} site:{dom}") if dom in (x.get("site", "") + x.get("url", "")) and F.is_power_cut(x.get("title", ""))]
                except Exception as e:
                    log(f"{fn.__name__} '{q}' {dom} failed: {str(e)[:80]}")
    for q in MULTI_QUERIES:      # owner 13 Dec 22:32: notices of any district (no district name): a substation of ours may be in them
        for dom in MAIN_SITES:
            for fn in (allnews.from_google, allnews.from_bing):
                try:
                    items += [x for x in fn(f"{q} site:{dom}") if dom in (x.get("site", "") + x.get("url", "")) and F.is_power_cut(x.get("title", ""))]
                except Exception as e:
                    log(f"{fn.__name__} '{q}' {dom} failed: {str(e)[:80]}")
    for q in STATE_QUERIES:
        for dom in STATE_SITES:
            for fn in (allnews.from_google, allnews.from_bing):
                try:
                    items += [dict(x, state_list=True) for x in fn(f"{q} site:{dom}")
                              if dom in (x.get("site", "") + x.get("url", "")) and F.is_power_cut(x.get("title", ""))]
                except Exception as e:
                    log(f"{fn.__name__} '{q}' {dom} failed: {str(e)[:80]}")
    out, seen = [], set()
    for it in items:
        u = it["url"]
        if "news.google.com" in u:
            try:
                u = allnews.resolve(u)
            except Exception:
                continue
        u = norm(u)
        if it.get("state_list"):
            if not any(d in u for d in STATE_SITES) or (NEWS18 in u and not n18):
                continue
            u += allnews.SECTION_MARK      # read as: intro + our district's part only
        elif not any(d in u for d in SITES):
            continue
        elif NEWS18 in u and not (n18 and news18_ours(u)):      # owner 11 Dec: News18 - only our district's galleries, only while readable
            continue
        if u in seen:
            continue
        seen.add(u)
        out.append(dict(it, url=u))
    return out


def _town_named(ta, text):
    """owner 14 Dec (Tirupur: MyEB 'உடுமலைப்பேட்டை - no paper notice yet' though RN-756 'உடுமலை இந்திரா நகர்' was posted): the town is
    named in full or by its short form - a word of 5+ letters the MyEB name starts with (உடுமலை / உடுமலைப்பேட்டை); the district's own
    name alone never counts"""
    if not ta:
        return False
    if ta in text:
        return True
    own = tuple(getattr(allnews, "OWN_NAMES", ()))
    return any(len(w) >= 5 and ta.startswith(w) and not w.startswith(own or ("\x00",)) for w in re.findall(r"[\u0B80-\u0BFF]+", text))


LATE_HOUR = 10      # owner 11 Dec: a cut of today found after 10:00 IST is not posted


def site_rank(u):
    return next((i for i, d in enumerate(SITES) if d in u), 9)


def _own_part(it, title, text, today, now):
    """(notice, '') / (None, reason) when the article is laid out by day + substation (Dinamalar) or by district (Samayam) AND this page's
    district has a part of it that is not filed yet - whatever page of the paper filed it; None = not such an article (the usual checks)"""
    try:
        import cutsplit, cutshare
        drafts, why = cutsplit.own_part({"title": title, "text": text}, allnews, cutshare._district(), today)
    except Exception:
        return None
    if drafts is None:
        return None
    if not drafts:
        return None, why or "other district"
    days = sorted({d for d, _ in drafts})
    if days == [today] and now.hour >= LATE_HOUR:      # owner 14 Dec: kept for the duplicate check, so the report says 'already posted' when it was
        subs0 = [dict(s, day=d.isoformat(), hours=_hours_of(dr.get("caption"))) for d, dr in drafts for s in dr.get("_cut_subs") or []]
        it["_late_notice"] = {"id": pid(it["url"]), "url": it["url"], "title": title, "published": it.get("published") or "", "cut_day": today.isoformat(),
                              "days": [today.isoformat()], "areas": list(dict.fromkeys(a for s in subs0 for a in s["areas"]))[:60], "subs": subs0, "multi": True}
    if days[0] == today and now.hour >= LATE_HOUR:
        days = [d for d in days if d > today]      # a cut of today first seen after 10:00 is too late, the days after it are not
        drafts = [x for x in drafts if x[0] in days]
        if not days:
            return None, f"cut day is today and the notice was first seen after {LATE_HOUR}:00 - too late to post"
    subs = [dict(s, day=d.isoformat(), hours=_hours_of(dr.get("caption"))) for d, dr in drafts for s in dr.get("_cut_subs") or []]
    areas = list(dict.fromkeys(a for s in subs for a in s["areas"]))
    pub = it.get("published") or ""
    return {"id": pid(it["url"]), "url": it["url"], "title": title, "published": pub, "cut_day": days[0].isoformat(),
            "days": [d.isoformat() for d in days], "areas": areas[:60], "subs": subs, "multi": True}, ""


def _hours_of(text):
    """owner 14 Dec: the cut's time as the notice prints it ('காலை 9 மணி முதல் மாலை 4 மணி வரை') - kept with the notice, so a state-wide
    list of the same day and areas that prints no hours (Samayam) takes it (allnews._paper_hours); '' when none"""
    try:
        import cutshare
        tm = cutshare.times(str(text or ""))
        return tm[2] if tm and tm[1] else ""
    except Exception:
        return ""


def check(it, today, now):
    """-> (notice dict, '') or (None, reason)"""
    F = fr()
    title_hint = it.get("title") or ""
    if title_hint and not F.is_power_cut(title_hint):
        return None, "not a power cut"
    try:
        art = allnews.article_any(it["url"])
    except Exception as e:
        return None, f"could not open ({str(e)[:40]})"
    title = re.sub(r"\s+", " ", (art.get("title") or title_hint).replace("ுா", "ூ")).strip()
    text = art.get("text") or ""
    it["_title"] = title
    if not F.is_power_cut(title):
        return None, "not a power cut"
    part = _own_part(it, title, text, today, now)      # owner 13 Dec 22:32: our own substations / section of a multi-day or multi-district article
    if part is not None:
        return part
    filed = allnews.url_district(it["url"])
    if filed and filed not in allnews.DISTRICT_SLUGS and not allnews.has_place(title):
        return None, "other district"      # owner 13 Nov: filed under another district's page (Trichy took Coimbatore's Peelamedu cut - its text named a Trichy word)
    if not (allnews.has_place(title) or allnews.has_place(text[:800]) or any(d in it["url"] for d in DISTRICT_URL)):
        return None, "not this district"
    sys.path.insert(0, str(HERE.parent / "poster"))
    import districtguard
    if districtguard.cut_elsewhere(it["url"], title, text, allnews.DISTRICT_SLUGS, allnews):      # owner 2 Jan 2027: Tirupur's வீரபாண்டி on Salem 360 (RN-1220)
        return None, "other district"
    if allnews.other_district(title):
        return None, "other district"
    pub = art.get("published") or it.get("published") or ""
    # owner 11 Dec: the day from the TITLE (its date, நாளை / இன்று); the text only when the title names no day - and then the date in
    # brackets / the earliest coming date, never the latest date anywhere in the article (Coimbatore's 11 Dec notice was read as 24 Dec)
    day, printed = F.cut_day(title, pub)
    if not printed and not re.search(r"நாளை|இன்று|tomorrow|today", title, re.I):
        tday, _ = F.text_cut_day(text[:1500], pub, today)
        day = tday or day
    if not day:
        return None, "cut day unknown"
    if day < today:
        return None, f"cut day {day} has passed"
    over = F.power_cut_over(title, "", pub, now, extra=text[:2000])      # owner 14 Dec: the time from the notice text when the title has none
    if over:
        return None, over
    areas = sorted(allnews.places_in(title + " " + text[:3000]))[:40]      # owner 11 Dec: a duplicate is judged by day + areas
    return {"id": pid(it["url"]), "url": it["url"], "title": title, "published": pub, "cut_day": day.isoformat(), "areas": areas, "substations": sorted(_subs({"title": title, "text": text[:3000]})),
            "hours": _hours_of(f"{title}\n{text[:3000]}")}, ""


MERGE_MAX = 4      # notices in one merged story


def merge_lines(found, st=None):
    """owner 13 Dec (Salem 26 Nov: two reels of one cut day 515 + 1,204 views / 2 shares - Salem Minnal's ONE reel 109k views / 1,571
    shares): new notices of the SAME cut day (not a cancellation / change) are written as one story - 'url1||url2' (research_free/
    collect.py open_merged). The others are marked merged_into the first one, so the status / verify / report follow that story."""
    import cutshare
    groups, out = {}, []
    for n in found:
        if cutshare.CHANGE.search(n.get("title", "")) or n.get("multi"):      # a day / substation / district notice is built on its own (22:32)
            out.append([n])
            continue
        g = groups.get(n.get("cut_day"))
        if g is not None and len(g) < MERGE_MAX:
            g.append(n)
        else:
            groups[n.get("cut_day")] = [n]
            out.append(groups[n.get("cut_day")])
    lines = []
    for g in out:
        if len(g) > 1:
            log(f"MERGED {len(g)} notices of cut day {g[0].get('cut_day')} into one story: " + " + ".join(x['title'][:40] for x in g))
            for x in g[1:]:
                if st is not None and x["id"] in st.get("done", {}):
                    st["done"][x["id"]]["merged_into"] = g[0]["id"]
        lines.append("||".join(x["url"] for x in g))
    return lines


def _aliases():
    try:
        return {k: v["merged_into"] for k, v in load().get("done", {}).items() if v.get("merged_into")}
    except Exception:
        return {}


SUB_RX = re.compile(r"([\u0B80-\u0BFF][\u0B80-\u0BFF .]{2,28}?)\s*(?:துணை\s*மின்\s*நிலைய|துணைமின்\s*நிலைய|உப\s*மின்\s*நிலைய|சப்\s*-?\s*ஸ்டேஷன்|sub-?\s*station)", re.I)


def _subs(d):
    """owner 14 Dec (Coimbatore RN-1198 / RN-1205, same Kuppepalayam substation and cut day from two papers): the substations a notice names
    (first 4 letters of each name) - the same substation on the same cut day is the same cut, whatever areas / words each paper lists"""
    got = d.get("substations")
    if got is None:
        t = f"{d.get('title') or ''} {d.get('text') or ''}".replace("\u0bc1\u0bbe", "\u0bc2").replace("ப்ப", "ப")
        got = [m.group(1).strip().split()[-1] for m in SUB_RX.finditer(t)]
    return {str(x).replace("\u0bc1\u0bbe", "\u0bc2").replace("ப்ப", "ப")[:4] for x in got if len(str(x)) >= 3}


def same_cut(a, b):
    """the same cut = the same link, or the same cut day + the same place (headline) / mostly the same areas (owner 11 Dec: several
    notices of one cut day with the same areas are ONE reel; a district-wide list that also names one area is still its own news)"""
    F = fr()
    if a["url"] == b["url"] or norm(a["url"]) == norm(b["url"]):      # owner 14 Dec: '#district-section' / utm_* are the same article
        return True
    if not ({a.get("cut_day"), *(a.get("days") or [])} & {b.get("cut_day"), *(b.get("days") or [])}):      # owner 22:32: any shared cut day
        return False
    if F.same_power_cut(a["title"], a["published"], b["title"], b["published"]):
        return True
    sa, sb = _subs(a), _subs(b)
    if sa and sa <= sb:      # owner 14 Dec: the same substation(s) on the same cut day = the same cut
        return True
    pa, pb = set(a.get("areas") or []), set(b.get("areas") or [])
    return bool(pa) and pa <= pb      # owner 14 Dec (duplicates per AREA + DAY): a = the new notice - the same cut only when it adds no area


def _change_without_original(n, recent):
    """owner 11 Nov: a cancellation / postponement / day change is news for our followers ONLY when we posted that power cut.
    owner 27 Nov: every cancellation / change of an announced cut is posted (cut day ahead) - never refused here any more."""
    return False
    from freshness import cut_change, change_of_posted
    if not cut_change(n["title"]) or not recent:      # the Sheet could not be read: never block on missing data
        return False
    posted_heads = [str(r.get("headline_ta") or "") for r in recent
                    if any(str(v).startswith("http") for k, v in r.items() if k.endswith("_link"))
                    or str(r.get("post_status") or "").lower().startswith(("posted", "partly"))]
    return not any(change_of_posted(n["title"], h) for h in posted_heads)


def cmd_find():
    now = datetime.datetime.now(IST)
    today = now.date()
    st = load()
    try:
        recent = recent_rows()
    except Exception as e:
        log("Sheet rows not available - duplicate check uses this job's own list only:", str(e)[:120])
        recent = []
    posted = [{"url": norm(str(r.get("source") or "")), "title": r.get("headline_ta") or "", "published": r.get("published") or r.get("researched") or "",
               "cut_day": ""} for r in recent if fr().is_power_cut(r.get("headline_ta") or "")]
    for p in posted:
        d, _ = fr().cut_day(p["title"], p["published"])
        p["cut_day"] = d.isoformat() if d else ""
    # owner 2 Nov (review): a notice found earlier whose story never reached the Sheet (the writer failed) is tried again
    try:
        rows_all = list(recent) + list(bridge_get("queue").get("rows", []))
    except Exception:
        rows_all = list(recent)
    retry_urls = set()
    for k, v in list(st.get("done", {}).items()):
        age_min = (now - datetime.datetime.fromisoformat(v.get("at") or now.isoformat())).total_seconds() / 60
        tries = (st.setdefault("retried", {}).get(k) or {}).get("n", 0)
        why0 = (st.get("refused", {}).get(k) or {}).get("why", "")
        most = 4 if refusal_kind(why0) in ("writer", "") else 2      # owner 11 Dec: the writer's failures are tried again while the cut is ahead
        if (30 < age_min < 12 * 60 and tries < most and v.get("cut_day", "") >= today.isoformat() and rows_all
                and status([k], rows_all).get(k) == "not written"):
            st["retried"][k] = {"n": tries + 1, "at": now.isoformat()}      # owner 2 Nov (review): a notice the writer refuses is not retried for ever
            retry_urls.add(v.get("url", ""))
            log(f"not written last time - tried again ({tries + 1}/{most}): {v.get('title', '')[:70]}")
            # owner 14 Dec (Coimbatore Ce68c8bd: after 2 tries it was in neither 'done' nor verify - never posted, no alarm): the notice
            # STAYS in 'done' until it is posted or its cut is over; only its link is opened and written again (tries kept in 'retried')
    found, reasons = [], {}
    extra = []
    try:      # owner 11 Dec: MyEB is a signal only - a coming cut in our town with no paper notice yet gets extra news searches
        import myeb_watch
        known = [(p.get("title", ""), p.get("cut_day", "")) for p in posted] + \
                [(f"{v.get('title', '')} {' '.join(v.get('areas') or [])}", v.get("cut_day", "")) for v in st.get("done", {}).values()]
        pn = getattr(allnews, "_place_norm", lambda x: x)
        was = st.get("myeb_at")
        extra = myeb_watch.run(st, now, lambda ta, day: any(_town_named(pn(ta), pn(t)) and c == day for t, c in known))
        if st.get("myeb_at") != was:
            log("MyEB signal:", st.get("myeb_last", ""))
        if extra:
            log("MyEB lists a coming cut with no paper notice yet - extra searches:", ", ".join(extra))
    except Exception as e:
        log("MyEB signal skipped:", str(e)[:100])
    items = links(st, extra)
    have = {x["url"] for x in items}
    for k, v in st.get("done", {}).items():      # owner 14 Dec: a notice tried again is opened again even when no search finds it now
        if v.get("url") in retry_urls and v["url"] not in have:
            items.append({"key": v["url"], "url": v["url"], "title": v.get("title", ""), "source": "", "published": v.get("published", ""),
                          "via": "retry", "query": "", "snippet": ""})
            have.add(v["url"])
    for it in sorted(items, key=lambda x: site_rank(x["url"])):
        u = it["url"]
        old = st["seen"].get(u)
        if old and u not in retry_urls and (not old.get("power_cut") or old.get("why", "").startswith(("cut day", "already written / posted (cut day"))):
            continue      # opened before: not a power cut / its day has passed
        if old and u not in retry_urls and old.get("power_cut") and u in {v["url"] for v in st["done"].values()}:
            continue
        n, why = check(it, today, now)
        # owner 14 Dec (Tirupur / Salem / Coimbatore e-mails: 'first seen after 10:00' for cuts posted the day before): a cut of today is
        # judged 'already written / posted' first; only a cut that is NOT posted yet is 'too late'
        late = bool(n and n["cut_day"] == today.isoformat() and now.hour >= LATE_HOUR and u not in retry_urls)
        if not n and why.startswith("cut day is today") and it.get("_late_notice"):
            n, late = it["_late_notice"], True
        if why.startswith("could not open"):      # owner 2 Nov (review): a 502 is not 'not a power cut' - opened again next run
            reasons[why[:14]] = reasons.get(why[:14], 0) + 1
            continue
        prev_at = (old or {}).get("first") or (old or {}).get("at") or now.isoformat()
        st["seen"][u] = {"at": now.isoformat(), "first": prev_at, "power_cut": bool(n) or why.startswith(("cut day", "power cut ends")), "why": why,
                         "title": it.get("_title", it.get("title", ""))}      # owner 14 Dec: 'first' = when this link was first opened
        if not n:
            reasons[why] = reasons.get(why, 0) + 1
            if why in ("not this district", "other district", "cut day unknown"):
                log(f"  {why}: {st['seen'][u].get('title', '')[:70]} <{u}>")
            continue
        if _change_without_original(n, recent):
            reasons["cancellation / change of a cut we never posted"] = reasons.get("cancellation / change of a cut we never posted", 0) + 1
            continue
        others = [d for i, d in st["done"].items() if i != n["id"]] + posted + found      # owner 14 Dec: a notice tried again is no duplicate of itself
        if n.get("multi"):      # owner 13 Dec 22:32: judged per AREA + DAY - a substation that is not written / posted yet is news, whatever paper printed it
            import cutsplit
            if not cutsplit.notice_fresh(n, others):
                reasons["already written / posted"] = reasons.get("already written / posted", 0) + 1
                if late:
                    st["seen"][u]["why"] = "already written / posted (cut day is today)"
                continue
        elif any(same_cut(n, d) for d in others):
            reasons["already written / posted"] = reasons.get("already written / posted", 0) + 1
            if late:
                st["seen"][u]["why"] = "already written / posted (cut day is today)"
            continue
        if late:
            why = f"cut day is today and the notice was first seen after {LATE_HOUR}:00 - too late to post"
            if prev_at[:10] == today.isoformat() and prev_at[11:13] < f"{LATE_HOUR:02d}":
                why = f"cut day is today; found at {prev_at[11:16]} but not written before {LATE_HOUR}:00 - too late to post"
            st["seen"][u].update(why=why, power_cut=True)
            reasons[why] = reasons.get(why, 0) + 1
            continue
        found.append(n)
    log("skipped:", ", ".join(f"{k}={v}" for k, v in sorted(reasons.items(), key=lambda x: -x[1])) or "-")
    for n in found:
        log(f"POWER CUT {n['cut_day']}: {n['title'][:80]} <{n['url']}>")
        if not DRY:      # a notice tried again keeps the time it was first found (its tries are counted from then)
            st["done"][n["id"]] = dict(n, at=(st["done"].get(n["id"]) or {}).get("at") or now.isoformat())
    if not found:
        log("no new power-cut notice")
    URLS.parent.mkdir(parents=True, exist_ok=True)
    URLS.write_text("\n".join(merge_lines(found, st if not DRY else None)), encoding="utf-8")
    if not DRY:
        save(st)
    return 0


def remember_refused(st=None):
    """owner 11 Nov (பழங்கரை notice refused as a duplicate in an earlier run turned later checks red): the writer's refusals of
    this job are kept in powercut_state.json (committed), so every later check knows them. Kept 2 days."""
    own = st is None
    st = st if st is not None else load()
    now = datetime.datetime.now(IST)
    keep = st.setdefault("refused", {})
    try:
        ref = json.loads((HERE / "results" / "pick_refused.json").read_text(encoding="utf-8"))
    except Exception:
        ref = {}
    for u, why in ref.items():
        keep.setdefault(pid(u), {"why": why, "at": now.isoformat()})
    cut = (now - datetime.timedelta(days=2)).isoformat()
    st["refused"] = {k: v for k, v in keep.items() if v.get("at", "") >= cut}
    if own:
        save(st)
    return st["refused"]


def cmd_verify():
    """every power cut written in the last 12 hours must be on Instagram (or its cut already over).
    owner 11 Dec: a notice the writer could not write ('all free models failed'), one held by the fact-check, and one refused as a
    'duplicate' of a cut that is NOT on Instagram are FAILURES while the cut is still ahead - only a refusal for a real reason (another
    district, no text ...) or a duplicate of a POSTED cut (same day + same areas) is skipped."""
    st = load()
    now = datetime.datetime.now(IST)
    want = tracked(st, now)
    if not want:
        log("verify: nothing written")
        return 0
    rows = []
    for a in ("queue", "recent"):
        try:
            rows += bridge_get(a).get("rows", [])
        except Exception as e:
            log(f"verify: bridge {a} failed: {e}")
    stat = status(list(want), rows)
    refused = {k: v.get("why", "") for k, v in remember_refused(st).items()}      # this job's and earlier jobs' refusals
    by = {}
    for r in rows:
        for i in pid_forms(r.get("source")):
            by.setdefault(i, r)
    bad = {}
    for k, v in stat.items():
        if v == "posted":
            continue
        n = want[k]
        ahead = n.get("cut_day", "9") >= now.date().isoformat() and not fr().power_cut_over(n["title"], "", n["published"], now)
        if not ahead:
            log(f"   {k}: cut over before it was posted - {n['title'][:60]}")
            continue
        why = refused.get(k, "") if v == "not written" else _never_posted(by.get(k) or by.get(_aliases().get(k, ""))) if v.startswith("queued") else ""
        kind = refusal_kind(why)
        if kind == "held":
            log(f"   HELD {k}: {why[:150]} - {n['title'][:60]} (autofix.py powercut rewrites it)")      # owner 27 Nov: never silent
            bad[k] = "held by the fact-check"
            continue
        if kind == "writer":
            bad[k] = f"the writer failed ({why[:80]}) - written again while the cut is ahead"
            continue
        if kind == "dup":
            cover, missing = posted_cover(n, rows)
            if cover and not missing:
                log(f"   SKIPPED {k}: the same cut is posted ({cover}) - {n['title'][:60]}")
                continue
            if int((st.get("retried", {}).get(k) or {}).get("n", 0)) >= DUP_GIVE_UP:      # owner 21 Dec: the same refusal 3+ times (every 5 min for hours) never turns the runs red again
                log(f"   GAVE UP {k}: refused as a duplicate {DUP_GIVE_UP}+ times, an earlier cut of this day is on file - {n['title'][:60]}")
                continue
            bad[k] = (f"refused as a duplicate, but no posted cut of this day names {', '.join(missing[:6])}" if missing else
                      "refused as a duplicate, but no posted cut has this day + these areas") + f" ({why[:80]})"
            continue
        if why:
            log(f"   SKIPPED {k}: {why[:150]} - {n['title'][:60]}")      # never posted on purpose - not a failure
            continue
        bad[k] = v
    log(f"verify: {len(stat) - len(bad)} of {len(stat)} power cuts posted")
    for k, v in bad.items():
        n_ = (st.get("retried", {}).get(k) or {}).get("n", 0)
        log(f"   NOT POSTED {k}: {v}{f' - tried again {n_} time(s)' if n_ else ''} - {want[k]['title'][:60]}")
    return 3 if bad else 0


WRITER_FAIL = re.compile(r"all free models failed|no free model|bad draft|could not open|writer exit|timed? ?out", re.I)
DUP_GIVE_UP = 3
DUP_WORDS = re.compile(r"duplicate|already filed|already on Instagram|same event|same power cut", re.I)


def refusal_kind(why):
    """'held' (fact-check), 'writer' (the AI writers failed - worth writing again), 'dup' (refused as the same news) or 'other'"""
    w = str(why or "")
    if w.startswith("held: fact-check"):
        return "held"
    if WRITER_FAIL.search(w) and not re.search(r"failed: not ", w):      # 'all free models failed: not ... news' is the writer's own no
        return "writer"
    if DUP_WORDS.search(w):
        return "dup"
    return "other" if w else ""


def _row_posted(r):
    return any(str(v).startswith("http") for k, v in r.items() if k.endswith("_link")) or str(r.get("post_status") or "").lower().startswith(("posted", "partly"))


def tracked(st, now):
    """owner 14 Dec: the notices verify / rewrite follow - every one found in the last 12 hours AND every one whose cut is still ahead
    (a notice tried again stays here until it is posted or its cut is over)"""
    since, today = (now - datetime.timedelta(hours=12)).isoformat(), now.date().isoformat()
    return {k: v for k, v in st.get("done", {}).items()
            if v.get("at", "") >= since or max([str(v.get("cut_day") or "")] + [str(x) for x in v.get("days") or []]) >= today}


def _script(r):
    """owner 14 Dec (Coimbatore Ce68c8bd / RN-1198): the bridge's 'recent' rows carry no caption / script - the posted story's script is
    read from its prebuilt file, the same text the writer's duplicate check uses (collect._filed_script / post.script_of)"""
    if r.get("reel_script"):
        return str(r["reel_script"])
    try:
        sys.path.insert(0, str(HERE.parent / "poster"))
        import post
        return str(post.script_of(r) or "")
    except Exception:
        return ""


_DISTRICTS = ("கோவை", "கோயம்புத்தூர்", "ஈரோடு", "கரூர்", "சேலம்", "திருப்பூர்", "திருச்சி", "நாமக்கல்")


def posted_cut_areas(day, rows):
    """([story ids], areas) of the POSTED power cuts of cut day `day` (iso) - headline + caption + script (prebuilt file)"""
    F = fr()
    ids, areas = [], set()
    for r in rows:
        head = str(r.get("headline_ta") or "")
        if not _row_posted(r) or not F.is_power_cut(head):
            continue
        d, _ = F.cut_day(head, r.get("published") or r.get("researched"))
        if not d or d.isoformat() != day:
            continue
        ids.append(str(r.get("story_id") or "a posted story"))
        areas |= set(allnews.places_in(" ".join([head, str(r.get("caption") or ""), _script(r)])))
    return ids, areas


def posted_cover(n, rows):
    """(story ids, areas of notice `n` that NO posted cut of its day names). owner 14 Dec: duplicates per AREA + DAY - a duplicate
    refusal is right only when every area of the notice is in a posted cut of that day; a notice that names no area is covered by any"""
    if n.get("multi") and n.get("subs"):      # owner 22:32: every substation of the notice is filed (posted) for its day
        import cutsplit
        posted = [dict(r, reel_script=_script(r)) for r in rows if _row_posted(r)]
        frows = cutsplit._filed_rows(posted)
        left = [sb for sb in n["subs"] if not (frows and cutsplit.sub_covered(datetime.date.fromisoformat(sb["day"]), sb, frows))]
        return ("posted stories" if len(left) < len(n["subs"]) else ""), [a for sb in left for a in sb.get("areas") or []][:12]
    own = tuple(getattr(allnews, "SECTION_NAMES", ()) or ()) + tuple(getattr(allnews, "OWN_NAMES", ()) or ()) + _DISTRICTS
    mine = {a for a in (n.get("areas") or allnews.places_in(n.get("title") or "")) if not str(a).startswith(own)}
    ids, theirs = posted_cut_areas(n.get("cut_day"), rows)
    if not ids:
        return "", sorted(mine)
    return ", ".join(ids[:3]), sorted(mine - theirs)


def covered_by_posted(n, rows):
    """the story id(s) of the POSTED power cuts of the same cut day that name EVERY area of notice `n` ('' = none): a duplicate refusal
    is right only then"""
    cover, missing = posted_cover(n, rows)
    return cover if cover and not missing else ""


def cmd_rewrite():
    """owner 11 Dec: notices the WRITER failed on (free models busy) while their cut is still ahead are written again - at most
    REWRITE_MAX times per notice. Writes their links to powercut_urls.txt (empty = nothing to write)."""
    st = load()
    now = datetime.datetime.now(IST)
    want = tracked(st, now)
    out = []
    if want:
        rows = []
        for a in ("queue", "recent"):
            try:
                rows += bridge_get(a).get("rows", [])
            except Exception as e:
                log(f"rewrite: bridge {a} failed: {e}")
        refused = {k: v.get("why", "") for k, v in remember_refused(st).items()}
        stat = status(list(want), rows) if rows else {}
        for k, v in stat.items():
            n = want[k]
            if v != "not written" or n.get("cut_day", "") < now.date().isoformat() or fr().power_cut_over(n["title"], "", n["published"], now):
                continue
            why = refused.get(k, "")
            if why and refusal_kind(why) != "writer":
                continue
            tries = (st.setdefault("rewrite", {}).get(k) or {}).get("n", 0)
            if tries >= REWRITE_MAX:
                continue
            st["rewrite"][k] = {"n": tries + 1, "at": now.isoformat()}
            log(f"rewrite ({tries + 1}/{REWRITE_MAX}): {n['title'][:70]} - {why[:80] or 'not in the Sheet'}")
            out.append(n["url"])
    URLS.parent.mkdir(parents=True, exist_ok=True)
    URLS.write_text("\n".join(out), encoding="utf-8")
    if out and not DRY:
        save(st)
    return 0


REWRITE_MAX = 3
REPORT_AFTER = (20, 30)      # the daily report goes with the first run after 8:30 PM IST


def report_text(st, rows, now):
    """(subject, text, html) of the day's power-cut report: every notice found today, posted or not, and why not"""
    import html as _h
    today = now.date().isoformat()
    refused = {k: v.get("why", "") for k, v in st.get("refused", {}).items()}
    by = {}
    for r in rows:
        for i in pid_forms(r.get("source")):
            by.setdefault(i, r)
    lines, posted, found = [], 0, 0
    for k, n in sorted(st.get("done", {}).items(), key=lambda x: x[1].get("at", "")):
        if not str(n.get("at", "")).startswith(today):
            continue
        found += 1
        r = by.get(k) or by.get(_aliases().get(k, ""))
        if r and _row_posted(r):
            posted += 1
            lines.append(("POSTED", n, f"{r.get('story_id', '')}"))
            continue
        why = refused.get(k) or (_hold(r) if r else "") or (f"queued {r.get('story_id')} ({r.get('post_status') or 'no status'})" if r else "not written")
        if n.get("cut_day", "") < today:
            why = "cut over before it was posted - " + why
        lines.append(("NOT POSTED", n, why))
    skipped = [(v.get("title", ""), v.get("why", ""), u) for u, v in st.get("seen", {}).items()
               if str(v.get("at", "")).startswith(today) and v.get("power_cut") and v.get("why")]
    signals = list(st.get("signals_today") or []) if st.get("signals_day") == today else []
    label = (__doc__ or "Power cut").split(" - ")[0].strip()
    subject = f"[{label}] Power-cut report {now:%d %b}: {posted} of {found} posted" + (f", {len(skipped)} skipped" if skipped else "")
    text = [subject, ""]
    for tag, n, why in lines:
        text.append(f"{tag}  cut {n.get('cut_day', '?')}  {n.get('title', '')[:90]}")
        text.append(f"    {why[:200]}  <{n.get('url', '')}>")
    if skipped:
        text += ["", "Power-cut notices found but not written:"]
        text += [f"  {t[:90]} - {w[:120]} <{u}>" for t, w, u in skipped]
    if signals:
        text += ["", "MyEB early warnings (signal only, not a source):"] + [f"  {s}" for s in signals]
    body = "".join(f"<tr><td><b>{_h.escape(tag)}</b></td><td>{_h.escape(n.get('cut_day', ''))}</td><td><a href='{_h.escape(n.get('url', ''))}'>"
                   f"{_h.escape(n.get('title', '')[:90])}</a></td><td>{_h.escape(why[:200])}</td></tr>" for tag, n, why in lines)
    extra = "".join(f"<li>{_h.escape(t[:90])} - {_h.escape(w[:120])}</li>" for t, w, _ in skipped)
    sig = "".join(f"<li>{_h.escape(s)}</li>" for s in signals)
    html = (f"<div style='font-family:Arial,sans-serif'><h3>{_h.escape(subject)}</h3><table border='1' cellpadding='4' style='border-collapse:collapse'>"
            f"<tr><th>result</th><th>cut day</th><th>notice</th><th>reason</th></tr>{body}</table>"
            + (f"<p>Found but not written:</p><ul>{extra}</ul>" if extra else "")
            + (f"<p>MyEB early warnings (signal only):</p><ul>{sig}</ul>" if sig else "") + "</div>")
    return subject, "\n".join(text), html, found + len(skipped) + len(signals)


def cmd_report(force=False):
    """owner 11 Dec: ONE e-mail a day (the first run after 8:30 PM IST) - found vs posted, with the reason for each not posted.
    Exit 0 = sent (the state is then committed), 1 = not now / nothing to tell."""
    st = load()
    now = datetime.datetime.now(IST)
    if not force and ((now.hour, now.minute) < REPORT_AFTER or st.get("reported") == now.date().isoformat()):
        return 1
    rows = []
    for a in ("queue", "recent"):
        try:
            rows += bridge_get(a).get("rows", [])
        except Exception as e:
            log(f"report: bridge {a} failed: {e}")
    subject, text, html, n = report_text(st, rows, now)
    st["reported"] = now.date().isoformat()
    if not n:
        log("report: no power-cut notice today - no e-mail")
        if not DRY:
            save(st)
        return 0
    log(text)
    if DRY:
        return 1
    try:
        sys.path.insert(0, str(HERE.parent / "poster"))
        import promo
        if not promo.enabled():
            log("report: the mail hub is not set up (PROMO_URL / PROMO_KEY) - not sent")
            return 1
        promo.hub_post("digest", {"subject": subject, "text": text, "html": html})
    except Exception as e:
        log("report: not sent:", str(e)[:200])
        return 1
    save(st)
    log("report: sent")
    return 0


def _hold(row):
    """the posting hold of a written notice (fact-check / location) - no Instagram call"""
    try:
        sys.path.insert(0, str(HERE.parent / "poster"))
        import post
        return post.news_hold(row) or ""
    except Exception:
        return ""


def _never_posted(row):
    """the posting rule of poster/post.py: held / stale, or the same power cut already on Instagram -> never posted"""
    if not row:
        return ""
    try:
        sys.path.insert(0, str(HERE.parent / "poster"))
        import post
        why = post.skip_reason(row) or ""
        if not why:
            for page in PAGES_OF(post, row):
                d = post._ig_dup_for_check(row, page)
                if d:
                    return f"already on Instagram ({d})"
        return why
    except Exception as e:
        log("verify: posting rule not checked:", str(e)[:120])
        return ""


PAGES_OF = lambda post, row: ["trichy"]      # the page(s) a story is posted on


def ids():
    """ids of the power cuts this job wrote (poster/post.py posts them with no other check)"""
    return set(load().get("done", {}))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    import collect
    if cmd in ("find", "rewrite") and collect.posting_stopped():      # owner 31 Dec
        sys.exit(0)
    if cmd == "find":
        sys.exit(cmd_find())
    if cmd == "remember":
        remember_refused()
        sys.exit(0)
    if cmd == "verify":
        sys.exit(cmd_verify())
    if cmd == "rewrite":
        sys.exit(cmd_rewrite())
    if cmd == "report":
        sys.exit(cmd_report(force="--now" in sys.argv))
    sys.exit(__doc__)
