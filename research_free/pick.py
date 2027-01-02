"""Trichy 360 - owner's pick flow (owner 1 Nov).

Twice a day (6:00 AM and 4:00 PM IST) the news of Dinamalar and Dinamani's Trichy pages ONLY is collected - by the article's own
published time, in back-to-back windows (yesterday 4 PM -> 6 AM, then 6 AM -> 4 PM; a late or failed round continues from the last end).
The list goes to the owner by e-mail with a check-box page (Apps Script bridge). The owner ticks news and presses Submit:
EVERY ticked news is written and posted (no other check). No submit within 1 hour: the top 8 by importance are written and posted
(owner 2 Nov: 12 -> 8; never an obituary or a ceremony - only the owner's tick posts those; a suicide only when the article tells of the police, 2 Jan 2027).
A submit after the automatic pick ADDS the extra ticked news. Already posted news is never listed again; news listed but not posted
comes back in the next round's list while it is less than 24 hours old.

  python research_free/pick.py collect   -> collect, save the round, send the list (prints the round id)
  python research_free/pick.py decide    -> wait for the submit (max WAIT_MIN) or pick the top 8; writes the links to pick_urls.txt
  python research_free/pick.py late      -> links ticked after the decision and not written yet -> pick_urls.txt ('' when none)
State: research_free/archive/pick_state.json (committed by the workflow)."""
import datetime, difflib, hashlib, json, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import allnews      # noqa
import legal      # noqa: E402
import reviews      # noqa: E402
import topicmix      # noqa: E402: E402

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
STATE = HERE / "archive" / "pick_state.json"
URLS = HERE / "results" / "pick_urls.txt"
AUTO_TOP = int(os.environ.get("PICK_AUTO_TOP", "4"))      # owner 2 Nov: 12 -> 8
WAIT_MIN = int(os.environ.get("PICK_WAIT_MIN", "60"))
LEFT_HOURS = 24
# owner 14 Nov: the news a round writes at least (IST hour of the round = count). A round starts with every news not posted yet
# (this round's new news + earlier rounds' leftovers < 24 h old) and writes only its top N by this page's insights.
ROUND_TOP = os.environ.get("PICK_ROUND_TOP", "1=2,5=5,9=5,13=3,17=5,21=4")


def _poster_day():
    """owner 27 Dec: config.json news_poster while it is on ({} = off): its round_top (30 news a day) replaces the workflow's counts"""
    try:
        c = json.loads((HERE.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("news_poster") or {}
        return c if (os.environ.get("NEWS_POSTER") or str(int(c.get("on") is True))) == "1" else {}
    except Exception:
        return {}


if "PICK_ROUND_TOP" in os.environ:
    ROUND_TOP = _poster_day().get("round_top") or ROUND_TOP

INSIGHT_RANK = os.environ.get("PICK_INSIGHT_RANK", "1") == "1"      # 0 = the earlier order (power cut, then score)
# owner 14 Nov 15:12: the round's count is the MINIMUM - more news people watch is written too: news of a topic that reaches well on
# this page (insight weight >= EXTRA_WEIGHT) beyond the count, at most EXTRA_MAX more a round (Instagram's 50 posts a day stay safe)
EXTRA_WEIGHT = float(os.environ.get("PICK_EXTRA_WEIGHT", "0.5"))
EXTRA_MAX = int(os.environ.get("PICK_EXTRA_MAX", "3"))
# owner 22 Nov: "min 15 to max 35 news as that day published - not yesterday's news": only news published TODAY (IST) is listed,
# kept as a leftover or written; and EVERY such news of a round is written (most important first) - the writer's DAILY_CAP 35 is the maximum
SAME_DAY = os.environ.get("PICK_SAME_DAY", "0") == "1"      # owner 22 Nov evening: yesterday's pending news is posted too (off)
PICK_ALL = os.environ.get("PICK_ALL", "1") == "1"


def same_day(pt, ref):
    """True when the news was published on ref's day (IST) or later; an unknown time counts as today"""
    return pt is None or ref is None or pt.astimezone(IST).date() >= ref.astimezone(IST).date()
AD = re.compile(r"தள்ளுபடி|ஆஃபர்|ஆபர்|அள்ளுங்க|அள்ளுவோம்|விற்பனை தொடக்கம்|ஷோரூம்|புதிய கிளை திறப்பு|சிறப்பு விற்பனை")      # advertorials, not news
DRY = os.environ.get("PICK_DRY", "") in ("1", "true", "yes")
# owner 2 Nov: "do not ask me to confirm" - no e-mail; every round's top news (PICK_AUTO_TOP, 8 + 6 + 6 = 20 a day) is written at once.
EMAIL = os.environ.get("PICK_EMAIL", "0") == "1"
# owner 2 Nov: more than two papers - every Tamil outlet the collector already trusts for Trichy
OUTLETS = {"tamil.oneindia.com": "ஒன்இந்தியா", "dinamalar.com": "தினமலர்", "dinamani.com": "தினமணி", "dinakaran.com": "தினகரன்", "dailythanthi.com": "தினத்தந்தி",
           "maalaimalar.com": "மாலைமலர்", "hindutamil.in": "இந்து தமிழ்", "polimernews.com": "பாலிமர்",
           # owner 23 Nov: more trusted Tamil outlets - important district news (a petrol-bunk murder, a child killed by wasps, a new
           # Trichy-Malaysia flight) came only from these; found by ONE open Google News search a round (OPEN_OUTLETS), not one search each
           "vikatan.com": "விகடன்", "tamil.abplive.com": "ஏபிபி நாடு", "tamil.news18.com": "நியூஸ்18 தமிழ்",
           "tamil.indianexpress.com": "இந்தியன் எக்ஸ்பிரஸ் தமிழ்", "puthiyathalaimurai.com": "புதிய தலைமுறை", "thanthitv.com": "தந்தி டிவி",
           "tamil.samayam.com": "சமயம் தமிழ்"}      # owner 24 Nov (Times group; a Trichy airport news came only from it)
OPEN_OUTLETS = ("vikatan.com", "tamil.abplive.com", "tamil.news18.com", "tamil.indianexpress.com", "puthiyathalaimurai.com", "thanthitv.com",
                "tamil.samayam.com")
# owner 27 Nov (30 news a day are allowed, ~12 were found): where the news was lost BEFORE any check -
#  * a search result older than the round's own window (1-4 hours) was never opened, so an article Google / Bing indexed late was lost for
#    ever: search results of the last SEARCH_HOURS are opened now (0 = the round's own window, the rule before 27 Nov). The pool, the
#    posted check and the same-event check still stop a second offer.
#  * only Manapparai and Srirangam were searched besides the city: every taluk town is asked now (TALUK_TOWNS) - Bing every round
#    (no decode, no 429 seen), Google only TOWN_GOOGLE towns a round, in turn (Google already answers 429 / 503 some rounds).
#  * a link checked once is remembered (state "seen", SEEN_HOURS): a Google link is decoded once, never every round.
SEARCH_HOURS = int(os.environ.get("PICK_SEARCH_HOURS", "24") or 0)
TALUK_TOWNS = ("மணப்பாறை", "ஸ்ரீரங்கம்", "லால்குடி", "முசிறி", "துறையூர்", "திருவெறும்பூர்", "மண்ணச்சநல்லூர்")
TOWN_GOOGLE = int(os.environ.get("PICK_TOWN_GOOGLE", "2") or 0)
GOOGLE_PAUSE = float(os.environ.get("PICK_GOOGLE_PAUSE", "1") or 0)      # seconds before each added Google search (no burst)
DECODE_MAX = int(os.environ.get("PICK_DECODE_MAX", "40") or 0)      # Google links decoded a round (newest first; the rest wait for the next round)
DECODE_FAIL_STOP = 4      # so many Google links in a row not decoded: Google is refusing - the rest waits for the next round
SEEN_HOURS = 60
DROP_LOG_MAX = 40      # dropped links shown in a round's log (each link only the first time it is dropped)
# a "no" that cannot change: such a SEARCH link is not opened again in a later round (a district-page link is still read every round)
STABLE_DROPS = ("politics", "not Trichy district", "other district", "state-wide", "already posted", "same event already posted",
                "published before this window", "shop offer", "not Tamil", "feature", "editorial", "already listed")
# owner 27 Nov: every AI writer was busy / over its quota (10 news lost on 25-26 Nov) - that is not the news's fault: it is offered
# again in a later round, at most WRITER_RETRIES times (a real "no" - duplicate, other district, no text - still stays a "no")
WRITER_BUSY = re.compile(r"all free models failed: no usable answer|no free model answered|bad draft")      # owner 13 Dec: a broken draft (no scenes) is a model failure too
WRITER_RETRIES = int(os.environ.get("PICK_WRITER_RETRIES", "4") or 0)      # owner 12 Dec: 4 (was 2) - 4-6 Dec the writers were down for hours
WRITER_RETRIES_MUST = 8      # owner 13 Dec: MUST-topic news - every round of its 24 hours
_ROUND = {}      # set by cmd_collect for its own candidates() call: {"t_end": the round's time, "seen": the state's link memory}


def log(*a):
    print(datetime.datetime.now(IST).strftime("%H:%M:%S"), *a, flush=True)


def now():
    return datetime.datetime.now(IST)


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"last_end": "", "pool": {}, "rounds": {}}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    rounds = dict(sorted(st.get("rounds", {}).items(), key=lambda kv: round_order(kv[0]))[-20:])      # keep the last 10 days of rounds
    st["rounds"] = rounds
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def pid(url):
    return "C" + hashlib.sha1(url.encode()).hexdigest()[:7]


def when(s):
    try:
        t = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=IST)
    except Exception:
        return None


def first_start(t):
    """very first round: the owner's window boundary before it (06:00 or 16:00, yesterday 16:00 for a morning round)"""
    d = t.date()
    six, four = (datetime.datetime.combine(d, datetime.time(h), IST) for h in (6, 16))
    if t >= four:
        return six
    return four - datetime.timedelta(days=1)


def summary(text, title):
    """the first one or two sentences of the article that add to the headline (max ~220 characters)"""
    t = re.sub(r"\s+", " ", text or "").strip()
    out = ""
    for s in re.split(r"(?<=[.!?])\s+", t):
        if len(s) < 25 or difflib.SequenceMatcher(None, s, title or "").ratio() > 0.8:
            continue
        out = (out + " " + s).strip()
        if len(out) > 140:
            break
    return (out[:217] + "...") if len(out) > 220 else out


def category(title):
    import collect
    k = collect.top_kind(title) or ""
    names = {"power_cut": "மின்தடை", "rain": "மழை / வானிலை", "crime": "குற்றம்", "accident": "விபத்து"}
    if k in names:
        return names[k]
    for w, c in (("குடிநீர்", "குடிநீர்"), ("மாநகராட்சி", "மாநகராட்சி"), ("சாலை", "சாலை"), ("ரயில்", "ரயில்"), ("பேருந்து", "போக்குவரத்து"),
                 ("நீதிமன்ற", "நீதிமன்றம்"), ("கல்லூரி", "கல்வி"), ("பள்ளி", "கல்வி"), ("வேலைவாய்ப்பு", "வேலைவாய்ப்பு"), ("விலை", "விலை"),
                 ("கோயில்", "ஆன்மிகம்"), ("கோவில்", "ஆன்மிகம்")):
        if w in title:
            return c
    return "பொது"


def search_floor(since, t_end=None):
    """the oldest published time of a search result that is still opened: SEARCH_HOURS before the round (never later than the round's own
    start). None = no limit (no window given). Any trouble -> the round's own start, the rule before 27 Nov."""
    try:
        if not since or SEARCH_HOURS <= 0:
            return since
        return min(since, (t_end or now()) - datetime.timedelta(hours=SEARCH_HOURS))
    except Exception:
        return since


def google_towns(t=None):
    """the TOWN_GOOGLE taluk towns Google is asked about in the round at time t - they take turns, so every town is asked every day
    while a round adds only TOWN_GOOGLE Google requests"""
    t = t or now()
    n = len(TALUK_TOWNS)
    k = max(0, min(TOWN_GOOGLE, n))
    start = ((t.hour // 2 + t.toordinal()) * max(1, k)) % n
    return [TALUK_TOWNS[(start + i) % n] for i in range(k)]


def town_searches(t=None):
    """[(town, ask Google too?)] - Bing is asked about every taluk town, Google only about this round's towns"""
    g = set(google_towns(t))
    return [(w, w in g) for w in TALUK_TOWNS]


def search_requests(t=None):
    """the news-search requests one round makes when nothing fails: {'google': n, 'bing': n}"""
    site, other = 4 * 2, len([d for d in OUTLETS if d not in ("dinamalar.com", "dinamani.com") and d not in OPEN_OUTLETS])
    towns = town_searches(t)
    return {"google": site + other + 1 + sum(1 for _, g in towns if g), "bing": site + len(towns)}


def _stamp(t=None):
    return (t or now()).strftime("%Y-%m-%dT%H:%M")


def gkey(it):
    """the memory key of a Google News item (its guid, else its link)"""
    return "G" + hashlib.sha1(str(it.get("key") or it.get("url") or "").encode()).hexdigest()[:10]


def prune_seen(mem, t_end):
    """forget links first seen more than SEEN_HOURS ago"""
    for k, v in list(mem.items()):
        t = when(str(v).split(" ", 1)[0])
        if not t or (t_end - t).total_seconds() > SEEN_HOURS * 3600:
            mem.pop(k, None)
    return mem


def _mem_state(v):
    """a remembered Google link: ('D', 0) = decoded and checked in an earlier round, ('F', n) = not decoded n times, ('', 0) = new"""
    try:
        w = str(v or "").split(" ", 1)[-1] if " " in str(v or "") else ""
        if w == "D":
            return "D", 0
        if w[:1] == "F":
            return "F", int(w[1:] or 0)
    except Exception:
        pass
    return "", 0


def _elsewhere(title):
    """the headline alone already says 'another district / the whole state' (check_article refuses exactly these) - not opened"""
    try:
        return bool(title) and bool(allnews.other_district(title) or allnews.outside_district(title))
    except Exception:
        return False


def short_url(u):
    u = re.sub(r"^https?://(www\.)?", "", str(u or ""))
    return u if len(u) <= 70 else u[:28] + "..." + u[-38:]


def candidates(log_lines, since=None):
    """Dinamalar Trichy district list + Dinamani Trichy edition: article links"""
    items = []
    try:
        items += allnews.from_dinamalar_list()
    except Exception as e:
        log_lines.append(f"Dinamalar list failed: {str(e)[:120]}")
    try:
        cfgs = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
        for cfg in cfgs:
            if any(d in cfg["url"] for d in OUTLETS):      # owner 2 Nov: every Tamil outlet's Trichy page (was Dinamani only)
                try:
                    got = allnews.from_listing(dict(cfg, limit=80))
                    items += got
                    if not got:      # owner 13 Dec: a listing page whose links changed (Dinakaran trichy_ -> trichy-) gave 0 for weeks unseen
                        log_lines.append(f"{cfg.get('name', cfg['url'])}: 0 links (link pattern changed?)")
                except Exception as e:
                    log_lines.append(f"{cfg.get('name', cfg['url'])} list failed: {str(e)[:100]}")
    except Exception as e:
        log_lines.append(f"Dinamani list failed: {str(e)[:120]}")
    try:      # owner 28 Dec: the papers' own news sitemaps (every news of two days, with its headline)
        import sitemaps
        items += sitemaps.items(lambda title, url: allnews.has_place(title) and not allnews.other_district(title), log_lines)
    except Exception as e:
        log_lines.append(f"news sitemaps not read: {str(e)[:100]}")
    t_end = _ROUND.get("t_end") or now()
    floor = search_floor(since, t_end)      # owner 27 Nov: the last SEARCH_HOURS, not only the round's own window

    def fresh(x):
        p = when(x.get("published"))
        return not (floor and p and p < floor)      # older than the search limit: not opened
    # the district list pages show only the latest ~20-40 news: Google / Bing news searches limited to the two papers fill the rest of the window
    both = (allnews.from_google, allnews.from_bing)
    searches = [(q, d, both) for q in ("திருச்சி", "திருச்சிராப்பள்ளி", "மணப்பாறை", "ஸ்ரீரங்கம்") for d in ("dinamalar.com", "dinamani.com")]
    # owner 2 Nov: the other Tamil outlets - one Google search each (a round must stay a few minutes, not half an hour)
    searches += [("திருச்சி", d, (allnews.from_google,)) for d in OUTLETS if d not in ("dinamalar.com", "dinamani.com") and d not in OPEN_OUTLETS]
    for q, dom, fns in searches:
        if True:
            for fn in fns:
                try:
                    got = [x for x in fn(f"{q} site:{dom}") if dom in (x.get("site", "") + x.get("url", "")) and fresh(x)]
                    got.sort(key=lambda x: str(x.get("published") or ""), reverse=True)
                    items += got[:25]      # the newest 25 of a search (each Google link costs a decode)
                except Exception as e:
                    log_lines.append(f"{fn.__name__} {dom} '{q}' failed: {str(e)[:80]}")
                    if fn is allnews.from_google and allnews.from_bing not in fns:      # owner 22 Nov: Google busy (503) - Bing for that paper
                        try:
                            got = [x for x in allnews.from_bing(f"{q} site:{dom}") if dom in (x.get("site", "") + x.get("url", "")) and fresh(x)]
                            items += sorted(got, key=lambda x: str(x.get("published") or ""), reverse=True)[:25]
                        except Exception as e2:
                            log_lines.append(f"from_bing {dom} '{q}' failed too: {str(e2)[:80]}")
    # owner 23 Nov: one open Google News search for the whole district (every outlet), kept only for our trusted Tamil outlets - the
    # district pages miss news (Dinakaran's Trichy page still showed 19 Nov news on 23 Nov) and the new outlets have no district page
    for fn in (allnews.from_google, allnews.from_bing):
        try:
            got = [x for x in fn("திருச்சி") if any(d in (x.get("site", "") + " " + x.get("url", "")) for d in OUTLETS) and fresh(x)]
            items += sorted(got, key=lambda x: str(x.get("published") or ""), reverse=True)[:40]
            log_lines.append(f"open search 'திருச்சி' ({fn.__name__}): {len(got)} links from our outlets")
            break      # Google answered - Bing only when Google is busy
        except Exception as e:
            log_lines.append(f"open search {fn.__name__} 'திருச்சி' failed: {str(e)[:80]}")
    # owner 27 Nov: the taluk towns (Lalgudi, Musiri, Thuraiyur, Thiruverumbur, Manachanallur ... were never searched) - one open search
    # each, kept only for our trusted outlets: Bing for every town, Google for this round's TOWN_GOOGLE towns
    try:
        town_n, asked = 0, []
        for town, use_google in town_searches(t_end):
            for fn in ((allnews.from_google,) if use_google else ()) + (allnews.from_bing,):
                try:
                    if fn is allnews.from_google and GOOGLE_PAUSE > 0:
                        time.sleep(GOOGLE_PAUSE)
                    got = [x for x in fn(town) if any(d in (x.get("site", "") + " " + x.get("url", "")) for d in OUTLETS) and fresh(x)]
                    items += sorted(got, key=lambda x: str(x.get("published") or ""), reverse=True)[:15]
                    town_n += len(got)
                except Exception as e:
                    log_lines.append(f"town search {fn.__name__} '{town}' failed: {str(e)[:80]}")
            asked.append(town + (" (+Google)" if use_google else ""))
        log_lines.append(f"town searches ({', '.join(asked)}): {town_n} links from our outlets")
    except Exception as e:
        log_lines.append(f"town searches not run: {str(e)[:100]}")
    mem = _ROUND.get("seen")
    mem = mem if isinstance(mem, dict) else {}
    stamp = _stamp(t_end)
    direct, goog, n, streak = [], {}, {"known": 0, "elsewhere": 0, "later": 0, "decoded": 0, "failed": 0}, 0
    for it in items:
        if "news.google.com" in it["url"]:
            goog.setdefault(gkey(it), it)
        elif it.get("via") == "bing" and _elsewhere(it.get("title") or ""):
            n["elsewhere"] += 1
        else:
            direct.append(it)

    def first(kv):      # a headline that names a Trichy place first, then the newest
        try:
            place = bool(allnews.has_place(kv[1].get("title") or ""))
        except Exception:
            place = False
        return (not place, -((when(kv[1].get("published")) or t_end).timestamp()))
    for k, it in sorted(goog.items(), key=first):
        kind, fails = _mem_state(mem.get(k))
        if kind == "D" or fails >= 3:      # decoded in an earlier round (checked then), or not decoded 3 times
            n["known"] += 1
            continue
        title = it.get("title") or ""
        if _elsewhere(title):
            mem[k] = stamp + " D"
            n["elsewhere"] += 1
            continue
        if (DECODE_MAX and n["decoded"] + n["failed"] >= DECODE_MAX) or streak >= DECODE_FAIL_STOP:
            n["later"] += 1      # the round's share is used up, or Google refuses its decoder now (each refusal costs ~40 s): next round
            continue
        try:
            u = allnews.resolve(it["url"])
            streak = 0
        except Exception as e:      # owner 27 Nov: said in the log (it was dropped silently) and tried again in the next round
            n["failed"] += 1
            streak += 1
            mem[k] = (str(mem.get(k) or stamp).split(" ", 1)[0]) + f" F{fails + 1}"
            if n["failed"] <= 5:
                log_lines.append(f"google link not decoded (tried again next round): {title[:50]} - {str(e)[:70]}")
            continue
        mem[k] = stamp + " D"
        n["decoded"] += 1
        direct.append(dict(it, url=u))
    if goog or n["elsewhere"]:
        log_lines.append(f"search links: {n['decoded']} Google links decoded, {n['failed']} not decoded, {n['known']} known from an earlier round, "
                         f"{n['later']} left for the next round, {n['elsewhere']} of another district by their headline (not opened)")
    seen, out = set(), []
    for it in direct:
        u = it["url"]
        u = u.split("?")[0].rstrip("/").replace("dinamani.com/amp/story/", "dinamani.com/").replace("://l-www.dinamalar.com", "://www.dinamalar.com")
        if u not in seen and ("dinamalar.com/news" in u or any(d in u for d in OUTLETS if d != "dinamalar.com")):
            seen.add(u)
            out.append(dict(it, url=u))
    return out


def is_posted(url, title, recent):
    import collect
    for r in recent:
        if r.get("source") and r["source"].split("?")[0].rstrip("/") == url:
            return True
        if title and collect._fr().similar(r.get("headline_ta", ""), title, 0.6, r.get("researched")):
            return True
    return False


def own_page_local(url, title):
    """owner 27 Nov: the paper itself filed the article under Trichy (Dinamalar's Trichy district list, Dinamani's Trichy edition) and
    its headline is not state-wide news - then another district named in its first lines ('... of Perambalur district died near
    Siruganur') does not make it another district's news. A state political story on the district page is still refused."""
    try:
        return bool(allnews.trichy_url(url)) and not allnews.statewide(title)
    except Exception:
        return False      # the rule before 27 Nov


def _marks(title, text):
    import samenews
    return samenews.marks(title, text)


def check_article(it, recent):
    """-> (item dict, '') when it is real Trichy district news, else (None, reason)"""
    import collect
    try:
        art = allnews.article_any(it["url"])
    except Exception as e:
        return None, f"could not open ({str(e)[:50]})"
    art["url"] = it["url"]
    title = re.sub(r"\s+", " ", (art.get("title") or "").replace("ுா", "ூ")).strip()
    it["_title"] = title      # owner 27 Nov: a dropped link is logged with its headline
    it["_published"] = art.get("published") or ""
    if not title:
        return None, "no title"
    politics = topicmix.dropped(title, (art.get("text") or "")[:220])      # owner 21 Dec: political news is dropped - nothing is written for it (research_free/topicmix.py)
    if len(collect.body_words(art)) < collect.HEADLINE_ONLY_MIN:
        return None, "only a headline"
    if not collect.tamil_source(art):
        return None, "not Tamil"
    if not (allnews.has_place(title) or allnews.has_place(art["text"][:400]) or allnews.url_district(it["url"]) in allnews.DISTRICT_SLUGS
            or it.get("via") == "dinamalar-list") or not allnews.local_ok(it["url"], title):
        return None, "not Trichy district"
    if allnews.other_district(title):
        return None, "other district"
    if allnews.outside_district(title):      # owner 23 Nov: state-wide news ("11 மாவட்டங்களுக்கு மழை") was picked as ours
        return None, "state-wide / other district"
    # 1 Nov: a Dinamalar page of another district / state section (puducherry, tamil-nadu-news, premium-news ...) is taken only when
    # its headline or first lines name a Trichy-district place ("போதையில் தகராறு 18 பேர்" was Puducherry news)
    if "dinamalar.com" in it["url"] and "district-news-trichirappalli" not in it["url"] \
            and not (allnews.has_place(title) or allnews.has_place(art["text"][:300])):
        return None, "not Trichy district"
    why = collect._body_district(art)      # owner 14 Dec (sibling-district pages passed on a road name / dateline): the article body must name OUR place
    if why:
        return None, why
    if AD.search(title):
        return None, "shop offer / advertisement"
    # owner 3 Nov: the writer's own district check, run here too - a picked story the writer then refuses (another place in its first
    # lines, e.g. a state political story on the district list) left the round short (10 AM round: 4 of 6 written)
    if allnews.written_elsewhere(title, art.get("text") or "") and not own_page_local(it["url"], title):
        return None, "not Trichy district"
    low = collect.low_interest(title, it["url"])
    low = low or reviews.why(title, it["url"], art.get("text"))      # 29 Dec: the article's own first line tells a book review (பக். 270; ரூ. 320)
    if low and ("feature" in low or "editorial" in low):
        return None, low      # recipes, tips, opinion: not news (ceremonies / awards stay - the owner decides)
    if is_posted(it["url"], title, recent):
        return None, "already posted"
    if collect.same_event_filed(dict(art, title=title), recent, days=2) and not collect._fr().toll_update({"title": title}):      # owner 24 Nov: a death-toll update is new news
        return None, "same event already posted"
    pub = art.get("published") or ""
    if politics:      # owner 2 Jan 2027: a district news that Instagram may block in India - the 4 PM mail shows it with a warning
        it["_barred"] = {"url": it["url"], "title": title, "published": pub, "why": "politics", "source": next((v for k, v in OUTLETS.items() if k in it["url"]), "செய்தி")}
        return None, "politics (dropped)"
    n = {"title": title, "snippet": art["text"][:400], "published": pub, "mentions": 1}
    return {"id": pid(it["url"]), "url": it["url"], "title": title, "summary": summary(art["text"], title),
            "source": next((v for k, v in OUTLETS.items() if k in it["url"]), "செய்தி"), "published": pub, "category": category(title),
            "score": collect.score(n), "power_cut": bool(collect._fr().is_power_cut(title)),
            "suicide": legal.suicide_article(title, art.get("text"), it["url"]),      # 29 Dec: judged by the article too, not by the headline only
            "event": _marks(title, art.get("text")),      # owner 2 Jan 2027: one event once (samenews.py)
            "police": legal.police_told(f"{title}. {art.get('text') or ''}")}, ""      # owner 2 Jan 2027: what a suicide news needs to be taken


def merge_same(items):
    """the same news from both papers is listed once (both sources noted)"""
    out = []
    for it in items:
        hit = next((o for o in out if difflib.SequenceMatcher(None, o["title"], it["title"]).ratio() > 0.62), None)
        if hit:
            if it["source"] not in hit["source"]:
                hit["source"] += " + " + it["source"]
            hit.setdefault("alts", []).append(it["url"])
            hit["score"] = max(hit["score"], it["score"]) + 1
        else:
            out.append(it)
    return out


# owner 2 Nov (morning round: a suicide, a 108-year-old's obituary, a temple ceremony were in the automatic 12): the automatic pick takes
# only news people watch. The owner can still tick any of these - a ticked news is always posted.
OBITUARY = re.compile(r"காலமான|மறைவு|இரங்கல்|அஞ்சலி|நினைவு நாள்")
AUTO_SKIP = re.compile(r"தற்கொலை|தூக்கிட்டு|தூக்கில் தொங்கி|தூக்குப்போட்டு|தீக்குளி|விஷம் குடித்து|பூச்சிக்கொல்லி மருந்தை குடித்து|"
                       r"காலமான|மறைவு|இரங்கல்|அஞ்சலி|நினைவு நாள்|suicide", re.I)
# 2 Nov morning list: 'ஆராதனை திருவிழா', 'பொன் விழா, கருத்தரங்கம்', 'டிரெஸ் பர்ச்சேசில் ... வாங்கலாம்!', 'ஷாப்பிங் திருவிழா', 'மாடித்தோட்டம்'
AUTO_SHOP = re.compile(r"ஷாப்பிங்|பர்ச்சேஸ்|வாங்கலாம்|மாடித்தோட்ட")
AUTO_LOW = re.compile(r"ஆராதனை|குருபூஜை|பொன் விழா|வெள்ளி விழா|வைர விழா|கருத்தரங்க|ஷாப்பிங்|பர்ச்சேஸ்|வாங்கலாம்|மாடித்தோட்ட")


# owner 24 Nov ("சேலம் கலெக்டர் ஆபீசில் பெண், முதியவர் தீக்குளிக்க முயற்சி" was held as a suicide news): an ATTEMPT where nobody died - mostly a
# protest at the collector's office - is posted automatically; a death (suicide / obituary) still needs the owner's tick
ATTEMPT_PROTEST = re.compile(r"(தீக்குளி(க்க|ப்பு)?|தற்கொலை(க்கு)?)\s*முயற்சி|தீக்குளிக்க\s*முயன்ற")
DEATH_WORDS = re.compile(r"உயிரிழ|பலி|சாவு|மரணம்|இறந்த|காலமான|மறைவு")


def auto_ok(it):
    """'' = may be picked automatically, else why not"""
    t = it.get("title") or ""
    if topicmix.dropped(t):      # owner 21 Dec
        return "politics - dropped"
    if OBITUARY.search(t):
        return "obituary - only when the owner ticks it"
    attempt = ATTEMPT_PROTEST.search(t) and not DEATH_WORDS.search(t)      # owner 24 Nov: an attempt (nobody died) is news
    if (AUTO_SKIP.search(t) and not attempt) or it.get("suicide") or legal.suicide_article(t, it.get("summary"), it.get("url")):
        # owner 2 Jan 2027: a suicide news is taken when the article itself says that the police have a case, were informed or inquire (before: never)
        if not (it["police"] if "police" in it else legal.police_told(f"{t}. {it.get('summary') or ''}")):
            return "suicide - the article tells nothing of the police"
    if AUTO_LOW.search(t) and (AUTO_SHOP.search(t) or news_rate(it) is None):      # owner 2 Jan 2027: a ceremony has its score from the views; a shop's offer is no news
        return "ceremony / shopping feature - only when the owner ticks it"
    try:
        import collect
        return collect.low_interest(t, it.get("url") or "")
    except Exception:
        return ""


def day_slots_left(t):
    """owner 21 Dec (topic mix): the places still to fill today from this round on, this round included (the PICK_ROUND_TOP counts of the
    round times at or after this round's own time)"""
    try:
        slots = sorted((int(h), int(n)) for h, n in (x.split("=") for x in ROUND_TOP.split(",") if x.strip()))
        hit = [h for h, n in slots if h <= t.hour]
        cur = hit[-1] if hit else slots[-1][0]
        return sum(n for h, n in slots if h >= cur)
    except Exception:
        return None


def round_top(t):
    """the round's count (minimum) for the round run at time t: the slot whose hour is the latest one <= t's hour (a late run keeps its slot)"""
    try:
        slots = sorted((int(h), int(n)) for h, n in (x.split("=") for x in ROUND_TOP.split(",") if x.strip()))
    except Exception:
        slots = []
    if not slots:
        return AUTO_TOP
    hit = [n for h, n in slots if h <= t.hour]
    return hit[-1] if hit else slots[-1][1]


CATCHUP_MAX = int(os.environ.get("PICK_CATCHUP_MAX", "12" if _poster_day() else "9"))      # owner 16 Nov: a late round writes the skipped round's count too


def window_top(t_start, t_end):
    """owner 16 Nov: the count of EVERY round time inside (t_start, t_end] - GitHub sometimes skips a scheduled round (15 Nov 21:00),
    then the next round writes both counts. No round time inside (a second run in the same round): the round's own count."""
    try:
        slots = sorted((int(h), int(n)) for h, n in (x.split("=") for x in ROUND_TOP.split(",") if x.strip()))
        if not slots or not t_start or t_end <= t_start or (t_end - t_start).total_seconds() > 30 * 3600:
            return round_top(t_end)
        total, day = 0, t_start.replace(hour=0, minute=0, second=0, microsecond=0)
        while day <= t_end:
            for h, n in slots:
                s = day.replace(hour=h)
                if t_start < s <= t_end:
                    total += n
            day += datetime.timedelta(days=1)
        return min(CATCHUP_MAX, total) if total else round_top(t_end)
    except Exception:
        return round_top(t_end)


def news_rate(it):
    """owner 2 Jan 2027: the news score (research_free/typescore.py) {"kind", "name", "type", "head", "score", "order"}, None while it is off or not ready"""
    try:
        import typescore
        return typescore.rate(it.get("title"), it.get("summary") or "")
    except Exception:
        return None


def below_bar(it):
    """True when this news has fewer points than the page's bar: it is not written, the 4 PM mail shows it"""
    import typescore
    r = news_rate(it)
    return bool(r and not it.get("power_cut") and r["score"] < typescore.bar())


def last_round(at):
    """the last round of the day (20:15): nothing better comes any more"""
    try:
        return at.astimezone(IST).hour >= max(int(x.split("=")[0]) for x in ROUND_TOP.split(",") if x.strip())
    except Exception:
        return False


def one_event_once(items, st, at):
    """owner 2 Jan 2027 (Salem posted two events twice on 1 and 2 January): (the news without a second report of an event, [(news, why)] left out): against what was posted,
    written or picked in the last two days and against the better news of this round"""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
        import post
        import samenews
        told = samenews.posted(post.POSTED_DIR, post.PAGE, at)
        now_ids, pool = {x["id"] for x in items}, st.get("pool", {})
        for r in (st.get("rounds") or {}).values():
            d = (r or {}).get("decided") or {}
            for i in d.get("ids") or []:
                if i in pool and i not in now_ids and not pool[i].get("refused"):
                    told.append((pool[i]["title"][:40], {"t": pool[i]["title"], "e": pool[i].get("event") or {}}, when(d.get("at"))))
        try:      # owner 2 Jan 2027 (Salem RN-1240 = RN-1235): also what is written and still waits in the queue
            import willpost
            told += [(i, samenews.event(x.get("headline_ta"), x.get("reel_script"), x.get("source")), post.filed_at(x) or at) for i, x in willpost.waiting(post, recent_rows(), at.date())
                     if not willpost.CUT.search(str(x.get("headline_ta")))]
        except Exception as e:
            log("the queue was not compared:", str(e)[:120])
        return samenews.once(items, told, at)
    except Exception as e:
        log("same-event check not applied:", str(e)[:120])
        return items, []


def note_reasons(items, rest_why="places"):
    """why each news of the round was not taken, for the 4 PM mail (items = [(news, why)]); never raises"""
    try:
        import typescore
        typescore.note([{"url": x.get("url"), "title": x.get("title"), "summary": x.get("summary"), "why": why} for x, why in items])
    except Exception as e:
        log("reasons not saved:", str(e)[:120])


def reach_score(it, at):
    """the round's order: the news' own score + this page's insight weight for its topic (x3) - a little for every 4 hours of age"""
    import learned
    w, t, how = learned.reach_weight(it.get("title", ""))
    pt = when(it.get("published")) or when(it.get("listed_at"))
    age = max(0.0, (at - pt).total_seconds() / 3600) if pt else 0.0
    r = news_rate(it)
    if r:      # owner 2 Jan 2027: the score of its news type on this page + its headline (typescore.py), a little less for every 4 hours of age
        return r["order"] - min(7.5, 1.25 * int(age // 4)), r["kind"], w, f"type {r['type']} headline {r['head']:+d} = {r['score']}"
    base = float(it.get("score", 0)) + 3 * w - min(3.0, 0.5 * int(age // 4))
    base += 3 * learned.mix_adj(t)      # owner 21 Dec (topic mix): crime / accident / civic / weather up, the weak topics down - the order inside a round only (not the extra-news test)
    try:      # owner 11 Dec (Kovai Minnal's engine): + what THIS page's viewers watched (topic, area, headline words), x3 like the topic weight
        e, why = learned.pick_score(it.get("title", ""))
    except Exception as ex:
        e, why = None, f"engine error {str(ex)[:40]}"
    if e is not None:      # owner 22 Dec (backtest on all 7 pages: 8 x engine + 0.5 x keyword ranks real views better): the learned score
        import collect      # leads; the keyword score only breaks ties; the topic weight is already inside the engine
        ew, kw_w = collect.pick_weights()
        base = kw_w * float(it.get("score", 0)) + ew * e + 3 * learned.mix_adj(t) - min(3.0, 0.5 * int(age // 4))
        how = f"{how}; engine {e:+.2f} x{ew:g} ({why})"
    return base, t, w, how


def reach_rank(items, at):
    """power cuts first (always written), then by reach_score"""
    sc = {}
    for x in items:
        try:
            sc[x["id"]] = reach_score(x, at)
        except Exception:
            sc[x["id"]] = (float(x.get("score", 0)), "?", 0.0, "-")
    return sorted(items, key=lambda x: (not x.get("power_cut"), -sc[x["id"]][0], str(x.get("published", "")))), sc


def rank(items):
    return sorted(items, key=lambda x: (not x.get("power_cut"), -x.get("score", 0), str(x.get("published", ""))), reverse=False)


def bridge_get(action, **kw):
    import collect
    return collect.bridge(action, **kw)


def bridge_post(action, payload):
    import requests
    from pathlib import Path as _Here      # noqa: E402
    from sys import path as _path      # noqa: E402
    _path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
    import safeerr      # noqa: E402,F401 - errors without the token (public logs)
    r = requests.post(os.environ["BRIDGE_URL"], params={"key": os.environ["BRIDGE_KEY"]},
                      data=json.dumps({"action": action, **payload}, ensure_ascii=False).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, timeout=120)
    r.raise_for_status()
    d = r.json()
    if not d.get("ok"):
        raise RuntimeError(f"bridge {action}: {d.get('error')}")
    return d


def recent_rows():
    rr = bridge_get("recent")
    if not rr.get("ok"):
        raise RuntimeError(f"bridge recent: {rr}")
    return rr["rows"]


def cmd_collect():
    st = load_state()
    t_end = now()
    t_start = when(st.get("last_end")) or first_start(t_end)
    rid = t_end.strftime("%Y-%m-%d_%H")      # owner 2 Nov: 3 rounds a day (06 / 10 / 19); a late round keeps its own name
    log(f"round {rid}: news published {t_start:%d %b %H:%M} -> {t_end:%d %b %H:%M} (" + ", ".join(OUTLETS.values()) + " - Trichy)")
    floor = search_floor(t_start, t_end)
    if floor and floor < t_start:      # owner 27 Nov: said openly - the list can hold news published before this round's own window
        log(f"   + news published since {floor:%d %b %H:%M} that no earlier round found (listed / indexed late) - never one already listed or posted")
    try:      # owner 2 Nov: this round's order follows the insights read a moment ago
        import learned
        d_ = learned.load()
        log(f"insights {d_.get('updated', '?')} ({d_.get('posts_measured', 0)} reels): topic weights {d_.get('topic_weight')}; best openings {(d_.get('top_openings') or [])[:2]}")
    except Exception as e:
        log("insights not loaded:", str(e)[:80])
    recent = recent_rows()
    lines = []
    mem = st.get("seen")
    mem = st.setdefault("seen", {}) if not isinstance(mem, dict) else mem
    try:
        prune_seen(mem, t_end)
    except Exception as e:
        log("link memory not cleaned:", str(e)[:80])
    _ROUND.update(t_end=t_end, seen=mem)
    try:
        cands = candidates(lines, t_start)
    finally:
        _ROUND.clear()
    retry = st.setdefault("retry", {})      # owner 2 Nov (review): links that could not be opened are tried again (max 24 h)
    have = {c["url"] for c in cands}
    for u, r_ in list(retry.items()):
        if (t_end - (when(r_.get("first")) or t_end)).total_seconds() > LEFT_HOURS * 3600:
            retry.pop(u)
        elif u not in have:
            cands.append(dict(r_.get("it") or {"url": u}, _retry=True))
    for c in cands:      # owner 2 Nov (review): still in the paper's list - a retry all the same (its window check is relaxed)
        if c["url"] in retry:
            c["_retry"] = True
    for l in lines:
        log(l)
    log(f"{len(cands)} links on the two papers' Trichy pages")
    pool = st.setdefault("pool", {})
    try:
        power_done = set(json.loads((HERE / "archive" / "powercut_state.json").read_text(encoding="utf-8")).get("done", {}))
    except Exception:
        power_done = set()
    new, reasons, drops, stamp, barred = [], {}, [], _stamp(t_end), []
    listed = {re.sub(r"\s+", " ", str(v.get("title") or "")).strip() for v in pool.values()} - {""}

    def note(it, why):
        """the first time a link is dropped it is shown in the log (headline + reason) and remembered"""
        try:
            k = pid(it["url"])
            if k not in mem:
                when_ = f" [{str(it.get('_published') or '')[:16]}]" if why.startswith("published before") else ""
                drops.append(f"   drop [{why[:45]}]{when_} {str(it.get('_title') or it.get('title') or '')[:60]} | {short_url(it['url'])}")
            mem[k] = f"{str(mem.get(k) or stamp).split(' ', 1)[0]} {why[:40]}"      # the first day it was seen + the latest reason
        except Exception:
            pass
    for it in cands:
        if pid(it["url"]) in pool:      # listed in an earlier round: it comes back only as a leftover (below)
            continue
        if pid_forms(it["url"]) & set(pool):      # owner 27 Nov: the same article under its other address (amp / l-www) is not a new news
            continue
        if it.get("via") in ("google", "bing") and not it.get("_retry") \
                and str(mem.get(pid(it["url"])) or "").split(" ", 1)[-1].startswith(STABLE_DROPS):
            # owner 27 Nov: a search link refused in an earlier round for a reason that cannot change is not opened again
            reasons["checked in an earlier round"] = reasons.get("checked in an earlier round", 0) + 1
            continue
        if pid(it["url"]) in power_done:      # owner 1 Nov: a power cut is posted at once by powercut.py - not asked again
            reasons["power cut - posted automatically"] = reasons.get("power cut - posted automatically", 0) + 1
            continue
        item, why = check_article(it, recent)
        if why.startswith("could not open"):
            retry.setdefault(it["url"], {"it": {k: v for k, v in it.items() if not k.startswith("_")}, "first": t_end.isoformat()})
        else:
            retry.pop(it["url"], None)
        if not item:
            reasons[why] = reasons.get(why, 0) + 1
            if it.get("_barred"):
                barred.append(it["_barred"])
            note(it, why)
            continue
        if re.sub(r"\s+", " ", str(item.get("title") or "")).strip() in listed and not item.get("power_cut"):
            # owner 27 Nov: the same headline is already in the pool under another link - not a new news
            reasons["already listed in an earlier round"] = reasons.get("already listed in an earlier round", 0) + 1
            note(it, "already listed in an earlier round")
            continue
        pt = when(item["published"])
        if pt and pt < t_start and not (it.get("_retry") and (t_end - pt).total_seconds() < LEFT_HOURS * 3600):
            # owner 24 Nov (Tiruppur 0 news, Trichy 2): Dinamalar dates an article at its PRINT time (night) but lists it on its website hours
            # later - so it was always "before this window" and never offered. A link never offered before (not in the pool, not posted)
            # from the last LEFT_HOURS is offered now, once.
            if (t_end - pt).total_seconds() < LEFT_HOURS * 3600:
                item["late_listed"] = True
            else:
                reasons["published before this window"] = reasons.get("published before this window", 0) + 1
                note(it, "published before this window")
                continue
        if pt and pt > t_end + datetime.timedelta(minutes=5):
            continue
        if SAME_DAY and not same_day(pt, t_end) and not item.get("power_cut"):      # owner 22 Nov: yesterday's news is never posted today (a power-cut notice still is)
            reasons["published before today"] = reasons.get("published before today", 0) + 1
            continue
        new.append(item)
    log("skipped: " + ", ".join(f"{k}={v}" for k, v in sorted(reasons.items(), key=lambda x: -x[1])))
    for l in drops[:DROP_LOG_MAX]:      # owner 27 Nov: WHICH links were dropped and why (only the first time; the counts above are every link)
        log(l)
    if len(drops) > DROP_LOG_MAX:
        log(f"   (+ {len(drops) - DROP_LOG_MAX} more dropped links not shown)")
    new = merge_same(new)
    # leftovers: listed before, never posted, less than 24 hours old
    left = []
    for k, it in list(pool.items()):
        pt = when(it.get("published")) or when(it.get("listed_at"))
        if it.get("posted") or it.get("written") or (pt and (t_end - pt).total_seconds() > LEFT_HOURS * 3600) \
                or (SAME_DAY and not it.get("power_cut") and not same_day(pt, t_end)):      # owner 22 Nov: a leftover from yesterday is dropped
            pool.pop(k)
            continue
        if is_posted(it["url"], it["title"], recent):
            pool.pop(k)
            continue
        if topicmix.dropped(it.get("title") or ""):      # owner 21 Dec: a political story listed before is dropped too
            pool.pop(k)
            continue
        # 1 Nov: a story listed before a filter existed (Puducherry news) must not come back as a leftover
        if allnews.other_district(it["title"]) or ("dinamalar.com" in it["url"] and "district-news-trichirappalli" not in it["url"]
                                                  and not (allnews.has_place(it["title"]) or allnews.has_place(it.get("summary", "")[:300]))):
            pool.pop(k)
            continue
        if str(it.get("refused") or "").startswith("not written: the day's maximum") and \
                (when(it.get("picked_at")) or t_end).astimezone(IST).date() < t_end.astimezone(IST).date():
            # owner 23 Nov: held back only by YESTERDAY's maximum - today it is a pending news again (yesterday's pending news is posted)
            it.pop("refused", None)
            it.pop("picked_at", None)
            log(f"held back by yesterday's daily maximum - offered again today: {it.get('title', '')[:60]}")
        if writer_retry(it):      # owner 27 Nov: every AI writer failed - not the news's fault, it is a pending news again
            log(f"every AI writer failed last time - offered again (try {it['writer_retries']} of {WRITER_RETRIES}): {it.get('title', '')[:60]}")
        if it.get("refused"):
            continue      # owner 4 Nov: the writer said no (e.g. duplicate after write) - kept in the pool so it is not "new" again
        pk = when(it.get("picked_at"))
        if pk and (t_end - pk).total_seconds() < 3 * 3600:
            continue      # picked a moment ago: still being written
        if pk:
            log(f"picked but never written - offered again: {it['title'][:60]}")
        left.append(dict(it, leftover=True))
    new = rank(new)
    left = rank(left)
    for it in new:
        pool[it["id"]] = dict(it, listed_at=t_end.isoformat())
    items = new + left
    import daylist, sitemaps
    barred += [dict(x, why="politics") for x in sitemaps.DROPPED if topicmix.dropped(x.get("title"))]
    daylist.add(new + barred)      # owner 31 Dec: the 4 PM mail lists what was found and not posted
    note_reasons([(x, x.get("why") or "") for x in new + barred])      # owner 2 Jan 2027: with its type, its score and why it was not posted
    log(f"list: {len(new)} new + {len(left)} earlier news not posted yet")
    late = [x for x in new if x.get("late_listed")]
    for i, it in enumerate(items, 1):
        pt_ = when(it.get("published"))
        found_late = f" (published {pt_:%d %b %H:%M}, found only now)" if it.get("late_listed") and not it.get("leftover") and pt_ else ""
        log(f"  {i:2}. [{it['category']}] {it['title'][:70]} ({it['source']}){' (earlier)' if it.get('leftover') else ''}{found_late}")
    deadline = t_end + datetime.timedelta(minutes=WAIT_MIN)
    st["rounds"][rid] = {"window": [t_start.isoformat(), t_end.isoformat()], "ids": [x["id"] for x in items], "sent": False,
                         "deadline": deadline.isoformat(), "decided": None, "written": []}
    if not DRY and items and not EMAIL:
        log(f"automatic pick (owner 2 Nov): no e-mail - the top {AUTO_TOP} are written at once")
    elif not DRY and items:
        try:
            bridge_post("pickList", {"round": rid, "deadline": deadline.strftime("%I:%M %p").lstrip("0"), "auto_top": AUTO_TOP,
                                     "window": f"{t_start:%d %b %I:%M %p} – {t_end:%d %b %I:%M %p}"
                                               + (f" (+ {len(late)} published earlier, found only now)" if late else ""),
                                     "items": [{k: x.get(k, "") for k in ("id", "title", "summary", "source", "published", "category", "url")}
                                               | {"leftover": bool(x.get("leftover"))} for x in items]})
            st["rounds"][rid]["sent"] = True
            log("list e-mailed with the check-box page")
        except Exception as e:      # the Apps Script was not updated yet / did not answer: the top 8 are posted without waiting
            log("COULD NOT E-MAIL THE LIST (update + redeploy apps_script/Code.gs):", str(e)[:200])
            if os.environ.get("PICK_REQUIRE_EMAIL") == "1":      # a round started by hand: stop, post nothing, the window stays open
                raise SystemExit("the list could not be e-mailed - nothing posted; the next round collects this window again")
    elif not items:
        log("no news in this window - no e-mail")
    st["last_end"] = t_end.isoformat()      # the next round starts here (also when this round found nothing)
    if DRY:
        log("DRY RUN: list shown only - no e-mail, the round is not saved")
    else:
        save_state(st)
    print(f"ROUND={rid}")
    return rid


def writer_retry(it):
    """owner 27 Nov: a pool news the writer refused ONLY because every AI model failed (busy / quota) is released for another try -
    at most WRITER_RETRIES times. True when it was released (its 'refused' mark and pick time are taken off)."""
    try:
        n = int(it.get("writer_retries") or 0)
        try:      # owner 13 Dec: a MUST-topic news (most views on this page) is tried in every round while it is fresh (7 lost on Coimbatore in a week)
            import learned
            most = WRITER_RETRIES_MUST if learned.is_must(it.get("title") or "") else WRITER_RETRIES
        except Exception:
            most = WRITER_RETRIES
        if not WRITER_BUSY.search(str(it.get("refused") or "")) or n >= most:
            return False
        it["writer_retries"] = n + 1
        it.pop("refused", None)
        it.pop("picked_at", None)
        return True
    except Exception:
        return False


def round_order(rid):
    """'2026-11-01_morning' < '2026-11-01_evening' < '2026-11-02_morning' (1 Nov: sorted as text, 'evening' came BEFORE 'morning' -
    the 4 PM round decided on the morning round's ticks and posted nothing)"""
    day, _, part = str(rid).partition("_")
    hour = {"morning": 6, "evening": 16}.get(part, int(part) if part.isdigit() else 99)
    return day, hour, part


def current_round(st):
    rs = sorted(st.get("rounds", {}).items(), key=lambda kv: round_order(kv[0]))
    return rs[-1] if rs else (None, None)


RESERVE_N = int(os.environ.get("PICK_RESERVE", "3"))      # owner 21 Dec: the next-ranked news that stand in when a picked news is refused after it was written


def write_urls(urls, reserve=()):
    """the picked links (pick_urls.txt) and, behind them, the reserve (pick_reserve.txt): the writer takes a reserve news only when a
    picked one was refused after writing (duplicate after write, another district, writer failed) - 9-21 Dec that lost 2-4 of a page's
    ~20 news a day, each round had 7-9 more eligible news waiting in its list"""
    URLS.parent.mkdir(parents=True, exist_ok=True)
    URLS.write_text("\n".join(urls), encoding="utf-8")
    URLS.with_name("pick_reserve.txt").write_text("\n".join(u for u in reserve if u not in urls), encoding="utf-8")
    print("PICK_URLS=" + " ".join(urls))


def _is_crime(pool, i):
    import dayplan
    return i in pool and dayplan.is_crime(pool[i].get("title"))


def _topics_of(pool, ids):
    """owner 21 Dec (topic mix): {id: topic} of the news a round chose - the next rounds of the day count them (topicmix.day_topics_from_rounds)"""
    try:
        import learned
        return {i: learned.topic(pool[i].get("title") or "") for i in ids if i in pool}
    except Exception:
        return {}


def cmd_decide():
    st = load_state()
    rid, rnd = current_round(st)
    if not rid or not rnd.get("ids"):
        log("no list this round - nothing to post")
        return write_urls([])
    pool = st.get("pool", {})
    deadline = when(rnd["deadline"])
    chosen, how = None, ""
    while rnd.get("sent"):      # no e-mail went out: no one can tick - the top 8 at once
        try:
            s = bridge_get("pickStatus", round=rid)
            if s.get("ok") and s.get("submitted"):
                chosen, how = [i for i in s.get("ids", []) if i in pool], f"owner ticked {len(s.get('ids', []))} at {s.get('at')}"
                break
        except Exception as e:
            log("status check failed (tried again):", str(e)[:120])
        if DRY or now() >= deadline:
            break
        time.sleep(60)
    reserve_ids = []
    if chosen is None and INSIGHT_RANK:
        at = when((rnd.get("window") or ["", ""])[1]) or now()
        top = window_top(when((rnd.get("window") or ["", ""])[0]), at)      # owner 16 Nov: + the count of a skipped round
        if top != round_top(at):
            log(f"a round time was skipped by GitHub since the last round - this round writes {top} (its own {round_top(at)} + the skipped round's)")
        items, sc = reach_rank([dict(pool[i], leftover=bool(pool[i].get("listed_at") and when(pool[i]["listed_at"])
                                                            and when(pool[i]["listed_at"]) < at - datetime.timedelta(minutes=30)))
                                for i in rnd["ids"] if i in pool], at)
        left_out = [(x["title"], auto_ok(x)) for x in items if auto_ok(x)]
        reasons_ = [(x, auto_ok(x)) for x in items if auto_ok(x)]
        items = [x for x in items if not auto_ok(x)]
        for t_, why_ in left_out:
            log(f"   not picked automatically ({why_}): {t_[:70]}")
        import typescore
        scored = typescore.on()      # owner 2 Jan 2027: the score per news type decides alone: no crime limit, no topic shares, no must topics
        low_ = []
        if scored:
            low_ = [x for x in items if below_bar(x)]
            for x in low_:
                log(f"   below the bar {typescore.bar()} ({sc[x['id']][3]}): {x['title'][:70]}")
            if not last_round(at):      # owner 2 Jan 2027: 15 news a day - the places that are free in the last round go to the next best ones
                reasons_ += [(x, "bar") for x in low_]
                items = [x for x in items if x not in low_]
        if SAME_DAY:      # owner 22 Nov: only today's news (a list made before midnight is not written after it)
            old_ = [x for x in items if not x.get("power_cut") and not same_day(when(x.get("published")), at)]
            for x in old_:
                log(f"   not picked (published before today): {x['title'][:70]}")
            items = [x for x in items if x not in old_]
        power = [x for x in items if x.get("power_cut")]      # a power cut is always written, on top of the round's count
        rest = [x for x in items if not x.get("power_cut")]
        rest, twice_ = one_event_once(rest, st, at)
        for x, why_ in twice_:
            log(f"   not picked ({why_[:90]}): {x['title'][:60]}")
        reasons_ += [(x, "twice") for x, _ in twice_]
        items = power + rest
        import dayplan      # owner 31 Dec: 15 posts a day, at most 3 crime news - the rounds share the day
        plan = dayplan.plan()
        if plan:
            n_, c_ = dayplan.today(st.get("rounds"), at.astimezone(IST).strftime("%Y-%m-%d"))
            try:      # owner 31 Dec, night: posted today + ready and waiting, so a news that is written is out at once
                used_ = dayplan.taken(bridge_get("queue").get("rows", []), "trichy", at.astimezone(IST))
                if used_ is not None:      # owner 2 Jan 2027: a news that still waits for its pictures is not in the queue, but it has its place today (Namakkal wrote 3 too many)
                    used_ += dayplan.no_pictures_yet(bridge_get("autoPending").get("rows", []), now=at.astimezone(IST))
            except Exception as e:
                log("day plan: the queue was not readable:", str(e)[:120])
                used_ = None
            used_ = n_ if used_ is None else used_
            room_ = dayplan.places(plan, at.astimezone(IST).hour, used_)
            top = room_ if scored else min(top, room_)      # owner 2 Jan 2027: what an earlier round could not fill with good news is filled by a later one
            rest, held_ = dayplan.hold_crime(rest, dayplan.crime_left(plan, c_))
            log(f"day plan: {n_} news written today ({c_} crime), {used_} of the day's places used - this round writes {top}" + (f"; {len(held_)} crime news over the day's limit wait" if held_ else ""))
        try:      # owner 21 Dec (topic mix, research_free/topicmix.py): this round's places go to crime / accident / civic / weather first, the weak topics keep a minimum
            import learned as _lt
            if scored:
                raise StopIteration
            rest, _why = topicmix.arrange(rest, top, topicmix.day_topics_from_rounds(st.get("rounds"), at.astimezone(IST).strftime("%Y-%m-%d")),
                                          lambda x: _lt.topic(x.get("title") or ""), lambda x: when(x.get("published")), day_slots_left(at))
            for x_, w_ in zip(rest[:top], _why):
                log(f"   topic mix: {w_} | {x_['title'][:60]}")
        except StopIteration:
            pass
        except Exception as e:
            log("topic mix not applied:", str(e)[:120])
        extra = [x for x in rest[top:] if sc[x["id"]][2] >= EXTRA_WEIGHT][:EXTRA_MAX]      # more news people watch, beyond the count
        try:      # owner 13 Dec: every news of a MUST topic (most views on this page) is written this round, on top of the count - no leftovers
            import learned
            must = [] if scored else [x for x in rest[top:] if x not in extra and learned.is_must(x.get("title") or "")]
        except Exception as e:
            log("must topics not read:", str(e)[:120])
            must = []
        if plan:
            extra, picked_ = [], dayplan.with_must(rest, top, must)
            must = [x for x in picked_ if x in must]
            pick_ = power + picked_
        elif PICK_ALL:      # owner 22 Nov: every news of today is written (15-35 a day); the writer stops at DAILY_CAP
            extra = []
            pick_ = power + rest
        else:
            pick_ = power + rest[:top] + extra + must
        pick_ids = {x["id"] for x in pick_}
        reserve_ids = [x["id"] for x in rest if x["id"] not in pick_ids and (x not in low_ or last_round(at))][:RESERVE_N]      # owner 21 Dec: stands in for a picked news the writer refuses
        log(f"round {rid} (at least {top}, up to {EXTRA_MAX} more of well-watched topics): {len(items)} news to choose from ({sum(1 for x in items if x.get('leftover'))} from earlier rounds), "
            f"ranked by this page's insights")
        for i, x in enumerate(items, 1):
            s_, t_, w_, how_ = sc[x["id"]]
            log(f"  {'EXTRA' if x in extra else ('MUST ' if x in must else ('PICK ' if x in pick_ else '     '))} {i:2}. {s_:5.1f} [{t_} {w_:+.2f} {how_}]{' (earlier)' if x.get('leftover') else ''} {x['title'][:60]}")
        chosen = [x["id"] for x in pick_]
        assert len(pick_ids) == len(chosen)
        note_reasons(reasons_ + [(x, "bar" if x in low_ else "places") for x in rest if x["id"] not in pick_ids] + [(x, "") for x in pick_])
        how = (f"automatic: top {top} of {len(items)} by {'score' if scored else 'insights'}" + (f" + {len(extra)} more well-watched" if extra else "")
               + (f" + {len(must)} of a must topic" if must else "") + (f" + {len(power)} power cut" if power else ""))
    if chosen is None:
        items = rank([pool[i] for i in rnd["ids"] if i in pool])
        left_out = [(x["title"], auto_ok(x)) for x in items if auto_ok(x)]
        items = [x for x in items if not auto_ok(x)]
        for t_, why_ in left_out:
            log(f"   not picked automatically ({why_}): {t_[:70]}")
        chosen, how = [x["id"] for x in items[:AUTO_TOP]], f"no submit by {deadline:%I:%M %p} - automatic top {AUTO_TOP}"
        if not DRY:
            try:
                bridge_post("pickAuto", {"round": rid, "ids": chosen})
            except Exception as e:
                log("could not mark the automatic pick on the page:", str(e)[:120])
    log(f"decided: {how} -> {len(chosen)} news to write and post")
    rnd["decided"] = {"how": how, "ids": chosen, "topics": _topics_of(pool, chosen), "at": now().isoformat(),
                      "crime": sum(1 for i in chosen if _is_crime(pool, i))}
    rnd["written"] = sorted(set(rnd.get("written", [])) | set(chosen))
    for i in chosen:
        if i in pool:
            pool[i]["picked_at"] = now().isoformat()      # owner 2 Nov (review): 'written' only once it is really in the Sheet
    save_state(st)
    return write_urls([pool[i]["url"] for i in chosen if i in pool], [pool[i]["url"] for i in reserve_ids if i in pool])


def cmd_late():
    """news the owner ticked after the decision (late submit or a second submit) and not written yet"""
    st = load_state()
    rid, rnd = current_round(st)
    if not rid:
        return write_urls([])
    pool = st.get("pool", {})
    try:
        s = bridge_get("pickStatus", round=rid)
    except Exception as e:
        log("status check failed:", str(e)[:120])
        return write_urls([])
    extra = [i for i in (s.get("ids") or []) if i in pool and i not in rnd.get("written", [])] if s.get("submitted") else []
    if extra:
        log(f"owner ticked {len(extra)} more news after the decision - written now")
        rnd["written"] = sorted(set(rnd.get("written", [])) | set(extra))
        for i in extra:
            pool[i]["picked_at"] = now().isoformat()
        save_state(st)
    return write_urls([pool[i]["url"] for i in extra])


def pid_forms(url):
    """the ids a story's link can have (Dinamalar l-www / www, Dinamani amp) - the same rule as poster/post.py owner_picked()"""
    u = str(url or "").strip()
    forms = {u, u.replace("://www.dinamalar", "://l-www.dinamalar"), u.replace("://l-www.dinamalar", "://www.dinamalar"),
             u.replace("/amp/story/", "/"), u.rstrip("/")}
    return {pid(x) for x in forms if x}


def _never_posted(row):
    """owner 2 Nov (pick run 41436128396): a picked news that post.py will never post - held for a wrong fact / no town, stale,
    a duplicate - is 'skipped', not 'still waiting' (it stayed 'Queued' and turned every round red). The same rule as post.py."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
        import post
        why = post.skip_reason(row) or ""
        if not why:      # owner 11 Nov: the same news is already on Instagram (posted from another row) - the post job skips it for ever
            d = post._ig_dup_for_check(row, "trichy")
            why = f"already on Instagram ({d})" if d else ""
        return why
    except Exception as e:
        log("verify: posting rule not checked:", str(e)[:120])
        return ""


def _waits(row):
    """owner 13 Nov: written and waiting for its posting start time (08:00 / 12:00 / 18:00) - not missing, it posts when that start comes"""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
        import post
        why = post.prime_wait(row)
        if why:
            return why
        # owner 11 Dec (Salem pick run 48816708951 red: RN-701 waited because the page's 30 news of the day were out) - the daily cap
        # is a wait on purpose, the same rule post.py's planner uses
        if not post.is_priority_news(row) and post.news_today("trichy") >= post.SOFT_CAP:
            return f"the page's {post.SOFT_CAP} news of today are out (daily cap) - it posts when the cap allows"
        return ""
    except Exception as e:
        log("verify: posting start not checked:", str(e)[:120])
        return ""


QUEUE_GRACE_H = float(os.environ.get("VERIFY_QUEUE_GRACE_H", "6") or 6)


def _in_queue(rnd, row, at=None):
    """owner 12 Dec (audit): written, ready ('Queued') and waiting its turn behind the posting pace (one post every ~26 min) - posted in turn,
    not missing, while the round is less than QUEUE_GRACE_H hours old. Older than that it is NOT POSTED (a real stuck news)."""
    if str(row.get("post_status") or "").strip().lower() != "queued":
        return ""
    try:
        age = ((at or now()) - datetime.datetime.fromisoformat(rnd["decided"]["at"])).total_seconds() / 3600
    except Exception:
        return ""
    if age >= QUEUE_GRACE_H:
        return ""
    return f"ready, in the posting queue (posting pace) - {age:.1f} h since the round, posts in turn"


def picked_status(rnd, rows):
    """owner 1 Nov: every picked news must be POSTED. -> {id: 'posted' | 'queued RN-x' | 'skipped RN-x: why' | 'not written'}"""
    want = list(dict.fromkeys(list(rnd.get("written") or []) + list((rnd.get("decided") or {}).get("ids") or [])))
    by = {}
    for r in rows:
        for i in pid_forms(r.get("source")):
            by.setdefault(i, r)
    out = {}
    refused = rnd.get("refused") or {}
    for i in want:
        r = by.get(i)
        if not r and i in refused:
            out[i] = f"skipped: the writer refused it - {refused[i]}"
        elif not r:
            out[i] = "not written"
        elif r.get("trichy_link") or str(r.get("post_status") or "").lower().startswith("posted"):
            out[i] = "posted"
        else:
            why = _never_posted(r)
            wait = "" if why else (_waits(r) or _in_queue(rnd, r))
            out[i] = (f"skipped {r.get('story_id')}: {why}" if why else f"waiting {r.get('story_id')}: {wait}" if wait
                      else f"queued {r.get('story_id')} ({r.get('post_status') or 'no status'})")
    return out


def _article_gone(url):
    """True only when the paper answers 404 / 410 for the article (deleted). A timeout or 5xx is NOT gone - it is tried again."""
    if not url:
        return False
    try:
        import requests
        from pathlib import Path as _Here      # noqa: E402
        from sys import path as _path      # noqa: E402
        _path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
        import safeerr      # noqa: E402,F401 - errors without the token (public logs)
        r = requests.get(url, timeout=30, allow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
        return r.status_code in (404, 410)
    except Exception:
        return False


def _personal(why):
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
        import rulegate
        return rulegate.personal(why)
    except Exception:
        return "held" in str(why)


def cmd_verify():
    """exit 0 = every news picked in the latest round is on Instagram; exit 3 = some are not (the workflow retries, then fails loudly)"""
    st = load_state()
    rid, rnd = current_round(st)
    if not rid or not rnd.get("decided"):
        log("verify: no decided round")
        return 0
    min_age = int(os.environ.get("VERIFY_MIN_AGE_MIN", "0") or 0)      # owner 11 Dec: the next round checks the last one (posting timer on)
    if min_age:
        try:
            age = (now() - datetime.datetime.fromisoformat(rnd["decided"]["at"])).total_seconds() / 60
        except Exception:
            age = min_age
        if age < min_age:
            log(f"verify {rid}: decided {int(age)} min ago - too new to judge (needs {min_age} min)")
            return 0
    rows = []
    for a in ("queue", "recent"):
        try:
            rows += bridge_get(a).get("rows", [])
        except Exception as e:
            log(f"verify: bridge {a} failed: {e}")
    stat = picked_status(rnd, rows)
    pool = st.get("pool", {})
    for k, v in list(stat.items()):      # 5 Nov (pick runs 41973850497 + 01:42 UTC): the paper deleted the article - it can never be written
        if v == "not written" and _article_gone((pool.get(k) or {}).get("url", "")):
            stat[k] = "skipped (not written): the newspaper removed the article (page not found)"
    title = {k: v.get("title", "") for k, v in pool.items()}
    skipped = {k: v for k, v in stat.items() if v.startswith("skipped")}
    waiting = {k: v for k, v in stat.items() if v.startswith("waiting")}
    bad = {k: v for k, v in stat.items() if v != "posted" and k not in skipped and k not in waiting}
    log(f"verify {rid}: {len(stat) - len(bad) - len(skipped) - len(waiting)} of {len(stat)} picked news posted, {len(skipped)} skipped on purpose, "
        f"{len(waiting)} waiting for their posting start")
    for k, v in waiting.items():
        log(f"   WAITING {k}: {v[:120]} - {title.get(k, '')[:60]}")
    for k, v in skipped.items():
        if _personal(v):      # owner 2 Jan 2027: the log is public - no headline and no words of a held news about a child or a sexual offence
            log(f"   SKIPPED {k}: {v.split(':')[0][:60]}: held by a rule that protects a person")
            continue
        log(f"   SKIPPED {k}: {v[:160]} - {title.get(k, '')[:60]}")      # held / stale / duplicate: post.py never posts it
    for k, v in bad.items():
        log(f"   NOT POSTED {k}: {v} - {title.get(k, '')[:60]}")
    return 3 if bad else 0


REFUSED_FILE = HERE / "results" / "pick_refused.json"


def mark_refused(st):
    """owner 4 Nov (3 Nov rounds all red): a picked news the writer refused (duplicate after write, other district, no text) is
    remembered - never offered again as a leftover, and the round check counts it as skipped, not 'not written'"""
    try:
        ref = json.loads(REFUSED_FILE.read_text(encoding="utf-8"))
    except Exception:
        return 0
    rid, rnd = current_round(st)
    pool, n = st.get("pool", {}), 0
    for url, why in ref.items():
        for k in pid_forms(url):
            if k in pool and not pool[k].get("refused"):
                pool[k]["refused"] = why
                note_reasons([(pool[k], "writer: " + str(why))])
                n += 1
            if rnd is not None and k in (rnd.get("written") or []) + list((rnd.get("decided") or {}).get("ids") or []):
                rnd.setdefault("refused", {})[k] = why
    return n


def mark_posted(rows):
    """pool items whose link is now in the Sheet are 'posted' (never listed again)"""
    st = load_state()
    srcs = {str(r.get("source") or "").split("?")[0].rstrip("/") for r in rows}
    n = 0
    for it in st.get("pool", {}).values():
        if it["url"] in srcs and not it.get("posted"):
            it["posted"] = True
            n += 1
    r = mark_refused(st)
    if r:
        log(f"{r} picked news refused by the writer - not offered again")
    save_state(st)
    return n


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    import collect as _collect
    if cmd in ("collect", "decide", "late") and _collect.posting_stopped():      # owner 31 Dec
        sys.exit(0)
    if cmd == "collect":
        cmd_collect()
    elif cmd == "decide":
        cmd_decide()
    elif cmd == "late":
        cmd_late()
    elif cmd == "verify":
        sys.exit(cmd_verify())
    elif cmd == "mark":
        log(f"{mark_posted(recent_rows())} listed news now in the Sheet")
    else:
        sys.exit(__doc__)
