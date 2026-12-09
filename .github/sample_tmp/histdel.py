"""temporary (owner 9 Dec): delete the removed history reels (நம்ம ஊர் வரலாறு) from Instagram and Facebook. MODE=check only reads."""
import json, os, requests
MODE = os.environ.get("MODE", "check")
G = "https://graph.facebook.com/" + os.environ.get("FB_GRAPH_VER", "v26.0")
T = json.load(open(os.path.join(os.path.dirname(__file__), "histdel_targets.json")))
MARK = "நம்ம ஊர் வரலாறு"
def call(method, path, tok, **p):
    p["access_token"] = tok
    r = requests.request(method, f"{G}/{path}", params=p, timeout=60)
    try:
        d = r.json()
    except ValueError:
        d = {"error": {"message": r.text[:150]}}
    return d
tot = {"ig_found": 0, "ig_deleted": 0, "fb_found": 0, "fb_deleted": 0, "skipped_not_history": 0, "errors": 0}
for page, t in T.items():
    tok = os.environ.get("FB_TOKEN_" + page.upper(), "").strip()
    if not tok:
        print(page, "NO TOKEN"); continue
    dbg = call("GET", "debug_token", tok, input_token=tok).get("data", {})
    sc = set(dbg.get("scopes") or [])
    print(f"{page}: instagram_manage_contents={'instagram_manage_contents' in sc} pages_manage_posts={'pages_manage_posts' in sc}")
    for mid in t["ig"]:
        d = call("GET", mid, tok, fields="id,caption,timestamp")
        if "error" in d:
            print(f"  IG {mid}: not readable ({d['error'].get('message','')[:90]})"); continue
        if MARK not in (d.get("caption") or ""):
            tot["skipped_not_history"] += 1; print(f"  IG {mid}: NOT a history reel - left alone"); continue
        tot["ig_found"] += 1
        if MODE == "delete":
            x = call("DELETE", mid, tok)
            if x.get("success"): tot["ig_deleted"] += 1
            else: tot["errors"] += 1; print(f"  IG {mid}: delete refused ({x.get('error',{}).get('message','')[:120]})")
    for vid in t["fb"]:
        d = call("GET", vid, tok, fields="id,description,title")
        if "error" in d:
            print(f"  FB {vid}: not readable ({d['error'].get('message','')[:90]})"); continue
        if MARK not in (d.get("description") or "") + (d.get("title") or ""):
            tot["skipped_not_history"] += 1; print(f"  FB {vid}: NOT a history reel - left alone"); continue
        tot["fb_found"] += 1
        if MODE == "delete":
            x = call("DELETE", vid, tok)
            if x.get("success"): tot["fb_deleted"] += 1
            else: tot["errors"] += 1; print(f"  FB {vid}: delete refused ({x.get('error',{}).get('message','')[:120]})")
print("MODE", MODE, "TOTAL", json.dumps(tot))
