"""owner 31 Dec: a viewer who comments LINK under a news, or sends LINK as a direct message, gets ONE private message with the link of the paper's own
report (a comment: Instagram private reply, one message per comment, at most 7 days after it; a direct message: an answer within 24 hours).
Never at once and never many together: a page sends ONE message in a run and the next one 10 to 15 minutes later (GAP_MIN), the oldest request first.
A direct message is answered only when it asks for the link; every other message (a correction, a removal) waits for the owner.

The repository and its logs are PUBLIC: a comment, a name or a message is never printed or saved here - only counts and keyed hashes of comment ids.
Usage: python poster/linkdm.py [--check | --count] <page> [<page> ...]
  --check   only asks Instagram whether the page's token may read comments and messages
  --count   counts the LINK comments that would be answered; nothing is sent or saved
  (none)    answers them; the state goes to poster/linkdm_state/<page>.json (saved by the workflow with tools/push_state.sh)"""
import hashlib
import hmac
import json
import os
import random
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import requests  # noqa: E402
import post      # noqa: E402

STATE = HERE / "linkdm_state"
MAX_RUN = 1            # messages of one page in one run (owner 31 Dec: 60 at once look like a machine)
GAP_MIN = (10, 15)     # minutes until the page's next message
DM_HOURS = 23          # a direct message is answered inside Meta's 24 hours
ASK_WHICH = "வணக்கம் 🙏 எந்த நியூஸ் என்று தெரியவில்லை. அந்த வீடியோவை இங்கே share பண்ணுங்க, அல்லது அதன் link அனுப்புங்க; நியூஸ் link அனுப்புறோம். (இது தானியங்கி பதில்)"
DAYS = 6               # Meta answers a comment up to 7 days old
KEEP = 21              # a post's link and a comment's mark are kept so many days
WORD = re.compile(r"(?<![a-z])l[iy]nk+s?(?![a-z])|லி[ங்ன்]+க்?(?:கு|க்)?(?![஀-௿])|இணைப்பு", re.I)
STOP = re.compile(r"code (?:4|10|17|32|102|190|200|368|429|613)\b")      # the token, the permission or a limit: the page waits for its next run


def why(e):
    """an Instagram error without ids: its code and words"""
    m = re.search(r"'message': ['\"](.*?)['\"], '", str(e))
    c = re.search(r"'code': (\d+)", str(e))
    s = re.search(r"'error_subcode': (\d+)", str(e))
    return f"code {c.group(1) if c else '?'}{'/' + s.group(1) if s and s.group(1) != '0' else ''}: {re.sub(r'[0-9]{6,}', '#', m.group(1) if m else str(e))[:200]}"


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
    return bool(WORD.search(t)) and len(t) <= 60 and not re.search(r"https?://|www\.", t)


def mark(comment_id):
    return hmac.new((post.BRIDGE_KEY or "n360").encode(), str(comment_id).encode(), hashlib.sha256).hexdigest()[:20]


def load(page):
    try:
        st = json.loads((STATE / f"{page}.json").read_text(encoding="utf-8"))
    except Exception:
        st = {}
    for k in ("seen", "done", "links"):
        st.setdefault(k, {})
    return st


def wait_min(st, now=None):
    """minutes until this page may send its next message (0 = now)"""
    try:
        return max(0.0, (datetime.fromisoformat(st["next"]) - (now or datetime.now(timezone.utc))).total_seconds() / 60)
    except (KeyError, ValueError, TypeError):
        return 0.0


def not_its_turn(page, st, now=None):
    """owner 31 Dec ("too many calls"): while nobody asks, the page's comments are read once in 15 minutes, not in every 5-minute run; after an answer every run looks again for half an hour"""
    now = now or datetime.now(timezone.utc)
    try:
        if now - datetime.fromisoformat(st["next"]) < timedelta(minutes=30):
            return False
    except (KeyError, ValueError, TypeError):
        pass
    if (now + timedelta(hours=5, minutes=30)).hour < 5:      # at night the runs themselves come every 15 minutes
        return False
    return now.minute // 5 % 3 != sum(page.encode()) % 3


def sent_now(st):
    st["next"] = (datetime.now(timezone.utc) + timedelta(minutes=random.uniform(*GAP_MIN))).isoformat(timespec="seconds")


def save(page, st):
    old = f"{datetime.now(timezone.utc) - timedelta(days=KEEP):%Y-%m-%d}"
    st["done"] = {k: v for k, v in st["done"].items() if v >= old}
    st["links"] = {k: v for k, v in st["links"].items() if v.get("d", "") >= old}
    STATE.mkdir(exist_ok=True)
    (STATE / f"{page}.json").write_text(json.dumps(st, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


def known(r, video=""):
    """what is kept of a post: u the paper's link, a an official site, p the paper, n the date of the news, l the line for its kind, v our video"""
    got = {"u": r["source"], "a": r.get("apply"), "p": r.get("paper"), "n": r.get("day"), "l": r.get("line"), "v": video}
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


def by_ref(comments, name):
    """a post the owner made by hand (poster/make_by_hand.py): the number in the page's own first comment, looked up in the day's news list"""
    ref = next((m.group(1) for c in comments if c.get("username") == name for m in [re.search(r"Ref: ?([0-9a-f]{8})\b", c.get("text") or "")] if m), "")
    try:
        found = json.loads((HERE.parent / "research_free" / "archive" / "day_list.json").read_text(encoding="utf-8")) if ref else {}
        v = next((v for k, v in found.items() if k.startswith(ref)), None)
    except Exception:
        v = None
    if not v:
        return {}
    r = {"source": v["u"], "at": f"{datetime.now(timezone.utc):%Y-%m-%d}"}
    try:
        r.update(post.link_info({"headline_ta": v.get("t"), "source": v["u"], "published": v.get("p")}))
    except Exception as e:
        print("a hand-made post's paper and line were not found:", str(e)[:80], flush=True)
    return known(r)


PAGE_TA = {"namakkal": "நாமக்கல் 360", "rasipuram": "ராசிபுரம் 360", "salem": "சேலம் 360", "karur": "கரூர் 360", "erode": "ஈரோடு 360", "trichy": "திருச்சி 360",
           "tirupur": "திருப்பூர் 360", "coimbatore": "கோயம்புத்தூர் 360", "madurai": "மதுரை 360", "ranipet": "ராணிப்பேட்டை 360", "kallakurichi": "கள்ளக்குறிச்சி 360", "news360tn": "News 360"}
MAX_BYTES = 1000       # Instagram takes no longer message; a Tamil letter is 3 bytes


def words(info, page=""):
    """the answer in the owner's form (31 Dec, night): the paper, the date, the paper's link, our video, one line for this kind of news, the page.
    A message that would be too long loses the line first, then the official site, the date and the video; never the paper's link"""
    link = requests.utils.requote_uri(info["u"])      # Instagram: a link in a message must be a valid address - Tamil letters are written as %E0...
    link = link if len(link) < MAX_BYTES - 60 else info["u"]
    part = {"p": f"📰 News Source: {info['p']}" if info.get("p") else "", "n": f"📅 Date: {info['n']}" if info.get("n") else "", "u": f"🔗 {link}",
            "a": f"🌐 அதிகாரப்பூர்வ இணையதளம்: {info['a']}" if info.get("a") else "", "v": f"🎬 News Video: {info['v']}" if info.get("v") else "", "l": info.get("l") or "",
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


def dm_answer(messages, name, by_code, st, now, page=""):
    """(message id, person, text) for a conversation whose newest message asks for the link, else None. `messages` newest first; `by_code`: post code -> media id.
    The news is found by the post the person shared or whose link they wrote (in their last messages); unknown = asked once which news it is"""
    new = messages[0] if messages else {}
    who = new.get("from") or {}
    if not who.get("id") or who.get("username") == name or mark(new.get("id")) in st["done"]:
        return None
    mine = [m for m in messages if (m.get("from") or {}).get("id") == who["id"]]
    fresh = [m for m in mine if now - datetime.strptime(m["created_time"], "%Y-%m-%dT%H:%M:%S%z") < timedelta(hours=DM_HOURS)]
    if new not in fresh or not any(asks(m.get("message")) for m in fresh):
        return None
    for m in fresh:
        text = " ".join([str(m.get("message") or "")] + [str(x.get("link") or "") for x in ((m.get("shares") or {}).get("data") or [])])
        for code in _CODE.findall(text):
            info = st["links"].get(by_code.get(code) or "")
            if info:
                return new["id"], who["id"], words(dict(info, v=info.get("v") or f"https://www.instagram.com/reel/{code}/"), page)
        for mid, info in st["links"].items():
            if re.search(rf"(?<!\d){re.escape(mid)}(?!\d)", text):
                return new["id"], who["id"], words(info, page)
    asked = any((m.get("from") or {}).get("username") == name and str(m.get("message") or "").startswith(ASK_WHICH[:25]) for m in messages)
    return None if asked else (new["id"], who["id"], ASK_WHICH)


def answer_messages(uid, name, tok, media, st, count=False, page=""):
    """0 or 1 direct message answered (the oldest request first)"""
    got = post.ig("GET", f"{uid}/conversations", tok, platform="instagram", limit=25,
                  fields="id,updated_time,messages.limit(8){id,created_time,from,message,shares}").get("data") or []
    by_code = {c: str(m["id"]) for m in media for c in _CODE.findall(str(m.get("permalink") or ""))}
    now, todo = datetime.now(timezone.utc), []
    for c in got:
        ms = sorted((c.get("messages") or {}).get("data") or [], key=lambda m: str(m.get("created_time")), reverse=True)
        a = dm_answer(ms, name, by_code, st, now, page)
        if a:
            todo.append((str(ms[0].get("created_time")), a))
    if todo and not count:
        _, (mid, person, text) = min(todo)
        st["done"][mark(mid)] = f"{now:%Y-%m-%d}"      # also when it fails: the same message is never tried twice
        send(uid, tok, "", text, person)
        sent_now(st)
    return len(todo)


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
    tok = token(page)
    uid, name = post.ig_account(tok)
    remember_links(page, st)
    media = post.ig("GET", f"{uid}/media", tok, fields="id,comments_count,timestamp,permalink", limit=100).get("data") or []
    media.sort(key=lambda m: str(m.get("timestamp") or ""))      # the oldest news first: its comments wait longest
    video = {str(m["id"]): m.get("permalink") or "" for m in media}
    now = datetime.now(timezone.utc)
    n = dict(posts=len(media), comments=0, asked=0, sent=0, no_link=0, failed=0, dm=0)
    errors, stop = [], False
    for m in media:
        mid, k = str(m["id"]), int(m.get("comments_count") or 0)
        if stop or k <= int(st["seen"].get(mid) or 0):
            continue
        try:
            cs = comments_of(mid, tok)
        except Exception as e:
            errors.append(why(e))
            continue
        n["comments"] += len(cs)
        left = False
        if mid not in st["links"] and by_ref(cs, name):      # remembered at once: the day's list is kept 3 days only
            st["links"][mid] = by_ref(cs, name)
        for c in cs:
            if c.get("username") == name or not asks(c.get("text")) or mark(c["id"]) in st["done"]:
                continue
            if now - datetime.strptime(c["timestamp"], "%Y-%m-%dT%H:%M:%S%z") > timedelta(days=DAYS):
                continue
            n["asked"] += 1
            info = st["links"].get(mid) or {"u": own_link(cs, name)}
            if not info["u"]:
                n["no_link"] += 1
                continue
            if count:
                continue
            if stop or n["sent"] + n["failed"] >= MAX_RUN:      # owner 31 Dec: also after an error nothing more is sent at once
                left = True
                continue
            try:
                send(uid, tok, c["id"], words(dict(info, v=video.get(mid) or info.get("v")), page))
                n["sent"] += 1
                sent_now(st)
            except Exception as e:
                errors.append(why(e))
                if STOP.search(errors[-1]):
                    stop = left = True
                    continue
                n["failed"] += 1      # this one comment cannot be answered (answered already, the viewer takes no messages): never tried again
                sent_now(st)
            st["done"][mark(c["id"])] = f"{now:%Y-%m-%d}"
        if not left:
            st["seen"][mid] = k
    st["seen"] = {k: v for k, v in st["seen"].items() if k in {str(m["id"]) for m in media}}
    if not stop and not n["sent"] and not n["failed"]:      # comments first; a direct message when no comment waits
        try:
            n["dm"] = answer_messages(uid, name, tok, media, st, count, page)
        except Exception as e:
            errors.append("messages " + why(e))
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
