"""owner 21 Dec: what the topic mix does to a page's day. Replays the page's own archive (research_free/archive/2026-*.csv: every news the
collector saw, with its publish time) round by round - the same round times and counts as .github/workflows/pick.yml (PICK_ROUND_TOP) -
once with the selection BEFORE the change (politics allowed, topic weights as measured, no mix) and once AFTER (politics dropped, weight_adj,
topicmix.arrange). Prints the share of each topic in the news chosen (power cuts are outside the mix and left out).

  python tools/topicmix_sim.py [--days N] [--csv research_free/archive/2026-12.csv ...]
"""
import argparse
import csv
import datetime
import glob
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
import learned      # noqa: E402
import topicmix     # noqa: E402

ROUNDS = ((0, 3), (4, 5), (8, 3), (12, 3), (16, 3), (20, 2))      # PICK_ROUND_TOP of .github/workflows/pick.yml
SHOW = ("crime", "accident", "civic", "weather", "politics", "other", "poultry_agri", "education", "temple", "jobs", "sports_culture")
OFF = dict(topicmix.DEFAULTS, on=False)


def load_days(paths, min_items=12):
    """{date: [item]} - the news each day (by its own publish time), one item per headline"""
    seen, days = set(), defaultdict(list)
    for p in paths:
        for x in csv.DictReader(open(p, encoding="utf-8")):
            st = x.get("status") or ""
            t = (x.get("title") or x.get("story") or "").strip()
            if not t or t in seen or st.startswith(("not Trichy", "not filed: not", "not written: state", "not written: feature")) or "dup" in st:
                continue
            m = re.match(r"(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2})", x.get("published") or "")
            if not m:
                continue
            pub = datetime.datetime.fromisoformat(f"{m.group(1)} {m.group(2)}:{m.group(3)}")
            if not (datetime.date(2026, 11, 10) <= pub.date() <= datetime.date(2026, 12, 21)):
                continue      # only the recent weeks (the archive also holds old bulk dumps with old publish dates)
            seen.add(t)
            try:
                sc = float(x.get("score") or 0)
            except ValueError:
                sc = 0.0
            days[pub.date()].append({"id": f"{len(seen)}", "title": t, "published": pub, "score": sc})
    return {d: v for d, v in days.items() if len(v) >= min_items}


def weight(topic, adj):
    w = max(learned.TOPIC_FLOOR, learned.PATTERN.get(topic, 0.0)) if hasattr(learned, "PATTERN") else 0.0
    d = learned.load()
    if (d.get("topic_n") or {}).get(topic, 0) >= getattr(learned, "TRUST_N", 5) and (d.get("topic_weight") or {}).get(topic) is not None:
        w = max(learned.TOPIC_FLOOR, float(d["topic_weight"][topic]))
    return w + (topicmix.weight_adj(topic) if adj else 0.0)


def run_day(items, mode):
    """mode 'before' | 'after' -> Counter of topics chosen over the day's six rounds"""
    taken, chosen = set(), Counter()
    day = items[0]["published"].replace(hour=0, minute=0)
    for rh, n in ROUNDS:
        at = day + datetime.timedelta(hours=rh)
        avail = [x for x in items if x["id"] not in taken and x["published"] <= at + datetime.timedelta(minutes=30)]
        if mode == "after":
            avail = [x for x in avail if not topicmix.dropped(x["title"])]

        def key(x):
            tp = learned.topic(x["title"])
            age = max(0.0, (at - x["published"]).total_seconds() / 3600)
            return -(x["score"] + 3 * weight(tp, mode == "after") - min(3.0, 0.5 * int(age // 4)))
        avail.sort(key=key)
        avail = [x for x in avail if not re.search(r"மின்தடை|மின் தடை|மின் நிறுத்த", x["title"])]
        if mode == "after":
            left = sum(c for h, c in ROUNDS if h >= rh)
            avail, _ = topicmix.arrange(avail, n, chosen, lambda x: learned.topic(x["title"]), lambda x: x["published"], left)
        for x in avail[:n]:
            taken.add(x["id"])
            chosen[learned.topic(x["title"])] += 1
    return chosen


def simulate(days, mode):
    tot, avail = Counter(), Counter()
    for d, items in sorted(days.items()):
        tot += run_day(items, mode)
        if mode == "after":
            avail += Counter(learned.topic(x["title"]) for x in items if not topicmix.dropped(x["title"]))
        else:
            avail += Counter(learned.topic(x["title"]) for x in items)
    return tot, avail


def table(days):
    import unittest.mock as mock
    with mock.patch.object(topicmix, "cfg", lambda: dict(OFF)):
        before, av_b = simulate(days, "before")
    after, av_a = simulate(days, "after")
    n = len(days)
    nb, na = sum(before.values()) or 1, sum(after.values()) or 1
    lines = [f"{n} days, per day: chosen before {nb / n:.1f}, after {na / n:.1f}; candidates a day {sum(av_b.values()) / n:.1f} (before) / {sum(av_a.values()) / n:.1f} (politics dropped)",
             f"{'topic':15} {'avail/day':>9} {'before':>14} {'after':>14}"]
    for t in SHOW:
        lines.append(f"{t:15} {av_a[t] / n:9.1f} {before[t] / n:6.2f} {100 * before[t] / nb:4.0f}% {after[t] / n:6.2f} {100 * after[t] / na:4.0f}%")
    return "\n".join(lines), before, after


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", nargs="*")
    a = ap.parse_args()
    paths = a.csv or sorted(glob.glob(str(ROOT / "research_free" / "archive" / "2026-1[12].csv")))
    days = load_days(paths)
    print(table(days)[0])
