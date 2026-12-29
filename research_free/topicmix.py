"""owner 21 Dec (insights of all 7 pages, ~6,400 posts - median views by topic: crime 2,153, power cut 2,114, accident 1,669, civic 1,273,
weather 1,093 against politics 671, other 688, poultry / agri 728, sports / culture 733, education 791, temple 810, jobs 822):

 1. POLITICS (owner 29 Dec: POSTED AGAIN like any other news of the district - config topic_mix.drop is []; ["politics"] drops it as from 21 to 29 Dec.
    A paper's political gossip column stays out always. Told neutrally: research_free/rules.md). With "politics" in drop a political story (party news, a leader's statement, a party event, an election campaign, a politician's
    controversy) is not collected, not written and not posted - decided on the HEADLINE (is_politics / dropped), at the earliest point,
    so no AI call is spent on it. Government schemes, Collector notices, civic and welfare news are NOT politics.
    The rule (first match wins):
      a. a power cut                                   -> never politics
      b. HARD real topic: a death / accident, a violent or property crime, an arrest (unless it is the arrest of protesters), a
         weather event -> judged by that topic ('DMK functionary murdered' = crime, 'MLA hurt in a road accident' = accident)
      c. a party / election word (DMK, AIADMK, TVK, BJP ..., தேர்தல், வேட்பாளர், கூட்டணி, சட்டசபை ...) -> politics
         (an electoral-roll / voter-list notice without a party name is a government notice, not politics)
      d. a leader title or name (minister, CM, MLA, MP, Stalin, Edappadi ...) together with a statement / controversy word
         (condemns, alleges, hits back, challenges ...) and NO civic / scheme / welfare word -> politics
         ('Minister inaugurates a bridge', 'MLA inspects the water works', 'CM launches a scheme' stay: civic / scheme news)
      e. anything else -> not politics
 2. BOOST crime, accident, civic, weather and REDUCE the weak topics (other, poultry / agri, education, temple, jobs, sports / culture):
    poster/config.json "topic_mix" - shares to aim for, a soft ceiling, a minimum for the weak topics, and a small weight added to the
    insight weight of a topic (learned.mix_adj). arrange() orders a round's ranked news so the day's mix moves to the shares while the
    news allows; the round's COUNT is never changed (total posts a day stay as they are).
 Power cuts are outside the mix (never counted, never held back). Nothing here relaxes a legal / fact check."""
import json
import os
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent

DEFAULTS = {
    "on": True,
    "drop": [],      # owner 29 Dec: "political news also now post, do not miss any news" (from 21 Dec it was ["politics"])
    "boost": {"crime": 0.25, "accident": 0.10, "civic": 0.15, "weather": 0.07},
    "ceiling_x": 1.3,
    "weak": ["other", "poultry_agri", "education", "temple", "jobs", "sports_culture"],
    "weak_min": 2,
    "weak_age_gap_h": 8,
    "weight_adj": {"crime": 0.3, "accident": 0.3, "civic": 0.9, "weather": 0.9, "other": -0.3, "poultry_agri": -0.6, "education": -0.6,
                   "temple": -0.6, "jobs": -0.6, "sports_culture": -0.6},
    "day_total": 21,
}


_CACHE = {}


def cfg():
    """config.json "topic_mix" over DEFAULTS (read again only when the file changes)"""
    p = HERE.parent / "poster" / "config.json"
    try:
        mt = p.stat().st_mtime_ns
        if _CACHE.get("mt") != mt:
            _CACHE["mt"] = mt
            full = json.loads(p.read_text(encoding="utf-8"))
            _CACHE["c"] = dict(full.get("topic_mix") or {})
            np_ = full.get("news_poster") or {}
            if (os.environ.get("NEWS_POSTER") or str(int(np_.get("on") is True))) == "1" and _CACHE["c"]:      # owner 28 Dec: the poster day (30 news) - config.json news_poster
                _CACHE["c"]["day_total"] = int(np_.get("day_max", 30))
        c = _CACHE["c"]
    except Exception:
        c = {}
    out = dict(DEFAULTS)
    out.update({k: v for k, v in c.items() if k in DEFAULTS})
    return out


def on():
    return bool(cfg().get("on"))


# ------------------------------------------------------------------------------------------------ politics
# (words are stems: a word that ends in the Tamil virama is written without it, so its inflected forms match too - தேர்தலில், காங்கிரசுக்கு)
PARTY = re.compile(r"திமுக|அதிமுக|தவெக|பாஜக|பாமக|நாதக|விசிக|மதிமுக|தேமுதிக|அமமுக|காங்கிரஸ|கம்யூனிஸ்ட|மார்க்சிஸ்ட|முஸ்லிம் லீக்|நாம் தமிழர்|"
                   r"தி\.?மு\.?க|அ\.?தி\.?மு\.?க|பா\.?ஜ\.?க|பா\.ஜ|பாஜ |பா\.?ம\.?க|த\.?வெ\.?க|ம\.?தி\.?மு\.?க|தே\.?மு\.?தி\.?க|கட்சி|"
                   r"தேர்தல|வேட்பாளர|பிரசாரம|பிரச்சாரம|தொகுதிப் பங்கீடு|கூட்டணி|பொதுக்குழு|செயற்குழு|"
                   r"சட்டசபை|சட்டப்பேரவை|சட்டமன்றத்தில்|நாடாளுமன்ற|மக்களவை|மாநிலங்களவை|எதிர்க்கட்சி|"
                   r"\bDMK\b|\bADMK\b|\bAIADMK\b|\bBJP\b|\bTVK\b|\bPMK\b|\bNTK\b|\bVCK\b|\bMDMK\b|\bDMDK\b|\bAMMK\b|\bCongress\b", re.I)
NAMED_PARTY = re.compile(r"திமுக|அதிமுக|தவெக|பாஜக|பாமக|நாதக|காங்கிரஸ|வேட்பாளர|பிரசார|பிரச்சார|கூட்டணி|தி\.?மு\.?க|அ\.?தி\.?மு\.?க|த\.?வெ\.?க|பா\.?ஜ")
# a voter-list / electoral-roll notice or a polling-booth camp is a government notice (no party named)
ELECTORAL_ROLL = re.compile(r"வாக்காளர் (பட்டியல்|அடையாள|சேர்க்கை|சிறப்பு|திருத்த|இறுதி)|வாக்குச்சாவடி மைய|\bSIR\b|ஆதார் இணை")
# a party / opposition / national leader's NAME (the ruling CM and the ministers are OFFICE below: their government work is not politics)
LEADER_NAME = re.compile(r"ஸ்டாலின்|உதயநிதி|கனிமொழி|எடப்பாடி பழனிசாமி|பழனிசாமி|இபிஎஸ்|அண்ணாமலை|சீமான்|அன்புமணி|ராமதாஸ்|திருமாவளவன்|வைகோ|பிரேமலதா|டிடிவி தினகரன்|டி\.டி\.வி|"
                         r"பன்னீர்செல்வம்|செங்கோட்டையன்|ராகுல்|மோடி|அமித் ?ஷா|சோனியா|பிரியங்கா|நட்டா|சரத் ?பவார")
OFFICE = re.compile(r"முதல்வர்|முதலமைச்சர்|துணை முதல்வர்|அமைச்சர்|எம்எல்ஏ|எம்\.எல்\.ஏ|எம்பி\b|எம்\.பி|சட்டமன்ற உறுப்பினர்|ஆளுநர்|கவுன்சிலர்|மேயர்|பிரதமர்")
STATEMENT = re.compile(r"கண்டன|குற்றச்சாட்டு|குற்றம்சாட்டி|குற்றம் சாட்டி|விமர்சி|விமர்சன|பதிலடி|பேட்டி|சவால்|அறிக்கை|கருத்து|ராஜினாமா|பதவி விலக|"
                       r"புகழாரம்|வெளிநடப்பு|சர்ச்சை|ஆதரவு தெரிவ|எதிர்ப்பு தெரிவ|பேச்சு|பேசிய|சூளுரை|கேள்வி|குமுறல்|ஆவேசம்|தாக்கு\b|தாக்கி பேச|தாக்கிப் பேச")
CASE = re.compile(r"ரெய்டு|சோதனை|வழக்கு|நோட்டீஸ்|விசாரணை|ஊழல்|லஞ்ச|சொத்துக்குவிப்பு|விடுவிப்பு")
# something that is civic / a scheme / a welfare or government notice: beats a leader's name (but never a party / election word)
SOFT = re.compile(r"குடிநீர்|சாலை|பாலம்|மேம்பாலம்|பேருந்து|குப்பை|கழிவுநீர்|சாக்கடை|தெருவிளக்கு|நகராட்சி|மாநகராட்சி|பஞ்சாயத்து|ரேஷன்|குடும்ப அட்டை|"
                  r"திட்டம்|திட்டங்கள|உதவித்தொகை|மானியம்|நலத்திட்ட|முகாம்|ஆட்சியர்|கலெக்டர்|மருத்துவமனை|பள்ளி|கல்லூரி|மாணவ|வேலைவாய்ப்பு|"
                  r"விவசாய|அடிக்கல்|திறந்து வைத்|திறப்பு|தொடங்கி வைத்|தொடங்கிவைத்|வழங்கினார்|ஆய்வு|பணிகள|கட்டடம்|பூங்கா|மேம்பாடு|விருது|ஊக்கத்தொகை|நிவாரண")
PROTEST = re.compile(r"ஆர்ப்பாட்டம்|போராட்டம்|மறியல்|முற்றுகை|உண்ணாவிரத|பேரணி|ஊர்வலம்")
PARTY_PEOPLE = re.compile(r"கட்சியினர்|தொண்டர்கள்|நிர்வாகிகள்|கட்சி நிர்வாகிகள்")
# HARD real topics (a death / accident, a crime, a missing person, weather) - judged by that topic, never politics
HARD = re.compile(r"விபத்து|விபத்தில்|பலி|உயிரிழ|சாவு|இறந்|சடலம|மரணம|நீரில் மூழ்கி|மின்சாரம் தாக்கி|தீ விபத்து|தீப்பிடி|தீப்பற்றி|கவிழ்ந்|மோதி|"
                  r"கொலை|வெட்டி|கொள்ளை|திருட்டு|திருடி|திருடிய|மோசடி|பாலியல்|போக்சோ|கடத்த|கஞ்சா|வழிப்பறி|துப்பாக்கி|வெடிகுண்டு|தாக்குதல்|தற்கொலை|"
                  r"குண்டர் சட்ட|என்கவுன்ட்டர்|ரவுடி|ரௌடி|தீக்குளி|மாயம|காணாமல்|காணவில்லை")
WEATHER = re.compile(r"மழை|வெள்ளம்|வெள்ளப்|புயல்|வெயில்|வெப்பம்|வானிலை|நிலச்சரிவு|அலர்ட்|சூறாவளி|இடி மின்னல்")
ARREST = re.compile(r"கைது|வழக்குப்பதிவு|வழக்கு பதிவு|போலீசார்|போலீஸ்|லஞ்சம்")
POWER_CUT = re.compile(r"மின்தடை|மின் தடை|மின் நிறுத்த|மின்நிறுத்த|மின் விநியோகம் நிறுத்த|power (cut|shutdown)", re.I)


def _has_hard(t):
    """a death / accident / crime / weather word; an arrest counts only when it is not the arrest of protesters / party people"""
    if HARD.search(t):
        return True
    if WEATHER.search(t) and not (PARTY.search(t) and (LEADER_NAME.search(t) or STATEMENT.search(t))):      # 'rain' in a party's jibe is not weather news
        return True
    if not ARREST.search(t):
        return False
    return not (PROTEST.search(t) or (PARTY_PEOPLE.search(t) and NAMED_PARTY.search(t)))


GOSSIP = re.compile(r"உள்குத்து\s*உளவாளி")      # owner 29 Dec: a paper's political gossip column was picked as Trichy civic news (RN-748)


def is_politics(title, lead=""):
    """True when the story's main subject is politics (see the module rule). `lead` = the article's first lines (optional): it is read only when
    the headline itself names nothing (no leader, nothing civic, no real topic) and only for a party / election word."""
    t = str(title or "")
    if not t.strip():
        return False
    if GOSSIP.search(t):
        return True
    if POWER_CUT.search(t) or _has_hard(t):
        return False
    if PARTY.search(t):
        if ELECTORAL_ROLL.search(t) and not NAMED_PARTY.search(t):
            return False      # a voter-list notice is a government notice
        return True
    if SOFT.search(t):
        return False
    if LEADER_NAME.search(t):
        return True
    if OFFICE.search(t) and (STATEMENT.search(t) or CASE.search(t)):
        return True
    lead = str(lead or "")[:220]
    if lead and not OFFICE.search(t) and not _has_hard(lead) and PARTY.search(lead):
        return not ELECTORAL_ROLL.search(lead)
    return False


def dropped(title, lead=""):
    """True when this story must not be collected / written / posted (config topic_mix.on and 'politics' in topic_mix.drop); a gossip column never is"""
    if GOSSIP.search(str(title or "")):
        return True
    try:
        c = cfg()
        return bool(c.get("on")) and "politics" in (c.get("drop") or []) and is_politics(title, lead)
    except Exception:
        return False


# ------------------------------------------------------------------------------------------------ the mix
# words the page keyword lists (learned.TOPICS) miss - found in the pages' own archives (a house break-in with a chain snatch was 'other'): they only
# add to a topic's count in learned.topic when the mix is on, so boost-topic news is recognised as such
EXTRA = {
    "crime": ("பறிப்பு", "வீடு புகுந்து", "மிரட்டல்", "தாக்கிய", "தாக்குதல்", "வழக்குப்பதிவு", "வழக்கு பதிவு", "சிக்கினர்", "சிக்கினார்", "அடித்துக் ", "ஏமாற்றி"),
    "accident": ("விபத்தில்", "விபத்த", "படுகாயம்", "இடிந்து", "வெடித்து", "மூழ்கி", "தீ விபத்"),
    "civic": ("ரேஷன்", "மின்கம்பம்", "தெருவிளக்கு", "கழிவுநீர்", "சாக்கடை", "நெரிசல்", "ஆக்கிரமிப்பு", "சீரமைப்", "குடிநீர்", "மேம்பாலம்"),
    "weather": ("பனி", "குளிர்", "வெப்ப", "கனமழை", "அலர்ட்", "சூறாவளி", "நிலச்சரிவு"),
}


def weight_adj(topic):
    """added to a topic's insight weight (learned.reach_weight / boost): boost topics up, weak topics down; 0 when the mix is off"""
    c = cfg()
    if not c.get("on"):
        return 0.0
    try:
        return float((c.get("weight_adj") or {}).get(topic, 0.0))
    except (TypeError, ValueError):
        return 0.0


def shares(counter):
    n = sum(counter.values()) or 1
    return {k: round(v / n, 3) for k, v in sorted(counter.items(), key=lambda kv: -kv[1])}


def arrange(ranked, n, done, topic_of, pub_of=None, day_left=None):
    """Order the first `n` places of `ranked` (best first, power cuts NOT in it) so the day's mix moves to config topic_mix.boost.
    done = Counter of the topics already taken today (power cuts left out); day_left = places still to fill today including these n
    (default: the rest of day_total). Returns (list: the n chosen first, then the rest in their old order, [why per chosen]).
      1. the weak topics keep a minimum (weak_min a day): in the last places of the day a weak news is taken first when the minimum is not met;
      2. a boost topic still below its share of the day takes the place - the topic furthest below its share first, its best-ranked news -
         unless that news is more than weak_age_gap_h older than the best weak news (the places go to the freshest news);
      3. then the best of the rest in the given order, a boost topic never above its ceiling (ceiling_x x its share) while another news waits.
    The count n is never changed."""
    ranked = list(ranked)
    c = cfg()
    if not c.get("on") or n <= 0 or not ranked:
        return ranked, []
    boost = {k: float(v) for k, v in (c.get("boost") or {}).items()}
    weak = set(c.get("weak") or [])
    cnt = Counter({k: v for k, v in (done or {}).items() if k != "power_cut"})
    day_left = int(day_left) if day_left else max(n, int(c.get("day_total") or 21) - sum(cnt.values()))
    day_n = sum(cnt.values()) + day_left
    tgt = {k: s * day_n for k, s in boost.items()}
    ceil_ = {k: max(1, round(s * day_n * float(c.get("ceiling_x") or 1.3))) for k, s in boost.items()}
    wmin = int(c.get("weak_min") or 0)
    gap_h = float(c.get("weak_age_gap_h") or 0)
    rem, out, why = list(ranked), [], []

    def fresh_ok(x, w):
        if not (pub_of and w is not None and gap_h):
            return True
        a, b = pub_of(x), pub_of(w)
        return not (a and b and (b - a).total_seconds() / 3600 > gap_h)

    for i in range(min(n, len(rem))):
        left = day_left - i
        weak_c = [x for x in rem if topic_of(x) in weak]
        weak_done = sum(v for k, v in cnt.items() if k in weak)
        pick, reason = None, ""
        if wmin and weak_c and weak_done < wmin and left <= wmin - weak_done:
            pick, reason = weak_c[0], "weak minimum"
        if pick is None:
            best = None
            for t in boost:
                if cnt[t] >= tgt[t]:
                    continue
                x = next((y for y in rem if topic_of(y) == t), None)
                if x is None or not fresh_ok(x, weak_c[0] if weak_c else None):
                    continue
                key = (cnt[t] / tgt[t] if tgt[t] else 9, rem.index(x))
                if best is None or key < best[0]:
                    best = (key, x, t)
            if best:
                pick, reason = best[1], f"{best[2]} below its share"
        if pick is None:
            pick = next((x for x in rem if not (topic_of(x) in boost and cnt[topic_of(x)] >= ceil_[topic_of(x)])), rem[0])
            reason = "best of the rest"
        rem.remove(pick)
        out.append(pick)
        why.append(f"{topic_of(pick)}: {reason}")
        cnt[topic_of(pick)] += 1
    return out + rem, why


def day_topics_from_rounds(rounds, today, topic_key="topics"):
    """pick.py: the topics chosen by today's rounds (rounds[rid]['decided'][topic_key] = {id: topic}); round ids start with the IST date"""
    cnt = Counter()
    for rid, r in (rounds or {}).items():
        if not str(rid).startswith(today):
            continue
        for _, t in (((r or {}).get("decided") or {}).get(topic_key) or {}).items():
            if t != "power_cut":
                cnt[t] += 1
    return cnt
