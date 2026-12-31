import re
"""owner 21 Dec (insights of all 7 pages, ~5,700 posts): the posting TIME shape - poster/timeshape.py + config.json "time_shape".
  * 06:00-09:00 (the most crowded block, median 1,094 views) takes at most `max` normal news; the rest waits for the evening
  * a news filed the evening before may post pre-dawn (04:30-05:45, the best block 1,640), 3 a night, 30 minutes apart, never a news about TODAY
  * two power-cut reels of one page are never posted within 30 minutes (they compete with each other), nothing is dropped
  * the number of posts a day is the same (cap 20) - a simulated day shows the before / after hour distribution
Run with -s to see the simulated distribution."""
import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "poster"))
import post  # noqa: E402
import timeshape  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
DAY = datetime(2026, 12, 22, tzinfo=IST).date()
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
CFG["posting"] = dict(CFG["posting"], gap_for_all=False)      # owner 31 Dec: here the block quotas of 21 Dec; the plan of 15 a day is checked in test_safe_posting_31dec.py


def at(h, m=0, d=0):
    return datetime(2026, 12, 22 + d, h, m, tzinfo=IST)


def rec(tmp, page, t, sid, head="கோவையில் புதிய பூங்கா திறப்பு"):
    f = tmp / f"{t.astimezone(timezone.utc):%Y%m%d-%H%M%S}-{page}-{sid}.json"
    f.write_text(json.dumps({"page": page, "story": sid, "headline": head}, ensure_ascii=False), encoding="utf-8")


def row(sid, filed, head=None, **kw):
    r = {"story_id": sid, "headline_ta": head or f"செய்தி {sid} கோவையில் புதிய பூங்கா", "headline_en": "", "category": "civic", "importance": "Medium",
         "researched": filed.strftime("%d %b %Y, %H:%M")}
    r.update(kw)
    return r


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.delenv("EVENING_RESERVE_OFF", raising=False)
    monkeypatch.setattr(post, "POSTED_DIR", tmp_path)
    monkeypatch.setattr(post, "SOFT_CAP", sum(SHAPE))
    monkeypatch.setattr(post, "DAY_MAX", max(25, sum(SHAPE) + 4))      # owner 22 Dec: the 4 simulated power cuts count in the day
    monkeypatch.setattr(post, "is_priority_news", lambda r: post.is_power_cut(r))
    monkeypatch.setattr(post, "high_signal", lambda r, pt=None: None)
    monkeypatch.setattr(post, "is_must_topic", lambda r: False)
    monkeypatch.setattr(post, "owner_ticked", lambda r: False)
    monkeypatch.setattr(post, "pages_of", lambda r: [post.PAGE])
    monkeypatch.setattr(post, "ig_recent", lambda p: [])
    # owner 23 Dec: the news ages are measured on the simulated day, not on the real clock (these tests failed from 23 Dec on)
    monkeypatch.setattr(post, "age_hours", lambda r: (at(10) - post.filed_at(r)).total_seconds() / 3600)
    return monkeypatch


# ---------------------------------------------------------------- config
SHAPE = [3, 5, 4, 2, 4, 4, 2]      # owner 24 Dec: the same block quotas on every page (21 Dec plan was 3/4/3/1/3/4/3)
CAP = 24      # owner 24 Dec: DAILY_CAP of this page
PLAN = list(zip(("00:00", "06:00", "09:00", "12:00", "15:00", "18:00", "21:00"), ("06:00", "09:00", "12:00", "15:00", "18:00", "21:00", "24:00"), SHAPE))
PLAN = [(a, b, c) for a, b, c in PLAN]


def test_config_has_the_owners_plan():
    """owner 21 Dec: 24 hours a day, 3 / 4 / 3 / 1 / 3 / 4 / 3 normal news per IST block (21 a day); power cut outside the count"""
    c = timeshape.cfg(CFG)
    assert c, "config.json time_shape is off"
    assert [(b["from"], b["to"], b["max"]) for b in c["block_caps"]] == PLAN
    assert sum(b["max"] for b in c["block_caps"]) == sum(SHAPE)
    assert c["cut_gap_min"] == 15      # owner 31 Dec, night: 15 minutes after every post
    assert CFG["prime_time"]["windows"] == [["00:00", "24:00"]]      # no night rule (was 05:45-24:00)
    assert CFG["prime_time"]["immediate"] == "power_cut"      # a power cut still posts at once
    assert not (CFG.get("evening_reserve") or {}).get("on")      # the block quotas replace the evening reserve
    assert int(post.SOFT_CAP) == CAP or "DAILY_CAP" in __import__("os").environ
    assert 'DAILY_CAP: "15"' in (ROOT / ".github" / "workflows" / "post.yml").read_text(encoding="utf-8")


def test_the_night_and_noon_rules_are_gone():
    assert post.in_prime_time(at(2, 0)) and post.in_prime_time(at(13, 0)) and post.in_prime_time(at(23, 59))


def test_off_switch_changes_nothing(env):
    env.setitem(post.CONFIG, "time_shape", {"on": False})
    assert post.block_wait(row("RN-1", at(7)), post.PAGE, at(7)) == ""
    assert post.predawn_ok(row("RN-1", at(20, d=-1)), at(5)) is False
    assert post.cut_gap_wait(row("RN-2", at(6), head="திருச்சியில் நாளை மின்தடை"), [post.PAGE], at(7)) == ""


# ---------------------------------------------------------------- 1. block cap
def test_morning_block_is_capped(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "block_caps": [{"from": "05:45", "to": "09:00", "max": 2}], "release_hours": 16})
    r = row("RN-9", at(5))
    assert post.block_wait(r, post.PAGE, at(7)) == ""
    rec(tmp_path, post.PAGE, at(6, 10), "RN-1")
    rec(tmp_path, post.PAGE, at(6, 40), "RN-2")
    assert "time shape" in post.block_wait(r, post.PAGE, at(7))
    assert "waits for 09:00" in post.block_wait(r, post.PAGE, at(8, 55))
    assert post.block_wait(r, post.PAGE, at(9, 0)) == ""      # the block ends - the news posts then
    assert post.block_wait(r, post.PAGE, at(5, 30)) == ""      # other blocks are not capped by it


def test_per_hour_cap_spreads_a_burst(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "release_hours": 16, "block_caps": [
        {"from": "05:45", "to": "09:00", "max": 3, "per_hour": 1}, {"from": "18:00", "to": "24:00", "per_hour": 2}]})
    r = row("RN-9", at(5))
    rec(tmp_path, post.PAGE, at(6, 10), "RN-1")
    assert "last hour" in post.block_wait(r, post.PAGE, at(6, 50))
    assert post.block_wait(r, post.PAGE, at(7, 11)) == ""
    rec(tmp_path, post.PAGE, at(18, 5), "RN-2")
    assert post.block_wait(r, post.PAGE, at(18, 20)) == ""      # evening: 2 an hour
    rec(tmp_path, post.PAGE, at(18, 25), "RN-3")
    assert "last hour" in post.block_wait(r, post.PAGE, at(18, 30))
    assert post.block_wait(r, post.PAGE, at(19, 6)) == ""
    assert post.block_wait(r, post.PAGE, at(13, 0)) == ""      # no block configured at 13:00 here


def test_block_cap_never_holds_urgent_or_today_or_cut(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "block_caps": [{"from": "05:45", "to": "09:00", "max": 1}], "release_hours": 16})
    rec(tmp_path, post.PAGE, at(6, 10), "RN-1")
    assert post.block_wait(row("RN-3", at(5), head="திருச்சியில் இன்று மாலை தேர் திருவிழா"), post.PAGE, at(7)) == ""
    assert post.block_wait(row("RN-4", at(5), head="திருச்சியில் நாளை மின்தடை", category="மின் தடை"), post.PAGE, at(7)) == ""
    assert post.block_wait(row("RN-5", at(5), notes="manual link"), post.PAGE, at(7)) == ""
    assert post.block_wait(row("RN-8", at(5), head="திருச்சியில் விபத்து: பேருந்து கவிழ்ந்தது"), post.PAGE, at(7)) == ""      # time-sensitive (accident) posts at once
    assert post.block_wait(row("RN-6", at(5)), post.PAGE, at(7)) != ""
    assert post.block_wait(row("RN-7", at(1, d=-1)), post.PAGE, at(7)) == ""      # waited 30 h: never held (release_hours)


def test_cap_wait_passes_the_clock_to_the_block_and_evening_rules(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "block_caps": [{"from": "05:45", "to": "09:00", "max": 1}], "release_hours": 16})
    env.setitem(post.CONFIG, "evening_reserve", {"on": True, "until": "18:00", "reserve": 8})
    rec(tmp_path, post.PAGE, at(6, 10), "RN-1")
    assert "time shape" in post.cap_wait(row("RN-6", at(5)), post.PAGE, at(7, 30))
    assert post.cap_wait(row("RN-6", at(5)), post.PAGE, at(9, 30)) == ""


# ---------------------------------------------------------------- 2. pre-dawn
def test_predawn_takes_the_evening_before_only(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "predawn": {"on": True, "from": "04:30", "to": "05:45", "max": 3, "gap_min": 30,
                                                                    "filed_after": "17:00", "max_age_hours": 12}})
    assert post.predawn_ok(row("RN-1", at(20, d=-1)), at(4, 30)) is True
    assert post.predawn_ok(row("RN-1", at(20, d=-1)), at(4, 15)) is False      # before the window
    assert post.predawn_ok(row("RN-1", at(20, d=-1)), at(5, 45)) is False      # the normal day starts
    assert post.predawn_ok(row("RN-2", at(15, d=-1)), at(5, 0)) is False      # filed in the afternoon, not the evening before
    assert post.predawn_ok(row("RN-3", at(16, d=-2)), at(5, 0)) is False      # two days old
    assert post.predawn_ok(row("RN-4", at(19, d=-1), head="திருச்சியில் இன்று பள்ளிகளுக்கு விடுமுறை"), at(5, 0)) is False      # TODAY news is stale
    assert post.predawn_ok(row("RN-5", at(17, 20, d=-1)), at(5, 40)) is False      # older than 12 h


def test_predawn_quota_and_gap(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "predawn": {"on": True, "from": "04:30", "to": "05:45", "max": 3, "gap_min": 30,
                                                                    "filed_after": "17:00", "max_age_hours": 12}})
    r = row("RN-9", at(21, d=-1))
    rec(tmp_path, post.PAGE, at(4, 31), "A")
    assert post.predawn_ok(r, at(4, 50)) is False      # 30 minutes apart
    assert post.predawn_ok(r, at(5, 1)) is True
    rec(tmp_path, post.PAGE, at(5, 1), "B")
    rec(tmp_path, post.PAGE, at(5, 32), "C")
    assert post.predawn_ok(r, at(5, 40)) is False      # 3 a night


def test_prime_wait_opens_only_for_a_predawn_news(env):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "predawn": {"on": True, "from": "04:30", "to": "05:45", "max": 3, "gap_min": 30,
                                                                    "filed_after": "17:00", "max_age_hours": 12}})
    env.setattr(post, "quiet_now", lambda now=None: "")
    env.setitem(post.CONFIG, "prime_time", dict(post.CONFIG["prime_time"], windows=[["05:45", "24:00"]]))      # the old night rule, to test the pre-dawn exception
    fresh, old = row("RN-1", at(21, d=-1)), row("RN-2", at(14, d=-1))
    env.setattr(post, "age_hours", lambda r: (at(5) - post.filed_at(r)).total_seconds() / 3600)
    assert post.prime_wait(fresh, at(5, 0)) == ""
    assert "prime time" in post.prime_wait(old, at(5, 0))
    assert "prime time" in post.prime_wait(fresh, at(3, 0))      # the deep night stays closed


# ---------------------------------------------------------------- 3. power-cut gap
CUT = "திருச்சி மாவட்டத்தில் நாளை மின்தடை"


def test_two_cuts_of_one_page_keep_30_minutes(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "cut_gap_min": 30, "cut_hold_hours": 3})
    c2 = row("RN-2", at(9, 50), head=CUT, category="மின் தடை")
    rec(tmp_path, post.PAGE, at(10, 0), "RN-1", CUT)
    why = post.cut_gap_wait(c2, [post.PAGE], at(10, 12))
    assert "less than 30 minutes" in why and "18 more" in why
    assert post.cut_gap_wait(c2, [post.PAGE], at(10, 30)) == ""
    assert post.cut_gap_wait(row("RN-3", at(9), head="திருச்சியில் புதிய பூங்கா"), [post.PAGE], at(10, 5)) == ""      # not a cut: not this rule
    assert post.cut_gap_wait(c2, ["other"], at(10, 5)) == ""      # another page / district has its own clock


def test_a_normal_news_does_not_move_the_cut_clock(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "cut_gap_min": 30, "cut_hold_hours": 3})
    rec(tmp_path, post.PAGE, at(10, 0), "RN-1", "திருச்சியில் புதிய பூங்கா திறப்பு")
    assert post.cut_gap_wait(row("RN-2", at(9, 50), head=CUT), [post.PAGE], at(10, 5)) == ""


def test_a_cut_is_never_dropped_or_held_for_ever(env, tmp_path):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "cut_gap_min": 30, "cut_hold_hours": 3})
    rec(tmp_path, post.PAGE, at(13, 0), "RN-1", CUT)
    old = row("RN-2", at(9, 0), head=CUT)
    env.setattr(post, "age_hours", lambda r: (at(13, 10) - post.filed_at(r)).total_seconds() / 3600)
    assert post.cut_gap_wait(old, [post.PAGE], at(13, 10)) == ""      # filed 4 h ago: the gap gives way


def test_cuts_in_one_run_post_one_at_a_time(env):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "cut_gap_min": 30, "cut_hold_hours": 3})
    why = post.cut_gap_wait(row("RN-2", at(9, 50), head=CUT), [post.PAGE], at(10, 0), {post.PAGE})
    assert "another power cut" in why


def test_instagram_feed_counts_too(env):
    env.setitem(post.CONFIG, "time_shape", {"on": True, "cut_gap_min": 30, "cut_hold_hours": 3})
    ts = at(9, 50).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    env.setattr(post, "ig_recent", lambda p: [(ts, CUT + "\nஅடுத்த வரி")])
    assert "less than 30 minutes" in post.cut_gap_wait(row("RN-2", at(9, 40), head=CUT), [post.PAGE], at(10, 0))


def test_pcpages_gap():
    pcpages = pytest.importorskip("pcpages")      # only the Trichy repository posts the three power-cut pages
    st = {"posted": [{"at": "2026-12-22T10:00:00+05:30", "ig": "x"}, {"at": "2026-12-22T11:00:00+05:30", "ig": ""}]}
    c = {"cut_gap_min": 30}
    assert round(pcpages.gap_left(st, datetime(2026, 12, 22, 10, 10, tzinfo=IST), c)) == 20
    assert pcpages.gap_left(st, datetime(2026, 12, 22, 10, 31, tzinfo=IST), c) == 0
    assert pcpages.gap_left({"posted": []}, datetime(2026, 12, 22, 10, 31, tzinfo=IST), c) == 0
    assert pcpages.gap_left(st, datetime(2026, 12, 22, 10, 10, tzinfo=IST), {"cut_gap_min": 0}) == 0
    assert pcpages.cfg().get("cut_gap_min") == 20


# ---------------------------------------------------------------- 4. a simulated day
def _round_top():
    """owner 22 Dec: pick.yml PICK_ROUND_TOP ("0=2,4=4,...") as {hour: news}; no pick.yml (news360) = 6 a round"""
    try:
        m = re.search(r'PICK_ROUND_TOP:\s*"([^"]+)"', (ROOT / ".github" / "workflows" / "pick.yml").read_text(encoding="utf-8"))
        return {int(a): int(b) for a, b in (x.split("=") for x in m.group(1).split(","))}
    except Exception:
        return {}


def _supply():
    """(ready time, filed time) of the normal news of one day: 7 left from yesterday evening, then 6 per pick round (00:15 ... 20:15), 43 in all (owner 22 Dec: enough for the largest page quota)"""
    out = [(at(0, 0), at(h, m, d=-1)) for h, m in ((18, 20), (19, 0), (19, 40), (20, 30), (21, 10), (22, 0), (23, 0))]
    for hh in (0, 4, 8, 12, 16, 20):
        for j in range(_round_top().get(hh, 6)):      # owner 22 Dec: each round brings what pick.yml PICK_ROUND_TOP lets in
            f = at(hh, 15 + 6 * j)
            out.append((f + timedelta(minutes=50), f))
    return sorted(out)


CUTS = [(at(10, 0), "RN-C1"), (at(10, 5), "RN-C2"), (at(10, 10), "RN-C3"), (at(19, 0), "RN-C4")]      # power cuts found during the day


def simulate(env, tmp_path, config, cap):
    for f in tmp_path.glob("*.json"):
        f.unlink()
    env.setattr(post, "CONFIG", config)
    env.setattr(post, "SOFT_CAP", cap)
    env.setattr(post, "news_today", lambda page, now=None: len(timeshape.news_times(tmp_path, page, DAY)))
    queue = [dict(row(f"RN-{i}", filed), _ready=ready) for i, (ready, filed) in enumerate(_supply())]
    queue += [dict(row(sid, ready - timedelta(minutes=5), head=CUT, category="மின் தடை"), _ready=ready) for ready, sid in CUTS]
    t, end, normal, cuts = at(0, 0), at(0, 0) + timedelta(days=1), [], []
    env.setattr(post, "age_hours", lambda r: (t - post.filed_at(r)).total_seconds() / 3600)
    last = None
    while t < end:
        if last is None or (t - last).total_seconds() >= 300:
            ready = [r for r in queue if r["_ready"] <= t]
            ready.sort(key=lambda r: (0 if post.is_power_cut(r) else 1, post.filed_at(r), r["story_id"]))      # power cuts first, then the oldest
            for r in ready:
                if post.cap_wait(r, post.PAGE, t) or post.prime_wait(r, t):
                    continue
                if post.is_power_cut(r) and post.cut_gap_wait(r, [post.PAGE], t):
                    continue
                rec(tmp_path, post.PAGE, t, r["story_id"], r["headline_ta"])
                (cuts if post.is_power_cut(r) else normal).append(t)
                last = t
                queue.remove(r)
                break
        t += timedelta(minutes=5)
    return normal, cuts, queue


BLOCKS = [(0, 6), (6, 9), (9, 12), (12, 15), (15, 18), (18, 21), (21, 24)]


def distribution(posted):
    return [sum(1 for t in posted if a <= t.hour < b) for a, b in BLOCKS]


def baseline_config():
    """how the page posted before 21 Dec: from 05:45, no block quota, evening reserve until 17:00 (cap 20)"""
    c = copy.deepcopy(CFG)
    c["time_shape"] = {"on": False}
    c["prime_time"]["windows"] = [["05:45", "24:00"]]
    c["evening_reserve"] = {"on": True, "until": "17:00", "reserve": 7}
    return c


def test_simulated_day_follows_the_owners_plan(env, tmp_path):
    pb, cb, qb = simulate(env, tmp_path, baseline_config(), 20)
    pa, ca, qa = simulate(env, tmp_path, copy.deepcopy(CFG), sum(SHAPE))
    db, da = distribution(pb), distribution(pa)
    print(f"\n[{post.PAGE}] IST blocks 0-6 | 6-9 | 9-12 | 12-15 | 15-18 | 18-21 | 21-24\n  before {db} total {sum(db)}\n  after  {da} total {sum(da)}"
          f"   power cuts {[t.strftime('%H:%M') for t in ca]}")
    assert da == SHAPE and sum(da) == sum(SHAPE)      # exactly the owner's plan
    assert db[0] == 3 and db[1] > 4 and db[3] == 0      # before: crowd 06-09, nothing at night or noon
    cap = max(int(b.get("per_hour", 0) or 0) for b in timeshape.cfg(CFG)["block_caps"])
    assert all(sum(1 for u in pa if timedelta(0) <= t - u < timedelta(minutes=60)) <= cap for t in pa)      # no burst
    assert len(qa) == len(_supply()) + 4 - sum(SHAPE) - 4      # the 10 news over the day's 21 wait for tomorrow (none lost); the 4 power cuts are all posted
    # power cuts: all four posted, at once when the gap is free, never within 15 minutes of each other (30 until 31 Dec), outside the count
    assert len(ca) == 4 and ca[0] == at(10, 0) and ca[1] - ca[0] >= timedelta(minutes=15) and ca[2] - ca[1] >= timedelta(minutes=15)
    assert ca[3] == at(19, 0)
