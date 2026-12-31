"""owner 18 Nov: GitHub skipped / delayed most scheduled runs (17-18 Nov: rasipalan at 3 PM, gold at 6 PM instead of 7:31 / 9:40 AM).
The posting job keeps itself running all day (a live run starts the next one), so it starts the daily jobs when they are due:
  rasipalan  from 05:05 IST (owner 14 Dec: was 06:43) until today's post is saved for every page of this repo (the job polls the sources until they have it)
  gold rate  from 09:40 IST until today's post is saved (MJDTA fixes the rate at 9:30 AM)
  afternoon gold check  from 15:40 IST (MJDTA fixes it again at 3:30 PM) until today's afternoon check is saved
  news round when the last collection round started more than 4 h 15 min ago
  YouTube details e-mail (owner 21 Nov: GitHub skipped every one - no "posted" e-mail came) from 12:30 / 21:30 IST when that
    e-mail did not run since 12:05 / 21:05
  Cloudinary clean-up when it has not run for 6 h 30 min (GitHub skipped 3 of its 4 runs a day)
  power-cut check (owner 11 Dec; owner 13 Dec: at :15 and :45 IST, never more than 40 min apart) 05:15-22:15 IST: since 16 Nov GitHub started the hourly powercut.yml only 2-6 times a
    day (it should run ~34), so our power-cut reels went out 6-15 h after the notice and the same cut on another page took the views
It never posts anything itself, and never starts a job that is queued, running, or was started in the last 40-45 minutes.
python poster/watchdog.py   (needs GH_TOKEN and GITHUB_REPOSITORY; DRY=1 prints what it would start)"""
import datetime as d
import json
import os
import subprocess
import sys
from pathlib import Path as d_path

sys.path.insert(0, str(d_path(__file__).resolve().parent))

IST = d.timezone(d.timedelta(hours=5, minutes=30))
REPO = os.environ.get("GITHUB_REPOSITORY", "")
DRY = os.environ.get("DRY", "") == "1"
BUSY = ("queued", "in_progress", "waiting", "pending", "requested")


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def raw(path):
    r = gh("api", f"repos/{REPO}/contents/{path}", "-H", "Accept: application/vnd.github.raw")
    return r.stdout if r.returncode == 0 else None


def names(path):
    r = gh("api", f"repos/{REPO}/contents/{path}", "-q", ".[].name")
    return r.stdout.split() if r.returncode == 0 else None


def runs(wf):
    """[(status, created_at)] newest first; None when the workflow is missing or GitHub did not answer"""
    r = gh("api", f"repos/{REPO}/actions/workflows/{wf}/runs?per_page=5", "-q", '.workflow_runs[]|"\\(.status) \\(.created_at)"')
    if r.returncode != 0:
        return None
    out = []
    for line in r.stdout.splitlines():
        try:
            st, ts = line.split()
            out.append((st, d.datetime.fromisoformat(ts.replace("Z", "+00:00"))))
        except ValueError:
            pass
    return out


def busy(rs, now, minutes):
    """a run is queued / running, or one started less than `minutes` ago (unknown = busy: never start blind)"""
    if rs is None:
        return True
    return any(st in BUSY or (now - t).total_seconds() < minutes * 60 for st, t in rs)


def posted_today(folder, prefix, today):
    """True when every saved post file in folder (name starting with prefix) is dated today; None when there is no such file"""
    files = [n for n in (names(folder) or []) if n.startswith(prefix) and n.endswith(".json")
             and not n.startswith("rasis_")]      # owner 25 Nov: rasis_<page>_<date>.json is the shared rasipalan text, not a post record
    if not files:
        return None
    for n in files:
        try:
            d = json.loads(raw(f"{folder}/{n}") or "{}")
        except ValueError:
            return False
        if isinstance(d, dict) and d.get("date") != today:
            return False
    return True


def start(wf, *inputs):
    args = ["workflow", "run", wf, "-R", REPO]
    for i in inputs:
        args += ["-f", i]
    if DRY:
        print("DRY - would start", wf, *inputs)
        return
    r = gh(*args)
    print(("started " if r.returncode == 0 else "could not start ") + wf, (r.stderr or "").strip()[:200])


ROUNDS = ((0, 15), (4, 15), (8, 15), (12, 15), (16, 15), (20, 15))      # owner 12 Dec: 6 rounds (IST), 45 min before Kovai Minnal's


def round_overdue(now, round_runs):
    """a scheduled round passed 25+ min ago (within the last 2 h) and no round started since: GitHub skipped / delayed it.
    Never at night: after 22:00 nothing is restarted until the 04:00 round (nothing is posted 00:00-05:00 anyway)."""
    ist = now.astimezone(IST)
    due = [ist.replace(hour=h, minute=m, second=0, microsecond=0) for h, m in ROUNDS]
    due = [x for x in due if x + d.timedelta(minutes=15) <= ist]      # owner 12 Dec: restarted 15 min late (was 25) - news ready by 05:45
    if not due or ist - due[-1] > d.timedelta(hours=2):
        return False
    return not busy(round_runs, now, int((ist - due[-1]).total_seconds() // 60) + 10)


def page_names():
    name = REPO.split("/")[-1]
    return ("namakkal", "rasipuram") if name.startswith("news360") else (name.split("360")[0],)


def daily_on(what):
    """owner 31 Dec: config "daily_posts" - the rasipalan and the gold rate are off until the owner wants them again"""
    if os.environ.get("DAILY_POSTS_ON") == "1":      # the older tests
        return True
    try:
        return bool((json.loads((d_path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8")).get("daily_posts") or {}).get(what, True))
    except Exception:
        return False


def all_paused(now):
    """owner 21 Nov: True when every page of this repo has its Instagram posting paused (a block / limit) - no rasipalan / gold restart"""
    pages = page_names()
    for pg in pages:
        try:
            until = d.datetime.fromisoformat(json.loads(raw(f"poster/prebuilt/_ig_paused_{pg}.json") or "{}").get("until", ""))
        except (ValueError, TypeError):
            return False
        if until <= now:
            return False
    return bool(pages)


YT_SLOTS = (("am", 12, 5, 180), ("pm", 21, 5, 170))      # owner 21 Nov: the YouTube details e-mails (12:05 / 21:05 IST), minutes they may wait


def yt_due(now, yt_runs):
    """'am' / 'pm' when that e-mail's time passed 25+ min ago (at most ~3 h ago) and no e-mail run started since it; else ''"""
    if yt_runs is None:
        return ""
    ist = now.astimezone(IST)
    for slot, h, m, window in YT_SLOTS:
        t = ist.replace(hour=h, minute=m, second=0, microsecond=0)
        if t + d.timedelta(minutes=25) <= ist < t + d.timedelta(minutes=window):
            if any(st in BUSY or x >= t for st, x in yt_runs):
                return ""
            return slot
    return ""


REPORT_SLOTS = ((9, 0), (13, 0), (18, 0), (22, 0))      # owner 21 Nov: the posted report for all pages (news360 posted_report.yml)


def report_due(now, rep_runs):
    """True when a report time passed 25+ min ago (at most 2 h ago) and no report run started since it"""
    if rep_runs is None:
        return False
    ist = now.astimezone(IST)
    for h, m in REPORT_SLOTS:
        t = ist.replace(hour=h, minute=m, second=0, microsecond=0)
        if t + d.timedelta(minutes=25) <= ist < t + d.timedelta(hours=2):
            return not any(st in BUSY or x >= t for st, x in rep_runs)
    return False


DAILY_FROM, DAILY_TO = 40, 12 * 60      # owner 12 Dec: the daily posted-news summary (00:10 IST) - GitHub sent 11 Dec's at 3:25 PM


def daily_report_due(now, rep_runs, sent_day):
    """True 00:40-12:00 IST when yesterday's daily summary is not saved as sent and no report run is queued / running or started in
    the last 40 min. rep_runs None (this repo has no posted_report.yml): never. posted_report.py itself never sends a day twice"""
    if rep_runs is None:
        return False
    ist = now.astimezone(IST)
    hm = ist.hour * 60 + ist.minute
    yday = (ist - d.timedelta(days=1)).strftime("%Y-%m-%d")
    return DAILY_FROM <= hm < DAILY_TO and sent_day != yday and not busy(rep_runs, now, 40)


def clean_due(now, clean_runs, minutes=390):
    """the Cloudinary clean-up has not started for 6 h 30 min (its schedule is every 6 hours)"""
    return clean_runs is not None and not busy(clean_runs, now, minutes)


PC_FROM, PC_TO, PC_EVERY = 5 * 60 + 15, 22 * 60 + 15, 30      # owner 12 Dec: power-cut check every 30 min 05:15-22:15 IST (was 50 from 05:45)


# owner 13 Dec (deep analysis): Kovai Minnal's check runs at about :50; ours drifted to about :03 / :33 - the check now lands at :15 and
# :45 IST (a run up to 10 minutes before a slot counts for it), and never more than 40 minutes apart
PC_SLOTS, PC_GRACE, PC_MAX_GAP = (15, 45), 10, 40


def powercut_due(now, pc_runs):
    """True inside 05:15-22:15 IST when no power-cut check is queued / running and none started since the latest :15 / :45 IST slot
    (less PC_GRACE minutes); also when none started in the last PC_MAX_GAP (40) minutes"""
    if pc_runs is None:
        return False
    ist = now.astimezone(IST)
    hm = ist.hour * 60 + ist.minute
    if not PC_FROM <= hm < PC_TO:
        return False
    slot = max((m for m in PC_SLOTS if m <= ist.minute), default=None)
    back = ist.minute - slot if slot is not None else ist.minute + 60 - max(PC_SLOTS)
    return not busy(pc_runs, now, back + PC_GRACE) or not busy(pc_runs, now, PC_MAX_GAP)


PCPAGES_FROM, PCPAGES_TO, PCPAGES_EVERY, PCPAGES_NIGHT = 5 * 60 + 30, 22 * 60 + 5, 30, 120


def pcpages_due(now, pcp_runs):
    """owner 24 Dec: Madurai, Ranipet, Kallakurichi (pcpages.yml, only in trichy360) - GitHub started the half-hourly job only 4-5 times a day,
    so a page got one news a day. True when no run is queued / running or started in the last 30 minutes (22:05-05:30 IST: 2 hours)"""
    if pcp_runs is None:
        return False
    ist = now.astimezone(IST)
    day = PCPAGES_FROM <= ist.hour * 60 + ist.minute < PCPAGES_TO
    return not busy(pcp_runs, now, PCPAGES_EVERY if day else PCPAGES_NIGHT)


def statewide_due(now, st_runs):
    """owner 29 Dec: news360.tn (statewide.yml, only in trichy360) - 15 posters a day need a run every half hour from 05:55 to 22:00 IST"""
    if st_runs is None:
        return False
    ist = now.astimezone(IST)
    return 5 * 60 + 55 <= ist.hour * 60 + ist.minute < 22 * 60 and not busy(st_runs, now, 30)


AF_FROM, AF_TO, AF_EVERY = 5 * 60, 23 * 60, 40


def autofix_due(now, af_runs):
    """owner 13 Dec (review): the 30-minute autofix timer ran only 1-2 times a day (13 Dec Coimbatore: once, 11:53 IST) - news HELD by
    the fact-check waited 3+ hours (RN-1165 / RN-1167 written 08:33, posted 12:04 / 12:43). True inside 05:00-23:00 IST when no autofix
    run is queued / running or started in the last AF_EVERY (40) minutes."""
    if af_runs is None:
        return False
    ist = now.astimezone(IST)
    hm = ist.hour * 60 + ist.minute
    return AF_FROM <= hm < AF_TO and not busy(af_runs, now, AF_EVERY)


LOWCAR_SLOTS = ((9, 0), (18, 0))      # owner 11 Dec: the news carousels (lowcar.yml) - GitHub started neither schedule on any page today


def lowcar_slots(ist):
    """owner 12-13 Dec: the page's carousel time(s) from config.json lowcar (its best time, and a 2nd one 2-3 hours later - lowcar.py posts it only with 5+ news left); LOWCAR_SLOTS when not readable"""
    try:
        full = json.loads((d_path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
        cfg = full.get("lowcar") or {}
        if (os.environ.get("NEWS_POSTER") or str(int((full.get("news_poster") or {}).get("on") is True))) == "1":
            return ()      # owner 27 Dec: these news are posters now, no evening carousel
        import lowinterest
        return tuple((s.hour, s.minute) for s in lowinterest.slots(cfg, ist.date()))
    except Exception:
        return LOWCAR_SLOTS


def lowcar_due(now, lc_runs):
    """True 5-45 min after a carousel time when no carousel run is queued / running or started since that time. lowcar.py itself
    ends at once when that carousel is already posted or no low-interest news waits, and never posts later than 50 min after it"""
    if lc_runs is None:
        return False
    ist = now.astimezone(IST)
    for h, m in lowcar_slots(ist):
        t = ist.replace(hour=h, minute=m, second=0, microsecond=0)
        if t + d.timedelta(minutes=5) <= ist < t + d.timedelta(minutes=45):
            return not any(st in BUSY or x >= t for st, x in lc_runs)
    return False


def decide(now, rasi, gold, rasi_runs, gold_runs, round_wf, round_runs, pm=None, yt_runs=None, clean_runs=None, paused=False, rep_runs=None,
           pc_runs=None, lc_runs=None):
    """pure decision (tested): which jobs to start now. rasi / gold / pm: posted_today() result; *_runs: runs()"""
    ist = now.astimezone(IST)
    hm = ist.hour * 60 + ist.minute
    todo = []
    if not daily_on("rasipalan"):      # owner 31 Dec: both are off (config daily_posts)
        rasi = None
    if not daily_on("gold"):
        gold = pm = None
    if paused:      # owner 21 Nov: Instagram paused this page - no rasipalan / gold try now (it would make the limit longer)
        rasi = gold = pm = None
    if rasi is False and 2 * 60 + 20 <= hm < 8 * 60 + 40 and not busy(rasi_runs, now, 40):      # owner 19 Nov: before 9 AM only; owner 14 Dec night: built from 02:20, posted at 5:00
        todo.append("rasipalan.yml")
    if gold is False and 9 * 60 + 40 <= hm < 21 * 60 and not busy(gold_runs, now, 45):
        todo.append("goldrate.yml")
    elif gold is True and pm is not True and 15 * 60 + 40 <= hm < 18 * 60 and not busy(gold_runs, now, 45):
        todo.append("goldrate.yml pm")
    if round_wf and round_runs and round_overdue(now, round_runs):
        todo.append(round_wf)
    slot = yt_due(now, yt_runs)
    if slot:
        todo.append("youtube.yml " + slot)
    if clean_due(now, clean_runs):
        todo.append("cloudclean.yml")
    if report_due(now, rep_runs):
        todo.append("posted_report.yml")
    if powercut_due(now, pc_runs):      # owner 11 Dec: the power-cut check no longer waits for GitHub's timer
        todo.append("powercut.yml")
    if not paused and lowcar_due(now, lc_runs):      # owner 11 Dec: the 09:00 / 18:00 news carousel no longer waits for GitHub's timer
        todo.append("lowcar.yml")
    return todo


def main():
    now = d.datetime.now(d.timezone.utc)
    today = now.astimezone(IST).strftime("%Y-%m-%d")
    rasi = posted_today("rasipalan/state", "", today)
    gold = posted_today("goldrate/state", "posted_", today)
    pm = posted_today("goldrate/state", "pmcheck_", today)
    round_wf = "pick.yml" if runs("pick.yml") is not None else ("research_free.yml" if names("research_free/ENABLED") is not None or raw("research_free/ENABLED") is not None else "")
    # owner 12 Dec: the YouTube details e-mail and the 4-a-day posted report are no longer wanted - never started here (None)
    todo = decide(now, rasi, gold, runs("rasipalan.yml"), runs("goldrate.yml"), round_wf, runs(round_wf) if round_wf else None, pm,
                  None, runs("cloudclean.yml"), all_paused(now), None, pc_runs=runs("powercut.yml"))
    if lowcar_due(now, runs("lowcar.yml")) and not all_paused(now):      # owner 11 Dec: the 09:00 / 18:00 news carousel
        todo.append("lowcar.yml")
    if autofix_due(now, runs("autofix.yml")):      # owner 13 Dec: held news are fixed every 40 min, not when GitHub's timer fires
        todo.append("autofix.yml")
    if pcpages_due(now, runs("pcpages.yml")):      # owner 24 Dec: the three pages no longer wait for GitHub's timer
        todo.append("pcpages.yml")
    if statewide_due(now, runs("statewide.yml")):      # owner 29 Dec: the statewide page news360.tn
        todo.append("statewide.yml")
    rep_runs = runs("posted_report.yml")      # owner 12 Dec: only news360 has it (None elsewhere)
    if rep_runs is not None:
        try:
            sent_day = json.loads(raw("poster/report_state.json") or "{}").get("daily", "")
        except ValueError:
            sent_day = ""
        if daily_report_due(now, rep_runs, sent_day):
            todo.append("posted_report.yml day")
    print(f"watchdog {now.astimezone(IST):%H:%M} IST: rasipalan posted={rasi} gold posted={gold} afternoon check={pm} round={round_wf}"
          f" -> {todo or 'nothing due'}")
    for wf in todo:
        if wf == "rasipalan.yml":
            start(wf, "dry=0")
        elif wf == "goldrate.yml":
            start(wf, "dry=0", "mode=am")
        elif wf == "goldrate.yml pm":
            start("goldrate.yml", "dry=0", "mode=pm")
        elif wf == "pick.yml":
            start(wf, "dry=0", "resume=0")
        elif wf == "research_free.yml":
            start(wf, "dry=false")
        elif wf.startswith("youtube.yml"):
            start("youtube.yml", "slot=" + wf.split()[1])
        elif wf == "cloudclean.yml":
            start(wf, "dry=false", "keep_hours=48")
        elif wf == "posted_report.yml":
            start(wf)
        elif wf == "posted_report.yml day":      # owner 12 Dec: the daily summary only (one e-mail with every news posted that day)
            start("posted_report.yml", "day=true")
        elif wf == "powercut.yml":
            start(wf, "dry=0")
        elif wf == "lowcar.yml":
            start(wf, "dry=0")
        elif wf == "autofix.yml":
            start(wf)
        elif wf in ("pcpages.yml", "statewide.yml"):
            start(wf, "dry=0")


if __name__ == "__main__":
    main()
