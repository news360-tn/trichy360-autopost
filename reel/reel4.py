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
# owner 19 Dec: the round news reader (the reader360 module) is taken off every reel; reels go on as before without him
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
#hdr{position:absolute;left:64px;top:226px;z-index:30;display:flex;align-items:center;gap:22px}      /* owner 22 Dec phase 2: below Instagram's top bar (0-220 px) */
#plogo{position:absolute;right:64px;top:228px;width:112px;height:112px;border-radius:50%;border:4px solid #fff;z-index:30;box-shadow:0 8px 24px rgba(0,0,0,.5)}
#foot{position:absolute;left:44px;bottom:28px;width:300px;height:auto;z-index:35;pointer-events:none;opacity:.92}
#hdr .nm{font:800 50px/1.05 'BT','NST';text-shadow:0 3px 12px rgba(0,0,0,.7)}
#hdr .l1{display:flex;align-items:center;gap:16px}#hdr .l1 .nm{flex:none}#hdr .l1 .tag{flex:none;margin-top:-4px}      /* name + category on one line */
#hdr .sub{display:flex;align-items:center;gap:12px;margin-top:6px;font:700 30px 'NST','CT';color:#E8ECF5;text-shadow:0 2px 8px rgba(0,0,0,.8)}
#hdr .tag{background:var(--acc);color:#fff;padding:4px 16px 0;border-radius:8px;font:800 28px 'NST','CT'}
/* location pin (frame 1) */
#pin{position:absolute;left:64px;top:334px;z-index:30;display:flex;align-items:center;gap:14px;max-width:860px;background:rgba(255,255,255,.96);color:var(--navy);
  padding:12px 28px 8px 18px;border-radius:999px;font:800 40px/1.2 'NST','CT';box-shadow:0 10px 30px rgba(0,0,0,.45)}
#pin .ic{font-size:40px;color:var(--acc);flex:none;margin-top:-4px}
#pin span{display:block;white-space:normal;overflow-wrap:break-word;max-width:800px;line-height:1.25}
/* hook (first seconds) */
#hook{position:absolute;left:64px;right:170px;top:560px;z-index:22;text-align:left;opacity:0}
#hook .h1{font:900 104px/1.1 'CT','NST';color:#fff;-webkit-text-stroke:14px #000;paint-order:stroke fill;text-shadow:0 10px 30px rgba(0,0,0,.5)}
#hook .h2{display:inline-block;margin-top:22px;font:900 84px/1.15 'CT','NST';color:var(--navy);background:var(--yellow);padding:10px 26px 0;border-radius:14px;box-shadow:0 12px 34px rgba(0,0,0,.45)}
/* owner 14 Dec: a power cut's small box of the substations under the time (on screen only) */
#hook .h3w{margin-top:18px}
#hook .h3{display:inline-block;max-width:100%;font:800 40px/1.3 'NST','CT';color:#fff;background:rgba(8,18,40,.86);padding:10px 22px 6px;border-radius:12px;border:3px solid var(--yellow);box-shadow:0 10px 28px rgba(0,0,0,.45)}
/* persistent mini headline after the hook */
#mini{position:absolute;left:64px;right:150px;top:424px;z-index:22;opacity:0;font:800 46px/1.28 'NST','CT';color:#fff;
  border-left:10px solid var(--yellow);padding:4px 0 0 22px;text-shadow:0 3px 14px rgba(0,0,0,.85)}
/* 5W fact cards */
.card{position:absolute;left:64px;top:640px;width:800px;z-index:23;opacity:0;display:flex;align-items:stretch;background:#fff;border-radius:26px;
  box-shadow:0 18px 50px rgba(0,0,0,.5);overflow:hidden}
.card .ico{flex:none;width:150px;display:flex;align-items:center;justify-content:center;background:var(--acc);color:#fff;font-size:72px}
.card .tx{padding:22px 30px 16px;display:flex;flex-direction:column;justify-content:center;gap:4px;min-width:0;flex:1 1 auto}
.card .lb{font:800 30px 'NST','CT';color:var(--acc);letter-spacing:.5px}
.card .vl{font:800 52px/1.25 'NST','CT';color:var(--navy);overflow-wrap:break-word;word-break:normal}
/* captions: whole phrases, outlined, in the safe zone above Instagram's caption */
#cap{position:absolute;left:80px;right:170px;top:1190px;height:330px;z-index:25}
.ph{position:absolute;left:0;right:0;bottom:0;text-align:left;font:800 70px/1.3 'CT','NST';color:#fff;opacity:0;-webkit-text-stroke:12px #000;paint-order:stroke fill;text-shadow:0 6px 18px rgba(0,0,0,.6)}
.ph span{display:inline-block;transform-origin:50% 70%;margin-right:.32em}      /* owner 27 Nov: .22em ran Tamil words together */
.ph span.on{color:var(--yellow)}
/* full-details summary (last news sentence): every key fact in one place - people pause on it or screenshot it */
#sum{position:absolute;left:64px;right:64px;top:540px;z-index:24;opacity:0;background:rgba(255,255,255,.97);border-radius:30px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.55)}
#sum .st{background:var(--acc);color:#fff;font:900 46px 'CT','NST';padding:18px 34px 10px;display:flex;align-items:center;gap:16px}
#sum .st .ic{font-size:42px;margin-top:-6px}
#sum .row{display:flex;align-items:center;gap:22px;padding:14px 30px 8px;border-top:2px solid #E6E9F0;opacity:0}
#sum .row .ic{flex:none;font-size:42px;color:var(--acc);margin-top:-6px}
#sum .row .l{flex:none;width:200px;font:800 30px/1.2 'NST','CT';color:#6B7280;overflow:hidden}
#sum .row .v{font:800 44px/1.3 'NST','CT';color:var(--navy)}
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
#hdr .src{margin-top:0;max-width:540px}
#hdr .sub .ic,#hdr .src .ic{width:.9em;height:.9em;color:#FFD233;fill:#FFD233;flex:none;display:block}
#end .send{display:flex;align-items:center;gap:24px;background:#fff;color:var(--navy);padding:22px 40px 16px;border-radius:28px;font:900 58px/1.2 'CT','NST';box-shadow:0 14px 40px rgba(0,0,0,.5)}
#end .send .ic{font-size:64px;color:var(--acc);flex:none;margin-top:-6px}
#end .fol{display:flex;align-items:center;gap:18px;background:var(--acc);font:900 52px 'CT','NST';padding:16px 44px 10px;border-radius:999px}
#end .fol .ic{font-size:46px;margin-top:-6px}
#end .pl{font:800 44px 'NST','CT';color:var(--yellow)}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}      /* owner 19 Dec audit: a 3-line one-line story ran into the fact cards */
"""

STYLES = {"A": ""}
# owner 18 Dec: the 2nd live design - red / yellow / black / white over the full picture (reels take turns: A, FULL, FULLG)
STYLES["FULL"] = """
body{--h1max:200;--h1min:48;--h2min:38;--hookbot:1630;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 52%,rgba(0,0,0,.55) 68%,rgba(0,0,0,.82) 100%)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FFD233;color:#0A0A0A;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#hook{top:1080px;right:170px}
#hook .h1{font:800 78px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:0 4px 14px rgba(0,0,0,.9);color:#fff}
#hook .h2{background:#FFD233;color:#0A0A0A;font:800 60px/1.2 'BT','NST';border-radius:0;clip-path:polygon(0 0,100% 0,96% 100%,0 100%);padding:10px 50px 8px 26px}
#mini{top:424px;background:#D7191F;border-left:10px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px;background:#fff}.card .ico{background:#D7191F}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{top:1420px;height:200px}
.ph{-webkit-text-stroke:0;text-shadow:0 3px 12px rgba(0,0,0,.95),0 0 24px rgba(0,0,0,.6);font:800 58px/1.3 'BT','NST';color:#fff}
.ph span.on{color:#FFD233}
#sum{background:#fff}#sum .st{background:#D7191F;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}
#end{background:rgba(5,5,5,.82)}#end .fol{background:#D7191F}#end .pl,#end .e3{color:#FFD233}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""
# owner 18 Dec: the 3rd live design - the green / orange colours over the full picture
STYLES["FULLG"] = """
body{--h1max:200;--h1min:48;--h2min:38;--hookbot:1630;--acc:#FF7A00 !important;--yellow:#FFB020;--navy:#0B3D38}
#shade{background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.15) 18%,rgba(0,0,0,0) 34%,rgba(0,0,0,0) 52%,rgba(11,61,56,.55) 68%,rgba(8,48,44,.85) 100%)}
#hdr .nm{font:800 52px/1.05 'BT','NST'}
#pin{background:#FF7A00;color:#fff;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#fff}
#hook{top:1080px;right:170px}
#hook .h1{font:800 78px/1.2 'BT','NST';-webkit-text-stroke:0;text-shadow:0 4px 14px rgba(0,0,0,.9);color:#fff}
#hook .h2{background:#FF7A00;color:#fff;font:800 60px/1.2 'BT','NST';border-radius:0;clip-path:polygon(0 0,100% 0,96% 100%,0 100%);padding:10px 50px 8px 26px}
#mini{top:400px;background:#0F766E;border-left:10px solid #FF7A00;padding:12px 26px 4px 22px;border-radius:0 18px 18px 0;text-shadow:none;font:800 44px/1.3 'BT','NST'}
.card{border-radius:20px}.card .ico{background:linear-gradient(180deg,#FF7A00,#E85D00)}.card .lb{color:#0F766E;font-family:'BT','NST'}.card .vl{color:#0B3D38}
#cap{top:1420px;height:200px}
.ph{-webkit-text-stroke:0;text-shadow:0 3px 12px rgba(0,0,0,.95),0 0 24px rgba(0,0,0,.6);color:#fff;font:800 58px/1.3 'BT','NST'}
.ph span.on{color:#FFB020}
#sum .st{background:#0F766E;font-family:'BT','NST'}#sum .row .ic{color:#FF7A00}
#end{background:rgba(11,61,56,.82)}#end .fol{background:#FF7A00}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#sum{top:580px}
"""      # owner 18 Dec: only the live design A; the unused designs (B, C, P, colour looks, news themes) were removed
# owner 19 Dec: the 4th live design D - white header and footer bands, picture in the middle, red outline with yellow corners
STYLES["D"] = """
body{--h1max:150;--h1min:40;--hookbot:1630;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:382px;z-index:6;background:#fff;border-bottom:12px solid #D7191F;box-shadow:0 6px 0 #F2B705}
#stage::after{content:"";position:absolute;left:0;right:0;top:1322px;bottom:0;z-index:6;background:#fff;border-top:12px solid #D7191F;box-shadow:0 -6px 0 #F2B705}
#hdr .nm{font:800 54px/1.05 'BT','NST';color:#D7191F;text-shadow:none}
#hdr .sub{color:#0A0A0A;text-shadow:none}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 40px/1.2 'BT','NST'}#pin .ic{color:#D7191F}
#mini{top:412px;left:64px;right:64px;box-shadow:0 10px 26px rgba(0,0,0,.3);background:#D7191F;color:#fff;border-left:12px solid #FFD233;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
#hook{top:1368px;left:64px;right:170px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#D7191F;color:#fff;font:800 34px/1.2 'BT','NST';padding:8px 24px 2px 16px}
#hook .h1{display:block;font:800 60px/1.12 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#0A0A0A;background:none;padding:10px 18px 0}
#hook .h2{display:inline-block;margin:6px 0 0 18px;border-radius:0;background:#FFD233;color:#0A0A0A;font:800 44px/1.2 'BT','NST';padding:10px 26px 2px;box-shadow:none;border-left:10px solid #D7191F}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:80px;right:170px;top:1392px;height:240px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 62px/1.3 'BT','NST';color:#0A0A0A;background:none;padding:0;box-shadow:none}
.ph span.on{color:#fff;background:#D7191F;padding:0 10px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#sum{top:580px}#sum{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:#D7191F;z-index:44}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
body::after{display:none}      /* owner 19 Dec audit: Instagram's full view cut the edge frame - no frame */
body::before{display:none}
#foot{bottom:52px !important}
.pic{top:374px;height:978px}      /* owner 19 Dec: the picture sits in the window between the bands (30 px under each band for the camera moves) */
"""
# owner 19 Dec: the 5th live design E - the same layout with red bands, yellow outline, white corners
STYLES["E"] = """
body{--h1max:150;--h1min:40;--hookbot:1630;--acc:#D7191F !important;--yellow:#FFD233;--navy:#0A0A0A}
#shade{background:none}
#stage::before{content:"";position:absolute;left:0;right:0;top:0;height:382px;z-index:6;background:linear-gradient(180deg,#B3121A,#8E0C14);border-bottom:10px solid #F2B705;box-shadow:none}      /* softer red (owner 19 Dec: too bright) */
#stage::after{content:"";position:absolute;left:0;right:0;top:1322px;bottom:0;z-index:6;background:linear-gradient(180deg,#8E0C14,#B3121A);border-top:10px solid #F2B705;box-shadow:none}
#hdr .nm{font:800 54px/1.05 'BT','NST';color:#fff;text-shadow:none}
#hdr .sub{color:#fff;text-shadow:none}#hdr .sub .tag{background:#fff;color:#D7191F}#hdr .src{color:#0A0A0A;background:#FFD233}
#pin{top:318px;background:none;color:#0A0A0A;border-radius:0;border:0;padding:0;box-shadow:none;font:800 40px/1.2 'BT','NST';color:#fff}#pin .ic{color:#FFD233}
#mini{top:412px;left:64px;right:64px;box-shadow:0 10px 26px rgba(0,0,0,.3);background:#fff;color:#0A0A0A;border-left:12px solid #D7191F;padding:12px 26px 4px 22px;border-radius:0;text-shadow:none;font:800 42px/1.3 'BT','NST'}
#hook{top:1368px;left:64px;right:170px}
#hook::before{content:"முக்கியச் செய்தி";display:inline-block;background:#FFD233;color:#0A0A0A;font:800 34px/1.2 'BT','NST';padding:8px 24px 2px 16px}
#hook .h1{display:block;font:800 60px/1.12 'BT','NST';-webkit-text-stroke:0;text-shadow:none;color:#fff;background:none;padding:10px 18px 0}
#hook .h2{display:inline-block;margin:6px 0 0 18px;border-radius:0;background:#fff;color:#0A0A0A;font:800 44px/1.2 'BT','NST';padding:10px 26px 2px;box-shadow:none;border-left:10px solid #FFD233}
.card{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}.card .ico{background:#D7191F;color:#fff}.card .lb{color:#D7191F;font-family:'BT','NST'}.card .vl{color:#0A0A0A}
#cap{left:80px;right:170px;top:1392px;height:240px}
.ph{text-align:left;-webkit-text-stroke:0;text-shadow:none;font:800 62px/1.3 'BT','NST';color:#fff;background:none;padding:0;box-shadow:none}
.ph span.on{color:#0A0A0A;background:#FFD233;padding:0 10px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
#sum{top:580px}#sum{border-radius:0;background:#fff;border-bottom:6px solid #D7191F;box-shadow:0 12px 30px rgba(0,0,0,.25)}#sum .st{background:#D7191F;color:#fff;font-family:'BT','NST'}#sum .row .ic{color:#D7191F}#sum .row .v{color:#0A0A0A}#sum .row .l{color:#0A0A0A}
#end{background:#D7191F;z-index:44}#end .fol{background:#FFD233;color:#0A0A0A;border-radius:0}#end .e2{background:#fff;color:#D7191F}#end .e3{color:#FFD233}
#end .e4,#end .e5{background:#fff;color:#0A0A0A}
#mini{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
body::after{display:none}      /* owner 19 Dec audit: Instagram's full view cut the edge frame - no frame */
body::before{display:none}
#foot{bottom:52px !important}
.pic{top:374px;height:978px}      /* owner 19 Dec: the picture sits in the window between the bands (30 px under each band for the camera moves) */
"""
ST_IMPORTANT = ("விபத்து", "குற்ற", "மின்தடை", "மின் தடை", "எச்சரிக்கை", "வானிலை", "காவல்", "உயிரிழ", "கொலை", "திருட்டு", "தீ ")


def st_label(spec):
    """owner 19 Dec: the tab says what kind of news it is - முக்கியச் செய்தி only for urgent news, else the category (விளையாட்டு செய்தி ...)"""
    cat = str((spec or {}).get("cat") or "").strip()
    if not cat or any(k in cat for k in ST_IMPORTANT):
        return "முக்கியச் செய்தி"
    if cat.endswith(("செய்தி", "விவகாரம்", "அறிவிப்பு")):
        return cat
    return (cat[:-2] if cat.endswith("ம்") else cat) + " செய்தி"


# owner 19 Dec: in D and E the headline and the captions share the footer band - captions wait until the headline is gone
HOOK_CLEAN = {"A", "D", "E", "FULL", "FULLG"}      # owner 19 Dec night: one thing on screen at a time - A too;      # owner 19 Dec review: a long FULL / FULLG headline ran into the captions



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


# owner 19 Dec night: the design suits the news (mood from newsmusic.mood_for - the same mood the music takes):
#   death / condolence  -> calm, sober designs (white window D, soft FULLG) - never the loud red ones
#   crime / accident    -> urgent red designs (FULL, E, A)
#   camp / jobs / scheme-> clear "information" designs (D, FULLG, A)
#   the rest            -> every design takes turns; a power cut keeps its own design H (A + the power-cut look)
# poster/config.json "design_fit" {mood: [letters]} overrides a list; "design_fit": false turns the matching off
DESIGN_FIT = {"gentle": ["D", "FULLG"], "serious": ["FULL", "E", "A"], "info": ["D", "FULLG", "A"]}


def design_mood(spec):
    """the mood of the news (alert / gentle / serious / info / calm) from its category, one-line story and headline; "" when unknown"""
    try:
        import newsmusic
        return newsmusic.mood_for(" ".join(str(x) for x in [(spec or {}).get("cat"), (spec or {}).get("mini"), *((spec or {}).get("hook") or [])] if x))
    except Exception:
        return ""


def fit_pool(pool, spec, cfg):
    """the designs of the pool that suit this news (the whole pool when none of them does, or the matching is off)"""
    fit = cfg.get("design_fit", True)
    if fit is False:
        return pool
    table = dict(DESIGN_FIT)
    if isinstance(fit, dict):
        table.update({k: v for k, v in fit.items() if isinstance(v, list)})
    mood = design_mood(spec)
    want = table.get(mood)
    if not want:
        return pool
    got = [x for x in pool if x in want]
    if got:
        print(f"design fit: {mood} news -> {'/'.join(got)}")
    return got or pool


WINDOW_DESIGNS = ("D", "E")      # owner 19 Dec: PC shows the middle of the picture in a wide card
_KEEP = set()      # specs whose design A must stay (power cut, no power-cut test)


def pic_shape(paths):
    """owner 19 Dec: "window" for a wide picture (made for D / E), "tall" for a 9:16 one, "" for a square or unknown one"""
    try:
        from PIL import Image
        with Image.open(str(list(paths)[0])) as im:
            w, h = im.size
    except Exception:
        return ""
    r = w / h
    return "window" if r >= 1.08 else ("tall" if r <= 0.8 else "")


def story_number(spec):
    """the news number at the end of the story id (RN-583 -> 583), or None - the design of a reel follows it, so the reels made in
    one run take turns even before any of them is posted"""
    import re as _re
    m = _re.search(r"(\d+)\s*$", str((spec or {}).get("story") or ""))
    return int(m.group(1)) if m else None


def design_order(cfg):
    """owner 19 Dec: poster/config.json "reel_designs" - each design's letter, name and "on"; the rotation takes the ones that are on
    (in that order). Without it, the old "reel_rotation" list."""
    ds = cfg.get("reel_designs")
    if isinstance(ds, dict) and ds:
        on = [k for k, v in ds.items() if k in STYLES and (not isinstance(v, dict) or v.get("on", True) is not False)]
        if on:
            return on
    return [x for x in (cfg.get("reel_rotation") or []) if x in STYLES]


DESIGN_DIR = Path(__file__).resolve().parent.parent / "poster" / "posted" / "design"      # owner 20 Dec: one empty file per reel
_DESIGN_HOME = DESIGN_DIR


def _nid(spec):
    import re as _re
    return _re.sub(r"[^A-Za-z0-9-]", "", str((spec or {}).get("story") or ""))[:24]


def last_design(spec):
    """owner 20 Dec: the design of the latest reel of another news (from poster/posted/design), "" when none"""
    if os.environ.get("PYTEST_CURRENT_TEST") and DESIGN_DIR == _DESIGN_HOME:
        return ""      # the tests' design turns must not depend on the reels the posting jobs saved
    try:
        me = _nid(spec)
        for n in sorted((f.name for f in DESIGN_DIR.glob("*--*.txt")), reverse=True):
            head, d = n[:-4].rsplit("--", 1)
            if not me or not head.endswith("-" + me):
                return d
    except Exception:
        pass
    return ""


def keep_design(spec, d):
    """owner 20 Dec: note this reel's design (once per news) so the next reel can take another"""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return
    try:
        me = _nid(spec)
        if not me or any(DESIGN_DIR.glob(f"*-{me}--*.txt")):
            return
        import time as _t
        DESIGN_DIR.mkdir(parents=True, exist_ok=True)
        (DESIGN_DIR / f"{_t.strftime('%Y%m%d-%H%M%S', _t.gmtime())}-{me}--{d}.txt").write_text("", encoding="utf-8")
    except Exception:
        pass


def rotation_style(spec, page_key):
    """owner 19 Dec: the loop's design (_loop_style), and the picture decides between the two kinds - a wide picture (made for the
    window of D / E, or a wide real photo) always gets D or E, a tall 9:16 picture never does (its top and bottom would be cut);
    a power cut stays A"""
    st = _loop_style(spec, page_key)
    try:
        if id(spec) in _KEEP:
            return st
        shape = pic_shape(spec.get("images") or [])
        cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text())
        order = design_order(cfg)
        num = story_number(spec)
        if num is not None and len(order) >= 2:      # owner 19 Dec: reels made together in one run all got the same design (FULL, FULL, FULL)
            pool = ([x for x in order if x in WINDOW_DESIGNS] if shape == "window" else
                    [x for x in order if x not in WINDOW_DESIGNS] if shape == "tall" else order) or order
            pool = fit_pool(pool, spec, cfg)
            x = pool[num % len(pool)]
            prev = last_design(spec)
            if x == prev and len(pool) > 1:      # owner 20 Dec: ST, ST came twice in a row - never the same design twice in a row
                x = pool[(num + 1) % len(pool)]
            keep_design(spec, x)
            print(f"design rotation: {x} (news {num}, picture {shape or 'square'})")
            return x
        if not shape:
            return st
        want = (lambda x: x in WINDOW_DESIGNS) if shape == "window" else (lambda x: x not in WINDOW_DESIGNS)
        if want(st) or not any(want(x) for x in order):
            return st
        i = order.index(st) if st in order else -1
        for k in range(1, len(order) + 1):
            x = order[(i + k) % len(order)]
            if want(x):
                print(f"design rotation: {st} -> {x} (the picture is {shape})")
                return x
    except Exception as e:
        print("design shape check skipped:", str(e)[:100])
    return st


def _loop_style(spec, page_key):
    """owner 18 Dec: reels alternate the designs in poster/config.json "reel_rotation" (A, FULL, FULLG) - never the same design twice in
    a row on a page (the last posted reel's design is read from poster/posted); a power cut always keeps the live design A"""
    try:
        cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text())
        order = design_order(cfg)
        if len(order) < 2:
            return "A"
        import importlib
        for d in (Path(__file__).resolve().parent.parent / "poster", Path(__file__).resolve().parent.parent / "research_free"):
            if str(d) not in sys.path:      # owner 19 Dec: the renderer runs alone - poster/freshness.py was not found, every reel fell back to A
                sys.path.append(str(d))
        pc = None
        for name in ("freshness", "powercut_compat"):      # Namakkal / Rasipuram: the power-cut test of their power-cut lane
            try:
                m = importlib.import_module(name)
            except ImportError:
                continue
            if hasattr(m, "is_power_cut"):
                pc = m
                break
        if pc is None:
            print("design rotation: no power-cut test found - live design A")
            _KEEP.add(id(spec))
            return "A"
        if pc.is_power_cut(spec.get("cat"), spec.get("mini"), *(spec.get("hook") or [])):
            _KEEP.add(id(spec))
            return "A"
        last, n = "", 0
        posted = Path(__file__).resolve().parent.parent / "poster" / "posted"
        for f in sorted(posted.glob("*.json"), reverse=True):
            try:
                r = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            if r.get("page") == page_key and r.get("kind") == "reel":
                n += 1
                if not last and (r.get("variant") or {}).get("design"):
                    last = r["variant"]["design"]
        if last in order:
            return order[(order.index(last) + 1) % len(order)]
        return order[(n + 1) % len(order)]      # no design kept with the posts: the count of this page's posted reels takes turns
    except Exception as e:
        print("design rotation skipped:", str(e)[:100])
        return "A"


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


ACCENT = {"மின் தடை": "#E3151B", "மின்தடை": "#E3151B", "மழை": "#1E88E5", "வானிலை": "#1E88E5", "வெள்ள": "#1E88E5", "புயல்": "#1E88E5",
          "விபத்து": "#E3151B", "உயிரிழ": "#E3151B", "தீ ": "#E3151B", "குற்ற": "#B91C1C", "கொலை": "#B91C1C", "திருட்டு": "#B91C1C",
          "கைது": "#B91C1C", "காவல்": "#B91C1C", "தாக்குதல்": "#DC2626",
          "கோவில்": "#C2410C", "கோயில்": "#C2410C", "திருவிழா": "#C2410C", "கும்பாபிஷேக": "#C2410C", "ஆன்மிக": "#C2410C",
          "வேலை": "#059669", "திட்ட": "#0D9488", "உதவித்தொகை": "#0D9488", "முகாம்": "#0D9488", "கல்வி": "#2563EB", "பள்ளி": "#2563EB",
          "தேர்வு": "#2563EB", "மருத்துவ": "#0891B2", "சுகாதார": "#0891B2", "விளையாட்டு": "#7C3AED", "விவசாய": "#16A34A",
          "குடிநீர்": "#1D4ED8", "சாலை": "#1D4ED8", "மாநகராட்சி": "#1D4ED8", "நகராட்சி": "#1D4ED8", "ஊராட்சி": "#1D4ED8", "அரசு": "#1D4ED8",
          "குறைதீர்": "#1D4ED8", "போக்குவரத்து": "#1D4ED8", "விலை": "#B45309", "தங்க": "#B45309"}      # owner 22 Dec phase 2: colour by category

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


SEND_NEWS = re.compile(r"மின்\s*தடை|மின்தடை|விபத்து|உயிரிழ|கொலை|திருட்டு|கைது|மோசடி|எச்சரிக்கை|மழை|வானிலை|வெள்ள|புயல்|குடிநீர்|போக்குவரத்து|மாற்றம்|தீ\s")


def end_ask(spec):
    """owner 22 Dec phase 2: the end card's ask. A send to a friend counts most with Instagram, so news people pass on (power cut,
    accident, crime, weather, water, traffic) asks for a Send to the town's friends; the rest keeps Save + Share"""
    text = " ".join(str(x or "") for x in [(spec or {}).get("cat"), (spec or {}).get("mini"), *((spec or {}).get("hook") or [])])
    if SEND_NEWS.search(text + " "):
        return "📤 உங்கள் ஊர் நண்பர்களுக்கு Send பண்ணுங்க"
    return "📌 Save • தேவைப்படுவோருக்கு Share"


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


def safe_rate(rate, lo=-20, hi=30):
    """owner 21 Dec: the news voice is read faster (config reel_voice.rate +15%); a rate beyond +30% (or below -20%) is never sent to the voice
    service - above that the Tamil voice stops being clear"""
    m = re.fullmatch(r"\s*([+-]?\d{1,3})\s*%\s*", str(rate or ""))
    if not m:
        return "+8%"
    return f"{max(lo, min(hi, int(m.group(1)))):+d}%"


def line_prosody(i, n, text, rate, pitch, shape=True):
    """owner 22 Dec (voice research: a news reader lifts the opening line and lands the last one): the rate and pitch for line i of n.
    Line 1 (the hook) a little faster and higher, the last line slower and lower, a long list (3+ commas: areas, items) a little slower so
    every name is heard; every other line as the page's setting. shape False = every line the same (as before)."""
    rate = safe_rate(rate)
    m = re.fullmatch(r"([+-]?\d+)Hz", str(pitch or "+0Hz").strip())
    hz = int(m.group(1)) if m else 0
    if not shape or n < 2:
        return rate, f"{hz:+d}Hz"
    r = int(rate.rstrip("%"))
    if i == 0:
        r, hz = r + 4, hz + 3
    elif i == n - 1:
        r, hz = r - 6, hz - 3
    elif str(text).count(",") >= 3:
        r -= 4
    return safe_rate(f"{r}%"), f"{max(-20, min(20, hz)):+d}Hz"


def edge_lines(work, texts, voice="ta-IN-ValluvarNeural", rate="+8%", pitch="+0Hz", shape=True, outro=True):
    """preview voice: edge-tts per line (numbers and abbreviations prepared exactly like the real voice); owner 22 Dec: each line its own
    rise / fall (line_prosody)"""
    import tts
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
    import names
    for i, t in enumerate(texts):
        mp3, wav, wjs = work / f"line{i}.mp3", work / f"line{i}.wav", work / f"line{i}.words.json"
        say = tts.clean(names.spoken(t))
        wjs.unlink(missing_ok=True)
        for k in range(4):      # the free voice service fails now and then: try again
            mp3.unlink(missing_ok=True)      # owner 13 Dec: a failed try never leaves an old / half line to be used (a line heard twice)
            m_ = len(texts) - (1 if outro else 0)      # owner 22 Dec (review): the last line is the outro, made again by english_outro
            r_, p_ = line_prosody(i, m_, t, rate, pitch, shape and i < m_)
            # owner 27 Nov evening: the voice with its word clock (captions follow the voice); the plain voice when that fails
            r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "edge_words.py"), voice, r_, p_, say, str(mp3), str(wjs)], timeout=90)
            if r.returncode == 0 and mp3.exists() and mp3.stat().st_size > 1000:
                break
            wjs.unlink(missing_ok=True)
            r = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, f"--rate={r_}", f"--pitch={p_}", "--text", say, "--write-media", str(mp3)], timeout=90)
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
            txt = os.environ.get("REEL_OUTRO_EN") or txt      # owner 20 Dec: the power-cut-only pages (poster/pcpages.py) say their own name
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


AI_TAG_CSS = ("#ailbl{position:absolute;right:64px;top:352px;z-index:31;display:flex;align-items:center;gap:7px;padding:7px 15px 5px 11px;"      # owner 13 Dec 09:36: back to the original size and look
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
    keys = sorted(best, key=lambda k: (k not in must, ORDER.index(k) if k in ORDER else 99))[:3]      # owner 22 Dec phase 2: 3 rows (was 6)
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
    if style in HOOK_CLEAN:      # owner 19 Dec: D/E - captions must not sit on top of the headline in the footer
        data = data[:-1] + ', "clean_hook": true}'
    tag = ai_tag_on(spec)
    low = "#hook{top:900px}#hook .h1{font-size:88px}" if views_test_cfg().get("hook_low") else ""      # owner 27 Nov: headline under the picture's subject, not on it
    html_ = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{STYLES.get(style, "")}{low}{AI_TAG_CSS if tag else ""}</style></head><body style="--acc:{acc}">
<div id="stage">{imgs}</div><div id="shade"></div><div id="flash"></div>
<img id="plogo" src="{logo}">{AI_TAG_HTML if tag else ""}
<div id="hdr"><div><div class="l1"><div class="nm">{page['name']}</div><span class="tag">{E(spec.get('cat', ''))}</span></div>
<div class="sub"><span class="dt">{head_icon('calendar-days')}{E(spec['date'])}</span>{('<span class="src">' + head_icon('newspaper') + E(source360.line(spec)) + '</span>') if source360.line(spec) else ''}</div></div></div>
<div id="pin">{R.icon('location-dot')}<span>{E(spec.get('location', ''))}</span></div>
<div id="hook"><div class="h1">{E(hook[0])}</div><div class="h2">{E(hook[1])}</div>{('<div class="h3w"><span class="h3">' + E(hook[2]) + '</span></div>') if len(hook) > 2 and hook[2] else ''}</div>
<div id="mini">{E(mini)}</div>
{cards}
{summary}
<div id="cap">{cap_html}</div>
<div id="end"><img src="{logo}"><div class="e1">{E(page['tagline'])}</div><div class="e2">FOLLOW @{page['handle']}</div><div class="e4">{E(end_ask(spec))}</div><div class="e3">{E(spec.get('location',''))}</div></div>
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
  document.querySelectorAll('.ph').forEach(e=>{{const cs=getComputedStyle(e),W=()=>e.clientWidth-parseFloat(cs.paddingRight)+1;let fs=parseFloat(cs.fontSize),n=0;while(fs>40&&n++<40&&[...e.querySelectorAll('span')].some(s=>s.offsetLeft+s.offsetWidth>W())){{fs-=2;e.style.fontSize=fs+'px';}}}});      /* owner 19 Dec: one very long word shrinks the line, never runs under the icons */
  document.querySelectorAll('.card .vl').forEach(e=>fitEl(e,200,34));
  const V=(n,d)=>parseFloat(getComputedStyle(document.body).getPropertyValue(n))||d;
  fitEl(document.querySelector('#hook .h1'),V('--h1max',360),V('--h1min',56)); fitEl(document.querySelector('#hook .h2'),V('--h2max',210),V('--h2min',48)); if(document.querySelector('#hook .h3'))fitEl(document.querySelector('#hook .h3'),150,26);
  fitEl(document.getElementById('mini'),124,30); document.querySelectorAll('#sum .v').forEach(e=>fitEl(e,104,26)); document.querySelectorAll('#sum .l').forEach(e=>fitEl(e,76,20)); fitEl(document.querySelector('#pin span'),70,28);
  {{const HB=V('--hookbot',0),hk=document.getElementById('hook');if(HB&&hk){{hk.style.zoom='';hk.style.top='';hk.style.left='';hk.style.right='';const t0=parseFloat(getComputedStyle(hk).top),l0=parseFloat(getComputedStyle(hk).left),r0=parseFloat(getComputedStyle(hk).right),r=hk.getBoundingClientRect();if(r.bottom>HB){{const z=Math.max(0.6,(HB-r.top)/r.height);hk.style.zoom=z;hk.style.top=(t0/z)+'px';hk.style.left=(l0/z)+'px';hk.style.right=(r0/z)+'px';}}}}}}      /* owner 19 Dec: a long hook never leaves the safe area */
}};
</script></body></html>"""
    return political_layer(html_, spec, sents, hook_end, end_t)



_build_html_page = build_html
HOOK_FX = ("slam", "whoosh", "type", "flash", "rise", "build")
HOOK_FX_JS = """<script>(function(){const old=window.renderAt,FX='__FX__',h1=document.querySelector('#hook .h1'),fl=document.getElementById('flash');if(!old||!h1||FX==='rise')return;
const sub=[document.querySelector('#hook .h2'),document.querySelector('#hook .h3w')].filter(Boolean);let gs=null,ws=null,kw=-1;
const cl=x=>Math.max(0,Math.min(1,x)),eo=x=>1-Math.pow(1-x,3),bk=x=>1+2.7*Math.pow(x-1,3)+1.7*Math.pow(x-1,2);
function split(){if(gs)return;const tx=h1.textContent;const seg=(window.Intl&&Intl.Segmenter)?[...new Intl.Segmenter('ta',{granularity:'grapheme'}).segment(tx)].map(x=>x.segment):[...tx];
 h1.textContent='';gs=seg.map(c=>{const e=document.createElement('span');e.textContent=c;h1.appendChild(e);return e});}
window.renderAt=function(t){old(t);try{
 if(FX==='build'){if(!ws){const tx=h1.textContent;h1.textContent='';ws=[];tx.split(/(\\s+)/).forEach(q=>{if(!q)return;if(/^\\s+$/.test(q)){h1.appendChild(document.createTextNode(q));return}
   const e=document.createElement('span');e.textContent=q;e.style.display='inline-block';h1.appendChild(e);ws.push(e)});kw=ws.findIndex(e=>/[0-9௦-௯]/.test(e.textContent));if(kw<0)kw=ws.length-1;}
  const T=i=>i<2?-0.12:0.05+(i-2)*0.08,tk=Math.max(0.35,T(ws.length-1)+0.25),t2=tk+0.25;
  ws.forEach((e,i)=>{const u=cl((t-T(i))/0.22);e.style.opacity=u>0?1:0;e.style.transformOrigin='0% 60%';e.style.transform='scale('+(i<2?1.06-0.06*eo(cl((t+0.12)/0.3)):1.4-0.4*bk(u)).toFixed(3)+')'});
  const k=ws[kw];if(k&&t>=tk){k.style.color='#FFD233';k.style.transform='scale('+(1+0.14*Math.sin(Math.PI*cl((t-tk)/0.35))).toFixed(3)+')'}else if(k)k.style.color='';
  sub.forEach((e,j)=>{const v=cl((t-t2-j*0.2)/0.3);e.style.opacity=v;e.style.transform='translateY('+(50*(1-bk(v))).toFixed(1)+'px)'});
  const he=(typeof D!=='undefined'&&D.hook_end)||3,g=cl((t-t2-0.3)/Math.max(0.5,he-t2-0.3));h1.style.transformOrigin='0% 50%';h1.style.transform='scale('+(1+0.035*g).toFixed(4)+')';return}
 if(t>1.2)return;
 if(FX==='slam'){const u=cl(t/0.28);h1.style.transformOrigin='0% 50%';h1.style.transform='scale('+(1.45-0.45*bk(u)).toFixed(3)+')';h1.style.opacity=cl(t/0.08);
  sub.forEach(e=>{const v=cl((t-0.22)/0.25);e.style.transform='translateX('+(-120*(1-eo(v))).toFixed(1)+'px)';e.style.opacity=v});}
 else if(FX==='whoosh'){const u=eo(cl(t/0.35));h1.style.transform='translateX('+(260*(1-u)).toFixed(1)+'px)';h1.style.filter='blur('+(14*(1-u)).toFixed(1)+'px)';h1.style.opacity=u;
  sub.forEach(e=>{const v=eo(cl((t-0.2)/0.35));e.style.transform='translateX('+(-260*(1-v)).toFixed(1)+'px)';e.style.filter='blur('+(10*(1-v)).toFixed(1)+'px)';e.style.opacity=v});}
 else if(FX==='type'){split();const k=Math.ceil(gs.length*cl((t-0.02)/0.6));gs.forEach((e,i)=>{e.style.visibility=i<k?'visible':'hidden'});
  sub.forEach(e=>{const v=cl((t-0.62)/0.15);e.style.opacity=v;e.style.transform='translateY('+(16*(1-v)).toFixed(1)+'px)'});}
 else if(FX==='flash'){if(fl&&t<0.3)fl.style.opacity=(0.85*(1-cl(t/0.25))).toFixed(2);const u=cl(t/0.2);h1.style.opacity=u;h1.style.transform='scale('+(1.08-0.08*eo(u)).toFixed(3)+')';
  sub.forEach(e=>{e.style.opacity=cl((t-0.12)/0.2)});}
}catch(e){}};})();</script>"""


def hook_fx(spec):
    """HOOK_FX env, else by the news number (a different turn from the design's, so the pairs change)"""
    fx = os.environ.get("HOOK_FX", "").lower()
    if fx in HOOK_FX:
        return fx
    try:      # owner 20 Dec: "Power cut keep same" - the headline of a power cut always comes in the same way (the approved demo)
        if is_cut_news(spec) and "whoosh" in HOOK_FX:
            return "whoosh"
    except Exception:
        pass
    try:
        sn = globals().get("story_number")
        num = sn(spec) if sn else None
    except Exception:
        num = None
    if num is None:
        num = sum(map(ord, str((spec or {}).get("story") or "")))
    if num % 4 != 3:      # owner 22 Dec (audio audit: "build" reels kept +5% watch time) - "build" on 3 of 4 news; the 4th still turns
        return "build"      # through the others so the comparison goes on (was: every other news, owner 20 Dec)
    return HOOK_FX[(num // 4) % 5]


MINI_FIT_JS = """<script>(function(){const old=window.renderAt,m=document.getElementById('mini');if(!m||!old)return;let base=0;
window.renderAt=function(t){old(t);try{if(m.dataset.fz!==m.innerHTML){m.style.removeProperty('font-size');if(!base)base=parseFloat(getComputedStyle(m).fontSize)||44;let f=base;
 m.style.removeProperty('-webkit-line-clamp');while(f>30&&m.scrollHeight>m.clientHeight+f*0.6){f-=2;m.style.setProperty('font-size',f+'px','important')}
 if(m.scrollHeight>m.clientHeight+f*0.6){m.style.setProperty('-webkit-line-clamp','3','important');f=Math.min(base,38);m.style.setProperty('font-size',f+'px','important');while(f>28&&m.scrollHeight>m.clientHeight+f*0.6){f-=2;m.style.setProperty('font-size',f+'px','important')}}
 const hl=[...document.querySelectorAll('#hook .h1,#hook .h2')].map(x=>x.textContent.trim()).filter(Boolean);
 for(const c of [hl.join(': '),hl[0]||'']){if(!(m.scrollHeight>m.clientHeight+f*0.6)||!c)break;m.textContent=c;f=Math.min(base,40);m.style.setProperty('font-size',f+'px','important');while(f>28&&m.scrollHeight>m.clientHeight+f*0.6){f-=2;m.style.setProperty('font-size',f+'px','important')}}m.dataset.fz=m.innerHTML}}catch(e){}};})();</script>"""


def short_place(loc, most=34):
    """owner 19 Dec: "தெற்கு சித்திரை வீதி, ஸ்ரீரங்கம் ரங்கநாதர் கோவில், திருச்சி" is too long for the place line - the first parts
    (street, area) go while it is long, the town stays; one long part alone is kept whole (the line can take 2 lines)"""
    parts = [x.strip() for x in str(loc or "").split(",") if x.strip()]
    while len(parts) > 2 and len(", ".join(parts)) > most:
        parts.pop(0)
    if len(parts) == 2 and len(", ".join(parts)) > most + 8:
        parts = parts[:1]
    return ", ".join(parts)


# ---- owner 19 Dec night: a TV-style news ticker under A / FULL / FULLG with this news's OWN details only (never another news),
#      and the power-cut design H (letter H in config "reel_designs" "PCUT"): on A, hazard stripes, a black-and-yellow badge, a ticker of the areas
NEWS_TK_DESIGNS = ("A", "FULL", "FULLG")
NEWS_TK_CSS = """
#nwtk{position:absolute;left:64px;right:64px;top:1584px;height:60px;z-index:28;display:flex;align-items:center;overflow:hidden;border-radius:10px;background:linear-gradient(90deg,#8E0C14,#C8161E);border-top:4px solid #FFD233;box-shadow:0 10px 28px rgba(0,0,0,.45);opacity:0}
#nwtk .lb{position:relative;z-index:2;flex:none;height:100%;display:flex;align-items:center;background:linear-gradient(180deg,#FFE066,#FFC400);color:#B10F1A;font:900 27px/1 'BT','NST';padding:4px 20px 0 18px;box-shadow:6px 0 12px rgba(0,0,0,.35);white-space:nowrap}
#nwtk .tx{position:relative;z-index:1;white-space:nowrap;color:#fff;font:800 30px/56px 'BT','NST';padding-left:24px}
#nwtk .tx b{color:#FFD233;padding:0 20px;font-weight:900}
#nwtk.pc{background:linear-gradient(90deg,#9E0E18,#D7191F);border-radius:0;border-top:8px solid #FFD233;border-image:repeating-linear-gradient(-45deg,#FFD233 0 16px,#D7191F 16px 32px) 8}
#nwtk.pc .lb{background:linear-gradient(180deg,#FFE066,#FFC400);color:#D7191F}
"""
NEWS_TK_JS = """<script>(function(){const old=window.renderAt;const L=__LIST__;if(!L.length)return;
const tk=document.createElement('div');tk.id='nwtk';if(__PC__)tk.className='pc';tk.innerHTML='<div class="lb">__LABEL__</div><div class="tx"></div>';document.body.appendChild(tk);
const tx=tk.querySelector('.tx');const E=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;');const one=L.map(E).join('<b>•</b>')+'<b>•</b>';tx.innerHTML=one+one+one+one;
window.renderAt=function(t){old(t);try{const hide=document.getElementById('adbox')||document.getElementById('hb');
 tk.style.opacity=(hide||t>=D.end_t||t<D.hook_end-0.05)?0:Math.min(1,(t-D.hook_end+0.05)/0.3);
 const w=tx.scrollWidth/4||1;tx.style.transform='translateX('+(-((t*__SPEED__)%w)).toFixed(1)+'px)';}catch(e){}};})();</script>"""
PCUT_CSS = """
#shade{background:radial-gradient(ellipse 85% 70% at 50% 45%,rgba(0,0,0,0) 45%,rgba(150,10,18,.55) 80%,rgba(120,6,14,.85) 100%),linear-gradient(180deg,rgba(20,10,10,.5) 0%,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 60%,rgba(20,10,10,.6) 100%) !important}      /* owner 19 Dec night: chose #6 - the picture clear in the middle, red edges */
#hook::before{content:"⚡ மின் தடை அறிவிப்பு";display:table;margin-bottom:22px;background:linear-gradient(90deg,#B5121B,#D7191F);color:#fff;font:900 42px/1 'BT','NST';padding:18px 28px 10px 22px;border-left:20px solid #FFD233;border-radius:0 14px 14px 0;box-shadow:0 0 calc(var(--pg,0.5)*34px) rgba(255,200,0,.75),0 10px 26px rgba(80,0,0,.5)}
#hook .h1{color:#FFD233;-webkit-text-stroke:14px #7A0A10}
#hook .h2{background:#fff;color:#D7191F;border-left:14px solid #FFD233}
#lvmap{background:linear-gradient(135deg,#9E0E18,#D7191F) !important;border:3px solid #F2B705 !important}
"""
PCUT_JS = """<script>(function(){const old=window.renderAt;
window.renderAt=function(t){old(t);try{document.body.style.setProperty('--pg',(0.55+0.45*Math.sin(t*4.2)).toFixed(3));}catch(e){}};})();</script>"""


def _cfg_all():
    try:
        return json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def news_ticker_on(cfg=None):
    """config.json "news_ticker": false switches the ticker off on this page"""
    v = (cfg if cfg is not None else _cfg_all()).get("news_ticker", True)
    return v is not False and not (isinstance(v, dict) and v.get("on") is False)


def power_design_on(cfg=None):
    """the power-cut design H: config.json "reel_designs" "PCUT" "on" (on when the entry is missing)"""
    d = ((cfg if cfg is not None else _cfg_all()).get("reel_designs") or {}).get("PCUT")
    return not (isinstance(d, dict) and d.get("on") is False)


def is_cut_news(spec):
    """the page's own power-cut test (poster/freshness.py; Namakkal / Rasipuram research_free/powercut_compat.py)"""
    try:
        import importlib
        for d in (Path(__file__).resolve().parent.parent / "poster", Path(__file__).resolve().parent.parent / "research_free"):
            if str(d) not in sys.path:
                sys.path.append(str(d))
        for name in ("freshness", "powercut_compat"):
            try:
                m = importlib.import_module(name)
            except ImportError:
                continue
            if hasattr(m, "is_power_cut"):
                return bool(m.is_power_cut(spec.get("cat"), spec.get("mini"), *(spec.get("hook") or [])))
    except Exception:
        pass
    return False


def own_details(spec, sents):
    """the ticker's lines: this news's one-line story and its own facts (the 5W cards) - never another news"""
    out = []
    for x in [(spec or {}).get("mini")] + [(z or {}).get("fact") for z in (sents or [])]:
        t = re.sub(r"\s+", " ", str(x or "")).strip().rstrip(".")
        if t and t not in out:
            out.append(t)
    return out


def cut_areas(spec, sents):
    """the power-cut ticker: the voice's own area lists (sentences with 2+ commas), else the substations box"""
    out = []
    for x in sents or []:
        t = re.sub(r"\s+", " ", str((x or {}).get("say") or "")).strip().rstrip(".")
        if t.count(",") >= 2 and t not in out:
            out.append(t)
    if not out:
        b = cut_box(spec, sents)
        if b:
            out = [b]
    return out


def short_cat(cat, most=28):
    """owner 19 Dec night: a long category ("மாநகராட்சி குடிநீர் விநியோகம் மற்றும் உள்கட்டமைப்பு") keeps its first whole words (the header
    and the labels stay on one line) - never a cut word, never "..." """
    words = str(cat or "").split()
    out = []
    for w in words:
        if out and len(" ".join(out + [w])) > most:
            break
        out.append(w)
    while len(out) > 1 and out[-1].strip(",") in ("மற்றும்", "and", "&"):
        out.pop()
    return " ".join(out).strip(" ,")


END_CTA = "📢 உங்கள் ஊரா? ஷேர் பண்ணுங்க"      # owner 21 Dec: the end card of a power cut asks to share (research_free/cutshare.py CTA_CARD)
END_CTA_OLD = "📌 Save • தேவைப்படுவோருக்கு Share"


def town_hook(spec, sents):
    """owner 22 Dec (power-cut hook): a power cut whose hook still opens with the bare district ('கோவை மாவட்டத்தில் நாளை ... மின்தடை' - a story written
    before the town rule) opens with the well-known TOWN its areas belong to ('ராசிபுரம் பகுதியில் நாளை ... மின்தடை'), and so does the first spoken
    sentence (research_free/cuttown.py + towns.json, the same resolver the writer uses). Everything else stays; never raises."""
    hook = list((spec or {}).get("hook") or [])
    if not hook or not sents or not is_cut_news(spec):
        return hook
    try:
        rf = str(Path(__file__).resolve().parent.parent / "research_free")
        if rf not in sys.path:
            sys.path.insert(0, rf)
        import cuttown, cutshare
        h1 = re.sub(r"<[^>]+>", "", str(hook[0] or "")).strip()
        key = cuttown.district_lead(h1)
        groups = cut_groups(sents)
        if not key or not groups:
            return hook
        dist = cuttown.data()["districts"][key]
        res, ld = cutshare.town_leads(key, [{"name": n, "areas": a} for n, a in groups])
        if not ld.get("hook"):
            return hook
        new = cuttown.retitle(h1, ld["hook"], limit=46)
        if new:
            hook[0] = new
        say = str((sents[0] or {}).get("say") or "")
        v = cuttown.reword_voice(say, [dist["ta"]] + list(dist.get("names") or []), ld["voice"])
        if v != say:
            if (sents[0] or {}).get("caption") in (say, None, ""):
                sents[0]["caption"] = v
            sents[0]["say"] = v
        print("power-cut town hook:", hook[0], "|", res.get("why"))
    except Exception as e:
        print("power-cut town hook skipped:", str(e)[:100])
    return hook


def cut_hook(spec, sents):
    """owner 21 Dec (strong hook): the on-screen hook of a power cut also shows how many areas ('காலை 9 – மாலை 5 • 49 பகுதிகள்'), taken from the
    spoken first sentence ('... உட்பட 49 பகுதிகளில் நாளை ...'); the second line stays as it was when it would no longer fit (44 characters)"""
    hook = town_hook(spec, sents)      # owner 22 Dec: the town first (hook line 1 + the first spoken sentence), then the count below
    if len(hook) < 2 or not sents:
        return hook
    m = re.search(r"(\d{1,3})\s*பகுதிகளில்", str((sents[0] or {}).get("say") or ""))
    h2 = re.sub(r"<[^>]+>", "", str(hook[1] or "")).strip()
    if not m or int(m.group(1)) < 3 or not h2 or "பகுதி" in h2 or not is_cut_news(spec):
        return hook
    cand = f"{h2} • {m.group(1)} பகுதிகள்"
    if len(cand) <= 44:
        hook[1] = cand
    return hook


def build_html(spec, *a, **k):
    """owner 19 Dec: the Photo Card design (PC) adds its card drop and card-strip script to the finished page"""
    try:
        if spec.get("location"):
            spec = dict(spec, location=short_place(spec["location"]))
        if spec.get("cat") and len(str(spec["cat"])) > 28:
            spec = dict(spec, cat=short_cat(spec["cat"]))
    except Exception:
        pass
    html_ = _build_html_page(spec, *a, **k)
    try:      # owner 21 Dec: the end card of a power cut asks to share (a news keeps its Save line)
        if END_CTA_OLD in html_ and is_cut_news(spec):
            html_ = html_.replace(END_CTA_OLD, END_CTA)
    except Exception:
        pass
    try:      # owner 19 Dec: Namakkal / Coimbatore have no reel_style() - the style is REEL_STYLE, then the story's own
        rs = globals().get("reel_style")
        st = rs(spec) if rs else (os.environ.get("REEL_STYLE") or (spec or {}).get("style") or "A").upper()
    except Exception:
        st = "A"
    if st == "A" and html_.count("</style>") >= 1:      # owner 19 Dec night audit: a 3-line headline zooms down before it reaches the captions (1190)
        html_ = html_.replace("</style>", "body{--hookbot:1170}</style>", 1)
    if html_.count("</body>") == 1:      # owner 19 Dec: the headline's way in takes turns
        html_ = html_.replace("</body>", HOOK_FX_JS.replace("__FX__", hook_fx(spec)) + "</body>", 1)
    if st in ("D", "E") and html_.count("</style>") >= 1:      # owner 19 Dec: the label says the kind of news, not always முக்கியச் செய்தி
        html_ = html_.replace("</style>", '#hook::before{content:"' + re.sub(r'["\\<>]', "", st_label(spec)) + '"}</style>', 1)
    if html_.count("</body>") == 1:      # owner 19 Dec audit: a long one-line story got a smaller font, never a cut line
        html_ = html_.replace("</body>", MINI_FIT_JS + "</body>", 1)
    try:      # owner 19 Dec night: the TV ticker (other news; on a power cut its areas) and the power-cut design H
        cfg_ = _cfg_all()
        cut_ = st == "A" and power_design_on(cfg_) and is_cut_news(spec)
        if cut_ and html_.count("</style>") >= 1 and html_.count("</body>") == 1:
            html_ = html_.replace("</style>", PCUT_CSS + "</style>", 1).replace("</body>", PCUT_JS + "</body>", 1)
        groups_ = (spec or {}).get("_cut_groups") or []
        if cut_ and groups_ and html_.count("</body>") == 1:      # owner 22 Dec: every area on screen, paged - instead of the ticker
            html_ = html_.replace("</style>", CUT_PANEL_CSS + "#mini{display:none !important}</style>", 1)
            html_ = html_.replace("</body>", CUT_PANEL_JS.replace("__PAGES__", json.dumps(cut_pages(groups_), ensure_ascii=False)) + "</body>", 1)
        elif st in NEWS_TK_DESIGNS and news_ticker_on(cfg_) and html_.count("</body>") == 1:
            sents_ = a[1] if len(a) > 1 else (spec.get("sentences") or [])
            items = (cut_areas(spec, sents_) or own_details(spec, sents_)) if cut_ else own_details(spec, sents_)
            if items:
                lab = "மின் தடை பகுதிகள்" if cut_ else "செய்தி சுருக்கம்"
                html_ = html_.replace("</style>", NEWS_TK_CSS + "#mini{display:none !important}" + ("#cap{top:1350px !important;height:200px !important}body{--hookbot:1560 !important}" if st in ("FULL", "FULLG") else "") + "</style>", 1)
                html_ = html_.replace("</body>", NEWS_TK_JS.replace("__LIST__", json.dumps(items, ensure_ascii=False)).replace("__PC__", "true" if cut_ else "false")
                                      .replace("__LABEL__", E(lab)).replace("__SPEED__", "115" if cut_ else "125") + "</body>", 1)
    except Exception as e:
        print("news ticker skipped:", str(e)[:120])
    return html_


# ---- owner 27 Nov evening: political news - the real party flag / symbol and the real photo of a leader the news names (reel/political.py)
POL_CSS = """
#pflags{position:absolute;left:64px;top:1086px;z-index:24;display:flex;gap:14px;opacity:0}
#pflags img{height:84px;width:auto;max-width:150px;border-radius:8px;border:3px solid #fff;box-shadow:0 8px 22px rgba(0,0,0,.5);background:#fff;object-fit:contain}
.plead{position:absolute;right:160px;top:900px;width:272px;z-index:24;opacity:0;background:#fff;border-radius:22px;overflow:hidden;box-shadow:0 16px 44px rgba(0,0,0,.55)}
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


HARD_MAX_S = 45.0      # owner 22 Dec: EVERY reel (news and power cut) is 45 s at most - config "reel_hard_max_seconds" may only lower it
HOOK_GAP = 0.3      # owner 22 Dec (audio audit: the 0.55 s pause after the one-line story pushed fact 2 to 5.4 s, past the 5 s hook) - a short beat


def max_seconds(spec=None):
    """owner 19 Nov: a news reel is at most config "reel_max_seconds"; owner 22 Dec: every reel, a power cut too, is at most 45 s
    (HARD_MAX_S) - a power cut keeps EVERY area on screen (the paged area panel) and in the caption, the voice reads the lead areas"""
    try:
        cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text())
    except Exception:
        return HARD_MAX_S
    hard = min(HARD_MAX_S, float(cfg.get("reel_hard_max_seconds") or HARD_MAX_S))
    limit = float(cfg.get("reel_max_seconds", hard))
    if spec:
        if is_cut_news(spec):      # the page's own power-cut test (poster/freshness.py)
            limit = float((cfg.get("power_cut") or {}).get("max_seconds") or limit)
    return min(limit, hard)


# ---- owner 22 Dec: power cut = every area on screen in a paged panel (never a ticker the Instagram caption covers), the voice reads
#      the lead areas of each substation and "... உள்ளிட்ட பகுதிகள்", so the reel stays under 45 s; the caption keeps the full list
CUT_ITEM_SPLIT = re.compile(r"\s*,\s*|\s+மற்றும்\s+")
CUT_TAIL = re.compile(r"\s*(?:ஆகிய|உள்ளிட்ட|போன்ற)?\s*(?:பல\s+)?(?:பகுதிகளிலும்|பகுதிகளில்|பகுதிகள்|இடங்களில்|இடங்கள்)(?=[\s.,]|$).*$")
CUT_PRE = re.compile(r"^.*?துணை\s*மின்\s*நிலைய(?:ப்|த்)?\s*(?:பகுதியில்|பகுதிகளில்|பகுதிகள்)\s*[:,]?\s*")
CUT_NOT_LIST = re.compile(r"\d\s*மணி|மணி\s*(?:முதல்|வரை|அளவில்|நேரம்)|(?<![஀-௿])(?:அன்று|தேதி)(?![஀-௿])|\dஆம்\s*தேதி|நிலையங்களில்")
CUT_SUB = re.compile(r"^\s*([஀-௿. ]{2,40}?)\s*துணை\s*மின்\s*நிலையம்\s*[.:]?\s*$")


def _is_area_sentence(say):
    """a sentence that is (mostly) a list of areas: 2+ commas and no time / date line (the voice's 'a, b, c.' or the older
    'X துணை மின் நிலையப் பகுதியில் a, b, c உள்ளிட்ட பகுதிகளில் மின் தடை இருக்கும்.')"""
    s = str(say or "")
    if s.count(",") < 2 or CUT_NOT_LIST.search(s):      # owner 22 Dec (review): 'மணியகாரம்பாளையம்', 'தங்கமணி நகர்' are areas, not times
        return False
    return s.count(",") >= 4 or not re.search(r"மின்\s*தடை", ",".join(s.rstrip(".").split(",")[:-1] + [CUT_TAIL.sub("", s.rstrip(".").split(",")[-1])]))


def _area_items(say):
    """'a, b, c உள்ளிட்ட பகுதிகளில் ...' / 'a, b, c.' -> ['a', 'b', 'c'] (the tail and a leading date / time word removed)"""
    s = CUT_PRE.sub("", re.sub(r"\s+", " ", str(say or "")).strip().rstrip("."))
    parts = s.split(",")
    parts[-1] = CUT_TAIL.sub("", parts[-1])      # only the LAST item carries the tail ('... அனைத்து பகுதிகள், காந்திபுரம்' keeps going)
    items = [x.strip(" .;:") for x in CUT_ITEM_SPLIT.split(",".join(parts))]
    if items:
        items[0] = re.sub(r"^.*(?:\d\s*மணி(?:\s*(?:முதல்|வரை))?|(?<![஀-௿])(?:மணி\s*)?வரை(?![஀-௿])|(?<![஀-௿])(?:நாளை|இன்று|தேதி|காரணமாக|மின்தடை)(?![஀-௿])|\dஆம்\s*தேதி)\.?\s+", "", items[0]).strip(" .;:")      # owner 22 Dec (review): whole words only
    return [x for x in items if x and 3 <= len(re.sub(r"[\s.]", "", x)) and len(x) <= 48      # owner 22 Dec: a cut-off 'வி' is no area
            and not re.fullmatch(r"[\d\s./-]+", x)]


_FAME = {}


def fame_sort(areas):
    """owner 22 Dec ("which areas should come first"): the best-known areas first - the page's town ranks, then how often our news named
    them (research_free validate.fame_order, the order the power-cut writer already uses); the notice's order when that is not readable"""
    areas = list(areas or [])
    try:
        rf = str(Path(__file__).resolve().parent.parent / "research_free")
        if rf not in sys.path:
            sys.path.insert(0, rf)
        import validate as _V, cut_template as _T
        if "counts" not in _FAME:
            _FAME["counts"] = _T._area_counts()
        return _V.fame_order(areas, counts=_FAME["counts"])
    except Exception as e:
        if "warned" not in _FAME:
            _FAME["warned"] = 1
            print("power-cut areas kept in the notice's order:", str(e)[:100])
        return areas


def cut_groups(sents, fame=True):
    """[(substation or '', [areas...]), ...] in the voice's order - every area the notice lists (screen only, before any voice trim);
    owner 22 Dec: within each substation the best-known areas first (fame_sort)"""
    groups, name = [], ""
    for x in sents or []:
        say = str((x or {}).get("say") or "")
        m = CUT_SUB.match(say)
        if m:
            name = m.group(1).strip(" .")
            continue
        if _is_area_sentence(say):
            pre = re.match(r"^\s*([஀-௿. ]{2,40}?)\s*துணை\s*மின்\s*நிலைய(?:ப்|த்)?\s*(?:பகுதியில்|பகுதிகளில்|பகுதிகள்)", say)
            if pre and not name:
                name = pre.group(1).strip(" .")
            items = _area_items(say)
            if items:
                groups.append((name, items))
                name = ""
    seen, out = set(), []
    for n, items in groups:      # an area named twice (two substations) is shown once
        keep = [a for a in items if a not in seen]
        seen.update(keep)
        if keep:
            out.append((n, fame_sort(keep) if fame else keep))
    return out


def trim_cut_voice(sents, budget_words):
    """the voice of a power cut within budget_words: each area list keeps its first areas (at least 2) and ends 'உள்ளிட்ட பகுதிகள்';
    every other sentence (place, day, date, time, reason, substations, share, follow) is read as written. Returns new sentences."""
    words = lambda t: len(str(t or "").split())
    idx = [i for i, x in enumerate(sents) if _is_area_sentence(x.get("say"))]
    if not idx:
        return sents
    area_w = sum(words(sents[i]["say"]) for i in idx)
    other_w = sum(words(x.get("say")) for i, x in enumerate(sents) if i not in idx)
    if other_w + 4 * len(idx) > budget_words and len(idx) >= 3:      # owner 22 Dec (review): many substations cannot all be named in 45 s -
        return collapse_cut_voice(sents, idx, budget_words)      # one line with the best-known areas and the count; the panel still shows every area
    room = max(4 * len(idx), budget_words - other_w)
    if area_w <= room:
        return sents
    out = [dict(x) for x in sents]
    for i in idx:
        say = str(sents[i]["say"]).strip()
        share = max(4, int(room / len(idx)))      # every substation gets the same share of the voice
        items = [x.strip() for x in say.rstrip(".").split(",")]
        tail_m = CUT_TAIL.search(items[-1])
        if tail_m and len(items) > 2:      # 'a, b, ..., z ஆகிய பகுதிகளில் மின்தடை' -> 'a, b, z ஆகிய பகுதிகளில் மின்தடை'
            head, tail = items[:-1], items[-1]
            keep = []
            for a in head:
                if keep and words(", ".join(keep + [a, tail])) > share:
                    break
                keep.append(a)
            new = ", ".join(keep + [tail]) + "."
        else:
            keep = []
            for a in items:
                if len(keep) >= 2 and words(", ".join(keep + [a])) + 2 > share:
                    break
                keep.append(a)
            new = ", ".join(keep) + (" உள்ளிட்ட பகுதிகள்." if len(keep) < len(items) else ".")
        out[i] = dict(out[i], say=new, caption=new)
    return out


def collapse_cut_voice(sents, idx, budget_words=62):
    """a notice with many substations: every substation-name line and area list is replaced by ONE line at the first of them -
    'a, b, c உள்ளிட்ட N பகுதிகள்.' (the three best-known areas, fame_sort). Every other sentence stays."""
    subs = {i for i, x in enumerate(sents) if CUT_SUB.match(str(x.get("say") or ""))}
    areas = []
    for i in idx:
        for a in _area_items(sents[i]["say"]):
            if a not in areas:
                areas.append(a)
    rest_w = sum(len(str(x.get("say") or "").split()) for i, x in enumerate(sents) if i not in subs and i not in idx)
    most = max(3, min(12, budget_words - rest_w - 3))      # as many best-known areas as the 45 s budget allows (3 to 12)
    lead = [a for a in fame_sort(areas) if len(a) <= 18][:most] or areas[:most]
    line = ", ".join(lead) + (f" உள்ளிட்ட {len(areas)} பகுதிகள்." if len(areas) > len(lead) else ".")
    first = min(set(idx) | subs)
    out = []
    for i, x in enumerate(sents):
        if i == first:
            out.append(dict(x, say=line, caption=line))
        elif i not in subs and i not in idx:
            out.append(dict(x))
    return out


CUT_PANEL_CSS = """
#cutp{position:absolute;left:56px;right:150px;top:430px;z-index:27;opacity:0;background:rgba(12,6,8,.86);border-left:14px solid #FFD233;border-radius:0 22px 22px 0;
 box-shadow:0 18px 48px rgba(0,0,0,.55);padding:18px 26px 20px 26px;overflow:hidden}
#cutp .hd{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:10px}
#cutp .tt{font:900 40px/1.1 'BT','NST';color:#fff;background:#D7191F;padding:10px 18px 4px;border-radius:10px}
#cutp .pg{font:800 30px/1 'NST','CT';color:#FFD233;white-space:nowrap}
#cutp .sb{font:800 32px/1.25 'NST','CT';color:#FFD233;margin:6px 0 8px;white-space:nowrap;overflow:hidden;text-overflow:clip}
#cutp .ls{display:grid;grid-template-columns:1fr 1fr;column-gap:22px;row-gap:4px}
#cutp .it{font:800 var(--cfs,38px)/1.3 'NST','CT';color:#fff;white-space:nowrap;overflow:hidden}
#cutp .it::before{content:"• ";color:#FFD233}
#cutp .it.w{grid-column:span 2}
#cutp .ft{font:800 28px/1.2 'NST','CT';color:#FFD233;margin-top:12px;white-space:nowrap;overflow:hidden}
#cutp .pp{display:none}
.card{visibility:hidden !important}
"""
CUT_PANEL_JS = """<script>(function(){const old=window.renderAt;const P=__PAGES__;if(!P.length)return;
const E=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;');
const box=document.createElement('div');box.id='cutp';
box.innerHTML=P.map((p,i)=>'<div class="pp" data-i="'+i+'"><div class="hd"><div class="tt">⚡ மின்தடை பகுதிகள்</div><div class="pg">'+(i+1)+' / '+P.length+'</div></div>'
 +(p.s?'<div class="sb">🏭 '+E(p.s)+' துணை மின் நிலையம்</div>':'')+'<div class="ls">'+p.a.map(a=>'<div class="it'+(a.length>18?' w':'')+'">'+E(a)+'</div>').join('')+'</div>'
 +'<div class="ft">'+(i===P.length-1?'📲 உங்கள் பகுதி மக்களுக்கு ஷேர் செய்யுங்கள்':'👀 எல்லா பகுதிகளும் வரும் - முழுதாகப் பாருங்கள்')+'</div></div>').join('');
document.body.appendChild(box);
const pp=[...box.querySelectorAll('.pp')];
function fit(){pp.forEach(p=>{p.style.display='block';let fs=38;p.style.setProperty('--cfs',fs+'px');
 while(fs>26&&(box.scrollHeight>580||[...p.querySelectorAll('.it')].some(e=>e.scrollWidth>e.clientWidth+1))){fs-=2;p.style.setProperty('--cfs',fs+'px');}
 p.style.display='none';});}
let fitted=false;
window.renderAt=function(t){old(t);try{const a=D.hook_end,b=D.end_t,on=t>=a&&t<b;
 if(!fitted&&document.fonts.status==='loaded'){fitted=true;fit();}
 box.style.opacity=on?Math.min(1,(t-a)/0.3):0;
 if(on){const per=(b-a)/P.length;const k=Math.min(P.length-1,Math.floor((t-a)/per));
  pp.forEach((p,i)=>{p.style.display=i===k?'block':'none';});
  const u=(t-a)-k*per;pp[k].style.opacity=Math.min(1,u/0.25);}
}catch(e){}};})();</script>"""


def cut_pages(groups, total_s=38.0):
    """the panel's pages: each substation's areas in pages of `cap` slots (a name over 15 letters takes a whole row = 2 slots;
    14 slots = 7 rows, 18 when the list is very long), never mixing two named substations"""
    slot = lambda a: 2 if len(a) > 18 else 1
    n = sum(slot(a) for _, aa in groups for a in aa)
    cap = 12 if n / 12 * 2.6 <= total_s else 16
    merged = []
    for name, areas in groups:      # small lists without a substation name share a page
        if merged and not name and not merged[-1][0] and sum(map(slot, merged[-1][1] + areas)) <= cap:
            merged[-1] = ("", merged[-1][1] + areas)
        else:
            merged.append((name, list(areas)))
    pages = []
    for name, areas in merged:
        cur, used = [], 0
        for a in areas:
            if cur and used + slot(a) > cap:
                pages.append({"s": name, "a": cur})
                cur, used = [], 0
            cur.append(a)
            used += slot(a)
        if cur:
            pages.append({"s": name, "a": cur})
    if len(pages) > MAX_CUT_PAGES:      # owner 22 Dec (review): 25 substations made 25 pages of 1.5 s - small pages share one page
        big = []
        for pg in pages:
            if big and sum(map(slot, big[-1]["a"] + pg["a"])) <= 16:
                big[-1] = {"s": big[-1]["s"] if big[-1]["s"] == pg["s"] else "", "a": big[-1]["a"] + pg["a"]}
            else:
                big.append({"s": pg["s"], "a": list(pg["a"])})
        pages = big
    return pages


MAX_CUT_PAGES = 10


def cut_lead_line(groups, most=3):
    """owner 22 Dec: the headline's small box names the lead AREAS (the cover in the grid shows real towns): 'a, b, c + 29 பகுதிகள்'"""
    flat = [a for _, aa in groups for a in aa]
    best = fame_sort(flat)      # owner 22 Dec: the three best-known areas of the whole notice, whatever substation they are under
    lead = [a for a in best if len(a) <= 18][:most] or best[:1]
    rest = len(flat) - len(lead)
    return "📍 " + ", ".join(lead) + (f" + {rest} பகுதிகள்" if rest > 0 else "")


def fit_max(work, n, lead, gap, limit=None, max_f=None):
    """owner 28 Oct: never cut a fact - when the full news runs longer, the news lines (not the English outro) are read a little faster,
    at most 1.2x (owner 22 Dec: max_f; a power cut trims its spoken area list instead - trim_cut_voice)"""
    limit = limit or max_seconds()
    durs = [V3.wav_dur(work / f"line{i}.wav") for i in range(n)]
    pauses = lead + sum(V3.PAUSE if i == n - 2 else (HOOK_GAP if i == 0 else gap) for i in range(n - 1))
    total = sum(durs) + pauses + 2.4
    if total <= limit + 0.5:
        return 1.0
    news = sum(durs[:-1])
    f = min(max_f or 1.2, news / max(1.0, news - (total - limit)))
    for i in range(n - 1):
        wav, tmp = work / f"line{i}.wav", work / f"line{i}_fit.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", f"atempo={f:.3f}", str(tmp)], check=True)
        tmp.replace(wav)
    print(f"reel {total:.1f}s is over {limit:.0f}s: news voice read {f:.2f}x faster (nothing cut)")
    return f


def voice_total(work, n, lead, gap):
    """the reel's length from the spoken lines (the same sum fit_max uses)"""
    durs = [V3.wav_dur(work / f"line{i}.wav") for i in range(n)]
    return sum(durs) + lead + sum(V3.PAUSE if i == n - 2 else (HOOK_GAP if i == 0 else gap) for i in range(n - 1)) + 2.4


def main(spec_path, out_mp4, page_key="trichy"):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
    import names      # owner 2 Nov: screen abbreviations (names.latin_abbr) - the voice functions import it on their own
    R.PAGE = R.PAGES.get(page_key, R.PAGES["trichy"]); R.LOGO = R.KIT / R.PAGE["logo"]      # one page only (no second page)
    spec = json.loads(Path(spec_path).read_text())
    if not os.environ.get("REEL_STYLE") and not spec.get("style"):      # owner 18 Dec: A, FULL, FULLG take turns
        spec["style"] = rotation_style(spec, page_key)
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
    try:      # owner 21 Dec: a power cut's hook also shows the number of areas
        spec["hook"] = cut_hook(spec, sents)
    except Exception as e:
        print("power-cut hook count skipped:", str(e)[:100])
    try:      # owner 14 Dec: a power cut shows its substations in a small box under the time (never spoken twice); owner 22 Dec: the lead areas
        box_ = cut_lead_line(cut_groups(sents)) if is_cut_news(spec) and cut_groups(sents) else cut_box(spec, sents)
        if box_:
            spec["hook"] = (spec["hook"] + ["", ""])[:2] + [box_]
    except Exception as e:
        print("power-cut box skipped:", str(e)[:100])
    cut_now, cut_budget = False, 0
    try:      # owner 22 Dec: a power cut - every area kept for the screen panel, the voice trimmed to the 45 s budget
        cut_now = is_cut_news(spec)
        if cut_now:
            spec["_cut_groups"] = cut_groups(sents)
            cut_budget = int((_cfg_all().get("power_cut") or {}).get("script_max_words") or 62)
            sents = trim_cut_voice(sents, cut_budget)
            print(f"power cut: {sum(len(a) for _, a in spec['_cut_groups'])} areas on screen; voice budget {cut_budget} words")
    except Exception as e:
        print("power-cut area panel skipped:", str(e)[:120])
    full_sents = sents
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
    spec["_short_end"] = short_end      # owner 22 Dec: read again by speak() and _main_rest()
    texts = [s["say"] for s in sents] + [outro["say"]]
    gap, lead = 0.16, 0.08
    if os.environ.get("REUSE_VOICE") == "1" and all((work / f"line{i}.wav").exists() for i in range(len(texts))):
        print("voice of an earlier render reused (design comparison: same story, same voice)")
    else:
        speak(work, spec, texts)
    limit_ = max_seconds(spec)
    for _round in range(2):      # owner 22 Dec: a power cut over 45 s (after 1.15x) reads fewer lead areas - never more than 45 s
        if not cut_now or os.environ.get("REUSE_VOICE") == "1":
            break
        over = voice_total(work, len(texts), lead, gap) / 1.15 - limit_
        if over <= 0.3:
            break
        cut_budget = max(20, cut_budget - int(over * 2.3) - 3)
        trimmed = trim_cut_voice(full_sents, cut_budget)
        if punch:
            trimmed = [sents[0]] + trimmed
        if [s["say"] for s in trimmed] == [s["say"] for s in sents]:
            break
        sents = trimmed
        texts = [s["say"] for s in sents] + [outro["say"]]
        print(f"power cut still over {limit_:.0f}s: voice budget {cut_budget} words, spoken again")
        for f_ in work.glob("line*.wav"):
            f_.unlink()
        speak(work, spec, texts)
    fit_max(work, len(texts), lead, gap, limit_, 1.15 if cut_now else 1.2)
    _fit_hard(work, len(texts), lead, gap, limit_)
    starts, ends, t = [], [], lead
    for i in range(len(texts)):
        d = V3.wav_dur(work / f"line{i}.wav")
        starts.append(round(t, 3)); ends.append(round(t + d, 3))
        t += d + (V3.PAUSE if i == len(texts) - 2 else (HOOK_GAP if i == 0 else gap))      # a beat after the one-line story, then the full news
    total = round(ends[-1] + 0.35, 3)      # owner 13 Dec: the reel ends 0.35 s after the follow line
    end_t = round(max(ends[-2] + 0.12, total - end_card_s()), 3)      # the end card at most end_card_s (1.8 s); the follow line may start before it
    return _main_rest(spec, sents, texts, starts, ends, total, end_t, work, out_mp4, names, page_key)


def _fit_hard(work, n, lead, gap, limit):
    """owner 22 Dec: the last guard - a reel still over the 45 s limit is read faster as a whole (at most 1.3x); a reel still longer is
    shortened by the posting check (poster/post.py REEL_MAX_S) - it is never posted over 45 s"""
    total = voice_total(work, n, lead, gap)
    if total <= limit + 0.5:
        return
    news = sum(V3.wav_dur(work / f"line{i}.wav") for i in range(n - 1))      # owner 22 Dec (review): only these lines are sped up -
    f = min(1.3, news / max(1.0, news - (total - limit)))      # the pauses stay, so the speed-up comes from the spoken time alone (as fit_max)
    for i in range(n - 1):
        wav, tmp = work / f"line{i}.wav", work / f"line{i}_hard.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", f"atempo={f:.3f}", str(tmp)], check=True)
        tmp.replace(wav)
    total2 = voice_total(work, n, lead, gap)
    print(f"reel was {total:.1f}s: read {f:.2f}x faster -> {total2:.1f}s")
    if total2 > limit + 1.0:      # the posting check (poster/post.py, 46 s) shortens the script and renders again
        print(f"reel still {total2:.1f}s, over the {limit:.0f}s limit - the posting check will shorten the script")


HOOK_DIR = Path(__file__).resolve().parent.parent / "poster" / "posted" / "hook"      # owner 22 Dec: one empty file per reel


def log_hook(spec, fx, breaking, sents):
    """owner 22 Dec (the hook changes must be measured against the insights): one empty file per reel in poster/posted/hook -
    <time>-<news>--<way in>-<n|x>-<brk|->.txt (n = sentence 1 has a number). Never fails the reel; not written in tests."""
    if os.environ.get("PYTEST_CURRENT_TEST") or os.environ.get("REEL_NO_LOG"):
        return
    try:
        import time as _t
        first = str(((sents or [{}])[0] or {}).get("say") or "")
        num = "n" if re.search(r"\d|ஒரு|இரண்டு|மூன்று|நான்கு|ஐந்து|லட்சம்|கோடி|ஆயிரம்", first) else "x"
        nid = re.sub(r"[^A-Za-z0-9-]", "", str(spec.get("story") or ""))[:24] or "x"
        HOOK_DIR.mkdir(parents=True, exist_ok=True)
        (HOOK_DIR / f"{_t.strftime('%Y%m%d-%H%M%S', _t.gmtime())}-{nid}--{fx}-{num}-{'brk' if breaking else '-'}.txt").write_text("", encoding="utf-8")
    except Exception:
        pass


def cut_voice(spec, vs):
    """owner 22 Dec (power cuts: pages that read the areas slowly and clearly keep their views): a power-cut reel takes config
    power_cut.voice_rate (edge, default +6%) / power_cut.google_rate (Google, default 1.0) instead of the page's faster news rate"""
    if not vs or not is_cut_news(spec):
        return vs
    try:
        pc = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text()).get("power_cut") or {}
    except Exception:
        pc = {}
    vs = dict(vs)
    if vs.get("engine") == "google":
        vs["rate"] = float(pc.get("google_rate", 1.0))
    else:
        vs["rate"] = pc.get("voice_rate", "+6%")
    return vs


def speak(work, spec, texts):
    """the voice lines line0.wav ... (Google Chirp inside the free allowance, else edge-tts, else the local voice) + the English outro"""
    if True:
        vs, _ = pick_voice(spec)      # always Valluvar (free)
        vs = ab_voice(vs, spec.get("story"))      # owner 13 Dec: the A/B voice test when reel_voice.ab is set
        vs = cut_voice(spec, vs)      # owner 22 Dec: a power cut is read slower, every area clear
        used = ""
        if os.environ.get("PREVIEW_TTS") == "edge" or vs.get("engine") == "edge":
            try:
                edge_lines(work, texts, vs.get("voice", "ta-IN-ValluvarNeural"), vs.get("rate", "+8%"), vs.get("pitch", "+0Hz"),
                           outro=not spec.get("_short_end"))      # owner 22 Dec: a Tamil closing line is spoken - it gets the falling last-line voice
                used = "edge"
                print("news voice:", vs.get("voice", "ta-IN-ValluvarNeural"), vs.get("rate", ""), vs.get("pitch", ""))
            except Exception as e:
                print("news voice not available, using the AI4Bharat voice instead:", str(e)[:120])
        if not used:
            (work / "lines.json").write_text(json.dumps(texts, ensure_ascii=False))
            subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "tts.py"), str(work / "lines.json"), str(work), spec.get("voice", "female")], check=True)
        if not spec.get("_short_end"):
                english_outro(work, len(texts) - 1, vs.get("outro_voice", "en-IN-PrabhatNeural") if used else "en-IN-NeerjaNeural")


def _main_rest(spec, sents, texts, starts, ends, total, end_t, work, out_mp4, names, page_key):
    """the reel from the finished voice lines: subtitles, pictures, sound, page, frames (unchanged from main before 22 Dec)"""
    short_end = spec.get("_short_end", "")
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
    try:      # owner 20 Dec research: viewers decide in 3 s and half of ours leave by 6-7 s - the big headline stays 3-4 s (power cut as before)
        if not is_cut_news(spec):
            hook_end = max(3.0, min(4.0, hook_end))
    except Exception:
        pass
    V3.MUSIC_MOOD = news_mood(spec)
    print("background music:", V3.MUSIC_MOOD or "off")
    _am = V3.add_music
    try:      # owner 19 Dec night: TV-news sound effects (reel/newsfx.py) - the headline's way in has its own sound, a power cut a zap
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import newsfx, newsmusic
        cut_ = is_cut_news(spec)
        mood_ = "alert" if cut_ else (os.environ.get("REEL_MUSIC_MOOD") or newsmusic.mood_for(" ".join(
            [str(spec.get("cat") or ""), str(spec.get("mini") or "")] + [str(h or "") for h in (spec.get("hook") or [])])))
        if not os.environ.get("REEL_MUSIC_MOOD"):
            os.environ["REEL_MUSIC_MOOD"] = mood_
        if not os.environ.get("REEL_MUSIC_ID") and spec.get("story"):
            os.environ["REEL_MUSIC_ID"] = str(spec["story"])
        fx_ = hook_fx(spec)

        taps_ = [float(g.get("a")) for g in caps if isinstance(g, dict) and g.get("a") is not None and float(g.get("a")) >= hook_end]
        dings_ = [float(s_["a"]) + 0.1 for s_ in sents if s_.get("fact") and s_.get("a") is not None and float(s_["a"]) >= hook_end]

        try:      # owner 22 Dec: the reel that shows the BREAKING tag (live360.serious) opens with the TV breaking-news jingle
            brk_ = bool(live360.on() and live360.serious(spec))
        except Exception:
            brk_ = False
        log_hook(spec, fx_, brk_, sents)

        def _with_fx(work_, total_, _am=_am):
            newsfx.add(work_, total_, fx_, mood_, cut_, taps=taps_, dings=dings_, words=len(str((spec.get('hook') or [''])[0]).split()), breaking=brk_)
            _am(work_, total_)
        V3.add_music = _with_fx
    except Exception as e:
        print("news sound effects not set:", str(e)[:120])
    try:
        V3.build_audio(work, starts, shots, [dict(s, fact="") for s in sents], total)
    finally:
        V3.add_music = _am
    page = work / "reel4.html"
    page_html = live360.add(clock360.add(build_html(spec, shots, sents, caps, hook_end, end_t, total, R.PAGE)), spec)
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
                                                                   "design": reel_style(spec), "look": locals().get("look", "A"), "music": V3.MUSIC_MOOD, "track": getattr(sys.modules.get("newsmusic"), "LAST_TRACK", ""), "hook": hook_fx(spec), "pictures": len(spec.get("images") or [])}))
    except Exception as e:
        print("reel meta not saved:", str(e)[:100])


if __name__ == "__main__":
    main(*sys.argv[1:])
