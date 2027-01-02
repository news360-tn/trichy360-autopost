"""The last check before Instagram (owner 31 Dec, the day Instagram suspended accounts): the same file in all 7 repositories.

  pages_off.json   the pages Instagram suspended. Nothing is tried for them: no post, no reading, no comment, no message, no token refresh. The owner
                   takes a page out of the list when Instagram has given it back.
  the stop         ONE account error on ONE page (blocked, restricted, logged out, suspended) stops EVERY page of all 7 repositories. Until 31 Dec such a
                   page waited 2 hours and tried again, while the others went on. Now nothing is tried again by itself: the owner looks at the
                   account first and then starts the workflow "start posting again" (start_again.yml) in the repository that stopped.
                   The stop is the file poster/prebuilt/_stop_all.json; the 7 repositories read each other's file.
  HOLD             the file poster/HOLD: the owner has not started posting in this repository. While it is there nothing is posted, read or answered on
                   Instagram, Facebook or YouTube, also when a workflow is switched on by mistake.
A page's normal limits (too many requests, the day's 50 posts) are no account error: that page waits as before (post.ig_pause)."""
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OFF_FILE = ROOT / "poster" / "pages_off.json"
STOP_FILE = ROOT / "poster" / "prebuilt" / "_stop_all.json"
REPOS = ("news360", "karur360", "salem360", "erode360", "trichy360", "tirupur360", "coimbatore360")
RAW = "https://raw.githubusercontent.com/news360-tn/{}-autopost/main/poster/{}?t={}"
STARTED = ROOT / "poster" / "started.json"      # {"day": "YYYY-MM-DD"} - the day the owner started posting again (start_again.yml)
_SEEN = {}      # repository -> (when it was asked, its answer)
SEEN_S = 120      # asked again after two minutes: a run can build for an hour while another page meets an account error

_ACCOUNT = re.compile(r"2207050|2207051|action is blocked|(?:account|access) is restricted|cannot access the app|log in to www\.instagram\.com|"
                      r"checkpoint|account (?:has been |is |was )?(?:disabled|suspended|deactivated)|not a confirmed user|deemed abusive|"
                      r"['\"]code['\"]: 368\b", re.I)      # 368 on Instagram = the action is blocked. Facebook's own 368 (a posting limit) never comes here: facebook._blocked
_LOGGED_OUT = re.compile(r"['\"]code['\"]: 190\b")
_ONLY_EXPIRED = re.compile(r"error_subcode['\"]: 463\b|session has expired|cannot parse access token", re.I)      # a token that ran out after 60 days or was pasted wrongly is no account error


class Stopped(RuntimeError):
    """nothing may be asked of Instagram now: the page is off, or everything is stopped"""


def log(*a):
    print(datetime.now(timezone.utc).strftime("%H:%M:%S"), "[guard]", *a, flush=True)


def off_pages():
    try:
        return {str(k): str(v) for k, v in json.loads(OFF_FILE.read_text(encoding="utf-8")).items() if k != "note"}
    except FileNotFoundError:
        return {}


def is_off(page):
    return str(page or "") in off_pages()


def account_error(e):
    """True when Instagram says something is wrong with the ACCOUNT (never for a normal limit, a refused picture or a slow answer)"""
    t = str(e)
    return bool(_ACCOUNT.search(t) or (_LOGGED_OUT.search(t) and not _ONLY_EXPIRED.search(t)))


def _far(repo, path):
    """a small state file of a repository: its content, {} when it has none. Raises when GitHub does not answer"""
    import requests
    import safeerr      # noqa: E402,F401 - errors without the token (public logs)
    r = requests.get(RAW.format(repo, path, int(time.time() // 60)), timeout=15)
    if r.status_code == 404:
        return {}
    r.raise_for_status()
    return r.json()


def _read(repo):
    at, why = _SEEN.get(repo, (0, ""))
    if time.time() - at > SEEN_S:
        try:
            d = _far(repo, "prebuilt/_stop_all.json")
            why = f"{d.get('page') or repo} on {str(d.get('at') or '')[:16]} UTC: {str(d.get('why') or '')[:160]}" if d else ""
        except Exception as e:      # the last answer stays
            log(f"the stop file of {repo} was not readable:", str(e)[:80])
        _SEEN[repo] = (time.time(), why)
    return why


def started_day():
    """the newest day the owner started posting again, in any of the 7 repositories ('' = never): every page then begins slowly (news_poster.ramp)"""
    days = []
    try:
        days.append(str(json.loads(STARTED.read_text(encoding="utf-8")).get("day") or ""))
    except Exception:
        pass
    if os.environ.get("GUARD_TEST") != "1":
        for repo in REPOS:
            try:
                days.append(str(_far(repo, "started.json").get("day") or ""))
            except Exception as e:
                log(f"the start day of {repo} was not readable:", str(e)[:80])
    return max(days, default="")


def stopped():
    """'' or why every page is stopped"""
    if os.environ.get("GUARD_TEST") == "1":      # tests/conftest.py: no test asks GitHub or leaves a stop file
        return ""
    if (ROOT / "poster" / "HOLD").exists():
        return "the owner has not started posting yet (poster/HOLD)"
    if STOP_FILE.exists():
        try:
            d = json.loads(STOP_FILE.read_text(encoding="utf-8"))
        except Exception:
            d = {}
        return f"{d.get('page') or 'a page'} on {str(d.get('at') or '')[:16]} UTC: {str(d.get('why') or 'account error')[:160]}"
    return next((w for w in map(_read, REPOS) if w), "")


def check(page):
    """before anything is asked of Instagram for this page"""
    if is_off(page):
        raise Stopped(f"{page} is off ({off_pages()[str(page)]}) - nothing is tried")
    why = stopped()
    if why:
        raise Stopped(f"posting is stopped on every page - {why}. Only the owner starts it again (workflow 'start posting again')")


def _clean(e):
    """the error without ids and tokens (the repository is public)"""
    m = re.search(r"['\"]message['\"]: ['\"](.*?)['\"], ['\"]", str(e))
    c = re.search(r"['\"]code['\"]: (\d+)", str(e))
    s = re.search(r"['\"]error_subcode['\"]: (\d+)", str(e))
    t = re.sub(r"[0-9]{6,}|[A-Za-z0-9_-]{25,}", "#", m.group(1) if m else str(e))
    return f"code {c.group(1) if c else '?'}{'/' + s.group(1) if s else ''}: {t[:200]}"


def saw(page, e):
    """every Instagram error passes here; an account error stops everything. Never raises."""
    try:
        if os.environ.get("GUARD_TEST") == "1" or not account_error(e) or STOP_FILE.exists():
            return False
        stop(page, _clean(e))
        return True
    except Exception as x:
        log("the stop was not saved:", str(x)[:150])
        return False


def stop(page, why):
    STOP_FILE.parent.mkdir(parents=True, exist_ok=True)
    STOP_FILE.write_text(json.dumps({"page": str(page), "why": why, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}, ensure_ascii=False,
                                    indent=1), encoding="utf-8")
    msg = f"Instagram account error on {page} ({why}) - posting is stopped on EVERY page. Look at the account in the Instagram app first."
    print(f"::error title=POSTING STOPPED ON ALL PAGES::{msg}", flush=True)
    try:
        with open(ROOT / ".post_alert", "a", encoding="utf-8") as f:      # this run turns red, GitHub writes to the owner
            f.write(f"POSTING STOPPED ON ALL PAGES: {msg}\n")
    except Exception:
        pass
    if os.environ.get("GITHUB_ACTIONS") == "true":      # saved at once: the next run of any repository reads it
        rel = str(STOP_FILE.relative_to(ROOT))
        for cmd in (["git", "config", "user.name", "news360-bot"], ["git", "config", "user.email", "news360-bot@users.noreply.github.com"],
                    ["git", "add", "-f", rel], ["git", "commit", "-qm", "posting stopped: Instagram account error", "--", rel], ["bash", "tools/push_state.sh"]):
            r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=240)
            if r.returncode:
                log("saving the stop:", " ".join(cmd[:2]), "-", (r.stderr or r.stdout).strip()[:150])


if __name__ == "__main__":
    print("off:", ", ".join(off_pages()) or "none", "| stopped:", stopped() or "no")
