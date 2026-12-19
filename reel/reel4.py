"""திருச்சி 360 — news reel v4 (the design the posting job uses: poster/config.json "reel_design": "v4").
Usage: python3 reel4.py spec.json out.mp4 [page]      (same spec as reel3.py; page = trichy, the only page)

What changed from v3 (why):
- Everything that matters sits inside Instagram's safe zone (y 150-1600, x 48-950): v3 put its logo strip at the very bottom and the caption box
  under the like/share buttons, where Instagram's own caption and buttons cover them.
- No scrolling ticker and no bottom logo bar: they repeated the headline and competed with the captions.
- A short headline stays on screen after the hook, so a viewer who joins late still knows what the story is (watch time is the first ranking signal).
- 5W fact cards (where / when / who / how many / action) with an icon, instead of one yellow sticker: the details people ask for in comments.
- Captions are whole short phrases (never a sentence cut in the middle), large, outlined, the spoken word highlighted, 2 lines max.
- Location pin from frame 1: local news is watched because it is about the viewer's own town.
- Viewer feedback 26 Oct: no top progress line; page logo top-RIGHT (Instagram shows the profile picture on the left); footer logo strip at the
  bottom; the existing follow end card; the reel opens with a one-line story, a short beat, then the full news.
Env PREVIEW_TTS=edge: preview voice from edge-tts (no local Tamil voice model needed); the posting job keeps tts.py.
Coimbatore 360: FREE voice only (Valluvar, edge-tts; AI4Bharat if it fails - never Google), and ONE picture per story: every camera
shot uses the same picture with its own move (zoom in / zoom out / pan / tilt / a different part of the picture), cross-dissolved.
"""
import json, sys, os, re, subprocess, html, math
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reel as R
import reel3 as V3
import clock360      # owner 20 Nov: the 360 clock branding layer over every news reel (never fails the reel)
import live360      # owner 28 Nov: design A + improvements - pictures take turns, BREAKING tag, place card (never fails the reel)
import reader360      # owner 28 Nov: the NEWS360-TN news reader in a round window, mouth moving with the voice (never fails the reel)
import source360      # owner 14 Dec: the small "செய்தி: <paper>" line under the date (poster/config.json reel_source)
from digits import to_digits

def E(s):
    """on-screen text: drop the <b>..</b> marks the writer puts for the carousel (27 Oct: '<b>90,703</b>' showed in a reel)"""
    return html.escape(re.sub(r"</?[a-zA-Z][^>]*>", "", str(s)))

W, H, FPS = 1080, 1920, 30

CSS = R.ff("CT", "catamaran", [700, 800, 900]) + R.ff("NST", "noto-sans-tamil", [600, 700, 800]) + R.ff("BT", "baloo-thambi-2", [800]) + """
:root{--acc:#E3151B;--navy:#071433;--yellow:#FFD233}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:#000}
body{font-family:'NST','CT',sans-serif;color:#fff;position:relative}
.ic{width:1em;height:1em;display:block}
#stage{position:absolute;inset:0;overflow:hidden}
.pic{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;opacity:0;will-change:transform,filter}
#shade{position:absolute;inset:0;z-index:5;background:linear-gradient(180deg,rgba(3,8,22,.80) 0%,rgba(3,8,22,.35) 18%,rgba(3,8,22,0) 34%,rgba(3,8,22,0) 50%,rgba(3,8,22,.30) 62%,rgba(3,8,22,.66) 78%,rgba(3,8,22,.88) 100%)}
#flash{position:absolute;inset:0;z-index:7;background:#fff;opacity:0}
/* top: story-style progress segments (one per sentence) */
/* header */
#hdr{position:absolute;left:48px;top:150px;z-index:30;display:flex;align-items:center;gap:22px}
#plogo{position:absolute;right:48px;top:140px;width:128px;height:128px;border-radius:50%;border:4px solid #fff;z-index:30;box-shadow:0 8px 24px rgba(0,0,0,.5)}
#foot{position:absolute;left:44px;bottom:28px;width:300px;height:auto;z-index:35;pointer-events:none;opacity:.92}
#hdr .nm{font:800 50px/1.05 'BT','NST';text-shadow:0 3px 12px rgba(0,0,0,.7)}
#hdr .sub{display:flex;align-items:center;gap:12px;margin-top:6px;font:700 30px 'NST','CT';color:#E8ECF5;text-shadow:0 2px 8px rgba(0,0,0,.8)}
#hdr .tag{background:var(--acc);color:#fff;padding:4px 16px 0;border-radius:8px;font:800 28px 'NST','CT'}
/* location pin (frame 1) */
#pin{position:absolute;left:48px;top:300px;z-index:30;display:flex;align-items:center;gap:14px;max-width:880px;background:rgba(255,255,255,.96);color:var(--navy);
  padding:12px 28px 8px 18px;border-radius:999px;font:800 40px/1.2 'NST','CT';box-shadow:0 10px 30px rgba(0,0,0,.45)}
#pin .ic{font-size:40px;color:var(--acc);flex:none;margin-top:-4px}
#pin span{display:block;white-space:normal;overflow-wrap:break-word;max-width:800px;line-height:1.25}
/* hook (first seconds) */
#hook{position:absolute;left:48px;right:48px;top:560px;z-index:22;text-align:left;opacity:0}
#hook .h1{font:900 104px/1.1 'CT','NST';color:#fff;-webkit-text-stroke:14px #000;paint-order:stroke fill;text-shadow:0 10px 30px rgba(0,0,0,.5)}
#hook .h2{display:inline-block;margin-top:22px;font:900 84px/1.15 'CT','NST';color:var(--navy);background:var(--yellow);padding:10px 26px 0;border-radius:14px;box-shadow:0 12px 34px rgba(0,0,0,.45)}
/* owner 14 Dec: a power cut's small box of the substations under the time (on screen only) */
#hook .h3w{margin-top:18px}
#hook .h3{display:inline-block;max-width:100%;font:800 40px/1.3 'NST','CT';color:#fff;background:rgba(8,18,40,.86);padding:10px 22px 6px;border-radius:12px;border:3px solid var(--yellow);box-shadow:0 10px 28px rgba(0,0,0,.45)}
/* persistent mini headline after the hook */
#mini{position:absolute;left:48px;right:130px;top:410px;z-index:22;opacity:0;font:800 46px/1.28 'NST','CT';color:#fff;
  border-left:10px solid var(--yellow);padding:4px 0 0 22px;text-shadow:0 3px 14px rgba(0,0,0,.85)}
/* 5W fact cards */
.card{position:absolute;left:48px;top:640px;width:820px;z-index:23;opacity:0;display:flex;align-items:stretch;background:#fff;border-radius:26px;
  box-shadow:0 18px 50px rgba(0,0,0,.5);overflow:hidden}
.card .ico{flex:none;width:150px;display:flex;align-items:center;justify-content:center;background:var(--acc);color:#fff;font-size:72px}
.card .tx{padding:22px 30px 16px;display:flex;flex-direction:column;justify-content:center;gap:4px;min-width:0;flex:1 1 auto}
.card .lb{font:800 30px 'NST','CT';color:var(--acc);letter-spacing:.5px}
.card .vl{font:800 52px/1.25 'NST','CT';color:var(--navy);overflow-wrap:break-word;word-break:normal}
/* captions: whole phrases, outlined, in the safe zone above Instagram's caption */
#cap{position:absolute;left:56px;right:140px;top:1190px;height:330px;z-index:25}
.ph{position:absolute;left:0;right:0;bottom:0;text-align:left;font:800 70px/1.3 'CT','NST';color:#fff;opacity:0;-webkit-text-stroke:12px #000;paint-order:stroke fill;text-shadow:0 6px 18px rgba(0,0,0,.6)}
.ph span{display:inline-block;transform-origin:50% 70%;margin-right:.32em}      /* owner 27 Nov: .22em ran Tamil words together */
.ph span.on{color:var(--yellow)}
/* full-details summary (last news sentence): every key fact in one place - people pause on it or screenshot it */
#sum{position:absolute;left:48px;right:48px;top:540px;z-index:24;opacity:0;background:rgba(255,255,255,.97);border-radius:30px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.55)}
#sum .st{background:var(--acc);color:#fff;font:900 46px 'CT','NST';padding:18px 34px 10px;display:flex;align-items:center;gap:16px}
#sum .st .ic{font-size:42px;margin-top:-6px}
#sum .row{display:flex;align-items:center;gap:22px;padding:14px 30px 8px;border-top:2px solid #E6E9F0;opacity:0}
#sum .row .ic{flex:none;font-size:42px;color:var(--acc);margin-top:-6px}
#sum .row .l{flex:none;width:200px;font:800 30px/1.2 'NST','CT';color:#6B7280;overflow:hidden}
#sum .row .v{font:800 38px/1.3 'NST','CT';color:var(--navy)}
/* end card */
#end{position:absolute;inset:0;z-index:40;opacity:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;text-align:center;
  padding:0 70px 260px;background:rgba(3,8,22,.62)}
#end img{width:250px;height:250px;border-radius:50%;border:6px solid #fff;box-shadow:0 14px 50px rgba(0,0,0,.6)}
#end .e1{font:900 76px/1.25 'CT','NST'}
#end .e2{background:var(--red,#E3151B);font:900 56px 'CT','NST';padding:16px 46px 8px;border-radius:999px}
#end .e4{font:800 44px 'NST','CT';color:#fff;background:rgba(0,0,0,.35);padding:12px 30px 6px;border-radius:16px}
#end .e3{font:800 50px 'CT','NST';color:var(--yellow)}
#end .e5{font:700 36px 'NST','CT';color:#fff;background:rgba(0,0,0,.45);padding:10px 26px 4px;border-radius:14px}      /* owner 11 Nov: news source */
#hdr .src{font:800 28px 'NST','CT';color:#fff;background:rgba(255,255,255,.18);padding:4px 12px 0;border-radius:8px;white-space:nowrap;max-width:820px;overflow:hidden;text-overflow:ellipsis}
#hdr .sub{flex-wrap:nowrap}
#hdr .sub .dt,#hdr .src{display:inline-flex;align-items:center;gap:8px}      /* owner 20 Nov: 📅 date, then 📰 Source: paper on its own line */
#hdr .src{margin-top:8px}
#hdr .sub .ic,#hdr .src .ic{width:.9em;height:.9em;color:#FFD233;fill:#FFD233;flex:none;display:block}
#end .send{display:flex;align-items:center;gap:24px;background:#fff;color:var(--navy);padding:22px 40px 16px;border-radius:28px;font:900 58px/1.2 'CT','NST';box-shadow:0 14px 40px rgba(0,0,0,.5)}
#end .send .ic{font-size:64px;color:var(--acc);flex:none;margin-top:-6px}
#end .fol{display:flex;align-items:center;gap:18px;background:var(--acc);font:900 52px 'CT','NST';padding:16px 44px 10px;border-radius:999px}
#end .fol .ic{font-size:46px;margin-top:-6px}
#end .pl{font:800 44px 'NST','CT';color:var(--yellow)}
"""

STYLES = {"A": ""}      # owner 18 Dec: only the live design A; the unused designs (B, C, P, colour looks, news themes) were removed


# ==== owner 18 Dec: four new news templates (samples for the owner's approval) - same voice, timing and facts as A; layout, font and
# colours differ. TV = broadcast lower third, PAPER = light newspaper panel, GLASS = centred frosted glass, SPLIT = diagonal colour block.
def _tpl_fonts():
    out = []
    av = R.NM / "@fontsource-variable" / "anek-tamil" / "files"      # condensed news cut (font-stretch 75 %)
    for sub, rng in (("tamil", ""), ("latin", "unicode-range:U+0000-00FF,U+2022,U+2013,U+2014;")):
        f = av / f"anek-tamil-{sub}-standard-normal.woff2"
        if f.exists():
            out.append(f"@font-face{{font-family:'AT';font-weight:100 800;font-stretch:75% 125%;src:url('file://{f}') format('woff2-variations');{rng}}}")
    mm = HERE_REEL / "assets" / "fonts" / "MuktaMalar-ExtraBold.ttf"      # SIL OFL (reel/assets/fonts/OFL.txt)
    if mm.exists():
        out.append(f"@font-face{{font-family:'MM';font-weight:800;src:url('file://{mm}') format('truetype')}}")
    return "\n".join(out) + R.ff("NSR", "noto-serif-tamil", [700, 800])


HERE_REEL = Path(__file__).resolve().parent
_TF = _tpl_fonts()
STYLES["TV"] = _TF + """
body{--h1max:250;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,.12) 16%,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 62%,rgba(0,0,0,.25) 82%,rgba(0,0,0,.45) 100%)}
#hdr{background:none;padding:4px 0 4px 16px;border-left:10px solid #D7191F}
#hdr .nm,#hdr .sub{text-shadow:0 2px 6px rgba(0,0,0,.95),0 0 18px rgba(0,0,0,.6)}
#hdr .nm{font:800 50px/1.05 'AT','NST';font-stretch:85%}
#pin{background:#D7191F;color:#fff;border-radius:0;font:800 40px/1.2 'AT','NST'}#pin .ic{color:#FFD233}
#hook{top:720px;left:0;right:0}
#hook .h1{display:inline;font:800 96px/1.3 'AT','NST';font-stretch:80%;-webkit-text-stroke:0;text-shadow:none;color:#fff;background:#D7191F;
  padding:8px 48px 0;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#hook .h2{display:block;width:fit-content;margin:26px 0 0;font:800 72px/1.2 'AT','NST';font-stretch:85%;background:#0A0A0A;color:#FFD233;border-radius:0;
  padding:12px 48px 2px;border-left:16px solid #FFD233}
#mini{left:48px;right:130px;top:405px;background:none;border-left:12px solid #D7191F;padding:6px 0 0 22px;text-shadow:0 3px 10px rgba(0,0,0,.95),0 0 22px rgba(0,0,0,.7);font:800 44px/1.3 'AT','NST';
  font-stretch:90%}
.card{border-radius:0 14px 14px 0;background:rgba(10,10,10,.62);border-top:6px solid #D7191F}.card .ico{background:#D7191F}
.card .lb{color:#FFD233;font-family:'AT','NST'}.card .vl{color:#fff;font-family:'AT','NST';font-stretch:90%}
#cap{left:48px;right:48px;top:1180px;height:340px}
.ph{text-align:center;-webkit-text-stroke:0;text-shadow:none;font:800 66px/1.3 'AT','NST';font-stretch:88%;background:rgba(10,10,10,.55);
  padding:14px 40px 4px;border-bottom:8px solid #D7191F;border-radius:14px 14px 0 0}
.ph span.on{color:#FFD233}
#sum{border-radius:0 0 16px 16px;background:rgba(10,10,10,.68);border-top:8px solid #D7191F}#sum .st{background:#D7191F}#sum .row{border-top-color:#222}
#sum .row .l{color:#9CA3AF}#sum .row .v{color:#fff}#sum .row .ic{color:#FFD233}
#end{background:rgba(0,0,0,.6)}#end .send{border-radius:0}#end .fol{border-radius:0}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# TOPBAR: the headline across the top in full-width red / yellow bars, captions on yellow boxes (black text)
STYLES["TOPBAR"] = _TF + """
body{--h1max:250;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,.1) 16%,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 70%,rgba(0,0,0,.35) 100%)}
#hdr .nm,#hdr .sub{text-shadow:0 2px 6px rgba(0,0,0,.95)}
#pin{background:#0A0A0A;color:#fff;border-radius:0;border-left:10px solid #FFD233}#pin .ic{color:#FFD233}
#hook{top:400px;left:0;right:0}
#hook .h1{display:block;font:900 90px/1.2 'CT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:#D7191F;padding:22px 48px 8px}
#hook .h2{display:block;margin:0;border-radius:0;background:#FFD233;color:#0A0A0A;font:900 64px/1.2 'CT','NST';padding:14px 48px 4px;box-shadow:none}
#mini{left:0;right:0;top:400px;background:#D7191F;border-left:0;padding:16px 48px 8px;text-shadow:none}
.card{border-radius:0;background:#fff;border-bottom:8px solid #FFD233}.card .ico{background:#0A0A0A;color:#FFD233}.card .lb{color:#D7191F}.card .vl{color:#0A0A0A}
#cap{left:48px;right:48px}
.ph{text-align:center;-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:#FFD233;padding:16px 30px 6px;font-size:62px;box-shadow:0 10px 30px rgba(0,0,0,.35)}
.ph span.on{color:#D7191F}
#sum{border-radius:0;border-top:10px solid #FFD233}#sum .st{background:#D7191F}#sum .row .ic{color:#D7191F}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# SPLIT: picture on top, black slanted block below (red stripe)
STYLES["SPLIT"] = _TF + """
body{--h1max:200;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1060px;bottom:0;z-index:6;background:linear-gradient(160deg,#161616,#050505);
  clip-path:polygon(0 70px,100% 0,100% 100%,0 100%)}
#stage::before{content:"";position:absolute;left:0;right:0;top:1048px;height:90px;z-index:7;background:#D7191F;clip-path:polygon(0 84px,100% 14px,100% 0,0 70px)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FFD233;color:#0A0A0A;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#hook{top:1140px}
#hook .h1{font:800 78px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff}
#hook .h2{background:#FFD233;color:#0A0A0A;font:800 60px/1.2 'BT','NST';border-radius:0;clip-path:polygon(0 0,100% 0,96% 100%,0 100%);padding:10px 50px 0 26px}
#mini{top:400px;background:#D7191F;border-left:10px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px;background:#fff}.card .ico{background:#D7191F}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{top:1420px;height:200px}
.ph{-webkit-text-stroke:0;text-shadow:none;font:800 58px/1.3 'BT','NST';color:#fff}
.ph span.on{color:#FFD233}
#sum{background:#fff}#sum .st{background:#D7191F;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}
#end{background:rgba(5,5,5,.82)}#end .fol{background:#D7191F}#end .pl,#end .e3{color:#FFD233}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# FULL: SPLIT colours (red/yellow/black/white) over the full picture - owner 18 Dec
STYLES["FULL"] = _TF + """
body{--h1max:200;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 52%,rgba(0,0,0,.55) 68%,rgba(0,0,0,.82) 100%)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FFD233;color:#0A0A0A;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#hook{top:1080px}
#hook .h1{font:800 78px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:0 4px 14px rgba(0,0,0,.9);color:#fff}
#hook .h2{background:#FFD233;color:#0A0A0A;font:800 60px/1.2 'BT','NST';border-radius:0;clip-path:polygon(0 0,100% 0,96% 100%,0 100%);padding:10px 50px 0 26px}
#mini{top:400px;background:#D7191F;border-left:10px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px;background:#fff}.card .ico{background:#D7191F}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{top:1420px;height:200px}
.ph{-webkit-text-stroke:0;text-shadow:0 3px 12px rgba(0,0,0,.95),0 0 24px rgba(0,0,0,.6);font:800 58px/1.3 'BT','NST';color:#fff}
.ph span.on{color:#FFD233}
#sum{background:#fff}#sum .st{background:#D7191F;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}
#end{background:rgba(5,5,5,.82)}#end .fol{background:#D7191F}#end .pl,#end .e3{color:#FFD233}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# TVG: TV layout in green / orange
STYLES["TVG"] = _TF + """
body{--h1max:250;--acc:#FF7A00 !important;--yellow:#FF7A00;--navy:#0B3D38}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,.12) 16%,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 62%,rgba(0,0,0,.25) 82%,rgba(0,0,0,.45) 100%)}
#hdr{background:none;padding:4px 0 4px 16px;border-left:10px solid #0F766E}
#hdr .nm,#hdr .sub{text-shadow:0 2px 6px rgba(0,0,0,.95),0 0 18px rgba(0,0,0,.6)}
#hdr .nm{font:800 50px/1.05 'AT','NST';font-stretch:85%}
#pin{background:#0F766E;color:#fff;border-radius:0;font:800 40px/1.2 'AT','NST'}#pin .ic{color:#FF7A00}
#hook{top:720px;left:0;right:0}
#hook .h1{display:inline;font:800 96px/1.3 'AT','NST';font-stretch:80%;-webkit-text-stroke:0;text-shadow:none;color:#fff;background:#0F766E;
  padding:8px 48px 0;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#hook .h2{display:block;width:fit-content;margin:26px 0 0;font:800 72px/1.2 'AT','NST';font-stretch:85%;background:#0B3D38;color:#FF7A00;border-radius:0;
  padding:12px 48px 2px;border-left:16px solid #FF7A00}
#mini{left:48px;right:130px;top:405px;background:none;border-left:12px solid #0F766E;padding:6px 0 0 22px;text-shadow:0 3px 10px rgba(0,0,0,.95),0 0 22px rgba(0,0,0,.7);font:800 44px/1.3 'AT','NST';
  font-stretch:90%}
.card{border-radius:0 14px 14px 0;background:rgba(8,48,44,.62);border-top:6px solid #0F766E}.card .ico{background:#0F766E}
.card .lb{color:#FF7A00;font-family:'AT','NST'}.card .vl{color:#fff;font-family:'AT','NST';font-stretch:90%}
#cap{left:48px;right:48px;top:1180px;height:340px}
.ph{text-align:center;-webkit-text-stroke:0;text-shadow:none;font:800 66px/1.3 'AT','NST';font-stretch:88%;background:rgba(8,48,44,.55);
  padding:14px 40px 4px;border-bottom:8px solid #0F766E;border-radius:14px 14px 0 0}
.ph span.on{color:#FF7A00}
#sum{border-radius:0 0 16px 16px;background:rgba(8,48,44,.68);border-top:8px solid #0F766E}#sum .st{background:#0F766E}#sum .row{border-top-color:#222}
#sum .row .l{color:#9CA3AF}#sum .row .v{color:#fff}#sum .row .ic{color:#FF7A00}
#end{background:rgba(0,0,0,.6)}#end .send{border-radius:0}#end .fol{border-radius:0}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# SPLITG: picture on top, green slanted block below (orange stripe)
STYLES["SPLITG"] = _TF + """
body{--h1max:200;--acc:#FF7A00 !important;--yellow:#FFB020;--navy:#0B3D38}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.7) 0%,rgba(0,0,0,.2) 18%,rgba(0,0,0,0) 34%)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1060px;bottom:0;z-index:6;background:linear-gradient(160deg,#0F766E,#0B4F4A);
  clip-path:polygon(0 70px,100% 0,100% 100%,0 100%)}
#stage::before{content:"";position:absolute;left:0;right:0;top:1048px;height:90px;z-index:7;background:#FF7A00;clip-path:polygon(0 84px,100% 14px,100% 0,0 70px)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FF7A00;color:#fff;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#fff}
#hook{top:1140px}
#hook .h1{font:800 78px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:0 4px 0 rgba(0,0,0,.25)}
#hook .h2{background:#FF7A00;color:#fff;font:800 60px/1.2 'BT','NST';border-radius:0;clip-path:polygon(0 0,100% 0,96% 100%,0 100%);padding:10px 50px 0 26px}
#mini{top:400px;background:#0F766E;border-left:10px solid #FF7A00;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px}.card .ico{background:linear-gradient(180deg,#FF7A00,#E85D00)}.card .lb{color:#0F766E;font-family:'BT','NST'}.card .vl{color:#0B3D38}
#cap{top:1420px;height:200px}
.ph{-webkit-text-stroke:0;text-shadow:0 3px 0 rgba(0,0,0,.3);font:800 58px/1.3 'BT','NST'}
.ph span.on{color:#FFB020}
#sum .st{background:#0F766E;font-family:'BT','NST'}#sum .row .ic{color:#FF7A00}
#end{background:rgba(11,61,56,.82)}#end .fol{background:#FF7A00}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
STYLES["FULLG"] = _TF + """
body{--h1max:200;--acc:#FF7A00 !important;--yellow:#FFB020;--navy:#0B3D38}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 52%,rgba(11,61,56,.55) 68%,rgba(8,48,44,.85) 100%)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FF7A00;color:#fff;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#fff}
#hook{top:1080px}
#hook .h1{font:800 78px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:0 4px 14px rgba(0,0,0,.9);color:#fff}
#hook .h2{background:#FF7A00;color:#fff;font:800 60px/1.2 'BT','NST';border-radius:0;clip-path:polygon(0 0,100% 0,96% 100%,0 100%);padding:10px 50px 0 26px}
#mini{top:400px;background:#0F766E;border-left:10px solid #FF7A00;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px}.card .ico{background:linear-gradient(180deg,#FF7A00,#E85D00)}.card .lb{color:#0F766E;font-family:'BT','NST'}.card .vl{color:#0B3D38}
#cap{top:1420px;height:200px}
.ph{-webkit-text-stroke:0;text-shadow:0 3px 12px rgba(0,0,0,.95),0 0 24px rgba(0,0,0,.6);color:#fff;font:800 58px/1.3 'BT','NST'}
.ph span.on{color:#FFB020}
#sum .st{background:#0F766E;font-family:'BT','NST'}#sum .row .ic{color:#FF7A00}
#end{background:rgba(11,61,56,.82)}#end .fol{background:#FF7A00}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
_GUARD = '#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}\n'

# BRK: TV "lower third" - white headline bar with a red block, "முக்கியச் செய்தி" tag (owner 19 Dec sample)
STYLES["BRK"] = _TF + """
body{--h1max:190;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.12) 16%,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 58%,rgba(0,0,0,.3) 78%,rgba(0,0,0,.5) 100%)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#fff;color:#0A0A0A;border-radius:0;border-left:10px solid #D7191F;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#hook{top:960px;left:0;right:70px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#D7191F;color:#fff;font:800 40px/1.2 'BT','NST';padding:10px 26px 2px 48px}
#hook .h1{display:block;font:800 72px/1.22 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:#fff;
  padding:16px 34px 6px 24px;border-left:24px solid #D7191F;box-shadow:0 14px 34px rgba(0,0,0,.35)}
#hook .h2{display:inline-block;margin:0;border-radius:0;background:#0A0A0A;color:#FFD233;font:800 52px/1.2 'BT','NST';padding:12px 34px 2px 48px;box-shadow:none}
#mini{top:400px;background:#fff;color:#0A0A0A;border-left:12px solid #D7191F;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
.card{border-radius:0;background:#fff;border-left:0}.card .ico{background:#D7191F}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:0;right:0;top:1330px;height:300px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 58px/1.3 'BT','NST';color:#fff;background:rgba(10,10,10,.82);
  border-left:24px solid #D7191F;padding:14px 48px 4px 30px;margin-right:70px}
.ph span.on{color:#FFD233}
#sum{border-radius:0;background:#fff;border-top:10px solid #D7191F}#sum .st{background:#0A0A0A;color:#FFD233;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}
#end{background:rgba(5,5,5,.82)}#end .fol{background:#D7191F;border-radius:0}
""" + _GUARD

# BRK2: BRK in red / yellow / white only - black is used only for letters, never as a background (owner 19 Dec sample)
STYLES["BRK2"] = _TF + """
body{--h1max:190;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#hdr{background:#fff;padding:10px 24px 8px 18px;border-left:10px solid #D7191F;box-shadow:0 8px 24px rgba(0,0,0,.18)}
#hdr .nm{font:800 50px/1.05 'BT','NST';color:#0A0A0A;text-shadow:none}
#hdr .sub{color:#0A0A0A;text-shadow:none}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:#fff;color:#0A0A0A;border-radius:0;border-left:10px solid #D7191F;font:800 40px/1.2 'BT','NST';box-shadow:0 8px 24px rgba(0,0,0,.18)}#pin .ic{color:#D7191F}
#hook{top:960px;left:0;right:70px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#D7191F;color:#fff;font:800 40px/1.2 'BT','NST';padding:10px 26px 2px 48px}
#hook .h1{display:block;font:800 72px/1.22 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:#fff;
  padding:16px 34px 6px 24px;border-left:24px solid #D7191F;box-shadow:0 14px 34px rgba(0,0,0,.25)}
#hook .h2{display:inline-block;margin:0;border-radius:0;background:#FFD233;color:#0A0A0A;font:800 52px/1.2 'BT','NST';padding:12px 34px 2px 48px;box-shadow:none}
#mini{top:420px;background:#fff;color:#0A0A0A;border-left:12px solid #D7191F;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST';box-shadow:0 8px 24px rgba(0,0,0,.18)}
.card{border-radius:0;background:#fff;border-bottom:8px solid #FFD233}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:0;right:0;top:1330px;height:300px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 58px/1.3 'BT','NST';color:#0A0A0A;background:#fff;
  border-left:24px solid #D7191F;border-bottom:8px solid #FFD233;padding:14px 48px 4px 30px;margin-right:70px;box-shadow:0 14px 34px rgba(0,0,0,.25)}
.ph span.on{color:#D7191F}
#sum{border-radius:0;background:#fff;border-top:10px solid #D7191F}#sum .st{background:#FFD233;color:#0A0A0A;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:rgba(215,25,31,.92)}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
""" + _GUARD
# BRK3: BRK2 after review - one white header box holding the place, red small headline, yellow captions, red edges on white boxes (owner 19 Dec sample)
STYLES["BRK3"] = _TF + """
body{--h1max:190;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#hdr{left:48px;right:210px;background:#fff;padding:10px 24px 74px 18px;border-left:10px solid #D7191F;border-bottom:6px solid #D7191F;box-shadow:0 8px 24px rgba(0,0,0,.18)}
#hdr .nm{font:800 50px/1.05 'BT','NST';color:#0A0A0A;text-shadow:none}
#hdr .sub{color:#0A0A0A;text-shadow:none}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:300px;left:76px;max-width:760px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 38px/1.2 'BT','NST';z-index:31}#pin .ic{color:#D7191F}
#hook{top:960px;left:0;right:70px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#D7191F;color:#fff;font:800 40px/1.2 'BT','NST';padding:10px 26px 2px 48px}
#hook .h1{display:block;font:800 72px/1.22 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:#fff;
  padding:16px 34px 6px 24px;border-left:24px solid #D7191F;border-bottom:6px solid #D7191F;box-shadow:0 14px 34px rgba(0,0,0,.25)}
#hook .h2{display:inline-block;margin:0;border-radius:0;background:#FFD233;color:#0A0A0A;font:800 52px/1.2 'BT','NST';padding:12px 34px 2px 48px;box-shadow:none}
#mini{top:420px;background:#D7191F;color:#fff;border-left:12px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST';box-shadow:0 8px 24px rgba(0,0,0,.18)}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:0;right:0;top:1330px;height:300px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 58px/1.3 'BT','NST';color:#0A0A0A;background:#FFD233;
  border-left:24px solid #D7191F;border-bottom:6px solid #D7191F;padding:14px 48px 4px 30px;margin-right:70px;box-shadow:0 14px 34px rgba(0,0,0,.25)}
.ph span.on{color:#D7191F}
#sum{border-radius:0;background:#fff;border-top:0;border-bottom:6px solid #D7191F}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:rgba(215,25,31,.92)}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
""" + _GUARD

# HF: white header band on top (page, date, place, small headline), picture in the middle, white footer band below
# (headline, then the captions) - red / yellow / white, black only for letters (owner 19 Dec sample)
STYLES["HF"] = _TF + """
body{--h1max:170;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:540px;z-index:6;background:#fff;border-bottom:10px solid #D7191F;box-shadow:0 10px 30px rgba(0,0,0,.18)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1300px;bottom:0;z-index:6;background:#fff;border-top:10px solid #D7191F;box-shadow:0 -10px 30px rgba(0,0,0,.18)}
#hdr .nm{font:800 54px/1.05 'BT','NST';color:#0A0A0A;text-shadow:none}
#hdr .sub{color:#0A0A0A;text-shadow:none}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#mini{top:395px;left:48px;right:48px;background:#D7191F;color:#fff;border-left:12px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
#hook{top:1322px;left:0;right:0}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#D7191F;color:#fff;font:800 38px/1.2 'BT','NST';padding:10px 26px 2px 48px}
#hook .h1{display:block;font:800 64px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:none;padding:10px 48px 0}
#hook .h2{display:inline-block;margin:6px 0 0 48px;border-radius:0;background:#FFD233;color:#0A0A0A;font:800 48px/1.2 'BT','NST';padding:10px 26px 2px;box-shadow:none;border-left:10px solid #D7191F}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:48px;right:48px;top:1350px;height:280px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 62px/1.3 'BT','NST';color:#0A0A0A;background:none;padding:0;box-shadow:none}
.ph span.on{color:#fff;background:#D7191F;padding:0 10px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#sum{top:580px}#sum{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:rgba(215,25,31,.92)}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
body::after{content:"";position:fixed;inset:16px;z-index:45;border:6px solid #D7191F;pointer-events:none}
body::before{content:"";position:fixed;inset:6px;z-index:46;pointer-events:none;background:
  linear-gradient(#FFD233,#FFD233) left top/130px 16px no-repeat,linear-gradient(#FFD233,#FFD233) left top/16px 130px no-repeat,
  linear-gradient(#FFD233,#FFD233) right top/130px 16px no-repeat,linear-gradient(#FFD233,#FFD233) right top/16px 130px no-repeat,
  linear-gradient(#FFD233,#FFD233) left bottom/130px 16px no-repeat,linear-gradient(#FFD233,#FFD233) left bottom/16px 130px no-repeat,
  linear-gradient(#FFD233,#FFD233) right bottom/130px 16px no-repeat,linear-gradient(#FFD233,#FFD233) right bottom/16px 130px no-repeat}
"""
# HF2: HF with a thinner header band - the small headline sits on the picture's top edge, the picture gets more room (owner 19 Dec sample)
STYLES["HF2"] = _TF + """
body{--h1max:150;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:392px;z-index:6;background:#fff;border-bottom:10px solid #D7191F;box-shadow:0 10px 30px rgba(0,0,0,.18)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1322px;bottom:0;z-index:6;background:#fff;border-top:10px solid #D7191F;box-shadow:0 -10px 30px rgba(0,0,0,.18)}
#hdr .nm{font:800 54px/1.05 'BT','NST';color:#0A0A0A;text-shadow:none}
#hdr .sub{color:#0A0A0A;text-shadow:none}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#mini{top:412px;left:48px;right:48px;box-shadow:0 10px 26px rgba(0,0,0,.3);background:#D7191F;color:#fff;border-left:12px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
#hook{top:1342px;left:0;right:0}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#D7191F;color:#fff;font:800 38px/1.2 'BT','NST';padding:10px 26px 2px 48px}
#hook .h1{display:block;font:800 60px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:none;padding:10px 48px 0}
#hook .h2{display:inline-block;margin:6px 0 0 48px;border-radius:0;background:#FFD233;color:#0A0A0A;font:800 48px/1.2 'BT','NST';padding:10px 26px 2px;box-shadow:none;border-left:10px solid #D7191F}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:48px;right:48px;top:1370px;height:262px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 62px/1.3 'BT','NST';color:#0A0A0A;background:none;padding:0;box-shadow:none}
.ph span.on{color:#fff;background:#D7191F;padding:0 10px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#sum{top:580px}#sum{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:rgba(215,25,31,.92)}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
body::after{content:"";position:fixed;inset:16px;z-index:45;border:6px solid #D7191F;pointer-events:none}
body::before{content:"";position:fixed;inset:6px;z-index:46;pointer-events:none;background:
  linear-gradient(#FFD233,#FFD233) left top/130px 16px no-repeat,linear-gradient(#FFD233,#FFD233) left top/16px 130px no-repeat,
  linear-gradient(#FFD233,#FFD233) right top/130px 16px no-repeat,linear-gradient(#FFD233,#FFD233) right top/16px 130px no-repeat,
  linear-gradient(#FFD233,#FFD233) left bottom/130px 16px no-repeat,linear-gradient(#FFD233,#FFD233) left bottom/16px 130px no-repeat,
  linear-gradient(#FFD233,#FFD233) right bottom/130px 16px no-repeat,linear-gradient(#FFD233,#FFD233) right bottom/16px 130px no-repeat}
"""
# HF3: HF2 with a thicker outline (12 px) and bigger corners (owner 19 Dec sample)
STYLES["HF3"] = _TF + """
body{--h1max:150;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:392px;z-index:6;background:#fff;border-bottom:12px solid #D7191F;box-shadow:0 10px 30px rgba(0,0,0,.18)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1322px;bottom:0;z-index:6;background:#fff;border-top:12px solid #D7191F;box-shadow:0 -10px 30px rgba(0,0,0,.18)}
#hdr .nm{font:800 54px/1.05 'BT','NST';color:#0A0A0A;text-shadow:none}
#hdr .sub{color:#0A0A0A;text-shadow:none}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#mini{top:412px;left:48px;right:48px;box-shadow:0 10px 26px rgba(0,0,0,.3);background:#D7191F;color:#fff;border-left:12px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
#hook{top:1342px;left:30px;right:30px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#D7191F;color:#fff;font:800 38px/1.2 'BT','NST';padding:10px 26px 2px 18px}
#hook .h1{display:block;font:800 60px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:none;padding:10px 18px 0}
#hook .h2{display:inline-block;margin:6px 0 0 18px;border-radius:0;background:#FFD233;color:#0A0A0A;font:800 48px/1.2 'BT','NST';padding:10px 26px 2px;box-shadow:none;border-left:10px solid #D7191F}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:48px;right:48px;top:1370px;height:262px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 62px/1.3 'BT','NST';color:#0A0A0A;background:none;padding:0;box-shadow:none}
.ph span.on{color:#fff;background:#D7191F;padding:0 10px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#sum{top:580px}#sum{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:#D7191F;z-index:44}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
body::after{content:"";position:fixed;inset:12px;z-index:45;border:12px solid #D7191F;pointer-events:none}
body::before{content:"";position:fixed;inset:4px;z-index:46;pointer-events:none;background:
  linear-gradient(#FFD233,#FFD233) left top/150px 24px no-repeat,linear-gradient(#FFD233,#FFD233) left top/24px 150px no-repeat,
  linear-gradient(#FFD233,#FFD233) right top/150px 24px no-repeat,linear-gradient(#FFD233,#FFD233) right top/24px 150px no-repeat,
  linear-gradient(#FFD233,#FFD233) left bottom/150px 24px no-repeat,linear-gradient(#FFD233,#FFD233) left bottom/24px 150px no-repeat,
  linear-gradient(#FFD233,#FFD233) right bottom/150px 24px no-repeat,linear-gradient(#FFD233,#FFD233) right bottom/24px 150px no-repeat}
#foot{bottom:52px !important}
"""
# HF4: HF3 with red header and footer bands (white letters, yellow edges) - the Instagram buttons and names stay readable (owner 19 Dec sample)
STYLES["HF4"] = _TF + """
body{--h1max:150;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:392px;z-index:6;background:linear-gradient(180deg,#E3151B,#C8101A);border-bottom:12px solid #FFD233;box-shadow:0 10px 30px rgba(0,0,0,.18)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1322px;bottom:0;z-index:6;background:linear-gradient(180deg,#C8101A,#E3151B);border-top:12px solid #FFD233;box-shadow:0 -10px 30px rgba(0,0,0,.18)}
#hdr .nm{font:800 54px/1.05 'BT','NST';color:#fff;text-shadow:none}
#hdr .sub{color:#fff;text-shadow:none}#hdr .sub .tag{background:#fff;color:#D7191F}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 40px/1.2 'BT','NST';color:#fff}#pin .ic{color:#FFD233}
#mini{top:412px;left:48px;right:48px;box-shadow:0 10px 26px rgba(0,0,0,.3);background:#fff;color:#0A0A0A;border-left:12px solid #D7191F;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
#hook{top:1342px;left:30px;right:30px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#FFD233;color:#0A0A0A;font:800 38px/1.2 'BT','NST';padding:10px 26px 2px 18px}
#hook .h1{display:block;font:800 60px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:none;padding:10px 18px 0}
#hook .h2{display:inline-block;margin:6px 0 0 18px;border-radius:0;background:#fff;color:#0A0A0A;font:800 48px/1.2 'BT','NST';padding:10px 26px 2px;box-shadow:none;border-left:10px solid #FFD233}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:48px;right:48px;top:1370px;height:262px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 62px/1.3 'BT','NST';color:#fff;background:none;padding:0;box-shadow:none}
.ph span.on{color:#0A0A0A;background:#FFD233;padding:0 10px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#sum{top:580px}#sum{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:#D7191F;z-index:44}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
body::after{content:"";position:fixed;inset:12px;z-index:45;border:12px solid #FFD233;pointer-events:none}
body::before{content:"";position:fixed;inset:4px;z-index:46;pointer-events:none;background:
  linear-gradient(#fff,#fff) left top/150px 24px no-repeat,linear-gradient(#fff,#fff) left top/24px 150px no-repeat,
  linear-gradient(#fff,#fff) right top/150px 24px no-repeat,linear-gradient(#fff,#fff) right top/24px 150px no-repeat,
  linear-gradient(#fff,#fff) left bottom/150px 24px no-repeat,linear-gradient(#fff,#fff) left bottom/24px 150px no-repeat,
  linear-gradient(#fff,#fff) right bottom/150px 24px no-repeat,linear-gradient(#fff,#fff) right bottom/24px 150px no-repeat}
#foot{bottom:52px !important}
"""

# CL1 / CL2: classic look of D / E - serif letters, double rules, plain flat colours (owner 19 Dec sample)
STYLES["CL1"] = _TF + """
body{--h1max:150;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:392px;z-index:6;background:#fff;border-bottom:12px solid #D7191F;box-shadow:0 10px 30px rgba(0,0,0,.18)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1322px;bottom:0;z-index:6;background:#fff;border-top:12px solid #D7191F;box-shadow:0 -10px 30px rgba(0,0,0,.18)}
#hdr .nm{font:800 54px/1.05 'BT','NST';color:#0A0A0A;text-shadow:none}
#hdr .sub{color:#0A0A0A;text-shadow:none}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#mini{top:412px;left:48px;right:48px;box-shadow:0 10px 26px rgba(0,0,0,.3);background:#D7191F;color:#fff;border-left:12px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
#hook{top:1342px;left:30px;right:30px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#D7191F;color:#fff;font:800 38px/1.2 'BT','NST';padding:10px 26px 2px 18px}
#hook .h1{display:block;font:800 60px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:none;padding:10px 18px 0}
#hook .h2{display:inline-block;margin:6px 0 0 18px;border-radius:0;background:#FFD233;color:#0A0A0A;font:800 48px/1.2 'BT','NST';padding:10px 26px 2px;box-shadow:none;border-left:10px solid #D7191F}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:48px;right:48px;top:1370px;height:262px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 62px/1.3 'BT','NST';color:#0A0A0A;background:none;padding:0;box-shadow:none}
.ph span.on{color:#fff;background:#D7191F;padding:0 10px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#sum{top:580px}#sum{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:#D7191F;z-index:44}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
body::after{content:"";position:fixed;inset:12px;z-index:45;border:12px solid #D7191F;pointer-events:none}
body::before{content:"";position:fixed;inset:4px;z-index:46;pointer-events:none;background:
  linear-gradient(#FFD233,#FFD233) left top/150px 24px no-repeat,linear-gradient(#FFD233,#FFD233) left top/24px 150px no-repeat,
  linear-gradient(#FFD233,#FFD233) right top/150px 24px no-repeat,linear-gradient(#FFD233,#FFD233) right top/24px 150px no-repeat,
  linear-gradient(#FFD233,#FFD233) left bottom/150px 24px no-repeat,linear-gradient(#FFD233,#FFD233) left bottom/24px 150px no-repeat,
  linear-gradient(#FFD233,#FFD233) right bottom/150px 24px no-repeat,linear-gradient(#FFD233,#FFD233) right bottom/24px 150px no-repeat}
#foot{bottom:52px !important}
#hdr .nm{font:800 60px/1.1 'NSR','NST';letter-spacing:.5px;text-shadow:none}
#mini{font:700 42px/1.35 'NSR','NST';border-left:0;border-radius:0;padding:14px 26px 6px}
#hook::before{content:"— முக்கியச் செய்தி —";display:inline-block;font:700 36px/1.2 'NSR','NST';letter-spacing:2px;padding:6px 18px 0;background:none}
#hook .h1{display:block;font:800 62px/1.25 'NSR','NST';-webkit-text-stroke:0;text-shadow:none;background:none;padding:8px 18px 0}
#hook .h2{display:inline-block;margin:10px 0 0 18px;border-radius:0;background:none;font:700 46px/1.2 'NSR','NST';padding:8px 0 0;box-shadow:none;border-left:0}
.ph{font:700 60px/1.35 'NSR','NST'}
.card .lb,.card .vl,#sum .st,#sum .row .v,#sum .row .l{font-family:'NSR','NST'}
.card,#sum{box-shadow:0 8px 22px rgba(0,0,0,.22)}
#end .e1,#end .e2,#end .fol{font-family:'NSR','NST'}
#stage::before{border-bottom:12px double #D7191F;box-shadow:none}
#stage::after{border-top:12px double #D7191F;box-shadow:none}
#hdr .nm{color:#8E0E12}
#mini{background:#fff;color:#0A0A0A;border-top:8px double #D7191F;border-bottom:8px double #D7191F}
#hook::before{color:#D7191F;border-top:3px solid #D7191F;border-bottom:3px solid #D7191F}
#hook .h1{color:#0A0A0A}
#hook .h2{color:#D7191F;border-top:3px solid #FFD233}
.ph{color:#0A0A0A}.ph span.on{color:#D7191F;background:none;padding:0;border-bottom:6px solid #FFD233}
.card{border:3px solid #D7191F;border-bottom:8px double #D7191F}#sum{border:3px solid #D7191F;border-bottom:8px double #D7191F}
body::after{border:14px double #D7191F}
body::before{content:"";position:fixed;inset:6px;z-index:46;pointer-events:none;background:linear-gradient(#FFD233,#FFD233) left top/40px 40px no-repeat,linear-gradient(#FFD233,#FFD233) left bottom/40px 40px no-repeat,linear-gradient(#FFD233,#FFD233) right top/40px 40px no-repeat,linear-gradient(#FFD233,#FFD233) right bottom/40px 40px no-repeat}
"""
STYLES["CL2"] = _TF + """
body{--h1max:150;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:392px;z-index:6;background:linear-gradient(180deg,#E3151B,#C8101A);border-bottom:12px solid #FFD233;box-shadow:0 10px 30px rgba(0,0,0,.18)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1322px;bottom:0;z-index:6;background:linear-gradient(180deg,#C8101A,#E3151B);border-top:12px solid #FFD233;box-shadow:0 -10px 30px rgba(0,0,0,.18)}
#hdr .nm{font:800 54px/1.05 'BT','NST';color:#fff;text-shadow:none}
#hdr .sub{color:#fff;text-shadow:none}#hdr .sub .tag{background:#fff;color:#D7191F}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 40px/1.2 'BT','NST';color:#fff}#pin .ic{color:#FFD233}
#mini{top:412px;left:48px;right:48px;box-shadow:0 10px 26px rgba(0,0,0,.3);background:#fff;color:#0A0A0A;border-left:12px solid #D7191F;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
#hook{top:1342px;left:30px;right:30px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#FFD233;color:#0A0A0A;font:800 38px/1.2 'BT','NST';padding:10px 26px 2px 18px}
#hook .h1{display:block;font:800 60px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:none;padding:10px 18px 0}
#hook .h2{display:inline-block;margin:6px 0 0 18px;border-radius:0;background:#fff;color:#0A0A0A;font:800 48px/1.2 'BT','NST';padding:10px 26px 2px;box-shadow:none;border-left:10px solid #FFD233}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:48px;right:48px;top:1370px;height:262px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 62px/1.3 'BT','NST';color:#fff;background:none;padding:0;box-shadow:none}
.ph span.on{color:#0A0A0A;background:#FFD233;padding:0 10px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#sum{top:580px}#sum{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:#D7191F;z-index:44}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
body::after{content:"";position:fixed;inset:12px;z-index:45;border:12px solid #FFD233;pointer-events:none}
body::before{content:"";position:fixed;inset:4px;z-index:46;pointer-events:none;background:
  linear-gradient(#fff,#fff) left top/150px 24px no-repeat,linear-gradient(#fff,#fff) left top/24px 150px no-repeat,
  linear-gradient(#fff,#fff) right top/150px 24px no-repeat,linear-gradient(#fff,#fff) right top/24px 150px no-repeat,
  linear-gradient(#fff,#fff) left bottom/150px 24px no-repeat,linear-gradient(#fff,#fff) left bottom/24px 150px no-repeat,
  linear-gradient(#fff,#fff) right bottom/150px 24px no-repeat,linear-gradient(#fff,#fff) right bottom/24px 150px no-repeat}
#foot{bottom:52px !important}
#hdr .nm{font:800 60px/1.1 'NSR','NST';letter-spacing:.5px;text-shadow:none}
#mini{font:700 42px/1.35 'NSR','NST';border-left:0;border-radius:0;padding:14px 26px 6px}
#hook::before{content:"— முக்கியச் செய்தி —";display:inline-block;font:700 36px/1.2 'NSR','NST';letter-spacing:2px;padding:6px 18px 0;background:none}
#hook .h1{display:block;font:800 62px/1.25 'NSR','NST';-webkit-text-stroke:0;text-shadow:none;background:none;padding:8px 18px 0}
#hook .h2{display:inline-block;margin:10px 0 0 18px;border-radius:0;background:none;font:700 46px/1.2 'NSR','NST';padding:8px 0 0;box-shadow:none;border-left:0}
.ph{font:700 60px/1.35 'NSR','NST'}
.card .lb,.card .vl,#sum .st,#sum .row .v,#sum .row .l{font-family:'NSR','NST'}
.card,#sum{box-shadow:0 8px 22px rgba(0,0,0,.22)}
#end .e1,#end .e2,#end .fol{font-family:'NSR','NST'}
#stage::before{background:#C8101A;border-bottom:12px double #FFD233;box-shadow:none}
#stage::after{background:#C8101A;border-top:12px double #FFD233;box-shadow:none}
#hdr .nm{color:#fff}
#mini{background:#fff;color:#0A0A0A;border-top:8px double #C8101A;border-bottom:8px double #C8101A}
#hook::before{color:#FFD233;border-top:3px solid #FFD233;border-bottom:3px solid #FFD233}
#hook .h1{color:#fff}
#hook .h2{color:#FFD233;border-top:3px solid #fff}
.ph{color:#fff}.ph span.on{color:#FFD233;background:none;padding:0;border-bottom:6px solid #fff}
.card{border:3px solid #C8101A;border-bottom:8px double #C8101A}#sum{border:3px solid #C8101A;border-bottom:8px double #C8101A}
#end{background:#C8101A}
body::after{border:14px double #FFD233}
body::before{content:"";position:fixed;inset:6px;z-index:46;pointer-events:none;background:linear-gradient(#fff,#fff) left top/40px 40px no-repeat,linear-gradient(#fff,#fff) left bottom/40px 40px no-repeat,linear-gradient(#fff,#fff) right top/40px 40px no-repeat,linear-gradient(#fff,#fff) right bottom/40px 40px no-repeat}
"""

# PAPER: newspaper look - cream masthead band, serif headline (owner 19 Dec sample)
STYLES["PAPER"] = _TF + """
body{--h1max:220;--acc:#B3121A !important;--yellow:#FFD233;--navy:#111}
#shade{background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,0) 40%,rgba(0,0,0,.5) 56%,rgba(0,0,0,.65) 75%,rgba(0,0,0,.8) 100%)}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:312px;z-index:6;background:#F5F1E8;border-bottom:8px double #111}
#hdr .nm{font:800 58px/1.05 'NSR','NST';color:#111;text-shadow:none}
#hdr .sub,#hdr .src,#hdr .dt{color:#333;text-shadow:none}
#pin{top:332px;background:#111;color:#F5F1E8;border-radius:0;font:700 38px/1.2 'NSR','NST'}#pin .ic{color:#FFD233}
#hook{top:1000px}
#hook .h1{font:800 84px/1.2 'NSR','NST';-webkit-text-stroke:0;color:#fff;text-shadow:0 4px 16px rgba(0,0,0,.95);border-top:6px solid #fff;padding-top:14px}
#hook .h2{background:#F5F1E8;color:#111;border-radius:0;box-shadow:none;font:700 52px/1.25 'NSR','NST';padding:10px 26px 2px;border-left:10px solid #B3121A}
#mini{top:416px;background:#F5F1E8;color:#111;border-left:10px solid #B3121A;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:700 42px/1.3 'NSR','NST'}
.card{border-radius:0;background:#F5F1E8;border-top:4px solid #111}.card .ico{background:#B3121A}.card .lb{color:#B3121A;font-family:'NSR','NST'}.card .vl{color:#111;font-family:'NSR','NST'}
#cap{top:1340px;height:290px}
.ph{-webkit-text-stroke:0;text-shadow:0 3px 12px rgba(0,0,0,.95),0 0 24px rgba(0,0,0,.6);font:700 60px/1.3 'NSR','NST';color:#fff}
.ph span.on{color:#FFD233}
#sum{border-radius:0;background:#F5F1E8;border-top:8px double #111}#sum .st{background:#111;color:#F5F1E8;font-family:'NSR','NST'}#sum .row .ic{color:#B3121A}#sum .row .v{color:#111}#sum .row .l{color:#555}
#end{background:rgba(17,17,17,.85)}#end .fol{background:#B3121A;border-radius:0}
""" + _GUARD
# FRAME: the full picture inside a thin yellow frame with red corners, no boxes behind the words (owner 19 Dec sample)
STYLES["FRAME"] = _TF + """
body{--h1max:220;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 50%,rgba(0,0,0,.5) 68%,rgba(0,0,0,.8) 100%)}
#stage::after{content:"";position:absolute;inset:24px;z-index:6;border:5px solid #FFD233;pointer-events:none}
#stage::before{content:"";position:absolute;inset:16px;z-index:7;pointer-events:none;background:
  linear-gradient(#D7191F,#D7191F) left top/140px 16px no-repeat,linear-gradient(#D7191F,#D7191F) left top/16px 140px no-repeat,
  linear-gradient(#D7191F,#D7191F) right top/140px 16px no-repeat,linear-gradient(#D7191F,#D7191F) right top/16px 140px no-repeat,
  linear-gradient(#D7191F,#D7191F) left bottom/140px 16px no-repeat,linear-gradient(#D7191F,#D7191F) left bottom/16px 140px no-repeat,
  linear-gradient(#D7191F,#D7191F) right bottom/140px 16px no-repeat,linear-gradient(#D7191F,#D7191F) right bottom/16px 140px no-repeat}
#hdr{top:70px}#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#D7191F;color:#fff;border-radius:0;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#FFD233}
#hook{top:1010px}
#hook .h1{font:900 90px/1.15 'CT','NST';-webkit-text-stroke:0;color:#fff;text-shadow:0 5px 18px rgba(0,0,0,.95),0 0 30px rgba(0,0,0,.6)}
#hook .h2{background:none;box-shadow:none;padding:6px 0 0;color:#FFD233;font:900 60px/1.2 'CT','NST';text-shadow:0 4px 14px rgba(0,0,0,.95)}
#mini{top:400px;background:none;border-left:10px solid #FFD233;padding:6px 0 0 22px;text-shadow:0 3px 10px rgba(0,0,0,.95),0 0 22px rgba(0,0,0,.7);font:800 44px/1.3 'BT','NST'}
.card{border-radius:0;background:rgba(10,10,10,.6);border-left:10px solid #FFD233}.card .ico{background:#D7191F}.card .lb{color:#FFD233;font-family:'BT','NST'}.card .vl{color:#fff}
#cap{top:1340px;height:290px}
.ph{text-align:center;-webkit-text-stroke:0;text-shadow:0 4px 14px rgba(0,0,0,.95),0 0 26px rgba(0,0,0,.7);font:800 64px/1.28 'BT','NST';color:#fff}
.ph span.on{color:#FFD233}
#sum{border-radius:0;background:rgba(10,10,10,.75);border:4px solid #FFD233}#sum .st{background:#D7191F}#sum .row{border-top-color:#333}#sum .row .l{color:#BDBDBD}#sum .row .v{color:#fff}#sum .row .ic{color:#FFD233}
#end{background:rgba(5,5,5,.82)}#end .fol{background:#D7191F}
""" + _GUARD
# STAMP: FULL with the key fact on a tilted yellow stamp (owner 19 Dec sample)
STYLES["STAMP"] = _TF + """
body{--h1max:200;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 52%,rgba(0,0,0,.55) 68%,rgba(0,0,0,.82) 100%)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FFD233;color:#0A0A0A;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#hook{top:1000px}
#hook .h1{font:800 80px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:0 4px 14px rgba(0,0,0,.9);color:#fff}
#hook .h2{display:inline-block;margin:22px 0 0 8px;transform:rotate(-4deg);background:#FFD233;color:#D7191F;border:6px solid #D7191F;border-radius:10px;
  font:900 58px/1.15 'CT','NST';padding:12px 30px 4px;box-shadow:0 12px 30px rgba(0,0,0,.5)}
#mini{top:400px;background:#D7191F;border-left:10px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px;background:#fff}.card .ico{background:#D7191F}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{top:1360px;height:270px}
.ph{-webkit-text-stroke:0;text-shadow:0 3px 12px rgba(0,0,0,.95),0 0 24px rgba(0,0,0,.6);font:800 60px/1.3 'BT','NST';color:#fff}
.ph span.on{color:#FFD233}
#sum{background:#fff}#sum .st{background:#D7191F;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}
#end{background:rgba(5,5,5,.82)}#end .fol{background:#D7191F}
""" + _GUARD

# QTR: picture on 3/4 of the screen, a slanted block on the bottom 1/4 (owner 18 Dec sample)
STYLES["QTR"] = _TF + """
body{--h1max:190;--acc:#D7191F !important;--yellow:#FFD233;--navy:#161616}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 60%,rgba(0,0,0,.35) 74%)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1400px;bottom:0;z-index:6;background:linear-gradient(160deg,#161616,#050505);
  clip-path:polygon(0 50px,100% 0,100% 100%,0 100%)}
#stage::before{content:"";position:absolute;left:0;right:0;top:1390px;height:70px;z-index:7;background:#D7191F;clip-path:polygon(0 64px,100% 14px,100% 0,0 50px)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FFD233;color:#161616;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#hook{top:1050px}
#hook .h1{display:inline;font:800 74px/1.32 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:#D7191F;padding:6px 22px 0;
  box-decoration-break:clone;-webkit-box-decoration-break:clone}
#hook .h2{display:block;width:fit-content;margin:16px 0 0;background:#FFD233;color:#0A0A0A;font:800 56px/1.2 'BT','NST';border-radius:0;box-shadow:none;
  clip-path:polygon(0 0,100% 0,95% 100%,0 100%);padding:10px 50px 0 22px}
#mini{top:400px;background:#D7191F;border-left:10px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px;background:#fff}.card .ico{background:#D7191F}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{top:1450px;height:180px}
.ph{-webkit-text-stroke:0;text-shadow:none;font:800 54px/1.3 'BT','NST';color:#fff}
.ph span.on{color:#FFD233}
#sum{background:#fff}#sum .st{background:#D7191F;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}
#end{background:rgba(5,5,5,.82)}#end .fol{background:#D7191F}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# QTR2: the bottom block grows, a smaller headline, bigger and longer captions (owner 18 Dec sample)
STYLES["QTR2"] = _TF + """
body{--h1max:150;--acc:#D7191F !important;--yellow:#FFD233;--navy:#161616}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 55%,rgba(0,0,0,.35) 67%)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1290px;bottom:0;z-index:6;background:linear-gradient(160deg,#161616,#050505);
  clip-path:polygon(0 50px,100% 0,100% 100%,0 100%)}
#stage::before{content:"";position:absolute;left:0;right:0;top:1280px;height:70px;z-index:7;background:#D7191F;clip-path:polygon(0 64px,100% 14px,100% 0,0 50px)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FFD233;color:#161616;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#hook{top:1000px}
#hook .h1{display:inline;font:800 62px/1.3 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:#D7191F;padding:6px 22px 0;
  box-decoration-break:clone;-webkit-box-decoration-break:clone}
#hook .h2{display:block;width:fit-content;margin:16px 0 0;background:#FFD233;color:#0A0A0A;font:800 48px/1.2 'BT','NST';border-radius:0;box-shadow:none;
  clip-path:polygon(0 0,100% 0,95% 100%,0 100%);padding:10px 50px 0 22px}
#mini{top:400px;background:#D7191F;border-left:10px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px;background:#fff}.card .ico{background:#D7191F}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{top:1375px;height:262px}
.ph{-webkit-text-stroke:0;text-shadow:none;font:800 64px/1.28 'BT','NST';color:#fff}
.ph span.on{color:#FFD233}
#sum{background:#fff}#sum .st{background:#D7191F;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}
#end{background:rgba(5,5,5,.82)}#end .fol{background:#D7191F}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# QTRG: picture on 3/4 of the screen, a slanted block on the bottom 1/4 (owner 18 Dec sample)
STYLES["QTRG"] = _TF + """
body{--h1max:190;--acc:#0F766E !important;--yellow:#FFB020;--navy:#0F766E}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 60%,rgba(0,0,0,.35) 74%)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1400px;bottom:0;z-index:6;background:linear-gradient(160deg,#0F766E,#0B4F4A);
  clip-path:polygon(0 50px,100% 0,100% 100%,0 100%)}
#stage::before{content:"";position:absolute;left:0;right:0;top:1390px;height:70px;z-index:7;background:#FF7A00;clip-path:polygon(0 64px,100% 14px,100% 0,0 50px)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FFB020;color:#0F766E;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#0F766E}
#hook{top:1050px}
#hook .h1{display:inline;font:800 74px/1.32 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:#0F766E;padding:6px 22px 0;
  box-decoration-break:clone;-webkit-box-decoration-break:clone}
#hook .h2{display:block;width:fit-content;margin:16px 0 0;background:#FF7A00;color:#fff;font:800 56px/1.2 'BT','NST';border-radius:0;box-shadow:none;
  clip-path:polygon(0 0,100% 0,95% 100%,0 100%);padding:10px 50px 0 22px}
#mini{top:400px;background:#0F766E;border-left:10px solid #FF7A00;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px;background:#fff}.card .ico{background:#0F766E}.card .lb{color:#0F766E;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{top:1450px;height:180px}
.ph{-webkit-text-stroke:0;text-shadow:none;font:800 54px/1.3 'BT','NST';color:#fff}
.ph span.on{color:#FFB020}
#sum{background:#fff}#sum .st{background:#0F766E;font-family:'BT','NST'}#sum .row .ic{color:#0F766E}#sum .row .v{color:#0A0A0A}
#end{background:rgba(11,61,56,.82)}#end .fol{background:#0F766E}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# QTR2G: the bottom block grows, a smaller headline, bigger and longer captions (owner 18 Dec sample)
STYLES["QTR2G"] = _TF + """
body{--h1max:150;--acc:#0F766E !important;--yellow:#FFB020;--navy:#0F766E}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 55%,rgba(0,0,0,.35) 67%)}
#stage::after{content:"";position:absolute;left:0;right:0;top:1290px;bottom:0;z-index:6;background:linear-gradient(160deg,#0F766E,#0B4F4A);
  clip-path:polygon(0 50px,100% 0,100% 100%,0 100%)}
#stage::before{content:"";position:absolute;left:0;right:0;top:1280px;height:70px;z-index:7;background:#FF7A00;clip-path:polygon(0 64px,100% 14px,100% 0,0 50px)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FFB020;color:#0F766E;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#0F766E}
#hook{top:1000px}
#hook .h1{display:inline;font:800 62px/1.3 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:#0F766E;padding:6px 22px 0;
  box-decoration-break:clone;-webkit-box-decoration-break:clone}
#hook .h2{display:block;width:fit-content;margin:16px 0 0;background:#FF7A00;color:#fff;font:800 48px/1.2 'BT','NST';border-radius:0;box-shadow:none;
  clip-path:polygon(0 0,100% 0,95% 100%,0 100%);padding:10px 50px 0 22px}
#mini{top:400px;background:#0F766E;border-left:10px solid #FF7A00;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px;background:#fff}.card .ico{background:#0F766E}.card .lb{color:#0F766E;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{top:1375px;height:262px}
.ph{-webkit-text-stroke:0;text-shadow:none;font:800 64px/1.28 'BT','NST';color:#fff}
.ph span.on{color:#FFB020}
#sum{background:#fff}#sum .st{background:#0F766E;font-family:'BT','NST'}#sum .row .ic{color:#0F766E}#sum .row .v{color:#0A0A0A}
#end{background:rgba(11,61,56,.82)}#end .fol{background:#0F766E}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""

# TOPBARG (extra demo): TOPBAR layout in green / orange
STYLES["TOPBARG"] = _TF + """
body{--h1max:250;--acc:#FF7A00 !important;--yellow:#FF7A00;--navy:#0B3D38}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,.1) 16%,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 70%,rgba(0,0,0,.35) 100%)}
#hdr .nm,#hdr .sub{text-shadow:0 2px 6px rgba(0,0,0,.95)}
#pin{background:#0B3D38;color:#fff;border-radius:0;border-left:10px solid #FF7A00}#pin .ic{color:#FF7A00}
#hook{top:400px;left:0;right:0}
#hook .h1{display:block;font:900 90px/1.2 'CT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:#0F766E;padding:22px 48px 8px}
#hook .h2{display:block;margin:0;border-radius:0;background:#FF7A00;color:#0B3D38;font:900 64px/1.2 'CT','NST';padding:14px 48px 4px;box-shadow:none}
#mini{left:0;right:0;top:400px;background:#0F766E;border-left:0;padding:16px 48px 8px;text-shadow:none}
.card{border-radius:0;background:#fff;border-bottom:8px solid #FF7A00}.card .ico{background:#0B3D38;color:#FF7A00}.card .lb{color:#0F766E}.card .vl{color:#0B3D38}
#cap{left:48px;right:48px}
.ph{text-align:center;-webkit-text-stroke:0;text-shadow:none;color:#0B3D38;background:#FF7A00;padding:16px 30px 6px;font-size:62px;box-shadow:0 10px 30px rgba(0,0,0,.35)}
.ph span.on{color:#0F766E}
#sum{border-radius:0;border-top:10px solid #FF7A00}#sum .st{background:#0F766E}#sum .row .ic{color:#0F766E}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""




def views_test_cfg():
    try:
        vt = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("views_test") or {}
        return vt if vt.get("enabled") else {}
    except Exception:
        return {}


SHARE_TOWNS = ("மணப்பாறை", "லால்குடி", "முசிறி", "துறையூர்", "ஸ்ரீரங்கம்", "திருவெறும்பூர்", "மண்ணச்சநல்லூர்", "சமயபுரம்", "தொட்டியம்", "துவாக்குடி")


def share_town(spec):
    """owner 27 Nov: the town whose people this news is for ('share with your Manapparai friends'), else Trichy"""
    loc = str(spec.get("location") or "")
    return next((t for t in SHARE_TOWNS if t in loc), "திருச்சி")


def reel_style(spec):
    """REEL_STYLE env, the story's own style, then poster/config.json "reel_style", else the original look A"""
    cfg = ""
    try:
        cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("reel_style", "")
    except Exception:
        pass
    st = (os.environ.get("REEL_STYLE") or spec.get("style") or cfg or "A").upper()
    return st if st in STYLES else "A"      # owner 18 Dec: an old style name (B, C, P, BR ...) is the live design A


def district_map(location):
    """(svg path, town x, town y or None, label html) from reel/assets/district_map.json (OpenStreetMap), or None"""
    try:
        m = json.loads((Path(__file__).resolve().parent / "assets" / "district_map.json").read_text(encoding="utf-8"))
    except Exception:
        return None
    loc = str(location or "")
    town = next((t for t in sorted(m.get("towns", {}), key=len, reverse=True) if t in loc), "")
    xy = m["towns"].get(town) if town else None
    label = (f"<b>{E(town)}</b> · " if town else "") + E(m.get("district_ta", "")) + " மாவட்டம்"
    return m["path"], (xy[0] if xy else None), (xy[1] if xy else None), label, m.get("credit", "© OpenStreetMap")


ACCENT = {"மின் தடை": "#E3151B", "மழை": "#1E88E5", "வானிலை": "#1E88E5", "வெள்ள": "#1E88E5", "விபத்து": "#E3151B", "குற்ற": "#B91C1C",
          "கோவில்": "#C2410C", "திருவிழா": "#C2410C", "வேலை": "#059669", "கல்வி": "#2563EB", "தாக்குதல்": "#DC2626"}

# what a fact is about -> icon + label (the label tells the viewer which of the 5W the card answers)
KINDS = [      # owner 27 Nov: a pattern matches a whole word start - "கரூர்" (Karur) gave a ₹ "தொகை" card, "தினமணி" a clock card
    (r"(?<![\u0B80-\u0BFF])ரூ\.?\s*\d|₹|\d[\d,.]*\s*(லட்சம்|கோடி)|ரூபாய்", "indian-rupee-sign", "தொகை"),
    (r"\d\s*மணி|நேரம்", "clock", "நேரம்"),
    (r"தேதி|ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்|இன்று|நாளை", "calendar-days", "நாள்"),
    (r"மருத்துவமனை|சிகிச்சை", "hospital", "சிகிச்சை"),
    (r"கைது|போலீஸ்|போலீசார்|காவல்", "handcuffs", "நடவடிக்கை"),
    (r"வயது|குழந்தை|சிறுமி|சிறுவன்|மாணவ", "child", "யார்"),
    (r"\d+\s*பேர்|பலர்", "users", "எத்தனை பேர்"),      # owner 27 Nov: "மக்கள்" alone is not a count (it gave "எத்தனை பேர்" on a meeting)
    (r"நடவடிக்கை|கோரிக்கை|உத்தரவு|அறிவிப்பு", "bullhorn", "நடவடிக்கை"),
    (r"நகர்|சாலை|கிராம|ஊராட்சி|பகுதி", "location-dot", "இடம்"),
]


def accent_for(cat):
    for k, v in ACCENT.items():
        if k in (cat or ""):
            return v
    return "#E3151B"


def card_for(fact):
    """{"icon","label","text"} or a plain fact string -> card"""
    if isinstance(fact, dict):
        return fact if fact.get("text") else None
    t = re.sub(r"<[^>]+>", "", str(fact or "")).strip()
    if not t:
        return None
    for pat, ic, lb in KINDS:
        if re.search(pat, t):
            return {"icon": ic, "label": lb, "text": t}
    return {"icon": "circle-info", "label": "முக்கிய தகவல்", "text": t}


def phrases(words, maxw=4):
    """whole short phrases: break after punctuation, otherwise every ~maxw words; never leave one word alone"""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[,.!?।:]$", w[0]) or len(cur) >= maxw:
            out.append(cur); cur = []
    if cur:
        if out and len(cur) <= 2 and len(out[-1]) + len(cur) <= maxw + 2:
            out[-1] += cur
        else:
            out.append(cur)
    return out


def edge_lines(work, texts, voice="ta-IN-ValluvarNeural", rate="+8%", pitch="+0Hz"):
    """preview voice: edge-tts per line (numbers and abbreviations prepared exactly like the real voice)"""
    import tts
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
    import names
    for i, t in enumerate(texts):
        mp3, wav, wjs = work / f"line{i}.mp3", work / f"line{i}.wav", work / f"line{i}.words.json"
        say = tts.clean(names.spoken(t))
        wjs.unlink(missing_ok=True)
        for k in range(4):      # the free voice service fails now and then: try again
            mp3.unlink(missing_ok=True)      # owner 13 Dec: a failed try never leaves an old / half line to be used (a line heard twice)
            # owner 27 Nov evening: the voice with its word clock (captions follow the voice); the plain voice when that fails
            r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "edge_words.py"), voice, rate, pitch, say, str(mp3), str(wjs)], timeout=90)
            if r.returncode == 0 and mp3.exists() and mp3.stat().st_size > 1000:
                break
            wjs.unlink(missing_ok=True)
            r = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, f"--rate={rate}", f"--pitch={pitch}", "--text", say, "--write-media", str(mp3)], timeout=90)
            if r.returncode == 0 and mp3.exists() and mp3.stat().st_size > 1000:
                break
            import time; time.sleep(5 * (k + 1))
        else:
            raise RuntimeError(f"preview voice failed for line {i}")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5",
                        "-ar", "22050", "-ac", "1", str(wav)], check=True)
        if wjs.exists():      # the trimmed length, so a later speed-up (fit_max) can be scaled out
            try:
                wjs.write_text(json.dumps(dict(json.loads(wjs.read_text(encoding="utf-8")), dur=V3.wav_dur(wav)), ensure_ascii=False), encoding="utf-8")
            except Exception:
                wjs.unlink(missing_ok=True)


def voice_word_times(work, i, text, s, e):
    """owner 27 Nov evening: caption word times from the voice's own word clock (edge_words.py), else None (letter count is used).
    The spoken words can differ from the screen words (numbers read out, abbreviations), so each screen word is placed by its
    position in the sentence (share of letters) on the spoken words' timeline."""
    try:
        d = json.loads((work / f"line{i}.words.json").read_text(encoding="utf-8"))
        sp = [w for w in d.get("words") or [] if str(w[0]).strip()]
        words = text.split()
        if len(sp) < 2 or not words or e <= s:
            return None
        t0, dur = float(sp[0][1]), float(d.get("dur") or 0)
        k = (e - s) / dur if dur > 0 else 1.0      # fit_max may have read the line faster
        if len(sp) == len(words):      # one spoken word per screen word ("5" read as "ஐந்து"): each word at its own time
            st = [min(e, max(s, s + (float(w[1]) - t0) * k)) for w in sp]
            if all(b > a for a, b in zip(st, st[1:])):
                return [(w, round(st[j], 3), round(st[j + 1] if j + 1 < len(st) else e, 3)) for j, w in enumerate(words)]
        tot = sum(len(str(w[0])) for w in sp)
        xs, ts, c = [], [], 0
        for w in sp:
            xs.append(c / tot); ts.append(s + (float(w[1]) - t0) * k); c += len(str(w[0]))
        xs.append(1.0); ts.append(min(e, s + (float(sp[-1][2]) - t0) * k))

        def at(x):
            for j in range(1, len(xs)):
                if x <= xs[j]:
                    f = (x - xs[j - 1]) / max(1e-9, xs[j] - xs[j - 1])
                    return ts[j - 1] + f * (ts[j] - ts[j - 1])
            return ts[-1]
        wts = [max(2, len(w)) for w in words]
        tw = sum(wts)
        starts, c = [], 0
        for w in wts:
            starts.append(min(e, max(s, at(c / tw)))); c += w
        out = []
        for j, w in enumerate(words):
            a = starts[j] if j == 0 or starts[j] > out[-1][1] else out[-1][1] + 0.01
            b = starts[j + 1] if j + 1 < len(words) else e
            out.append((w, round(a, 3), round(max(b, a + 0.05), 3)))
        return out
    except Exception:
        return None


def pick_voice(spec):
    """Coimbatore 360: FREE voice only - Valluvar (edge-tts ta-IN-ValluvarNeural) reads EVERY reel. Google's paid-tier voice (Charon) is
    never used, also when GOOGLE_TTS_API_KEY is set or poster/config.json still has "reel_voice_alt". Returns (voice, None);
    when Valluvar fails, main() falls back to the AI4Bharat voice (tts.py)."""
    cfg = voice_setting()
    vs = {"engine": "edge", "voice": "ta-IN-ValluvarNeural", "rate": "+12%", "pitch": "+4Hz", "outro_voice": "en-IN-PrabhatNeural"}
    for k in ("rate", "pitch", "outro_voice"):      # only the speed / pitch / English voice may come from config - never another engine
        v = cfg.get(k)
        if isinstance(v, str) and v and "Chirp" not in v and (k != "outro_voice" or v.endswith("Neural")):
            vs[k] = v
    ab = [v for v in (cfg.get("ab_voices") or []) if isinstance(v, str) and re.match(r"ta-(IN|MY|SG|LK)-\w+Neural$", v)]      # owner 27 Nov: every free Tamil edge voice
    if spec and len(ab) > 1:      # owner 26 Nov (Trichy views test): free edge voices A/B, the same story always gets the same voice
        import hashlib
        key = " ".join([str(spec.get("mini") or "")] + [str(x) for x in (spec.get("hook") or [])])
        vs["voice"] = ab[int(hashlib.md5(key.encode("utf-8")).hexdigest(), 16) % len(ab)]
    return vs, None


# ---- owner 27 Oct: words Tamil Nadu says in everyday English, not formal Tamil (voice + subtitles; headline cards stay as written)
# owner 14 Dec: matched as WHOLE words with their case ending (the old plain substring replace made 'டூவீலர்ங்களை', 'ஸ்டேஷன்த்தில்', 'பஸ் ஸ்டாண்ட்ம்').
# (written stem, everyday word, family, rule): family ar = stem + ர் (ஆட்சியர், ஆட்சியரிடம்), ay = stem + ம் / த்தில் / ங்கள் (நிலையம், வாகனங்களை),
# ndu = பேருந்து / பேருந்தில் / பேருந்துகள்; rule "pl" = only the plural written form (காவலர்கள்) is replaced, "ispl" = the everyday word is already plural
EVERYDAY = [("காவல்துறையினர", "போலீசார்", "ar", "ispl"), ("காவலர", "போலீசார்", "ar", "pl"), ("போலீஸார", "போலீசார்", "ar", "ispl"),
            ("காவல் நிலைய", "போலீஸ் ஸ்டேஷன்", "ay", ""), ("காவல் ஆய்வாளர", "இன்ஸ்பெக்டர்", "ar", ""), ("ஆட்சியர", "கலெக்டர்", "ar", ""),
            ("பேருந்து நிலைய", "பஸ் ஸ்டாண்ட்", "ay", ""), ("பேருந்", "பஸ்", "ndu", ""), ("இருசக்கர வாகன", "டூவீலர்", "ay", "")]


def everyday(t):
    if not t:
        return t
    # owner 14 Dec: short month names written with a dot before a date (ஜன.10, டிச. 14) are spoken / shown in full
    ab = ("ஜன", "பிப்", "மார்", "ஏப்", "", "", "", "ஆக", "செப்", "அக்", "நவ", "டிச")
    t = re.sub(r"(?<![\u0B80-\u0BFF])(ஜன|பிப்|மார்|ஏப்|ஆக|செப்|அக்|நவ|டிச)\.\s?(?=\d)", lambda m: MONTHS_TA[ab.index(m.group(1))] + " ", t)
    if not everyday_on():
        return t
    TA = "\u0B80-\u0BFF"
    sign = {"ா": "ஆ", "ி": "இ", "ீ": "ஈ", "ு": "உ", "ூ": "ஊ", "ெ": "எ", "ே": "ஏ", "ை": "ஐ", "ொ": "ஒ", "ோ": "ஓ"}
    vsign = {v: k for k, v in sign.items()}
    vsign.update({"அ": ""})

    def ending(rest, fam):
        """(plural written, ending) of the case ending written after the stem; None = not understood (the word is left alone)"""
        r, pl = rest, False
        for pre_ in ("ங்கள" if fam == "ay" else "்கள" if fam == "ar" else "துகள",):      # வாகனங்கள் / வாகனங்களை, காவலர்கள் / காவலர்களை
            if r.startswith(pre_):
                pl, r = True, r[len(pre_):]
                if r[:1] == "்":
                    r = r[1:]
                elif r[:1] in sign:
                    r = sign[r[0]] + r[1:]
                break
        if pl:
            pass
        elif fam == "ar":
            if r == "்":
                return False, ""
            if r[:1] in sign:
                r = sign[r[0]] + r[1:]
            else:
                return None
        elif fam == "ndu":
            if r == "து":
                return False, ""
            if r.startswith("து"):
                r = r[2:]
            elif r[:1] == "த" and r[1:2] in sign:
                r = sign[r[1]] + r[2:]
            else:
                return None
        else:
            if r in ("", "ம்", "ப்"):
                return False, ""
            if r.startswith("த்து"):
                r = r[4:]
            elif r.startswith("த்திற்"):
                r = "க்" + r[6:]
            elif r.startswith("த்த"):
                r = r[3:]
            else:
                return None
            if r[:1] in sign:
                r = sign[r[0]] + r[1:]
            elif r == "டன்":
                r = "உடன்"
        if pl and r[:1] in sign:
            r = sign[r[0]] + r[1:]
        if r and not re.match(r"[அஆஇஈஉஊஎஏஐஒஓ]|க்கு|க்கும்|க்குள்|க்குப்", r):
            return None
        return pl, r

    def join(w, e):
        if not e:
            return w
        if e[0] in vsign and w.endswith("்"):
            if w == "பஸ்":
                w += "ஸ்"      # பஸ்ஸில், பஸ்ஸை
            return w[:-1] + vsign[e[0]] + e[1:]
        if w.endswith("்") and e.startswith("க்கு"):
            if w == "பஸ்":
                return "பஸ்ஸு" + e
            return w[:-1] + "ு" + e
        return w + e

    for stem, word, fam, rule in EVERYDAY:
        def one(m, word=word, fam=fam, rule=rule):
            got = ending(m.group(1), fam)
            if got is None or (rule == "pl" and not got[0]):
                return m.group(0)
            pl, e = got
            w = word if rule in ("ispl", "pl") or not pl else word + "கள்"
            return join(w, e)
        t = re.sub(r"(?<![" + TA + r"])" + re.escape(stem) + r"([" + TA + r"]*)", one, t)
    return t


def abbr_on():
    """config "reel_english_abbreviations" (default on): MLA / LPG / DSP shown in English letters on the reel"""
    try:
        return bool(json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("reel_english_abbreviations", True))
    except Exception:
        return True


def everyday_on():
    try:
        return bool(json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("reel_everyday_words", True))
    except Exception:
        return True


MONTHS_TA = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]


def fix_dates(t, today=None, ctx=""):
    """fix 2: a date without its month ("22-ஆம் தேதி", "30 வரை") is read with the month ("அக்டோபர் 22ஆம் தேதி").
    owner 14 Dec (audit RN-1024/1027/1032/1153/1068/1113/1221): the month written EARLIER in the same sentence (any distance) or in the
    previous sentence (ctx) is reused - 'அக்டோபர் 23 முதல் 25-ஆம் தேதி' stays October; 'கடந்த மாதம்' = last month; a sentence in the future
    tense ('... வேண்டும்', 'நடைபெறும்') takes the next such date, a past one the last such date"""
    import datetime
    today = today or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
    TA = "\u0B80-\u0BFF"
    ab = ("ஜன", "பிப்", "மார்", "ஏப்", "", "", "", "ஆக", "செப்", "அக்", "நவ", "டிச")
    mon_re = [(i + 1, re.compile(r"(?<![" + TA + r"])" + (n + r"(?![" + TA + r"])" if n == "மே" else n))) for i, n in enumerate(MONTHS_TA)]
    ab_re = re.compile(r"(?<![" + TA + r"])(ஜன|பிப்|மார்|ஏப்|ஆக|செப்|அக்|நவ|டிச)\.\s?(?=\d|$)")

    def last_month(s_):
        s_ = s_.replace("ா்", "ர்")      # the paper's spelling டிசம்பா்
        best = (-1, 0)
        for idx, rx in mon_re:
            for mm in rx.finditer(s_):
                best = max(best, (mm.start(), idx))
        for mm in ab_re.finditer(s_):
            best = max(best, (mm.start(), ab.index(mm.group(1)) + 1))
        return best[1]

    FUT = re.compile(r"நடைபெறும்|நடைபெற\s*உள்ள|நடக்கும்|நடத்தப்படும்|செய்யப்படும்|வழங்கப்படும்|இருக்கும்|இயங்கும்|இயங்காது|இயக்கப்படாது|தொடங்கும்|"
                     r"வேண்டும்|உள்ளது|உள்ளன|நாளை|வருகிற|விண்ணப்பிக்கலாம்|காலக்கெடு|கடைசி\s*நாள்|நடைபெறுகிறது|நடைபெறுகின்றன|நிறுத்தப்படும்|தடை")
    PAST = re.compile(r"நடைபெற்ற|நடந்த|நிகழ்ந்த|பெய்த|கைது|உயிரிழந்|இறந்த|ற்றனர்|ட்டனர்|ந்தனர்|ந்தார்|ற்றார்|ட்டார்|ட்டது|ந்தது|த்தது|ற்றது|ினார்|ினர்|கடந்த|ியது|ிருந்தது")

    def month_for(d, mode):
        cands = []
        for k in (-1, 0, 1, 2):
            m_ = (today.month - 1 + k) % 12 + 1
            y = today.year + ((today.month - 1 + k) // 12)
            try:
                cands.append(datetime.date(y, m_, d))
            except ValueError:
                pass
        if mode == "future":
            cands = [c for c in cands if c >= today] or cands
        elif mode == "past":
            cands = [c for c in cands if c <= today] or cands
        return min(cands, key=lambda c: abs((c - today).days)).month

    def rep(m):
        src = m.string
        pre = src[:m.start()]
        if re.search(r"\d[./-]\s*$", pre[-14:]):
            return m.group(0)
        d = int(m.group(1))
        if not 1 <= d <= 31:
            return m.group(0)
        until = bool(m.group(3))
        shown = f"{d}ஆம் தேதி" + (" வரை" if until else "")
        flat = re.sub(r"(ஜன|பிப்|மார்|ஏப்|ஆக|செப்|அக்|நவ|டிச)\.", lambda x: x.group(1) + " ", pre)
        bounds = [b.end() for b in re.finditer(r"[.!?](?=\s|$)|\n", flat)]
        sent_pre = pre[bounds[-1]:] if bounds else pre
        rel = re.search(r"(கடந்த|அடுத்த|இந்த)\s+மாதம்[,\s]*$", pre[-25:])
        if rel:
            shift = {"கடந்த": -1, "அடுத்த": 1, "இந்த": 0}[rel.group(1)]
            return f"{MONTHS_TA[(today.month - 1 + shift) % 12]} {shown}"
        if last_month(sent_pre):
            return m.group(0)      # 'அக்டோபர் 23 முதல் 25 வரை' - the month is already there
        mo = last_month(ctx or "")      # the previous sentence's month
        if mo:
            return f"{MONTHS_TA[mo - 1]} {shown}"
        e = src.find(". ", m.end())
        sent = src[bounds[-1] if bounds else 0:(e if e >= 0 else len(src))]
        mode = "future" if (until or FUT.search(sent)) else ("past" if PAST.search(sent) else "near")
        return f"{MONTHS_TA[month_for(d, mode) - 1]} {shown}"

    def last_month_rule(m):      # 'கடந்த மாதம், 14ல்' / 'கடந்த மாதம் 6 இரவு'
        prev = MONTHS_TA[(today.month - 2) % 12]
        return f"{m.group(1)} {prev} {int(m.group(2))}ஆம் தேதி"
    t = re.sub(r"(கடந்த\s+மாதம்),?\s*(?<![\d:.,])(\d{1,2})(?![\d:.,])(?:\s*(?:(?:ஆம்|ம்)\s*தேதி|(?:இல்|ல்)(?![" + TA + r"]))|(?=\s*(?:காலை|மாலை|இரவு|மதியம்|அதிகாலை)))",
               last_month_rule, t)
    t2 = re.sub(r"(?<![\d:.,])(?:<b>)?(\d{1,2})(?:</b>)?\s*-?\s*(?:(ம்|ஆம்)\s*தேதி|(?=\s*வரை))(\s*வரை)?", rep, t)
    return t2


# owner 14 Dec: a phone number (10-digit mobile, landline with an STD code, toll free) is never read out in a reel: the clause that holds it is dropped
def strip_phones(t):
    if not t:
        return t
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tamilnum
    def has(c):
        return any(any(not tamilnum.is_amount(c, m.start(), m.end()) for m in p.finditer(c)) for p in tamilnum._PHONE_PATTERNS)
    if not has(t):
        return t
    out = []
    for sent in re.split(r"(?<=[.!?])\s+", t):
        if not has(sent):
            out.append(sent)
            continue
        clauses = re.split(r"(?<=[,;])\s*", sent)
        keep = [c for c in clauses if not has(c)]
        if keep:
            r = " ".join(c for c in keep).rstrip(" ,;")
            out.append(r + (sent.rstrip()[-1] if sent.rstrip()[-1] in ".!?" and not r.endswith(".") else ""))
    return " ".join(out).strip()


def punch_on():
    """change 1 (strong 2-second opening): on when poster/config.json "reel_punch" is true, or REEL_PUNCH=1 (sample renders)"""
    if os.environ.get("REEL_PUNCH") in ("0", "1"):
        return os.environ["REEL_PUNCH"] == "1"
    try:
        return bool(json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("reel_punch"))
    except Exception:
        return False


# owner 14 Dec: a question headline stays a question in the spoken opening ("...நிற்கிறதா!" was read as an exclamation)
QUESTION_END = re.compile(r"(?:\?|(?:^|\s)(?:என்ன|ஏன்|எப்படி|எங்கே|எப்போது|யார்|யாருக்கு|எத்தனை|எவ்வளவு|எது|எவை)"
                          r"|(?:கிறதா|கின்றதா|ள்ளதா|ட்டதா|ந்ததா|த்ததா|ற்றதா|ியதா|ுமா|லாமா|வதா|ப்பதா|ல்லையா|ானா|ாரா|ார்களா|ுமோ|ாரோ|ார்களோ))\s*$")


def end_mark(line):
    """the opening's last mark: a line already ending in ? ! . keeps it (never "?!"), a question gets "?", the rest "!" """
    t = str(line or "").rstrip()
    if not t or t[-1] in "?!.…":
        return t
    return t + ("?" if QUESTION_END.search(t) else "!")


def punch_line(spec):
    """the shortest striking line: the writer's own "punch" if given, else the yellow number + the headline line
    ("90,703 குழந்தைகளுக்கு வைட்டமின் ஏ முகாம்!"), else the headline line alone"""
    if spec.get("punch"):
        return re.sub(r"<[^>]+>", "", str(spec["punch"])).strip()
    h1, h2 = (re.sub(r"<[^>]+>", "", str(x or "")).strip() for x in (spec.get("hook") or ["", ""])[:2])
    if h2 and h1 and re.fullmatch(r"(ரூ\.?\s*|₹\s*)?[\d,.]+\s*(%|பேர்|பேருக்கு|ஏக்கர்|கோடி|லட்சம்|டன்|மி\.?மீ\.?|கி\.?மீ\.?)?", h2):
        return end_mark(f"{h2} {h1}")      # "90,703 குழந்தைகளுக்கு வைட்டமின் ஏ முகாம்!"
    return end_mark(h1) if h1 else ""


def _words(t):
    return {w[:5] for w in re.findall(r"[\u0B80-\u0BFF\w]{3,}", re.sub(r"<[^>]+>", "", t))}


def repeats(punch, first):
    """fix 1: the one-line story already says what the punch line says -> the punch is not spoken (no double reading)"""
    a, b = _words(punch), _words(first)
    return bool(a) and len(a & b) / len(a) >= 0.6


def end_card_s():
    """owner 13 Dec: how long the end card shows (poster/config.json "end_card_s", 1.2-2.0 s, default 1.8) - its animation (fade 0.3 s, ring 1 s)
    fits inside"""
    try:
        v = float(json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("end_card_s") or 1.8)
    except Exception:
        v = 1.8
    return min(2.0, max(1.2, v))


def ab_voice(vs, story):
    """owner 13 Dec: reel_voice.ab - a list of voices (a name, or {"voice", "rate", "pitch"}) taken in turn by the news number, so two voices
    can be compared on real views (even numbers the first, odd the second ...). Empty / missing = reel_voice as it is."""
    ab = (vs or {}).get("ab") or []
    if not ab:
        return vs
    m = re.search(r"(\d+)$", str(story or ""))
    pick = ab[(int(m.group(1)) if m else 0) % len(ab)]
    return dict(vs, **(pick if isinstance(pick, dict) else {"voice": pick}))


def voice_setting():
    """poster/config.json "reel_voice": the news voice (owner 26 Oct: Valluvar, news style). Falls back to the AI4Bharat model."""
    try:
        cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text())
        return cfg.get("reel_voice") or {}
    except Exception:
        return {}


def english_outro(work, idx, voice):
    """the follow line in Indian English (free edge-tts voice), in a voice that matches the news voice"""
    try:
        mp3 = work / "outro_en.mp3"
        if True:
            txt = V3.OUTRO_EN
            try:      # owner 26 Nov (Trichy views test): the spoken end asks people to SEND the news (sends reach new viewers)
                cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text())
                if (cfg.get("views_test") or {}).get("enabled") and (cfg.get("reel_voice") or {}).get("outro_text"):
                    txt = str(cfg["reel_voice"]["outro_text"])
            except Exception:
                pass
            subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, "--rate=+0%", "--text", txt, "--write-media", str(mp3)], check=True, timeout=60)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                        "highpass=f=80,acompressor=threshold=0.12:ratio=3:attack=5:release=80,loudnorm=I=-16:TP=-1.5", "-ar", "22050", "-ac", "1",
                        str(work / f"line{idx}.wav")], check=True)
        print("outro spoken in English", voice)
    except Exception as e:
        print("English outro failed, keeping the Tamil line:", e)


# ---- Coimbatore 360: ONE picture per story. Each camera shot shows the same picture with its own move, so the reel never looks static.
# (zoom start, zoom end, focus x, focus y, pan px x, pan px y); pans stay inside the zoom margin so no picture edge shows
SINGLE_MOVES = [(1.06, 1.30, .50, .40, 0, 0),       # slow push-in on the subject (opening)
                (1.40, 1.14, .50, .50, 0, 0),       # pull back: the whole scene
                (1.28, 1.32, .50, .45, 200, 0),     # pan across (left -> right)
                (1.30, 1.42, .28, .36, 0, 0),       # close on the upper-left part
                (1.16, 1.24, .50, .55, 0, -150),    # tilt (top -> bottom)
                (1.28, 1.32, .50, .48, -200, 0),    # pan back (right -> left)
                (1.30, 1.42, .72, .62, 0, 0),       # close on the lower-right part
                (1.42, 1.10, .40, .45, 0, 0)]       # big pull back


def pic_layers(images):
    """the <img> layers of the reel: one picture is used as two layers, so a cut between two moves of the same picture is a
    soft cross-dissolve (like a cut between two different pictures), never a jump"""
    images = list(images or [])
    return images * 2 if len(images) == 1 else images


FIRST_CUT_S = 1.2      # owner 27 Nov evening (audit of posted reels: 0.3 s and 1.5 s showed the same frame): the first picture change


def plan_shots(n_img, content_end, snaps):
    """camera shots: 2+ pictures -> the v3 plan (pictures spread over the story); 1 picture -> a cut about every V3.CUT s
    (snapped to a word start), each cut a different move from SINGLE_MOVES, the two layers alternating"""
    if n_img != 1:
        shots = V3.plan_shots(n_img, content_end, snaps)
        if views_test_cfg().get("cycle_pictures"):      # owner 27 Nov: every cut shows another picture (was: each picture once, for a third of the reel)
            if len(shots) > 1 and shots[0]["b"] > FIRST_CUT_S + 0.3:      # owner 27 Nov evening: the first 1.5 s looked frozen - the first cut comes at 1.2 s
                shots[0]["b"] = shots[1]["a"] = FIRST_CUT_S
            for i, sh in enumerate(shots):
                sh["img"] = i % n_img
        return shots
    n = max(2, int(round(content_end / V3.CUT)))
    cuts = [0.0]
    for i in range(1, n):
        t = content_end * i / n
        near = min(snaps, key=lambda x: abs(x - t)) if snaps else t
        cuts.append(near if abs(near - t) < 0.55 and near > cuts[-1] + 0.9 else t)
    cuts.append(content_end + 5)
    shots = []
    for i in range(len(cuts) - 1):
        z0, z1, fx, fy, px, py = SINGLE_MOVES[i % len(SINGLE_MOVES)]
        shots.append({"a": round(cuts[i], 3), "b": round(cuts[i + 1], 3), "img": i % 2,
                      "z0": min(z0, V3.MAX_ZOOM), "z1": min(z1, V3.MAX_ZOOM), "fx": fx, "fy": fy, "px": px, "py": py})
    return shots


def head_icon(name):
    """owner 20 Nov: the 📰 / 📅 marks drawn as icons (an emoji font is not on every render machine); nothing if missing"""
    try:
        return R.icon(name)
    except BaseException:
        return ""


SAD_WORDS = ("உயிரிழ", "பலி", "இறப்பு", "இறந்த", "மரண", "சடலம்", "கொலை", "தற்கொலை", "விபத்து", "மூழ்கி", "துயர", "இரங்கல்", "சோகம்", "கருகி", "மாயம்")
BRIGHT_WORDS = ("திருவிழா", "விழா", "திறப்பு", "திறந்து", "தொடக்க", "வெற்றி", "சாதனை", "பரிசு", "விருது", "பதக்கம்", "கொண்டாட்ட",
                "பொங்கல்", "தீபாவளி", "மகிழ்ச்சி", "கும்பாபிஷேக", "தேரோட்ட", "பட்டமளிப்பு")


def news_mood(spec):
    """owner 3 Dec: background music by the tone of the news - sad (death / accident), bright (festival / opening / award), else soft.
    poster/config.json "music_by_mood": false switches the music off again (the earlier voice-only reels)."""
    try:
        cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8"))
    except Exception:
        cfg = {}
    if cfg.get("music_by_mood", True) is False:
        return ""
    txt = " ".join([str(spec.get("cat") or ""), str(spec.get("mini") or ""), " ".join(spec.get("hook") or [])]
                   + [str(x.get("say") or "") for x in (spec.get("sentences") or [])[:3]])
    if any(w in txt for w in SAD_WORDS):
        return "sad"
    if any(w in txt for w in BRIGHT_WORDS):
        return "bright"
    return "soft"


AI_TAG_CSS = ("#ailbl{position:absolute;right:38px;top:284px;z-index:31;display:flex;align-items:center;gap:7px;padding:7px 15px 5px 11px;"      # owner 13 Dec 09:36: back to the original size and look
              "border-radius:999px;background:rgba(7,20,51,.58);border:1.5px solid rgba(255,255,255,.5);color:#fff;"
              "font:700 21px/1 'CT','NST',sans-serif;letter-spacing:.4px;white-space:nowrap;box-shadow:0 4px 14px rgba(0,0,0,.35);pointer-events:none}"
              "#ailbl svg{flex:none;margin-top:-2px}#pin{max-width:790px}#pin span{max-width:710px}")
AI_TAG_HTML = ('<div id="ailbl"><svg viewBox="0 0 24 24" width="22" height="22"><path fill="#FFD233" d="M12 1.5l2.2 6.3 6.3 2.2-6.3 2.2L12 18.5l-2.2-6.3L3.5 10l6.3-2.2z"/>'
               '<path fill="#FFD233" d="M19 15l.9 2.6 2.6.9-2.6.9L19 22l-.9-2.6-2.6-.9 2.6-.9z"/></svg><span>AI Illustration</span></div>')


def ai_tag_on(spec):
    """owner 11 Dec: a small "AI Illustration" label under the logo while the news plays - only when the reel shows a picture the AI
    made (spec "ai_pics", set by poster/post.py from the "#ai" mark on the picture's link); config.json "reel_ai_tag": false switches it off"""
    if not (spec or {}).get("ai_pics"):
        return False
    try:
        return json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("reel_ai_tag", True) is not False
    except Exception:
        return True


def build_html(spec, shots, sents, caps, hook_end, end_t, total, page):
    logo = f"file://{R.KIT.resolve() / page['logo']}"
    foot = f"file://{(Path(__file__).resolve().parent / 'assets' / page.get('footer', 'footer_trichy.png')).as_posix()}"
    acc = accent_for(spec.get("cat", ""))
    layers = pic_layers(spec["images"])
    imgs = "".join(f'<img class="pic" id="p{i}" src="file://{Path(p).resolve()}">' for i, p in enumerate(layers))
    cards = ""
    for i, s in enumerate(sents):
        c = card_for(s.get("card") or s.get("fact"))
        s["has_card"] = bool(c)
        if c:
            cards += (f'<div class="card" id="c{i}"><div class="ico">{R.icon(c["icon"])}</div>'
                      f'<div class="tx"><div class="lb">{E(c["label"])}</div><div class="vl">{E(to_digits(c["text"]))}</div></div></div>')
    # one row per kind of fact (the longest text wins), the most useful kinds first
    best = {}
    for c in [{"icon": "location-dot", "label": "இடம்", "text": spec.get("location", "")}] + [card_for(s.get("card") or s.get("fact")) for s in sents] + list(spec.get("summary") or []):
        if c and c.get("text"):
            k = c["label"]
            if k not in best or len(c["text"]) > len(best[k]["text"]):
                best[k] = c
    ORDER = ["இடம்", "நாள்", "நேரம்", "என்ன நடந்தது", "யார்", "பலத்த காயம்", "எத்தனை பேர்", "காயமடைந்தோர்", "தொகை", "சிகிச்சை",
             "நடவடிக்கை", "கோரிக்கை", "மக்கள் புகார்", "மக்கள் கவனத்திற்கு", "முக்கிய தகவல்"]
    must = ["இடம்", "சிகிச்சை", "நடவடிக்கை", "மக்கள் கவனத்திற்கு", "தொகை", "நேரம்", "நாள்"]      # never dropped for space
    keys = sorted(best, key=lambda k: (k not in must, ORDER.index(k) if k in ORDER else 99))[:6]
    rows = [best[k] for k in sorted(keys, key=lambda k: ORDER.index(k) if k in ORDER else 99)]
    summary = "" if len(rows) < 3 else ('<div id="sum"><div class="st">' + R.icon('circle-info') + '<span>முழு விவரம்</span></div>' + "".join(
        f'<div class="row" id="r{i}">{R.icon(c["icon"])}<div class="l">{E(c["label"])}</div><div class="v">{E(to_digits(c["text"]))}</div></div>' for i, c in enumerate(rows)) + '</div>')
    cap_html = ""
    for gi, g in enumerate(caps):
        spans = "".join(f'<span id="w{gi}_{k}">{E(w[0])}</span>' for k, w in enumerate(g["words"]))
        cap_html += f'<div class="ph" id="g{gi}">{spans}</div>'
    hook = spec.get("hook") or ["", ""]
    mini = spec.get("mini") or " ".join(x for x in hook if x)
    data = json.dumps({"shots": shots, "sents": [{"a": s["a"], "b": s["b"], "card": s["has_card"]} for s in sents],
                       "caps": [{"a": g["a"], "b": g["b"], "w": [[x[1], x[2]] for x in g["words"]]} for g in caps],
                       "hook_end": hook_end, "end_t": end_t, "total": total, "n": len(layers), "single": len(spec["images"]) == 1, "clean_hook": views_test_cfg().get("clean_hook", False),
                       "cycle": bool(views_test_cfg().get("cycle_pictures")),
                       "sum_a": (sents[-2]["a"] if len(sents) > 5 else sents[-1]["a"]) if len(sents) > 3 else end_t, "rows": len(rows) if summary else 0})
    style = reel_style(spec)
    tag = ai_tag_on(spec)
    low = "#hook{top:900px}#hook .h1{font-size:88px}" if views_test_cfg().get("hook_low") else ""      # owner 27 Nov: headline under the picture's subject, not on it
    html_ = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{STYLES.get(style, "")}{low}{AI_TAG_CSS if tag else ""}</style></head><body style="--acc:{acc}">
<div id="stage">{imgs}</div><div id="shade"></div><div id="flash"></div>
<img id="plogo" src="{logo}">{AI_TAG_HTML if tag else ""}
<div id="hdr"><div><div class="nm">{page['name']}</div>
<div class="sub"><span class="tag">{E(spec.get('cat', ''))}</span><span class="dt">{head_icon('calendar-days')}{E(spec['date'])}</span></div>{('<div class="src">' + head_icon('newspaper') + E(source360.line(spec)) + '</div>') if source360.line(spec) else ''}</div></div>
<img id="foot" src="{foot}">
<div id="pin">{R.icon('location-dot')}<span>{E(spec.get('location', ''))}</span></div>
<div id="hook"><div class="h1">{E(hook[0])}</div><div class="h2">{E(hook[1])}</div>{('<div class="h3w"><span class="h3">' + E(hook[2]) + '</span></div>') if len(hook) > 2 and hook[2] else ''}</div>
<div id="mini">{E(mini)}</div>
{cards}
{summary}
<div id="cap">{cap_html}</div>
<div id="end"><img src="{logo}"><div class="e1">{E(page['tagline'])}</div><div class="e2">FOLLOW @{page['handle']}</div><div class="e4">📌 Save • தேவைப்படுவோருக்கு Share</div><div class="e3">{E(spec.get('location',''))}</div></div>
<script>
const D={data};
const cl=x=>Math.max(0,Math.min(1,x)), ease=x=>1-Math.pow(1-x,3), back=x=>{{const c=1.70158,c3=c+1;return 1+c3*Math.pow(x-1,3)+c*Math.pow(x-1,2)}};
function place(sh_,t,el,extra){{
  const dur=Math.max(0.5,sh_.b-sh_.a), tt=Math.min(t,sh_.b), pr=cl((tt-sh_.a)/Math.min(dur,2.4));
  const pe=pr<0.5?2*pr*pr:1-Math.pow(-2*pr+2,2)/2, z=sh_.z0+(sh_.z1-sh_.z0)*pe;
  el.style.transformOrigin=(sh_.fx*100)+'% '+(sh_.fy*100)+'%';
  el.style.transform='translate('+(sh_.px*(pe-0.5)+(extra||0))+'px,'+(sh_.py*(pe-0.5))+'px) scale('+(z*1.02)+')';
}}
window.renderAt=function(t){{
  let ai=D.shots.length-1; D.shots.forEach((s,i)=>{{if(t>=s.a&&t<s.b)ai=i}});
  const active=D.shots[ai], k=t-active.a, prev=ai>0?D.shots[ai-1]:null;
  // one picture (two layers of it): a soft dissolve between two camera moves - no slide, no white flash
  const TR=D.single?0.45:0.3, S=D.single?0:1, trans=(prev&&prev.img!==active.img&&k<TR)?cl(k/TR):1;
  for(let i=0;i<D.n;i++){{const e=document.getElementById('p'+i);e.style.opacity=0;e.style.zIndex=0;e.style.filter='none';}}
  const el=document.getElementById('p'+active.img); el.style.opacity=ease(trans); el.style.zIndex=2; place(active,t,el,(1-ease(trans))*90*S);
  if(trans<1){{const pe_=document.getElementById('p'+prev.img);pe_.style.opacity=1;pe_.style.zIndex=1;place(prev,t,pe_,-ease(trans)*120*S);}}
  if(t>=D.end_t)el.style.filter='blur('+(18*Math.min(1,(t-D.end_t)/0.3))+'px)';
  document.getElementById('flash').style.opacity=(!D.single&&active.a>0&&k<0.1&&prev&&prev.img!==active.img)?0.12*(1-k/0.1):0;
  // progress segments: one per sentence
  // hook: frame 1 -> hook_end, then the mini headline stays
  const h=document.getElementById('hook'), hin=back(cl(t/0.3)), hout=cl((t-(D.hook_end-0.25))/0.25);
  h.style.opacity=(t<D.hook_end)?(1-hout):0; h.style.transform='translateY('+(30*(1-Math.min(1,hin)))+'px)';
  const m=document.getElementById('mini'), min_=ease(cl((t-D.hook_end)/0.35));
  m.style.opacity=(t>=D.hook_end&&t<D.end_t)?min_:0; m.style.transform='translateX('+(-(1-min_)*60)+'px)';
  // pin + header always (until the end card)
  const live=t<D.end_t?1:0;
  ['pin','hdr','plogo'].forEach(id=>document.getElementById(id).style.opacity=live);
  const al_=document.getElementById('ailbl'); if(al_)al_.style.opacity=live;      // owner 11 Dec: "AI Illustration" - with the news, not on the end card
  document.getElementById('pin').style.transform='scale('+(0.9+0.1*back(cl(t/0.35)))+')';
  // 5W cards: with the sentence they belong to (not during the hook)
  D.sents.forEach((s,i)=>{{
    if(!s.card)return; const c=document.getElementById('c'+i);
    const a=Math.max(s.a+0.15,D.hook_end+0.1), b=s.b+0.25;
    const p=back(cl((t-a)/0.4)), out=cl((t-(b-0.2))/0.2);
    c.style.opacity=(t>=a&&t<b&&t<D.end_t)?cl(p*1.5)*(1-out):0;
    c.style.transform='translateX('+((1-Math.min(1,p))*-260)+'px)';
  }});
  // full-details summary: during the last news sentence, rows appear one by one
  const sm=document.getElementById('sum');
  if(sm){{const u=ease(cl((t-D.sum_a)/0.4)); sm.style.opacity=(t>=D.sum_a&&t<D.end_t)?u:0; sm.style.transform='translateY('+(40*(1-u))+'px)';
    for(let i=0;i<D.rows;i++){{const r=document.getElementById('r'+i), a=D.sum_a+0.25+i*0.28; r.style.opacity=cl((t-a)/0.25); r.style.transform='translateX('+(-40*(1-ease(cl((t-a)/0.3))))+'px)';}}
    if(t>=D.sum_a)document.querySelectorAll('.card').forEach(c=>c.style.opacity=0);}}
  // captions
  D.caps.forEach((g,gi)=>{{
    const ge=document.getElementById('g'+gi), on=(t>=g.a&&t<g.b)&&t<D.end_t&&(!D.clean_hook||t>=D.hook_end-0.05);      // owner 27 Nov: first seconds = picture + headline only
    ge.style.opacity=on?cl((t-g.a)/0.08):0;
    if(on){{const u=ease(cl((t-g.a)/0.2)); ge.style.transform='translateY('+(22*(1-u))+'px)';
      g.w.forEach((w,k)=>{{const sp=document.getElementById('w'+gi+'_'+k),act=(t>=w[0]&&t<w[1]);sp.className=act?'on':'';
        sp.style.transform=act?'scale(1.04)':'none';}});}}
  }});
  const e=document.getElementById('end'); e.style.opacity=ease(cl((t-D.end_t)/0.3));
  e.style.transform='scale('+(0.94+0.06*ease(cl((t-D.end_t)/0.4)))+')';
}};
function fitEl(el,maxH,min){{let fs=parseFloat(getComputedStyle(el).fontSize),n=0;while((el.scrollWidth>el.clientWidth+1||el.offsetHeight>maxH)&&fs>min&&n++<60){{fs-=2;el.style.fontSize=fs+'px';}}}}
window.fitAll=function(){{
  document.querySelectorAll('.ph').forEach(e=>fitEl(e,200,58));
  document.querySelectorAll('.card .vl').forEach(e=>fitEl(e,200,34));
  const V=(n,d)=>parseFloat(getComputedStyle(document.body).getPropertyValue(n))||d;
  fitEl(document.querySelector('#hook .h1'),V('--h1max',360),56); fitEl(document.querySelector('#hook .h2'),210,48); if(document.querySelector('#hook .h3'))fitEl(document.querySelector('#hook .h3'),150,26);
  fitEl(document.getElementById('mini'),124,30); document.querySelectorAll('#sum .v').forEach(e=>fitEl(e,104,26)); document.querySelectorAll('#sum .l').forEach(e=>fitEl(e,76,20)); fitEl(document.querySelector('#pin span'),70,28);
}};
</script></body></html>"""
    return political_layer(html_, spec, sents, hook_end, end_t)


# ---- owner 27 Nov evening: political news - the real party flag / symbol and the real photo of a leader the news names (reel/political.py)
POL_CSS = """
#pflags{position:absolute;left:48px;top:1086px;z-index:24;display:flex;gap:14px;opacity:0}
#pflags img{height:84px;width:auto;max-width:150px;border-radius:8px;border:3px solid #fff;box-shadow:0 8px 22px rgba(0,0,0,.5);background:#fff;object-fit:contain}
.plead{position:absolute;right:48px;top:900px;width:272px;z-index:24;opacity:0;background:#fff;border-radius:22px;overflow:hidden;box-shadow:0 16px 44px rgba(0,0,0,.55)}
.plead img{display:block;width:272px;height:214px;object-fit:cover;object-position:50% 22%}
.plead .nm{font:800 30px/1.2 'NST','CT';color:var(--navy);padding:10px 14px 4px;text-align:center}
.plead .cr{font:600 15px/1.25 'NST','CT';color:#6B7280;padding:0 10px 8px;text-align:center;overflow-wrap:anywhere}
"""


def political_cfg():
    try:
        return bool(json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("political_assets"))
    except Exception:
        return False


def political_layer(html_, spec, sents, hook_end, end_t):
    """the flags (from 0.3 s, small, bottom left) and a leader's photo card (right, while a sentence names the leader) laid over
    the finished page; the page unchanged when nothing matches, the switch is off, or anything is unexpected"""
    try:
        if not political_cfg() or "window.renderAt" not in html_ or html_.count("</body>") != 1:
            return html_
        import political
        text = " ".join([str(x) for x in (spec.get("hook") or [])] + [str(spec.get("mini") or "")] + [str(s.get("say") or "") for s in sents])
        flags, leads = political.for_reel(text)
        if not flags and not leads:
            return html_
        h = ""
        if flags:
            h += '<div id="pflags">' + "".join(f'<img src="file://{Path(f["path"]).resolve()}">' for f in flags) + "</div>"
        win = []
        for li, ld in enumerate(leads[:2]):
            cr = political.short_credit(ld) if political.needs_credit(ld) else ""
            h += (f'<div class="plead" id="pl{li}"><img src="file://{Path(ld["path"]).resolve()}" style="object-position:{political.FOCUS.get(ld["key"], "50% 22%")}"><div class="nm">{E(political.LEADER_NAME.get(ld["key"], ""))}</div>'
                  + (f'<div class="cr">{E(cr)}</div>' if cr else "") + "</div>")
            w = [[s["a"], s["b"] + 0.3] for s in sents if political.mentions(str(s.get("say") or ""), ld["key"])]
            win.append(w or [[hook_end, hook_end + 4.0]])      # named only in the headline: shown right after the big headline
        if len(win) > 1:      # two leaders never at the same time: the second waits for the first
            win[1] = [w for w in win[1] if not any(a < w[1] and w[0] < b for a, b in win[0])] or []
        js = ("<script>(function(){const old=window.renderAt;const W=" + json.dumps(win) + ";"
              "window.renderAt=function(t){old(t);try{const cl=x=>Math.max(0,Math.min(1,x));"
              "const sumA=(D.sum_a&&D.rows)?D.sum_a:D.end_t, live=t<sumA&&t<D.end_t;"
              "const f=document.getElementById('pflags'); if(f){f.style.opacity=live?cl((t-0.3)/0.3):0;}"
              "W.forEach((w,i)=>{const e=document.getElementById('pl'+i); if(!e)return; let o=0;"
              "w.forEach(([a,b])=>{const s=Math.max(a,D.hook_end); if(t>=s&&t<b) o=Math.max(o,cl((t-s)/0.3)*cl((b-t)/0.25));});"
              "e.style.opacity=live?o:0; e.style.transform='translateX('+((1-o)*60)+'px)';});"
              "}catch(e){}};})();</script>")
        print("political pictures:", [f.get("commons") for f in flags], [ld["key"] for ld in leads[:2]])
        return html_.replace("</style>", POL_CSS + "</style>", 1).replace("</body>", h + js + "</body>", 1)
    except Exception as e:
        print("political pictures skipped (the reel is fine):", str(e)[:150])
        return html_


def cut_box(spec, sents):
    """owner 14 Dec (the power-cut format): the small on-screen box under the time - 'X துணை மின் நிலையம், Y துணை மின் நிலையம்', taken
    from the voice's own '<X> துணை மின் நிலையம்.' sentences (on screen only, no new fact); '' for any other news"""
    if (spec or {}).get("box"):
        return str(spec["box"])
    names = []
    for s in sents or []:
        m = re.fullmatch(r"\s*([\u0B80-\u0BFF. ]{2,40}?)\s*துணை\s*மின்\s*நிலையம்\s*[.:]?\s*", str(s.get("say") or ""))
        if m and m.group(1).strip(" .") not in names:
            names.append(m.group(1).strip(" ."))
    if not names:
        return ""
    try:
        poster = str(Path(__file__).resolve().parent.parent / "poster")
        if poster not in sys.path:
            sys.path.append(poster)
        import freshness
        if not freshness.is_power_cut(spec.get("cat"), spec.get("mini"), *(spec.get("hook") or [])):
            return ""
    except Exception:
        pass
    return ", ".join(f"{n} துணை மின் நிலையம்" for n in names)


def max_seconds(spec=None):
    """60 s for a reel; owner 30 Oct: a power-cut notice (every area read out) may run to config "power_cut" max_seconds (88 s,
    under verify.py's 90 s check)"""
    try:
        cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text())
    except Exception:
        return 90.0
    limit = float(cfg.get("reel_max_seconds", 90))
    if spec:
        poster = str(Path(__file__).resolve().parent.parent / "poster")
        if poster not in sys.path:
            sys.path.append(poster)
        import freshness
        if freshness.is_power_cut(spec.get("cat"), spec.get("mini"), *(spec.get("hook") or [])):
            limit = float((cfg.get("power_cut") or {}).get("max_seconds") or limit)
    return limit


def fit_max(work, n, lead, gap, limit=None):
    """owner 28 Oct: a reel is at most 90 s. Never cut a fact - when the full news runs longer, the news lines (not the
    English outro) are read a little faster, at most 1.2x"""
    limit = limit or max_seconds()
    durs = [V3.wav_dur(work / f"line{i}.wav") for i in range(n)]
    pauses = lead + sum(V3.PAUSE if i == n - 2 else (0.55 if i == 0 else gap) for i in range(n - 1))
    total = sum(durs) + pauses + 2.4
    if total <= limit + 0.5:
        return 1.0
    news = sum(durs[:-1])
    f = min(1.2, news / max(1.0, news - (total - limit)))
    for i in range(n - 1):
        wav, tmp = work / f"line{i}.wav", work / f"line{i}_fit.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", f"atempo={f:.3f}", str(tmp)], check=True)
        tmp.replace(wav)
    print(f"reel {total:.1f}s is over {limit:.0f}s: news voice read {f:.2f}x faster (nothing cut)")
    return f


def main(spec_path, out_mp4, page_key="trichy"):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
    import names      # owner 2 Nov: screen abbreviations (names.latin_abbr) - the voice functions import it on their own
    R.PAGE = R.PAGES.get(page_key, R.PAGES["trichy"]); R.LOGO = R.KIT / R.PAGE["logo"]      # one page only (no second page)
    spec = json.loads(Path(spec_path).read_text())
    work = Path(out_mp4).with_suffix("")
    work = work.parent / (work.name + "_work"); work.mkdir(parents=True, exist_ok=True)
    sents, outro = spec["sentences"], spec["outro"]
    new, prev_say, prev_cap = [], "", ""
    for x in sents:      # owner 14 Dec: phone numbers are dropped; a date without a month takes the previous sentence's month
        say0, cap0 = strip_phones(x["say"]), strip_phones(x.get("caption", x["say"]))
        if not say0.strip():
            continue
        say, cap = everyday(fix_dates(say0, ctx=prev_say)), everyday(fix_dates(cap0, ctx=prev_cap))
        new.append(dict(x, say=say, caption=cap))
        prev_say, prev_cap = say, cap
    sents = new or sents
    # owner 27 Oct: the on-screen cards use the same everyday words as the voice (headline, number line, fact cards, summary)
    spec["hook"] = [everyday(h) for h in (spec.get("hook") or ["", ""])]
    try:      # owner 14 Dec: a power cut shows its substations in a small box under the time (never spoken twice)
        box_ = cut_box(spec, sents)
        if box_:
            spec["hook"] = (spec["hook"] + ["", ""])[:2] + [box_]
    except Exception as e:
        print("power-cut box skipped:", str(e)[:100])
    if spec.get("mini"):
        spec["mini"] = everyday(spec["mini"])
    for x in sents:
        for k in ("fact", "card"):
            v = x.get(k)
            if isinstance(v, str):
                x[k] = everyday(fix_dates(v))
            elif isinstance(v, dict) and v.get("text"):
                x[k] = dict(v, text=everyday(fix_dates(v["text"])))
    if spec.get("summary"):
        spec["summary"] = [dict(r, text=everyday(r.get("text", ""))) if isinstance(r, dict) else r for r in spec["summary"]]
    if abbr_on():      # owner 2 Nov: the screen shows MLA / LPG / DSP in English letters (the voice still says them in Tamil)
        spec["hook"] = [names.latin_abbr(h) for h in spec["hook"]]
        if spec.get("mini"):
            spec["mini"] = names.latin_abbr(spec["mini"])
        for x in sents:
            for k in ("fact", "card"):
                v = x.get(k)
                if isinstance(v, str):
                    x[k] = names.latin_abbr(v)
                elif isinstance(v, dict) and v.get("text"):
                    x[k] = dict(v, text=names.latin_abbr(v["text"]))
        if spec.get("summary"):
            spec["summary"] = [dict(r, text=names.latin_abbr(r.get("text", ""))) if isinstance(r, dict) else r for r in spec["summary"]]
    punch = everyday(punch_line(spec)) if punch_on() else ""
    if punch and sents and repeats(punch, sents[0]["say"]):
        print("opening: the one-line story already says it - read at once with the big headline (no double reading):", punch)
        punch = ""
    if punch:      # owner 27 Oct (change 1): the most striking fact is SPOKEN first (~2 s) while the big headline + number are on screen
        sents = [{"say": punch, "caption": punch, "fact": ""}] + sents
        print("opening punch line:", punch)
    short_end = str(views_test_cfg().get("end_line_ta") or "").strip().replace("{town}", share_town(spec))
    if short_end:      # owner 27 Nov: ONE short Tamil share + follow line (was Tamil follow + English share line = a 6 s still end card)
        outro = dict(outro, say=short_end)
    texts = [s["say"] for s in sents] + [outro["say"]]
    gap, lead = 0.16, 0.08
    if os.environ.get("REUSE_VOICE") == "1" and all((work / f"line{i}.wav").exists() for i in range(len(texts))):
        print("voice of an earlier render reused (design comparison: same story, same voice)")
    else:
        vs, _ = pick_voice(spec)      # always Valluvar (free)
        vs = ab_voice(vs, spec.get("story"))      # owner 13 Dec: the A/B voice test when reel_voice.ab is set
        used = ""
        if os.environ.get("PREVIEW_TTS") == "edge" or vs.get("engine") == "edge":
            try:
                edge_lines(work, texts, vs.get("voice", "ta-IN-ValluvarNeural"), vs.get("rate", "+8%"), vs.get("pitch", "+0Hz"))
                used = "edge"
                print("news voice:", vs.get("voice", "ta-IN-ValluvarNeural"), vs.get("rate", ""), vs.get("pitch", ""))
            except Exception as e:
                print("news voice not available, using the AI4Bharat voice instead:", str(e)[:120])
        if not used:
            (work / "lines.json").write_text(json.dumps(texts, ensure_ascii=False))
            subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "tts.py"), str(work / "lines.json"), str(work), spec.get("voice", "female")], check=True)
        if not short_end:
            english_outro(work, len(texts) - 1, vs.get("outro_voice", "en-IN-PrabhatNeural") if used else "en-IN-NeerjaNeural")
    fit_max(work, len(texts), lead, gap, max_seconds(spec))
    starts, ends, t = [], [], lead
    for i in range(len(texts)):
        d = V3.wav_dur(work / f"line{i}.wav")
        starts.append(round(t, 3)); ends.append(round(t + d, 3))
        t += d + (V3.PAUSE if i == len(texts) - 2 else (0.55 if i == 0 else gap))      # a beat after the one-line story, then the full news
    total = round(ends[-1] + 0.35, 3)      # owner 13 Dec: the reel ends 0.35 s after the follow line
    end_t = round(max(ends[-2] + 0.12, total - end_card_s()), 3)      # the end card at most end_card_s (1.8 s); the follow line may start before it
    V3.CHIME_T = end_t
    R.make_voice_track(work, texts, starts, total)
    for i, s in enumerate(sents):
        s["a"], s["b"] = starts[i], ends[i]
    caps = []
    for i, s in enumerate(sents):
        wt = voice_word_times(work, i, to_digits(s["say"]), starts[i], ends[i]) or V3.word_times(to_digits(s["say"]), starts[i], ends[i])
        if abbr_on():
            wt = names.latin_abbr_words(wt)      # subtitles only - the voice track is already made from s["say"]
        for g in phrases(wt):
            caps.append({"a": g[0][1], "b": g[-1][2], "words": g})
    if short_end and end_t > starts[-1] + 0.5:      # owner 27 Nov: the share line is on screen too (most viewers watch without sound)
        for g in phrases(V3.word_times(to_digits(texts[-1]), starts[-1], ends[-1])):
            caps.append({"a": g[0][1], "b": g[-1][2], "words": g})
    snaps = [w[1] for g in caps for w in g["words"]]
    shots = plan_shots(len(spec["images"]), end_t, snaps)
    hook_end = max(2.6, min(6.0, ends[0] + 0.3))      # the hook stays while the one-line story is spoken
    try:      # owner 27 Nov: the big headline stays at most hook_max_s (the same still screen for 5-6 s lost viewers); captions follow at once
        hm = float(views_test_cfg().get("hook_max_s") or 0)
        if hm:
            hook_end = max(2.2, min(hm, hook_end))
    except (TypeError, ValueError):
        pass
    V3.MUSIC_MOOD = news_mood(spec)
    print("background music:", V3.MUSIC_MOOD or "off")
    V3.build_audio(work, starts, shots, [dict(s, fact="") for s in sents], total)
    page = work / "reel4.html"
    page_html = reader360.add(live360.add(clock360.add(build_html(spec, shots, sents, caps, hook_end, end_t, total, R.PAGE)), spec), spec, work)
    print("reel design: A")
    page.write_text(page_html)
    if os.environ.get("PROMO_JSON"):      # owner 20 Nov: the approved sponsor ad (poster/promo.py chose it; never stops the reel)
        try:
            import promo360
            page.write_text(promo360.add(page.read_text(), json.loads(Path(os.environ["PROMO_JSON"]).read_text(encoding="utf-8"))))
        except Exception as e:
            print("promotion not added (the reel is made without it):", str(e)[:150])
    else:      # owner 11 Dec: the page's own "advertise with us" banner on power-cut reels (config.json powercut_ad; never with a sponsor ad)
        try:
            import adbanner360
            cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text())
            if adbanner360.wanted(cfg, page_key, spec):
                page.write_text(adbanner360.add(page.read_text()))
                print("advertise-with-us banner added (power-cut reel)")
        except Exception as e:
            print("banner not added (the reel is made without it):", str(e)[:150])
    nframes = int(math.ceil(total * FPS))
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                            "-i", str(work / "mix.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)], stdin=subprocess.PIPE)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.goto(page.resolve().as_uri())
        pg.wait_for_function("document.fonts.status==='loaded'")
        pg.evaluate("document.fonts.ready")
        pg.evaluate("fitAll()")
        for f in range(nframes):
            pg.evaluate(f"renderAt({f / FPS})")
            enc.stdin.write(pg.screenshot(type="jpeg", quality=95))
            if f % 150 == 0:
                print(f"frame {f}/{nframes}", flush=True)
        pg.evaluate("renderAt(0.9)")
        pg.evaluate("var c=document.getElementById('cap');if(c)c.style.display='none';var h=document.getElementById('hook');if(h)h.style.opacity=1;")
        pg.screenshot(path=str(Path(out_mp4).with_name(Path(out_mp4).stem + "_cover.jpg")), type="jpeg", quality=95)
        b.close()
    enc.stdin.close()
    rc = enc.wait()
    if rc:      # owner 2 Nov (review): a failed encode must fail here, not later as an unclear 'Build failed'
        raise SystemExit(f"ffmpeg encoder failed (exit {rc})")
    print(f"done {out_mp4} {total:.1f}s")
    try:      # owner 26 Nov: the voice and length of this reel, kept with the post for the views test (poster/insights)
        Path(out_mp4).with_suffix(".meta.json").write_text(json.dumps({"voice": (locals().get("vs") or {}).get("voice", "recorded"),
                                                                   "secs": round(total, 1), "words": sum(len(str(x["say"]).split()) for x in sents),
                                                                   "design": reel_style(spec), "look": locals().get("look", "A"), "music": V3.MUSIC_MOOD, "pictures": len(spec.get("images") or [])}))
    except Exception as e:
        print("reel meta not saved:", str(e)[:100])


if __name__ == "__main__":
    main(*sys.argv[1:])
