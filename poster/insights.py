"""Daily: read each page's recent Reels + their insights from Instagram, keep a history, and write research_free/learned.json
(topic weights, best hours, strong openings, average watch time). Collection of news uses it only to ORDER stories and to hint the writer.
19 Nov: every post of the last 8 days is read, final numbers at 7 days (was the latest 50 = about 2 days on a 20-posts-a-day page, so almost no reel got its final
numbers); carousels (rasipalan, gold rate) are kept too but never change learned.json; reach at about 24 h and 48 h is kept for fair
before / after comparisons; once a day the page's follower / non-follower reach and follower cities go to insights/account.json."""
import json, os, statistics, sys, datetime
HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "research_free"))
import post, learned

MET = ["reach", "views", "saved", "shares", "total_interactions", "ig_reels_avg_watch_time", "reels_skip_rate"]      # owner 26 Nov: + skip rate (left in the first 3 s); owner 29 Dec: without "reposts" - Instagram-login
# tokens do not get it and one refused metric refuses the whole call: 0 of 840 reels had a skip rate since 26 Nov
HIST = os.path.join(HERE, "insights", "history.json")
ACCOUNT = os.path.join(HERE, "insights", "account.json")
MET_FEED = ["reach", "views", "saved", "shares", "total_interactions"]      # carousels / photos have no watch time
WINDOW_DAYS, FINAL_H, DAILY_AFTER_H, REREAD_H = 8, 168, 72, 20      # read 8 days; final after 7; after 3 days at most once in 20 h
MAX_READS = 120      # posts read per page per run, newest first (the first run after the change reads about 190; the rest follow next run)
SAME_AGE = (("r24", 20, 32), ("r48", 44, 56))      # numbers kept when a post is about 1 day / 2 days old (runs are 4 h apart)
MIN_PER_TOPIC, MIN_POSTS = 3, 12
URGENT_VIEWS, URGENT_SHARE = 10000, 0.2      # owner 27 Nov: 10,000+ views on at least 1 in 5 of a topic's reels = urgent topic
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


_REFUSED, REFUSED_MAX = 0, 4      # after so many refusals in a row the skip rate is not asked again in this run (no extra calls)


def _refused(e, asked, old):
    """the first refusal of the skip rate is said in the log (it was hidden for a month)"""
    global _REFUSED
    if len(asked) > len(old):
        if not _REFUSED:
            print("skip rate not given for this reel:", str(e)[:220] if str(e).startswith("Instagram ") else type(e).__name__)      # a network error text can carry the token
        _REFUSED += 1


def metrics(mid, tok, MET=MET, ig=None):      # 19 Nov: carousels pass MET_FEED (no watch time)
    """owner 2 Nov: insights are read before EVERY collection round - all metrics in ONE call per reel (was 6), so the extra reads
    stay light for Instagram's API (posting uses the same allowance). One metric at a time only if the combined call is refused."""
    ig = ig or post.ig      # owner 22 Dec: the power-cut pages read through pcpages._ig (Instagram-login host); trichy keeps post.ig
    global _REFUSED
    NEW = ("reels_skip_rate",)      # owner 26 Nov: if Instagram refuses the new metric, the old set is read in one call
    old = [m for m in MET if m not in NEW]
    for ms in ([MET, old] if len(old) < len(MET) and _REFUSED < REFUSED_MAX else [old]):
        try:
            d = ig("GET", f"{mid}/insights", tok, metric=",".join(ms)).get("data") or []
            got = {m: None for m in MET}
            for x in d:
                v = (x.get("values") or [{}])[0].get("value")
                if v is None and isinstance(x.get("total_value"), dict):
                    v = x["total_value"].get("value")
                got[x.get("name")] = v
            if any(v is not None for v in got.values()):
                _REFUSED = 0 if got.get(NEW[0]) is not None else _REFUSED
                return {m: got.get(m) for m in MET}
        except Exception as e:
            _refused(e, ms, old)
    MET = old
    out = {}
    for m in MET:
        try:
            v = (ig("GET", f"{mid}/insights", tok, metric=m).get("data") or [{}])[0].get("values") or [{}]
            out[m] = v[0].get("value")
        except Exception:
            out[m] = None
    return out


def _when(ts):
    return datetime.datetime.fromisoformat(str(ts).replace("+0000", "+00:00").replace("Z", "+00:00"))


def recent_media(uid, tok, days=WINDOW_DAYS, max_pages=6, now=None, ig=None):
    """19 Nov: every post of the last `days` days, newest first (Instagram gives 50 per page; the next page is asked for only while
    the oldest post seen is still inside the window, at most max_pages pages)"""
    ig = ig or post.ig
    cut = (now or datetime.datetime.now(datetime.timezone.utc)) - datetime.timedelta(days=days)
    fields = "id,caption,timestamp,media_product_type,permalink"      # owner 26 Nov: the post's own link, for the team dashboard
    d = ig("GET", f"{uid}/media", tok, fields=fields, limit=50)
    items = list(d.get("data") or [])
    for _ in range(max_pages - 1):
        after = ((d.get("paging") or {}).get("cursors") or {}).get("after")
        if not items or not after or not (d.get("paging") or {}).get("next") or _when(items[-1]["timestamp"]) < cut:
            break
        try:
            d = ig("GET", f"{uid}/media", tok, fields=fields, limit=50, after=after)
        except Exception as e:      # a later page failing never loses the posts already read
            print("older posts not read this run:", str(e)[:150])
            break
        items += list(d.get("data") or [])
    return [i for i in items if _when(i["timestamp"]) >= cut]


def _results(d):
    """the breakdown results of one /insights answer (total_value form), [] when there are none"""
    tv = ((d.get("data") or [{}])[0].get("total_value") or {}) if d.get("data") else {}
    return ((tv.get("breakdowns") or [{}])[0].get("results") or []), tv.get("value")


def account_insights(uid, tok, page, now=None):
    """Daily account-level conversion context: follows/unfollows, profile views,
    follower/non-follower reach, and follower cities. Meta does not expose reliable
    follows attribution for an individual Reel; do not invent per-Reel attribution."""
    try:
        try:
            acc = json.load(open(ACCOUNT, encoding="utf-8"))
        except Exception:
            acc = {}
        day = (now or datetime.datetime.now(IST)).date().isoformat()
        existing = (acc.get(day) or {}).get(page) or {}
        required = ("follows_and_unfollows", "profile_views", "follower_count", "follower_net_change_since_previous_snapshot")
        if all(k in existing for k in required):
            return existing
        # Backfill newly added conversion fields even if this day's older insight
        # snapshot was already saved before the deployment.
        out = dict(existing)
        try:
            res, total = _results(post.ig("GET", f"{uid}/insights", tok, metric="reach", period="day", metric_type="total_value",
                                          breakdown="follow_type"))
            out["reach"] = total
            out["reach_by_follow_type"] = {str((r.get("dimension_values") or ["?"])[0]): r.get("value") for r in res}
        except Exception as e:
            out["reach_error"] = str(e)[:160]

        # Account-level actions are the closest supported conversion signals.
        # They are daily totals, not attributable to one Reel when several are posted.
        for metric in ("follows_and_unfollows", "profile_views"):
            try:
                res, total = _results(post.ig("GET", f"{uid}/insights", tok, metric=metric, period="day",
                                              metric_type="total_value"))
                out[metric] = total
                if res:
                    out[metric + "_breakdown"] = {
                        str((r.get("dimension_values") or ["?"])[0]): r.get("value") for r in res
                    }
            except Exception as e:
                out[metric + "_error"] = str(e)[:160]

        # Compare today's follower snapshot with the latest earlier daily snapshot.
        try:
            fpath = os.path.join(HERE, "insights", "followers.json")
            fol = json.load(open(fpath, encoding="utf-8"))
            current = ((fol.get(day) or {}).get(page) or {}).get("followers")
            prior_days = sorted(d for d, pages in fol.items() if d < day and page in pages)
            out["follower_count"] = current
            out["follower_net_change_since_previous_snapshot"] = None
            if current is not None and prior_days:
                previous = fol[prior_days[-1]][page].get("followers")
                if previous is not None:
                    out["follower_net_change_since_previous_snapshot"] = current - previous
                    out["previous_follower_snapshot_date"] = prior_days[-1]
        except Exception as e:
            out["follower_snapshot_error"] = str(e)[:160]

        out["reel_attribution_note"] = (
            "Account-level daily follows/profile views are not per-Reel attribution. "
            "When multiple Reels are published on one day, use them as context only; "
            "do not assign the day's follower gain to a single Reel."
        )
        try:
            res, _ = _results(post.ig("GET", f"{uid}/insights", tok, metric="follower_demographics", period="lifetime",
                                      metric_type="total_value", breakdown="city"))
            top = sorted(res, key=lambda r: -(r.get("value") or 0))[:15]
            out["follower_cities"] = {str((r.get("dimension_values") or ["?"])[0]): r.get("value") for r in top}
        except Exception as e:
            out["cities_error"] = str(e)[:160]
        acc.setdefault(day, {})[page] = out
        os.makedirs(os.path.dirname(ACCOUNT), exist_ok=True)
        json.dump(acc, open(ACCOUNT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(page, "account insights:", json.dumps(out, ensure_ascii=False)[:500])
        return out
    except Exception as e:      # never stop the insights run for this
        print(page, "account insights skipped:", str(e)[:150])
        return {}

def read_row(i, page, tok, old, now, ig=None):
    """the history row of one post, or None when it need not be read this run (final, or 3-7 days old and read in the last 20 h)"""
    kind = i.get("media_product_type")
    if kind not in ("REELS", "FEED"):
        return None
    age_h = (now - _when(i["timestamp"])).total_seconds() / 3600
    if old and old.get("final"):
        return None
    if old and age_h > DAILY_AFTER_H and old.get("read") and (now - _when(old["read"])).total_seconds() / 3600 < REREAD_H:
        return None
    cap = i.get("caption") or ""
    row = {"page": page, "t": i["timestamp"], "caption": cap[:400], "topic": learned.topic(cap)}
    row.update(cap_len=len(cap), tags=cap.count("#"))      # owner 23 Dec: the stored text is cut at 400, so these are kept to compare caption shapes later
    if kind == "FEED":
        row["type"] = "FEED"
    row.update(metrics(i["id"], tok, MET if kind == "REELS" else MET_FEED, ig=ig))
    try:      # owner 13 Dec: sends (shares) per reach - Instagram's strongest signal for non-follower reach
        if (row.get("reach") or 0) > 0:
            row["spr"] = round((row.get("shares") or 0) / row["reach"], 5)
    except Exception:
        pass
    var = (old or {}).get("variant") or _variant(i["id"])
    if var:      # owner 26 Nov (views test): the reel's voice / seconds / words, from poster/posted (kept there 3 days)
        row["variant"] = var
    row["final"] = age_h > FINAL_H
    row["read"] = now.isoformat(timespec="minutes")
    for key, lo, hi in SAME_AGE:
        if old and old.get(key):
            row[key] = old[key]
            if row[key].get("skip") is None and age_h < hi + 12 and row.get("reels_skip_rate") is not None:      # freshviews.py keeps the views of this age; the watch time comes with the daily run
                row[key] = dict(row[key], watch_ms=row.get("ig_reels_avg_watch_time"), skip=row["reels_skip_rate"])
        elif lo <= age_h < hi and row.get("reach") is not None:
            row[key] = {"age_h": round(age_h, 1), "reach": row.get("reach"), "shares": row.get("shares"), "saved": row.get("saved"),
                        "watch_ms": row.get("ig_reels_avg_watch_time"), "skip": row.get("reels_skip_rate")}
    return row


def _variant(mid):
    """the views-test variant saved with this post in poster/posted, or None"""
    try:
        import glob
        for f in glob.glob(os.path.join(HERE, "posted", "*.json")):
            rec = json.load(open(f, encoding="utf-8"))
            if rec.get("media_id") == str(mid) and rec.get("variant"):
                return rec["variant"]
    except Exception:
        pass
    return None


def score(h):
    """what we want people to do: watch it through, save it, share it, react. Weighted per reach."""
    reach = max(h.get("reach") or 0, 1)
    return (10 * (h.get("shares") or 0) + 6 * (h.get("saved") or 0) + 2 * (h.get("total_interactions") or 0)) / reach * 100 \
        + (h.get("ig_reels_avg_watch_time") or 0) / 1000.0


def fb_followers(page):
    """owner 26 Nov: the page's Facebook followers / likes for the team dashboard - {"followers", "fans"} or None (secrets missing / refused).
    Needs FB_PAGE_ID_<PAGE> + FB_TOKEN_<PAGE>; a read of the page's own public counts only."""
    k = page.upper()
    pid, tok = os.environ.get("FB_PAGE_ID_" + k, "").strip(), os.environ.get("FB_TOKEN_" + k, "").strip()
    if not (pid and tok):
        return None
    import facebook
    r = facebook._call("GET", pid, tok, fields="followers_count,fan_count") or {}
    if r.get("followers_count") is None and r.get("fan_count") is None:
        raise RuntimeError("Facebook gave no follower count (page token refused or not allowed yet)")      # owner 14 Dec: not 'secrets missing'
    return {"followers": r.get("followers_count"), "fans": r.get("fan_count")}


_REAL_HERE = os.path.abspath(HERE)


def once_a_day(key, page, now=None):
    """owner 14 Dec: True the first time today for this note (poster/insights/notes.json, saved with the insights) - a known, harmless
    note (e.g. this job has no Facebook secrets; insights.yml reads the Facebook numbers) is printed once a day, not every pick round"""
    day = (now or datetime.datetime.now(IST)).date().isoformat()
    if os.environ.get("PYTEST_CURRENT_TEST") and os.path.abspath(HERE) == _REAL_HERE:
        return True      # a test never writes the real notes file
    fpath = os.path.join(HERE, "insights", "notes.json")
    try:
        notes = json.load(open(fpath, encoding="utf-8"))
    except Exception:
        notes = {}
    k = f"{key}:{page}"
    if notes.get(k) == day:
        return False
    notes[k] = day
    try:
        os.makedirs(os.path.dirname(fpath), exist_ok=True)
        json.dump(notes, open(fpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass
    return True


def engine_age_ok(h, now=None):
    """owner 22 Dec: a reel is learned by the engine from learned.ENGINE_MIN_AGE_H (48 h) old (was: final at 7 days - a week behind the
    viewers); final reels always"""
    if h.get("final"):
        return True
    try:
        t = datetime.datetime.fromisoformat(str(h.get("t")).replace("+0000", "+00:00"))
        age = ((now or datetime.datetime.now(datetime.timezone.utc)) - t).total_seconds() / 3600
        return age >= float(getattr(learned, "ENGINE_MIN_AGE_H", 168))
    except Exception:
        return False


PC_PAGES = ("madurai", "ranipet", "kallakurichi")      # owner 22 Dec: the power-cut-only pages (poster/pcpages.py); NEVER feed learned.json


def collect_pcpages(hist, now=None, pages=PC_PAGES):
    """owner 22 Dec: per-reel insights of each power-cut page that pcpages calls live (its IG_TOKEN_<PAGE> secret is set), through the
    Instagram-login API (pcpages._ig: graph.instagram.com, same version). Rows go to history.json with page = the page key, same fields as
    trichy; learned.json ignores them (main filters by page). One page failing never stops another page or the trichy run.
    pcpages only REFRESHES the token (extends it at Meta) and keeps nothing - the secret itself stays valid, so the env value is read as is."""
    try:
        import pcpages
    except Exception as e:
        print("power-cut pages insights skipped (pcpages not loadable):", str(e)[:150])
        return
    now = now or datetime.datetime.now(datetime.timezone.utc)
    for page in pages:
        try:
            tok = pcpages.ig_token(page)
            if not tok:
                print(page, "insights skipped: no IG_TOKEN_" + page.upper())
                continue
            st, why = pcpages.page_state(page)
            if st != "live":
                print(page, "insights skipped:", st, why[:80])
                continue
            try:      # owner 23 Dec: followers of these pages too (the backend shows every page); the same daily file as Trichy
                acc = pcpages._ig("GET", "me", tok, fields="followers_count,media_count")
                fpath = os.path.join(HERE, "insights", "followers.json")
                try:
                    fol = json.load(open(fpath, encoding="utf-8"))
                except Exception:
                    fol = {}
                if acc.get("followers_count") is not None and not os.environ.get("PYTEST_CURRENT_TEST"):
                    fol.setdefault(now.astimezone(IST).date().isoformat(), {})[page] = {"followers": acc["followers_count"], "posts": acc.get("media_count")}
                    json.dump(fol, open(fpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            except Exception as e:
                print(page, "followers not read:", str(e)[:150])
            items = recent_media("me", tok, now=now, ig=pcpages._ig)
            reads = 0
            for i in items:
                if reads >= MAX_READS:
                    print(page, f"read {reads} posts this run - the older ones follow next run")
                    break
                row = read_row(i, page, tok, hist.get(i["id"]), now, ig=pcpages._ig)
                if row:
                    row["pc_kind"] = "power_cut" if row.get("topic") == "power_cut" else "news"      # owner 22 Dec: these pages post cuts AND news (poster/pcnews.py)
                    hist[i["id"]] = row
                    reads += 1
                if i.get("permalink") and i["id"] in hist:
                    hist[i["id"]]["permalink"] = i["permalink"]
            print(page, "insights: read", reads, "of", len(items), "posts")
        except Exception as e:
            print(page, "insights read failed (other pages go on):", str(e)[:200])


def main():
    try:
        hist = json.load(open(HIST, encoding="utf-8"))
    except Exception:
        hist = {}
    for page in ("trichy",):
        try:
            tok = post.bridge_get("token", page=page)["token"]
            uid, _ = post.ig_account(tok)
            items = recent_media(uid, tok)      # 19 Nov: 8 days (was the latest 50 posts)
            try:      # owner 2 Nov (review): followers per page per day - the one number that shows whether a change grows the page
                acc = post.ig("GET", uid, tok, fields="followers_count,media_count")
                fpath = os.path.join(HERE, "insights", "followers.json")
                try:
                    fol = json.load(open(fpath, encoding="utf-8"))
                except Exception:
                    fol = {}
                fol.setdefault(datetime.datetime.now(IST).date().isoformat(), {})[page] = {"followers": acc.get("followers_count"), "posts": acc.get("media_count")}
                os.makedirs(os.path.dirname(fpath), exist_ok=True)
                json.dump(fol, open(fpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(page, "followers:", acc.get("followers_count"))
            except Exception as e:
                print(page, "followers not read:", str(e)[:150])
            try:      # owner 26 Nov: Facebook followers per page per day (the team dashboard shows them)
                fbf = fb_followers(page)
                if fbf:
                    fpath = os.path.join(HERE, "insights", "fb_followers.json")
                    try:
                        fol = json.load(open(fpath, encoding="utf-8"))
                    except Exception:
                        fol = {}
                    fol.setdefault(datetime.datetime.now(IST).date().isoformat(), {})[page] = fbf
                    json.dump(fol, open(fpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    print(page, "Facebook followers:", fbf.get("followers"), "likes:", fbf.get("fans"))
                elif once_a_day("fb_followers_no_secrets", page):      # owner 14 Dec: pick.yml has no Facebook secrets - once a day, not every round
                    print(page, "Facebook followers: not read in this job (no Facebook page secrets here; the daily insights run reads them)")
            except Exception as e:
                print(page, "Facebook followers not read:", str(e)[:150])
            account_insights(uid, tok, page)      # 19 Nov: follower / non-follower reach + follower cities, once a day
        except Exception as e:
            print(page, "read failed:", str(e)[:200]); continue
        now, reads = datetime.datetime.now(datetime.timezone.utc), 0
        for i in items:
            if reads >= MAX_READS:
                print(page, f"read {reads} posts this run - the older ones follow next run")
                break
            row = read_row(i, page, tok, hist.get(i["id"]), now)
            if row:
                hist[i["id"]] = row
                reads += 1
            if i.get("permalink") and i["id"] in hist:      # owner 26 Nov: also for posts that are already final (not read again)
                hist[i["id"]]["permalink"] = i["permalink"]
    collect_pcpages(hist)      # owner 22 Dec: Madurai / Ranipet / Kallakurichi reels (history only, never learned)
    os.makedirs(os.path.dirname(HIST), exist_ok=True)
    json.dump(hist, open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for pg in ("trichy",):      # owner 27 Nov: the views test is measured on Facebook and YouTube too (insights/facebook.json, youtube.json)
        try:
            import platform_stats
            platform_stats.read_all(pg)
        except Exception as e:
            print(pg, "Facebook / YouTube views not read:", str(e)[:200])

    rows = [h for h in hist.values() if h.get("type", "REELS") == "REELS" and h.get("reach") is not None and (h.get("reach") or 0) > 0
            and h.get("page", "trichy") == "trichy"]      # learned.json: reels only; owner 22 Dec: Trichy page only (power-cut pages are another audience)
    # relative score = post score / the page's median (one page: Trichy 360)
    for pg in ("trichy",):
        sc = [score(h) for h in rows if h["page"] == pg]
        med = statistics.median(sc) if sc else 1
        for h in rows:
            if h["page"] == pg:
                h["rel"] = score(h) / (med or 1)
    out = {"updated": datetime.datetime.now(IST).isoformat(timespec="minutes"), "posts_measured": len(rows)}
    if len(rows) >= MIN_POSTS:
        tw, by = {}, {}
        for h in rows:
            h["topic"] = learned.topic(h["caption"])      # topics of older posts follow the current topic list (28 Oct: power_cut, jobs split out)
            by.setdefault(h["topic"], []).append(h["rel"])
        for t, v in by.items():
            if t != "other" and len(v) >= MIN_PER_TOPIC:
                m = statistics.median(v)
                tw[t] = round(max(-0.5, min(1.5, (m - 1.0) * 2)), 2)      # +1.5 max, -0.5 min: public-service news (weather, power cuts) is never buried the page median (clamped)
        out["topic_weight"] = tw
        share = {}      # owner 27 Nov: a topic whose reels on this page OFTEN pass 10,000 views (1 in 5 or more) is urgent news
        for t in by:
            hs = [h for h in rows if h["topic"] == t]
            if t != "other" and len(hs) >= MIN_PER_TOPIC:
                share[t] = round(sum(1 for h in hs if (h.get("views") or 0) >= URGENT_VIEWS) / len(hs), 2)
        out["topic_10k_share"] = share
        out["urgent_topics"] = sorted(t for t, v in share.items() if v >= URGENT_SHARE)
        out["topic_n"] = {t: len(v) for t, v in by.items() if t != "other"}      # owner 14 Nov: reels measured per topic (learned.TRUST_N)
        hours = {}
        for h in rows:
            hr = datetime.datetime.fromisoformat(h["t"].replace("+0000", "+00:00")).astimezone(IST).hour
            hours.setdefault(hr, []).append(h["rel"])
        out["best_hours_ist"] = [k for k, v in sorted(hours.items(), key=lambda kv: -statistics.median(kv[1])) if len(v) >= 2][:4]
        top = sorted(rows, key=lambda h: -h["rel"])[:6]
        out["top_openings"] = [h["caption"].split("\n")[0][:80] for h in top if h["rel"] > 1.2][:4]
        aw = [h["ig_reels_avg_watch_time"] for h in rows if h.get("ig_reels_avg_watch_time")]
        out["avg_watch_s"] = round(statistics.mean(aw) / 1000, 1) if aw else None
        out["best_topics"] = sorted(tw, key=lambda k: -tw[k])[:3]
        out["weak_topics"] = sorted(tw, key=lambda k: tw[k])[:2]
    try:      # owner 11 Dec: Kovai Minnal's engine - topic / area / headline words this page's viewers watch (learned.learn)
        out["engine"] = learned.learn([dict(h) for h in rows if engine_age_ok(h)])      # owner 22 Dec: from 2 days old (was final at 7 days)
    except Exception as e:
        print("engine not learned (the old order stays):", str(e)[:150])
    try:      # owner 13 Dec: the topics whose news must never be missed (learned.must_topics)
        out["must_topics"] = learned.compute_must(rows)
    except Exception as e:
        print("must topics not computed (the last list stays):", str(e)[:150])
        try:
            out["must_topics"] = learned.load().get("must_topics") or {"topics": ["power_cut"]}
        except Exception:
            out["must_topics"] = {"topics": ["power_cut"]}
    json.dump(out, open(os.path.join(HERE, "..", "research_free", "learned.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try:      # owner 29 Dec: the news score learned from all 7 pages (at most every 12 hours; any fault keeps the last file)
        import sharedscore
        sharedscore.update()
        import typescore      # owner 2 Jan 2027: the score of every news type on this page, counted new at every run
        typescore.update()
    except Exception as e:
        print("shared news score not updated:", str(e)[:150])
    print(json.dumps(out, ensure_ascii=False)[:1500])


if __name__ == "__main__":
    if "fresh" in sys.argv[1:]:      # owner 2 Jan 2027: before every collection round only the views of the last 3 days, in one or two list requests (freshviews.py)
        import freshviews
        freshviews.main(("trichy",), sys.modules[__name__])
    else:
        main()
