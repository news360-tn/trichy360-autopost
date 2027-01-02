"""owner 31 Dec: a viewer who comments LINK (or SOURCE, 2 Jan 2027) under a news, or sends it as a direct message, gets ONE private message with the link of the paper's own
report (a comment: Instagram private reply, one message per comment, at most 7 days after it; a direct message: an answer within 24 hours).
Comments and direct messages are looked at together once in 15 minutes and make one list. A page sends ONE message in a run, the oldest request first; while
somebody still waits, the next 5-minute run answers the next one (owner 2 Jan 2027, GAP_MIN). After ANY error, also a failed look, the page asks Instagram nothing for
15 minutes (ERROR_MIN), and while its posting is paused or stopped it is not asked anything either. A request that failed twice goes behind the others and is
given up after 24 hours (counted as dropped).
A post the owner made by hand answers too: its news is found by the number in our own first comment (Ref), else by its caption (research_free/daylist.py);
when that is not clear nothing is sent and it counts as no_link.
A direct message is answered only when a NEW one (after our last answer) asks for the link; every other message (thanks, a correction, a removal) gets nothing and
waits for the owner. One exception: who was asked which news it is and then shares the post.

The repository and its logs are PUBLIC: a comment, a name or a message is never printed or saved here - only counts (also how many still wait: the list itself
is read again at the next look) and keyed hashes of comment ids.
Usage: python poster/linkdm.py [--check | --count] <page> [<page> ...]
  --check   only asks Instagram whether the page's token may read comments and messages
  --count   counts the LINK comments that would be answered; nothing is sent or saved
  (none)    answers them; the state goes to poster/linkdm_state/<page>.json (saved by the workflow with tools/push_state.sh)"""
import hashlib
import hmac
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import requests  # noqa: E402
import safeerr      # noqa: E402,F401 - errors without the token (public logs)
import post      # noqa: E402

sys.path.append(str(HERE.parent / "research_free"))
import daylist   # noqa: E402

STATE = HERE / "linkdm_state"
MAX_RUN = 1            # messages of one page in one run (owner 31 Dec: 60 at once look like a machine)
GAP_MIN = 4            # minutes until the page's next message (owner 2 Jan 2027: 5 minutes - the runs come every 5 minutes, sometimes a little early)
ERROR_MIN = 15         # minutes after a message that could not be sent
DM_HOURS = 23          # a direct message is answered inside Meta's 24 hours
ASK_WHICH = "வணக்கம் 🙏 எந்த நியூஸ் என்று தெரியவில்லை. அந்த வீடியோவை இங்கே share பண்ணுங்க, அல்லது அதன் link அனுப்புங்க; நியூஸ் link அனுப்புறோம். (இது தானியங்கி பதில்)"
TRIES = 2              # a request that failed so often goes behind the others ...
GIVE_UP_H = 24         # ... and is given up so many hours after its first failure
DAYS = 6               # Meta answers a comment up to 7 days old
KEEP = 21              # a post's link and a comment's mark are kept so many days
WORD = re.compile(r"(?<![a-z])l[iy]nk+s?(?![a-z])|லி[ங்ன்]+க்?(?:கு|க்)?(?![஀-௿])|இணைப்பு"
                  r"|(?<![a-z])(?:so?u?rces?|soruces?|sourses?|sorses?|soures?|sourcs?|scources?|suorces?|souces?|soces?)(?![a-z])|(?<![஀-௿])[சஸ]ோர்[சஸ][஀-௿]*", re.I)      # owner 2 Jan 2027: SOURCE counts like LINK
# a removal or a correction that only mentions the link ('இந்த link-ஐ நீக்குங்கள்') is for the owner
NOT_ASK = re.compile(r"நீக்க|நீக்கு|டெலி[ட்]|தவறு|தவறான|திருத்த|(?<![a-z])(?:remove|delete|take\s*(?:it\s*)?down|correction|wrong)(?![a-z])", re.I)
NEW_LINE_FROM = "2027-01-02T05:41"      # the closing lines saved with the posts before this (UTC) did not always fit the news: post.line_again
OLD_LINE = re.compile(r"^🚨 தகவல் தெரிந்தால்|^📢 .*எங்கள் நோக்கம்\.$")      # saved with the posts before 2 Jan 2027: nothing in the answer sends people to the police any more
STOP = re.compile(r"code (?:4|10|17|32|102|190|200|368|429|613)\b(?!/(?:2534022|2018278))")      # the token, the permission or a limit: the request is kept and tried
# again after ERROR_MIN. Not "sent outside of allowed window" (10/2534022): that one request can never be answered and must not hold up the others
LATER = re.compile(r"code (?:\?|1|2)(?:/\d+)?:")      # no answer from Instagram, or its own short fault: the request is kept too
LIMIT = re.compile(r"code (?:\?|1|2|4|17|32|102|190|368|429|613)(?![0-9])")      # the page's or the network's trouble, not this request's: it does not count against it


def why(e):
    """an Instagram error without ids, addresses and tokens: its code and words"""
    t = safeerr.clean(e)
    m = re.search(r"'message': ['\"](.*?)['\"], '", t)
    c = re.search(r"'code': (\d+)", t)
    s = re.search(r"'error_subcode': (\d+)", t)
    return f"code {c.group(1) if c else '?'}{'/' + s.group(1) if s and s.group(1) != '0' else ''}: {re.sub(r'[0-9]{6,}|[A-Za-z0-9_-]{25,}', '#', m.group(1) if m else t)[:200]}"


def token(page):
    """the page's Instagram token: its own secret (Madurai, Ranipet, Kallakurichi, news360.tn) or the sheet's"""
    own = os.environ.get("IG_TOKEN_" + re.sub(r"[^A-Z0-9]", "_", page.upper()), "").strip()
    return own or post.bridge_get("token", page=page)["token"]


def check(page):
    """what this page's token may do; nothing is sent"""
    tok = token(page)
    uid, name = post.ig_account(tok)
    out = {}
    for what, path, kw in (("comments", f"{uid}/media", {"fields": "id,comments_count", "limit": 1}),
                           ("messages", f"{uid}/conversations", {"platform": "instagram", "limit": 1})):
        try:
            post.ig("GET", path, tok, **kw)
            out[what] = "ok"
        except Exception as e:
            out[what] = why(e)
    print(f"{page} ({name}): " + "; ".join(f"{k} {v}" for k, v in out.items()), flush=True)
    return out


def asks(text):
    """a short comment that asks for the link: 'LINK', 'link please', 'லிங்க் அனுப்புங்க'"""
    t = str(text or "").strip()
    return bool(WORD.search(t)) and len(t) <= 60 and not re.search(r"https?://|www\.", t) and not NOT_ASK.search(t)


def mark(comment_id):
    return hmac.new((post.BRIDGE_KEY or "n360").encode(), str(comment_id).encode(), hashlib.sha256).hexdigest()[:20]


def load(page):
    try:
        st = json.loads((STATE / f"{page}.json").read_text(encoding="utf-8"))
    except Exception:
        st = {}
    for k in ("seen", "done", "links", "tries", "bad"):      # tries: how often and since when a request failed; bad: how often a post's comments could not be read
        st.setdefault(k, {})
    return st


def wait_min(st, now=None):
    """minutes until this page may send its next message (0 = now)"""
    try:
        return max(0.0, (datetime.fromisoformat(st["next"]) - (now or datetime.now(timezone.utc))).total_seconds() / 60)
    except (KeyError, ValueError, TypeError):
        return 0.0


def not_its_turn(page, st, now=None):
    """owner 31 Dec ("too many calls"), 2 Jan 2027: a page is looked at once in 15 minutes, not in every 5-minute run; only while somebody still waits for an answer every run looks"""
    now = now or datetime.now(timezone.utc)
    if st.get("waiting"):
        return False
    if (now + timedelta(hours=5, minutes=30)).hour < 5:      # at night the runs themselves come every 15 minutes
        return False
    return now.minute // 5 % 3 != sum(page.encode()) % 3


def pause(st, minutes):
    st["next"] = (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat(timespec="seconds")


def save(page, st):
    old = f"{datetime.now(timezone.utc) - timedelta(days=KEEP):%Y-%m-%d}"
    st["done"] = {k: v for k, v in st["done"].items() if v >= old}
    st["links"] = {k: v for k, v in st["links"].items() if v.get("d", "") >= old}
    st["tries"] = {k: v for k, v in st["tries"].items() if k not in st["done"] and v[1][:10] >= old}
    STATE.mkdir(exist_ok=True)
    (STATE / f"{page}.json").write_text(json.dumps(st, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


def known(r, video=""):
    """what is kept of a post: u the paper's link, a an official site, p the paper, n the date of the news, l the line for its kind, v our video"""
    line = r.get("line")
    if line and r.get("headline") and str(r.get("at") or "9") < NEW_LINE_FROM:
        line = post.line_again(r["headline"], line)
    got = {"u": r["source"], "a": r.get("apply"), "p": r.get("paper"), "n": r.get("day"), "l": line, "v": video}
    return {"d": str(r.get("at") or "")[:10], **{k: v for k, v in got.items() if v}}


def remember_links(page, st):
    """the article links of the page's own posts (poster/posted keeps them 3 days only)"""
    for f in (HERE / "posted").glob(f"*-{page}-*.json"):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if r.get("media_id") and r.get("source"):
            st["links"][str(r["media_id"])] = known(r, r.get("link"))
    try:      # Madurai, Ranipet, Kallakurichi, news360.tn keep their posts in one file
        for r in json.loads((HERE / "pcpages_state" / f"{page}.json").read_text(encoding="utf-8")).get("news") or []:
            if r.get("media_id") and r.get("lk") and r.get("source"):
                st["links"][str(r["media_id"])] = known(r, r.get("ig"))
    except Exception:
        pass


def own_link(comments, name):
    """a post from before this rule: the link in the page's own first comment"""
    for c in comments:
        if c.get("username") == name:
            m = re.search(r"https?://\S+", c.get("text") or "")
            if m:
                return m.group(0)
    return ""


def day_file(page):
    """the page's list of found news (research_free/daylist.py)"""
    own = HERE / "pcpages_state" / f"{page}_day.json"      # Madurai, Ranipet, Kallakurichi, news360.tn
    return own if page in ("madurai", "ranipet", "kallakurichi", "news360tn") else HERE.parent / "research_free" / "archive" / "day_list.json"


def found_news(v, head, at=""):
    """what is kept of a post whose news was found in the day's list"""
    r = {"source": v["u"], "at": f"{datetime.now(timezone.utc):%Y-%m-%d}"}
    try:
        r.update(post.link_info({"headline_ta": head, "source": v["u"], "published": v.get("p")}))
        if "news.google." in v["u"] and v.get("s"):
            r["paper"] = v["s"].split(",")[0]
    except Exception as e:
        print("a hand-made post's paper and line were not found:", str(e)[:80], flush=True)
    return known(r)


def by_ref(comments, name, page=""):
    """a post the owner made by hand (poster/make_by_hand.py): the number in the page's own first comment, looked up in the list of the found news"""
    ref = next((m.group(1) for c in comments if c.get("username") == name for m in [re.search(r"Ref: ?([0-9a-f]{8})\b", c.get("text") or "")] if m), "")
    v = next((v for k, v in daylist.kept(day_file(page)).items() if k.startswith(ref)), None) if ref else None
    return found_news(v, v.get("t")) if v else {}


def news_of(m, comments, name, st, page):
    """what the LINK answer under this post tells, {} = not known. The surest way first: our own record, the number (Ref) or the link in our own first comment,
    then the caption. A news that was found is remembered: the list of the found news is kept 10 days only"""
    mid = str(m["id"])
    if mid in st["links"]:
        return st["links"][mid]
    got = by_ref(comments, name, page)
    if not got and own_link(comments, name):
        return {"u": own_link(comments, name)}
    if not got and m.get("timestamp"):
        v = daylist.find(m.get("caption"), m["timestamp"], day_file(page))
        got = found_news(v, next((x for x in str(m.get("caption")).split("\n") if x.strip()), v["t"])) if v else {}
    if got:
        st["links"][mid] = got
    return got


PAGE_TA = {"namakkal": "நாமக்கல் 360", "rasipuram": "ராசிபுரம் 360", "salem": "சேலம் 360", "karur": "கரூர் 360", "erode": "ஈரோடு 360", "trichy": "திருச்சி 360",
           "tirupur": "திருப்பூர் 360", "coimbatore": "கோயம்புத்தூர் 360", "madurai": "மதுரை 360", "ranipet": "ராணிப்பேட்டை 360", "kallakurichi": "கள்ளக்குறிச்சி 360", "news360tn": "News 360"}
MAX_BYTES = 1000       # Instagram takes no longer message; a Tamil letter is 3 bytes


def words(info, page=""):
    """the answer in the owner's form (31 Dec, night): the paper, the date, the paper's link, our video, one line for this kind of news, the page.
    A message that would be too long loses the line first, then the official site, the date and the video; never the paper's link"""
    link = requests.utils.requote_uri(info["u"])      # Instagram: a link in a message must be a valid address - Tamil letters are written as %E0...
    link = link if len(link) < MAX_BYTES - 60 else info["u"]
    part = {"p": f"📰 News Source: {info['p']}" if info.get("p") else "", "n": f"📅 Date: {info['n']}" if info.get("n") else "", "u": f"🔗 {link}",
            "a": f"🌐 அதிகாரப்பூர்வ இணையதளம்: {info['a']}" if info.get("a") else "", "v": f"🎬 News Video: {info['v']}" if info.get("v") else "",
            "l": post.our_aim(page) if OLD_LINE.search(info.get("l") or "") else info.get("l") or "",
            "s": f"- {PAGE_TA[page]} (தானியங்கி பதில்)" if page in PAGE_TA else "(தானியங்கி பதில்)"}      # Meta: an automatic answer says that it is one
    for drop in ("", "l", "a", "n", "v", "p"):
        part.pop(drop, None)
        blocks = ["\n".join(x for x in (part.get("p"), part.get("n")) if x)] + [part.get(k) for k in ("u", "a", "v", "l", "s")]
        text = "\n\n".join(b for b in blocks if b)
        if len(text.encode()) <= MAX_BYTES:
            break
    return text


def send(uid, tok, comment_id, text, person=""):
    """the answer to a comment, or to the `person` who wrote a direct message"""
    post.guard.check("")
    r = requests.post(post.ig_url(f"{uid}/messages"), headers={"Authorization": f"Bearer {tok}"}, timeout=60,
                      json={"recipient": {"id": str(person)} if person else {"comment_id": str(comment_id)}, "message": {"text": text}})
    data = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in data:
        post.guard.saw("a page (messages)", data.get("error", data))
        raise RuntimeError(f"Instagram messages: {data.get('error', data)}")


def comments_of(mid, tok):
    out, after = [], None
    for _ in range(6):
        kw = {"fields": "id,text,username,timestamp", "limit": 50, **({"after": after} if after else {})}
        c = post.ig("GET", f"{mid}/comments", tok, **kw)
        out += c.get("data") or []
        p = c.get("paging") or {}
        after = (p.get("cursors") or {}).get("after")
        if not p.get("next") or not after:
            break
    return out


_CODE = re.compile(r"instagram\.com/(?:[A-Za-z0-9_.]+/)?(?:reel|reels|p|tv)/([A-Za-z0-9_-]{6,})")


def dm_answer(messages, name, by_code, st, now, page="", find=None):
    """(message id, person, text) for a conversation in which a message that came after our last answer asks for the link, else None. `messages` newest first;
    `by_code`: post code -> media id. The news is found by the post the person shared or whose link they wrote (in their last messages); unknown = asked once which
    news it is, and a post that is shared then is an answer to our question. Everything else - thanks, a correction, a removal - gets nothing (2 Jan 2027).
    `find` looks up the news of a post of ours that has no record (made by hand); the text is "" when it is not known: nothing is sent"""
    who = (messages[0] if messages else {}).get("from") or {}
    if not who.get("id") or who.get("username") == name:
        return None
    ours = next((i for i, m in enumerate(messages) if (m.get("from") or {}).get("username") == name), len(messages))
    fresh = [m for m in messages if (m.get("from") or {}).get("id") == who["id"] and now - when(m["created_time"]) < timedelta(hours=DM_HOURS)]
    new = [m for m in fresh if m in messages[:ours] and mark(m.get("id")) not in st["done"]]
    which = [str(m.get("message") or "").startswith(ASK_WHICH[:25]) and (m.get("from") or {}).get("username") == name for m in messages]
    ask = next((m for m in new if asks(m.get("message"))), None)
    told = ours < len(messages) and which[ours]
    if not ask and not told:
        return None
    for m in fresh if ask else new:
        by = ask or m
        text = " ".join([str(m.get("message") or "")] + [str(x.get("link") or "") for x in ((m.get("shares") or {}).get("data") or [])])
        for code in _CODE.findall(text):
            mid = by_code.get(code) or ""
            info = st["links"].get(mid) or (find(mid) if find and mid else None)
            if find and mid and not info:
                return by["id"], who["id"], ""
            if info:
                return by["id"], who["id"], words(dict(info, v=info.get("v") or f"https://www.instagram.com/reel/{code}/"), page)
        for mid, info in st["links"].items():
            if re.search(rf"(?<!\d){re.escape(mid)}(?!\d)", text):
                return by["id"], who["id"], words(info, page)
    return None if not ask or any(which) else (ask["id"], who["id"], ASK_WHICH)


def when(t):
    return datetime.strptime(t, "%Y-%m-%dT%H:%M:%S%z")


def waiting_messages(uid, name, tok, media, st, page=""):
    """the direct messages that wait for the link: [dict(at, id, person, text)]"""
    got = post.ig("GET", f"{uid}/conversations", tok, platform="instagram", limit=25,
                  fields="id,updated_time,messages.limit(8){id,created_time,from,message,shares}").get("data") or []
    by_code = {c: str(m["id"]) for m in media for c in _CODE.findall(str(m.get("permalink") or ""))}
    mine, now, out = {str(m["id"]): m for m in media}, datetime.now(timezone.utc), []
    find = lambda mid: news_of(mine[mid], comments_of(mid, tok) if int(mine[mid].get("comments_count") or 0) else [], name, st, page)      # noqa: E731
    for c in got:
        ms = sorted((c.get("messages") or {}).get("data") or [], key=lambda m: str(m.get("created_time")), reverse=True)
        a = dm_answer(ms, name, by_code, st, now, page, find)
        if a:
            out.append(dict(at=when(next(m for m in ms if m["id"] == a[0])["created_time"]), id=a[0], person=a[1], text=a[2]))
    return out


def run(page, count=False):
    if post.guard.is_off(page):      # owner 31 Dec: suspended by Instagram - not even a look
        print(f"{page} link messages: the page is off", flush=True)
        return dict(off=1)
    st = load(page)
    w = 0 if count else wait_min(st)
    if w:      # no Instagram call at all while the page waits
        print(f"{page} link messages: the next one in {w:.0f} min", flush=True)
        return dict(wait=w)
    if not count and not_its_turn(page, st):
        print(f"{page} link messages: looked at every 15 minutes", flush=True)
        return dict(wait=5)
    halt = post.guard.stopped() or post.ig_paused(page)
    if halt:      # 2 Jan 2027: Instagram limits or blocks the page, or posting is stopped everywhere: nothing is asked here either
        print(f"{page} link messages: wait for the page's posting - {safeerr.clean(halt)[:160]}", flush=True)
        return dict(halt=1)
    try:
        return look(page, st, count)
    except Exception as e:      # the page could not be read at all: who waits keeps waiting, the next try comes after 15 minutes
        if not count:
            pause(st, ERROR_MIN)
            save(page, st)
        print(f"{page} link messages: not read, the next try in {ERROR_MIN} min - {why(e)}", flush=True)
        return dict(not_read=1)


def look(page, st, count=False):
    """one look at the comments and the direct messages of the page, and one answer. The first error ends the look: nothing more is asked and nothing is sent"""
    tok = token(page)
    uid, name = post.ig_account(tok)
    remember_links(page, st)
    media = post.ig("GET", f"{uid}/media", tok, fields="id,comments_count,timestamp,permalink,caption", limit=100).get("data") or []
    video = {str(m["id"]): m.get("permalink") or "" for m in media}
    now = datetime.now(timezone.utc)
    n = dict(posts=len(media), comments=0, asked=0, sent=0, no_link=0, failed=0, dropped=0, dm=0, waiting=0)
    if not st.get("hand"):      # once (2 Jan 2027): who asked under a post made by hand since 31 Dec got nothing - those comments are read again
        st["hand"] = 1
        for m in media:
            if str(m["id"]) not in st["links"] and str(m.get("timestamp") or "") >= "2026-12-31T12":
                st["seen"].pop(str(m["id"]), None)
    errors, todo, read = [], [], {}      # todo: who waits for an answer, comments and direct messages in one list (owner 2 Jan 2027)
    for m in sorted(media, key=lambda m: st["bad"].get(str(m["id"]), 0)):      # a post that could not be read the last time comes last
        mid, k = str(m["id"]), int(m.get("comments_count") or 0)
        if k <= int(st["seen"].get(mid) or 0):
            continue
        try:
            cs = comments_of(mid, tok)
        except Exception as e:
            errors.append(why(e))
            if not LIMIT.search(errors[-1]):      # this post's own trouble: left alone after the second time, until it gets another comment
                st["bad"][mid] = st["bad"].get(mid, 0) + 1
                if st["bad"][mid] >= TRIES:
                    del st["bad"][mid]
                    st["seen"][mid] = k
            break
        st["bad"].pop(mid, None)
        read[mid] = k
        n["comments"] += len(cs)
        info = news_of(m, cs, name, st, page)      # looked up also when nobody asks yet: the list of the found news is kept 10 days only
        for c in cs:
            if c.get("username") == name or not asks(c.get("text")) or mark(c["id"]) in st["done"]:
                continue
            if now - when(c["timestamp"]) > timedelta(days=DAYS):
                continue
            n["asked"] += 1
            if not info.get("u"):
                n["no_link"] += 1
                continue
            todo.append(dict(at=when(c["timestamp"]), id=c["id"], post=mid, text=words(dict(info, v=video.get(mid) or info.get("v")), page)))
    if not errors and str(st.get("dm_off") or "") < f"{now:%Y-%m-%dT%H:%M}":
        try:
            dms = waiting_messages(uid, name, tok, media, st, page)
            n["dm"] = len(dms)
            for a in dms:
                if a["text"]:
                    todo.append(a)
                else:      # a post of ours whose news is not known
                    n["no_link"] += 1
                    st["done"][mark(a["id"])] = f"{now:%Y-%m-%d}"
        except Exception as e:
            errors.append("messages " + why(e))
            if re.search(r"code (?:10|200)\b", errors[-1]):      # the token may not read messages: the comments are answered without them, asked again tomorrow
                st["dm_off"] = f"{now + timedelta(hours=GIVE_UP_H):%Y-%m-%dT%H:%M}"
    for a in list(todo):
        t = st["tries"].get(mark(a["id"]))
        if t and now - datetime.fromisoformat(t[1]) > timedelta(hours=GIVE_UP_H):
            n["dropped"] += 1
            st["done"][mark(a["id"])] = f"{now:%Y-%m-%d}"
            todo.remove(a)
    todo.sort(key=lambda a: ((st["tries"].get(mark(a["id"])) or [0])[0] >= TRIES, a["at"]))
    for a in [] if count or errors else todo[:MAX_RUN]:
        gone = True
        try:
            send(uid, tok, "" if a.get("person") else a["id"], a["text"], a.get("person", ""))
            n["sent"] += 1
            pause(st, GAP_MIN)
        except Exception as e:
            errors.append(why(e))
            n["failed"] += 1
            gone = not (STOP.search(errors[-1]) or LATER.search(errors[-1]))      # else this one request cannot be answered (answered already, the viewer takes no messages)
            if not gone and not LIMIT.search(errors[-1]):
                t = st["tries"].get(mark(a["id"])) or [0, now.isoformat(timespec="seconds")]
                st["tries"][mark(a["id"])] = [t[0] + 1, t[1]]
        if gone:
            st["done"][mark(a["id"])] = f"{now:%Y-%m-%d}"
            todo.remove(a)
    if errors:
        pause(st, ERROR_MIN)
    n["waiting"] = len(todo)
    st["waiting"] = max(len(todo), int(st.get("waiting") or 0)) if errors and not n["failed"] else len(todo)      # a look that was not finished forgets nobody
    for mid, k in read.items():
        if not any(a.get("post") == mid for a in todo):
            st["seen"][mid] = k
    here = {str(m["id"]) for m in media}
    st["seen"], st["bad"] = ({k: v for k, v in st[x].items() if k in here} for x in ("seen", "bad"))
    if not count:
        save(page, st)
    print(f"{page} link messages: " + ", ".join(f"{k} {v}" for k, v in n.items()) + ("; " + " | ".join(dict.fromkeys(errors)) if errors else ""), flush=True)
    return n


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for p in args:
        try:
            check(p) if "--check" in sys.argv else run(p, "--count" in sys.argv)
        except Exception as e:
            print(f"{p}: not done - {why(e)}", flush=True)
