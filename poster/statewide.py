"""owner 29 Dec: news360.tn - an Instagram page with STATEWIDE USEFUL news only: government jobs and exams, government notices and schemes,
school and college dates, rain alerts, special trains and buses, prices and bank rules, health notices. Poster pages (1 page for a simple news,
else 2 or 3), 15 a day, Instagram only. Owner 31 Dec: the pages go out as a REEL, each page 5 seconds, background music only, no voice. No crime, no accident, no party politics, no news of one district only.

It reuses what the other pages have, nothing parallel:
  finding    the papers' news sitemaps (research_free/sitemaps.py) + Google / Bing searches (statewide.json "searches")
  choosing   kind_of() by the headline, then one call to a FREE model that rates how useful each headline is for people all over the state (judge);
             a daily maximum per kind ("kind_max") so that one topic never fills the day
  writing    poster/pcnews.py write_story: short writer, validator, fact check, duplicate and freshness check
  poster     poster/newsposter.py + posterdesign.py; the picture: one made for the reels (library, cut to the poster), else a new one (free sources only),
             else the owner's topic picture
  reel       poster/slidereel.py: the poster pages as a video ("as_reel", "slide_seconds" in statewide.json); when the video cannot be made or
             Instagram does not take it, the pages go out as pictures, so no news is lost
  posting    Instagram API with Instagram login (secret IG_TOKEN_NEWS360TN); it takes a picture only as a public link, so it goes to R2 first
Settings: poster/statewide.json. Posted news: poster/pcpages_state/news360tn.json (never the same news twice).

  python poster/statewide.py live     # live=1 when the page is on and its secret is set
  python poster/statewide.py find     # what it would take now (nothing written, nothing posted)
  python poster/statewide.py run      # make + post one news (STATEWIDE_DRY=1: make the poster only)
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _d in (HERE, ROOT / "research_free"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import pcnews  # noqa: E402
import pcpages  # noqa: E402

log = pcpages.log
DRY = os.environ.get("STATEWIDE_DRY") == "1"
OUT = ROOT / "out" / "statewide"
PAGE_NAME = "Statewide 360"      # this page in the record of used pictures (research_free/archive/library_used.json)


def cfg():
    return json.loads((HERE / "statewide.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- which news
KINDS = (      # first match wins
    ("job", r"வேலை\s?வாய்ப்பு|காலிப்\s?பணி|பணியிட|ஆட்சேர்ப்பு|டிஎன்பிஎஸ்சி|டி\.என்\.பி\.எஸ்\.சி|TNPSC|யுபிஎஸ்சி|UPSC|\bSSC\b|\bRRB\b|ஆர்ஆர்பி|IBPS|குரூப்\s?-?\s?[1-4]\b|"
            r"சீருடைப் பணியாளர்|ஆசிரியர் தேர்வு வாரிய|ஆசிரியர் தகுதித்\s?தேர்வு|மருத்துவப் பணியாளர் தேர்வு|\bTET\b|அப்ரண்டிஸ்|அக்னிவீர்"),
    ("school", r"பொதுத்\s?தேர்வு|அரையாண்டு|தேர்வு அட்டவணை|நீட்\b|நீட் தேர்வு|ஜேஇஇ|கல்வி உதவித்தொகை|மாணவர் சேர்க்கை|கலந்தாய்வு|பள்ளி\S* (?:\S+ )?விடுமுறை|கல்லூரி\S* (?:\S+ )?விடுமுறை|பள்ளிகள் திறப்பு|"
               r"ஹால் டிக்கெட்|துணைத்\s?தேர்வு|தேர்வு முடிவு|பாடத்திட்ட"),
    ("weather", r"வானிலை|மழைக்கு வாய்ப்பு|கனமழை|ரெட் அலர்ட்|ஆரஞ்சு (?:அலர்ட்|எச்சரிக்கை)|மஞ்சள் எச்சரிக்கை|புயல்|காற்றழுத்த|வெப்ப அலை|மழை எச்சரிக்கை"),
    ("travel", r"சிறப்பு(?:ப்)? (?:\S+ )?(?:ரயில்|பேருந்து|பஸ்)|ரயில் (?:முன்பதிவு|சேவை|நேர)|டிக்கெட் முன்பதிவு|தட்கல்|சுங்கக்\s?கட்டண|பாஸ்டேக்|FASTag|ரயில்கள் (?:ரத்து|இயக்க)|வந்தே பாரத்|ஓட்டுநர் உரிம"),
    ("money", r"சிலிண்டர்|பெட்ரோல்|டீசல்|வட்டி விகித|ரெப்போ|யுபிஐ|\bUPI\b|வங்கி\S* விடுமுறை|வருமான\s?வரி|ஜிஎஸ்டி|\bGST\b|பான் (?:கார்டு|அட்டை)|\bEPFO?\b|இபிஎஃப்|பிஎஃப்|ஏடிஎம்|மின்\s?கட்டண|சொத்து\s?வரி|பால் விலை"),
    ("health", r"தடுப்பூசி|டெங்கு|காய்ச்சல் பரவ|மருத்துவ முகாம்|மருத்துவக் காப்பீட்டு|சுகாதாரத்\s?துறை|உணவுப் பாதுகாப்பு|நோய்த்\s?தொற்று"),
    ("govt", r"அரசாணை|(?:தமிழக|தமிழ்நாடு) அரசு|அரசு (?:அறிவிப்பு|உத்தரவு|திட்ட)|ரேஷன்|குடும்ப அட்டை|உரிமைத்\s?தொகை|ஓய்வூதிய|பொங்கல் (?:பரிசு|தொகுப்பு)|மானிய|உதவித்\s?தொகை|நிவாரண|பத்திரப்\s?பதிவு|பட்டா\b|"
             r"ஆதார்|கால அவகாசம்|கடைசி (?:நாள்|தேதி)|விண்ணப்பிக்க|விண்ணப்பங்கள்|இ-சேவை|மின் இணைப்பு|ஸ்மார்ட் மீட்டர்|பிஎம் கிசான்|பிரதமரின்|முதல்வரின்|வாக்காளர் பட்டியல்|காப்பீடு|வீட்டு வசதி|மின்\s?வாரிய|பொது விடுமுறை"),
)
# talk about a notice (a demand, a protest, praise, blame, a question) is no notice; stars, sport and star signs are not useful news;
# rain "in the next 3 hours" is over before the poster is seen
NOT_USEFUL = re.compile(r"கோரிக்கை|வலியுறுத்|கண்டன|எதிர்ப்பு|ஆர்ப்பாட்ட|போராட்ட|மறியல்|முற்றுகை|குற்றச்சாட்டு|புகார்|சர்ச்சை|விமர்ச|பேட்டி|வரவேற்பு|அதிருப்தி|ஏமாற்றம்|பாராட்டு|நன்றி தெரிவ|கேள்வி|பதிலடி|"
                        r"அடுத்த (?:[1-6]|ஒரு|இரண்டு|இரு|மூன்று|சில) ?மணி|ராசி\s?பலன்|ஜோதிட|சினிமா|நடிகர்|நடிகை|படத்தி|பிக்\s?பாஸ்|கிரிக்கெட்|ஐபிஎல்|வைரல்|வினாடி|மாதிரி வினா|சமையல் குறிப்பு|மலேசிய|இலங்கை|சிங்கப்பூர்|அமெரிக்க")
WHOLE_STATE = re.compile(r"தமிழக|தமிழ்நாடு|தமிழ்நாட்ட|மாநிலம்|மாநில அளவ|அனைத்து மாவட்ட|38 மாவட்ட|மாவட்டங்கள|இந்திய|நாடு முழு|மத்திய அரசு")
DISTRICTS = ("அரியலூர்", "செங்கல்பட்டு", "கோவை", "கோயம்புத்தூர்", "கடலூர்", "தர்மபுரி", "தருமபுரி", "திண்டுக்கல்", "ஈரோடு", "கள்ளக்குறிச்சி", "காஞ்சிபுரம்", "காஞ்சீபுரம்", "கன்னியாகுமரி", "கரூர்",
             "கிருஷ்ணகிரி", "மதுரை", "மயிலாடுதுறை", "நாகப்பட்டினம்", "நாகை", "நாமக்கல்", "நீலகிரி", "ஊட்டி", "பெரம்பலூர்", "புதுக்கோட்டை", "ராமநாதபுரம்", "ராணிப்பேட்டை", "சேலம்", "சிவகங்கை", "தென்காசி",
             "தஞ்சாவூர்", "தஞ்சை", "தேனி", "தூத்துக்குடி", "திருச்சி", "திருநெல்வேலி", "திருப்பத்தூர்", "திருப்பூர்", "திருவள்ளூர்", "திருவண்ணாமலை", "திருவாரூர்", "வேலூர்", "விழுப்புரம்", "விருதுநகர்",
             "புதுச்சேரி", "காரைக்கால்", "சென்னை")
STATE_BODY = re.compile(r"சென்னை (?:வானிலை|உயர்\s?நீதிமன்ற|ஐ\.?ஐ\.?டி|மண்டல|பல்கலை)|ஐஐடி")


def _place(d):
    """the name at the start of a word with its endings: சேலம் -> சேலத்தில், கரூர் -> கரூரில்"""
    w = re.escape(d[:-2]) + "(?:ம|த்த)" if d.endswith("ம்") else re.escape(d[:-1] if d.endswith("\u0bcd") else d)
    return re.compile(r"(?<![\u0b80-\u0bff])" + w)


_DIST = [(d, _place(d)) for d in DISTRICTS]


def one_district(title):
    """the district a headline is only about ('' = the whole state, several districts, or no place at all)"""
    if WHOLE_STATE.search(title) or STATE_BODY.search(title):
        return ""
    got = [d for d, r in _DIST if r.search(title)]
    return got[0] if len(got) == 1 else ""


DATELINE = re.compile(r"^\s*([\u0b80-\u0bff .]{2,30}?)\s*(?:,[^:\n]{0,20})?:")


# words that show a notice holds for every district although a district's reporter sent it
EVERY_DISTRICT = re.compile(r"மாவட்ட(?:ம்|ங்கள்)?\s*வாரியாக|தேர்வுகள் இயக்கக|\b(?:dge|tnpsc|trb|mrb|tnusrb)\.tn\.(?:gov|nic)\.in|\btnpsc\.gov\.in", re.I)


def district_notice(title, text):
    """the district an ARTICLE is only about, '' = the whole state (owner 30 Dec: a notice of one district's office does not belong on this page).
    Chennai writes for the whole state, and so does a reporter in Theni who tells the last date of the state's own exam ('மாவட்டம் வாரியாக' centres, dge.tn.gov.in)"""
    lead = str(text or "")[:900]
    if WHOLE_STATE.search(str(title or "") + " " + lead) or STATE_BODY.search(lead) or EVERY_DISTRICT.search(str(text or "")):
        return ""
    got = [d for d, r in _DIST if r.search(lead)]
    if len({"கோவை" if d == "கோயம்புத்தூர்" else d for d in got}) != 1 or got[0] == "சென்னை":
        return ""
    m = DATELINE.search(lead)
    if (m and _place(got[0]).search(m.group(1))) or re.search(_place(got[0]).pattern + r"[\u0b80-\u0bff]*\s*மாவட்ட", lead):
        return got[0]
    return ""


def kind_of(title):
    """(kind, '') of a headline that can be statewide useful news, else ('', why)"""
    t = re.sub(r"\s+", " ", str(title or "")).strip()
    kind = next((k for k, w in KINDS if re.search(w, t)), "")
    if not kind:
        return "", "no useful topic"
    if NOT_USEFUL.search(t):
        return "", "talk about a notice, or show business / sport"
    import freshness
    import newsposter
    import topicmix
    if freshness.is_power_cut(t):
        return "", "power cut (the district pages have it)"
    if newsposter.sensitive(t) or (kind not in ("weather", "health") and topicmix.HARD.search(t)):
        return "", "crime / accident / death"
    if topicmix.is_politics(t):
        return "", "party politics"
    d = one_district(t)
    if d and kind != "travel":
        return "", f"only {d} district"
    return kind, ""


JUDGE = """You choose news for "News 360", an Instagram page with useful public information for people in ALL districts of Tamil Nadu. For every headline of the list
decide: statewide = true only when the information itself matters to people in the whole state or in many districts (false: one town, one district, one company, one school, another state or country).
useful = 0-10: 9-10 = people must act or will save the news (job vacancies with an application, a last date, a new government scheme or payment, exam date, school holiday, storm warning);
6-8 = good to know (new rule, price change, special trains, rain forecast); 0-5 = opinion, a demand, praise, a politician's visit or statement, an event, old or unclear news, clickbait without a fact.
same = the number of an EARLIER headline of the list that tells the same news, else 0.
Return ONLY JSON: {"list": [{"n": 1, "statewide": true, "useful": 8, "same": 0}, ...]} with every headline once."""


def judge(items, ask=None):
    """{index: useful 0-10} by a FREE model; statewide false or a repeat = 0. {} = no model answered: nothing is posted unrated, the next run asks again"""
    if not items:
        return {}
    try:
        if ask is None:
            import llm
            ask = lambda s, u: llm.ask_json(s, u, light=True)      # noqa: E731
        got = ask(JUDGE, "\n".join(f"{i}. {x['title'][:150]}" for i, x in enumerate(items, 1)))
        got = got[0] if isinstance(got, tuple) else got
        out = {}
        for r in got.get("list") or []:
            n = int(r.get("n") or 0) - 1
            if 0 <= n < len(items):
                out[n] = 0 if not r.get("statewide") or 0 < int(r.get("same") or 0) < n + 1 else max(0, min(10, int(r.get("useful") or 0)))
        if len(out) >= len(items) / 2:
            return out
        log(f"statewide: the free model rated only {len(out)} of {len(items)} headlines - the next run asks again")
    except Exception as e:
        log("statewide: no free model rated the headlines, the next run asks again:", str(e)[:120])
    return {}


def found(c, now):
    """every fresh headline of the papers' sitemaps and of the searches"""
    import allnews
    import sitemaps
    notes, out = [], []
    try:
        out += sitemaps.items(lambda t, u: bool(kind_of(t)[0]), notes, limit=200)
    except Exception as e:
        log("statewide: news sitemaps not read:", str(e)[:100])
    for q in c.get("searches") or []:
        for fn in (allnews.from_google, allnews.from_bing):
            try:
                got = [x for x in fn(q) if allnews.tamil_outlet(x)]
            except Exception:
                continue
            if got:
                out += got
                break
    log("statewide:", "; ".join(notes), f"- {len(out)} headlines with the searches")
    return [x for x in out if pcnews.fresh_enough(x, now, float(c["max_hours"]))]


def today_kinds(st, now):
    out = {}
    for r in pcnews.news_rows(st):
        if str(r.get("at") or "")[:10] == now.date().isoformat():
            out[r.get("kind")] = out.get(r.get("kind"), 0) + 1
    return out


def rows_of(st):
    return [{"story_id": r.get("story"), "headline_ta": r.get("headline"), "source": r.get("source"), "researched": r.get("at"), "reel_script": r.get("reel_script") or ""}
            for r in st.get("news") or []]


def choose(st, c, now, items=None, ask=None):
    """[item with kind, useful] - best first; a headline already posted, seen as not useful, or of a kind whose day is full is left out"""
    import collect
    rows, seen, tries, full = rows_of(st), st.setdefault("news_seen", {}), st.get("news_tries") or {}, today_kinds(st, now)
    good, titles = [], []
    for it in items if items is not None else found(c, now):
        t = re.sub(r"\s+", " ", str(it.get("title") or "")).strip()
        u = str(it.get("url") or "").split("#")[0]
        key = hashlib.sha1(t.encode()).hexdigest()[:16]
        kind, _ = kind_of(t)
        if not kind or not u or key in seen or int(tries.get(key) or 0) >= int(c["write_tries"]) or full.get(kind, 0) >= int(c["kind_max"].get(kind, 2)):
            continue
        if any(t == x or collect.same_news(t, x) for x in titles) or pcnews.is_posted(u, t, rows):
            continue
        titles.append(t)
        good.append(dict(it, title=t, url=u, key=key, kind=kind))
    good.sort(key=lambda x: str(x.get("published") or ""), reverse=True)
    good = good[:60]
    rate = judge(good, ask)
    for i, x in enumerate(good):
        x["useful"] = rate.get(i, 0)
        if i in rate and x["useful"] < int(c["useful_min"]):
            seen[x["key"]] = now.date().isoformat()
    good = [x for x in good if x["useful"] >= int(c["useful_min"])]
    if items is None:      # owner 31 Dec: the 4 PM mail lists what was found and not posted
        pcnews.day_list("news360tn", good, now)
    good.sort(key=lambda x: (x["useful"] - 1.5 * full.get(x["kind"], 0), str(x.get("published") or "")), reverse=True)      # the day stays mixed
    return good


# ---------------------------------------------------------------- the text
WRITE = pcnews.WRITE
for _a, _b in (("You write Tamil local news for the Instagram page \"{label}\" ({en} district, {ta}).",
                "You write useful public information in Tamil for the Instagram page \"{label}\" ({en}), read by people in every district of {ta}."),
               ("the town / village first, ends with what happened", "names WHO can use it and WHAT is offered, decided or changed, with the key number or the last date"),
               ("\"<town or village in English>, {en} district\"", "\"Tamil Nadu\""),
               ("town / village in Tamil", "always தமிழ்நாடு"),
               ("the place and what happened, a complete phrase", "what is offered or changed, a complete phrase"),
               ("Tamil, 60-120 words, every fact of the article in full sentences",
                "Tamil, 70-150 words in short full sentences, one fact in each, EVERY useful fact of the article: who can apply or benefits, number of posts, qualification, age limit, salary or amount, fee, "
                "documents, first and last date, where and how to apply, official website and help number. No opinion, no praise, no politician's quote. Never leave out a date or a condition")):
    if _a not in WRITE:
        raise RuntimeError("statewide: the writer prompt of pcnews.py was changed - adapt WRITE here: " + _a[:60])
    WRITE = WRITE.replace(_a, _b)


def page(c):
    return {"label": c["label"], "district_ta": c["district_ta"], "district_en": c["district_en"], "hashtags": c["hashtags"]}


WRITE = WRITE.replace("Return ONLY one JSON object with these keys:",
                      "DATES: today's date and the PUBLISHED date are only for your orientation - never write one of them as the day of an announcement, a payment or an order "
                      "unless the ARTICLE itself gives that day.\nReturn ONLY one JSON object with these keys:")
# checks of the district reels that cannot be met here: the place is always the whole state (an article rarely writes the word தமிழ்நாடு), and a poster has
# no voice (first spoken sentence, English letters such as TNPSC). Facts, numbers, names, dates, language and the fact check hold a news as on every page
NOT_HERE = re.compile(r"^not grounded: location '(?:தமிழ்நாடு|தமிழகம்)' is not in the article|^reel_script sentence 1 |^reel_script must have no English letters")


def write(c, art, rows):
    """(story, '') or (None, why) - pcnews.write_story with the statewide writer prompt, without the checks of NOT_HERE"""
    old, check = pcnews.WRITE, pcnews.blocking
    pcnews.WRITE, pcnews.blocking = WRITE, lambda errs: [e for e in check(errs) if not NOT_HERE.search(str(e))]
    try:
        return pcnews.write_story(c["key"], page(c), art, rows)
    finally:
        pcnews.WRITE, pcnews.blocking = old, check


SHARE = "📤 பலருக்கும் பயன்படும் தகவல் - ஷேர் பண்ணுங்க"      # the district pages ask 'your town?'


def caption(c, row):
    return pcnews.news_caption(page(c), row).replace(pcpages.SHARE_CALL, SHARE)


# ---------------------------------------------------------------- the poster
THEME = {"job": "jobs", "school": "education", "weather": "rain", "travel": "train", "money": "business", "health": "health", "govt": "government"}      # opening pictures of the reels, by kind
TOPIC = {"job": "வேலைவாய்ப்பு", "school": "பள்ளி", "weather": "மழை", "travel": "ரயில்", "money": "வணிக", "health": "சுகாதார", "govt": "நலத்திட்ட"}      # the word that finds the owner's topic picture of a kind
POSTER_ASK = ("One picture stands above the text of an information poster; it is a symbol of the subject, not a proof photo, and its top or bottom is cut away. Give each picture a mark 0-100: "
              "90-100: it shows the subject of this news (the scheme, exam, train, office, goods or weather it is about). 75-89: a reader finds it natural for this news and nothing in it is wrong. "
              "Below 60: another subject, or something the news does not say or contradicts (an accident, an arrest, a fire, a party, another vehicle or crop, a signboard of another office or place). ")


def reel_picture(row, kind=""):
    """(file name, bytes) of a picture made for the reels (the library, 1080 x 1920) that suits this news, ('', None) = none. The poster cuts it to its own shape
    (newsposter.photo). owner 29 Dec: the pictures of the reels are used on this page too. A reel needs 90 of 100 for a scene; a poster needs "picture_match"."""
    import imagelib as L
    c, k = cfg(), L.settings()
    if not k["on"] or os.environ.get("IMAGE_LIBRARY") == "0" or not os.environ.get("GEMINI_API_KEY"):
        return "", None
    k = dict(k, rest_days=int(c["picture_rest_days"]))
    head, where, d = row["headline_ta"], L.pages(PAGE_NAME), L.used()
    some = L.candidates(k, head, where) + L.openings(k, head, where)
    rested = lambda f: all(f"{p}|{f}" not in d or L._days_ago(d[f"{p}|{f}"]) >= k["rest_days"] for p in where)      # noqa: E731
    some += [r for r in L.rows(k) if r.get("theme") == THEME.get(kind, "-") and rested(r["file"])]
    some = list({r["file"]: r for r in some}.values())[:8]
    best = L._look(k, some, head, row["headline_en"], time.time() + L.BUDGET, int(c["picture_match"]), POSTER_ASK) if some else []
    if not best:
        return "", None
    r = best[0][1]
    return r["file"], L._picture(k, "pictures", r["file"], r.get("release", ""))


def picture(row, story, work, kind=""):
    """(jpg or None): a picture of the reels that suits this news, else a new one from the free sources, else the owner's picture of the topic;
    None = the poster is made without a photo"""
    import newsposter
    scene = next((s.strip() for s in str(story.get("prompts") or "").split("\n---\n") if s.strip()), "")
    name, data = "", None
    try:
        name, data = reel_picture(row, kind)
        log("statewide: picture of the reels:", name or "none suits")
    except Exception as e:
        log("statewide: the pictures of the reels could not be read:", str(e)[:150])
    try:
        if data is None:
            if not scene:
                raise ValueError("the writer gave no scene")
            data = pcnews.new_picture(scene, row["headline_en"], 0, poster=True)
        work.mkdir(parents=True, exist_ok=True)
        f = work / "picture.png"
        f.write_bytes(data)
        if name:
            import imagelib
            imagelib.mark(name, PAGE_NAME)
        return f
    except Exception as e:
        log("statewide: no new picture, the topic picture is used:", str(e)[:150])
        return newsposter.topic_picture(row["headline_ta"], row["story_id"], work) or newsposter.topic_picture(TOPIC.get(kind, ""), row["story_id"], work)


def poster(c, row, story, art, work, ask=None, kind="", recent=()):
    """[jpg, ...] 1 to 3 pages; raises when the text cannot be shown well"""
    import newsposter
    import post
    if ask is None and os.environ.get("GEMINI_API_KEY"):
        import llm
        ask = lambda s, u: llm.ask_json(s, u, light=True)      # noqa: E731
    d = newsposter.content(row["headline_ta"], row["caption"], c["district_ta"], newsposter.date_of(row["caption"]) or post.chip_date(row), row["story_id"][-4:], row["category"], "", ask,
                           page=c["key"], paper=post.poster_paper(row))
    pic = picture(row, story, work, kind)
    if pic:
        d["pic"], d["oy"] = newsposter.photo(pic)
        d["ai"] = True
    d["recent"] = [r["design"] for r in reversed(recent) if r.get("design")][:4]      # not the same design again
    jpgs = newsposter.render(d, work / "poster")
    row["design"] = d.get("design") or ""
    log(f"statewide: poster of {len(jpgs)} page(s), {len(d['points'])} points, text from {d['how']}, look {d.get('design')}")
    return jpgs


# ---------------------------------------------------------------- posting
def _ready(cid, tok, wait=300):
    end = time.time() + wait
    while time.time() < end:
        s = pcpages._ig("GET", cid, tok, fields="status_code").get("status_code")
        if s == "FINISHED":
            return cid
        if s in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the post ({s})")
        time.sleep(5)
    raise RuntimeError(f"Instagram still processing the post after {wait // 60} minutes")


def _account(key, handle=""):
    """(token, account id) of the account `handle` (default: this page)"""
    tok = pcpages.ig_token(key)
    pcpages.ig_token_days(key, tok)
    me = pcpages._ig("GET", "me", tok, fields="user_id,username")
    handle = handle or cfg()["handle"]
    if str(me.get("username")) != handle:      # the token of another page saved by mistake must never post there
        raise RuntimeError(f"access token of @{me.get('username')}, not of @{handle} - nothing posted")
    return tok, me.get("user_id") or me.get("id")


def _pictures(key, uid, tok, jpgs, cap):
    """the waiting post: one picture, or 2-3 pictures as a carousel"""
    import r2host
    urls = [r2host.put_file(j, "image", key) for j in jpgs]
    if len(urls) == 1:
        return _ready(pcpages._ig("POST", f"{uid}/media", tok, image_url=urls[0], caption=cap)["id"], tok)
    kids = [_ready(pcpages._ig("POST", f"{uid}/media", tok, image_url=u, is_carousel_item="true")["id"], tok) for u in urls]
    return _ready(pcpages._ig("POST", f"{uid}/media", tok, media_type="CAROUSEL", children=",".join(kids), caption=cap)["id"], tok)


def _publish(uid, tok, cid):
    """(media id, link)"""
    mid = pcpages._ig("POST", f"{uid}/media_publish", tok, creation_id=cid)["id"]
    try:
        link = pcpages._ig("GET", mid, tok, fields="permalink").get("permalink") or ""
    except Exception:
        link = ""
    return mid, link


def post_pictures(key, jpgs, cap, handle=""):
    """(media id, link): one picture, or 2-3 pictures as a carousel, with the Instagram-login token of the account `handle` (default: this page)"""
    tok, uid = _account(key, handle)
    return _publish(uid, tok, _pictures(key, uid, tok, jpgs, cap))


def slides(c, jpgs, work, kind="", recent=()):
    """(mp4, music track) of the poster pages, ('', '') = switched off or not made (the pages then go out as pictures)"""
    if not c.get("as_reel"):
        return "", ""
    try:
        import slidereel
        mp4, track = slidereel.make(jpgs, work / "reel.mp4", float(c.get("slide_seconds") or 5), kind, zlib.crc32(work.name.encode()), [r["track"] for r in reversed(recent) if r.get("track")])
        log(f"statewide: reel of {len(jpgs)} page(s), {len(jpgs) * float(c.get('slide_seconds') or 5):g} s, music {track}")
        return mp4, track
    except Exception as e:
        print("::warning::statewide: reel not made, the pages go out as pictures:", str(e)[:250], flush=True)
        return "", ""


def post_reel(key, mp4, jpgs, cap):
    """(media id, link, "reel" or "pictures"): the video; the pages as pictures when Instagram does not take the video. Only a video that is NOT
    published yet is replaced by pictures, so a news never goes out twice"""
    import r2host
    tok, uid = _account(key)
    try:
        url = r2host.put_file(mp4, "video", key)
        cid, how = _ready(pcpages._ig("POST", f"{uid}/media", tok, media_type="REELS", video_url=url, caption=cap, share_to_feed="true", thumb_offset="1000")["id"], tok, 420), "reel"
    except Exception as e:
        if pcpages.token_problem(e):
            raise
        print("::warning::statewide: Instagram did not take the reel, the pages go out as pictures:", str(e)[:250], flush=True)
        cid, how = _pictures(key, uid, tok, jpgs, cap), "pictures"
    return (*_publish(uid, tok, cid), how)


# ---------------------------------------------------------------- the run
def article(it):
    """the article of a found headline ({} = not readable); a Google link is turned into the paper's own link first"""
    import allnews
    u = it["url"]
    if "news.google.com" in u:
        u = allnews.resolve(u)
        if not u or "news.google.com" in u:
            return {}
    u = u.split("#")[0].split("?")[0].rstrip("/")
    a = allnews.article_any(u) or {}
    title = re.sub(r"\s+", " ", str(a.get("title") or it["title"])).strip()
    return dict(a, url=u, title=pcpages.modern_ta(title), text=pcpages.modern_ta(a.get("text")), source=it.get("source") or a.get("source") or "",
                published=a.get("published") or it.get("published") or "")


def run(c=None, dry=None, now=None):
    """0 or 1 news made and posted"""
    c, dry, now = c or cfg(), DRY if dry is None else dry, now or pcpages.now_ist()
    key = c["key"]
    st = pcpages.load_state(key)
    ok, why = pcnews.room(st, now, c)
    if not ok and not dry:
        log(f"statewide: nothing now - {why}")
        return 0
    got = choose(st, c, now)
    log(f"statewide: {len(got)} useful headlines: " + " | ".join(f"{x['kind']} {x['useful']} {x['title'][:50]}" for x in got[:8]))
    if not dry:
        pcpages.save_state(key, st)
    rows, opened, written, began = rows_of(st), 0, 0, time.time()
    for it in got:
        if opened >= int(c["open_max"]) or written >= int(c["run_tries"]) or time.time() - began > 60 * float(c["run_minutes"]):
            break
        opened += 1

        def skip(why, lasting=True):
            log(f"statewide: skipped - {why}: {it['title'][:70]}")
            if lasting:
                st.setdefault("news_seen", {})[it["key"]] = now.date().isoformat()
        try:
            art = article(it)
        except Exception as e:
            skip("not opened " + str(e)[:80], False)
            continue
        if len(str(art.get("text") or "")) < 300:
            skip("article too short or not readable")
            continue
        if not pcnews.fresh_enough(art, now, float(c["max_hours"])):
            skip("old article")
            continue
        if pcnews.is_posted(art["url"], art["title"], rows):
            skip("already posted")
            continue
        kind, why = kind_of(art["title"]) if re.search(r"[\u0b80-\u0bff]", art["title"]) else (it["kind"], "")
        if not kind and why != "no useful topic":
            skip(why)
            continue
        near = "" if kind == "travel" or it["kind"] == "travel" else district_notice(art["title"], art["text"])
        if near:      # owner 30 Dec: a district's own news belongs to that district's page only
            skip(f"a notice of {near} district only")
            continue
        written += 1
        story, why = write(c, art, rows)
        if not story:
            log(f"statewide: not written - {why[:160]}")
            if not why.startswith("not written:"):      # no model answered = tried again later
                st.setdefault("news_tries", {})[it["key"]] = int((st.get("news_tries") or {}).get(it["key"]) or 0) + 1
            continue
        row = pcnews.news_row(key, page(c), story, art, it["kind"], it["useful"])
        row["story_id"] = row["story_id"].replace(key.upper() + "-NW", "TN")
        try:
            jpgs = poster(c, row, story, art, OUT / row["story_id"], kind=it["kind"], recent=(st.get("news") or [])[-8:])
        except Exception as e:
            log("statewide: poster not made:", str(e)[:200])
            st.setdefault("news_tries", {})[it["key"]] = int((st.get("news_tries") or {}).get(it["key"]) or 0) + 1
            continue
        cap = caption(c, row)
        mp4, track = slides(c, jpgs, OUT / row["story_id"], it["kind"], (st.get("news") or [])[-40:])
        if dry:
            (OUT / row["story_id"] / "caption.txt").write_text(cap, encoding="utf-8")
            log(f"statewide: DRY - nothing posted: {mp4 or jpgs}")
            return 1
        rec = {"story": row["story_id"], "kind": it["kind"], "score": it["useful"], "headline": row["headline_ta"], "source": art["url"], "reel_script": row["reel_script"], "pages": len(jpgs), "design": row.get("design") or "",
               "at": pcpages.now_ist().isoformat(timespec="seconds"), "ig": "", "fb": "", "errors": []}
        try:
            if mp4:
                mid, link, rec["format"] = post_reel(key, mp4, jpgs, cap)
                rec["track"] = track
            else:
                (mid, link), rec["format"] = post_pictures(key, jpgs, cap), "pictures"
        except Exception as e:
            log("statewide: not posted to Instagram:", str(e)[:250])
            if not pcpages.token_problem(e):
                st.setdefault("news_tries", {})[it["key"]] = int((st.get("news_tries") or {}).get(it["key"]) or 0) + 1
            pcpages.save_state(key, st)
            return 0
        rec["ig"], rec["at"] = link or mid, pcpages.now_ist().isoformat(timespec="seconds")
        pcpages.link_record(rec, mid, row)      # owner 31 Dec
        st.setdefault("news", []).append(rec)
        pcpages.save_state(key, st)
        log(f"statewide: posted {rec['ig']}")
        pcpages.first_comment(key, mid, row)
        return 1
    if not dry:
        pcpages.save_state(key, st)
    return 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "run"
    c = cfg()
    if cmd == "live":
        print(f"live={int(bool(c.get('on') and pcpages.ig_token(c['key'])))}")
    elif cmd == "find":
        for x in choose(pcpages.load_state(c["key"]), c, pcpages.now_ist()):
            print(x["useful"], x["kind"], str(x.get("published"))[:16], x["title"][:110], x["url"][:90])
    elif c.get("on"):
        run(c)
    else:
        log("statewide: switched off in poster/statewide.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
