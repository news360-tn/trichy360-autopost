"""owner 30 Dec: the posters of news360.tn go out as a REEL: every page of the poster stands still for 5 seconds, then the next page slides in
(1 page = 5 s, 2 pages = 10 s, 3 pages = 15 s), with a news jingle at the start, background music and a soft whoosh at each change. No voice.

The poster (1080 x 1440) stands whole in the middle of the 1080 x 1920 reel, so the 3:4 picture in the profile grid is exactly the poster; above
and below it is the same poster, blurred and dark. Music: the CC0 tracks of reel/music that sound like news (TRACKS); they take turns by what this
page used last (the record of the page keeps "track"), so no two reels in a row sound the same.

  python poster/posterreel.py out.mp4 page1.jpg [page2.jpg page3.jpg]"""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MUSIC = HERE.parent / "reel" / "music"
if str(HERE.parent / "reel") not in sys.path:
    sys.path.insert(0, str(HERE.parent / "reel"))

PAGE_S = 5.0        # seconds of each page
SLIDE_S = 0.4       # the slide to the next page, inside that page's own 5 seconds
FPS = 30
W, H = 1080, 1920
TRACKS = ("alert/alert.mp3", "info/*.mp3")      # "News Beat" and the light corporate tracks; not the slow piano / ambient ones
JINGLE_S = 3.2      # most of the news jingle at the start


def tracks():
    return sorted(f for t in TRACKS for f in MUSIC.glob(t))


def pick(files, recent, n=0):
    """the file this page used longest ago; never used ones first, in turn by the news number n. recent: file names, oldest first"""
    last = {name: i for i, name in enumerate(recent)}
    new = [f for f in files if f.name not in last]
    return new[n % len(new)] if new else min(files, key=lambda f: last[f.name])


def _sound(path):
    import newsmusic as M
    r = subprocess.run([M.FF(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(M.SR), "-f", "f32le", "-"], capture_output=True, check=True)
    y = np.frombuffer(r.stdout, dtype="<f4").astype(float)
    y = y[M.lead_silence(y, -30.0):]      # heard from the first frame
    if len(y) < 1000:
        raise RuntimeError(f"no sound in {Path(path).name}")
    return y


def _rms(y, db):
    """the same average loudness for every file"""
    return y * (10 ** (db / 20) / max(1e-6, float(np.sqrt(np.mean(y ** 2)))))


def sound(total, changes, track, n, out):
    """the music for `total` seconds: jingle, then the track; a whoosh at each change of page"""
    import newsmusic as M
    sr, m = M.SR, int(total * M.SR)
    t = np.arange(m) / sr
    bed = np.resize(_rms(_sound(track), -20), m)
    jingles, whooshes = (sorted((MUSIC / "sfx").glob(k + "*.mp3")) for k in ("news", "whoosh"))
    mix = bed
    if jingles:
        j = _rms(_sound(jingles[n % len(jingles)])[:int(JINGLE_S * sr)], -18)
        j = j * np.interp(np.arange(len(j)), [0, max(1, len(j) - sr * 0.8), len(j)], [1, 1, 0])
        end = len(j) / sr
        mix = bed * np.interp(t, [0, max(0.1, end - 0.8), end], [0.15, 0.15, 1])      # the music comes up as the jingle ends
        mix[:len(j)] += j[:m]
    for i, at in enumerate(changes):
        if whooshes:
            w = _rms(_sound(whooshes[(n + i) % len(whooshes)]), -22)
            a = int(at * sr)
            w = w[:m - a]
            mix[a:a + len(w)] += w
    mix = mix * np.interp(t, [0, total - 0.8, total], [1, 1, 0])
    raw = Path(out).with_suffix(".raw.wav")
    M.write_wav(raw, mix / max(1e-6, float(np.abs(mix).max())) * 0.9)
    M.normalise(raw, out)
    raw.unlink(missing_ok=True)


def make(jpgs, out, recent=(), news_id=""):
    """(mp4, name of the music track) of 1 to 3 poster pages"""
    import newsmusic as M
    jpgs, out = [Path(j) for j in jpgs], Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    k = len(jpgs)
    total, changes = PAGE_S * k, [PAGE_S * i for i in range(1, k)]
    num = re.search(r"(\d+)$", str(news_id))
    n = int(num.group(1)) if num else 0
    track = pick(tracks(), list(recent), n)
    wav = out.with_suffix(".wav")
    sound(total, changes, track, n, wav)
    cmd, fx = [M.FF(), "-y", "-loglevel", "error"], []
    for i, j in enumerate(jpgs):
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{PAGE_S + (SLIDE_S if i < k - 1 else 0):.3f}", "-i", str(j)]
        fx.append(f"[{i}:v]split[a{i}][b{i}];[a{i}]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,crop={W // 4}:{H // 4},gblur=sigma=16,"
                  f"scale={W}:{H},eq=brightness=-0.18[c{i}];[b{i}]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[d{i}];"
                  f"[c{i}][d{i}]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},format=yuv420p,settb=AVTB[p{i}]")
    last = "p0"
    for i, at in enumerate(changes, 1):
        fx.append(f"[{last}][p{i}]xfade=transition=slideleft:duration={SLIDE_S}:offset={at:.3f}[x{i}]")
        last = f"x{i}"
    cmd += ["-i", str(wav), "-filter_complex", ";".join(fx), "-map", f"[{last}]", "-map", f"{k}:a", "-t", f"{total:.3f}", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-g", str(FPS * 2),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True, timeout=600)
    wav.unlink(missing_ok=True)
    return out, track.name


if __name__ == "__main__":
    print(*make(sys.argv[2:], sys.argv[1]))
