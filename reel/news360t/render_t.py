#!/usr/bin/env python3
"""Trichy 360 district-news reel templates T1..T10 (owner's 10 reference posters, 1 Dec 2026). Self-contained in the repo:
fonts from goldrate/fonts, icons + photo library + categories in reel/news360t/, voice = free edge-tts (production Valluvar
settings, reel/tts.clean + research_free/names.spoken), music = reel/music.py. All text by code; no AI text, no photo labels.

Look: navy (or light) page, red light streaks, "திருச்சி 360 / மாவட்ட செய்திகள்" brand block or a location pill, the page logo
small top-right, a photo collage, a yellow CATEGORY tag over a red headline banner (white line 1, yellow line 2), an info card,
a Trichy landmark band and the social footer. No breaking-news wording: the tag is the story category.

Timeline:
  frame 0  finished poster = the Instagram cover (headline complete, every row at full strength)
  0.2 s    the voice reads exactly the 2-line headline (done by ~3 s); each word pops in sync
  points   each row/strap is lit while its sentence is read (others stay at 0.78)
  end      the body gives way to an END CARD: source name + short source link + news date (the only date in the reel) +
           Follow strap; the end card is on screen only - the voice says just the follow line

  python reel/news360t/render_t.py --from-reel reel.json out.mp4 [slides_spec.json]       (posting job)
  python reel/news360t/render_t.py --plan plan.json out.mp4 [--preview DIR] [--tpl T3]   (local)
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
import zlib
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "reel"))
sys.path.insert(0, str(REPO / "research_free"))
W, H, FPS, SR = 1080, 1920, 30, 44100
CAT = json.loads((HERE / "categories.json").read_text())
FONTS = REPO / "goldrate" / "fonts"
LOGO = REPO / "kit" / "logo_trichy.png"
OUTRO = "மேலும் செய்திகளுக்கு திருச்சி த்ரீ சிக்ஸ்டி பக்கத்தை பின்தொடருங்கள்."
VOICE = {"voice": "ta-IN-ValluvarNeural", "rate": "+12%", "pitch": "+4Hz"}
TA_MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]

TPL = {
    "T1":  {"name": "strap-grid",       "hdr": "pill",  "ph": "L2",    "body": "strap", "bg": "navy", "l2h": 700},
    "T2":  {"name": "district-list",    "hdr": "brand", "ph": "L2",    "body": "list",  "bg": "navy"},
    "T3":  {"name": "hero-side-list",   "hdr": "brand", "ph": "hero",  "body": "side",  "bg": "navy", "hero": 470},
    "T4":  {"name": "light-list",       "hdr": "brand", "ph": "L2",    "body": "olist", "bg": "light", "l2h": 450},
    "T5":  {"name": "hero-side-tiles",  "hdr": "brand", "ph": "hero",  "body": "side",  "bg": "navy", "tilecol": True, "hero": 470},
    "T6":  {"name": "hero-strip-chips", "hdr": "brand", "ph": "hero",  "body": "strip", "bg": "navy", "hero": 280},
    "T7":  {"name": "grid3-iconrow",    "hdr": "brand", "ph": "L3",    "body": "tiles", "bg": "navy"},
    "T8":  {"name": "split-headline",   "hdr": "brand", "ph": "split", "body": "strip", "bg": "navy"},
    "T9":  {"name": "pill-grid-tiles",  "hdr": "pill",  "ph": "L2",    "body": "tiles", "bg": "navy"},
    "T10": {"name": "light-hero-chips", "hdr": "pill",  "ph": "hero",  "body": "chips", "bg": "light", "hero": 460},
}
PREF = {"crime": ["T1", "T9", "T8"], "accident": ["T1", "T9", "T3"], "fire": ["T1", "T9"], "court": ["T9", "T1", "T4"],
        "health": ["T2", "T5", "T4"], "welfare": ["T5", "T2", "T7"], "government": ["T2", "T7", "T4"], "civic": ["T8", "T7", "T3"],
        "transport": ["T3", "T4", "T6"], "environment": ["T6", "T3"], "weather": ["T6", "T3"], "temple": ["T10", "T6", "T7"],
        "festival": ["T10", "T6"], "politics": ["T4", "T2"], "business": ["T4", "T7"], "education": ["T7", "T2"]}
TILE_COLS = ["#D71920", "#1446A0", "#6A2BB5", "#1E8A3A"]


# ------------------------------------------------------------------ small helpers
def E(s):
    import html
    return html.escape(re.sub(r"</?[a-zA-Z][^>]*>", "", str(s)))


def emph(t):
    return re.sub(r"(ரூ\.\s?[\d.,]+\s?(?:கோடி|லட்சம்|ஆயிரம்)?(?:த்து \d+ ஆயிரம்)?|\d[\d,.%\-]*\S*)", r"<b>\1</b>", E(t))


def fonts():
    css = []
    for fam, pre, ws in (("NST", "noto-sans-tamil", (600, 700, 800, 900)), ("CT", "catamaran", (700, 800, 900))):
        for w in ws:
            for sub in ("tamil", "latin"):
                f = FONTS / f"{pre}-{sub}-{w}-normal.woff2"
                if f.exists():
                    rng = "unicode-range:U+0000-00FF,U+2013,U+2014,U+2022,U+20B9;" if sub == "latin" else ""
                    css.append(f"@font-face{{font-family:'{fam}';font-weight:{w};src:url('{f.as_uri()}') format('woff2');{rng}}}")
    return "\n".join(css)


def icon(name, size, color, stroke=2.3):
    """filled Tabler icon when it exists (heavier), else outline"""
    for kind in ("filled", "outline"):
        f = HERE / "icons" / kind / f"{name}.svg"
        if f.exists():
            s = f.read_text().replace('width="24"', f'width="{size}"', 1).replace('height="24"', f'height="{size}"', 1)
            s = s.replace('fill="currentColor"', f'fill="{color}"', 1) if kind == "filled" else \
                s.replace('stroke="currentColor"', f'stroke="{color}"', 1).replace('stroke-width="2"', f'stroke-width="{stroke}"')
            return re.sub(r'class="[^"]*"', "", s)
    return icon("news", size, color, stroke) if name != "news" else ""


def oicon(name, size, color, stroke=2.2):
    f = HERE / "icons" / "outline" / f"{name}.svg"
    if not f.exists():
        return icon(name, size, color, stroke)
    s = f.read_text().replace('width="24"', f'width="{size}"', 1).replace('height="24"', f'height="{size}"', 1)
    return re.sub(r'class="[^"]*"', "", s.replace('stroke="currentColor"', f'stroke="{color}"', 1).replace('stroke-width="2"', f'stroke-width="{stroke}"'))


def category_of(text):
    for k in CAT["order"]:
        rx = CAT["categories"][k]["rx"]
        if rx and re.search(rx, text):
            return k
    return "general"


def library(cat, n, seed="x"):
    fs = sorted((HERE / "library" / cat).glob("*.jpg")) or sorted((HERE / "library" / "government").glob("*.jpg"))
    k = zlib.crc32(seed.encode()) % max(1, len(fs))
    return [fs[(k + i) % len(fs)] for i in range(min(n, len(fs)))]


def short_link(url):
    """'https://www.dinamalar.com/news/x/y/4390044' -> 'dinamalar.com/…/4390044' (readable, not clickable)"""
    m = re.match(r"https?://(?:www\.)?([^/]+)(/.*)?", url or "")
    if not m:
        return ""
    dom, path = m.group(1), (m.group(2) or "").rstrip("/")
    segs = [x for x in path.split("/") if x and x.lower() not in ("amp", "index.html", "index", "amp.html")]
    last = segs[-1] if segs else ""
    last = re.sub(r"\.(html?|cms|php)$", "", last)
    if len(last) > 22:
        last = last[:20] + "…"
    return dom + (f"/…/{last}" if last else "")


def face_focus(path):
    try:
        import cv2
        im = cv2.imread(str(path))
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        fc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        fs = fc.detectMultiScale(g, 1.1, 6, minSize=(max(30, g.shape[1] // 18),) * 2)
        if len(fs):
            x, y, w, h = max(fs, key=lambda f: f[2] * f[3])
            return f"{100 * (x + w / 2) / g.shape[1]:.0f}% {max(0, 100 * (y + h / 2) / g.shape[0] - 8):.0f}%"
    except Exception:      # noqa: BLE001
        pass
    return "50% 40%"


def photo_ok(path):
    """(usable, reason): a real news photo is used only when it is sharp enough and not mostly text (outlet cards/posters).
    Sharpness = Laplacian variance at 800 px width; text = runs of letter-sized MSER blobs on one line."""
    try:
        import cv2
        im = cv2.imread(str(path))
        if im is None:
            return False, "unreadable"
        h, w = im.shape[:2]
        if min(h, w) < 300:
            return False, f"too small {w}x{h}"
        s = 800 / w
        g = cv2.cvtColor(cv2.resize(im, (800, int(h * s))), cv2.COLOR_BGR2GRAY)
        lap = cv2.Laplacian(g, cv2.CV_64F).var()
        if lap < 120:
            return False, f"soft (sharpness {lap:.0f})"
        ms = cv2.MSER_create(delta=6, min_area=40, max_area=2500)
        regs, _ = ms.detectRegions(g)
        bx = sorted({(x // 3 * 3, y // 3 * 3, bw // 3 * 3, bh // 3 * 3) for x, y, bw, bh in (cv2.boundingRect(r) for r in regs)
                     if 0.2 < bw / max(1, bh) < 2.5 and 12 < bh < 70}, key=lambda b: (b[1], b[0]))
        used, area = set(), 0
        for i, (x, y, bw, bh) in enumerate(bx):
            if i in used:
                continue
            chain, cx, cy = [i], x + bw, y + bh / 2
            for j in range(i + 1, len(bx)):
                x2, y2, w2, h2 = bx[j]
                if j not in used and abs(y2 + h2 / 2 - cy) < bh * .35 and .7 < h2 / bh < 1.4 and -bh * .3 < x2 - cx < bh * 1.2:
                    chain.append(j)
                    cx = max(cx, x2 + w2)
            if len(chain) >= 6:
                used.update(chain)
                area += (cx - x) * bh
        frac = area / (800 * g.shape[0])
        if frac > 0.04:
            return False, f"text-heavy ({frac:.0%})"
        return True, f"ok (sharpness {lap:.0f}, text {frac:.1%})"
    except Exception as e:      # noqa: BLE001
        return True, f"unchecked ({str(e)[:60]})"


# ------------------------------------------------------------------ voice + audio (production voice, free)
def voice(text, work, rate=None):
    import tts
    import names
    say = tts.clean(names.spoken(spoken(text)))
    cache = Path(os.environ.get("N360T_VOICE_CACHE", Path.home() / ".cache" / "news360t_voice"))
    cache.mkdir(parents=True, exist_ok=True)
    r = rate or VOICE["rate"]
    wav = cache / (hashlib.sha1(json.dumps([say, VOICE["voice"], r, VOICE["pitch"]]).encode()).hexdigest()[:16] + ".wav")
    if not wav.exists():
        mp3 = Path(work) / (wav.stem + ".mp3")
        for k in range(4):
            p = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", VOICE["voice"], f"--rate={r}", f"--pitch={VOICE['pitch']}",
                                "--text", say, "--write-media", str(mp3)], capture_output=True, timeout=120)
            if p.returncode == 0 and mp3.exists() and mp3.stat().st_size > 1000:
                break
            import time
            time.sleep(4 * (k + 1))
        else:
            raise RuntimeError("voice failed: " + say[:40])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                        "loudnorm=I=-16:TP=-1.5", "-ar", str(SR), "-ac", "1", str(wav)], check=True)
    with wave.open(str(wav)) as w:
        return wav, w.getnframes() / w.getframerate()


def spoken(t):
    """₹ decimals in crores read naturally: ரூ.44.66 கோடி -> 44 கோடியே 66 லட்சம் ரூபாய்"""
    return re.sub(r"ரூ\.\s?(\d+)\.(\d{1,2})\s?கோடி", lambda m: f"{m[1]} கோடியே {int(m[2].ljust(2, '0'))} லட்சம் ரூபாய்", t)


def read_wav(p):
    import numpy as np
    with wave.open(str(p)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def whoosh(seconds=0.5, seed=1):
    import numpy as np
    n = int(SR * seconds)
    x = np.random.default_rng(seed).standard_normal(n).astype(np.float32)
    cut = 0.02 + 0.18 * np.sin(np.linspace(0, np.pi, n))
    y, acc = np.zeros(n, np.float32), 0.0
    for i in range(n):
        acc += cut[i] * (x[i] - acc)
        y[i] = acc
    y -= np.convolve(y, np.ones(40) / 40, mode="same")
    y *= np.sin(np.linspace(0, np.pi, n)) ** 2
    return y / (np.abs(y).max() + 1e-6)


def build_audio(voices, cuts, total, work):
    """voice (starts at its own time - no sting or music-only intro) + reel/music.py bed ducked under the voice + soft whooshes
    on changes; stereo, -14 LUFS"""
    import numpy as np
    n = int(total * SR) + SR
    vo, mask, sfx = np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32)
    for t, wav, _ in voices:
        a = read_wav(wav)
        i0 = int(t * SR)
        vo[i0:i0 + len(a)] += a[:n - i0]
        mask[i0:i0 + len(a)] = 1
    wh = whoosh()
    for c in cuts:
        i0 = int(max(0, c) * SR)
        sfx[i0:i0 + len(wh)] += 0.12 * wh[:n - i0]
    mus = Path(work) / "music.wav"
    try:
        subprocess.run([sys.executable, str(REPO / "reel" / "music.py"), str(mus), str(int(total) + 2), "11"], check=True, capture_output=True)
        m = read_wav(mus)[:n]
        m = np.pad(m, (0, n - len(m)))
    except Exception:      # noqa: BLE001
        m = np.zeros(n, np.float32)
    k = int(SR * 0.25)
    duck = np.convolve(mask, np.ones(k) / k, mode="same")
    g = 0.22 - 0.15 * np.clip(duck, 0, 1)
    d = int(SR * 0.014)
    left = vo + sfx + m * g
    right = vo + sfx + np.concatenate([np.zeros(d, np.float32), m[:-d]]) * g
    st = np.clip(np.stack([left, right], 1), -1, 1)
    raw, out = Path(work) / "mix.wav", Path(work) / "audio.wav"
    with wave.open(str(raw), "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    ms = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    j = json.loads(ms[ms.rindex("{"):ms.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", af, "-ar", str(SR), "-ac", "2", str(out)], check=True)
    return out


# ------------------------------------------------------------------ page
def css(light):
    bg = ("radial-gradient(ellipse 900px 700px at 70% 18%,rgba(40,90,200,.35),transparent 70%),"
          "linear-gradient(180deg,#0B1D48 0%,#081537 45%,#061030 100%)") if not light else \
         "linear-gradient(180deg,#F4F6F9 0%,#E9EDF2 60%,#DDE3EA 100%)"
    txt = "#fff" if not light else "#14213D"
    return fonts() + f"""
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:{W}px;height:{H}px;overflow:hidden}}
body{{font-family:'NST',sans-serif;background:{bg};color:{txt}}} svg{{flex:0 0 auto}}
.dots{{position:absolute;right:-40px;top:20px;width:680px;height:420px;opacity:{.35 if not light else .18};
  background-image:radial-gradient({'#5B8CFF' if not light else '#7A8AA8'} 1.6px,transparent 2px);background-size:13px 13px;
  -webkit-mask:radial-gradient(ellipse 60% 55% at 60% 45%,#000 30%,transparent 72%)}}
.st{{position:absolute;height:10px;transform:rotate(-58deg);transform-origin:center;border-radius:8px;opacity:{1 if not light else .55};
  background:linear-gradient(90deg,rgba(255,40,40,0),#ff2b2b 40%,#ff7a6a 50%,#ff2b2b 60%,rgba(255,40,40,0));box-shadow:0 0 22px rgba(255,40,40,.9)}}
.st.t{{height:4px;opacity:.8}}
#logo{{position:absolute;left:892px;top:34px;width:150px;height:150px;border-radius:50%;background:#fff url('{LOGO.as_uri()}') center/cover;
  border:6px solid #F5C518;box-shadow:0 0 0 3px #B0121F,0 10px 26px rgba(0,0,0,.5);z-index:20}}
.brand{{position:absolute;left:0;top:58px;z-index:20}}
.bp{{position:relative;margin-left:38px;height:104px;display:flex;align-items:center;transform:skewX(-14deg);
  background:linear-gradient(180deg,#E0121E,#A50B16);border:3px solid #fff;box-shadow:0 10px 24px rgba(0,0,0,.45);padding:0 36px 0 30px}}
.bp>span{{transform:skewX(14deg);font-weight:900;font-size:66px;line-height:1;color:#fff;white-space:nowrap;padding-bottom:6px}}
.bp b{{font-family:'CT','NST';font-weight:900;font-style:italic;color:#FFD21F;margin-left:14px;font-size:74px}}
.bp:before{{content:"";position:absolute;left:-40px;top:-3px;width:16px;height:104px;background:#E0121E;border:2px solid #fff}}
.bs{{margin:-6px 0 0 86px;height:66px;display:inline-flex;align-items:center;transform:skewX(-14deg);background:#fff;padding:0 40px;
  box-shadow:0 8px 18px rgba(0,0,0,.35);border-right:12px solid #E0121E}}
.bs span{{transform:skewX(14deg);color:#111;font-weight:800;font-size:40px;white-space:nowrap}}
.pill{{position:absolute;left:34px;top:80px;z-index:20}}
.pl1{{display:flex;align-items:center;gap:12px;height:96px;padding:0 50px 0 26px;transform:skewX(-14deg);background:#fff;
  box-shadow:0 8px 20px rgba(0,0,0,.4);border-right:16px solid #E0121E}}
.pl1>*{{transform:skewX(14deg)}} .pl1 span{{color:#111;font-weight:900;font-size:56px;white-space:nowrap}}
.ph{{position:absolute;overflow:hidden;background:#111;border:5px solid #fff;box-shadow:0 12px 28px rgba(0,0,0,.45)}}
.ph .im{{position:absolute;inset:-3%;background-size:cover;background-repeat:no-repeat}}
.ph.r{{outline:4px solid #E0121E;outline-offset:-1px}}
.tag{{position:absolute;left:44px;z-index:12;height:80px;display:flex;align-items:center;padding:0 46px;transform:skewX(-16deg);
  background:linear-gradient(180deg,#FFE45A 0%,#FFD21F 45%,#F2A900 100%);box-shadow:0 8px 20px rgba(0,0,0,.4)}}
.tag span{{transform:skewX(16deg);color:#111;font-weight:900;font-size:48px;white-space:nowrap}}
.tag:after{{content:"";position:absolute;right:-46px;top:0;width:22px;height:80px;background:#E0121E}}
.ban{{position:absolute;left:-20px;right:-20px;z-index:11;padding:20px 60px 26px;
  background:linear-gradient(180deg,#E3141F 0%,#B30D18 55%,#7A0010 100%);clip-path:polygon(3% 0,100% 0,97% 100%,0 100%);
  box-shadow:0 18px 40px rgba(0,0,0,.5)}}
.ban:before{{content:"";position:absolute;left:0;right:0;top:0;height:5px;background:linear-gradient(90deg,transparent,#FFD21F 20%,#fff 50%,#FFD21F 80%,transparent)}}
.ban:after{{content:"";position:absolute;left:0;right:0;bottom:0;height:5px;background:linear-gradient(90deg,transparent,#FF6B6B 30%,#FFD21F 50%,#FF6B6B 70%,transparent)}}
.hl{{display:block;text-align:center;white-space:nowrap;font-weight:900;line-height:1.13;font-size:98px;-webkit-text-stroke:2px currentColor;
  text-shadow:0 6px 0 rgba(60,0,0,.55),0 10px 24px rgba(0,0,0,.45)}}
.hl.l1{{color:#fff}} .hl.l2{{color:#FFD21F}}
.hl.sp{{text-align:left;font-size:76px;white-space:normal;line-height:1.12}}
.w{{display:inline-block;transform-origin:50% 70%}}
.sw{{position:absolute;top:0;bottom:0;left:0;width:22%;transform:translateX(-160%) skewX(-18deg);
  background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.45) 50%,rgba(255,255,255,0))}}
.sub{{position:absolute;left:30px;right:30px;height:180px;z-index:10;transform:skewX(-14deg);background:linear-gradient(180deg,#fff,#E9ECF1);
  box-shadow:0 12px 26px rgba(0,0,0,.4);border-right:22px solid #E0121E;overflow:hidden}}
.sub .tx{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;transform:skewX(14deg);color:#16213A;font-weight:800;
  font-size:48px;line-height:1.3;text-align:center;opacity:0;padding:0 50px}}
.sub .tx b{{color:#C8102E}}
.card{{position:absolute;z-index:10;background:linear-gradient(180deg,#FFFFFF,#F1F3F7);border-radius:28px;box-shadow:0 16px 36px rgba(0,0,0,.4);
  display:flex;flex-direction:column;padding:10px 26px;overflow:hidden}}
.row{{flex:1 1 0;min-height:0;display:flex;align-items:center;gap:22px;padding:4px 6px;border-bottom:2px solid #DDE2EA;position:relative;overflow:hidden}}
.row:last-child{{border-bottom:0}}
.tile{{flex:0 0 auto;width:118px;height:106px;border-radius:22px;display:flex;align-items:center;justify-content:center;transform:skewX(-8deg);
  box-shadow:0 8px 16px rgba(0,0,0,.25),inset 0 -6px 0 rgba(0,0,0,.18)}}
.tile svg{{transform:skewX(8deg)}}
.rtx{{display:flex;flex-direction:column;gap:2px;min-width:0}}
.rt{{font-weight:900;font-size:46px;line-height:1.15}} .rd{{font-weight:700;font-size:40px;line-height:1.26;color:#1A2233}}
.side .tile{{width:86px;height:80px}} .side .rt{{font-size:40px}} .side .rd{{font-size:36px}}
.rd b{{color:#C8102E;font-weight:900}}
.row .bar{{width:6px;align-self:stretch;margin:14px 0;background:#C8102E;border-radius:4px}}
.tiles{{position:absolute;z-index:10;background:linear-gradient(180deg,#FFFFFF,#F1F3F7);border-radius:28px;box-shadow:0 16px 36px rgba(0,0,0,.4);
  display:grid;grid-template-columns:1fr 1fr;padding:12px 10px}}
.tl{{min-width:0;display:flex;align-items:center;gap:18px;padding:14px 16px;overflow:hidden}}
.tl:nth-child(odd){{border-right:2px solid #D7DCE4}} .tl:nth-child(-n+2){{border-bottom:2px solid #D7DCE4}}
.tl .ti{{flex:0 0 auto;width:92px;height:92px;border-radius:20px;display:flex;align-items:center;justify-content:center}}
.tl .tx2{{display:flex;flex-direction:column;min-width:0}}
.tl .tt{{font-weight:900;font-size:42px;line-height:1.15;color:#C8102E}} .tl .td{{font-weight:700;font-size:36px;line-height:1.24;color:#1A2233}}
.tl .td b{{color:#C8102E}}
.chips{{position:absolute;z-index:10;display:flex;flex-direction:column;gap:10px}}
.chp{{display:flex;align-items:stretch;background:linear-gradient(180deg,#FFFFFF,#EEF1F5);border-radius:18px;box-shadow:0 10px 22px rgba(0,0,0,.35);
  overflow:hidden;min-height:92px}}
.chp .lab{{flex:0 0 auto;width:320px;display:flex;align-items:center;gap:14px;padding:0 20px 0 22px;background:linear-gradient(180deg,#D71920,#93060F);
  clip-path:polygon(0 0,100% 0,90% 100%,0 100%);color:#fff;font-weight:900;font-size:42px;line-height:1.15}}
.chp .txt{{flex:1;display:flex;align-items:center;padding:10px 24px;border-left:5px solid #C8102E;margin:12px 0;font-weight:700;font-size:38px;
  line-height:1.28;color:#1A2233}} .chp .txt b{{color:#C8102E}}
#band{{position:absolute;left:0;top:1560px;width:{W}px;height:290px;overflow:hidden;z-index:1;-webkit-mask:linear-gradient(180deg,transparent 0,#000 40%)}}
#band .im{{position:absolute;inset:-2%;background-size:cover;background-position:50% 64%;filter:{'saturate(.9) brightness(.85)' if not light else 'saturate(.8) brightness(1.05)'}}}
#ftr{{position:absolute;left:0;top:1838px;width:{W}px;height:82px;z-index:15}}
#ftr .bar{{position:absolute;left:70px;right:70px;top:4px;bottom:4px;transform:skewX(-20deg);
  background:linear-gradient(180deg,{'#12245A' if not light else '#B30D18'},{'#0A1640' if not light else '#7A0010'});border-top:3px solid #E0121E;box-shadow:0 -6px 20px rgba(0,0,0,.4)}}
#ftr .in{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:14px;color:#fff}}
#ftr .so{{width:50px;height:50px;border-radius:13px;display:flex;align-items:center;justify-content:center}}
#ftr .h{{font-weight:800;font-size:40px;margin-left:10px;padding-left:24px;border-left:3px solid rgba(255,255,255,.6)}}
#ftr .s1,#ftr .s2{{position:absolute;top:0;width:110px;height:82px;transform:skewX(-20deg);background:#E0121E}} #ftr .s1{{left:0}} #ftr .s2{{right:0}}
#endc{{position:absolute;left:30px;right:30px;z-index:16;opacity:0;display:flex;flex-direction:column;gap:18px}}
#endc .src{{background:linear-gradient(180deg,#FFFFFF,#EEF1F5);border-radius:24px;box-shadow:0 14px 32px rgba(0,0,0,.45);padding:22px 30px 24px;
  border-left:14px solid #E0121E;color:#14213D;display:flex;flex-direction:column;gap:10px}}
#endc .ln{{display:flex;align-items:center;gap:16px;font-weight:800;font-size:40px;line-height:1.25;white-space:nowrap;overflow:hidden}}
#endc .ln .k{{color:#B30D18;font-weight:900}}
#endc .ln.u{{font-family:'CT','NST';font-weight:700;font-size:34px;color:#1446A0}}
#endc .fol{{height:112px;transform:skewX(-14deg);background:linear-gradient(180deg,#FFE45A,#F2B600);box-shadow:0 14px 30px rgba(0,0,0,.5);
  border-right:20px solid #E0121E;display:flex;align-items:center;justify-content:center}}
#endc .fol span{{transform:skewX(14deg);display:flex;align-items:center;gap:14px;color:#111;font-weight:900;font-size:40px;white-space:nowrap}}
@keyframes kb0{{from{{transform:scale(1.03)}}to{{transform:scale(1.13)}}}}
@keyframes kb1{{from{{transform:scale(1.12) translateX(-3%)}}to{{transform:scale(1.12) translateX(3%)}}}}
@keyframes kb2{{from{{transform:scale(1.14)}}to{{transform:scale(1.04)}}}}
@keyframes kb3{{from{{transform:scale(1.12) translateY(2.5%)}}to{{transform:scale(1.12) translateY(-2.5%)}}}}
@keyframes say{{0%{{transform:none}}35%{{transform:translateY(-8px) scale(1.14);text-shadow:0 0 26px rgba(255,230,120,.95),0 6px 0 rgba(60,0,0,.55)}}100%{{transform:none}}}}
@keyframes dim{{from{{opacity:1}}to{{opacity:.78}}}}
@keyframes lit{{from{{opacity:.78}}to{{opacity:1}}}}
@keyframes glw{{0%{{box-shadow:none}}12%{{box-shadow:inset 0 0 0 5px #FFD21F,0 0 26px rgba(255,210,31,.9)}}85%{{box-shadow:inset 0 0 0 5px #FFD21F,0 0 26px rgba(255,210,31,.9)}}100%{{box-shadow:none}}}}
@keyframes tin{{from{{opacity:0;transform:translateX(60px)}}to{{opacity:1;transform:none}}}}
@keyframes tout{{from{{opacity:1}}to{{opacity:0}}}}
@keyframes sweep{{from{{transform:translateX(-160%) skewX(-18deg)}}to{{transform:translateX(560%) skewX(-18deg)}}}}
@keyframes bout{{from{{opacity:1}}to{{opacity:0;transform:translateY(-30px)}}}}
@keyframes ein{{from{{opacity:0;transform:translateY(60px)}}to{{opacity:1;transform:none}}}}
"""


def streaks():
    s = [(-140, 330, 760, ""), (-60, 1290, 600, ""), (720, 980, 640, " t"), (640, 1460, 760, ""), (-200, 1660, 520, " t"), (760, 210, 460, " t")]
    return "".join(f'<i class="st{c}" style="left:{x}px;top:{y}px;width:{w}px"></i>' for x, y, w, c in s)


def photo_div(f, x, y, w, h, i, clip=None, extra=""):
    cp = f"clip-path:{clip};" if clip else ""
    return (f'<div class="ph{extra}" id="ph{i}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{cp}">'
            f'<div class="im" style="background-image:url(\'{Path(f).as_uri()}\');background-position:{face_focus(f)}"></div></div>')


def photos_html(tp, files, hero=560, l2h=540):
    f = lambda i: files[i % len(files)]
    if tp == "L2":
        hh = (l2h - 16) // 2
        return (photo_div(f(0), 18, 262, 720, l2h, 0, "polygon(0 0,100% 0,94% 100%,0 100%)") +
                photo_div(f(1), 730, 262, 332, hh, 1, "polygon(8% 0,100% 0,100% 100%,0 100%)") +
                photo_div(f(2), 704, 262 + hh + 16, 358, hh, 2, "polygon(7% 0,100% 0,100% 100%,0 100%)"), 262 + l2h)
    if tp == "L3":
        return (photo_div(f(0), 18, 262, 700, 560, 0, "polygon(0 0,100% 0,92% 100%,0 100%)") +
                photo_div(f(1), 700, 262, 362, 176, 1, "polygon(9% 0,100% 0,100% 100%,4% 100%)") +
                photo_div(f(2), 680, 454, 382, 176, 2, "polygon(6% 0,100% 0,100% 100%,2% 100%)") +
                photo_div(f(3), 664, 646, 398, 176, 3, "polygon(4% 0,100% 0,100% 100%,0 100%)"), 822)
    if tp == "hero":
        return photo_div(f(0), -6, 262, W + 12, hero, 0), 262 + hero
    if tp == "split":
        return photo_div(f(0), 18, 262, 470, 600, 0, "polygon(0 0,100% 0,88% 100%,0 100%)"), 862
    raise ValueError(tp)


def body_html(cfg, p, files):
    pts = p["points"]
    b = cfg["body"]
    if b == "strap":
        txs = "".join(f'<div class="tx" id="sx{i}"><span>{emph(x)}</span></div>' for i, x in enumerate([p.get("strap") or p["points"][0]["text"]] + [q["text"] for q in pts]))
        return f'<div class="sub" id="cardbox">{txs}</div>'
    if b in ("list", "olist", "side"):
        rows = []
        for i, q in enumerate(pts):
            col = TILE_COLS[i % 4]
            if b == "olist":
                lead = f'<div style="width:96px;display:flex;justify-content:center">{oicon(q["icon"], 84, "#B30D18")}</div><div class="bar"></div>'
                tcol = "#B30D18"
            else:
                lead = f'<div class="tile" style="background:linear-gradient(160deg,{col},{col}cc)">{icon(q["icon"], 58, "#fff")}</div>'
                tcol = col if cfg.get("tilecol") or b != "side" else "#B30D18"
            rows.append(f'<div class="row" id="r{i}">{lead}<div class="rtx"><div class="rt" style="color:{tcol}">{E(q["title"])}</div>'
                        f'<div class="rd">{emph(q["text"])}</div></div></div>')
        if b == "side":
            sh = min(600, 124 * len(pts) + 24)
            ph_h = (sh - 14) // 2
            ph = (photo_div(files[1 % len(files)], 18, 0, 360, ph_h, 5, "polygon(0 0,100% 0,92% 100%,0 100%)", " r") +
                  photo_div(files[2 % len(files)], 18, ph_h + 14, 360, ph_h, 6, "polygon(0 0,92% 0,100% 100%,0 100%)", " r"))
            return ph + f'<div class="card side" id="cardbox" style="left:366px;right:18px;top:0;height:{sh}px;padding:6px 16px">{"".join(rows)}</div>'
        h = min(600, 124 * len(pts) + 24)
        return f'<div class="card" id="cardbox" style="left:30px;right:30px;top:0;height:{h}px">{"".join(rows)}</div>'
    if b == "tiles":
        tl = "".join(f'<div class="tl" id="r{i}"><div class="ti" style="background:{TILE_COLS[i % 4]}">{icon(q["icon"], 56, "#fff")}</div>'
                     f'<div class="tx2"><div class="tt" style="color:{TILE_COLS[i % 4]}">{E(q["title"])}</div><div class="td">{emph(q["text"])}</div></div></div>'
                     for i, q in enumerate(pts[:4]))
        return f'<div class="tiles" id="cardbox" style="left:26px;right:26px;top:0;height:500px">{tl}</div>'
    if b in ("strip", "chips"):
        out, y = "", 0
        if b == "strip":
            xs = [(18, 360), (366, 360), (714, 348)]
            for k, (x, w) in enumerate(xs):
                clip = ["polygon(0 0,100% 0,92% 100%,0 100%)", "polygon(8% 0,100% 0,92% 100%,0 100%)", "polygon(8% 0,100% 0,100% 100%,0 100%)"][k]
                out += photo_div(files[(k + 1) % len(files)], x, y, w, 150, 5 + k, clip)
            y += 162
        ch = "".join(f'<div class="chp" id="r{i}"><div class="lab">{icon(q["icon"], 46, "#fff")}<span>{E(q["title"])}</span></div>'
                     f'<div class="txt"><span>{emph(q["text"])}</span></div></div>' for i, q in enumerate(pts))
        return out + f'<div class="chips" id="cardbox" style="left:26px;right:26px;top:{y}px">{ch}</div>'
    raise ValueError(b)


def page(tid, p, files):
    cfg = TPL[tid]
    light = cfg["bg"] == "light"
    so = (f'<i class="so" style="background:radial-gradient(circle at 30% 107%,#fdf497 0%,#fd5949 45%,#d6249f 60%,#285AEB 90%)">{oicon("brand-instagram", 34, "#fff")}</i>'
          f'<i class="so" style="background:#1877F2;border-radius:50%">{icon("brand-facebook", 30, "#fff")}</i>'
          f'<i class="so" style="background:#FF0000">{icon("brand-youtube", 34, "#fff")}</i>')
    # ONE location label (pill) or the brand block, and ONE category label (the yellow tag)
    hdr = ('<div class="brand"><div class="bp"><span>திருச்சி<b>360</b></span></div><div class="bs"><span>மாவட்ட செய்திகள்</span></div></div>'
           if cfg["hdr"] == "brand" else f'<div class="pill"><div class="pl1">{icon("map-pin", 54, "#E0121E")}<span>{E(p["place"])}</span></div></div>')
    ph, pb = photos_html(cfg["ph"], files, cfg.get("hero", 560), cfg.get("l2h", 540))
    words, k = [], 0
    for li, line in enumerate(p["headline"]):
        ws = []
        for w_ in line.split():
            ws.append(f'<span class="w" id="w{k}">{E(w_)}</span>')
            k += 1
        words.append(f'<span class="hl l{li + 1}{" sp" if cfg["ph"] == "split" else ""}">{" ".join(ws)}</span>')
    if cfg["ph"] == "split":
        hb = (f'<div class="tag" style="left:530px;top:300px"><span>{E(p["chip"])}</span></div>'
              f'<div class="ban" id="ban" style="left:480px;right:-20px;top:390px;padding:28px 40px 34px 64px;clip-path:polygon(7% 0,100% 0,100% 100%,0 100%)">'
              f'{"".join(words)}<i class="sw" id="sw"></i></div>')
        fixed = pb + 26
    else:
        hb = (f'<div class="tag" style="top:{pb + 18}px"><span>{E(p["chip"])}</span></div>'
              f'<div class="ban" id="ban" style="top:{pb + 86}px">{"".join(words)}<i class="sw" id="sw"></i></div>')
        fixed = None
    band = HERE / "library" / "bands" / f"{CAT['categories'].get(p['category'], {}).get('band', 'city')}.jpg"
    if not band.exists():
        band = HERE / "library" / "bands" / "city.jpg"
    src_name, link, date = p.get("source") or "", short_link(p.get("url") or ""), p.get("date") or ""
    endc = ('<div id="endc"><div class="src">'
            + (f'<div class="ln">{oicon("news", 46, "#B30D18")}<span class="k">மூல செய்தி:</span><span>{E(src_name)}</span></div>' if src_name else "")
            + (f'<div class="ln u">{oicon("link", 40, "#1446A0")}<span>{E(link)}</span></div>' if link else "")
            + (f'<div class="ln">{oicon("calendar-event", 46, "#B30D18")}<span class="k">செய்தி நாள்:</span><span>{E(date)}</span></div>' if date else "")
            + f'</div><div class="fol"><span>{oicon("brand-instagram", 52, "#111", 2.4)}@trichy360.official · Follow செய்யுங்கள்</span></div></div>')
    body = body_html(cfg, p, files)
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>{css(light)}</style></head><body>
<div class="dots"></div>{streaks()}
<div id="band"><div class="im" style="background-image:url('{band.as_uri()}')"></div></div>
{ph}
{hdr}<div id="logo"></div>
{hb}
<div id="body" style="position:absolute;left:0;top:{fixed or 0}px;width:{W}px;height:0;z-index:10"{' data-fixed="1"' if fixed else ''}>{body}</div>
{endc}
<div id="ftr"><i class="s1"></i><i class="s2"></i><div class="bar"></div><div class="in">{so}<span class="h">@trichy360.official</span></div></div>
</body></html>"""
    return html, cfg


SETUP = r"""(A) => {
 const q = s => document.querySelector(s), issues = [];
 const ban = q('#ban');
 ban.querySelectorAll('.hl:not(.sp)').forEach(h => { let s = parseFloat(getComputedStyle(h).fontSize), g = 0;
   const maxw = ban.clientWidth - 90;
   while (h.scrollWidth > maxw && s > 50 && g++ < 60) { s -= 2; h.style.fontSize = s + 'px'; } });
 // split panel: at most 3 headline lines in total
 { const sp = [...ban.querySelectorAll('.hl.sp')]; let g = 0;
   const lines = () => sp.reduce((a, h) => a + Math.round(h.offsetHeight / (parseFloat(getComputedStyle(h).fontSize) * 1.12)), 0);
   while (sp.length && lines() > 3 && g++ < 40) sp.forEach(h => h.style.fontSize = (parseFloat(getComputedStyle(h).fontSize) - 2) + 'px');
   if (sp.length && lines() > 3) issues.push('split headline > 3 lines'); }
 const body = q('#body'); if (!body.dataset.fixed) body.style.top = (ban.offsetTop + ban.offsetHeight + 26) + 'px';
 const MIN = 34;      // smallest card text on a phone
 document.querySelectorAll('.sub .tx').forEach(t => { let s = parseFloat(getComputedStyle(t).fontSize), g = 0; const sp = t.firstElementChild;
   while (sp.offsetHeight > t.clientHeight - 20 && s > MIN && g++ < 40) { s -= 1; t.style.fontSize = s + 'px'; }
   if (sp.offsetHeight > t.clientHeight - 10) issues.push('strap text long: ' + t.textContent.slice(0, 30)); });
 document.querySelectorAll('.card .row').forEach(r => { const d = r.querySelector('.rd'), t = r.querySelector('.rt'); let g = 0;
   while ((r.scrollHeight > r.clientHeight + 1 || r.scrollWidth > r.clientWidth + 1) && g++ < 40) {
     const ds = parseFloat(getComputedStyle(d).fontSize), ts = parseFloat(getComputedStyle(t).fontSize);
     if (ds > MIN) d.style.fontSize = (ds - 1) + 'px'; else if (ts > 36) t.style.fontSize = (ts - 1) + 'px'; else break; } });
 // a card that is still too small grows (rows keep >= MIN px text) while it stays above the band/footer; else the reel is not used
 document.querySelectorAll('.card').forEach(c => { let g = 0; const over = () => [...c.querySelectorAll('.row')].some(r => r.scrollHeight > r.clientHeight + 1);
   while (over() && c.getBoundingClientRect().bottom < 1690 && g++ < 40) c.style.height = (c.offsetHeight + 10) + 'px';
   if (over()) issues.push('card text does not fit: ' + c.querySelector('.rt').textContent); });
 document.querySelectorAll('.tiles .tl').forEach(t => { const d = t.querySelector('.td'), tt = t.querySelector('.tt'); let g = 0;
   while ((t.scrollHeight > t.clientHeight + 1 || t.scrollWidth > t.clientWidth + 1) && g++ < 30) {
     const ds = parseFloat(getComputedStyle(d).fontSize), ts = parseFloat(getComputedStyle(tt).fontSize);
     if (ds > MIN) d.style.fontSize = (ds - 1) + 'px'; else if (ts > 36) tt.style.fontSize = (ts - 1) + 'px'; else { issues.push('tile text long: ' + tt.textContent); break; } } });
 document.querySelectorAll('.chp').forEach(c => { const t = c.querySelector('.txt'); let s = parseFloat(getComputedStyle(t).fontSize), g = 0;
   while (t.scrollHeight > c.clientHeight - 4 && s > MIN && g++ < 30) { s -= 1; t.style.fontSize = s + 'px'; } });
 document.querySelectorAll('.chp .lab span').forEach(t => { let s = parseFloat(getComputedStyle(t).fontSize), g = 0;
   while (t.scrollWidth > 220 && s > MIN && g++ < 30) { s -= 1; t.style.fontSize = s + 'px'; } });
 document.querySelectorAll('.tag span, .pl1 span').forEach(t => { let s = parseFloat(getComputedStyle(t).fontSize), g = 0;
   const tag = t.closest('.tag'); const lim = tag && tag.offsetLeft > 400 ? 1020 - tag.offsetLeft - 120 : 640;
   while (t.scrollWidth > lim && s > 30 && g++ < 40) { s -= 1; t.style.fontSize = s + 'px'; } });
 document.querySelectorAll('#endc .ln').forEach(t => { let s = parseFloat(getComputedStyle(t).fontSize), g = 0;
   while (t.scrollWidth > t.clientWidth + 1 && s > 28 && g++ < 30) { s -= 1; t.style.fontSize = s + 'px'; } });
 // smallest text in use (QC)
 let mn = 999; document.querySelectorAll('.rd, .td, .txt, .tx, .rt, .tt').forEach(el => { if (el.offsetHeight) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize)); });
 document.querySelectorAll('.hl, .rd, .rt, .td, .tt, .txt, .tx, .tag span, .pl1 span, #endc .ln').forEach(el => { const r = el.getBoundingClientRect();
   if (r.width && (r.right > 1076 || r.left < 4)) issues.push('outside: ' + el.textContent.slice(0, 24)); });
 const last = [...document.querySelectorAll('#body .card, #body .tiles, #body .chips, #body .sub, #body .ph, .ph')].map(e => e.getBoundingClientRect().bottom);
 const lb = Math.max(...last); if (lb > 1700) issues.push('content too low: ' + Math.round(lb));
 const band = q('#band'), bt = Math.min(1560, Math.max(1180, lb - 80)); band.style.top = bt + 'px'; band.style.height = (1860 - bt) + 'px';
 // end card sits where the body was
 const endc = q('#endc'), bodyTop = body.getBoundingClientRect().top; endc.style.top = Math.min(bodyTop, 1800 - endc.offsetHeight - 30) + 'px';
 // clock
 const set = (el, a) => { if (el) el.style.animation = a; };
 document.querySelectorAll('.ph .im').forEach((im, i) => set(im, `kb${i % 4} ${A.total.toFixed(2)}s linear 0s both`));
 set(q('#band .im'), `kb0 ${A.total.toFixed(2)}s linear 0s both`);
 A.words.forEach((t, i) => set(document.getElementById('w' + i), `say .42s ease-out ${t.toFixed(3)}s none`));
 set(q('#sw'), `sweep 1s cubic-bezier(.4,0,.2,1) ${A.hookEnd.toFixed(3)}s both`);
 // rows: full strength on the cover, lightly dimmed from 0.25 s, lit while read
 A.rows.forEach(([a, b], i) => { const r = document.getElementById('r' + i); if (!r) return;
   r.style.animation = `dim .3s ease-out 0.25s forwards, lit .35s ease-out ${a.toFixed(3)}s forwards, glw ${(b - a).toFixed(3)}s linear ${a.toFixed(3)}s both`; });
 const sx = [...document.querySelectorAll('.sub .tx')];
 sx.forEach((t, i) => { const [a, b] = A.strap[i] || [-1, null];
   t.style.animation = `tin .4s cubic-bezier(.2,.9,.3,1) ${a.toFixed(3)}s both` + (b !== null ? `, tout .3s ease-in ${b.toFixed(3)}s forwards` : ''); });
 set(body, `bout .35s ease-in ${A.end.toFixed(3)}s forwards`);
 set(endc, `ein .45s cubic-bezier(.2,.9,.3,1) ${(A.end + 0.2).toFixed(3)}s both`);
 void document.body.offsetHeight; document.getAnimations().forEach(a => a.pause());
 return {issues, minText: mn}; }"""


def launch(pw):
    try:
        return pw.chromium.launch()
    except Exception:      # noqa: BLE001  (local machines: a Playwright Chromium already in the cache)
        import glob
        hits = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome")))
        return pw.chromium.launch(executable_path=hits[-1])


def pick_template(sid, cat, tid=None):
    if tid:
        return tid
    opts = PREF.get(cat, ["T2", "T4", "T7"])
    return opts[zlib.crc32(sid.encode()) % len(opts)]


def build(p, out_mp4, tid=None, preview_dir=None, sid="story"):
    """p: {category, chip, place, date, source, url, headline[2], strap?, photos[abs paths], points[{title,icon,text,say}]}"""
    from playwright.sync_api import sync_playwright
    tid = pick_template(sid, p["category"], tid or p.get("template"))
    files = [Path(f) for f in p["photos"] if Path(f).exists()] or library(p["category"], 3, sid)
    while len(files) < 4:
        files += library(p["category"], 4 - len(files), sid + str(len(files)))
    html, cfg = page(tid, p, files)
    work = Path(tempfile.mkdtemp(prefix=f"t360_{sid}_"))
    try:
        hook = p.get("hook_say") or (", ".join(p["headline"]) + ".")
        strap = cfg["body"] == "strap" and p.get("strap")
        # first 3 s: the voice reads exactly the on-screen headline from 0.2 s; read faster if needed to finish by ~3 s
        hv = voice(hook, work)
        for r_ in ("+24%", "+34%"):
            if hv[1] <= 2.85:
                break
            hv = voice(hook, work, rate=r_)
        items = ([p["strap"] + "."] if strap else []) + [x["say"] for x in p["points"]] + [OUTRO]
        voices, t = [(0.2, hv[0], hv[1])], 0.2 + hv[1] + 0.45
        for text in items:
            wav, d = voice(text, work)
            voices.append((t, wav, d))
            t += d + 0.5
        total = t - 0.5 + 2.6          # end card stays readable after the follow line
        s0 = [v[0] for v in voices]
        ws = [w for line in p["headline"] for w in line.split()]
        L = [len(w) for w in ws]
        words = [0.2 + hv[1] * sum(L[:i]) / sum(L) * 0.92 for i in range(len(ws))]
        hook_end = 0.2 + hv[1]
        nh = 2 if strap else 1
        npt = len(p["points"])
        rows = [[s0[nh + i] - 0.2, s0[nh + i] + voices[nh + i][2] + 0.15] for i in range(npt)]
        end = s0[-1] - 0.35
        strap_t = []
        if cfg["body"] == "strap":
            st_in = [-1.0] + [s0[nh + i] - 0.25 for i in range(npt)]
            strap_t = [[st_in[i], (st_in[i + 1] - 0.3) if i + 1 < len(st_in) else None] for i in range(len(st_in))]
        A = {"total": round(total + 0.5, 2), "words": words, "hookEnd": hook_end, "rows": rows, "strap": strap_t, "end": end}
        html_f = work / "page.html"
        html_f.write_text(html)
        n = int(round(total * FPS))
        out_mp4 = Path(out_mp4)
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as pw:
            b = launch(pw)
            pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            pg.goto(html_f.as_uri())
            pg.wait_for_function("document.fonts.status === 'loaded'")
            pg.wait_for_timeout(400)
            res = pg.evaluate(SETUP, A)
            seek = lambda tt: pg.evaluate("ms => document.getAnimations().forEach(a => a.currentTime = ms)", tt * 1000)
            seek(0)
            pg.screenshot(path=str(out_mp4.with_name(out_mp4.stem.replace("reel", "cover") + ".jpg")), type="jpeg", quality=92)
            if preview_dir:
                pd = Path(preview_dir)
                pd.mkdir(parents=True, exist_ok=True)
                for name, tt in [("cover", 0), ("3s", 3.0)] + [(f"pt{i + 1}", r[0] + 0.8) for i, r in enumerate(rows)] + [("end", total - 0.4)]:
                    seek(tt)
                    pg.screenshot(path=str(pd / f"{sid}_{tid}_{name}.png"))
                b.close()
                return {"template": tid, **res, "rows": rows, "hook_end": hook_end}
            silent = work / "v.mp4"
            enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                                    "-vf", "scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=full:out_range=tv,format=yuv420p",
                                    "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709",
                                    "-color_trc", "bt709", "-color_range", "tv", "-r", str(FPS), str(silent)], stdin=subprocess.PIPE)
            for k_ in range(n):
                seek(k_ / FPS)
                enc.stdin.write(pg.screenshot(type="jpeg", quality=94))
            enc.stdin.close()
            enc.wait()
            b.close()
        audio = build_audio(voices, [r[0] for r in rows] + [end], total, work)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)], check=True)
        if hook_end > 4.2:
            res["issues"].append(f"headline voice ends at {hook_end:.1f}s (> 4.2 s)")
        if res["minText"] < 34:
            res["issues"].append(f"card text {res['minText']}px (< 34)")
        return {"template": tid, **res, "duration": total, "frames": n, "rows": rows, "hook_end": hook_end, "voice": [hook] + items}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def plan_from_reel(reel_json, spec_json=None):
    """automatic plan for the posting job (no model call): hook = the writer's hl1/hl2, points = the writer's slides matched to the
    narration sentences, photos = the story's own picture when it passes photo_ok(), else the category library"""
    rj = json.loads(Path(reel_json).read_text())
    sp = json.loads(Path(spec_json).read_text()) if spec_json and Path(spec_json).exists() else {}
    strip = lambda t: re.sub(r"<[^>]+>", "", t or "").strip()
    stems = lambda t: {w[:4] for w in re.findall(r"[஀-௿]{4,}", strip(t))}
    body = [x["say"] for x in rj.get("sentences", [])][1:]
    icons = ["map-pin", "news", "users-group", "file-certificate"]
    pts, used = [], set()
    for k, sl in enumerate((sp.get("slides") or [])[:4]):
        lines = [strip(x) for x in sl.get("lines", []) if strip(x)]
        if not lines:
            continue
        best, bs = None, 0
        for j, sent in enumerate(body):
            sc = len(stems(" ".join(lines)) & stems(sent))
            if j not in used and sc > bs:
                best, bs = j, sc
        say = body[best] if best is not None else "। ".join(lines[:2])
        if best is not None:
            used.add(best)
        pts.append({"title": strip(sl.get("title", "")).rstrip("?") or lines[0][:12], "icon": icons[k % 4], "text": lines[0], "say": say})
    if not pts:
        pts = [{"title": "", "icon": "news", "text": strip(x.get("fact") or x["say"])[:60], "say": x["say"]} for x in rj.get("sentences", [])[1:4]]
    hook = [strip(h) for h in rj.get("hook", []) if strip(h)][:2] or [strip(rj.get("mini", ""))]
    cat = category_of((rj.get("cat") or "") + " " + " ".join(hook) + " " + (rj.get("mini") or ""))
    # pictures: the story's own production pictures first (real source photo from realphoto.py, cleaned + checked; then the free
    # production picture, e.g. imagegen.py FLUX), then category library photos rotated by story id + date (no OpenAI anywhere)
    own = [x for x in rj.get("images", []) if Path(x).exists()]
    good = [x for x in own if photo_ok(x)[0]]
    photos = good[:3] + [str(x) for x in library(cat, 4, (rj.get("story") or "x") + (rj.get("date") or ""))]
    date = rj.get("date", "")
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", date)
    if m:
        date = f"{int(m[3])} {TA_MONTHS[int(m[2]) - 1]} {m[1]}"
    return {"category": cat, "chip": rj.get("cat") or CAT["categories"][cat]["ta"], "place": (rj.get("location") or "திருச்சி").split(",")[0][:16],
            "date": date, "source": rj.get("source", ""), "url": rj.get("source_url", ""), "headline": hook, "photos": photos, "points": pts}


if __name__ == "__main__":
    a = sys.argv[1:]
    tid = a[a.index("--tpl") + 1] if "--tpl" in a else None
    prev = a[a.index("--preview") + 1] if "--preview" in a else None
    if a and a[0] == "--from-reel":      # posting job: --from-reel reel.json out.mp4 [slides_spec.json]
        p = plan_from_reel(a[1], a[3] if len(a) > 3 and not a[3].startswith("--") else None)
        r = build(p, a[2], tid=tid, sid=json.loads(Path(a[1]).read_text()).get("story", "story"))
        Path(a[2]).with_suffix(".qc.json").write_text(json.dumps({k: r.get(k) for k in ("template", "issues", "minText", "hook_end", "duration")},
                                                                ensure_ascii=False))
        print(json.dumps({k: r[k] for k in ("template", "issues", "minText")}, ensure_ascii=False))
    elif a and a[0] == "--plan":         # local: --plan plan.json out.mp4 [--preview DIR] [--tpl T3]
        p = json.loads(Path(a[1]).read_text())
        r = build(p, a[2], tid=tid, preview_dir=prev, sid=p.get("id", "story"))
        print(json.dumps(r, ensure_ascii=False, default=str))
