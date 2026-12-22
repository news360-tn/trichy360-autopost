"""owner 20 Dec: Trichy hook test - the research 'build' headline way in (even news numbers) against the older ways in (odd).
Reads poster/insights/history.json (written by insights.yml); each post keeps its "hook" in its variant. Run:  python3 tools/hook_test.py
Fair comparison: a reel is counted only once it is at least 24 h old. Average watch time decides; skip rate is not given by Instagram."""
import json, statistics, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def when(ts):
    return datetime.datetime.fromisoformat(str(ts).replace("+0000", "+00:00").replace("Z", "+00:00")).astimezone(IST)


def groups(rows, now=None):
    """{"build": [...], "other": [...]} of rows that carry a hook and are at least 24 h old"""
    now = now or datetime.datetime.now(IST)
    out = {"build": [], "other": []}
    for r in rows:
        hook = ((r.get("variant") or {}).get("hook") or "")
        if not hook or not r.get("t") or (now - when(r["t"])).total_seconds() < 86400:
            continue
        out["build" if hook == "build" else "other"].append(r)
    return out


def line(name, rows):
    if not rows:
        return f"{name:<8} no reels yet"
    watch = [r["ig_reels_avg_watch_time"] / 1000 for r in rows if r.get("ig_reels_avg_watch_time")]
    views = [r.get("views") or 0 for r in rows]
    shares = [r.get("shares") or 0 for r in rows]
    return (f"{name:<8} reels {len(rows):>3}  median watch {statistics.median(watch) if watch else 0:4.1f} s  "
            f"median views {statistics.median(views):>6.0f}  shares/reel {sum(shares) / len(rows):.2f}")


def main():
    h = json.loads((ROOT / "poster" / "insights" / "history.json").read_text(encoding="utf-8"))
    rows = list(h.values()) if isinstance(h, dict) else h
    rows = [r for r in rows if isinstance(r, dict) and r.get("page", "trichy") == "trichy"]      # owner 22 Dec: Trichy page only
    g = groups(rows)
    print(line("build", g["build"]))
    print(line("other", g["other"]))
    if min(len(g["build"]), len(g["other"])) < 30:
        print("wait: about 30 reels a side before deciding")


if __name__ == "__main__":
    main()
