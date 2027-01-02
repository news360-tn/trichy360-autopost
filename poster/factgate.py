"""Last gate before a reel is built and posted: re-read the story's SOURCE article and fact-check the spoken script, headline and caption
against it with a model (independent of the writer's own check). Returns blocking problems; '' list = fine / could not check."""
import datetime, json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "research_free"))

SOFT = ("caption mentions", "date '", "posting date", "promotional", "follow line", "த்ரீ சிக்ஸ்டி", "follow ", "page is not mentioned", "date of posting", "missing", "misses", "omit", "not mentioned in the draft", "could not be run")      # an omission is not a false statement: never blocks


def _body(cap):
    """caption without the footer (the 📍 place | posting-date line, follow line, hashtags): the posting date is not a claim from the article"""
    keep = []
    for ln in (cap or "").split("\n"):
        t = ln.strip()
        if t.startswith("\U0001F4CD") or t.startswith("#") or "Follow" in t:
            continue
        keep.append(ln)
    return "\n".join(keep).strip()


IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
DAY_DATE = re.compile(r"(இன்று|நாளை)\s*\(\s*(" + "|".join(MONTHS) + r")\s*(\d{1,2})\s*\)")


def main_towns(head, text):
    """owner 2 Jan 2027 (Karur RN-908, posted five hours late): [(town, its English name, areas)] - a power-cut headline names the well-known town the
    areas belong to (research_free/towns.json, owner 22 Dec) although the notice names only the area ('தென்னிலை' near அரவக்குறிச்சி)"""
    import cuttown
    told = lambda name, t: re.search(r"(?<![\u0B80-\u0BFF])" + re.escape(name[:-2] if name.endswith("ம்") else name.rstrip("்ு")), t)      # noqa: E731
    head, text = str(head or "").split(": ")[0], str(text or "").replace("ா்", "ர்")
    out = []
    for dist in cuttown.data()["districts"].values():
        for t in dist.get("towns") or []:
            if len(t["ta"]) < 5 or not told(t["ta"], head) or told(t["ta"], text):
                continue
            near = [n for n in t.get("near") or [] if len(n) > 4 and told(n, text)]
            if near:
                out.append((t["ta"], str(t.get("en") or ""), near[:6]))
    return out


def town_known(probs, row, title, text):
    """the checker's flags without those that only say that the notice does not name the main town of its areas"""
    try:
        head = str(row.get("headline_ta") or "")
        towns = main_towns(head, f"{title} {text}") if re.search(r"மின்\s*தடை", head) else []
        fine = [p for p in probs if any(t in p or (en and en.lower()[:7] in p.lower()) for t, en, _ in towns)
                and re.search(r"location|area|place|mention|identif|specif", p, re.I) and not re.search(r"\d|\btime|\bdate|hours?\b", p, re.I)]
        if fine:
            print(f"factgate: {len(fine)} flag(s) dropped - the headline names the main town of the areas (towns.json)", *fine, sep="\n  ")
        return [p for p in probs if p not in fine]
    except Exception as e:
        print("factgate: main towns not read:", str(e)[:100])
        return probs


def cut_note(row, title, text, published="", today=None):
    """owner 23 Dec (power cut posted as '<district> மாவட்டம் பல பகுதிகளில் நாளைய மின்தடை' on the cut day): the notice was written a day
    earlier, so its 'நாளை' and 'many areas' made the checker rewrite our town-led 'இன்று' headline. A power-cut headline the code built
    (main town / area first, day word and date right for today) is explained to the checker in this note; '' for anything else."""
    try:
        head = str(row.get("headline_ta") or "")
        m = DAY_DATE.search(head)
        if not m or not re.search(r"மின்\s*தடை", head):
            return ""
        today = today or datetime.datetime.now(IST).date()
        day = today + datetime.timedelta(days=0 if m.group(1) == "இன்று" else 1)
        if (MONTHS[day.month - 1], day.day) != (m.group(2), int(m.group(3))):
            return ""
        import cuttown, freshness
        if cuttown.district_lead(head):
            return ""
        pub = row.get("published") or published
        cut_day = getattr(freshness, "cut_day", None) or __import__("powercut_compat").cut_day      # Namakkal keeps it there
        noticed = cut_day(title, pub)[0] if pub else None
        printed = rf"(?<!\d)0?{day.day}[./-]0?{day.month}(?!\d)|{MONTHS[day.month - 1]}\s*{day.day}(?!\d)|(?<!\d){day.day}\s*(?:ஆம்|ம்)\s*தேதி"
        if noticed != day and not re.search(printed, f"{title} {text}"):
            return ""      # the article does not give this day: the checker judges the date itself
        towns = "".join(f"{', '.join(near)} belongs to {t} ({en}), its main town (checked in our list of towns): naming {t} in the headline, script, slides "
                        "and caption is correct although the article does not name it. " for t, en, near in main_towns(head, f"{title} {text}"))
        return (f"NOTE (verified, not part of the article): today is {today:%d %B %Y}. The power cut in this article is on {day:%d %B %Y}. "
                f"The article was written earlier, so its word for 'tomorrow' is out of date: '{m.group(1)}' in the draft is correct. "
                "A headline or opening sentence that names one main town or area of the article's area list is correct: never ask for the "
                "district name or 'many areas' in its place. " + towns + "\n\n")
    except Exception as e:
        print("factgate: power-cut note skipped:", str(e)[:100])
        return ""


def keep_cut_lead(row, r):
    """the corrected draft with the code-built parts of a power cut put back: headline, cover lines, first spoken sentence, caption line 1.
    The second check still reads them, so a really wrong one holds the story instead of being posted."""
    out = dict(r, tamil_headline=row.get("headline_ta", ""))
    old = json.loads(row["slides_spec"]) if row.get("slides_spec") else {}
    new = r.get("slides_spec")
    new = json.loads(new) if isinstance(new, str) else dict(new or {})
    new.update({k: old[k] for k in ("cat", "loc", "hl1", "hl2", "box") if old.get(k)})
    out["slides_spec"] = new
    first = re.split(r"(?<=[.!?])\s+", str(row.get("reel_script") or "").strip())[0]
    rest = re.split(r"(?<=[.!?])\s+", str(r.get("reel_script") or "").strip(), maxsplit=1)[1:]
    if first:
        out["reel_script"] = " ".join([first] + rest)
    head_line = str(row.get("caption") or "").split("\n")[0]
    if head_line and r.get("caption"):
        out["caption"] = "\n".join([head_line] + str(r["caption"]).split("\n")[1:])
    return out


def _cut_for_check(d):
    """share / follow lines and the area count of a power cut are not claims of the article"""
    try:
        import cutshare, viral
        return viral.for_check(cutshare.for_check(d))
    except Exception:
        return d


def check(row):
    if "backend owner text" in str(row.get("notes") or "").lower():      # owner 28 Nov: the owner typed this news in the backend - his own words are not checked against a linked article
        return []
    url = (row.get("source") or "").strip()
    if not url.startswith("http") or not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("NVIDIA_API_KEY") and not os.environ.get("GEMINI_API_KEY") and not os.environ.get("GROQ_API_KEY") and not os.environ.get("SARVAM_API_KEY"):
        return []
    try:
        import allnews, run
        a = allnews.article_any(url)
        text = a.get("text", "") if isinstance(a, dict) else (a[-1] if isinstance(a, (tuple, list)) else str(a or ""))
        title = a.get("title", "") if isinstance(a, dict) else ""
        if not text or len(text) < 200:
            print("factgate: article text not available - not blocking")
            return []
        d = {"tamil_headline": row.get("headline_ta", ""), "reel_script": row.get("reel_script", ""),
             "slides_spec": json.loads(row["slides_spec"]) if row.get("slides_spec") else "", "caption": _body(row.get("caption", ""))}
        try:      # owner 13 Dec: power-cut share lines / area count are not claims; a merged story is checked against all its notices
            import cutshare
            d = cutshare.for_check(d)
            import viral      # owner 13 Dec: the send / save / follow-up lines are not claims
            d = viral.for_check(d)
            import re as _re
            m_ = _re.search(r"merged power-cut notices:\s*((?:https?://\S+\s*)+)", str(row.get("notes") or ""))
            for u_ in (m_.group(1).split() if m_ else [])[:4]:
                try:
                    a_ = allnews.article_any(u_)
                    text += "\n\n" + ((a_.get("title", "") + "\n" + a_.get("text", "")) if isinstance(a_, dict) else "")
                except Exception:
                    pass
        except Exception as e:
            print("factgate: power-cut extras not applied:", str(e)[:100])
        text = cut_note(row, title, text, a.get("published", "") if isinstance(a, dict) else "") + text
        pub = (a.get("published") if isinstance(a, dict) else "") or row.get("published") or ""
        probs = run.factcheck(d, {"title": title or row.get("headline_ta", ""), "text": text, "published": pub, "url": url})
        probs = [p for p in probs if not any(w in p.lower() for w in SOFT)]
        probs = town_known(probs, row, title, a.get("text", "") if isinstance(a, dict) else text)
        return confirm(probs, title, text) if probs else []
    except Exception as e:
        print("factgate unavailable - not blocking:", str(e)[:150])
        return []


CONFIRM = """You are a strict senior news editor. A first checker listed possible factual problems in a draft; first checkers often misread. For EACH problem, find the exact sentence in the ARTICLE that proves it. The fixed closing line "மேலும் செய்திகளுக்கு திருச்சி த்ரீ சிக்ஸ்டி பக்கத்தை பின்தொடருங்கள்", the caption footer and hashtags are never problems. Wording choices (e.g. மூதாட்டி for an elderly woman) are not problems. Only a wrong name, number, place, date, cause or event that contradicts the article is real.
Return ONLY JSON: {"results":[{"n":1,"real":true|false,"quote":"article sentence that proves it, or empty"}]}"""


def confirm(probs, title, text):
    """second, independent opinion: keep a problem only when the model can quote the article sentence that proves it.
    If the second opinion cannot run, keep all problems (never post on doubt)."""
    try:
        import llm
        user = "ARTICLE:\n" + title + "\n" + text[:6000] + "\n\nPROBLEMS:\n" + "\n".join(f"{i+1}. {p}" for i, p in enumerate(probs))
        try:
            r, m = llm.ask_json(CONFIRM, user, light="check")          # free models first; Claude only when they are not available
        except Exception:
            if not llm.claude_available():
                return probs
            r, m = llm.ask_claude(CONFIRM, user, max_tokens=1500)
        res = r.get("results") if isinstance(r, dict) else None
        if not res:
            return probs
        keep = []
        for i, p in enumerate(probs):
            x = next((y for y in res if y.get("n") == i + 1), None)
            if x is None or (x.get("real") and (x.get("quote") or "").strip()):
                keep.append(p)
        print(f"factgate confirm by {m}: {len(probs)} flagged -> {len(keep)} confirmed")
        return keep
    except Exception as e:
        print("factgate confirm unavailable - keeping the flags:", str(e)[:120])
        return probs


FIX = """You are a senior Tamil news editor. You get an ARTICLE, a DRAFT (JSON) and a list of CONFIRMED factual problems in the draft.
Return the SAME JSON object (same keys, same structure) with ONLY those problems corrected: remove each invented detail, or change it to exactly what the ARTICLE says.
Never add a fact that is not in the ARTICLE. An office, a release, an arrest, a case or an order is told only as the ARTICLE tells it. Keep everything else unchanged, keep the closing follow sentence of reel_script, keep the slide character limits.
Output ONLY the JSON object."""


def fix(row, probs):
    """confirmed problems: ask a model to correct ONLY those claims, then check the corrected text again.
    Returns the corrected fields (dict) when the second check is clean, else None (the story is held, never posted with a false fact)."""
    try:
        import allnews, run, llm
        a = allnews.article_any(row["source"].strip())
        title, text = a.get("title", ""), a.get("text", "")
        d = {"tamil_headline": row.get("headline_ta", ""), "reel_script": row.get("reel_script", ""),
             "slides_spec": json.loads(row["slides_spec"]) if row.get("slides_spec") else "", "caption": row.get("caption", "")}
        note = cut_note(row, title, text, a.get("published", ""))
        text = note + text
        try:      # owner 29 Dec: this rewrite put நேற்று back into 37 posts of one week
            import daynote
            days = "" if note else daynote.day_lines(dict(a, published=a.get("published") or row.get("published") or "", url=row["source"].strip()))
        except Exception:
            days = ""
        if not note and not re.search(r"மின்\s*(?:தடை|நிறுத்த)", f"{title} {d['tamil_headline']}"):      # a power cut keeps its 'நாளை (டிசம்பர் 30)'
            days = (days + "\n" if days else "") + ("DAYS IN THE DRAFT: never write நேற்று, இன்று or நாளை. A day is written as its date (as the DAY WORDS "
                                                     "line gives it) or it is left out.")
        user = (days + "\n\n" if days else "") + "ARTICLE:\n" + title + "\n" + text[:6000] + "\n\nPROBLEMS:\n" + "\n".join(f"- {p}" for p in probs) + "\n\nDRAFT:\n" + json.dumps(d, ensure_ascii=False)
        for k in range(2):
            try:
                r, m = llm.ask_json(FIX, user, light=True) if k == 0 else llm.ask_claude(FIX, user, max_tokens=5000)
            except Exception as e:
                print(f"factgate fix {k + 1} unavailable:", str(e)[:120])
                continue
            if not isinstance(r, dict) or not all(r.get(x) for x in ("reel_script", "slides_spec")):
                continue
            if note:
                r = keep_cut_lead(row, r)
            chk = {"tamil_headline": r.get("tamil_headline") or d["tamil_headline"], "reel_script": r["reel_script"],
                   "slides_spec": r["slides_spec"], "caption": _body(r.get("caption") or d["caption"])}
            left = [p for p in run.factcheck(_cut_for_check(chk) if note else chk, {"title": title, "text": text, "published": a.get("published") or row.get("published") or "", "url": row["source"].strip()}) if not any(w in p.lower() for w in SOFT)]
            left = town_known(left, row, title, a.get("text", ""))
            left = confirm(left, title, text) if left else []
            print(f"factgate fix by {m}: {len(left)} problems left")
            if not left:
                return {"headline_ta": chk["tamil_headline"], "reel_script": r["reel_script"], "caption": r.get("caption") or d["caption"],
                        "slides_spec": json.dumps(r["slides_spec"], ensure_ascii=False) if isinstance(r["slides_spec"], dict) else r["slides_spec"]}
    except Exception as e:
        print("factgate fix failed:", str(e)[:150])
    return None
