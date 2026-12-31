"""owner 31 Dec: news360.tn posts its poster pages as a REEL - the same 1 to 3 pages, each shown 5 seconds (1 page 5 s, 2 pages 10 s, 3 pages 15 s),
background music only, no voice. Only the statewide page uses this (poster/statewide.py, settings "as_reel" and "slide_seconds" in
poster/statewide.json); every other page keeps its posters and its spoken reels.

The picture: 1080 x 1920. The page stands at 90% of its size in the middle, on a blurred, darker copy of itself: this way nothing of the page is
under Instagram's caption, its buttons on the right or its top line (safe zone y 150-1650), and the profile grid (3:4 cut from the middle)
shows the whole first page. The pages change with a short sideways move, like a carousel; it adds no time.
The music: a track of reel/music/<mood>/ (CC0), the ones of the last posts are not taken again; it starts where the track is already loud,
fades out at the end and is set to -14 LUFS like the other reels.

  python poster/slidereel.py out.mp4 info page1.jpg page2.jpg ...      # one video, for checks
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REEL = HERE.parent / "reel"
if str(REEL) not in sys.path:
    sys.path.append(str(REEL))

W, H, FPS = 1080, 1920, 30
SIZE = 0.9      # the page in the picture
MIDDLE = 900      # the middle of the safe zone (y 150-1650)
MOVE = 0.4      # seconds of the move between two pages
MOODS = {"weather": ("calm",)}      # a rain warning takes no happy tune
MOOD = ("info", "calm")


def frame(jpg, out):
    """the page on its 1080 x 1920 background"""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    page = Image.open(jpg).convert("RGB")
    k = max(W / page.width, H / page.height)
    back = page.resize((round(page.width * k), round(page.height * k)), Image.LANCZOS)
    x, y = (back.width - W) // 2, (back.height - H) // 2
    back = back.crop((x, y, x + W, y + H)).resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BICUBIC)
    back = ImageEnhance.Brightness(back).enhance(0.55)
    k = min(W * SIZE / page.width, 1500 / page.height)
    page = page.resize((round(page.width * k), round(page.height * k)), Image.LANCZOS)
    x, y = (W - page.width) // 2, MIDDLE - page.height // 2
    shade = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shade).rounded_rectangle((x - 4, y + 10, x + page.width + 4, y + page.height + 22), 28, fill=150)
    back.paste((0, 0, 0), (0, 0), shade.filter(ImageFilter.GaussianBlur(22)))
    mask = Image.new("L", (page.width * 2, page.height * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, page.width * 2 - 1, page.height * 2 - 1), 44, fill=255)
    back.paste(page, (x, y), mask.resize(page.size, Image.LANCZOS))
    back.save(out)
    return out


def tracks(kind=""):
    return [f for m in MOODS.get(kind, MOOD) for f in sorted((REEL / "music" / m).glob("*.mp3"))]


def music(out, total, kind="", number=0, recent=()):
    """`total` seconds of one track -> its file name"""
    import newsmusic
    import numpy as np
    fs = tracks(kind)
    if not fs:
        raise RuntimeError("no music track in reel/music")
    f = newsmusic.pick_track(fs, int(number), list(recent))
    y = np.frombuffer(subprocess.run([newsmusic.FF(), "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(newsmusic.SR), "-f", "f32le", "-"],
                                     capture_output=True, check=True).stdout, dtype="<f4").astype(float)
    start = newsmusic.lead_silence(y, -16.0) / newsmusic.SR      # a reel of 5 s has no time for a slow start
    raw = Path(str(out) + ".raw.wav")
    subprocess.run([newsmusic.FF(), "-y", "-loglevel", "error", "-stream_loop", "-1", "-ss", f"{start:.2f}", "-i", str(f), "-t", f"{total:.3f}", "-vn", "-ac", "2",
                    "-ar", str(newsmusic.SR), "-af", f"afade=t=in:d=0.15,afade=t=out:st={total - 0.8:.2f}:d=0.8", str(raw)], check=True)
    newsmusic.normalise(raw, out)
    raw.unlink(missing_ok=True)
    return f.name


def command(ff, frames, wav, out, seconds):
    """the ffmpeg call: page k is on screen from k x seconds to (k + 1) x seconds, the move stands half before and half after the change"""
    n, half = len(frames), MOVE / 2
    cmd = [ff, "-y", "-loglevel", "error"]
    for k, f in enumerate(frames):
        long = seconds + half * ((k > 0) + (k < n - 1))
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{long:.3f}", "-i", str(f)]
    parts, last = [f"[{k}:v]format=yuv420p,setsar=1,settb=AVTB[p{k}]" for k in range(n)], "p0"
    for k in range(1, n):
        parts.append(f"[{last}][p{k}]xfade=transition=slideleft:duration={MOVE}:offset={k * seconds - half:.3f}[m{k}]")
        last = f"m{k}"
    total = n * seconds
    return cmd + ["-i", str(wav), "-filter_complex", ";".join(parts), "-map", f"[{last}]", "-map", f"{n}:a", "-frames:v", str(round(total * FPS)), "-r", str(FPS),
                  "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-g", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                  "-t", f"{total:.3f}", "-movflags", "+faststart", str(out)]


def make(jpgs, out, seconds=5, kind="", number=0, recent=()):
    """(mp4, music track): the poster pages as a reel of len(jpgs) x seconds. Raises when it cannot be made"""
    import newsmusic
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames = [frame(j, out.parent / f"slide{k + 1}.png") for k, j in enumerate(jpgs)]
    wav = out.parent / "music.wav"
    track = music(wav, len(frames) * seconds, kind, number, recent)
    subprocess.run(command(newsmusic.FF(), frames, wav, out, seconds), check=True, timeout=600)
    for f in frames + [wav]:
        Path(f).unlink(missing_ok=True)
    return out, track


if __name__ == "__main__":
    print(make(sys.argv[3:], sys.argv[1], kind=sys.argv[2]))
