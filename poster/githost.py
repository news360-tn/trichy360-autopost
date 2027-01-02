"""owner 24 Nov ("my final goal: post to Instagram, Facebook and YouTube without anything stopping"): when Cloudinary refuses a file
(monthly credits used up, account disabled, any error), the file is kept in THIS page's own public GitHub repository
(media/<YYYYMMDD>/<hash>.<ext>) through the GitHub contents API, and its raw link is used instead - so a news picture, a rasipalan /
gold photo or (last resort) a video still gets a public link. Pictures are served as image/jpeg / image/png. Folders older than
KEEP_DAYS are removed by cloudclean.yml. Needs GH_MEDIA_TOKEN (the workflow's own github.token) and GITHUB_REPOSITORY (set by GitHub
Actions); without them nothing changes (Cloudinary's error is raised as before). Never prints the token."""
import base64
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import requests
import safeerr      # noqa: E402,F401 - errors without the token (public logs)

KEEP_DAYS = 1      # owner 25 Nov: old media kept 24 hours only (cloudclean.yml)
API = "https://api.github.com/repos/{repo}/contents/{path}"


def enabled():
    return bool(os.environ.get("GH_MEDIA_TOKEN") and os.environ.get("GITHUB_REPOSITORY"))


def host(data, name="file.jpg", kind="image"):
    """bytes -> raw.githubusercontent.com link (pinned to the commit, so it works at once). Raises on failure."""
    if not enabled():
        raise RuntimeError("GitHub media fallback not set up (GH_MEDIA_TOKEN)")
    repo = os.environ["GITHUB_REPOSITORY"]
    ext = Path(name).suffix.lower() or (".mp4" if kind == "video" else ".jpg")
    path = f"media/{datetime.now(timezone.utc):%Y%m%d}/{hashlib.sha1(data).hexdigest()[:16]}{ext}"
    head = {"Authorization": "Bearer " + os.environ["GH_MEDIA_TOKEN"], "Accept": "application/vnd.github+json"}
    r = requests.put(API.format(repo=repo, path=path), headers=head, timeout=300,
                     json={"message": f"media fallback (Cloudinary refused) {path}", "content": base64.b64encode(data).decode()})
    if r.status_code == 422:      # the same file was stored before: its link on the branch
        return f"https://raw.githubusercontent.com/{repo}/HEAD/{path}"
    r.raise_for_status()
    sha = (r.json().get("commit") or {}).get("sha") or "HEAD"
    return f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"


def host_file(path, kind="image"):
    p = Path(path)
    return host(p.read_bytes(), p.name, kind)


CLD_STATE = Path(__file__).resolve().parent / "prebuilt" / "_cloudinary_full.json"      # owner 14 Dec: {"day", "why"} (committed by post.yml)
_REAL_STATE = CLD_STATE
_CLD = {}      # this job: "why" ('' = Cloudinary may be used) once worked out, "told" once logged
_GIVEN_UP = re.compile(r"disabled|credit|quota|exceeded", re.I)


def _day():
    return f"{datetime.now(timezone.utc):%Y-%m-%d}"


def cloudinary_full(why):
    """owner 14 Dec: Cloudinary is skipped for the rest of the UTC day (this job and, through CLD_STATE, the later jobs)"""
    _CLD["why"] = why
    if os.environ.get("PYTEST_CURRENT_TEST") and CLD_STATE == _REAL_STATE:
        return      # a test never writes the real file (the posting job commits poster/prebuilt)
    try:
        CLD_STATE.parent.mkdir(parents=True, exist_ok=True)
        CLD_STATE.write_text(json.dumps({"day": _day(), "why": why}, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def cloudinary_refused(e):
    """an upload Cloudinary refused for good (account disabled / credits used up, HTTP 401 / 403 / 420): skipped for the day"""
    code = getattr(getattr(e, "response", None), "status_code", None)
    if code in (401, 403, 420) or _GIVEN_UP.search(str(e)):
        cloudinary_full(f"upload refused ({code or str(e)[:80]})")


def _usage_full():
    cloud = os.environ.get("CLOUDINARY_CLOUD", "").strip()
    auth = (os.environ.get("CLOUDINARY_API_KEY", "").strip(), os.environ.get("CLOUDINARY_API_SECRET", "").strip())
    if not (cloud and all(auth)):
        return ""
    try:
        import cloudclean
        pct = cloudclean.used_percent(cloud, auth)
    except Exception:
        return ""      # usage not readable (e.g. 403: key of another account) - Cloudinary is tried as before
    if pct >= 100:
        why = f"{pct:.0f}% of the monthly credits used (the account is disabled at 100%)"
        cloudinary_full(why)
        return why
    return ""


def cloudinary_skip(log=print):
    """owner 14 Dec (Tirupur 134%, Salem 121%, Erode 102% of the monthly credits - every picture and reel still asked Cloudinary first and
    waited for its refusal): '' = Cloudinary may be used; else why it is skipped today. Its usage is read once per job (the answer is
    kept for the day); logged once."""
    if "why" not in _CLD:
        why = ""
        try:
            d = json.loads(CLD_STATE.read_text(encoding="utf-8"))
            why = (d.get("why") or "") if d.get("day") == _day() else ""
        except Exception:
            pass
        _CLD["why"] = why or _usage_full()
    if _CLD["why"] and not _CLD.get("told"):
        _CLD["told"] = 1
        log(f"Cloudinary skipped today: {_CLD['why']} - the next host is used")
    return _CLD["why"]


def fallback(cloud_fn, path_or_data, kind="image", name="file.jpg", log=print):
    """owner 25 Nov: Cloudflare R2 first (poster/r2host.py, when its secrets are saved), then cloud_fn() (the Cloudinary upload),
    and when that raises too and the fallback is set up, the GitHub link. owner 14 Dec: R2 that is full today and Cloudinary at 100 %
    of its credits are skipped at once (logged once per job), not asked before every file"""
    try:
        import r2host
        if r2host.enabled() and not (hasattr(r2host, "full_today") and r2host.full_today()):
            try:
                if isinstance(path_or_data, (bytes, bytearray)):
                    return r2host.put(bytes(path_or_data), name, kind)
                return r2host.put_file(path_or_data, kind)
            except Exception as e:
                log(f"Cloudflare R2 refused ({str(e)[:160]}) - trying Cloudinary")
    except ImportError:
        pass
    why = cloudinary_skip(log)
    if why:
        if not enabled():
            raise RuntimeError(f"Cloudinary skipped today: {why} (GitHub media fallback not set up)")
    else:
        try:
            return cloud_fn()
        except Exception as e:
            cloudinary_refused(e)
            if not enabled():
                raise
            log(f"Cloudinary refused ({str(e)[:160]}) - this {kind} is kept in the page's GitHub repository instead (posting goes on)")
    if isinstance(path_or_data, (bytes, bytearray)):
        return host(bytes(path_or_data), name, kind)
    return host_file(path_or_data, kind)
