"""READ-ONLY: collect today's news from every source (IST date). No AI, no posting, no state saved."""
import datetime as dt, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import allnews

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
today = dt.datetime.now(IST).date()
log = []
items = allnews.collect(log)

today_rows, no_date = [], []
for it in items:
    try:
        d = dt.datetime.fromisoformat(it.get("published") or "")
        if d.tzinfo is None:
            d = d.replace(tzinfo=IST)
        d = d.astimezone(IST)
    except Exception:
        no_date.append(it)
        continue
    if d.date() == today:
        today_rows.append((d, it))
today_rows.sort(key=lambda x: x[0], reverse=True)
kept = [(d, it) for d, it in today_rows][:30]

out_dir = os.path.join(HERE, "results")
os.makedirs(out_dir, exist_ok=True)
data = {
    "date": str(today),
    "total_items": len(items),
    "today": len(today_rows),
    "no_date": len(no_date),
    "items": [{"published": d.strftime("%H:%M"), "source": it.get("source", ""), "area": it.get("area", ""),
               "title": it.get("title", ""), "url": it.get("url", "")} for d, it in kept],
    "no_date_titles": [it.get("title", "") for it in no_date[:20]],
    "log": log,
}
with open(os.path.join(out_dir, "collect_today.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)

md = [f"## Today's news ({today}) - read-only collect", "",
      f"Items found: {len(items)} | published today: {len(today_rows)} | no date: {len(no_date)} | listed here (max 30): {len(kept)}", "",
      "### Source log"] + [f"- {x}" for x in log] + ["", "### Items"]
for n, (d, it) in enumerate(kept, 1):
    md.append(f"{n}. {d:%H:%M} | {it.get('source', '')} | {it.get('title', '')} | {it.get('url', '')}")
text = "\n".join(md) + "\n"
print(text)
summ = os.environ.get("GITHUB_STEP_SUMMARY")
if summ:
    with open(summ, "a", encoding="utf-8") as f:
        f.write(text)
