"""owner 19 Dec: the reel designs take turns (poster/config.json "reel_rotation": A, FULL, FULLG, D, E). D and E show the picture in a
window between a header band and a footer band, so their picture is made in THAT shape (wide) and never cut from a tall 9:16 one.
The design that comes next is known when the news is written, so the picture is made for it: shape_for(story) -> "window" (D / E)
or "tall" (A, FULL, FULLG). The renderer (reel/reel4.py rotation_style) gives a wide picture D or E and a tall one A, FULL or FULLG,
so the picture and the design always match. A power cut keeps design A (tall picture). Never raises."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WINDOW_DESIGNS = ("D", "E")
CUT = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்தம்|power\s*(cut|shut\s*down|shutdown|outage|interruption)", re.I)
_PLANNED = [0]      # pictures planned in this run, not posted yet


def _text(story):
    out = []
    for v in (story or {}).values():
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, (list, tuple)):
            out.extend(x for x in v if isinstance(x, str))
    return " ".join(out)


def order():
    try:
        cfg = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))
        return [x for x in (cfg.get("reel_rotation") or []) if isinstance(x, str)]
    except Exception:
        return []


def posted_reels():
    n = 0
    try:
        for f in (ROOT / "poster" / "posted").glob("*.json"):
            try:
                if json.loads(f.read_text(encoding="utf-8")).get("kind") == "reel":
                    n += 1
            except Exception:
                continue
    except Exception:
        pass
    return n


def next_design(story=None):
    """the design the next news reel will most likely get: the loop position after the posted reels and the pictures planned in this run"""
    try:
        o = order()
        if len(o) < 2 or CUT.search(_text(story)):
            return "A"
        d = o[(posted_reels() + 1 + _PLANNED[0]) % len(o)]
        _PLANNED[0] += 1
        return d
    except Exception:
        return "A"


def shape_for(story=None):
    return "window" if next_design(story) in WINDOW_DESIGNS else "tall"
