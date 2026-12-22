"""owner 13 Dec ("Power cut news use this image also ... more images because I am providing many"): a POWER CUT reel shows the
owner's own power-cut pictures (reel/assets/powercut/*.jpg) instead of AI pictures - 5 of them, spread over the reel. The first
picture (the cover) turns with the story number, so two power cuts in a row never open with the same picture. No pictures in the
folder = the usual AI pictures. The same file on all 7 pages."""
import re
from pathlib import Path

POOL = Path(__file__).resolve().parent.parent / "reel" / "assets" / "powercut"
PER_REEL = 5
STEP = 3      # coprime with a pool of 7: the next pictures are spread through the pool, not neighbours


def pool(folder=None):
    folder = Path(folder) if folder else POOL
    return sorted(p for p in folder.glob("*.jpg") if p.is_file()) if folder.is_dir() else []


def number(story_id):
    m = re.search(r"(\d+)", str(story_id or ""))
    return int(m.group(1)) if m else 0


def enabled(cfg_path=None):
    """owner 22 Dec (views: power cuts lost their 3x lead after 13 Dec, when every page showed the same 7 pictures; pages that give each
    notice its own picture kept it): config power_cut.own_pictures true = the owner's pictures, false (the default) = each notice gets
    its own AI picture like any story. Unreadable config -> False."""
    try:
        import json
        path = Path(cfg_path) if cfg_path else Path(__file__).resolve().parent / "config.json"
        return bool((json.loads(path.read_text(encoding="utf-8")).get("power_cut") or {}).get("own_pictures", False))
    except Exception:
        return False


def choose(story_id, k=PER_REEL, folder=None):
    """the owner's pictures for this power cut (cover first), [] when the folder is empty or own_pictures is off (owner 22 Dec)"""
    if folder is None and not enabled():
        return []
    pics = pool(folder)
    if not pics:
        return []
    n = len(pics)
    k = max(1, min(k, n))
    step = STEP if n % STEP else 1
    start = number(story_id) % n
    out = []
    i = start
    while len(out) < k:
        if pics[i] not in out:
            out.append(pics[i])
        i = (i + step) % n
    return out
