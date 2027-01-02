"""2 Jan 2027 (a round of 14 picked news gave 6 that could be posted: Coimbatore RN-1753 / RN-1754 'not this district', Salem RN-1240 = RN-1235 that was still in the queue):
WILL POSTING TAKE THIS NEWS? Asked when a news is written and before it gets its place of the day, with the SAME checks post.py asks before a post (skip_reason: district, place,
known issues, child, politics, source link, the same news posted before), and the same-event check also against the news that wait in the queue.

  elsewhere(url, title, text)   '' or why the paper's report is another district's (before it is written)
  refused(story, recent)        '' = posting will take it; else post.py's own reason. The writer's loop (collect.py) then takes the next best news (the reserve) in its place

A hold that the repair step puts right (autofix.FIXABLE_HOLDS: a missing town, a short voice, a fact to correct) is no refusal. A power cut is never refused here; it has its own
checks. A fault in this check itself refuses nothing. Same file on all 7 pages."""
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
CUT = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்த|மின்\s*விநியோக")
LATER = re.compile(r"^(?:waits|rule \w+: held on its final words)")      # not about this news' own text
DAYS = 2


def _post():
    for p in (str(HERE), str(HERE.parent / "research_free")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import post
    return post


def as_row(story, now=None):
    """the written story the way the Sheet gives it back to post.py"""
    now = now or datetime.datetime.now(IST)
    spec = story.get("slides_spec")
    return {"story_id": "", "headline_ta": story.get("tamil_headline") or story.get("headline_ta") or "", "headline_en": story.get("english_headline") or "",
            "category": story.get("category") or "", "location": story.get("location") or "", "reel_script": story.get("reel_script") or "", "caption": story.get("caption") or "",
            "slides_spec": spec if isinstance(spec, str) else json.dumps(spec or {}, ensure_ascii=False), "source": story.get("source") or "", "published": story.get("published") or "",
            "verification": story.get("verification") or "", "notes": story.get("note") or "", "post_to": story.get("post_to") or "", "importance": story.get("importance") or "",
            "scope": story.get("scope") or "", "researched": now.strftime("%d %b %Y, %H:%M")}


def _when(r):
    import freshness
    return freshness.pub_date(r.get("researched"))


def waiting(post, recent, today):
    """[(id, row)] of the news that are written and not posted yet, of the last two days"""
    out = []
    for r in recent or []:
        st = str(r.get("post_status") or "").lower()
        gone = st.startswith(("posted", "partly", "expired", "skipped", "held", "rejected", "deleted"))
        if gone or not r.get("headline_ta") or str(r.get("story_id") or "").startswith("IG-") or any(r.get(k) for k in r if str(k).endswith("_link")):
            continue
        d = _when(r)
        if d and abs((today - d).days) > DAYS:
            continue
        out.append((r.get("story_id") or "a news of this round", dict(r, reel_script=r.get("reel_script") or post.script_of(r) or "")))
    return out


def queued_twice(post, row, recent, today):
    """'' or which news that still waits for its post tells the same event"""
    import freshness
    rows = [(i, r) for i, r in waiting(post, recent, today) if not CUT.search(str(r.get("headline_ta")))]
    if not rows:
        return ""
    why = post.told_before(row, rows)
    if why:
        return why
    df = freshness.event_df([post.script_of(o) for o in (recent or [])] + [row["reel_script"]])
    for i, r in rows:
        if r["reel_script"] and row["reel_script"] and freshness.same_event(r["reel_script"], row["reel_script"], df) and not freshness.follow_up(r, row):
            return f"the same event as {i} that waits in the queue"
    return ""


def fixable(why):
    try:
        import autofix
        return str(why).startswith(tuple(autofix.FIXABLE_HOLDS)) and "feature" not in str(why)
    except Exception:
        return str(why).startswith("held:")


def elsewhere(url, title, text):
    """'' or why this ARTICLE is another district's news, seen before anything is written: the paper's own Coimbatore page opened two reports with 'உடுமலை: ...' (Tirupur district), the
    headline named no place, and posting refused both after they were written. Only a report whose place line is not ours and whose headline names no place of ours"""
    try:
        import districtguard as g
        post = _post()
        body = g.undated(str(text or ""))
        m = g.DATELINE.search(body)
        if not m or CUT.search(str(title)) or g.own_place(title) or g.own_place(m.group(0)) or g.own_place(g.bare_lead(body)):
            return ""
        return g.wrong_district({"headline_ta": f"{title} {body[:150]}", "headline_en": "", "source": str(url or ""), "location": "", "caption": body[:600], "reel_script": ""}, getattr(post, "DISTRICTS", ("namakkal",)))
    except Exception as e:
        print("willpost: the place line was not checked:", type(e).__name__, str(e)[:100], flush=True)
        return ""


def refused(story, recent=None, now=None):
    try:
        post = _post()
        row = as_row(story, now)
        if CUT.search(row["headline_ta"]) or post.is_power_cut(row):
            return ""
        today = (now or datetime.datetime.now(IST)).date()
        before, df = post.ALL_ROWS, getattr(post, "_EVENT_DF", None)
        try:
            post.ALL_ROWS, post._EVENT_DF = list(recent or []), None
            why = post.skip_reason(row)
        finally:
            post.ALL_ROWS, post._EVENT_DF = before, df
        if why and not LATER.search(why) and not fixable(why):
            why = re.sub(r"\s+", " ", str(why))[:200]
            import rulegate
            if rulegate.personal(why):      # the reason is kept in public files
                why = "held: a rule that protects a person"
            return why if why.startswith(("duplicate", "stale:")) else "not postable: " + why      # collect.refusal_verdict knows these beginnings
        twice = queued_twice(post, row, recent, today)
        return "duplicate: " + twice[:200] if twice else ""
    except Exception as e:
        print("willpost: the check before the place was not done:", type(e).__name__, str(e)[:120], flush=True)
        return ""
