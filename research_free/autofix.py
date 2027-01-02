"""owner 24 Nov ("post immediately all the news - daily some problem found"): a news HELD by the fact-check (a detail that is not in
the article: a wrong age / name, an invented date ...) is written again from its source article. The writer is told the exact problems
of the first version; the new draft goes through the same writer checks and the same posting hold rules (poster/post.py news_hold).
Only a draft with NO fact problem left is saved to poster/fixed/<story>.json - the posting job then posts that corrected text
(poster/post.py apply_fixes). Today's and yesterday's news only, at most 2 tries per news, AUTOFIX_MAX news per run. Never prints a key.

owner 27 Nov ("do not miss power cut news"): held POWER CUTS were never fixed - the free writers answered 429 / 413 and the run stopped
at the first news every time. Now: power cuts first, judged by their CUT day (not the day the paper printed them), 3 tries, and on the
pages that keep autofix free (AUTOFIX_CLAUDE=power_cut) the paid Claude backup may answer only for a power cut, when every free
writer failed (needs ANTHROPIC_API_KEY; every other news stays free-models-only). A writer that refuses ONE news (413 too large, 400) no longer stops the run - only a rate limit / quota does.
`python autofix.py powercut` = power cuts only (run by .github/workflows/powercut.yml right after writing)."""
import datetime
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "poster"))
import allnews      # noqa: E402
import collect      # noqa: E402
import llm      # noqa: E402
import freshness      # noqa: E402
import post      # noqa: E402
import run      # noqa: E402

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
FIX = ROOT / "poster" / "fixed"
TRIES = FIX / "_tries.json"
MAX_TRIES = 2
MAX_TRIES_POWER_CUT = 3
BUSY = re.compile(r"\b429\b|quota|rate.?limit|too many requests|resource.?exhausted", re.I)
MAX_PER_RUN = int(os.environ.get("AUTOFIX_MAX", "6") or 6)


def log(*a):
    print(datetime.datetime.now(IST).strftime("%H:%M:%S"), *a, flush=True)


def images_of(row):
    return [u for u in re.split(r"[\s,]+", str(row.get("images") or "")) if u.startswith("http")]


def problems_of(row):
    v = str(row.get("verification") or "")
    return v.split("problems:", 1)[1].strip() if "problems:" in v else v


POWER_CUT = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்த|மின்\s*வெட்டு|power\s*(cut|shut)", re.I)


def is_power_cut(row):
    texts = (row.get("headline_ta"), row.get("headline_en"), row.get("category"))
    if hasattr(freshness, "is_power_cut"):
        return freshness.is_power_cut(*texts)
    return bool(POWER_CUT.search(" ".join(str(t or "") for t in texts)))      # Namakkal's freshness.py has no is_power_cut


def power_cut_still_ahead(row, now):
    """a held power cut is worth fixing until its cut is over (it may be printed 2 days before the cut day)"""
    head = f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}"
    if freshness.power_cut_over(row.get("headline_ta"), row.get("headline_en"), row.get("published"), now):
        return False
    if hasattr(freshness, "cut_day"):
        day, _ = freshness.cut_day(head, row.get("published"))
    else:
        pub = freshness.pub_date(row.get("published"))
        ds = list(freshness.dates_in(head, now.date()))
        for d_, m_, y_ in re.findall(r"(?<![\d.])(\d{1,2})[./-](\d{1,2})[./-](20\d\d|\d\d)(?![\d.])", head):      # '27.11.26'
            try:
                ds.append(datetime.date(int(y_) + (2000 if len(y_) == 2 else 0), int(m_), int(d_)))
            except ValueError:
                pass
        ds = ds or freshness._cutdate().day_only_dates(head, pub or now.date())      # owner 11 Dec: '11ம் தேதி' with no month
        day = max(ds) if ds else pub and pub + datetime.timedelta(days=1 if re.search(r"நாளை|tomorrow", head, re.I) else 0)
    return bool(day and day >= now.date())


def is_must(row):
    """owner 13 Dec: a news of a MUST topic (most views on this page, research_free/learned.py)"""
    try:
        return bool(post.is_must_topic(row))
    except Exception:
        return False


def max_tries(row):
    return MAX_TRIES_POWER_CUT if (is_power_cut(row) or is_must(row)) else MAX_TRIES      # owner 13 Dec: MUST topics get the power-cut tries


# owner 21 Dec (7 pages, 9-21 Dec): stories held for 'location is only the district' (31 expired unposted), 'location unknown', a known issue
# 'english_in_voice' (an acronym the voice cannot read, e.g. ESI / UKT / VOC) or 'guilt_word_before_verdict' were never rewritten - only fact-check
# and short-script holds were - so they waited until the 24-hour limit and expired. A new draft is written from the article with the exact
# problem told to the writer and goes through the SAME checks (post.news_hold + the known issues): no rule is relaxed.
FIXABLE_HOLDS = ("held: fact-check problems", "held: voice script too short", "held: location is only the district", "held: location unknown",
                 "known issue english_in_voice", "known issue guilt_word_before_verdict",
                 # owner 29 Dec: a story that names a child or tells an accused person's street is written again without it, not lost
                 "known issue accused_home_street", "held: Child named", "held: Child can be known", "known issue suicide_method",
                 "known issue person_named_in_crime",      # owner 31 Dec
                 "known issue accused_person_area", "known issue driver_named", "known issue accused_own_house", "known issue text_fault",      # owner 2 Jan: research_free/accused.py
                 "known issue confession_told", "known issue cruel_detail", "known issue mental_person_named",
                 "known issue rule_sexual_detail", "known issue rule_private_number", "known issue rule_health_private", "known issue rule_how_to",      # owner 2 Jan 2027: poster/rulegate.py
                 "known issue rule_cure", "known issue rule_bait")      # owner 31 Dec: research_free/norms.py
HOLD_ADVICE = {
    "known issue english_in_voice": ("Every English word, abbreviation and acronym in reel_script (for example ESI, UKT, VOC, EB, TNEB) must be "
                                     "written in Tamil letters as it is spoken (இ.எஸ்.ஐ, இ.பி) or replaced by its Tamil meaning; no Latin letters in the voice script."),
    "known issue guilt_word_before_verdict": ("Never call a person guilty, a robber or a murderer before a court verdict: write கைது செய்யப்பட்டவர் / "
                                              "குற்றம் சாட்டப்பட்டவர் / மர்ம நபர்கள் and say who says it (போலீசார் தெரிவித்தனர்)."),
    "known issue accused_home_street": ("Never tell the home street (தெரு, வீதி, சந்து) or door number of an accused person: say only the town "
                                       "(<ஊர்>-ஐச் சேர்ந்த). The street where it happened may stay."),
    "known issue suicide_method": ("Never tell how the person died or tried to die (no rope, fan, poison, train, fire or place inside the house, no note): say only that the person "
                                   "died (உயிரிழந்தார்) or is in hospital, and what the police said."),
    "known issue person_named_in_crime": ("Tell this crime news in general: no private person is named anywhere (headline, reel_script, slides_spec, caption, English headline) - not the accused, "
                                          "the victim, the complainant, a relative or a witness; no age, no family details, no home area of a person (only the town or district). Say ஒருவர், 2 பேர், or the "
                                          "kind of work (டிரைவர் ஒருவர்), and for the victim the role (கடை உரிமையாளர், மூதாட்டி, பாதிக்கப்பட்டவர்), so that the two are never mixed up; what they are said "
                                          "to have done as the police say it (... செய்ததாக). Keep everything else: what happened, the place of the crime, when, how much, the arrest, the case. Officers, "
                                          "politicians, police and court may be named."),
    "known issue accused_person_area": ("Tell the person who is said to have done it only in general: <town>-ஐச் சேர்ந்த ஒருவர், வாலிபர், 2 பேர் - never the area, village, colony or street the person is from (also not "
                                        "அதே பகுதியைச் சேர்ந்த) and never the age, anywhere: headline, reel_script, slides_spec, caption. Keep the event whole: the place of the crime with its street, when, how much, "
                                        "how the police found them, and what the article says about the person it happened to (without a name)."),
    "known issue accused_own_house": ("The crime happened in the accused person's own house, so the village, colony, street or landmark of the crime is that person's home: tell only the town or the taluk "
                                      "('<town> அருகே ஒரு வீட்டில்') in the headline, reel_script, slides_spec (also loc), caption (also 📍 இடம்) and location. Keep everything else of the event."),
    "known issue text_fault": ("Every caption field line (நேரம்:, நாள்:, இடம்:) has its value on the same line or is left out; no sentence says again what another sentence has said; the line that asks to "
                               "send the news fits the news (no road in a train news)."),
    "known issue driver_named": ("Never name the driver or the conductor in an accident news: write only தனியார் பஸ், லாரி டிரைவர், பஸ் டிரைவர் மீது வழக்கு. Keep everything else."),
    "known issue confession_told": ("Leave out everything the arrested person is said to have told the police (வாக்குமூலம், ஒப்புக்கொண்டார், how, why, what the person thought or watched), also "
                                    "in the headline. Tell only the event, the arrest, the court's step and that the police are investigating."),
    "known issue cruel_detail": ("Leave out how a body was cut, strangled, burnt or found, also in the headline: write only கொலை செய்யப்பட்டார், தாக்கப்பட்டார், உயிரிழந்தார் or சடலம் மீட்பு, with the "
                                 "place, the time and what the police did."),
    "known issue mental_person_named": ("The article calls a person mentally ill: never name this person or a relative anywhere; say ஒருவர் and the town only."),
    "held: Child named": ("Never tell the name of anyone under 18 in this news (victim, accused, witness or relative): say only சிறுவன், சிறுமி, மாணவர், "
                          "மாணவி or குழந்தை, with the age when the article gives it."),
    "held: Child can be known": ("A missing, harmed or accused child must not be known from this news: no name of a parent or a relative, no village, hamlet, colony or street of the home, no school, no "
                                 "parent's work; say only சிறுவன், சிறுமி, மாணவர், மாணவி with the town or the taluk, what happened and what the police or the hospital did."),
    "held: location is only the district": ("location and slides_spec.loc must name the town / village / area that the article names for this "
                                            "event, not only the district; if the article names none, take the nearest place it does name."),
    "held: location unknown": "location must be the real place of the event from the article (town / village, then the district).",
}


def hold_of(row):
    """why this story is held: the news hold, else a known issue of its text ('' = not held)"""
    why = post.news_hold(row) or ""
    if why:
        return why
    try:
        base = post._skip_reason_base(row) or ""
    except Exception:
        base = ""
    return base if base.startswith("known issue") else ""


def advice_of(why):
    for k, v in HOLD_ADVICE.items():
        if str(why).startswith(k):
            return v
    return ""


def candidates(rows, now):
    today = now.date()
    out = []
    for row in rows:
        sid = row.get("story_id") or ""
        if not sid or (FIX / f"{sid}.json").exists() or not str(row.get("source") or "").startswith("http"):
            continue
        if all(post.page_done(row, p) for p in post.pages_of(row)):
            continue
        # owner 14 Dec (Coimbatore RN-483, a weeks-old held power cut: every run opened its covaimail link again - 403 / 429): a story
        # past its posting time is left out BEFORE the hold check, which may open the article
        cut_ = is_power_cut(row)
        if cut_ and not power_cut_still_ahead(row, now):
            continue
        if not cut_:
            nd = freshness.news_date(row.get("published"), row.get("source"), None)
            if not nd or (today - nd).days > 1:      # today's and yesterday's news only (the posting rule)
                continue
        why = hold_of(row)
        if not why.startswith(FIXABLE_HOLDS):      # owner 13 Dec: short scripts too; owner 21 Dec: also the other holds a new draft can cure
            continue
        out.append(row)
    return sorted(out, key=lambda r: (not is_power_cut(r), not is_must(r)))      # power cuts first, then MUST topics (owner 13 Dec)


def rewrite(row, now, why_held=""):
    why_held = why_held or hold_of(row)      # owner 21 Dec: what the story is held for (fact-check, short script, location, known issue)
    n = len(images_of(row))
    art = allnews.article_any(row["source"])
    art = art if isinstance(art, dict) else {"title": "", "text": str(art)}
    art["published"] = art.get("published") or row.get("published", "")      # owner 27 Dec: also when the page gave an empty day
    art["url"] = row["source"]
    shape = (f"this story already has exactly {n} images: slides_spec.slides must have exactly {n - 1} items and scenes exactly {n} items."
             if n > 1 else "this story already has its ONE image: scenes must have exactly 1 item.")
    run.EXTRA[0] = ("IMPORTANT: " + shape + " This news was written once before and the fact-check found these mistakes - do NOT repeat "
                    "them; leave out anything the article does not say (no invented date, age, name, time or place); copy every place name, "
                    "number and amount exactly as the article writes it. Mistakes found: "
                    + (problems_of(row) if (not why_held or str(why_held).startswith(("held: fact-check problems", "held: voice script too short")))
                       else str(why_held))[:1500] + (" " + advice_of(why_held) if advice_of(why_held) else ""))
    try:
        res = run.write(art, now.strftime("%A %d %B %Y"))
    except Exception as e:
        res = e
    if is_power_cut(row):      # owner 20 Dec: the rewrite of a power cut keeps EVERY area of its notice
        res = collect.cut_complete(art, res, [], row.get("story_id", ""))
    story, why = collect.file_story(art, res, [], [], scenes=["(the existing image is kept)"])
    if not story:
        return None, why
    spec = story.get("slides_spec")
    if n > 1 and isinstance(spec, dict) and len(spec.get("slides") or []) != n - 1:
        return None, f"slides must be {n - 1}"
    fixed = {"headline_ta": story["tamil_headline"], "headline_en": story["english_headline"], "caption": story["caption"],
             "reel_script": story["reel_script"], "location": story.get("location") or row.get("location"),
             "slides_spec": json.dumps(spec, ensure_ascii=False) if isinstance(spec, dict) else spec,
             "verification": story.get("verification") or ""}
    still = hold_of(dict(row, **fixed))
    if still:
        return None, "still held: " + still[:200]
    return fixed, ""


_REAL_CLAUDE = [0]      # Claude calls really made in this run
_LAST_PC = [False]


def template_fix(row, now):
    """owner 11 Dec: a power cut still held after its last rewrite (or while every AI writer is busy and the cut is today / tomorrow)
    becomes a plain factual reel built from the notice only (research_free/cut_template.py) - when the notice reads cleanly"""
    import cut_template
    art = allnews.article_any(row["source"])
    art = art if isinstance(art, dict) else {"title": "", "text": str(art)}
    art["published"] = art.get("published") or row.get("published", "")      # owner 27 Dec: also when the page gave an empty day
    fixed, why = cut_template.build(row, art, len(images_of(row)) or 1, now.date())
    if not fixed:      # owner 21 Dec: a power cut is never left unwritten - the lenient reading (several time windows / an unlisted place) is used too
        fixed, why2 = cut_template.build(row, art, len(images_of(row)) or 1, now.date(), lenient=True)
        why = why if fixed else (why2 or why)
    if not fixed:
        return None, why
    still = post.news_hold(dict(row, **fixed))
    if still:
        return None, "still held: " + still[:200]
    return fixed, ""


def _template_due(row, now, tries_done, busy):
    if not is_power_cut(row):
        return False
    if tries_done >= max_tries(row):
        return True
    if busy:      # the writers are busy: only a cut of today / tomorrow cannot wait for them
        head = f"{row.get('headline_ta') or ''} {row.get('headline_en') or ''}"
        day = freshness.cut_day(head, row.get("published"))[0] if hasattr(freshness, "cut_day") else None
        return bool(day and (day - now.date()).days <= 1)
    return False


def _claude_only_for_power_cut(row):
    """AUTOFIX_CLAUDE=power_cut (the pages whose owner keeps autofix free): the paid backup answers only for a power cut - for any
    other news the per-run Claude counter is set to its limit. Unset: Claude as the workflow allows (Namakkal)."""
    if os.environ.get("AUTOFIX_CLAUDE", "") != "power_cut":
        return
    if _LAST_PC[0]:
        _REAL_CLAUDE[0] = llm.CLAUDE_CALLS[0]
    _LAST_PC[0] = is_power_cut(row)
    llm.CLAUDE_CALLS[0] = _REAL_CLAUDE[0] if _LAST_PC[0] else llm.CLAUDE_MAX


def main(power_cut_only=False):
    now = datetime.datetime.now(IST)
    _REAL_CLAUDE[0], _LAST_PC[0] = llm.CLAUDE_CALLS[0], False
    FIX.mkdir(parents=True, exist_ok=True)
    try:
        tries = json.loads(TRIES.read_text(encoding="utf-8"))
    except Exception:
        tries = {}
    rows = post.bridge_get("queue")["rows"]
    todo = [r for r in candidates(rows, now) if int(tries.get(r["story_id"], 0)) < max_tries(r)]
    if power_cut_only:
        todo = [r for r in todo if is_power_cut(r)]
    todo = todo[:MAX_PER_RUN]
    log(f"{len(todo)} held news to fix:", [r["story_id"] + (" (power cut)" if is_power_cut(r) else "") for r in todo])
    busy = False
    for row in todo:
        sid = row["story_id"]
        if busy and not is_power_cut(row) and not llm.claude_available():      # owner 12 Dec (audit): Claude Haiku fixes it
            continue      # the free writers are rate-limited for the other news too
        _claude_only_for_power_cut(row)
        tries[sid] = int(tries.get(sid, 0)) + 1
        # owner 27 Dec: the free models repair it first; the paid backup only when none of them answers, and for what is still wrong in the last try
        run.PAID[0] = "full" if tries[sid] >= max_tries(row) else "silent"
        try:
            fixed, why = rewrite(row, now)
        except Exception as e:
            fixed, why = None, f"failed: {str(e)[:150]}"
        finally:
            run.PAID[0] = "full"
        busy_now = bool(not fixed and re.search(r"all free models failed|no free model answered", why or "") and BUSY.search(why or ""))
        if not fixed and _template_due(row, now, tries[sid] - (1 if busy_now else 0), busy_now):
            try:
                fixed, twhy = template_fix(row, now)
            except Exception as e:
                fixed, twhy = None, f"failed: {str(e)[:150]}"
            if fixed:
                log(sid, "TEMPLATE - the notice's own day, time and areas (no AI text)")
            else:
                log(sid, "HELD - no template reel either:", (twhy or "")[:200])      # reported by powercut.py verify / report
        if not fixed:
            if busy_now:      # owner 24 Nov: busy AI writers are not the news's fault
                tries[sid] -= 1
                log(sid, "NOT fixed - the free AI writers are busy; tried again in a later run (this try is not counted):", (why or "")[:160])
                busy = True
                continue
            log(sid, "NOT fixed (try", tries[sid], "of", max_tries(row), "):", (why or "")[:200])
            continue
        fixed.update(source=row["source"], story_id=sid, fixed_at=now.isoformat(timespec="seconds"), old_problems=problems_of(row)[:600])
        fixed["verification"] = "AUTO-FIXED (owner 24 Nov) - " + fixed["verification"]
        (FIX / f"{sid}.json").write_text(json.dumps(fixed, ensure_ascii=False, indent=1), encoding="utf-8")
        log(sid, "FIXED - posts with the corrected text:", fixed["headline_ta"][:80])
    if os.environ.get("AUTOFIX_CLAUDE", "") == "power_cut" and not _LAST_PC[0]:
        llm.CLAUDE_CALLS[0] = _REAL_CLAUDE[0]      # the real count again
    cut = (now - datetime.timedelta(days=3)).isoformat()
    for f in FIX.glob("RN-*.json"):      # corrected texts older than 3 days are not needed any more
        try:
            if json.loads(f.read_text(encoding="utf-8")).get("fixed_at", "") < cut:
                f.unlink()
        except Exception:
            pass
    TRIES.write_text(json.dumps(tries, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(power_cut_only=sys.argv[1:2] == ["powercut"])
