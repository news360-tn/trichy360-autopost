"""owner 31 Dec: a viewer who comments LINK under a news gets ONE private message with the link of the paper's own report (Instagram private reply:
one message per comment, at most 7 days after it). The voice and the end card of the reel say so (reel/reel4.py).

The repository and its logs are PUBLIC: a comment, a name or a message is never printed or saved here - only counts and keyed hashes of comment ids.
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
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import requests  # noqa: E402
import post      # noqa: E402

STATE = HERE / "linkdm_state"
MAX_RUN = 60           # messages of one page in one run (Meta allows 750 an hour)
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


def save(page, st):
    old = f"{datetime.now(timezone.utc) - timedelta(days=KEEP):%Y-%m-%d}"
    st["done"] = {k: v for k, v in st["done"].items() if v >= old}
    st["links"] = {k: v for k, v in st["links"].items() if v.get("d", "") >= old}
    STATE.mkdir(exist_ok=True)
    (STATE / f"{page}.json").write_text(json.dumps(st, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


def remember_links(page, st):
    """the article links of the page's own posts (poster/posted keeps them 3 days only)"""
    for f in (HERE / "posted").glob(f"*-{page}-*.json"):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if r.get("media_id") and r.get("source"):
            st["links"][str(r["media_id"])] = {"u": r["source"], "d": str(r.get("at") or "")[:10], **({"a": r["apply"]} if r.get("apply") else {})}

    try:      # Madurai, Ranipet, Kallakurichi, news360.tn keep their posts in one file
        for r in json.loads((HERE / "pcpages_state" / f"{page}.json").read_text(encoding="utf-8")).get("news") or []:
            if r.get("media_id") and r.get("lk") and r.get("source"):
                st["links"][str(r["media_id"])] = {"u": r["source"], "d": str(r.get("at") or "")[:10], **({"a": r["apply"]} if r.get("apply") else {})}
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


def words(link, apply=""):
    t = f"வணக்கம் 🙏 நீங்கள் கேட்ட நியூஸோட Full Details:\n{link}"
    if apply:
        t += f"\n\nஅதிகாரப்பூர்வ இணையதளம்: {apply}"
    return t + "\n\nதிருத்தம் இருந்தால் இங்கேயே சொல்லுங்கள்."


def send(uid, tok, comment_id, text):
    r = requests.post(post.ig_url(f"{uid}/messages"), headers={"Authorization": f"Bearer {tok}"}, timeout=60,
                      json={"recipient": {"comment_id": str(comment_id)}, "message": {"text": text}})
    data = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in data:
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


def run(page, count=False):
    tok = token(page)
    uid, name = post.ig_account(tok)
    st = load(page)
    remember_links(page, st)
    media = post.ig("GET", f"{uid}/media", tok, fields="id,comments_count,timestamp", limit=100).get("data") or []
    now = datetime.now(timezone.utc)
    n = dict(posts=len(media), comments=0, asked=0, sent=0, no_link=0, failed=0)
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
            if stop or n["sent"] >= MAX_RUN:
                left = True
                continue
            try:
                send(uid, tok, c["id"], words(info["u"], info.get("a", "")))
                n["sent"] += 1
                time.sleep(1)
            except Exception as e:
                errors.append(why(e))
                if STOP.search(errors[-1]):
                    stop = left = True
                    continue
                n["failed"] += 1      # this one comment cannot be answered (answered already, the viewer takes no messages): never tried again
            st["done"][mark(c["id"])] = f"{now:%Y-%m-%d}"
        if not left:
            st["seen"][mid] = k
    st["seen"] = {k: v for k, v in st["seen"].items() if k in {str(m["id"]) for m in media}}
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
