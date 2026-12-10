"""owner 9-10 Dec: Instagram collaboration invites, shared by the news posts (poster/post.py) and the daily gold rate reel
(goldrate/gold_daily.py). The rasipalan has its own copy in rasipalan/rasi_daily.py (_invites / join_collab).

Meta serves <ig-user>/collaboration_invites only with the Facebook login: graph.facebook.com and the page's Facebook token
(env FB_PAGE_ID_<PAGE> / FB_TOKEN_<PAGE>). graph.instagram.com answers "Unsupported post request", but it is still tried after
the Facebook login in case Meta adds it there. Nothing here prints a token."""
import json
import os
import time

import requests

GROUPS = {"namakkal": ["rasipuram", "salem", "karur"], "coimbatore": ["erode", "tirupur", "trichy"]}      # owner page: its 3 collaborators
OWNER = {c: o for o, cs in GROUPS.items() for c in cs}
HANDLES = {"namakkal": "namakkal360.official", "rasipuram": "rasipuram360.official", "salem": "salem360.official",
           "karur": "karur360.official", "coimbatore": "coimbatore360.official", "erode": "erode360.official",
           "tirupur": "tiruppur360.official", "trichy": "trichy360.official"}
IG = "https://graph.instagram.com"


def _graph():
    return "https://graph.facebook.com/" + os.environ.get("FB_GRAPH_VER", "v26.0")


def _ig(method, path, token, **params):
    params["access_token"] = token
    r = requests.request(method, f"{IG}/{path}", params=params if method == "GET" else None,
                         data=params if method == "POST" else None, timeout=60)
    d = r.json()
    if r.status_code >= 400 or "error" in d:
        raise RuntimeError(f"Instagram {path.split('/')[-1]}: {str(d.get('error', d))[:200]}")
    return d


def invites(page, method, ig_token=None, **params):
    """GET (list) or POST (accept) <page's ig-user>/collaboration_invites. ig_token(page) -> the page's Instagram token, for the
    second try. Raises RuntimeError with both reasons when neither login works."""
    errs = []
    k = page.upper()
    pid, tok = os.environ.get("FB_PAGE_ID_" + k, "").strip(), os.environ.get("FB_TOKEN_" + k, "").strip()
    if pid and tok:
        try:
            r = requests.get(f"{_graph()}/{pid}", params={"fields": "instagram_business_account", "access_token": tok}, timeout=60).json()
            igid = ((r or {}).get("instagram_business_account") or {}).get("id")
            if not igid:
                raise RuntimeError("the Facebook page has no Instagram account linked: " + str((r or {}).get("error", r))[:150])
            q = dict(params, access_token=tok)
            r = requests.request(method, f"{_graph()}/{igid}/collaboration_invites", params=q if method == "GET" else None,
                                 data=q if method == "POST" else None, timeout=60).json()
            if "error" in r:
                raise RuntimeError(str(r["error"].get("message", r["error"]) if isinstance(r["error"], dict) else r["error"])[:200])
            return r
        except Exception as e:
            errs.append("facebook login: " + str(e)[:200])
    else:
        errs.append(f"facebook login: FB_PAGE_ID_{k} / FB_TOKEN_{k} not set here")
    if ig_token:
        try:
            itok = ig_token(page)
            uid = _ig("GET", "me", itok, fields="user_id")["user_id"]
            return _ig(method, f"{uid}/collaboration_invites", itok, **params)
        except Exception as e:
            errs.append("instagram login: " + str(e)[:200])
    raise RuntimeError("; ".join(errs))


def accept(page, media_id, ig_token=None):
    """page accepts the invite of media_id (raises when it cannot)"""
    return invites(page, "POST", ig_token, media_id=str(media_id), accept="true")


def find(data, mark, owner_handle):
    """today's invite from owner_handle whose caption has mark -> (media_id, permalink) or None. An invite without a caption
    in the answer counts when it is from the owner page."""
    for inv in data or []:
        mid = str(inv.get("media_id") or inv.get("id") or "")
        who = str(inv.get("media_owner_username") or inv.get("owner_username") or inv.get("username") or "")
        cap = inv.get("caption") or inv.get("media_caption")
        if not mid or (who and who.lower() != owner_handle.lower()):
            continue
        if cap is None or mark in cap:
            return mid, str(inv.get("permalink") or inv.get("media_url") or "")
    return None


def join(page, mark, wait_s, ig_token=None, log=print, sleep=time.sleep, clock=time.monotonic, every=120):
    """collaborator page: wait (at most wait_s) for the group owner's invite whose caption has mark and accept it.
    (media_id, link) when accepted; None -> the page posts its own as before (no owner, no invite in time, invites not readable)"""
    owner = OWNER.get(page)
    if not owner:
        return None
    oh = HANDLES[owner]
    end = clock() + max(0, wait_s)
    while True:
        try:
            hit = find((invites(page, "GET", ig_token) or {}).get("data"), mark, oh)
        except Exception as e:
            log(f"{page}: collaboration invites cannot be read ({str(e)[:250]}) - it posts its own as before")
            return None
        if hit:
            try:
                accept(page, hit[0], ig_token)
            except Exception as e:
                log(f"{page}: {oh}'s invite not accepted ({str(e)[:250]}) - it posts its own as before")
                return None
            log(f"{page}: accepted {oh}'s post as collaborator - the same reel shows on this page (nothing posted separately)")
            return hit
        if clock() >= end:
            log(f"{page}: no invite from {oh} in {int(wait_s // 60)} min - it posts its own as before")
            return None
        log(f"{page}: waiting for {oh}'s invite - checking again in {every // 60} min")
        sleep(every)


def collaborators(page):
    """the owner page's 3 collaborator usernames (as the API wants them), else []"""
    return [HANDLES[c] for c in GROUPS.get(page, [])]


def as_param(users):
    return json.dumps(list(users))
