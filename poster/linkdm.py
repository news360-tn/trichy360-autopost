"""owner 31 Dec: a viewer who comments LINK under a news gets ONE private message with the link of the paper's own report (Instagram private reply:
one message per comment, at most 7 days after it). The voice and the end card of the reel say so (reel/reel4.py).

The repository and its logs are PUBLIC: a comment, a name or a message is never printed or saved here - only counts and hashed comment ids.
Usage: python poster/linkdm.py [--check] <page> [<page> ...]      (--check: only asks Instagram whether the page's token may read and send messages)"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import post      # noqa: E402


def why(e):
    """an Instagram error without ids: its code and words"""
    m = re.search(r"'message': ['\"](.*?)['\"], '", str(e))
    c = re.search(r"'code': (\d+)", str(e))
    return f"code {c.group(1) if c else '?'}: {re.sub(r'[0-9]{6,}', '#', m.group(1) if m else str(e))[:200]}"


def check(page):
    """what this page's token may do; nothing is sent"""
    tok = post.bridge_get("token", page=page)["token"]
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


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for p in args:
        try:
            check(p)
        except Exception as e:
            print(f"{p}: not checked - {why(e)}", flush=True)
