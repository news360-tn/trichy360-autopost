"""owner 22 Dec: the power-cut pages (Madurai, Ranipet, Kallakurichi) also post IMPORTANT district news - at most "news_daily_max" (5) a day
per page, spread over the day (06:00-22:00 IST, at least "news_gap_min" apart), the power cuts of poster/pcpages.py go on as before and are
NOT counted. owner: "start small, raise slowly - a lot of posts at once on a new page looks like a bot and gets restricted": raise
news_daily_max in poster/pcpages.json step by step.

It reuses the Trichy pipeline, nothing parallel:
  sources    research_free/allnews.py (Google / Bing news searches, the papers' listing pages, Dinamalar's district page) - the district's own
             pages are listed per page in pcpages.json ("news_listings", "news_queries")
  choosing   research_free/collect.py top_kind / low_interest / score (+ the learned topic weights of research_free/learned.py), then the
             "important topic" rule here and the district-relevance rule (the story is really about THIS district)
  writing    research_free/run.py write + collect.file_story (validator, fact-check, freshness, duplicate check) with the Trichy rules text
             re-labelled for the page
  picture    research_free/imagegen.py (free sources only), else the designed plain background
  reel       poster/pcpages.make_reel -> poster/post.py render_reel -> reel/reel4.py (whatever design reel4 has is used automatically)
  posting    poster/pcpages.post_instagram (+ Facebook inside the 10-a-day hard maximum, never YouTube)
The posted news is kept in poster/pcpages_state/<page>.json under "news" (a list apart from the power cuts, so the cuts' own counts and
gaps are untouched). Instagram insights of these reels are read nightly by poster/insights.py collect_pcpages (page = the page key).

  python poster/pcnews.py find [page]     # what it would pick now (nothing written, nothing posted)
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

import pcpages  # noqa: E402

IST = pcpages.IST
POSTED_DIR = HERE / "posted"
log = pcpages.log

DEFAULTS = {"news_on": True, "news_daily_max": 5, "news_gap_min": 120, "news_from_hour": 6, "news_to_hour": 22, "news_min_score": 6,
            "news_open_max": 30, "news_write_tries": 3, "news_max_hours": 20, "fb_daily_max": 10}


def conf(c=None):
    c = c or pcpages.cfg()
    return {k: c.get(k, v) for k, v in DEFAULTS.items()}


# ---------------------------------------------------------------- the cap and the spacing
def news_rows(st):
    return [r for r in st.get("news") or [] if r.get("ig") or r.get("fb")]


def _at(r):
    try:
        t = datetime.datetime.fromisoformat(str(r.get("at")))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=IST)


def news_today(st, today=None):
    today = (today or pcpages.now_ist().date()).isoformat()
    return sum(1 for r in news_rows(st) if str(r.get("at") or "")[:10] == today)


def allowed_by(now, c):
    """how many news may be out by this hour: the day from news_from_hour to news_to_hour is cut in news_daily_max equal slots, one
    news per slot (5 a day: 06:00, 09:12, 12:24, 15:36, 18:48) - a story is never held for a later slot, but two never go out together"""
    cf = conf(c)
    span = float(cf["news_to_hour"]) - float(cf["news_from_hour"])
    h = now.hour + now.minute / 60
    if span <= 0 or h < cf["news_from_hour"] or h >= cf["news_to_hour"]:
        return 0
    n = max(0, int(cf["news_daily_max"]))
    return min(n, int((h - cf["news_from_hour"]) / (span / n) + 1e-6) + 1) if n else 0


def gap_left(st, now, c):
    """minutes still to wait before another news of this page (news_gap_min after its last posted news); 0 = free"""
    gap = float(conf(c)["news_gap_min"])
    last = max((t for t in map(_at, news_rows(st)) if t), default=None)
    if last is None or gap <= 0:
        return 0.0
    return max(0.0, gap - (now - last).total_seconds() / 60)


def room(st, now=None, c=None):
    """(True, '') when this page may post a news now, else (False, why)"""
    c = c or pcpages.cfg()
    cf = conf(c)
    now = now or pcpages.now_ist()
    if not cf["news_on"]:
        return False, "news switched off (news_on)"
    done = news_today(st, now.date())
    if done >= int(cf["news_daily_max"]):
        return False, f"{done} news posted today (news_daily_max {cf['news_daily_max']})"
    if not (cf["news_from_hour"] <= now.hour < cf["news_to_hour"]):
        return False, f"outside {cf['news_from_hour']:02d}:00-{cf['news_to_hour']:02d}:00 IST"
    if done >= allowed_by(now, c):
        return False, f"{done} posted - the next slot of the day is not open yet"
    w = gap_left(st, now, c)
    if w > 0:
        return False, f"the last news was posted less than {cf['news_gap_min']} minutes ago ({w:.0f} min left)"
    return True, ""


# ---------------------------------------------------------------- which news is important, and really this district's
EXTRA_IMPORTANT = re.compile(
    r"நீதிமன்ற|உயர் நீதிமன்ற|தீர்ப்பு|ஜாமீன்|ஆட்சியர்|கலெக்டர்|பள்ளி(?:கள்)?[^.]{0,12}விடுமுறை|கல்லூரி(?:கள்)?[^.]{0,12}விடுமுறை|குடிநீர்|குடிநீர் விநியோக|சாலை மூடல்|"
    r"போக்குவரத்து மாற்றம்|போக்குவரத்து தடை|பேருந்து சேவை|ரேஷன்|மகளிர் உரிமை|உதவித்தொகை|வேலைவாய்ப்பு|வேலை வாய்ப்பு|ஆட்சேர்ப்பு|பணியிட|"
    r"காலிப்பணி|சிறப்பு முகாம்|அரசு திட்ட|காலமானார்|மறைவு|காலரா|டெங்கு|காய்ச்சல்|நோய்த்தொற்று|சாலை சீரமைப்பு|பாலம்|கண்மாய்|அணை|"
    r"தண்ணீர் திறப்பு|எச்சரிக்கை")
TEMPLE_ROUTINE = re.compile(r"கோயில்|கோவில்|திருவிழா|கும்பாபிஷேகம்|பூஜை|வழிபாடு|தீபம்|சிறப்பு அபிஷேகம்|கிருத்திகை|தேரோட்டம்|சுவாமி")
STATEMENT = re.compile(r"கண்டனம்|குற்றச்சாட்டு|விமர்சித்|பேட்டி|வலியுறுத்தல்|வலியுறுத்தி|தவெக|திமுக|அதிமுக|பாஜக|காங்கிரஸ்|நாம் தமிழர்|பாமக|அரசியல்|தேர்தல்")
EVENT = re.compile(r"விழா|கருத்தரங்கு|பேரணி|போட்டி|பட்டிமன்றம்|கலை நிகழ்ச்சி|கூட்டம்|பாராட்டு|விருது|திறப்பு விழா|அடிக்கல்")


def important(title, url=""):
    """(kind, why): kind '' = not important. Important = accident, crime / police, court, rain / weather alert (collect.top_kind) or an
    announcement that touches people (collector's order, school holiday, water / road / bus changes, jobs, schemes, camps, public health,
    a notable death). Never: temple routine, politics statements, events / ceremonies, low-interest items (collect.low_interest), power cuts
    (those go the cut way)."""
    t = title or ""
    try:
        import freshness
        if freshness.is_power_cut(t):
            return "", "power cut (the cut reels cover it)"
    except Exception:
        pass
    import collect
    kind = collect.top_kind(t)
    low = collect.low_interest(t, url)
    if low:
        return "", low
    hard = kind in ("crime", "accident")      # a real crime / accident is news even at a temple, in a party or at an event
    if not hard:
        if TEMPLE_ROUTINE.search(t):
            return "", "temple routine"
        if STATEMENT.search(t):
            return "", "politics statement"
        if EVENT.search(t):
            return "", "event / ceremony"
    if kind:
        return kind, ""
    if EXTRA_IMPORTANT.search(t):
        return "civic", ""
    return "", "not an important topic"


def relevant(dist, art):
    """the story is really about this district: its title names a town / the district, or the paper's page of this district carries it and
    neither the title nor the opening lines put it in another district"""
    title, lead, url = str(art.get("title") or ""), str(art.get("text") or "")[:400], str(art.get("url") or "")
    if dist.has_place(title):
        return True
    if dist.names_other(title):
        return False
    if dist.url_ours(url.lower()) and not dist.names_other(lead[:250]) and dist.has_place(str(art.get("text") or "")[:1500]):
        return True      # the paper's page of this district, and the text itself names a place of it (a Kerala story on the page is not ours)
    return dist.has_place(lead[:250]) and not dist.names_other(lead[:250])


def fresh_enough(art, now, hours):
    try:
        t = datetime.datetime.fromisoformat(str(art.get("published")))
    except ValueError:
        return False
    if t.tzinfo is None:
        t = t.replace(tzinfo=IST)
    return datetime.timedelta(0) <= now - t <= datetime.timedelta(hours=hours)


def score_of(art, kind, now):
    """collect.score (topic interest + the learned topic weights + outlets + freshness); an accident / crime / weather story gets +1"""
    import collect
    n = {"title": art.get("title", ""), "snippet": str(art.get("text") or "")[:300], "mentions": art.get("mentions", 1),
         "published": str(art.get("published") or "")}
    s = collect.score(n)
    return s + (1 if kind in ("accident", "crime", "rain") else 0)


# ---------------------------------------------------------------- what was posted anywhere (the duplicate check)
def recent_rows(skip_page=None):
    """rows in the shape collect.is_dup reads (source, headline_ta, researched, story_id, reel_script): the Trichy posts of the last 3 days
    (poster/posted) and the news (and power cuts) of every power-cut page"""
    rows = []
    try:
        for f in sorted(POSTED_DIR.glob("*.json")):
            r = json.loads(f.read_text(encoding="utf-8"))
            m = re.search(r"https?://\S+", str(r.get("source_comment") or ""))
            rows.append({"story_id": r.get("story"), "headline_ta": r.get("headline"), "source": m.group(0) if m else "", "researched": r.get("at"),
                         "reel_script": ""})
    except Exception as e:
        log("posted records not read:", str(e)[:100])
    for key in (pcpages.cfg().get("pages") or {}):
        st = pcpages.load_state(key)
        for r in st.get("news") or []:
            rows.append({"story_id": r.get("story"), "headline_ta": r.get("headline"), "source": r.get("source"), "researched": r.get("at"),
                         "reel_script": r.get("reel_script") or ""})
    return rows


def is_posted(url, title, rows):
    import collect
    for r in rows:
        if r.get("source") and collect._same_src(r["source"], url):
            return True
        if title and r.get("headline_ta") and collect.same_news(title, r["headline_ta"], r.get("researched")):
            return True
    return False


# ---------------------------------------------------------------- the candidates
def dinamalar_links(p):
    import allnews
    out = []
    for page in [x for x in [p.get("dinamalar")] + list(p.get("dinamalar_more") or []) if x]:
        try:
            h = allnews._get(f"https://www.dinamalar.com/news/{page}").text
            for m in re.finditer(r"/news/([a-z0-9-]+)/(?:(\d{6,})/([a-z0-9-]+)|([a-z0-9-]+)/(\d{6,}))", h):
                if m.group(1) != page:      # only this district's own section (the page also carries trending links of other sections)
                    continue
                slug, nid = (m.group(3), m.group(2)) if m.group(2) else (m.group(4), m.group(5))      # the page lists both '<id>/<slug>' and '<slug>/<id>'
                out.append({"url": f"https://www.dinamalar.com/news/{m.group(1)}/{slug}/{nid}", "title": "", "source": "தினமலர்", "published": "", "via": "dinamalar-list"})
        except Exception as e:
            log(f"news: Dinamalar page {page} not read: {str(e)[:100]}")
    return out


def listing_links(p):
    import allnews
    out = []
    for cfg in p.get("news_listings") or []:
        try:
            got = allnews.from_listing(dict(cfg))
            out += got
            if not got:
                log(f"news: {cfg.get('name')}: 0 links (link pattern changed?)")
        except Exception as e:
            log(f"news: {cfg.get('name')} not read: {str(e)[:100]}")
    return out


def search_links(p, dist, now):
    """Google News (Bing when Google is busy) searches by the district's Tamil name; only items whose headline already passes the topic rule
    are decoded / opened (each Google link costs a decode)"""
    import allnews
    out = []
    for q in p.get("news_queries") or [p["district_ta"]]:
        for fn in (allnews.from_bing, allnews.from_google):      # Bing gives the paper's own link; a Google link costs a decode
            try:
                got = [x for x in fn(q) if allnews.tamil_outlet(x)]
                if not got and fn is allnews.from_bing:
                    continue
                out += got
                break
            except Exception as e:
                log(f"news: {fn.__name__} '{q}' failed: {str(e)[:80]}")
    keep = []
    for it in out:
        title = it.get("title") or ""
        if title and (not important(title, "")[0] or (dist.names_other(title) and not dist.has_place(title))):
            continue
        keep.append(it)
    return keep


def candidates(key, p, dist, st, now, cf):
    """[item] not seen before, listing links first (the district's own pages), then the searches"""
    import allnews
    seen = st.get("news_seen") or {}
    items = dinamalar_links(p) + listing_links(p) + search_links(p, dist, now)
    out, got, decoded = [], set(), 0
    for it in items:
        u = str(it.get("url") or "")
        if "news.google.com" in u:
            decoded += 1
            if decoded > int(cf.get("news_decode_max", 6)):      # each Google link costs a decode (up to 40 s when Google refuses)
                continue
            try:
                u = allnews.resolve(u)
            except Exception:
                continue
        u = u.split("#")[0].split("?")[0].rstrip("/")
        if not u or u in got or u in seen or not any(d in u for d in pcpages.PAPERS + ("oneindia.com", "dinakaran.com")):
            continue
        if int((st.get("news_tries") or {}).get(u) or 0) >= int(cf["news_write_tries"]):
            continue
        got.add(u)
        out.append(dict(it, url=u))
    return out


def choose(key, p, st, now=None, c=None, items=None, read=None):
    """[(score, kind, art)] of this page's important, fresh, district-relevant, not yet posted news, best first. Every opened link is
    remembered in st['news_seen'] with the verdict, so a link is opened once"""
    import allnews
    c = c or pcpages.cfg()
    cf = conf(c)
    now = now or pcpages.now_ist()
    dist = pcpages.District(key, p)
    items = items if items is not None else candidates(key, p, dist, st, now, cf)
    read = read or allnews.article_any
    rows = recent_rows()
    seen = st.setdefault("news_seen", {})
    today = now.date().isoformat()
    good, opened = [], 0
    for it in items:
        if opened >= int(cf["news_open_max"]):
            break
        u = it["url"]
        if it.get("title"):      # a search result: judged by its headline before it is opened
            if not important(it["title"], u)[0]:
                seen[u] = today
                continue
        try:
            art = read(u) or {}
        except Exception as e:
            log(f"{key}: news not opened {u[:90]}: {str(e)[:80]}")
            continue
        opened += 1
        art = dict(art, url=u, title=re.sub(r"\s+", " ", str(art.get("title") or it.get("title") or "")).strip(), source=it.get("source") or art.get("source") or "")
        why = ""
        kind = ""
        if len(str(art.get("text") or "")) < 200:
            why = "article text too short"
        elif not fresh_enough(art, now, float(cf["news_max_hours"])):
            why = "not published in the last %sh" % cf["news_max_hours"]
        else:
            kind, why = important(art["title"], u)
            if kind and not relevant(dist, art):
                kind, why = "", "not this district's news"
            if kind and is_posted(u, art["title"], rows):
                kind, why = "", "already posted (a page of ours)"
        seen[u] = today
        if not kind:
            log(f"{key}: news skipped - {why}: {art['title'][:60]}")
            continue
        s = score_of(art, kind, now)
        if s < float(cf["news_min_score"]):
            log(f"{key}: news skipped - score {s:g} under {cf['news_min_score']}: {art['title'][:60]}")
            continue
        good.append((s, kind, art))
    good.sort(key=lambda x: (-x[0], str(x[2].get("published") or "")), reverse=False)
    return good


# ---------------------------------------------------------------- the story, the picture, the reel, the caption
def adapt(text, p):
    """the Trichy writer rules / examples re-labelled for this page (district name, page name, closing follow sentence)"""
    en, ta, label = p["district_en"], p["district_ta"], p["label"]
    text = text.replace("திருச்சி த்ரீ சிக்ஸ்டி", f"{ta} த்ரீ சிக்ஸ்டி").replace("திருச்சி 360", label)
    text = text.replace("Trichy 360", f"{en} 360").replace("#Trichy360", f"#{en}360")
    return re.sub(r"Trichy", en, text)


def last_sentence(p):
    return f"மேலும் செய்திகளுக்கு {p['district_ta']} த்ரீ சிக்ஸ்டி பக்கத்தை பின்தொடருங்கள்."


class page_rules:
    """for the time of one write(): research_free/run.py + validate.py + poster/tamilcheck.py speak of this page, not of Trichy 360"""

    def __init__(self, p):
        self.p = p

    def __enter__(self):
        import run
        import validate
        self.run, self.val = run, validate
        self.saved = {n: getattr(run, n) for n in ("SYSTEM", "PROOF", "CHECK", "EX")}
        self.saved_val = (validate.LAST, validate.PAGE)
        for n in ("SYSTEM", "PROOF", "CHECK"):
            setattr(run, n, adapt(getattr(run, n), self.p))
        run.EX = json.loads(adapt(json.dumps(run.EX, ensure_ascii=False), self.p))
        validate.LAST, validate.PAGE = last_sentence(self.p), f"{self.p['district_en']} 360"
        return self

    def __exit__(self, *a):
        for n, v in self.saved.items():
            setattr(self.run, n, v)
        self.val.LAST, self.val.PAGE = self.saved_val


def write_story(key, p, art, rows):
    """(story dict, '') or (None, why): research_free run.write (free models, Claude only when they fail) + collect.file_story; a draft with
    problems left is NOT posted (the Trichy 'held' rule)"""
    import collect
    import run
    today = pcpages.now_ist().strftime("%A %d %B %Y")
    art = dict(art, instruction=f"This story is for the page {p['label']} ({p['district_en']} district, {p['district_ta']}). Wherever the rules say Trichy, "
                                f"write {p['district_en']} / {p['district_ta']}. The closing sentence is exactly: {last_sentence(p)}")
    with page_rules(p):
        try:
            res = run.write(art, today)
        except Exception as e:
            return None, f"not written: {str(e)[:120]}"
        story, why = collect.file_story(art, res, [], rows)
    if not story:
        return None, why or "not filed"
    if "NOT CLEAN" in str(story.get("verification") or ""):
        return None, "held: " + str(story["verification"])[:200]
    return story, ""


def pictures(row, story, work):
    """[jpg] - the AI picture of the story (research_free/imagegen, FREE sources only), else the designed plain background"""
    import post
    scenes = [s.strip() for s in str(story.get("prompts") or "").split("\n---\n") if s.strip()][:1]
    if scenes:
        try:
            import collect
            import imagegen
            from PIL import Image
            data = imagegen.generate((collect.STYLE + scenes[0])[:1800], seed=int(time.time()) % 10 ** 6, free_only=True)
            work.mkdir(parents=True, exist_ok=True)
            raw = work / "ai1.png"
            raw.write_bytes(data)
            im = Image.open(raw).convert("RGB")
            if im.width < 2160:
                f = 2160 / im.width
                im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)
            dst = work / "img1.jpg"
            im.save(dst, "JPEG", quality=95)
            row["images"] = json.dumps(["ai-picture#ai"])      # post.ai_pictures: the 'AI Illustration' label
            return [dst]
        except Exception as e:
            log("news: picture not made, the designed background is used:", str(e)[:150])
    row["images"] = json.dumps(["NOIMAGE"])
    return post.plain_background(work, 1, row)


def news_row(key, p, story, art, kind, score):
    sid = f"{key.upper()}-NW-{pcpages.now_ist():%Y%m%d%H%M}-{int(hashlib.sha1(art['url'].encode()).hexdigest()[:6], 16) % 10 ** 4:04d}"
    return {"story_id": sid, "headline_ta": story["tamil_headline"], "headline_en": story.get("english_headline") or "",
            "category": story.get("category") or "", "location": story.get("location") or "", "reel_script": story["reel_script"],
            "caption": story["caption"], "slides_spec": story["slides_spec"], "source": art["url"], "source_name": art.get("source") or "",
            "published": art.get("published") or "", "researched": pcpages.now_ist().isoformat(timespec="seconds"), "_kind": kind, "_score": score}


def news_caption(p, row):
    """the writer's caption with the Trichy follow line / hashtags swapped for this page's (share call, follow line, 5 hashtags)"""
    lines = []
    for ln in str(row["caption"]).split("\n"):
        s = ln.strip()
        if s.startswith("#") or "Follow செய்யுங்கள்" in s or "Follow" in s and "🙏" in s:
            continue
        lines.append(ln)
    body = "\n".join(lines).rstrip()
    src = row.get("source_name") or ""
    tags = list((p.get("hashtags") or [])[:3]) + [f"#{p['district_en']}News", "#செய்திகள்"]
    out = [body, "", pcpages.SHARE_CALL, f"{p['label']} - முக்கிய செய்திகளுக்கு Follow செய்யுங்கள் 🙏"]
    if src:
        out += ["", f"📰 ஆதாரம்: {src}"]
    out += ["", " ".join(dict.fromkeys(tags))]
    return "\n".join(out)[:2200]


# ---------------------------------------------------------------- the run
def run_news(key, p, c=None, dry=None, now=None, st=None):
    """0 or 1: one important news of this page made and posted when the cap / hours / gap allow it"""
    c = c or pcpages.cfg()
    dry = pcpages.DRY if dry is None else dry
    now = now or pcpages.now_ist()
    st = st if st is not None else pcpages.load_state(key)
    ok, why = room(st, now, c)
    if not ok:
        log(f"{key}: no news now - {why}")
        return 0
    cf = conf(c)
    got = choose(key, p, st, now, c)
    pcpages.save_state(key, st)      # the links opened are remembered even when nothing is posted
    rows = recent_rows()
    tries = 0
    for s, kind, art in got:
        if tries >= int(cf["news_write_tries"]):
            break
        tries += 1
        u = art["url"]
        log(f"{key}: news candidate ({kind}, score {s:g}): {art['title'][:70]}")
        story, why = write_story(key, p, art, rows)
        if not story:
            log(f"{key}: news not filed - {why[:160]}")
            st.setdefault("news_tries", {})[u] = int((st.get("news_tries") or {}).get(u) or 0) + 1
            pcpages.save_state(key, st)
            continue
        row = news_row(key, p, story, art, kind, s)
        try:
            import post
            work = pcpages.OUT / row["story_id"]
            images = pictures(row, story, work)
            mp4 = pcpages.make_reel(key, p, row, images=images)
        except Exception as e:
            log(f"{key}: news reel not made: {str(e)[:200]}")
            st.setdefault("news_tries", {})[u] = int((st.get("news_tries") or {}).get(u) or 0) + 1
            pcpages.save_state(key, st)
            continue
        if dry:
            log(f"{key}: DRY - news reel made, nothing posted: {mp4}")
            return 1
        cap = news_caption(p, row)
        rec = {"story": row["story_id"], "kind": kind, "score": s, "headline": row["headline_ta"], "source": u, "reel_script": row["reel_script"],
               "at": now.isoformat(timespec="seconds"),
               "ig": "", "fb": "", "errors": []}
        try:
            mid, link = pcpages.post_instagram(key, mp4, cap)
            rec["ig"] = link or mid
            log(f"{key}: news posted to Instagram {rec['ig']}")
        except Exception as e:
            rec["errors"].append("instagram: " + str(e)[:200])
            log(f"{key}: news not posted to Instagram: {str(e)[:200]}")
        try:
            if pcpages.creds(key) and pcpages.fb_room(st, c, now.date()) > 0:      # Facebook only inside the 10-a-day hard maximum (cuts + news)
                vid, link = pcpages.post_facebook(key, mp4, cap)
                rec["fb"] = link or vid
        except Exception as e:
            rec["errors"].append("facebook: " + str(e)[:200])
        if rec["ig"] or rec["fb"]:
            st.setdefault("news", []).append(rec)
            pcpages.save_state(key, st)
            return 1
        if any(pcpages.token_problem(e) for e in rec["errors"]):
            log(f"{key}: TOKEN PROBLEM - renew IG_TOKEN_{key.upper()}; the news stays for the next run")
            return 0
        st.setdefault("news_tries", {})[u] = int((st.get("news_tries") or {}).get(u) or 0) + 1
        pcpages.save_state(key, st)
    return 0


def main(argv):
    if len(argv) > 1 and argv[1] == "find":
        c = pcpages.cfg()
        for key in ([argv[2]] if len(argv) > 2 else list(c["pages"])):
            st = pcpages.load_state(key)
            for s, kind, art in choose(key, c["pages"][key], st, c=c):
                print(key, f"{s:g}", kind, art["title"][:90], art["url"])
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
