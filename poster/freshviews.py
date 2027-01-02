"""owner 2 Jan 2027 ("when a kind of news goes viral, the next such news is posted straight away"): the views of the last 3 days, read before EVERY collection round with
very few Instagram calls. The same file in all 7 repositories.

Until 2 January every round asked for the numbers of each post by itself (50 to 65 calls a page and round). Now one list request brings the posts AND their numbers:
  GET /<account>/media?fields=id,caption,timestamp,media_product_type,permalink,insights.metric(views,reach,saved,shares,total_interactions)&limit=30
  1 call for the account id + 1 list (a second one when the 3 days have more than 30 posts) = 2 to 3 calls a page and round, 12 to 18 a day.
Meta's pages: one request may ask for the fields of what hangs on it (https://developers.facebook.com/docs/graph-api/guides/field-expansion); the numbers and their names
(https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/insights); the media object's own view_count is given for "Business Discovery API only" and
total_views_count with the Facebook login only (https://developers.facebook.com/docs/instagram-platform/reference/instagram-media), so the plain list has no views for us. Meta's
page does not promise the numbers inside the list. When Instagram refuses that form (code 100: no such field) or leaves the numbers out, the page is read the other way for
RETRY_DAYS days: the list once and then the numbers of at most SINGLE_MAX posts by themselves, 14 calls a round.
Any other error, a limit too, ends the read of this round: nothing is asked a second time, the last numbers stay. Nothing is asked for a page that is off, while everything is
stopped (guard.py) or while the page waits after a limit (post.ig_paused). Watch time and the share of viewers who leave at once are read once a day (insights.yml).

  python poster/insights.py fresh"""
import datetime
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "insights", "fresh_state.json")      # {page: {"way": "single", "until": day, "day": day, "calls": n}}
FIELDS = "id,caption,timestamp,media_product_type,permalink"
NUMBERS = ("views", "reach", "saved", "shares", "total_interactions")      # the same names for reels and posters
DAYS, LIMIT, LISTS, SINGLE_MAX, MIN_AGE_H, RETRY_DAYS = 3, 30, 2, 12, 4, 7
UTC = datetime.timezone.utc


def _load(f):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def _save(f, d):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(f + ".tmp", f)


def _when(t):
    return datetime.datetime.fromisoformat(str(t).replace("+0000", "+00:00").replace("Z", "+00:00"))


def no_such_form(e):
    """Instagram does not know the numbers inside the list (a wrong field or parameter) - no limit, no account error"""
    return bool(re.search(r"['\"]code['\"]: 100\b", str(e)))


def numbers(item):
    """{name: value} of a post from the list's "insights", {} when they are not there"""
    out = {}
    for x in ((item.get("insights") or {}).get("data") or []):
        v = (x.get("values") or [{}])[0].get("value")
        if v is None and isinstance(x.get("total_value"), dict):
            v = x["total_value"].get("value")
        if v is not None:
            out[x.get("name")] = v
    return out


def take(hist, page, item, got, now, ins):
    """the new numbers of one post go into the history; what only the daily run reads (watch time, skip rate) stays as it is. True when the row changed"""
    kind, old = item.get("media_product_type"), hist.get(item["id"]) or {}
    if kind not in ("REELS", "FEED") or got.get("views") is None or old.get("final") or (old.get("page") not in (None, page) and old.get("reach") is not None):
        return False
    cap, age = item.get("caption") or "", (now - _when(item["timestamp"])).total_seconds() / 3600
    row = dict(old, page=page, t=item["timestamp"], caption=cap[:400], topic=ins.learned.topic(cap), cap_len=len(cap), tags=cap.count("#"), final=False,
               read=now.isoformat(timespec="minutes"), **{k: got[k] for k in NUMBERS if k in got})
    if kind == "FEED":
        row["type"] = "FEED"
    if (row.get("reach") or 0) > 0:
        row["spr"] = round((row.get("shares") or 0) / row["reach"], 5)
    if item.get("permalink"):
        row["permalink"] = item["permalink"]
    for key, lo, hi in ins.SAME_AGE:
        if not row.get(key) and lo <= age < hi and row.get("reach") is not None:
            row[key] = {"age_h": round(age, 1), "reach": row["reach"], "shares": row.get("shares"), "saved": row.get("saved"), "watch_ms": None, "skip": None}
    hist[item["id"]] = row
    return True


def read(page, hist, state, now, ins):
    """(posts read, calls made) of one page; the rest of the round is not tried after an error"""
    post = ins.post
    n = [0]

    def ask(path, tok, **params):
        n[0] += 1
        return post.ig("GET", path, tok, **params)
    st, today = state.setdefault(page, {}), now.date().isoformat()
    single, done = str(st.get("until") or "") > today, 0
    try:
        tok = post.bridge_get("token", page=page)["token"]
        me = ask("me", tok, fields="user_id,username")
        uid, cut, items, after = me.get("user_id") or me.get("id"), now - datetime.timedelta(days=DAYS), [], None
        for _ in range(LISTS):
            more = {"after": after} if after else {}
            try:
                d = ask(f"{uid}/media", tok, fields=FIELDS if single else f"{FIELDS},insights.metric({','.join(NUMBERS)})", limit=LIMIT, **more)
            except Exception as e:
                if single or not no_such_form(e):
                    raise
                single = True
                d = ask(f"{uid}/media", tok, fields=FIELDS, limit=LIMIT, **more)
            got = list(d.get("data") or [])
            items += got
            after = ((d.get("paging") or {}).get("cursors") or {}).get("after")
            if not got or not after or not (d.get("paging") or {}).get("next") or _when(got[-1]["timestamp"]) < cut:
                break
        items = [i for i in items if _when(i["timestamp"]) >= cut]
        if not single and items and not any(numbers(i) for i in items):
            single = True
        if single:
            if not str(st.get("until") or "") > today:
                st["until"] = (now + datetime.timedelta(days=RETRY_DAYS)).date().isoformat()
                print(page, f"fresh views: Instagram gives no numbers inside the list - until {st['until']} at most {SINGLE_MAX} posts are read one by one", flush=True)
            old = [i for i in items if _when(i["timestamp"]) <= now - datetime.timedelta(hours=MIN_AGE_H)]
            old.sort(key=lambda i: str((hist.get(i["id"]) or {}).get("read") or ""))      # never read first, then the numbers that are oldest
            for i in old[:SINGLE_MAX]:
                done += take(hist, page, i, numbers({"insights": ask(f"{i['id']}/insights", tok, metric=",".join(NUMBERS))}), now, ins)
        else:
            st.pop("until", None)
            for i in items:
                done += take(hist, page, i, numbers(i), now, ins)
    except Exception as e:
        print(page, "fresh views: not read further in this round, the last numbers stay:", str(e)[:200], flush=True)
    st["calls"] = (st.get("calls") or 0) * (st.get("day") == today) + n[0]
    st["day"] = today
    print(page, f"fresh views: {done} posts of the last {DAYS} days, {n[0]} Instagram calls ({st['calls']} today)", flush=True)
    return done, n[0]


def main(pages, ins, now=None):
    """reads the running pages and counts the news score new. Never raises: the round goes on with the last numbers"""
    try:
        now, post = now or datetime.datetime.now(UTC), ins.post
        why = post.guard.stopped()
        if why:
            print("fresh views: nothing is asked -", why, flush=True)
            return 0
        hist, state, done = _load(ins.HIST), _load(STATE), 0
        for page in pages:
            if post.guard.is_off(page):
                continue
            why = post.ig_paused(page)
            if why:
                print("fresh views:", why, flush=True)
                continue
            done += read(page, hist, state, now, ins)[0]
        _save(STATE, state)
        if done:
            _save(ins.HIST, hist)
        import typescore
        typescore.update()      # also without new numbers: what was hot fades
        return done
    except Exception as e:
        print("fresh views not read:", type(e).__name__, str(e)[:200], flush=True)
        return 0
