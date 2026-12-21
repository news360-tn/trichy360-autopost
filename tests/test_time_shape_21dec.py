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
    monkeypatch.setattr(post, "SOFT_CAP", 20)
    monkeypatch.setattr(post, "DAY_MAX", 25)
    monkeypatch.setattr(post, "is_priority_news", lambda r: post.is_power_cut(r))
    monkeypatch.setattr(post, "high_signal", lambda r, pt=None: None)
    monkeypatch.setattr(post, "is_must_topic", lambda r: False)
    monkeypatch.setattr(post, "owner_ticked", lambda r: False)
    monkeypatch.setattr(post, "pages_of", lambda r: [post.PAGE])
    monkeypatch.setattr(post, "ig_recent", lambda p: [])
    return monkeypatch


# ---------------------------------------------------------------- config
def test_config_has_the_time_shape():
    c = timeshape.cfg(CFG)
    assert c, "config.json time_shape is off"
    b = c["block_caps"][0]
    assert (b["from"], b["to"]) == ("05:45", "09:00") and 2 <= int(b["max"]) <= 5
    assert c["predawn"]["on"] and c["predawn"]["max"] == 3 and c["predawn"]["gap_min"] == 30
    assert c["cut_gap_min"] == 30
    assert CFG["evening_reserve"]["until"] == "18:00"      # the evening reserve runs to 18:00: 18-24h are the better blocks
    assert CFG["prime_time"]["immediate"] == "power_cut"      # a power cut still posts at once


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
    assert pcpages.cfg().get("cut_gap_min") == 30


# ---------------------------------------------------------------- 4. a simulated day
def _supply():
    """(ready time, filed time) of the normal news of one day: 7 left from yesterday evening, then 4 per pick round (00:15 ... 20:15)"""
    out = [(at(0, 5), at(h, m, d=-1)) for h, m in ((18, 20), (19, 0), (19, 40), (20, 30), (21, 10), (22, 0), (23, 0))]
    for k, hh in enumerate((0, 4, 8, 12, 16, 20)):
        for j in range(4):
            f = at(hh, 15 + 6 * j)
            out.append((f + timedelta(minutes=50), f))
    return sorted(out)


def simulate(env, tmp_path, config):
    for f in tmp_path.glob("*.json"):
        f.unlink()
    env.setattr(post, "CONFIG", config)
    env.setattr(post, "news_today", lambda page, now=None: len(timeshape.news_times(tmp_path, page, DAY)))
    queue = [dict(row(f"RN-{i}", filed), _ready=ready) for i, (ready, filed) in enumerate(_supply())]
    t, end, posted = at(0, 0), at(0, 0) + timedelta(days=1), []
    env.setattr(post, "age_hours", lambda r: (t - post.filed_at(r)).total_seconds() / 3600)
    while t < end:
        if not posted or (t - posted[-1]).total_seconds() >= 300:
            for r in sorted((r for r in queue if r["_ready"] <= t), key=lambda r: (post.filed_at(r), r["story_id"])):
                if post.cap_wait(r, post.PAGE, t) or post.prime_wait(r, t):
                    continue
                rec(tmp_path, post.PAGE, t, r["story_id"])
                posted.append(t)
                queue.remove(r)
                break
        t += timedelta(minutes=5)
    return posted, queue


BLOCKS = [(0, 6), (6, 9), (9, 12), (12, 15), (15, 18), (18, 21), (21, 24)]


def distribution(posted):
    return [sum(1 for t in posted if a <= t.hour < b) for a, b in BLOCKS]


def test_simulated_day_moves_the_morning_crowd(env, tmp_path):
    before = copy.deepcopy(CFG)
    before["time_shape"] = {"on": False}
    before["evening_reserve"]["until"] = "17:00"
    pb, qb = simulate(env, tmp_path, before)
    pa, qa = simulate(env, tmp_path, copy.deepcopy(CFG))
    db, da = distribution(pb), distribution(pa)
    print(f"\n[{post.PAGE}] blocks 0-6 | 6-9 | 9-12 | 12-15 | 15-18 | 18-21 | 21-24 (hours IST)\n  before {db} total {sum(db)}\n  after  {da} total {sum(da)}")
    assert sum(da) == sum(db) == 20      # the same number of posts a day (the daily cap)
    assert da[1] < db[1]      # fewer in the crowded 06-09 block
    # the page never posts more than the per-hour cap of its block in any 60 minutes (no burst), outside power cuts
    cap = max(int(b.get("per_hour", 0) or 0) for b in timeshape.cfg(CFG)["block_caps"])
    assert all(sum(1 for u in pa if timedelta(0) <= t - u < timedelta(minutes=60)) <= cap for t in pa)
    morning = lambda ps: sum(1 for t in ps if 345 <= t.hour * 60 + t.minute < 540)      # 05:45-09:00, the capped window
    assert morning(pa) <= timeshape.cfg(CFG)["block_caps"][0]["max"] < morning(pb)
    predawn = [t for t in pa if 270 <= t.hour * 60 + t.minute < 345]
    assert 1 <= len(predawn) <= 3 and not [t for t in pa if t.hour * 60 + t.minute < 270]      # pre-dawn is used: 04:30 earliest, 3 a night
    assert da[5] + da[6] >= db[5] + db[6]      # the evening (18-24h) gets at least as many
    # nothing is stuck for ever: every news still in the queue is only waiting for tomorrow's cap
    assert len(qa) == len(qb)
