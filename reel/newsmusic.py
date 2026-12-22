"""owner 12-13 Dec: background music under every news reel (idea from Kovai Minnal's reels, our own improved version; every sound is
made here from oscillators - no samples, no downloads, no copyright).

Moods (mood_for: from the news itself)
  alert   power cut / shutdown                  - steady pulse, bright, a little urgency
  serious crime / accident                      - slow, low, minor, quiet
  gentle  a death / body found / suicide        - very soft pad only, no beat, always low
  info    camp / jobs / scheme / exam / apply   - light, friendly pluck
  calm    everything else (civic, education ...) - warm major pad + soft pluck
VARIANTS tracks per mood (key, tempo and melody change), chosen by the news id, so two reels in a row do not sound the same.

Mix (add_music): the music is set by the voice's own loudness - DUCK_DB under it while the voice speaks (voice always clear), PAUSE_DB
under it in the pauses (a little up, never louder than the voice), smooth ramps (down 80 ms before a word, up 350 ms), fade in at the
start, a short soft sting on the end card, fade out at the end; then the whole reel is loudness-normalised to LUFS (-14, Instagram)
with a true-peak ceiling (no clipping). Config poster/config.json "music": {"enabled": true/false, ...}; any failure = the reel keeps
its voice without music.
  python3 newsmusic.py out.wav seconds mood [id]      (writes one bed, for checks)"""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import wave
import zlib
from array import array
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
VARIANTS = 4
DEFAULTS = {"enabled": True, "duck_db": -17.0, "pause_db": -8.0, "lufs": -14.0, "true_peak": -1.5, "variants": VARIANTS}

#            roots (Hz, one per variant)        scale ratios                           bpm  prog          pluck kicks hats  pad  bright
MOODS = {
    "alert":   ([246.94, 261.63, 233.08, 220.00], [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2], 112, [0, 2, 3, 4], 0.85, 4, True, 0.9, 0.9),
    "serious": ([110.00, 123.47, 98.00, 116.54], [1, 6 / 5, 4 / 3, 3 / 2, 8 / 5, 2], 72, [0, 3, 4, 3], 0.30, 1, False, 1.0, 0.35),
    "gentle":  ([196.00, 174.61, 207.65, 185.00], [1, 6 / 5, 4 / 3, 3 / 2, 9 / 5, 2], 60, [0, 3, 0, 4], 0.0, 0, False, 1.0, 0.25),
    "info":    ([261.63, 293.66, 277.18, 246.94], [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2], 100, [0, 4, 3, 4], 0.75, 2, True, 0.7, 0.8),
    "calm":    ([196.00, 220.00, 174.61, 207.65], [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2], 88, [0, 3, 4, 3], 0.55, 1, False, 0.9, 0.55),
}

POWER = re.compile(r"power ?cut|shut ?down|மின் ?தடை|மின்தடை|மின் ?நிறுத்த|மின்வெட்டு|பவர் ?கட்", re.I)
DEATH = re.compile(r"உயிரிழ|காலமா|இரங்கல்|அஞ்சலி|பலி|மரணம்|இறப்பு|இறந்த|சடலம்|சடலமாக|தற்கொலை|கொலை|உடல் மீட்பு|death|dies|died|dead|body found|suicide|murder", re.I)
SERIOUS = re.compile(r"கைது|திருட்டு|கொள்ளை|விபத்து|மோதி|தாக்குதல்|மோசடி|கஞ்சா|போதை|பறிமுதல்|வழக்கு|போலீ|crime|arrest|theft|robbery|"
                     r"accident|crash|attack|fraud|seiz", re.I)
INFO = re.compile(r"முகாம்|வேலைவாய்ப்பு|வேலை வாய்ப்பு|திட்டம்|விண்ணப்ப|பயிற்சி|தேர்வு|உதவித்தொகை|சேர்க்கை|ஆட்சேர்ப்பு|camp|job|scheme|"
                  r"apply|exam|training|scholarship|admission|recruit", re.I)


def cfg(path=None):
    """config.json "music" merged over DEFAULTS; REEL_MUSIC=0/1 overrides enabled"""
    c = dict(DEFAULTS)
    try:
        p = path or (HERE.parent / "poster" / "config.json")
        m = json.loads(Path(p).read_text(encoding="utf-8")).get("music")
        if isinstance(m, dict):
            c.update({k: v for k, v in m.items() if k in DEFAULTS})
    except Exception:
        pass
    env = os.environ.get("REEL_MUSIC", "")
    if env in ("0", "1"):
        c["enabled"] = env == "1"
    return c


ARREST = re.compile(r"கைது|தண்டனை|arrest|sentenced", re.I)      # owner 22 Dec (review): not சிறை - a death in jail stays a mourning story


def mood_for(text):
    """the mood of a news from its category / headline / script: power cut = alert, death = gentle (always low), crime / accident =
    serious, camp / jobs / scheme = info, the rest = calm"""
    t = str(text or "")
    if POWER.search(t):
        return "alert"
    if DEATH.search(t) and not ARREST.search(t):      # owner 22 Dec (audit): "கொலை வழக்கில் ... கைது" is a crime story, not a mourning one
        return "gentle"
    if SERIOUS.search(t):
        return "serious"
    if INFO.search(t):
        return "info"
    return "calm"


def variant_for(news_id, n=VARIANTS):
    """the track of a mood for this news (0 .. n-1), from its id - the same news always gets the same track, the next one another"""
    s = str(news_id or "")
    m = re.search(r"(\d+)$", s)
    if m:
        return int(m.group(1)) % n      # consecutive news ids -> consecutive tracks
    return int(hashlib.sha1(s.encode()).hexdigest(), 16) % n


def _tone(f, n, kind="pad", bright=0.6):
    t = np.arange(n) / SR
    if kind == "pad":
        y = sum(np.sin(2 * np.pi * f * k * t + p) * (bright ** (k - 1)) / k for k, p in ((1, 0), (2, .7), (3, 1.9), (4, 2.6)))
        return y * (0.6 + 0.4 * np.sin(2 * np.pi * 0.09 * t))
    if kind == "bell":
        return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 3)) * np.exp(-t * 2.2)
    return (np.sin(2 * np.pi * f * t) + 0.4 * bright * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * 6.0)      # pluck


def _lowpass(x, fc):
    """gentle low-pass done in the frequency domain (softer, warmer bed; fast for a whole reel)"""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 2), len(x))


def _reverb(x, room=0.28):
    """a small, soft room: a few feedback delays (no samples)"""
    y = x.copy()
    for d, g in ((0.031, room), (0.047, room * 0.8), (0.071, room * 0.6), (0.113, room * 0.45)):
        k = int(d * SR)
        z = np.zeros_like(x)
        z[k:] = x[:-k] * g
        y += z
    return y


def make(seconds, mood="calm", variant=0):
    """one bed of `seconds` (mono float, peak 0.9) for a mood and variant (key / tempo / melody differ by variant)"""
    roots, scale, bpm, prog, pluck, kicks, hats, pad, bright = MOODS.get(mood, MOODS["calm"])
    rng = np.random.default_rng(1000 * (list(MOODS).index(mood) + 1) + variant)
    n = max(1, int(seconds * SR))
    out = np.zeros(n)
    root = roots[variant % len(roots)]
    bpm = bpm * (1 + 0.04 * ((variant % 3) - 1))      # a little faster / slower per variant
    beat = int(SR * 60 / bpm)
    bar = beat * 4
    prog = prog[variant % 2:] + prog[:variant % 2]      # the chord order starts elsewhere per variant
    for b in range(n // bar + 1):
        s = b * bar
        if s >= n:
            break
        e = min(n, s + bar)
        seg = e - s
        deg = scale[prog[b % len(prog)]]
        fade = np.minimum(1, np.minimum(np.arange(seg), seg - np.arange(seg)) / (0.45 * SR))
        for ratio in (1, 1.5, 2):
            out[s:e] += 0.10 * pad * _tone(root * deg * ratio / 2, seg, "pad", bright) * fade
        for k in range(8):
            if pluck and rng.random() < pluck:
                st = s + k * (beat // 2)
                m = min(n - st, int(SR * 0.7))
                if m > 0:
                    note = root * scale[rng.integers(0, len(scale))] * (2 if k % 4 else 1)
                    out[st:st + m] += 0.065 * _tone(note, m, "pluck", bright)
        for kk in range(kicks):
            st = s + kk * beat
            m = min(n - st, int(SR * 0.25))
            if m > 0:
                tt = np.arange(m) / SR
                out[st:st + m] += 0.10 * np.sin(2 * np.pi * (55 + 70 * np.exp(-tt * 25)) * tt) * np.exp(-tt * 12)
        if hats:
            for kk in range(4):
                st = s + kk * beat + beat // 2
                m = min(n - st, int(SR * 0.04))
                if m > 0:
                    tt = np.arange(m) / SR
                    out[st:st + m] += 0.025 * np.diff(rng.standard_normal(m + 1)) * np.exp(-tt * 90)
    out = _reverb(out, 0.22 if mood in ("alert", "info") else 0.32)
    out = _lowpass(out, {"alert": 5200, "info": 4800, "calm": 3600, "serious": 2200, "gentle": 1800}.get(mood, 3600))
    out /= max(1e-6, np.abs(out).max())
    return out * 0.9


def sting(mood="calm", variant=0):
    """a short soft sting for the end card (1.4 s): a two-note bell over the mood's root - quiet and calm on a death / serious news"""
    roots = MOODS.get(mood, MOODS["calm"])[0]
    f = roots[variant % len(roots)] * (2 if mood in ("alert", "info", "calm") else 1)
    n = int(1.4 * SR)
    y = _tone(f * 2, n, "bell")
    k = int(0.14 * SR)
    y[k:] += 0.8 * _tone(f * 3, n - k, "bell")
    y *= np.minimum(1, np.arange(n) / (0.01 * SR))
    return y / max(1e-6, np.abs(y).max()) * 0.6


def write_wav(path, y):
    pcm = (np.clip(y, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def levels_db(path, hop=0.01):
    """RMS level per hop (dB) of an audio file (ffmpeg astats)"""
    n = int(SR * hop)
    r = subprocess.run([FF(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-af",
                        f"asetnsamples={n}:p=1,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-",
                        "-f", "null", "-"], capture_output=True, text=True, check=True)
    out = []
    for ln in r.stdout.splitlines():
        if ln.startswith("lavfi.astats.Overall.RMS_level="):
            v = ln.split("=", 1)[1]
            out.append(-120.0 if v in ("-inf", "inf", "nan") else float(v))
    return out


def loudnorm_figures(log):
    """owner 14 Dec: the loudnorm {...} block out of ffmpeg's log. The GitHub runner's ffmpeg (9.x) prints its "[out#0/null ...]" line
    AFTER the closing }, so reading from the last { to the end failed every reel ("music skipped: Extra data: line 13 column 1")"""
    blocks = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', log or "")
    if not blocks:
        raise ValueError("no loudnorm figures in the ffmpeg log: " + (log or "")[-160:].replace("\n", " "))
    return json.loads(blocks[-1])


def loudness(path):
    """(integrated LUFS, true peak dBTP) of a file (ffmpeg loudnorm analysis)"""
    e = subprocess.run([FF(), "-hide_banner", "-i", str(path), "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    d = loudnorm_figures(e)
    return float(d["input_i"]), float(d["input_tp"])


def envelope(levels, total, duck_db, pause_db, end_t=None, hop=0.01, thr_db=-45.0, gap_s=0.35, down_s=0.08, up_s=0.35,
             fade_in=0.8, fade_out=1.5):
    """music gain (dB, relative to the voice's loudness) per hop: duck_db while the voice speaks (pauses shorter than gap_s stay
    ducked), pause_db in longer pauses and before / after the voice; down down_s before a word, up over up_s; fade in / out"""
    n = max(1, int(round(total / hop)))
    act = [(levels[i] > thr_db) if i < len(levels) else False for i in range(n)]
    idx = [i for i, a in enumerate(act) if a]
    for a, b in zip(idx, idx[1:]):
        if 1 < b - a and (b - a - 1) * hop <= gap_s:
            for j in range(a + 1, b):
                act[j] = True
    lead = round(down_s / hop)
    near = [any(act[i:min(n, i + lead + 1)]) for i in range(n)]
    out, cur = [], pause_db
    step_down = (pause_db - duck_db) * hop / down_s
    step_up = (pause_db - duck_db) * hop / up_s
    for i in range(n):
        tg = duck_db if near[i] else pause_db
        cur = max(tg, cur - step_down) if tg < cur else min(tg, cur + step_up)
        t = i * hop
        f = min(1.0, t / fade_in, max(0.0, (total - t) / fade_out))
        out.append(cur + (20 * math.log10(f) if f > 1e-4 else -80.0))
    return out


SHARE_MOODS = {"info": ("calm",)}      # owner 20 Dec: camp / job / scheme news may also take the light calm tracks
MUSIC_DIR = HERE.parent / "poster" / "posted" / "music"      # owner 20 Dec: one empty file per reel, <time>-<news>--<track>.txt (parallel jobs never clash)
LAST_TRACK = ""      # the music track of the reel just made (kept with the post: poster/posted "variant" "track")


def recent_tracks(most=40):
    """owner 20 Dec: the music tracks of the latest posted reels (newest first), from poster/posted"""
    out = []
    try:      # the music log every reel adds to (all pages; poster/posted is saved with the posts)
        for f in sorted((x.name for x in MUSIC_DIR.glob("*--*.txt")), reverse=True)[:most]:
            out.append(f.rsplit("--", 1)[1][:-4])
    except Exception:
        pass
    if out:
        return out
    try:
        for f in sorted((HERE.parent / "poster" / "posted").glob("*.json"), reverse=True)[:400]:
            try:
                v = (json.loads(f.read_text(encoding="utf-8")) or {}).get("variant") or {}
            except Exception:
                continue
            if isinstance(v, dict) and v.get("track"):
                out.append(str(v["track"]))
                if len(out) >= most:
                    break
    except Exception:
        pass
    return out


def pick_track(fs, start, recent):
    """owner 20 Dec: from the news number's track onward, the first one not among the last len(fs)-1 used of these tracks - every
    track gets its turn before any comes again, never the same twice in a row"""
    names = {f.name for f in fs}
    used = [t for t in recent if t in names][:max(0, len(fs) - 1)]
    for k in range(len(fs)):
        f = fs[(start + k) % len(fs)]
        if f.name not in used:
            return f
    return fs[start % len(fs)]


def lead_silence(y, db=-40.0, hop=0.1):
    """samples of near-silence at the start of a track (quieter than db below its own peak), so the music is heard from frame 0"""
    h = max(1, int(hop * SR))
    top = float(np.max(np.abs(y))) if len(y) else 0.0
    if top <= 0:
        return 0
    lim = top * 10 ** (db / 20)
    for i in range(0, len(y) - h, h):
        if np.sqrt(np.mean(y[i:i + h] ** 2)) > lim:
            return i
    return 0


def page_offset(page=None):
    """owner 22 Dec: a stable number per page (crc32 of the page key; page, else env PAGE_KEY - post.py sets it - else env PAGE), so two
    pages whose news numbers coincide (every page is its own repo) start at different tracks; 0 when the page is not known"""
    k = str(page or os.environ.get("PAGE_KEY") or os.environ.get("PAGE") or "").strip().lower()
    return zlib.crc32(k.encode("utf-8")) if k else 0


def user_bed(total, mood, var=0, news_id=None, page=None):
    """owner 19 Dec night: a track in reel/music/<mood>/ (the CC0 Freesound set, or the owner's own mp3 / wav) for this mood - the
    news number picks one when there are several (every track gets its turn); looped to the reel's length with a soft fade at the
    loop; None when there is none"""
    try:
        fs = []
        for d in (mood,) + SHARE_MOODS.get(mood, ()):      # owner 20 Dec: more tracks to take turns ("do not use same for all")
            fs += sorted(p for p in (HERE / "music" / d).glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg"))
        if not fs:
            return None
        m = re.search(r"(\d+)$", str(news_id or ""))
        if mood == "alert":      # owner 20 Dec: "Power cut keep same" - the power-cut music never changes
            f = next((x for x in fs if x.stem == "alert"), fs[0])
        else:
            f = pick_track(fs, (int(m.group(1)) if m else var) + page_offset(page), recent_tracks())      # owner 22 Dec: + the page's own offset
        global LAST_TRACK
        LAST_TRACK = f.name
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            try:
                import time as _t
                MUSIC_DIR.mkdir(parents=True, exist_ok=True)
                nid = re.sub(r"[^A-Za-z0-9-]", "", str(news_id or ""))[:24] or "x"
                (MUSIC_DIR / f"{_t.strftime('%Y%m%d-%H%M%S', _t.gmtime())}-{nid}--{f.name}.txt").write_text("", encoding="utf-8")
            except Exception:
                pass
        r = subprocess.run([FF(), "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
        y = np.frombuffer(r.stdout, dtype="<f4").astype(float)
        if mood != "alert":      # owner 20 Dec: no silent start under the headline (power cut keeps its own intro)
            y = y[lead_silence(y):]
        else:      # owner 22 Dec (audit): the power-cut track's intro is 5.5 s at -45 dB - the cover played in silence; same track, from its
            y = y[max(0, lead_silence(y, -30.0) - int(0.3 * SR)):]      # first beat (0.3 s before the music comes in)
        if len(y) < SR:
            return None
        n = int(total * SR)
        out = np.zeros(n)
        k, xf = 0, int(0.5 * SR)
        while k < n:
            seg = y[:min(len(y), n - k)].copy()
            if k > 0:
                seg[:xf] *= np.linspace(0, 1, min(xf, len(seg)))
            out[k:k + len(seg)] += seg
            k += len(y) - xf
        print("background music: track", f.name)
        return out
    except Exception as e:
        print("music track skipped:", str(e)[:100])
        return None


def add_music(work, total, end_t=None, mood=None, news_id=None, page=None):
    """mix the mood's music under work/mix.wav (the voice + effects) in place; returns a short report, or '' when off / failed"""
    c = cfg()
    if not c["enabled"]:
        print("background music off")
        return ""
    work = Path(work)
    mix = work / "mix.wav"
    try:
        mood = mood or os.environ.get("REEL_MUSIC_MOOD") or "calm"
        mood = mood if mood in MOODS else "calm"
        var = variant_for(news_id or os.environ.get("REEL_MUSIC_ID") or work.name, int(c["variants"]))
        bed = user_bed(total, mood, var, news_id or os.environ.get("REEL_MUSIC_ID"), page)      # owner 19 Dec night: a real track for this mood (reel/music/<mood>/), else our own
        if bed is None:
            bed = make(total, mood, var)
        try:      # owner 19 Dec night: a quiet ticking clock under power-cut (alert) and crime / accident (serious) news (reel/newsfx.py)
            import newsfx
            if mood in newsfx.TICK_MOODS and newsfx.on():
                tk = newsfx.ticks(total, 0.6)
                bed = bed / max(1e-6, np.abs(bed).max()) + tk[:len(bed)] * 0.32
        except Exception as e:
            print("ticking clock skipped:", str(e)[:100])
        if end_t and 0 < end_t < total - 0.3:      # the soft end-card sting, inside the music (ducked like the rest)
            s = sting(mood, var)
            k = int(end_t * SR)
            m = min(len(s), len(bed) - k)
            bed[k:k + m] += s[:m] * (0.35 if mood in ("gentle", "serious") else 0.6)
        bed /= max(1e-6, np.abs(bed).max() / 0.9)
        bedf = work / "music_bed.wav"
        write_wav(bedf, bed)
        voice = work / "voice.wav"
        v_lufs, _ = loudness(voice if voice.exists() else mix)
        b_lufs, _ = loudness(bedf)
        quiet = -4.0 if mood == "gentle" else 0.0      # a death: the music always a little lower still
        env = envelope(levels_db(voice if voice.exists() else mix), total, float(c["duck_db"]) + quiet, float(c["pause_db"]) + quiet, end_t,
                       fade_out=0.5 if end_t else 1.5)      # the short end card keeps its sting: only the last 0.5 s fades
        (work / "music_env.f32").write_bytes(array("f", [10 ** (g / 20) for g in env]).tobytes())
        gain = v_lufs - b_lufs
        tmp = work / "mix_music_raw.wav"
        fx = (f"[0:a]atrim=0:{total:.3f},asetpts=N/SR/TB,aformat=sample_rates={SR}:channel_layouts=mono,volume={gain:.2f}dB[mu];"
              f"[1:a]aresample={SR},aformat=sample_rates={SR}:channel_layouts=mono[en];[mu][en]amultiply[duck];"
              f"[2:a]aformat=sample_rates={SR}:channel_layouts=mono[vo];[vo][duck]amix=inputs=2:normalize=0:duration=first[m]")
        subprocess.run([FF(), "-y", "-loglevel", "error", "-i", str(bedf), "-f", "f32le", "-ar", "100", "-ac", "1",
                        "-i", str(work / "music_env.f32"), "-i", str(mix), "-filter_complex", fx, "-map", "[m]", "-ar", str(SR),
                        str(tmp)], check=True)
        normalise(tmp, mix, float(c["lufs"]), float(c["true_peak"]))
        tmp.unlink(missing_ok=True)
        rep = f"background music added ({mood} #{var + 1}, {c['duck_db']:.0f} dB under the voice, {c['lufs']:.0f} LUFS)"
        print(rep)
        return rep
    except Exception as e:
        print("music skipped:", str(e)[:200])
        return ""


def normalise(src, dst, lufs=-14.0, tp=-1.5):
    """two-pass loudness normalisation to `lufs` with a true-peak ceiling `tp` (linear gain when possible - the mix is not squashed)"""
    e = subprocess.run([FF(), "-hide_banner", "-i", str(src), "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = loudnorm_figures(e)
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    tmp = Path(str(dst) + ".norm.wav")
    subprocess.run([FF(), "-y", "-loglevel", "error", "-i", str(src), "-af", af, "-ar", str(SR), str(tmp)], check=True)
    tmp.replace(dst)


if __name__ == "__main__":
    a = sys.argv[1:]
    write_wav(a[0], make(float(a[1]), a[2] if len(a) > 2 else "calm", variant_for(a[3]) if len(a) > 3 else 0))
