"""python research_free/reoffer.py RN-24 RN-27 ...  -> stories not yet posted go back to 'Awaiting images' + ONE new email with the corrected prompt file."""
import json, os, sys, requests
from pathlib import Path as _Here      # noqa: E402
from sys import path as _path      # noqa: E402
_path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
import safeerr      # noqa: E402,F401 - errors without the token (public logs)
r = requests.post(os.environ["BRIDGE_URL"], params={"key": os.environ["BRIDGE_KEY"]}, data=json.dumps({"action": "reoffer", "ids": sys.argv[1:]}), timeout=180)
print(r.status_code, r.text[:400])
r.raise_for_status()
