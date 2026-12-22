"""owner 19 Dec night: TV-news sound effects on every news reel - the way news channels use sound, made here (numpy, no samples,
no downloads, no copyright).

  * the headline's way in has its own sound (reel4.py HOOK_FX): slam = a deep hit, whoosh = a whoosh, type = key clicks,
    flash = a camera flash, rise = a soft riser
  * a power cut opens with an electric zap under the hit
  * a death / sad news gets no hit at all - only a soft swell
  * alert (power cut) and serious (crime / accident) news get a quiet ticking clock inside the music bed (newsmusic.py), so it ducks
    under the voice with the music
  * while the voice reads, a very soft "tek" as a new caption line comes in (not every line: at most one every 2.5 s), and a soft
    "ding" as a fact card appears - the way TV news marks text on screen
  * the owner's own sounds win: a file in reel/music/sfx/ named hit / whoosh / typing / flash / riser / zap / swell / tap / ding / tick
    (.mp3 or .wav, e.g. from Pixabay) is used in place of the made one
The effects are mixed into work/mix.wav (voice + cut whooshes) before the music; the whole reel is loudness-normalised afterwards.
Switch: poster/config.json "news_sfx": false (no effects; the ticking clock goes too). Any failure keeps the reel as it was.
  python3 newsfx.py out.wav fx mood      (writes one opening, for checks)"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 44100

def FF():
    """owner 20 Dec: the ffmpeg program - the one on PATH (the posting jobs install it), else imageio-ffmpeg's own copy"""
    import shutil
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"

HERE = Path(__file__).resolve().parent
FX_KINDS = ("slam", "whoosh", "type", "flash", "rise", "build")
TICK_MOODS = ("alert", "serious")


def on():
    try:
        return json.loads((HERE.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("news_sfx", True) is not False
    except Exception:
        return True


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


def _band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def _env(n, a, d):
    """attack a s, then exponential decay with time constant d s"""
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)


def _norm(x, peak=1.0):
    return x / max(1e-9, np.abs(x).max()) * peak


USER_DIR = HERE / "music" / "sfx"


def user_sound(kind, most=6):
    """the sound file for this kind (reel/music/sfx/<kind>*.mp3|wav: the CC0 Freesound set, or the owner's own), decoded to mono
    float; None when there is none"""
    try:
        fs = sorted(p for p in USER_DIR.glob(kind + "*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg"))
        if not fs:
            return None
        m = re.search(r"(\d+)$", os.environ.get("REEL_MUSIC_ID", ""))      # several files of a kind: the news number picks one (variety)
        if os.environ.get("REEL_MUSIC_MOOD") == "alert":      # owner 20 Dec: "Power cut keep same" - the same sounds on every power cut
            m = None
        f = fs[(int(m.group(1)) if m else 0) % len(fs)]
        r = subprocess.run([FF(), "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(SR), "-t", str(most), "-f", "f32le", "-"],
                           capture_output=True, check=True)
        y = np.frombuffer(r.stdout, dtype="<f4").astype(float)
        return _norm(y) if len(y) else None
    except Exception:
        return None


def _get(kind, make):
    u = user_sound(kind)
    return u if u is not None else make()


def tap(seed=8):
    """a very soft "tek" for a new caption line (25 ms)"""
    m = int(0.03 * SR)
    t = np.arange(m) / SR
    y = _band(_noise(m, seed), 2500, 7000) * 0.6 + np.sin(2 * np.pi * 1400 * t) * 0.5
    return _norm(y * _env(m, 0.0006, 0.006))


def ding():
    """a soft bell for a fact card (0.6 s)"""
    t = _t(0.6)
    y = (np.sin(2 * np.pi * 1318.5 * t) + 0.3 * np.sin(2 * np.pi * 2637 * t) * np.exp(-t * 6)) * _env(len(t), 0.003, 0.18)
    return _norm(y)


def hit(seed=1):
    """deep cinematic hit: a falling sub tone + a short band of noise (0.9 s)"""
    t = _t(0.9)
    f = 48 + 70 * np.exp(-t * 18)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.004, 0.32)
    body = _band(_noise(len(t), seed), 60, 900) * _env(len(t), 0.002, 0.07) * 0.5
    return _norm(np.tanh(1.6 * (sub + body)))


def whoosh(sec=0.5, seed=2):
    """noise swept up then down in pitch (a fast pass)"""
    n = int(sec * SR)
    x = _noise(n, seed)
    out = np.zeros(n)
    k = 8
    for i in range(k):      # sweep a band through the noise in short frames
        a, b = i * n // k, (i + 1) * n // k
        c = 500 + 3500 * np.sin(np.pi * (i + 0.5) / k)
        out[a:b] = _band(x[a:b], c * 0.6, c * 1.6)
    shape = np.sin(np.pi * np.arange(n) / n) ** 1.6
    return _norm(out * shape)


def clicks(sec=0.62, seed=3):
    """key clicks while the headline types itself"""
    n = int(sec * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(seed)
    t = 0.02
    while t < sec - 0.03:
        k = int(t * SR)
        m = int(0.025 * SR)
        c = _band(rng.standard_normal(m), 1800, 6000) * _env(m, 0.0005, 0.006)
        out[k:k + m] += c * rng.uniform(0.6, 1.0)
        t += rng.uniform(0.045, 0.085)
    return _norm(out, 0.8)


def flash(seed=4):
    """camera flash: a click + a short rising whine"""
    t = _t(0.45)
    whine = np.sin(2 * np.pi * np.cumsum(2500 + 5000 * t / 0.45) / SR) * _env(len(t), 0.01, 0.12) * 0.35
    click = _band(_noise(len(t), seed), 2000, 9000) * _env(len(t), 0.0005, 0.012)
    return _norm(click + whine)


def riser(sec=0.7, seed=5):
    """soft riser that lands on the headline"""
    t = _t(sec)
    tone = np.sin(2 * np.pi * np.cumsum(220 + 660 * (t / sec) ** 2) / SR) * 0.4
    air = _band(_noise(len(t), seed), 1500, 7000) * 0.35
    return _norm((tone + air) * (t / sec) ** 2 * np.minimum(1, (sec - t) / 0.05 + 0.0))


def swell(sec=1.2):
    """sad news: no hit - a soft low swell"""
    t = _t(sec)
    y = sum(np.sin(2 * np.pi * f * t) for f in (196.0, 233.08, 293.66)) / 3
    return _norm(y * np.sin(np.pi * t / sec) ** 2, 0.6)


def zap(seed=6):
    """power cut: an electric buzz that cuts off with a crackle (0.5 s)"""
    t = _t(0.5)
    buzz = np.sign(np.sin(2 * np.pi * 100 * t)) * 0.4 + np.sin(2 * np.pi * 300 * t) * 0.3
    crackle = _band(_noise(len(t), seed), 1500, 8000) * (np.random.default_rng(seed).random(len(t)) > 0.985) * 3
    y = (buzz + crackle) * np.minimum(1, t / 0.01) * np.where(t < 0.36, 1, np.exp(-(t - 0.36) / 0.03))
    return _norm(_band(y, 80, 9000), 0.8)


def ticks(total, start=0.0, bpm=120, seed=7):
    """a quiet ticking clock (tick / tock) from `start` to `total` - mixed inside the music bed by newsmusic.py; the recorded clock
    (reel/music/sfx/tick*) looped when there is one"""
    n = int(total * SR)
    u = user_sound("tick", 30)
    if u is not None and len(u) > SR:
        out = np.zeros(n)
        k = int(max(0.0, start) * SR)
        while k < n:
            m = min(len(u), n - k)
            out[k:k + m] += u[:m]
            k += len(u)
        return _norm(out)
    out = np.zeros(n)
    step = 60.0 / bpm
    m = int(0.03 * SR)
    rng = np.random.default_rng(seed)
    t, i = max(0.0, start), 0
    while t < total - 0.05:
        k = int(t * SR)
        f = 2400 if i % 2 == 0 else 1700
        c = (np.sin(2 * np.pi * f * np.arange(m) / SR) * 0.6 + _band(rng.standard_normal(m), 1500, 5000) * 0.4) * _env(m, 0.0005, 0.005)
        e = min(n, k + m)
        out[k:e] += c[:e - k] * (1.0 if i % 2 == 0 else 0.75)
        t += step
        i += 1
    return _norm(out) if out.any() else out


def build_open(words, mood="calm"):
    """owner 20 Dec: the "build" way in - a soft tek as each headline word lands, a hit when the key word turns yellow, a whoosh as
    the second line comes up (the same times as reel4's HOOK_FX_JS "build")"""
    n = max(1, int(words or 1))
    T = [-0.12 if i < 2 else 0.05 + (i - 2) * 0.08 for i in range(n)]      # the first two words are there from the first frame
    tk = max(0.35, T[-1] + 0.25)
    t2 = tk + 0.25
    y = np.zeros(int((t2 + 1.6) * SR))

    def put(x, t, g):
        k = int(t * SR)
        m = min(len(x), len(y) - k)
        if m > 0:
            y[k:k + m] += x[:m] * g
    tp = _get("tap", tap)
    put(_get("whoosh", whoosh), 0.0, 0.3)
    for t in T[2:]:
        put(tp, t, 0.4)
    put(_get("stamp", hit), tk, 0.8 if mood in ("alert", "serious") else 0.6)      # a news stamp (CC0, from its_realthing's sound set)
    put(_get("whoosh", whoosh), t2 - 0.08, 0.45)
    return _norm(y, 0.95)


def opening(fx="slam", mood="calm", cut=False, words=0, breaking=False):
    """the sound under the first second, as one array (starts at t=0); owner 22 Dec: breaking=True (the reel shows the BREAKING tag)
    lays the TV breaking-news jingle (CC0, reel/music/sfx/news*) under the way in"""
    y = _opening(fx, mood, cut, words)
    if breaking and not cut and mood != "alert":
        jn = user_sound("news")
        if jn is not None:
            jn = jn[:int(2.6 * SR)].copy()      # 2.6 s, faded out over its last 0.9 s - the hook's voice stays clear
            f = min(len(jn), int(0.9 * SR))
            jn[len(jn) - f:] *= np.linspace(1, 0, f)
            out = np.zeros(max(len(y), len(jn)))
            out[:len(y)] += y
            out[:len(jn)] += jn * (0.35 if mood == "gentle" else 0.6)
            return _norm(out, 0.95)
    return y


def _opening(fx="slam", mood="calm", cut=False, words=0):
    if mood == "gentle":
        return _get("swell", swell) * 0.5
    fx = fx if fx in FX_KINDS else "slam"
    if fx == "build" and not cut and mood != "alert":
        return build_open(words, mood)
    if cut or mood == "alert":      # power cut: the breaking-news jingle + the electric zap (the jingle is the opening)
        jn = user_sound("news")
        if jn is not None:
            n = max(len(jn), int(0.7 * SR))
            y = np.zeros(n)
            y[:len(jn)] += jn * 0.85
            if cut:
                z = _get("zap", zap)
                y[:len(z)] += z * 0.5
            return _norm(y, 0.95)
    kind = {"slam": ("hit", hit), "whoosh": ("whoosh", whoosh), "type": ("typing", clicks), "flash": ("flash", flash),
            "rise": ("riser", riser)}[fx]
    main = _get(*kind)
    if fx == "type":
        main = main[:int(0.65 * SR)]
    lay = [main * (0.9 if fx == "slam" else 0.75)]
    if fx != "slam" and mood in ("alert", "serious"):
        lay.append(_get("hit", hit) * 0.5)      # urgent news: a low hit under every way in
    if cut:
        lay.append(_get("zap", zap) * 0.55)
    n = max(len(x) for x in lay)
    y = np.zeros(n)
    for x in lay:
        y[:len(x)] += x
    return _norm(y, 0.95)


def write_wav(path, y):
    import wave
    pcm = (np.clip(y, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def marks(total, taps=(), dings=(), mood="calm"):
    """the soft "tek" on new caption lines (one every 2.5 s at most) and the "ding" on fact cards, as one array; a death / sad news
    keeps only the taps, quieter"""
    y = np.zeros(int(total * SR))
    tp, dg = _get("tap", tap), _get("ding", ding)
    last = -9.0
    for t in sorted(taps):
        if t - last < 2.5 or t > total - 0.3:
            continue
        last = t
        k = int(t * SR)
        m = min(len(tp), len(y) - k)
        y[k:k + m] += tp[:m] * (0.25 if mood == "gentle" else 0.4)
    if mood != "gentle":
        for t in dings:
            k = int(t * SR)
            if 0 <= k < len(y):
                m = min(len(dg), len(y) - k)
                y[k:k + m] += dg[:m] * 0.3
    return y


def add(work, total, fx="slam", mood="calm", cut=False, gain=0.42, taps=(), dings=(), words=0, breaking=False):
    """mix the opening effect (and the caption / fact marks) into work/mix.wav in place; returns a short report, or '' when off / failed"""
    if not on():
        print("news sound effects off")
        return ""
    try:
        work = Path(work)
        mix = work / "mix.wav"
        y = np.zeros(int(total * SR))
        o = opening(fx, mood, cut, words, breaking)[:len(y)]
        y[:len(o)] += o
        if taps or dings:
            y += marks(total, taps, dings, mood) / gain * 0.42
        f = work / "news_fx.wav"
        write_wav(f, y)
        tmp = work / "mix_fx.wav"
        af = (f"[0:a]aformat=sample_rates={SR}:channel_layouts=mono[a];[1:a]aformat=sample_rates={SR}:channel_layouts=mono,"
              f"volume={gain}[b];[a][b]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.9:level=0[m]")
        subprocess.run([FF(), "-y", "-loglevel", "error", "-i", str(mix), "-i", str(f), "-filter_complex", af, "-map", "[m]",
                        "-ar", str(SR), str(tmp)], check=True)
        tmp.replace(mix)
        rep = f"news sound effects: {('soft swell' if mood == 'gentle' else fx)}{' + power-cut zap' if cut else ''}{' + breaking jingle' if breaking and not cut else ''}"
        print(rep)
        return rep
    except Exception as e:
        print("news sound effects skipped:", str(e)[:160])
        return ""


if __name__ == "__main__":
    out, fx, mood = (sys.argv[1:] + ["fx.wav", "slam", "calm"])[:3] if len(sys.argv) > 1 else ("fx.wav", "slam", "calm")
    write_wav(out, opening(fx, mood, mood == "alert"))
