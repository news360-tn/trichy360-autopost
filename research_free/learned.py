"""What Instagram insights taught us (written by poster/insights.py into learned.json). Used ONLY to order candidate stories and to give the
writer style hints. It never relaxes a fact / quality check."""
import json, pathlib, re

HERE = pathlib.Path(__file__).parent
TOPICS = {
    "weather": ["மழை", "வெயில்", "வானிலை", "எச்சரிக்கை", "புயல்", "வெள்ளம்"],
    "crime": ["கொலை", "கைது", "திருட", "போலீஸ்", "குற்ற", "மோசடி", "தற்கொலை", "கொள்ளை", "பாலியல்", "போக்சோ",
              "போலீசார்", "போலீசில்", "சிறை", "பலாத்கார", "பறிமுதல்", "ரௌடி", "ரவுடி", "மாயம்", "கடத்த", "வெட்டி", "சடல", "கஞ்சா", "போதை"],
    "accident": ["விபத்து", "பலி", "உயிரிழ", "தீ விபத்து", "மோதி", "கவிழ்", "மின்சாரம் தாக்கி", "நீரில் மூழ்கி", "தீப்பிடித்"],
    "temple": ["கோயில்", "கோவில்", "திருவிழா", "தேரோட்ட", "தேர்த்திருவிழா", "சாமி", "பூஜை", "குடமுழுக்கு", "சுவாமி", "உற்சவ", "வழிபாடு"],      # not "தேர்": it is inside தேர்வு / தேர்தல்
    "politics": ["முதல்வர்", "முதலமைச்சர்", "அமைச்சர்", "திமுக", "அதிமுக", "தவெக", "பாஜக", "பாமக", "நாதக", "காங்கிரஸ்", "எம்எல்ஏ",
                 "எம்.எல்.ஏ", "தேர்தல்", "கட்சி", "சட்டசபை", "சட்டப்பேரவை"],      # 27 Nov: not ஆட்சியர் (the collector's notices are civic)
    "poultry_agri": ["முட்டை", "கோழி", "விவசாய", "விலை", "கொள்முதல்", "மஞ்சள்", "பண்ணை", "லாரி"],
    "education": ["மாணவ", "பள்ளி", "கல்லூரி", "தேர்வு"],
    "civic": ["குடிநீர்", "சாலை", "பேருந்து", "நகராட்சி", "பஞ்சாயத்து", "குப்பை", "ஆட்சியர்", "பாலம்", "முகாம்", "குடும்ப அட்டை", "பஸ்", "ரயில்"],
    "sports_culture": ["போட்டி", "கபடி", "விளையாட்டு", "கலை", "சினிமா", "விருது"],
}


# owner 28 Oct: power cuts and jobs were filed under civic / education_jobs (both -0.5) although they are our most watched news
# ('நாளை 9 பகுதிகளில் மின் தடை' 17,328 views, 'தனியார் வேலைவாய்ப்பு முகாம்' 17,209; page median 374). They are their own topics and
# win over any other topic word in the headline ('சாலை' in a power-cut notice is still a power cut).
FIRST = {
    "power_cut": ["மின்தடை", "மின் தடை", "மின் நிறுத்த", "மின்விநியோகம் நிறுத்த", "power cut", "power shutdown"],
    "jobs": ["வேலைவாய்ப்பு", "வேலை வாய்ப்பு", "காலிப்பணி", "பணியிடங்கள்", "ஆட்சேர்ப்பு", "job fair", "recruitment", "vacanc"],
}
# starting weight until insights has measured MIN_PER_TOPIC posts of the topic (then the measured weight is used)
PRIOR = {"power_cut": 1.5, "crime": 1.2, "accident": 1.0, "civic": 0.8}      # owner 29 Oct (Trichy order); measured insights replace these later


def _tm():
    """research_free/topicmix.py (owner 21 Dec: politics dropped, the topic mix) - None when it cannot be imported"""
    try:
        import sys as _sys
        if str(HERE) not in _sys.path:
            _sys.path.insert(0, str(HERE))
        import topicmix
        return topicmix
    except Exception:
        return None


def _mix_on():
    m = _tm()
    return bool(m and m.on())


def mix_adj(t):
    """owner 21 Dec: added to a topic's weight - crime / accident / civic / weather up, the weak topics down (config topic_mix.weight_adj)"""
    m = _tm()
    try:
        return m.weight_adj(t) if m else 0.0
    except Exception:
        return 0.0


def topic(text):
    t = text or ""
    low = t.lower()
    for k, words in FIRST.items():
        if any(w.lower() in low for w in words):
            return k
    best, n = "other", 0
    m_ = _tm()
    if m_ and m_.on() and m_.is_politics(t):      # owner 21 Dec: politics is judged by research_free/topicmix.py (a real crime / accident / civic story is not politics)
        return "politics"
    for k, words in TOPICS.items():      # 27 Nov: a word ending in ் also matches its inflected forms (கோயில் -> கோயிலில், தேர்தல் -> தேர்தலில்)
        if k == "politics" and m_ and m_.on():
            continue
        c = sum(1 for w in words if (w[:-1] if w.endswith("\u0bcd") and len(w) > 3 else w) in t)
        if m_ and m_.on():      # owner 21 Dec: words the lists above miss (topicmix.EXTRA)
            c += sum(1 for w in m_.EXTRA.get(k, ()) if w in t)
        if c > n:
            best, n = k, c
    return best


def load():
    try:
        return json.loads((HERE / "learned.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def urgent_topic(text):
    """owner 27 Nov: news of a topic whose reels on this page often pass 10,000 views (insights.py urgent_topics) is urgent news"""
    return topic(text) in (load().get("urgent_topics") or [])


def boost(text):
    """score adjustment for a candidate headline from its topic's measured performance (weights are already clamped by insights.py)"""
    t = topic(text)
    w = (load().get("topic_weight") or {}).get(t)
    return max(0.0, float(w) if w is not None else PRIOR.get(t, 0.0))      # owner 12 Dec: no topic below 0 (TOPIC_FLOOR)


# owner 14 Nov: each round's news is chosen by THIS page's insights. A topic's own weight is trusted once this page has at least
# TRUST_N measured reels of it; until then the pattern proven on Coimbatore 360 (272 reels) + Namakkal 360 is used
# (power cut > accident / rain > crime > jobs; politics and temple news lowest). Switches over by itself as views build up.
TRUST_N = 5
PATTERN = {"power_cut": 1.5, "accident": 0.9, "weather": 0.8, "crime": 0.7, "jobs": 0.6, "civic": 0.0, "education": -0.1,
           "temple": -0.1, "sports_culture": -0.2, "poultry_agri": -0.3, "politics": -0.5, "other": 0.0}


# owner 12 Dec: no topic gets a weight below 0 when news is picked or scored. Coimbatore 360 had education -0.50 (from its own views), so
# its school / student news ranked 20th-55th and was never written - the same news reached 13,000-23,000 views on Kovai Minnal. A weak
# topic now only loses its bonus; the area, headline words and the paper's own ranking still decide.
TOPIC_FLOOR = 0.0


def reach_weight(text, data=None):
    """(weight, topic, 'page' | 'pattern') - how well news of this headline's topic reaches people on this page"""
    t = topic(text)
    d = load() if data is None else data
    n = (d.get("topic_n") or {}).get(t, 0)
    w = (d.get("topic_weight") or {}).get(t)
    if w is not None and n >= TRUST_N:
        return max(TOPIC_FLOOR, float(w)), t, "page"
    return max(TOPIC_FLOOR, PATTERN.get(t, 0.0)), t, "pattern"


def hints():
    """short style guidance for the writer prompt; '' until enough posts have been measured"""
    d = load()
    # owner 27 Nov evening (Trichy insights: politics 44 %, temple 62 %, education 67 % of reels under 500 views; meetings and
    # statements stay low at any length): soft news must open with what it means for the people who watch
    out = ["For temple, school / college, government, meeting or political news: the FIRST sentence of reel_script says what changes "
           "for local people (a date, a place, a closure, a benefit, who can apply, what to bring) - never who spoke, who attended "
           "or that a meeting was held. Keep it a fact from the article."]
    if d.get("avg_watch_s"):
        out.append(f"Viewers leave after about {d['avg_watch_s']} seconds on average: the FIRST sentence of reel_script must carry the most surprising fact (a number, place or consequence), never a greeting or background.")
    if d.get("top_openings"):
        out.append("Openings of our best-performing reels (style reference only, never copy facts): " + " | ".join(d["top_openings"][:4]))
    return "\n".join(out)

# ---- owner 11 Dec: the "learning engine" of Kovai Minnal (their research_free/learned.py, 24 Nov) - each page learns from its OWN
# reels which topic, area (city / town) and headline words its viewers watch. Our backtest 11 Dec (learn on older reels, rank the
# newer ones): rank correlation with real views old -> old+engine: Erode .37->.45, Karur .03->.27, Salem .31->.58, Tirupur .36->.46,
# Trichy .32->.42, Coimbatore .30->.28. pick.reach_score adds it to the old order (never replaces a fact / quality check).
# its viewers watch - and the pick orders each round by that. Learned, not fixed: topic, area, headline words (the odd twist people
# share: 'எச்சில் துப்பியதால் தகராறு' 26x, 'கள்ளத்தனமாக குடிநீர்' 18x), posting hour.
#   love of a reel = 0.7 * log(views / median views of reels posted that day) + 0.3 * log(watch time / page median watch time)
#   (a day's own median: a good or bad Instagram day is not credited to the news; only reels older than 3 days = final numbers)
#   effects fitted one after another on what is left (topic -> area -> words), each shrunk towards 0 by its number of reels
#   (n / (n + K)): one lucky reel never moves the order much. Power cuts stay first (pick.reach_rank); nothing is ever dropped.
import math, re as _re, statistics as _st

ENGINE_K = {"topic": 6, "area": 6, "tier": 6, "word": 10}
ENGINE_MIN = {"topic": 5, "area": 4, "tier": 5, "word": 8}      # words: only with 8+ reels (fewer = noise)
ENGINE_PRIOR = {"feature": -0.3}      # opinion / explainer pieces: below plain news until measured ("other" reels did 0.74x)
# 24 Nov backtest (learn on the older reels, score the newer ones): topic + city / town tier beat the old order more as reels grow
# (71 reels: 0.30 vs 0.30, 92: 0.34 vs 0.32, 126: 0.44 vs 0.35 rank correlation with real views); single areas and headline words
# added nothing yet - they are learned every night but used only from ENGINE_FINE_MIN final reels
ENGINE_FINE_MIN = 150      # ours 11 Dec: our 7 pages' backtest - areas + headline words helped from ~250 reels
ENGINE_HALF_LIFE_D = 30      # owner 22 Dec ("the score must keep updating - a new kind of news that does well must rise"): a reel's
                             # weight halves every 30 days (backtest on 7 pages: 30 d ranks as well as no decay, 14 d a little worse)
ENGINE_MIN_AGE_H = 48        # owner 22 Dec: reels from 2 days old are learned (was 7 days - final numbers - a week's lag); each is
                             # compared with its own day's median, so a younger day is not counted against its reels
ENGINE_MIN_REELS = 30      # fewer final reels: the engine is not used (the topic pattern above stays)
_STOP = {"கோவை", "கோவையில்", "கோயம்புத்தூர்", "நாளை", "இன்று", "நேற்று", "மற்றும்", "உள்ளிட்ட", "பகுதிகளில்", "பகுதியில்", "அருகே",
         "மாவட்டத்தில்", "மாவட்ட", "சென்னை", "சென்னையில்", "சேலம்", "சேலத்தில்", "மணி", "வரை", "முதல்", "அன்று", "இருந்து", "செய்து"}


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def head_words(text):
    """the headline's own words as short stems ('திருடப்பட்ட' / 'திருட்டு' -> 'திருட'), once each; place names and filler left out"""
    try:
        import allnews
        places = {p for p in allnews.places_in(text or "")}
    except Exception:
        places = set()
    out = []
    for w in _re.findall(r"[஀-௿]+", (text or "").split("\n")[0]):
        if len(w) < 3 or w in _STOP or any(p and (w.startswith(p[:4]) and len(p) >= 4) for p in places):
            continue
        s = w[:5]
        if s not in out:
            out.append(s)
    return out


def area_of(text):
    """(places, tier): the headline's district places and 'city' (a city area) / 'town' (another place) / 'none'"""
    try:
        import allnews
        head = (text or "").split("\n")[0]
        ps = sorted(allnews.places_in(head))
        tier = "city" if any(w in head for w in allnews.CITY_AREAS) else ("town" if ps else "none")
        return ps, tier
    except Exception:
        return [], "none"


def _fit(rows, key, kind, resid, w=None):
    """shrunk mean of what is left (resid) per value of key(row) -> {value: [effect, n]}; owner 22 Dec: w = each reel's weight (recent
    reels count more - ENGINE_HALF_LIFE_D), the shrink uses the summed weight, the minimum count the real number of reels"""
    by = {}
    for i, r in enumerate(rows):
        for v in key(r):
            by.setdefault(v, []).append((resid[i], 1.0 if w is None else w[i]))
    k, mn = ENGINE_K[kind], ENGINE_MIN[kind]
    return {v: [round(sum(a * b for a, b in x) / (sum(b for _, b in x) + k), 3), len(x)] for v, x in by.items() if len(x) >= mn}


def learn(rows, tz=None, half_life=None):
    """rows = final insights rows of ONE page (caption, t, views, ig_reels_avg_watch_time) -> the engine block of learned.json"""
    import datetime
    tz = tz or datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    rows = [r for r in rows if (r.get("views") or 0) > 0]
    if len(rows) < ENGINE_MIN_REELS:
        return {"reels": len(rows), "ready": False}
    day = {}
    for r in rows:
        r["_d"] = datetime.datetime.fromisoformat(str(r["t"]).replace("+0000", "+00:00")).astimezone(tz)
        day.setdefault(r["_d"].date(), []).append(r["views"])
    dmed = {d: _st.median(v) for d, v in day.items()}
    newest = max(r["_d"] for r in rows)
    hl = ENGINE_HALF_LIFE_D if half_life is None else half_life
    wts = [r["_w"] if "_w" in r else (0.5 ** ((newest - r["_d"]).total_seconds() / 86400 / hl) if hl else 1.0) for r in rows]
    watch = [r.get("ig_reels_avg_watch_time") or 0 for r in rows if r.get("ig_reels_avg_watch_time")]
    wmed = _st.median(watch) if watch else 0
    def _spr(r):
        try:
            rr = float(r.get("reach") or 0)
            return float(r.get("shares") or 0) / rr if rr >= 100 else None
        except Exception:
            return None
    sprs = [x for x in (_spr(r) for r in rows) if x is not None]
    smed = _st.median(sprs) if len(sprs) >= 20 else None      # owner 13 Dec: sends per reach counts next to views + watch time
    love = []
    for r in rows:
        lv = _clamp(math.log(r["views"] / max(dmed[r["_d"].date()], 1)), -2.5, 2.5)
        if wmed and r.get("ig_reels_avg_watch_time"):
            lv = 0.7 * lv + 0.3 * _clamp(math.log(r["ig_reels_avg_watch_time"] / wmed), -2.5, 2.5)
        if smed is not None and _spr(r) is not None:
            lv = 0.8 * lv + 0.2 * _clamp(math.log((_spr(r) + 0.0005) / (smed + 0.0005)), -2.5, 2.5)
        love.append(lv)
    heads = [(r.get("caption") or "").split("\n")[0] for r in rows]
    resid = list(love)
    eng = {}
    try:      # the place lists must load, else every reel would be learned as 'no place' while the pick sees places
        import allnews      # noqa: F401
        kinds = ("topic", "area", "tier", "word")
    except Exception:
        kinds = ("topic", "word")
    for kind, key in (("topic", lambda i: [topic(heads[i])]),
                      ("area", lambda i: area_of(heads[i])[0][:1]),
                      ("tier", lambda i: [area_of(heads[i])[1]]),
                      ("word", lambda i: head_words(heads[i]))):
        if kind not in kinds:
            eng[kind] = {}
            continue
        idx = list(range(len(rows)))
        eff = _fit(idx, key, kind, resid, wts)
        eng[kind] = eff
        for i in idx:      # what this kind explains is taken out before the next kind is fitted
            vals = [eff[v][0] for v in key(i) if v in eff]
            if vals:
                resid[i] -= (sum(vals) / len(vals)) if kind == "word" else vals[0]
    hours = {}
    for r, lv in zip(rows, love):
        hours.setdefault(r["_d"].hour, []).append(lv)
    eng["hour"] = {str(h): [round(sum(v) / (len(v) + 4), 3), len(v)] for h, v in sorted(hours.items()) if len(v) >= 3}
    eng.update({"reels": len(rows), "ready": True, "half_life_d": hl, "median_views": round(_st.median([r["views"] for r in rows])),
                "median_watch_s": round(wmed / 1000, 1) if wmed else None})
    return eng


def engine_score(text, data=None):
    """(predicted love, why) of a news headline from THIS page's learned engine; (None, why) when the engine is not ready"""
    d = load() if data is None else data
    e = d.get("engine") or {}
    if not e.get("ready"):
        return None, "engine not ready"
    head = (text or "").split("\n")[0]
    t = topic(head)
    ps, tier = area_of(head)
    parts, s = [], 0.0
    if t in e.get("topic", {}):
        tw = max(TOPIC_FLOOR, e["topic"][t][0])      # owner 12 Dec: a topic never counts against a news (floor 0)
        s += tw; parts.append(f"{t} {tw:+.2f}")
    elif t in ENGINE_PRIOR:      # a topic with too few reels yet: its starting value until the page has measured it
        tw = max(TOPIC_FLOOR, ENGINE_PRIOR[t])
        s += tw; parts.append(f"{t} {tw:+.2f} (start)")
    fine = (e.get("reels") or 0) >= ENGINE_FINE_MIN
    a = next((p for p in ps if p in e.get("area", {})), None) if fine else None
    if a:
        s += e["area"][a][0]; parts.append(f"{a} {e['area'][a][0]:+.2f}")
    elif tier in e.get("tier", {}):
        s += e["tier"][tier][0]; parts.append(f"{tier} {e['tier'][tier][0]:+.2f}")
    ws = sorted((e["word"][w][0], w) for w in head_words(head) if w in e.get("word", {})) if fine else []
    if ws:
        top = sorted(ws, key=lambda x: -abs(x[0]))[:3]
        v = sum(x[0] for x in top) / len(top)
        s += 0.5 * v; parts.append("words " + ",".join(f"{w}{x:+.2f}" for x, w in top))      # half weight: the weakest of the signals
    return round(_clamp(s, -1.5, 1.5), 3), "; ".join(parts) or "nothing learned for this headline"


def news_score(text, data=None):
    """owner 29 Dec: (score, why) of a news for 'reel or poster' and for the order of the ready news - learned from the reels of all 7
    district pages together (sharedscore.py); without a usable shared file this page's own engine, as before. (None, why) = neither"""
    try:
        import sharedscore
        s = sharedscore.score(text)
        if s is not None:
            return s, "all 7 pages"
    except Exception:
        pass
    return engine_score(text, data)


# 31 Dec, 4,650 general news of our 7 pages: these useful kinds go far most often (three times the page's median: free / subsidy with an amount 32 %, warnings 21 %,
# jobs 20 %, all general news 10 %) and break no rule. On 89 past page-days this bonus kept the views of the day (81 %) with more such news in the 15.
_AMOUNT = r"(?:₹|ரூ|\d+\s*(?:%|சதவீத|லட்ச|ஆடு|பேர|பணியிட))"
USEFUL = [(re.compile(p), w) for p, w in (
    (r"(?=.*(?:இலவச|மானிய|உதவித்தொகை|நிதியுதவி|கடனுதவி))(?=.*" + _AMOUNT + ")", 1.0),
    (r"விண்ணப்பி|வேலைவாய்ப்பு|பணியிட|ஆட்சேர்ப்பு|காலிப்பணி|வேலை\s*(?:முகாம்|வாய்ப்பு)", .7),
    (r"ரேஷன்|குடும்ப\s*அட்டை|வீட்டுமனை|பட்டா(?!சு)", .6),
    (r"கனமழை|வெள்ள(?!ி)|புயல்|ரெட்\s*அலர்ட்|ஆரஞ்சு|எச்சரிக்கை|உஷார்", .5),
    (r"உயிருடன்|பத்திரமாக\s*மீட்|காப்பாற்ற", .4))]


def useful(text):
    return max([w for p, w in USEFUL if p.search(str(text or ""))] or [0.0])


def pick_score(text):
    """(score, why) for WHICH news is written and posted first. 2 Jan 2027: the score of its news type on this page + its headline (typescore.py, as a logarithm:
    25 points = 1); while that is off or not ready the score of all 7 pages (config pick_score.shared), else this page's own engine"""
    try:
        import typescore
        r = typescore.rate(text)
        if r:
            return (r["order"] - 50) / typescore.PER_LOG, f"{r['kind']} {r['type']}, headline {r['head']:+d}"
    except Exception:
        pass
    try:
        c = json.loads((HERE.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("pick_score") or {}
    except Exception:
        c = {}
    s, why = news_score(text) if c.get("shared") is True else engine_score(text)
    b = float(c.get("useful_weight", 0)) * useful(text)
    return (s, why) if s is None or not b else (s + b, f"{why}, useful {b:+.2f}")


# ---------------------------------------------------------------- owner 13 Dec: MUST topics (never missed)
# A topic whose news on this page got a median of at least MUST_RATIO x the page median views over the last MUST_DAYS days (MUST_MIN_N
# posts or more; rasipalan / gold / top 5 left out) is a MUST topic: its news is written every round on top of the round's count, can
# use posts 21-25 of the day, goes first after power cuts and never into the carousel. power_cut is always a MUST topic.
# poster/config.json "must_topics_add" / "must_topics_remove" (lists of topic names) override the measured list.
MUST_RATIO, MUST_MIN_N, MUST_DAYS = 1.5, 8, 30
_NOT_NEWS = re.compile(r"ராசி\s?பலன்|ராசிபலன்|தங்கம்|வெள்ளி விலை|டாப்\s?5|Top 5|GoldRate|Rasipalan", re.I)


def compute_must(rows, now=None):
    """rows: poster/insights/history.json values -> {"topics": [...], "ratio": {topic: x}, "n": {topic: n}, "page_median": m}"""
    import datetime as _dt
    import statistics as _st
    now = now or _dt.datetime.now(_dt.timezone.utc)
    cut = now - _dt.timedelta(days=MUST_DAYS)
    by, allv = {}, []
    for r in rows:
        t, cap = r.get("t") or "", r.get("caption") or ""
        try:
            v = float(r.get("views"))
        except (TypeError, ValueError):
            continue
        if r.get("type", "REELS") != "REELS" or not t or _NOT_NEWS.search(cap.split("\n")[0]):
            continue
        try:
            when = _dt.datetime.fromisoformat(t.replace("Z", "+00:00").replace("+0000", "+00:00"))
        except ValueError:
            continue
        if when < cut:
            continue
        allv.append(v)
        by.setdefault(topic(cap), []).append(v)
    if not allv:
        return {"topics": ["power_cut"], "ratio": {}, "n": {}, "page_median": 0}
    med = _st.median(allv) or 1
    ratio = {k: round(_st.median(v) / med, 2) for k, v in by.items() if k != "other" and len(v) >= MUST_MIN_N}
    topics = sorted({k for k, x in ratio.items() if round(x, 1) >= MUST_RATIO} | {"power_cut"})      # 1.48 reads as 1.5x
    return {"topics": topics, "ratio": ratio, "n": {k: len(v) for k, v in by.items()}, "page_median": med,
            "days": MUST_DAYS, "min_ratio": MUST_RATIO, "min_n": MUST_MIN_N}


def _cfg():
    try:
        return json.loads((HERE.parent / "poster" / "config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def must_topics(data=None):
    """the page's MUST topics: measured (learned.json must_topics) + config must_topics_add - must_topics_remove; power_cut always"""
    d = (data if data is not None else load()).get("must_topics") or {}
    got = set((d.get("topics") if isinstance(d, dict) else d) or [])
    c = _cfg()
    got |= set(c.get("must_topics_add") or [])
    got -= set(c.get("must_topics_remove") or [])
    if _mix_on():      # owner 21 Dec: a dropped topic is never a must topic
        got -= set(_tm().cfg().get("drop") or [])
    return got | {"power_cut"}


def is_must(text, data=None):
    return topic(text or "") in must_topics(data)
