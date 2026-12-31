"""owner 22 Dec: the power-cut pages (Madurai, Ranipet, Kallakurichi) also post IMPORTANT district news - at most "news_daily_max" (5) a day
per page (15 from owner 28 Dec), spread over the day (06:00-22:00 IST, at least "news_gap_min" apart), the power cuts of poster/pcpages.py go on as before and are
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
  poster     owner 30 Dec: a part of the news is a poster of 1-3 pages, not a reel - the same rule (newsposter.decide) and look (posterdesign.py) as on the other pages; switch
             and limits: "news_poster" in pcpages.json. A poster that cannot be made well becomes the usual reel
  posting    poster/pcpages.post_instagram (+ Facebook inside the 10-a-day hard maximum, never YouTube)
The posted news is kept in poster/pcpages_state/<page>.json under "news" (a list apart from the power cuts, so the cuts' own counts and
gaps are untouched). Instagram insights of these reels are read nightly by poster/insights.py collect_pcpages (page = the page key).

  python poster/pcnews.py find [page]     # what it would pick now (nothing written, nothing posted)
"""
import datetime
import hashlib
import itertools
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
            "news_open_max": 30, "news_write_tries": 3, "news_max_hours": 20, "fb_daily_max": 10, "news_local": False}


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
    rows = news_rows(st) + ([r for r in st.get("posted") or [] if r.get("ig") or r.get("fb")] if gap >= 60 or c.get("gap_for_all") else [])      # owner 31 Dec: the gap counts from every post
    last = max((t for t in map(_at, rows) if t), default=None)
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
    total, most = pcpages.total_today(st, now.date()), int(c.get("daily_max") or 10)
    if total >= most and not c.get("cuts_extra"):      # owner 24 Dec: 10 posts a day in all, power cuts and news together; owner 31 Dec (cuts_extra): 15 news, the power cuts on top
        return False, f"{total} posts today with the power cuts (daily_max {most})"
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
# owner 23 Dec (the three new pages posted nothing): plain local district news is important too - deaths, thefts, protests, roads, buses,
# schools, hospitals, the district's works
LOCAL_IMPORTANT = re.compile(
    r"சாவு|இறப்பு|உயிரிழ|மரணம்|சடலம்|திருட்டு|திருடி|கொள்ளை|பறிப்பு|பறிமுதல்|மோசடி|கடத்த|தாக்கிய|மறியல்|போராட்டம்|ஆர்ப்பாட்டம்|தடுத்து நிறுத்த|"
    r"ஆக்கிரமிப்பு|சாலைப் பணி|மேம்பால|பேருந்து|அரசு மருத்துவமனை|அரசுப் பள்ளி|அரசு பள்ளி|வளர்ச்சி(?:த் திட்ட)?ப் பணி|விவசாயிகள்|பயிர்|ஆலை")
TEMPLE_ROUTINE = re.compile(r"கோயில்|கோவில்|திருவிழா|கும்பாபிஷேகம்|பூஜை|வழிபாடு|தீபம்|சிறப்பு அபிஷேகம்|கிருத்திகை|தேரோட்டம்|சுவாமி")
STATEMENT = re.compile(r"கண்டனம்|குற்றச்சாட்டு|விமர்சித்|பேட்டி|வலியுறுத்தல்|வலியுறுத்தி|தவெக|திமுக|அதிமுக|பாஜக|காங்கிரஸ்|நாம் தமிழர்|பாமக|அரசியல்|தேர்தல்")
EVENT = re.compile(r"விழா|கருத்தரங்கு|பேரணி|போட்டி|பட்டிமன்றம்|கலை நிகழ்ச்சி|கூட்டம்|பாராட்டு|விருது|திறப்பு விழா|அடிக்கல்")


def _no_politics():
    """True while political news is dropped (config.json topic_mix.drop); owner 29 Dec: it is posted again"""
    try:
        import topicmix
        return "politics" in (topicmix.cfg().get("drop") or [])
    except Exception:
        return True


def _is_politics(title):
    try:
        import topicmix
        return topicmix.is_politics(title) and not topicmix.GOSSIP.search(title)
    except Exception:
        return False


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
        if STATEMENT.search(t) and _no_politics():
            return "", "politics statement"
        if EVENT.search(t):
            return "", "event / ceremony"
    if kind:
        return kind, ""
    if EXTRA_IMPORTANT.search(t) or LOCAL_IMPORTANT.search(t):
        return "civic", ""
    if not _no_politics() and _is_politics(t):      # owner 29 Dec: political news of the district is posted too
        return "politics", ""
    return "", "not an important topic"


# owner 28 Dec (15 news a day): the district's plain local news too (drains, buses, water, farmers, a school's result ...) - only after every important
# one, and never a talk, a book release, an old students' meeting or a bare two-word heading
NOT_LOCAL = re.compile(r"சொற்பொழிவு|நூல் வெளியீ|பயிலரங்|மாணவர்(?:கள்)? சந்திப்பு|சதுர்த்தி|அஞ்சலி|நினைவு தினம்|அமைப்பு தினம்|உழவாரப்|குரல்|கருத்தரங்|எம்\.?எல்\.?ஏ|எம்\.?பி\.?,|பா\.ஜ|கம்யூ|உதயநிதி|வாக்காளர்")


def plain_local(title, why):
    """True for a local news that important() refused only because its topic is not on the list"""
    t = str(title or "")
    return why == "not an important topic" and len(re.findall(r"[\u0b80-\u0bff]+", t)) >= 3 and not NOT_LOCAL.search(t)


def _review(art):
    """a review of a book, a film or a story (research_free/reviews.py)"""
    try:
        import reviews
        return bool(reviews.why(art["title"], art.get("url"), art.get("text")))
    except Exception:
        return False


def _party(art):
    """party politics (research_free/topicmix.py, owner 21 Dec) - checked for the plain local news, whose topic is on no list"""
    try:
        import topicmix
        return bool(topicmix.dropped(art["title"], str(art.get("text") or "")[:220]))
    except Exception:
        return False


HIGH_COURT = re.compile(r"உயர்\s*நீதிமன்ற|ஐகோர்ட்|ஹைகோர்ட்")
# owner 24 Dec (Madurai 360 posted a Thiruverumbur, Trichy case): 'மதுரை ஐகோர்ட்டு' / 'மதுரைக் கிளை' names the court, not the place of the news
COURT_NAME = re.compile(r"மதுரை\S{0,3}\s*(?:கிளை|அமர்வு|பெஞ்ச்|உயர்\s*நீதிமன்ற|ஐகோர்ட்|ஹைகோர்ட்)\S*")
# village names that are also everyday words ('வீட்டின் பூட்டை உடைத்து' = broke the lock): never proof that a story is this district's
EVERYDAY_WORDS = {"பூட்டை", "கலவை", "பரவை", "தண்டலை", "எழுமலை", "நரசிங்கம்", "பகண்டை"}
# towns next to the three districts that their papers' pages also carry
NEARBY_OTHER = ["திருத்தணி", "ஊத்துக்கோட்டை", "கும்மிடிப்பூண்டி", "செஞ்சி", "திண்டிவனம்", "விக்கிரவாண்டி", "மரக்காணம்", "வளவனூர்", "விருத்தாசலம்", "பண்ருட்டி", "ஆம்பூர்", "வாணியம்பாடி", "குடியாத்தம்",
                "காட்பாடி", "பேரணாம்பட்டு", "ஸ்ரீவைகுண்டம்", "கம்பம்", "பழனி", "அருப்புக்கோட்டை", "மானாமதுரை", "கேரள", "ஆந்திர", "கர்நாடக"]


def _first(text, words):
    """where the first of these place names starts a word in the text (with its Tamil endings), None when none does"""
    import allnews
    best = None
    for w in words:
        for f in allnews._forms(w):
            i = 0
            while (i := text.find(f, i)) >= 0:
                if allnews._word_start(f, text[:i + len(f)]) and (i == 0 or not "\u0b80" <= text[i - 1] <= "\u0bff"):
                    best = i if best is None else min(best, i)
                    break
                i += 1
    return best


def places_of(dist):
    """(this district's place names, names of places elsewhere)"""
    import allnews
    own = {pcpages.modern_ta(w) for w in dist.towns + list(dist.SECTION_NAMES)} - EVERYDAY_WORDS
    import districtguard as g      # owner 30 Dec: one list of the towns of every page's district and of the far towns, the same in all repos
    other = set(dist.others) | set(NEARBY_OTHER) | set(getattr(allnews, "SOUTH_AND_OTHER_TOWNS", [])) | set(getattr(allnews, "NEIGHBOUR_TOWNS", []))
    other |= set(g.FAR_TOWNS) | set(g.page_towns(dist.key)[1])
    return own, {w for w in other if w not in own and not any(w.startswith(o) or o.startswith(w) for o in own)}


def happened_elsewhere(dist, url, text, own, other):
    """owner 29 Dec (Ranipet 360 posted an attack at Tiruttani, of the paper's Tiruvallur page, because the injured man's home is Arakkonam; the reel
    never said so): the report opens with a place that is not this district's ('திருத்தணி: ...') and its first lines name this district only as
    somebody's home or not at all. The headline names no place of ours (asked before). A report of this district's own page is never judged here"""
    import allnews
    import districtguard as g
    if dist.url_ours(url.lower()):
        return False
    m = g.DATELINE.search(text or "")
    if not m or len(m.group(0).split()) > 3:
        return False
    if _first(m.group(0), own | {w for w in EVERYDAY_WORDS if w in {pcpages.modern_ta(t) for t in dist.towns}}) is not None:
        return False
    if _first(g.bare_lead(text[m.end():]), own) is not None:
        return False
    return bool(allnews.url_district(url)) or _first(m.group(0), other) is not None or g.outside_state(m.group(0))


def relevant(dist, art):
    """the story is really about this district (owner 23 Dec): the headline names a place of it; else the place named FIRST in the opening
    lines (the paper's dateline) is one of this district; else the paper's own page of this district carries it, no other place is named at
    the start and the text names a place of this district. A High Court bench story is not district news for the bench's city."""
    import districtguard as g
    title, text = pcpages.modern_ta(art.get("title")), g.undated(pcpages.modern_ta(art.get("text")))
    own, other = places_of(dist)
    road = re.compile(r"(?:%s)\S{0,4}\s+(?:தேசிய\s+)?(?:நெடுஞ்|புறவழிச்\s*)?சாலை" % "|".join(map(re.escape, sorted(other | own, key=len, reverse=True))))
    title, lead = road.sub(" சாலை", title), road.sub(" சாலை", text[:700])
    if "திருமங்கலம்" in title and re.search(r"சென்னை|அம்பத்தூர்|அண்ணா\s?நகர்|முகப்பேர்|கோயம்பேடு", title + " " + lead[:300]) and "மதுரை" not in title:
        return False      # owner 28 Dec: Chennai has a Thirumangalam too (a flyover of Chennai Corporation came up for Madurai 360)
    ours = dist.url_ours(str(art.get("url") or "").lower())
    # owner 31 Dec: our own page of the paper carries it because a thief comes from here ('மதுரையை சேர்ந்த ராணுவ வீரர் கைது'), but the report opens in
    # another district ('திண்டுக்கல் மாவட்டம் செம்பட்டி அருகே ...') and its first lines name no place of ours: that district's news
    start = g.DATELINE.sub("", g.bare_lead(text), count=1)
    if (_first(g.HOME.sub(" ", title), own) is None and _first(start, own) is None
            and any(re.search(re.escape(w) + r"\S{0,3}\s*மாவட்ட(?:ம்|த்தில்)(?![஀-௿])", re.split(r"(?<=[.!?])\s+", start)[0]) for w in other)):
        return False
    if not ours:      # owner 29 Dec: filed under another district - our city in the headline is only somebody's home ('மதுரை வாலிபர் கைது' of Theni)
        title = g.PERSON_OF.sub(" ", g.HOME.sub(" ", title))
    court = HIGH_COURT.search(title + " " + lead[:300])
    title, lead = COURT_NAME.sub(" ", title), COURT_NAME.sub(" ", lead)
    if _first(title, own) is not None:
        return True
    if _first(title, other) is not None or court:
        return False
    if happened_elsewhere(dist, str(art.get("url") or ""), text, own, other):
        return False
    body = g.DATELINE.sub("", lead, count=1)
    if ours and _first(body, own) is None and any(re.search(re.escape(w) + r"\S{0,3}\s*மாவட்டம்", body) for w in other):
        return False      # our page's dateline over an event of another district ('மதுரை: ... ஈரோடு மாவட்டம் பெருந்துறை ...')
    a, b = _first(lead, own), _first(lead, other)
    if a is not None:
        return b is None or a < b
    if b is not None:
        return False
    return dist.url_ours(str(art.get("url") or "").lower()) and _first(text[:1500], own) is not None


def told_elsewhere(key, p, story):
    """'' or the other district's place our own headline names, when neither the headline nor the first two sentences name a place of this district.
    Owner 31 Dec (Madurai 360 posted 'திருநெல்வேலி அரசு நிகழ்ச்சியில் பெண் போலீசார் உணவு ...': the paper files the answer of the southern police
    chief on its Madurai page and the article names his office; for the viewer it is Tirunelveli's news). Any error = '' (no news is lost)"""
    import districtguard as g
    try:
        own, other = places_of(pcpages.District(key, p))
    except Exception as e:
        log(f"{key}: our own headline was not checked for another district: {type(e).__name__} {str(e)[:100]}")
        return ""
    head = pcpages.modern_ta(story.get("headline_ta"))
    text = pcpages.modern_ta(re.sub(r"^\s*மேலும் செய்திகளுக்கு.*$", "", str(story.get("reel_script") or ""), flags=re.M))
    first = " ".join(re.split(r"(?<=[.!?])\s+", text)[:2])
    if _first(head, own) is not None or _first(first, own) is not None:
        return ""
    head = COURT_NAME.sub(" ", g.HOME.sub(" ", head))
    return next((w for w in sorted(other, key=len, reverse=True) if _first(head, {w}) is not None), "")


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
    # owner 23 Dec: the sources take turns - the 30 Dinamalar links alone used up every "open" of a run and the other papers were never read
    lists = [dinamalar_links(p)] + [listing_links(dict(p, news_listings=[x])) for x in p.get("news_listings") or []] + [search_links(p, dist, now)]
    try:      # owner 28 Dec: the papers' own news sitemaps - every news of two days with its headline
        import sitemaps
        found = []
        got_map = sitemaps.items(lambda title, url: dist.has_place(pcpages.modern_ta(title)), found)
        lists.insert(1, [x for x in got_map if fresh_enough(x, now, float(cf["news_max_hours"]))])
        log(f"{key}: " + "; ".join(found) + f", {len(lists[1])} fresh")
    except Exception as e:
        log(f"{key}: news sitemaps not read: {str(e)[:100]}")
    items = [x for row in itertools.zip_longest(*lists) for x in row if x]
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
        if not u or u in got or (u in seen and not str(seen[u]).endswith("+")) or not any(d in u for d in pcpages.PAPERS + ("oneindia.com", "dinakaran.com")):
            continue
        if int((st.get("news_tries") or {}).get(u) or 0) >= int(cf["news_write_tries"]):
            continue
        got.add(u)
        out.append(dict(it, url=u))
    return out


def day_list(key, items, now=None):
    """owner 31 Dec: the news found for a page today, for the 4 PM mail (news360 poster/evening.py)"""
    import daylist
    return daylist.add(items, pcpages.STATE_DIR / f"{key}_day.json", now)


def choose(key, p, st, now=None, c=None, items=None, read=None):
    """[(score, kind, art)] of this page's important, fresh, district-relevant, not yet posted news, best first. Every opened link is
    remembered in st['news_seen'] with the verdict, so a link is opened once"""
    import allnews
    c = c or pcpages.cfg()
    cf = conf(c)
    now = now or pcpages.now_ist()
    dist = pcpages.District(key, p)
    live = items is None
    items = items if items is not None else candidates(key, p, dist, st, now, cf)
    if live:      # owner 31 Dec: the 4 PM mail lists what was found and not posted
        day_list(key, [x for x in items if x.get("title") and dist.has_place(pcpages.modern_ta(x["title"]))], now)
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
            ok, no = important(it["title"], u)
            if not ok and not (cf["news_local"] and plain_local(it["title"], no)):
                seen[u] = today
                continue
        try:
            art = read(u) or {}
        except Exception as e:
            log(f"{key}: news not opened {u[:90]}: {str(e)[:80]}")
            continue
        opened += 1
        art = dict(art, url=u, title=pcpages.modern_ta(re.sub(r"\s+", " ", str(art.get("title") or it.get("title") or "")).strip()),
                   text=pcpages.modern_ta(art.get("text")), source=it.get("source") or art.get("source") or "")
        why = ""
        kind = ""
        if len(str(art.get("text") or "")) < 200:
            why = "article text too short"
        elif not fresh_enough(art, now, float(cf["news_max_hours"])):
            why = "not published in the last %sh" % cf["news_max_hours"]
        else:
            kind, why = important(art["title"], u)
            if not kind and cf["news_local"] and plain_local(art["title"], why):
                kind, why = "local", ""
            if kind and _review(art):      # 29 Dec: a novel's review was written as a real event on a sister page
                kind, why = "", "review of a book / film / story"
            if kind == "local" and _party(art):
                kind, why = "", "politics (dropped)"
            if kind and not relevant(dist, art):
                kind, why = "", "not this district's news"
            if kind and is_posted(u, art["title"], rows):
                kind, why = "", "already posted (a page of ours)"
        seen[u] = today
        if not kind:
            log(f"{key}: news skipped - {why}: {art['title'][:60]}")
            continue
        s = score_of(art, kind, now)
        if s < float(cf["news_min_score"]) and not (cf["news_local"] and s >= 0):
            log(f"{key}: news skipped - score {s:g} under {cf['news_min_score']}: {art['title'][:60]}")
            continue
        seen[u] = today + "+"      # owner 23 Dec: good but perhaps not posted in this run - it stays a candidate (it was lost for good before)
        good.append((s, kind, art))
    # the important news first, by score; the plain local ones (and those under the score) only when no important one is left
    good.sort(key=lambda x: (x[1] == "local" or x[0] < float(cf["news_min_score"]), -x[0], str(x[2].get("published") or "")))
    if live:
        day_list(key, [x[2] for x in good], now)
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
        # owner 23 Dec: collect.file_story refused every story of these pages as "not Trichy district news" - the district was already
        # checked by relevant(); no Trichy town is put into a location either
        import allnews
        import collect
        self.saved_other = (allnews.written_elsewhere, collect.district_town)
        allnews.written_elsewhere, collect.district_town = (lambda headline, script: ""), (lambda art: "")
        for n in ("SYSTEM", "PROOF", "CHECK"):
            setattr(run, n, adapt(getattr(run, n), self.p))
        run.EX = json.loads(adapt(json.dumps(run.EX, ensure_ascii=False), self.p))
        run.CHECK += "\nDo not report facts the draft leaves out - report only wrong or invented claims and sentences with no clear meaning. Never list a point that is correct."
        validate.LAST, validate.PAGE = last_sentence(self.p), f"{self.p['district_en']} 360"
        return self

    def __exit__(self, *a):
        for n, v in self.saved.items():
            setattr(self.run, n, v)
        self.val.LAST, self.val.PAGE = self.saved_val
        import allnews
        import collect
        allnews.written_elsewhere, collect.district_town = self.saved_other


# owner 23 Dec: the Trichy writer prompt is ~23,000 tokens (rules + examples) - Groq's free models refused it (413) and Gemini's small free
# quota was gone by morning, so not one news was ever written for the three pages. These pages use this SHORT prompt (the checks stay).
WRITE = """You write Tamil local news for the Instagram page "{label}" ({en} district, {ta}). Use ONLY facts of the article. Natural, correct,
modern Tamil (write ர், ூ normally). No newspaper / channel names, no links (except the official portal, below), no invented details. Every number exactly as the article's
digits. Never write a date, number or age the article does not state.
NAMES: an adult accused (18 or older) may be named as the article gives the name, with who says it (போலீசார் தெரிவித்தனர்) and only the town or
area - never the home street or door number, never குற்றவாளி before a verdict. A person under 18 (or called சிறுவன், சிறுமி, மாணவன், மாணவி,
குழந்தை, a school class) is never named in crime, accident, death, missing or other sensitive news; in good news (prize, sport, result) the child
is named. In a sexual-offence / POCSO news name nobody, the accused included (no name, family, school, street or village).
HOW TO APPLY: a job, training, scheme, admission or exam news tells the official website, last date, office, documents or qualification, official
number and e-mail the article gives - the exact address and the numbers only in "details", in "reel" the portal by its Tamil name. Never guess one.
SUICIDE or an attempt: say only that the person died (உயிரிழந்தார்) or is in hospital - never how (rope, fan, poison, train, fire), no place inside
the house, no note, not in "details" either.
AS THE ARTICLE SAYS IT: a person's office exactly as the article gives it, never an office holder's name from your own knowledge (governments change).
A release, arrest, police case, order, approval or sentence only when the article tells it. A recommendation, demand or plan is never told as a
decision; what a complaint or petition claims is told as its claim (என புகாரில் கூறப்பட்டுள்ளது). The dead or injured person is never listed among
the accused. The first sentence tells the headline's news. No closing sentence without a fact (விசாரணை தொடர்கிறது, பரபரப்பை ஏற்படுத்தியது,
மேலும் விவரங்கள் வெளியானால்) unless the article says it. When the event was in another district, say that place, not the person's home town.
Return ONLY one JSON object with these keys:
"tamil_headline": Tamil, one complete sentence, 6-12 words, the town / village first, ends with what happened
"english_headline": English, one line
"category": short English category
"location": "<town or village in English>, {en} district"
"importance": "High" or "Medium" or "Low"
"cat": Tamil label of 1-2 words
"loc": town / village in Tamil
"hl1": Tamil, at most 36 characters, the place and what happened, a complete phrase
"hl2": Tamil, at most 26 characters, the key fact, ends with its key word
"slides": exactly 3 of {{"title": Tamil at most 16 characters, "lines": [2 or 3 Tamil lines, each at most 55 characters]}}
"reel": Tamil, 55-75 words, what a TV news reader says: first sentence 6-9 words (where and what), then who, when, how, the numbers and how it
ended. No English letters. No "follow" sentence, no greeting.
"details": Tamil, 60-120 words, every fact of the article in full sentences
"hashtags": 2 Tamil hashtags about the topic
"scenes": a list of exactly 3 English texts, 40-60 words each: three different realistic photos of THIS news in Tamil Nadu, no text, no logos,
no faces, no blood. 1 = the main scene, 2 = a close detail of it (an object, a vehicle, hands at work), 3 = a wide view of the place"""

SOFT = re.compile(r"words; need|^sentence 1|^hl[12] |^slide \d|hashtags|^caption (?:misses|needs)|must tell how|^place order|numbers without their meaning|"
                  r"newspaper shorthand|^scenes must|^reel_script leaves out")
# owner 24 Dec (Ranipet posted nothing): the fact checker also listed things it found RIGHT ('... matches the article, so no error there.')
# and each of them held the story; an entry that ends by saying it is no error is not a problem. A card line without a verb is normal.
NO_ERROR = re.compile(r"(?:\bno (?:location |factual |real )?(?:error|problem|issue)s?(?: there| here)?|\bnot an? (?:error|wrong claim|problem|issue))[\s.)'\"]*$", re.I)
CARD_STYLE = re.compile(r"^fact-check: slide \d+ line .{0,160}(?:incomplete|lack(?:s|ing) a verb|without a verb)", re.I)
ARTICLE_CHARS = 2800


def real_problems(probs):
    """the fact checker's entries that really name a mistake"""
    return [x for x in probs if not NO_ERROR.search(str(x)) and not (CARD_STYLE.search(str(x)) and not re.search(r"wrong|incorrect|invent|not in the article", str(x), re.I))]


def blocking(errs):
    """the problems that keep a news back (facts, names, numbers, language); lengths and style never do (the Trichy limits held every draft)"""
    try:
        import validate
        lead = validate.LEAD_PREFIX
    except Exception:
        lead = "\0"
    try:
        import viral
        errs = viral.hard(errs)
    except Exception:
        pass
    return [e for e in errs if not SOFT.search(str(e)) and not str(e).startswith(lead)]


def build_draft(p, d, today_text):
    """the writer's short answer in the shape the checks and the reel read (the follow line and the caption frame are added by code)"""
    import validate
    words = str(d.get("reel") or d.get("reel_script") or "").strip()
    if words and words[-1] not in ".!?":
        words += "."
    loc = str(d.get("loc") or "").strip() or p["district_ta"]
    tags = [t for t in (d.get("hashtags") or []) if str(t).startswith("#")][:2]
    cap = "\n".join([str(d.get("tamil_headline") or ""), "", "📰 முழு விவரம்:", str(d.get("details") or ""), "",
                     f"📍 {loc} | {today_text}", "", validate.FOLLOW, "", " ".join([f"#{p['district_en']}360", f"#{p['district_en']}"] + tags + ["#செய்திகள்"])])
    return {"tamil_headline": d.get("tamil_headline"), "english_headline": d.get("english_headline"), "category": d.get("category") or "News",
            "location": d.get("location"), "importance": d.get("importance") or "Medium", "post_to": validate.PAGE,
            "slides_spec": {"v": 3, "cat": d.get("cat") or "செய்தி", "loc": loc, "hl1": d.get("hl1") or "", "hl2": d.get("hl2") or "",
                            "slides": d.get("slides") or []},
            "reel_script": f"{words} {validate.LAST}" if words else "", "caption": cap,
            "scenes": ([str(x).strip() for x in d["scenes"] if str(x or "").strip()][:PICTURES] if isinstance(d.get("scenes"), list) else [])
            or [str(d.get("scene") or "")]}


def ask_writer(system, user):
    """free models first (write_story sets their order - Gemini's small free quota is left for the main page), the Claude key only when all fail"""
    import llm
    try:
        return llm.ask_json(system, user)
    except Exception:
        if not llm.claude_available():
            raise
        return llm.ask_claude(system, user, max_tokens=3000)


def draft(p, art):
    """(draft, model, blocking problems): one writing, one rewrite with the problems listed, each followed by the fact check"""
    import run
    import validate
    now = pcpages.now_ist()
    system = WRITE.format(label=p["label"], en=p["district_en"], ta=p["district_ta"])
    short = dict(art, text=str(art.get("text") or "")[:ARTICLE_CHARS])
    base = (f"TODAY (IST): {now:%A %d %B %Y}\nPUBLISHED: {art.get('published')}\nHEADLINE: {art['title']}\nARTICLE:\n{short['text']}")
    try:      # owner 29 Dec: the date of each day word is told, never left to the model's counting
        import daynote
        base += "".join("\n\n" + x for x in [daynote.day_lines(art)] if x)
    except Exception:
        pass
    errs, best = [], None
    for attempt in (1, 2):
        user = base if not errs else base + "\n\nYOUR PREVIOUS ANSWER HAD THESE PROBLEMS, fix all:\n- " + "\n- ".join(errs[:8])
        d, model = ask_writer(system, user)
        d = build_draft(p, run._obj(d), f"{now:%d-%m-%Y}")
        scenes = d["scenes"]      # autofix keeps two
        d = dict(run._norm(validate.autofix(d, published=run._day_of(art))), scenes=scenes)
        every = validate.validate(d, short["text"] + " " + art["title"], published=run._day_of(art)) + run.day_problems(d, art)
        errs = blocking(every)
        if not errs:
            errs = real_problems(run.factcheck(d, short))
        log(f"writer attempt {attempt} {model}: {len(errs)} blocking problem(s) {errs[:4]}")
        if best is None or len(errs) <= len(best[2]):
            best = (d, model, errs, attempt)
        if not errs:
            break
    d, model, errs, attempt = run.hl1_finished(best)
    return d, model, errs, attempt


def write_story(key, p, art, rows):
    """(story dict, '') or (None, why): the short writer + the validator / fact check, then collect.file_story (freshness, duplicate check);
    a draft with a blocking problem is NOT posted"""
    import collect
    order = os.environ.get("WRITERS_ORDER")
    os.environ["WRITERS_ORDER"] = "lite,groq,gemma,gemini"      # owner 27 Dec: Gemini's flash-lite models answer most calls (Gemma is mostly busy)
    try:
        with page_rules(p):
            try:
                d, model, errs, attempt = draft(p, art)
            except Exception as e:
                return None, f"not written: {str(e)[:120]}"
            if errs:
                return None, ("not written: " if any("could not be run" in e for e in errs) else "held: ") + "; ".join(errs)[:200]
            story, why = collect.file_story(art, (d, model, [], attempt), [], rows, scenes=d["scenes"])
    finally:
        os.environ.pop("WRITERS_ORDER", None) if order is None else os.environ.__setitem__("WRITERS_ORDER", order)
    if not story:
        return None, why or "not filed"
    try:      # owner 29 Dec: how to apply - the official address and number the article gives
        import viral
        viral.apply_link(story, art.get("text"))
    except Exception as e:
        log("apply lines not added:", str(e)[:100])
    try:      # 29 Dec: the helpline when the article is a suicide news
        import legal
        legal.add_helpline(story, art.get("title"), art.get("text"), art.get("url"))
    except Exception as e:
        log("helpline not added:", str(e)[:100])
    return story, ""


PICTURES = 3      # owner 27 Dec: 3 pictures in a reel, as on the other pages (was 1)


def new_picture(scene, headline, k, poster=False):
    """one new picture of a scene (FREE sources only); one that does not show the news is made once more, as on the other pages.
    owner 30 Dec: a poster takes no picture that does not show its news (ValueError)"""
    import collect
    import imagegen

    def make(attempt):
        return imagegen.generate((collect.STYLE + scene)[:1800], seed=(int(time.time()) + 7 * k + 13 * attempt) % 10 ** 6, free_only=True)
    data = make(0)
    if not imagegen.matches(data, headline, poster=poster):
        try:
            data = make(1)
            if poster and not imagegen.matches(data, headline, poster=True):
                raise ValueError("two pictures did not show the news")
        except Exception as e:
            if poster:
                raise
            log(f"news: picture {k + 1} not made a second time, the first one is used:", str(e)[:120])
    return data


# owner 30 Dec (Kallakurichi's sand smuggling reel went out without any picture: the picture service refused all three and the check of the library was
# busy): the library's opening pictures of a kind of news that show no accused person, no victim and nothing a headline could contradict
SPARE = {"crime": "crime_1 crime_3 crime_5 crime_7", "arrest": "arrest_6 arrest_4 arrest_3 crime_1 crime_5", "theft": "theft_1 theft_4 crime_3 crime_1", "murder": "murder_1 murder_3 murder_4",
         "accident": "accident_3 accident_7 accident_2", "death": "death_1 death_3 death_2", "court": "court_1 court_3 court_2 court_4", "drugs": "drugs_4 drugs_1 crime_7",
         "fraud": "fraud_2 crime_5", "fraud_arrest": "fraud_arrest_2 fraud_arrest_1", "bribe": "bribe_1 bribe_3", "missing": "missing_3 missing_1 crime_5", "fire": "fire_2 fire_3",
         "farming": "farming_4 farming_2", "temple": "temple_3 temple_4", "education": "education_3", "jobs": "jobs_4 jobs_1", "government": "government_1 government_4", "health": "health_2 health_4",
         "rain": "rain_2 rain_1", "road": "road_3", "politics": "politics_4 politics_1", "protest": "protest_4 protest_1", "train": "train_2 train_1"}


def spare_pictures(headline_ta, page, n):
    """[(file name, bytes)] - up to n opening pictures of the library for this kind of news, the longest unused first; free and without a check by a model (it was busy when
    this is needed), so only those of SPARE. [] = the kind of news is not clear or the library cannot be read"""
    import imagelib as L
    out = []
    try:
        cfg = L.settings()
        if n < 1 or not cfg["on"] or os.environ.get("IMAGE_LIBRARY") == "0" or L.POWER_CUT.search(headline_ta or ""):
            return []
        safe = {f"th_{x}.jpg" for k in L.kinds(headline_ta or "") for x in SPARE.get(k, "").split()}
        for r in [r for r in L.openings(cfg, headline_ta, L.pages(page)) if r["file"] in safe][:n]:
            out.append((r["file"], L._picture(cfg, "pictures", r["file"], r.get("release", ""))))
    except Exception as e:
        log("news: the library's opening pictures could not be read:", str(e)[:150])
    return out


def pictures(row, story, work, or_poster=False):
    """[jpg ...] - up to 3 pictures of the story, the main scene first: a ready one of the library where it shows this news very closely, else a
    new one (FREE sources only). In place of one that cannot be made: an opening picture of the library for this kind of news (spare_pictures); none at all -> the designed
    plain background. or_poster: this news may become a poster when it has no picture"""
    import post
    scenes = [s.strip() for s in str(story.get("prompts") or "").split("\n---\n") if s.strip()][:PICTURES]
    page, ready, out = row["story_id"].split("-")[0] + " 360", {}, []
    if scenes:
        import imagelib
        ready = imagelib.plan(row.get("headline_ta"), row.get("headline_en"), page, len(scenes), cover=True)
        work.mkdir(parents=True, exist_ok=True)

    def add(k, name, data):
        from PIL import Image
        raw = work / f"ai{k + 1}.png"
        raw.write_bytes(data)
        im = Image.open(raw).convert("RGB")
        if im.width < 2160:
            f = 2160 / im.width
            im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)
        dst = work / f"img{len(out) + 1}.jpg"
        im.save(dst, "JPEG", quality=95)
        out.append(dst)
        if name:
            imagelib.mark(name, page)
    for k, scene in enumerate(scenes):
        try:
            name, data = ready.get(k) or ("", None)
            add(k, name, data if data is not None else new_picture(scene, row.get("headline_en") or "", k))
        except Exception as e:
            log(f"news: picture {k + 1} not made:", str(e)[:150])
    if len(out) < len(scenes) and (out or not or_poster):      # a news that may be a poster and has no picture at all becomes one, with the picture of its topic
        for name, data in spare_pictures(row.get("headline_ta"), page, len(scenes) - len(out)):
            try:
                add(len(scenes) + len(out), name, data)
                log("news: opening picture of the library:", name)
            except Exception as e:
                log("news: opening picture not used:", name, str(e)[:120])
    if out:
        log(f"news: {len(out)} picture(s) in the reel, {sum(k in ready for k in range(len(scenes)))} of them from the library")
        row["images"] = json.dumps(["ai-picture#ai"] * len(out))      # post.ai_pictures: the 'AI Illustration' label
        return out
    log("news: no picture, the designed background is used")
    row["images"] = json.dumps(["NOIMAGE"])
    return post.plain_background(work, 1, row)


def news_row(key, p, story, art, kind, score):
    sid = f"{key.upper()}-NW-{pcpages.now_ist():%Y%m%d%H%M}-{int(hashlib.sha1(art['url'].encode()).hexdigest()[:6], 16) % 10 ** 4:04d}"
    return {"story_id": sid, "headline_ta": story["tamil_headline"], "headline_en": story.get("english_headline") or "",
            "category": story.get("category") or "", "location": story.get("location") or "", "reel_script": story["reel_script"],
            "caption": story["caption"], "slides_spec": story["slides_spec"], "source": art["url"], "source_name": art.get("source") or "",
            "published": art.get("published") or "", "researched": pcpages.now_ist().isoformat(timespec="seconds"), "_kind": kind, "_score": score}


# ---------------------------------------------------------------- reel or poster (owner 30 Dec: posters on these three pages too, the same rule and look as the other pages)
_CUT = {}


def poster_cut(key, c):
    """(score of a headline, the score from which a news is a reel): the shared score of the district pages against this page's own measured news (25 or more; Madurai's
    news score lower than Ranipet's), else the news of the three pages together. (None, None) = not measured: newsposter goes by the topic"""
    if key not in _CUT:
        score = cut = None
        try:
            import learned
            import newsposter
            data = learned.load()
            hist = json.loads((HERE / "insights" / "history.json").read_text(encoding="utf-8"))
            news = [r for r in hist.values() if r.get("page") in c["pages"] and r.get("pc_kind") != "power_cut"]
            share = float((c.get("news_poster") or {}).get("reel_share", .57))
            if learned.news_score("மின்தடை", data)[0] is not None:
                score = lambda h: learned.news_score(h, data)[0]      # noqa: E731
                cut = newsposter.cut_score([r for r in news if r.get("page") == key], score, learned.topic, share, least=25)
                if cut is None:
                    cut = newsposter.cut_score(news, score, learned.topic, share)
        except Exception as e:
            log("the learned score is not read (posters by topic):", str(e)[:120])
        _CUT[key] = (score, cut)
    return _CUT[key]


def poster_format(key, c, row, st, now):
    """(is this news a poster?, why) - newsposter.decide with the switch and the day's limits of pcpages.json "news_poster" """
    try:
        import learned
        import newsposter
        head = newsposter.no_drug_slogan(row["headline_ta"])
        today = [r for r in news_rows(st) if str(r.get("at") or "")[:10] == now.date().isoformat()]
        posters = sum(1 for r in today if r.get("format") == "poster")
        score, cut = poster_cut(key, c)
        return newsposter.decide(head, learned.topic(head), {"news_poster": c.get("news_poster") or {}}, blocked=learned.urgent_topic(head), score=score(head) if score else None, cut=cut,
                                 today=(len(today) - posters, posters))
    except Exception as e:
        return False, "the choice could not be made: " + str(e)[:120]


def may_be_poster(row, c):
    """owner 30 Dec (Madurai's New Year rules went out as a reel of coloured lights: the picture service refused all three pictures): a news without a
    picture is a poster, which has the owner's topic pictures. Crime, accidents, deaths and urgent news stay reels, as in newsposter.decide"""
    try:
        import learned
        import newsposter
        h = row["headline_ta"]
        return bool(newsposter.settings({"news_poster": c.get("news_poster") or {}})["on"]) and not newsposter.sensitive(h) and not learned.urgent_topic(h)
    except Exception:
        return False


def poster_picture(row, story, work):
    """one picture for a poster: a ready one of the library that shows this news, else a new one (free sources), else the owner's picture of the topic; None = no photo"""
    import imagelib
    import newsposter
    scene = next((s.strip() for s in str(story.get("prompts") or "").split("\n---\n") if s.strip()), "")
    page = row["story_id"].split("-")[0] + " 360"
    try:
        name, data = (imagelib.plan(row["headline_ta"], row.get("headline_en"), page, 1, cover=True) or {}).get(0) or ("", None)
        if data is None:
            if not scene:
                raise ValueError("the writer gave no scene")
            data = new_picture(scene, row.get("headline_en") or "", 0, poster=True)
        work.mkdir(parents=True, exist_ok=True)
        f = work / "poster_picture.png"
        f.write_bytes(data)
        if name:
            imagelib.mark(name, page)
        return f
    except Exception as e:
        log("news poster: no new picture, the topic picture is used:", str(e)[:150])
        return newsposter.topic_picture(row["headline_ta"], row["story_id"], work)


def place_ta(p, caption):
    """the town in Tamil from the caption's 📍 line ('📍 திருக்கோவிலூர் | 30-12-2026'), else the district (owner 30 Dec: 'Madurai' stood in English on the first poster)"""
    m = re.search(r"📍\s*([^|\n]+)", caption or "")
    town = m.group(1).split(",")[0].strip() if m else ""
    return town if re.search(r"[\u0b80-\u0bff]", town) and len(town) <= 28 else p["district_ta"]


def make_poster(key, p, row, story, work, st):
    """[jpg, ...] 1 to 3 pages; [] = it cannot be made well (the usual reel is made)"""
    try:
        import learned
        import newsposter
        import post
        ask = None
        if os.environ.get("GEMINI_API_KEY"):
            import llm
            ask = lambda s, u: llm.ask_json(s, u, light=True)      # noqa: E731
        d = newsposter.content(row["headline_ta"], row["caption"], place_ta(p, row["caption"]), newsposter.date_of(row["caption"]) or post.chip_date(row),
                               row["story_id"][-4:], row["category"], learned.topic(row["headline_ta"]), ask, page=key, paper=post.poster_paper(row))
        pic = poster_picture(row, story, work)
        if pic:
            d["pic"], d["oy"] = newsposter.photo(pic)
            d["ai"] = True
        d["recent"] = [r["design"] for r in reversed(news_rows(st)) if r.get("design")][:4]      # not the same design again
        jpgs = newsposter.render(d, work / "poster")
        row["design"] = d.get("design") or ""
        log(f"{key}: poster of {len(jpgs)} page(s), {len(d['points'])} points, text from {d['how']}, look {row['design']}, {'with a picture' if pic else 'no photo'}")
        return jpgs
    except Exception as e:
        log(f"{key}: poster not made - the usual reel is made: {str(e)[:200]}")
        return []


def post_poster(key, jpgs, cap):
    import posterdesign
    import statewide
    return statewide.post_pictures(key, jpgs, cap, posterdesign.PAGES[key][1])


def news_caption(p, row):
    """the writer's caption with the Trichy follow line / hashtags swapped for this page's (share call, follow line, 5 hashtags)"""
    lines = []
    for ln in str(row["caption"]).split("\n"):
        s = ln.strip()
        if s.startswith("#") or "Follow செய்யுங்கள்" in s or "Follow" in s and "🙏" in s:
            continue
        lines.append(ln)
    body = "\n".join(lines).rstrip()
    tags = list((p.get("hashtags") or [])[:3]) + [f"#{p['district_en']}News", "#செய்திகள்"]
    out = [body, "", pcpages.SHARE_CALL, f"{p['label']} - முக்கிய செய்திகளுக்கு Follow செய்யுங்கள் 🙏"]
    out += ["", " ".join(dict.fromkeys(tags))]
    import post      # owner 26 Dec: source + article link above the hashtags, as on the other pages
    return post.fit_caption(post.with_source("\n".join(out), dict(row, caption="")))


# ---------------------------------------------------------------- the run
def run_news(key, p, c=None, dry=None, now=None, st=None):
    """0 or 1: one important news of this page made and posted when the cap / hours / gap allow it"""
    c = c or pcpages.cfg()
    dry = pcpages.DRY if dry is None else dry
    clock = (lambda: now) if now else pcpages.now_ist      # a test gives its own time
    now = now or pcpages.now_ist()
    st = st if st is not None else pcpages.load_state(key)
    ok, why = room(st, now, c)
    if not ok:
        log(f"{key}: no news now - {why}")
        return 0
    cf = conf(c)
    if not dry and not pcpages.creds(key):      # 29 Dec: with the Instagram login a reel is posted only by its R2 link - without room every reel made is lost
        import r2host
        why = r2host.no_room(key)
        if why:
            log(f"{key}: no news now - {why}")
            return 0
    got = choose(key, p, st, now, c)
    pcpages.save_state(key, st)      # the links opened are remembered even when nothing is posted
    rows = recent_rows()
    tries = 0
    for s, kind, art in got:
        if tries >= int(cf["news_write_tries"]):
            break
        import post
        if post.is_crime_news(art["title"]) and sum(1 for r in news_rows(st) if str(r.get("at") or "")[:10] == now.date().isoformat() and post.is_crime_news(r.get("headline"))) >= 2:
            log(f"{key}: left out - 2 crime news today already: {art['title'][:60]}")      # owner 31 Dec
            continue
        tries += 1
        u = art["url"]
        log(f"{key}: news candidate ({kind}, score {s:g}): {art['title'][:70]}")
        story, why = write_story(key, p, art, rows)
        far = told_elsewhere(key, p, story) if story else ""
        if far:
            story, why = None, f"held: our own headline is about {far}, not this district"
        if not story:
            log(f"{key}: news not filed - {why[:160]}")
            if not why.startswith("not written:"):      # owner 23 Dec: no model answered = tried again later, never counted against the story
                st.setdefault("news_tries", {})[u] = int((st.get("news_tries") or {}).get(u) or 0) + 1
            pcpages.save_state(key, st)
            continue
        row = news_row(key, p, story, art, kind, s)
        as_poster, why = poster_format(key, c, row, st, now)
        log(f"{key}: format {'poster' if as_poster else 'reel'} - {why}")
        try:
            work, mp4 = pcpages.OUT / row["story_id"], None
            jpgs = make_poster(key, p, row, story, work, st) if as_poster and (dry or pcpages.ig_token(key)) else []
            if not jpgs:
                images = pictures(row, story, work, or_poster=not as_poster and may_be_poster(row, c))
                if row.get("images") == json.dumps(["NOIMAGE"]) and not as_poster and may_be_poster(row, c) and (dry or pcpages.ig_token(key)):
                    log(f"{key}: the reel has no picture - a poster with the topic picture is made")
                    jpgs = make_poster(key, p, row, story, work, st)
                if not jpgs:
                    mp4 = pcpages.make_reel(key, p, row, images=images)
        except Exception as e:
            log(f"{key}: news reel not made: {str(e)[:200]}")
            st.setdefault("news_tries", {})[u] = int((st.get("news_tries") or {}).get(u) or 0) + 1
            pcpages.save_state(key, st)
            continue
        if dry:
            log(f"{key}: DRY - news {'poster' if jpgs else 'reel'} made, nothing posted: {jpgs or mp4}")
            return 1
        cap = news_caption(p, row)
        rec = {"story": row["story_id"], "kind": kind, "score": s, "headline": row["headline_ta"], "source": u, "reel_script": row["reel_script"],
               "at": now.isoformat(timespec="seconds"),
               "ig": "", "fb": "", "errors": [], **({"format": "poster", "pages": len(jpgs), "design": row.get("design") or ""} if jpgs else {})}
        try:
            mid, link = post_poster(key, jpgs, cap) if jpgs else pcpages.post_instagram(key, mp4, cap)
            rec["ig"], rec["at"] = link or mid, clock().isoformat(timespec="seconds")      # 31 Dec: the hour counts from here
            pcpages.link_record(rec, mid, row)      # owner 31 Dec: what a viewer who comments LINK gets (poster/linkdm.py)
            log(f"{key}: news posted to Instagram {rec['ig']}")
            pcpages.first_comment(key, mid, row)      # owner 26 Dec: source, date, link and the line for its kind of news
        except Exception as e:
            rec["errors"].append("instagram: " + str(e)[:200])
            log(f"{key}: news not posted to Instagram: {str(e)[:200]}")
        try:
            if mp4 and pcpages.facebook_on(key, c) and pcpages.fb_room(st, c, now.date()) > 0:      # Facebook only inside the 10-a-day hard maximum (cuts + news)
                vid, link = pcpages.post_facebook(key, mp4, cap)
                rec["fb"] = link or vid
        except Exception as e:
            rec["errors"].append("facebook: " + str(e)[:200])
        if rec["ig"] or rec["fb"]:
            st.setdefault("news", []).append(rec)
            pcpages.save_state(key, st)
            return 1
        if any("R2 daily safety limit" in e or "R2 room" in e for e in rec["errors"]):      # not the news' fault: no try is counted, it waits for the next day's room
            pcpages.save_state(key, st)
            log(f"{key}: no R2 room for this reel today - the news waits")
            return 0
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
