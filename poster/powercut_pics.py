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


def choose(story_id, k=PER_REEL, folder=None):
    """the owner's pictures for this power cut (cover first), [] when the folder is empty"""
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
