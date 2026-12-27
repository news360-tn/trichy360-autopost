"""One-time test (27 Dec): the same articles written by Gemini Flash-Lite and by the Gemini model used now, checked by our own validator.
Only Google's Gemini API is called (free key, about 10 requests). Nothing is posted or saved."""
import csv
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research_free"), str(ROOT / "poster")]
import allnews  # noqa: E402
import draftfix  # noqa: E402
import run  # noqa: E402
from validate import autofix, validate  # noqa: E402

KEY, API = os.environ["GEMINI_API_KEY"], "https://generativelanguage.googleapis.com/v1beta/models"
NOW_MODEL, MAX_CALLS = "gemini-3-flash-preview", 10
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def lite_models():
    r = requests.get(API + "?pageSize=200", headers={"x-goog-api-key": KEY}, timeout=60)
    r.raise_for_status()
    names = [m["name"].split("/")[-1] for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
    lite = [n for n in names if "flash-lite" in n and not re.search(r"image|tts|live|audio|latest|exp|\d{3}$|\d{2}-\d{4}$", n)]
    lite.sort(key=lambda n: ("preview" in n, -float((re.search(r"\d+(?:\.\d+)?", n) or [0])[0])))
    print("LITE MODELS:", ", ".join(lite) or "none", "| gemma:", ", ".join(n for n in names if "gemma" in n))
    return lite


def articles():
    rows = []
    for f in sorted((ROOT / "research_free" / "archive").glob("20*.csv")):
        rows += list(csv.DictReader(open(f, encoding="utf-8")))
    rows = [r for r in rows if r["status"].startswith("filed") and str(r["url"]).startswith("http")][::-1]
    cut = [r for r in rows if re.search("மின்தடை|மின் தடை|மின்நிறுத்த", f"{r['title']} {r['story']}")]
    out, hosts = [], set()
    for want, pool in ((1, cut), (4, [r for r in rows if r not in cut])):
        for r in pool[:40]:
            host = r["url"].split("/")[2]
            if len(out) >= want or host in hosts:
                continue
            try:
                a = allnews.article_any(r["url"])
            except Exception as e:
                print("not opened:", host, str(e)[:60])
                continue
            if len(a.get("text") or "") >= 300:
                hosts.add(host)
                out.append(dict(a, url=r["url"]))
    return out


def ask(model, art, today):
    t = time.time()
    r = requests.post(f"{API}/{model}:generateContent", headers={"x-goog-api-key": KEY, "Content-Type": "application/json"}, timeout=120,
                      json={"systemInstruction": {"parts": [{"text": run.SYSTEM}]}, "contents": [{"role": "user", "parts": [{"text": run.prompt(art, today)}]}],
                            "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"}})
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: " + re.sub(r"\s+", " ", r.text)[:700])
    j = r.json()
    text = "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"] if not p.get("thought"))
    return text, time.time() - t, j.get("usageMetadata") or {}


def main():
    lite, arts = lite_models(), articles()
    today = datetime.datetime.now(IST).strftime("%A %d %B %Y")
    print("ARTICLES:", len(arts))
    plan = [(m, a) for a in range(len(arts)) for m in (lite[:1] + [NOW_MODEL])] + [(m, a) for m in lite[1:2] for a in (0, 1) if a < len(arts)]
    for i, a in enumerate(arts):
        print(f"\n##### ARTICLE {i}: {a.get('title')}\n{(a.get('text') or '')[:1800]}")
    dead = set()
    for model, i in plan[:MAX_CALLS]:
        if model in dead:
            continue
        a = arts[i]
        print(f"\n===== {model} | ARTICLE {i}")
        try:
            text, secs, use = ask(model, a, today)
            d = run._norm(autofix(run._obj(json.loads(re.sub(r"^```(?:json)?|```$", "", text.strip()))), published=a.get("published")))
            errs = run._soft(validate(d, f"{a['text']} {a['title']}", published=a.get("published")) + run.day_problems(d, a), False)
            n = len(errs)
            errs = draftfix.settle(d, errs, a)
            print(f"RESULT ok {secs:.0f}s tokens in {use.get('promptTokenCount')} out {use.get('candidatesTokenCount')} | problems {n}, after code repair {len(errs)}")
            for e in errs:
                print("  -", str(e)[:260])
            print("HEAD:", d.get("tamil_headline"), "\nVOICE:", d.get("reel_script"), "\nCAPTION:", str(d.get("caption"))[:1100])
        except Exception as e:
            print("RESULT failed:", type(e).__name__, str(e)[:900])
            if "429" in str(e) or "404" in str(e):
                dead.add(model)
        time.sleep(12)


if __name__ == "__main__":
    main()
