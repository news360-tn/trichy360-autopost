"""owner 22 Dec: ONE reel design for every page and every news (no rotation). Red #D7191F, yellow #FFD233, white; near-black only for
text and outlines - never a box, fill or scrim. A power cut adds CUT_CSS: the notice
chip, a town-first headline and a yellow panel with every area (no red band, no tint on the photo). Frame 1080x1920, Anek Tamil 800 at width 88 %.

reel4.py builds the page; this module holds the look (CSS), the small scripts laid on it and the on-screen text rules."""
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RED, YELLOW, WHITE, INK = "#D7191F", "#FFD233", "#FFFFFF", "#0A0A0A"
TICKER_TOP, TICKER_H = 1538, 72
CAP_TOP, CAP_H = 1290, 230      # the subtitles end at 1520, 18 px above the ticker
SAMPLE = "கொ கௌ ஸ்ரீ க்ஷ ணூ ழு ளூ ஞ்ச ன்று 0123456789 ₹ | BREAKING NEWS"

# ------------------------------------------------------------------------------------------------ fonts
_RANGES = {"tamil": "U+0964-0965,U+0B82-0BFA,U+200C-200D,U+20B9,U+25CC", "latin": "U+0000-00FF,U+0131,U+2000-206F,U+20AC,U+2212"}


def font_css(node_modules):
    """Anek Tamil (variable weight + width) from kit/node_modules (kit/package.json). Missing: said in the log, the older
    Catamaran / Noto Sans Tamil faces draw the reel"""
    files = Path(node_modules) / "@fontsource-variable" / "anek-tamil" / "files"
    out = []
    for sub, rng in _RANGES.items():
        f = files / f"anek-tamil-{sub}-standard-normal.woff2"
        if f.exists():
            out.append(f"@font-face{{font-family:'ANEKV';font-weight:100 800;font-stretch:75% 125%;font-display:block;"
                       f"src:url('{f.resolve().as_uri()}') format('woff2');unicode-range:{rng}}}")
    if len(out) < 2:
        print(f"WARNING: Anek Tamil font not found in {files} - run npm install in kit/; the reel uses Catamaran")
    return "\n".join(out)


FONT_LOAD_JS = """async () => {
  const s = '__SAMPLE__';
  if ([...document.fonts].some(f => f.family.includes('ANEKV')))
    await Promise.all([['800', '60px'], ['700', '34px']].map(([w, z]) => document.fonts.load(w + ' ' + z + ' "ANEKV"', s)));
  await document.fonts.ready;
  return [...document.fonts].filter(f => f.family.includes('ANEKV') && f.status === 'loaded').length;
}""".replace("__SAMPLE__", SAMPLE)

# ------------------------------------------------------------------------------------------------ the look
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:#D7191F}
body{--red:#D7191F;font-family:'ANEKV','NST','CT',sans-serif;color:#fff;position:relative}
body *:not(#hb):not(#hb *){font-family:'ANEKV','NST','CT',sans-serif !important;font-stretch:88% !important;font-synthesis:none}
.ic{width:1em;height:1em;display:block}
#stage{position:absolute;inset:0;overflow:hidden}
.pic{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;opacity:0;will-change:transform,filter}
#flash{position:absolute;inset:0;z-index:7;background:#fff;opacity:0}
/* the red brand band with a yellow edge */
body::before{content:"";position:absolute;left:0;right:0;top:164px;height:208px;z-index:6;background:#D7191F;border-bottom:8px solid #FFD233;box-sizing:content-box}
#hdr{position:absolute;left:64px;top:176px;z-index:30}
#hdr .l1{display:flex;align-items:center;gap:16px;white-space:nowrap}
#hdr .nm{font-size:52px;font-weight:800;line-height:1.15;color:#fff;text-shadow:0 3px 0 rgba(0,0,0,.35)}
#hdr .tag{flex:none;background:#fff;color:#D7191F;border:3px solid #fff;border-radius:6px;font-size:32px;font-weight:800;line-height:1.1;padding:6px 16px 2px}
#hdr .sub{display:flex;align-items:center;gap:14px;font-size:36px;font-weight:700;line-height:1.1;color:#fff;text-shadow:0 2px 0 rgba(0,0,0,.3);white-space:nowrap}
#hdr .sub .dt,#hdr .src{display:inline-flex;align-items:center;gap:8px}      /* owner 20 Nov: date, then the source paper */
#hdr .src{max-width:540px;overflow:hidden;text-overflow:ellipsis}
#hdr .sub .ic,#hdr .src .ic{width:.9em;height:.9em;color:#FFD233;fill:#FFD233;flex:none}
#plogo{position:absolute;right:64px;top:178px;width:112px;height:112px;border-radius:50%;border:5px solid #FFD233;z-index:30}
#pin{position:absolute;left:64px;top:286px;z-index:30;display:flex;align-items:center;gap:10px;max-width:880px;background:#FFD233;color:#0A0A0A;
 border:3px solid #0A0A0A;border-radius:8px;padding:8px 24px 3px 14px;font-size:42px;font-weight:800;line-height:1.25}
#pin .ic{font-size:38px;color:#D7191F;flex:none;margin-top:-4px}
#pin span{display:block;white-space:nowrap;overflow:hidden;max-width:790px}
/* the headline: red bar + yellow bar, anchored low so a longer one grows upwards.
   owner 23 Dec: Instagram's icon column covers x 950+ below y 1000 - the bars may run under it, the words stop at x 920
   (the padding leaves room for the red bar's slow 3% growth and the key word's pop) */
#hook{position:absolute;left:0;right:70px;bottom:420px;z-index:22;opacity:0;text-align:left}
#hook .h1{display:block;font-size:80px;font-weight:800;line-height:1.3;color:#fff;background:#D7191F;border-left:28px solid #FFD233;padding:16px 150px 8px 56px;
 text-shadow:0 3px 0 rgba(0,0,0,.35);text-wrap:balance;overflow-wrap:anywhere}
#hook .h2{display:block;font-size:62px;font-weight:800;line-height:1.3;color:#0A0A0A;background:#FFD233;padding:12px 96px 6px 84px;text-wrap:balance;overflow-wrap:anywhere}
#hook .h2:empty{display:none}
#mini{position:absolute;left:0;right:70px;top:402px;z-index:22;opacity:0;background:#fff;color:#D7191F;box-shadow:0 8px 0 #FFD233;font-size:54px;font-weight:800;line-height:1.3;
 padding:12px 30px 8px 56px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;text-wrap:balance}
/* fact cards */
.card{position:absolute;left:0;top:600px;width:900px;z-index:23;opacity:0;display:flex;align-items:stretch;background:#fff;box-shadow:0 8px 0 #FFD233;overflow:hidden}
.card .ico{flex:none;width:150px;display:flex;align-items:center;justify-content:center;background:#D7191F;color:#fff;font-size:72px}
.card .tx{padding:22px 30px 16px;display:flex;flex-direction:column;justify-content:center;gap:4px;min-width:0;flex:1 1 auto}
.card .lb{font-size:34px;font-weight:700;color:#D7191F;letter-spacing:.5px}
.card .vl{font-size:54px;font-weight:800;line-height:1.3;color:#0A0A0A;overflow-wrap:break-word;word-break:normal;text-wrap:balance}
/* subtitles */
#cap{position:absolute;left:64px;right:180px;top:1290px;height:230px;z-index:25}
.ph{position:absolute;left:0;right:0;bottom:0;text-align:left;font-size:66px;font-weight:800;line-height:1.3;color:#fff;opacity:0;
 -webkit-text-stroke:8px #0A0A0A;paint-order:stroke fill;text-shadow:0 4px 14px rgba(0,0,0,.6);text-wrap:balance}
.ph span{display:inline-block;transform-origin:50% 70%;margin-right:.3em}
.ph span.on{color:#FFD233}
/* the full-details table */
#sum{position:absolute;left:64px;right:64px;top:530px;z-index:24;opacity:0;background:#fff;box-shadow:0 8px 0 #FFD233;overflow:hidden}
#sum .st{background:#D7191F;color:#fff;font-size:52px;font-weight:800;padding:16px 34px 10px;display:flex;align-items:center;gap:16px}
#sum .st .ic{font-size:44px;margin-top:-6px}
#sum .row{display:flex;align-items:center;gap:22px;padding:14px 96px 8px 30px;border-top:2px solid #F3C9CB;opacity:0}
#sum .row .ic{flex:none;font-size:42px;color:#D7191F;margin-top:-6px}
#sum .row .l{flex:none;width:210px;font-size:34px;font-weight:700;line-height:1.2;color:#D7191F;overflow:hidden}
#sum .row .v{font-size:46px;font-weight:800;line-height:1.3;color:#0A0A0A;text-wrap:balance}
/* ticker */
#nwtk{position:absolute;left:0;right:0;top:1538px;height:72px;z-index:28;display:flex;align-items:center;overflow:hidden;background:#FFD233;opacity:0}
#nwtk .lb{position:relative;z-index:2;flex:none;height:100%;display:flex;align-items:center;background:#D7191F;color:#fff;font-size:38px;font-weight:800;line-height:1;
 padding:6px 28px 0;white-space:nowrap}
#nwtk .tx{position:relative;z-index:1;white-space:nowrap;color:#0A0A0A;font-size:38px;font-weight:800;line-height:72px;padding-left:28px}
#nwtk .tx b{color:#D7191F;padding:0 20px}
/* end card */
#end{position:absolute;inset:0;z-index:40;opacity:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:32px;text-align:center;
 padding:0 160px 240px;background:#fff}
#end img{width:250px;height:250px;border-radius:50%;border:8px solid #D7191F}
#end .e1{font-size:72px;font-weight:800;line-height:1.3;color:#0A0A0A;text-wrap:balance}
#end .e2{white-space:nowrap;background:#D7191F;color:#fff;font-size:56px;font-weight:800;line-height:1.1;letter-spacing:1px;padding:18px 44px 10px;border-radius:999px}
#end .e4{max-width:920px;background:#FFD233;color:#0A0A0A;font-size:48px;font-weight:800;line-height:1.3;border-radius:12px;padding:12px 30px 6px;text-wrap:balance}
#end .e3{color:#D7191F;font-size:48px;font-weight:800}
#ckend .tk line{stroke:#D7191F !important}#ckend .pr{stroke:#D7191F !important;filter:none !important}#ckend .tr{stroke:rgba(215,25,31,.25) !important}

/* the chip above the headline: BREAKING NEWS, or the kind of news */
#lvbrk{position:absolute;left:40px;z-index:31;background:#FFD233;color:#D7191F;font-size:40px;font-weight:800;line-height:1;letter-spacing:1.5px;display:flex;align-items:center;
 gap:14px;padding:6px 24px 0;border:3px solid #0A0A0A;opacity:0;white-space:nowrap;height:66px;overflow:hidden}
#lvbrk.row{height:58px;font-size:34px;left:auto;right:64px}
#lvbrk i{width:18px;height:18px;border-radius:50%;background:#D7191F;margin-top:-6px}
/* reel/live360.py's place card in this design's colours */
#lvmap{background:#fff !important;border-radius:0 !important;box-shadow:0 0 0 4px #D7191F !important}
#lvmap path{fill:rgba(255,210,51,.5) !important;stroke:#D7191F !important}
#lvmap .p{fill:#D7191F !important} #lvmap .r{stroke:#D7191F !important}
#lvmap .t i{color:#D7191F !important;font-size:32px !important}#lvmap .t b{color:#0A0A0A !important}#lvmap .t span{color:#0A0A0A !important;font-size:32px !important}
"""

# condolence: quiet - no flash, no blinking, white sub bar and ticker (its chip says இரங்கல், never BREAKING)
CALM_CSS = """
#flash{display:none !important}
#hook .h2{background:#fff;color:#D7191F}
#nwtk{background:#fff}
.ph span.on{color:#FFE3E4}
"""

# "AI Illustration" under the logo (the pin row leaves room for it)
AI_CSS = ("#ailbl{position:absolute;right:64px;top:296px;z-index:31;display:flex;align-items:center;gap:8px;padding:8px 14px 4px 10px;background:#fff;color:#0A0A0A;"
          "border:3px solid #D7191F;border-radius:6px;font-size:30px;font-weight:700;line-height:1;white-space:nowrap;pointer-events:none}"
          "#ailbl svg{flex:none;margin-top:-4px}#ailbl path{fill:#D7191F}#pin{max-width:680px}#pin span{max-width:600px}")

# a power cut: the same fonts and colours in the notice layout the owner kept - no band, no tint; everything is there from frame 1
CUT_CSS = """
body{--h1max:390;--h2max:200}
body::before{display:none}
#hdr .nm{-webkit-text-stroke:9px #0A0A0A;paint-order:stroke fill}
#hdr .sub{-webkit-text-stroke:7px #0A0A0A;paint-order:stroke fill}
#hdr .tag{background:#D7191F;color:#fff}
#pin{background:#fff;border:3px solid #D7191F;border-radius:999px}
#hook{left:64px;right:170px;top:530px;bottom:auto}
#hook::before{content:"⚡ மின்தடை அறிவிப்பு";display:table;margin-bottom:22px;background:#D7191F;color:#fff;font-size:46px;font-weight:800;line-height:1.2;
 padding:14px 28px 8px 22px;border-left:20px solid #FFD233;border-radius:0 14px 14px 0}
#hook .h1{background:none;border:0;padding:0 40px 0 0;color:#FFD233;font-size:100px;line-height:1.25;-webkit-text-stroke:14px #7A0A10;paint-order:stroke fill;text-shadow:0 8px 24px rgba(0,0,0,.45)}
#hook .h2{margin-top:18px;background:#fff;color:#D7191F;font-size:60px;white-space:pre-line;padding:12px 26px 6px;border-left:14px solid #FFD233}
#hook .h3w{margin-top:16px}
#hook .h3{display:inline-block;max-width:100%;background:#FFD233;color:#0A0A0A;border:4px solid #D7191F;border-radius:12px;font-size:40px;font-weight:800;line-height:1.3;padding:10px 22px 4px;text-wrap:balance}
#mini,.card,#lvmap,#sum{display:none !important}
#cutp{position:absolute;left:48px;right:70px;top:390px;z-index:27;opacity:0;background:#FFD233;border-top:12px solid #D7191F;border-radius:0 0 18px 18px;padding:18px 90px 20px 28px;overflow:hidden}
#cutp .hd{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:12px}
#cutp .tt{font-size:46px;font-weight:800;line-height:1.2;color:#fff;background:#D7191F;padding:10px 22px 4px;border-radius:10px}
#cutp .pg{font-size:40px;font-weight:800;color:#D7191F;background:#fff;border-radius:999px;padding:6px 20px 2px;white-space:nowrap}
#cutp .sb{display:inline-block;max-width:100%;font-size:36px;font-weight:800;line-height:1.3;color:#fff;background:#D7191F;border-radius:999px;padding:4px 22px 0;margin:0 0 10px;white-space:nowrap;overflow:hidden}
#cutp .ls{display:grid;grid-template-columns:1fr 1fr;column-gap:14px;row-gap:10px}
#cutp .it{background:#fff;color:#0A0A0A;border-radius:10px;font-size:var(--cfs,46px);font-weight:800;line-height:1.35;padding:6px 14px 0;white-space:nowrap;overflow:hidden}
#cutp .it.w{grid-column:span 2;white-space:normal;text-wrap:balance}
#cutp .ft{font-size:32px;font-weight:800;line-height:1.3;color:#D7191F;margin-top:12px;white-space:nowrap;overflow:hidden}
#cutp .pp{display:none}
"""

# ------------------------------------------------------------------------------------------------ scripts
# one way in: both headline bars are there from the first frame, then the key word turns yellow and the red bar grows a little
HOOK_JS = """<script>(function(){const old=window.renderAt,h1=document.querySelector('#hook .h1');if(!old||!h1)return;
const cl=x=>Math.max(0,Math.min(1,x));let done=false,kw=null;
function split(){done=true;const tx=h1.textContent,ws=[];h1.textContent='';tx.split(/( +)/).forEach(q=>{if(!q)return;if(/^ +$/.test(q)){h1.appendChild(document.createTextNode(q));return}
 const e=document.createElement('span');e.textContent=q;e.style.display='inline-block';h1.appendChild(e);ws.push(e)});if(ws.length>1)kw=ws.find(e=>/[0-9]/.test(e.textContent))||ws[ws.length-1];}
window.renderAt=function(t){old(t);try{if(!done)split();const calm=document.body.classList.contains('calm');
 if(kw){kw.style.color=t>=0.45?'#FFD233':'';kw.style.transform=calm?'none':'scale('+(1+0.1*Math.sin(Math.PI*cl((t-0.45)/0.35))).toFixed(3)+')';}
 const he=(typeof D!=='undefined'&&D.hook_end)||3;h1.style.transformOrigin='0% 50%';h1.style.transform=calm?'none':'scale('+(1+0.03*cl((t-0.7)/Math.max(0.5,he-0.7))).toFixed(4)+')';
}catch(e){}};})();</script>"""

# the chip: above the headline while it shows (wiped in from the left), then small at the end of the place row when there is room
CHIP_JS = """<script>(function(){const old=window.renderAt,c=document.getElementById('lvbrk');if(!old||!c)return;const cl=x=>Math.max(0,Math.min(1,x));
window.renderAt=function(t){old(t);try{const pin=document.getElementById('pin').getBoundingClientRect();
 if(t<D.hook_end){const y=document.getElementById('hook').getBoundingClientRect().top-82;c.className='';c.style.top=y+'px';
  c.style.opacity=y>=pin.bottom+10?1-cl((t-(D.hook_end-0.25))/0.25):0;c.style.clipPath='inset(0 '+(100-100*cl((t+0.08)/0.3)).toFixed(1)+'% 0 0)';}
 else{c.className='row';c.style.clipPath='none';c.style.top=(pin.top+(pin.height-c.offsetHeight)/2)+'px';
  c.style.opacity=(t<D.end_t&&!document.getElementById('ailbl')&&pin.right+24<=1016-c.offsetWidth)?cl((t-D.hook_end)/0.3):0;}
 c.querySelector('i').style.opacity=(c.dataset.live&&!(Math.floor(t*2.5)%2))?0.3:1;
}catch(e){}};})();</script>"""


def chip_html(text, breaking=False):
    return f'<div id="lvbrk"{" data-live=1" if breaking else ""}><i></i>{html.escape(text)}</div>'


# the yellow ticker with this news's own details: there at once after the headline, gone on the end card / under an ad
TICKER_JS = """<script>(function(){const old=window.renderAt;const L=__LIST__;if(!L.length)return;
const tk=document.createElement('div');tk.id='nwtk';tk.innerHTML='<div class="lb">செய்திகள்</div><div class="tx"></div>';document.body.appendChild(tk);
const tx=tk.querySelector('.tx');const E=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;');const one=L.map(E).join('<b>•</b>')+'<b>•</b>';tx.innerHTML=one+one+one+one;
window.renderAt=function(t){old(t);try{const hide=document.getElementById('adbox')||document.getElementById('hb');
 tk.style.opacity=(hide||t>=D.end_t||t<D.hook_end)?0:1;
 const w=tx.scrollWidth/4||1;tx.style.transform='translateX('+(-((t*125)%w)).toFixed(1)+'px)';}catch(e){}};})();</script>"""

# one idea per frame: the short headline bar steps aside while a fact card or the details table is up
ONE_IDEA_JS = """<script>(function(){const old=window.renderAt;if(!old)return;
window.renderAt=function(t){old(t);try{const m=document.getElementById('mini');if(!m)return;
 if([...document.querySelectorAll('.card,#sum')].some(e=>+e.style.opacity>0.02&&getComputedStyle(e).visibility!=='hidden'))m.style.opacity=0;}catch(e){}};})();</script>"""

# fit after the fonts: subtitles at most 2 lines, the FOLLOW pill inside the frame, a long place name loses its first parts
FIT_JS = """<script>(function(){
window.fitAll=function(){
 const all=(q,f)=>document.querySelectorAll(q).forEach(f);
 const V=(n,d)=>parseFloat(getComputedStyle(document.body).getPropertyValue(n))||d;
 all('.ph',e=>fitEl(e,180,52));      /* two lines */
 all('.ph',e=>{let fs=parseFloat(getComputedStyle(e).fontSize),n=0;while(fs>40&&n++<40&&[...e.querySelectorAll('span')].some(s=>s.offsetLeft+s.offsetWidth>e.clientWidth+1)){fs-=2;e.style.fontSize=fs+'px';}});
 all('.card .vl',e=>fitEl(e,150,40));
 /* owner 23 Dec: the headline is measured by its words, not scrollWidth (a long word ran into the padding and under the icons) */
 const head=(e,maxH,min)=>{if(!e)return;const r=document.createRange();r.selectNodeContents(e);
  const over=()=>{const lim=e.getBoundingClientRect().right-parseFloat(getComputedStyle(e).paddingRight)+1;return [...r.getClientRects()].some(c=>c.right>lim)};
  e.style.overflowWrap='normal';let fs=parseFloat(getComputedStyle(e).fontSize),n=0;while((over()||e.offsetHeight>maxH)&&fs>min&&n++<60){fs-=2;e.style.fontSize=fs+'px';}
  e.style.overflowWrap='';};      /* still too wide at the smallest size: the word breaks */
 head(document.querySelector('#hook .h1'),V('--h1max',250),64); head(document.querySelector('#hook .h2'),V('--h2max',190),52);
 all('#hook .h3',e=>fitEl(e,150,34));
 fitEl(document.getElementById('mini'),170,40); all('#sum .v',e=>fitEl(e,130,38)); all('#sum .l',e=>fitEl(e,84,30));
 const e2=document.querySelector('#end .e2');if(e2){let f=56;while(e2.offsetWidth>760&&f>36){f-=2;e2.style.fontSize=f+'px';}}
 const p=document.querySelector('#pin span');if(p){const over=()=>p.scrollWidth>p.clientWidth+1;let parts=p.textContent.split(',').map(x=>x.trim()).filter(Boolean);
  while(over()&&parts.length>1){parts.shift();p.textContent=parts.join(', ');}let f=42;while(over()&&f>32){f-=2;p.style.fontSize=f+'px';}}
};})();</script>"""

# owner 23 Dec: no full-width red band on top - each piece of the header in its own box (red box: white / yellow words; white box:
# red words; yellow box: black words, a red icon), the same on a power cut
# owner 24 Dec: fewer boxes - the page name (bigger) and the news word are one box, the date and the source one white box
HEAD_BOX_CSS = """
body::before{display:none}
#hdr{top:186px}#hdr .l1{display:none}
#hdr .nm{font-size:1em;line-height:1.1;text-shadow:none;-webkit-text-stroke:0}#hdr .nm b{color:#FFD233;font-weight:800}
#plogo{top:144px;width:112px;height:112px}
#pin{top:260px;font-size:48px;border:0}#pin .ic{color:#D7191F}
#pin .tag{flex:none;background:none;color:#D7191F;border:0;border-left:3px solid #D7191F;border-radius:0;margin-left:10px;padding:5px 0 0 20px;font-size:40px;font-weight:800;line-height:1.1;white-space:nowrap}
#ailbl{top:272px}#mini{top:352px}
#hdr .sub{gap:0;width:fit-content;font-size:34px;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 4px 12px rgba(0,0,0,.35);text-shadow:none;-webkit-text-stroke:0}
#hdr .sub>*{color:#0A0A0A;padding:8px 16px 2px}#hdr .sub .nm{background:#D7191F;color:#fff}
#hdr .src{border-left:3px solid #D7191F}
#hdr .sub .ic,#hdr .src .ic{color:#D7191F !important;fill:#D7191F !important}
#pin{background:#FFD233;color:#0A0A0A;border-radius:10px;box-shadow:0 4px 12px rgba(0,0,0,.35)}
"""
# owner 24 Dec: the second look of a news reel, compared with the boxes above on real views - the earlier red band, improved: slimmer
# (the photo gets the room), "360" in yellow, a bigger logo, the place and the news chip sitting on the band's yellow edge
HEAD_BAND_CSS = """
body::before{top:140px;height:148px;background:linear-gradient(180deg,#E3222B 0%,#D7191F 45%,#B31218 100%);box-shadow:0 10px 24px rgba(0,0,0,.3)}
#hdr{top:186px}#hdr .l1{display:none}
#hdr .nm{font-size:1em;line-height:1.1;text-shadow:none;-webkit-text-stroke:0}#hdr .nm b{color:#FFD233;font-weight:800}
#plogo{top:144px;width:112px;height:112px}
#pin{top:260px;font-size:48px;border:0}#pin .ic{color:#D7191F}
#pin .tag{flex:none;background:none;color:#D7191F;border:0;border-left:3px solid #D7191F;border-radius:0;margin-left:10px;padding:5px 0 0 20px;font-size:40px;font-weight:800;line-height:1.1;white-space:nowrap}
#ailbl{top:272px}#mini{top:352px}
#hdr{top:190px}
#hdr .sub{gap:0;font-size:36px;text-shadow:none}#hdr .sub>*{padding:0 18px}#hdr .sub>*:first-child{padding-left:0}#hdr .sub>*+*{border-left:3px solid rgba(255,255,255,.55)}
#pin{background:#fff;border-left:14px solid #D7191F;border-radius:6px;box-shadow:0 4px 12px rgba(0,0,0,.35)}
#lvbrk.row{border:0;border-radius:6px;background:#D7191F;color:#fff;box-shadow:0 4px 12px rgba(0,0,0,.35)}#lvbrk.row i{background:#FFD233}
#ailbl{border:0;box-shadow:0 4px 12px rgba(0,0,0,.35)}
"""
LOOKS = {"box": HEAD_BOX_CSS, "band": HEAD_BAND_CSS}


def look_for(num, looks):
    """the look of news number num: the looks of poster/config.json "reel_looks" take turns. One name in the list = every reel has it;
    empty or unknown = the boxes. The turn slips by one every 4 news, so a look is never tied to the voice or headline-sound turns."""
    on = [x for x in (looks if isinstance(looks, list) else []) if x in LOOKS] or ["box"]
    return on[(num + num // 4) % len(on)]


# owner 24 Dec: the news is the big thing, not the brand - the page name is a small word on the date line; the place and the kind of
# news stand together in the big box. A place too long for both keeps the place alone.
HEAD_ORDER_JS = """<script>(function(){const s=document.querySelector('#hdr .sub'),nm=document.querySelector('#hdr .nm'),tg=document.querySelector('#hdr .tag'),p=document.getElementById('pin');
if(s&&nm)s.insertBefore(nm,s.firstChild);const put=!!(p&&tg&&tg.textContent.trim());if(put)tg.remove();
const f0=window.fitAll;window.fitAll=function(){if(tg&&put)tg.remove();if(f0)f0();try{if(!put)return;const sp=p.querySelector('span'),cut=()=>sp&&sp.scrollWidth>sp.clientWidth+1,was=cut();p.appendChild(tg);const a=document.getElementById('ailbl'),c=document.getElementById('lvbrk');let lim=(a?a.getBoundingClientRect().left:1032)-16;
 if(!a&&c&&c.dataset.live){const k=c.className;c.className='row';lim=1016-c.offsetWidth-24;c.className=k;}      /* BREAKING NEWS keeps its place at the end of this row */
 const over=()=>p.getBoundingClientRect().right>lim||p.scrollWidth>p.clientWidth+1||(cut()&&!was);
 let f=40;while(over()&&f>32){f-=2;tg.style.fontSize=f+'px';}if(over())tg.remove();}catch(e){}};})();</script>"""

# owner 23 Dec: a long page name (கோயம்புத்தூர் 360), a long news word, a long source - the header rows never reach the logo:
# their letters get a little smaller, the source line ends with "…"
HEAD_FIT_JS = """<script>(function(){const f0=window.fitAll;window.fitAll=function(){if(f0)f0();try{
 const lg=document.getElementById('plogo'),lim=(lg?lg.getBoundingClientRect().left:904)-16;
 const shrink=(row,els,min)=>{let n=0;while(row&&row.getBoundingClientRect().right>lim&&n++<40){let done=true;
  els.forEach(e=>{if(!e)return;const fs=parseFloat(getComputedStyle(e).fontSize);if(fs>min){e.style.fontSize=(fs-2)+'px';done=false;}});if(done)break;}};
 const l1=document.querySelector('#hdr .l1'),sub=document.querySelector('#hdr .sub');
 shrink(l1,[document.querySelector('#hdr .tag')],26);      /* the news word first, then the page name */
 shrink(l1,[document.querySelector('#hdr .nm'),document.querySelector('#hdr .tag')],34);
 shrink(sub,[sub],28);
 /* owner 24 Dec: still too long with the page name on this line: the year goes, then the word before the paper's name - the paper's own name is never cut for them */
 for(const [q,re] of [['.dt',/\\s*20\\d\\d\\s*$/],['.src',/செய்தி:\\s*/]]){if(sub.getBoundingClientRect().right<=lim)break;const e=sub.querySelector(q);if(!e)continue;
  const w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);let x;while((x=w.nextNode()))x.textContent=x.textContent.replace(re,'');sub.style.fontSize='';shrink(sub,[sub],28);}
 const src=document.querySelector('#hdr .src');if(src&&sub.getBoundingClientRect().right>lim){src.style.maxWidth=Math.max(160,lim-src.getBoundingClientRect().left)+'px';}
}catch(e){}};})();</script>"""

# owner 24 Dec: the power-cut notice as one card in the news look - a red headline, the time big with a clock, the lead areas; the
# area pages keep the day, the date and the time on screen (they were gone after the headline, 4 s into the reel)
CUT_CLEAN_CSS = """
body{--h1max:300}
#hook{left:64px;right:130px;top:470px}
#hook::before{margin-bottom:0;background:#FFD233;color:#0A0A0A;border:0;border-radius:12px 12px 0 0;font-size:46px;padding:13px 28px 5px 24px}
#hook .h1{background:#D7191F;color:#fff;-webkit-text-stroke:0;font-size:104px;line-height:1.24;padding:24px 30px 10px;border-radius:0 14px 0 0;text-shadow:0 3px 0 rgba(0,0,0,.3)}
#hook .h2{margin:0;border:0;background:#fff;color:#0A0A0A;padding:20px 30px 10px;font-size:78px;line-height:1.25}
#hook .h2:has(svg){white-space:nowrap;display:flex;align-items:center;gap:20px}
#hook .h2 svg{flex:none;width:66px;height:66px;margin-top:-8px}
#hook .h3w{margin:0}
#hook .h3{display:block;border:0;border-radius:0 0 14px 14px;font-size:46px;padding:16px 30px 8px;box-shadow:none}
#cutp{left:64px;right:130px;top:356px;background:#fff;padding:0;border-radius:18px}
#cutp .hd{background:#D7191F;margin:0;padding:16px 24px 8px}
#cutp .tt{background:none;padding:0;font-size:50px;white-space:nowrap}#cutp .tt b{color:#FFD233}
#cutp .tm{background:#FFD233;color:#0A0A0A;font-size:54px;font-weight:800;line-height:1.25;padding:12px 24px 4px;display:flex;align-items:center;gap:16px;white-space:nowrap}
#cutp .tm svg{flex:none;width:48px;height:48px;margin-top:-6px}
#cutp .sb{display:block;background:none;color:#D7191F;font-size:40px;padding:16px 24px 0;margin:0}
#cutp .ls{padding:12px 24px 4px;gap:12px;grid-auto-flow:dense}
#cutp .it{background:#FFF1C2;padding:11px 16px 3px;border-radius:10px}
#cutp .ft{font-size:33px;margin:8px 0 0;padding:0 24px 14px}
"""
CUT_NOTICE_JS = """<script>(function(){const C=__DATA__,K='<svg viewBox="0 0 24 24" fill="none" stroke="#D7191F" stroke-width="2.6" stroke-linecap="round"><circle cx="12" cy="12" r="9.5"/><path d="M12 6.5V12l3.6 2.2"/></svg>',E=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;');
const h2=document.querySelector('#hook .h2'),hk=document.getElementById('hook');
if(h2&&C.time)h2.innerHTML=K+'<span>'+E(C.time)+'</span>';
let w=document.querySelector('#hook .h3w');if(!w&&C.count){w=document.createElement('div');w.className='h3w';w.innerHTML='<span class="h3"></span>';hk.appendChild(w);}
if(w&&C.areas)w.firstChild.textContent=C.areas;
document.querySelectorAll('#cutp .pp').forEach(p=>{const t=p.querySelector('.tt');if(C.day)t.innerHTML='⚡ '+E(C.day)+' <b>மின்தடை</b>';
 if(C.panel_time){const d=document.createElement('div');d.className='tm';d.innerHTML=K+'<span>'+E(C.panel_time)+'</span>';p.querySelector('.hd').after(d);}});
const f0=window.fitAll;window.fitAll=function(){if(f0)f0();const s=h2&&h2.querySelector('span');if(s){let f=78;h2.style.fontSize=f+'px';while(s.getBoundingClientRect().right>h2.getBoundingClientRect().right-24&&f>44){f-=2;h2.style.fontSize=f+'px';}}
 document.querySelectorAll('#cutp .pp').forEach(p=>{const o=p.style.display;p.style.display='block';const t=p.querySelector('.tt'),g=p.querySelector('.pg');let f=50;while(t.getBoundingClientRect().right+24>g.getBoundingClientRect().left&&f>32){f-=2;t.style.fontSize=f+'px';}if(document.querySelectorAll('#cutp .pp').length<2)g.style.display='none';
  const m=p.querySelector('.tm');if(m){let q=54;const e=m.firstChild.nextSibling;while(e.getBoundingClientRect().right>m.getBoundingClientRect().right-20&&q>34){q-=2;m.style.fontSize=q+'px';}}p.style.display=o;});};
})();</script>"""
_MONTHS = "ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்"


def cut_facts(spec,sents):
    """what the notice shows on every page - only what the checked text says; anything not certain is left out"""
    hook = [str(x or "") for x in list(spec.get("hook") or [])] + ["", "", ""]
    say = " ".join(str(s.get("say") or "") for s in sents)
    ds = {(m, int(d)) for m, d in re.findall(rf"(?<![\u0B80-\u0BFF])({_MONTHS})\s*(\d{{1,2}})(?![\d.:]|\s*மணி)",say)}
    date = "%s %d" % next(iter(ds)) if len(ds)==1 else ""
    w = re.search(r"நாளை மறுநாள்|நாளை|இன்று",hook[0])
    w = w.group(0) if w else ""
    parts = [p.strip() for p in hook[1].split("•")]
    time = parts[0] if re.search(r"\d",parts[0]) and "பகுதி" not in parts[0] else ""
    m = re.fullmatch(r"(.+?)(?:\s*மணி)?\s*முதல்\s+(.+?மணி)(?:\s*வரை)?",time)      # "10 மணி முதல் 12.30 மணி வரை" -> "10 – 12.30 மணி"
    if m:
        time = f"{m.group(1)} – {m.group(2)}"
    n = next((re.search(r"\d+",p).group(0) for p in parts if re.search(r"\d+\s*பகுதி",p)),"")
    lead = re.sub(r"\s*\+\s*\d+\s*பகுதிகள்", "", hook[2]) if n else hook[2]      # the total is not known: the line stays as written
    clocks = set(re.findall(r"(\d{1,2}(?:[.:]\d\d)?)\s*மணி",say))
    return {"day":", ".join(x for x in (w,date) if x),"date":date,"time":time,"count":n,
            "areas":(f"{lead} உள்ளிட்ட {n} பகுதிகள்" if lead and n else lead or (f"{n} பகுதிகள்" if n else "")),
            "panel_time":time if len(clocks)<=2 else ""}


def cut_notice(spec, sents):
    """(css, script) of the notice card and the day / time lines of the area pages"""
    c = cut_facts(spec, sents)
    chip = "மின்தடை அறிவிப்பு" + (" • " + c["date"] if c["date"] else "")
    return "#hook::before{content:%s}\n" % json.dumps(chip, ensure_ascii=False), CUT_NOTICE_JS.replace("__DATA__", json.dumps(c, ensure_ascii=False))


# owner 24 Dec: motion - a light runs over the headline, the chip and the place; the ticker is drawn from the left; a power cut
# opens with two short lightning flickers and its area names come in one after the other. Not on a condolence. No light before
# 1.05 s: the cover picture is taken at 0.9 s.
MOTION_CSS = """
.shn{position:absolute;overflow:hidden;pointer-events:none;z-index:40}
.shn i{position:absolute;top:-20%;height:140%;width:170px;left:0;background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.75) 50%,rgba(255,255,255,0));filter:blur(3px)}
"""
MOTION_JS = """<script>(function(){const old=window.renderAt;if(!old||typeof D==='undefined')return;const cl=x=>Math.max(0,Math.min(1,x)),eo=x=>1-Math.pow(1-cl(x),3);
const mk=()=>{const d=document.createElement('div');d.className='shn';d.innerHTML='<i></i>';document.body.appendChild(d);return d};
const L=[],q=s=>document.querySelector(s);
/* a light runs over the box s from time a for dur seconds */
function add(get,times,dur,vis){L.push({d:mk(),get,times,dur,vis});}
const H=D.hook_end;
add(()=>q('#hook .h1'),[1.05,2.5],0.6,t=>t<H-0.25);
add(()=>q('#lvbrk'),[1.8,H+0.5,H+4.5,H+8.5,H+12.5,H+16.5,H+20.5],0.5,t=>t<D.end_t);
add(()=>q('#pin'),[1.2,H+0.1,H+6,H+12,H+18,H+24,H+30],0.9,t=>t<D.end_t);
add(()=>q('#cutp .pp:not([style*="none"]) .hd'),[H+0.6,H+5,H+10,H+15,H+20,H+25],0.7,t=>t>H&&t<D.end_t);
add(()=>q('#end .e2'),[D.end_t+0.5],0.6,t=>t>D.end_t);
const cut=!!q('#cutp');
window.renderAt=function(t){old(t);try{
 L.forEach(o=>{const a=o.times.find(x=>t>=x&&t<x+o.dur),e=o.get();if(a===undefined||!e||!o.vis(t)||(e.style&&e.style.opacity==='0')){o.d.style.display='none';return}
  const r=e.getBoundingClientRect(),u=(t-a)/o.dur;o.d.style.cssText='display:block;left:'+r.left+'px;top:'+r.top+'px;width:'+r.width+'px;height:'+r.height+'px';
  o.d.firstChild.style.transform='translateX('+(-190+(r.width+380)*u)+'px) skewX(-20deg)';});
 const tk=document.getElementById('nwtk');if(tk&&t>=H)tk.style.clipPath='inset(0 '+(100-100*eo((t-H)/0.45)).toFixed(1)+'% 0 0)';      /* the ticker is drawn from the left */
 document.querySelectorAll('.card').forEach(c=>{const i=c.querySelector('.ico .ic,.ico svg');if(i&&+c.style.opacity>0.02){i.style.transform='scale('+(1+0.10*Math.sin(t*5)).toFixed(3)+')';}});
 if(cut){      /* two short lightning flickers over the photo, then the area names come in one after the other */
  const st=document.getElementById('stage');let b=1;[0.12,0.34].forEach(x=>{const k=(t-x)/0.16;if(k>=0&&k<1)b=1+0.55*(1-k)});if(st)st.style.filter=b>1?'brightness('+b.toFixed(2)+')':'none';
  const pp=[...document.querySelectorAll('#cutp .pp')],per=(D.end_t-H)/pp.length,k=Math.min(pp.length-1,Math.floor((t-H)/per));
  if(t>=H&&pp[k]){const u=t-H-k*per;pp[k].querySelectorAll('.it').forEach((e,i)=>{const v=eo((u-0.2-i*0.07)/0.3);e.style.opacity=v;e.style.transform='translateX('+(-36*(1-v)).toFixed(1)+'px)';});}
 }}catch(e){}};
})();</script>"""

# owner 23 Dec: the ticker sits just above Instagram's profile picture and name (from y 1712), the subtitles just above it; with a
# sponsor ad (from y 1548) both stay where they were. The small fact cards and the place card are smaller, start on the
# header's left line (x 64), as do the headline bars, their chip and the short headline bar and are as wide as their words (never past the logo's right edge, x 1016)
TICKER_LOW_CSS = """
#nwtk{top:1624px}#cap{top:1376px}
#hook{left:64px}#lvbrk{left:64px}
#mini{left:64px;right:auto;width:fit-content;max-width:952px;padding:12px 30px 8px 30px;box-sizing:border-box}
#lvmap{left:64px !important;right:auto;width:fit-content;max-width:952px !important;height:168px !important;padding-right:34px}
#lvmap svg{width:140px !important;height:140px !important}#lvmap .t i{display:block;width:fit-content;background:#FFD233;color:#0A0A0A !important;border-radius:999px;padding:5px 16px 0;font-size:28px !important}#lvmap .t b{font-size:42px !important}
.card{left:64px;right:auto;width:fit-content;max-width:952px;min-width:0}
.card .ico{width:100px;font-size:50px}.card .tx{padding:14px 26px 10px}.card .lb{font-size:28px;align-self:flex-start;background:#FFD233;color:#0A0A0A;border-radius:999px;padding:5px 16px 0;font-weight:800}.card .vl{font-size:44px}
body:has(#adbox) #nwtk{top:%dpx}body:has(#adbox) #cap{top:%dpx}
""" % (TICKER_TOP, CAP_TOP)

# ------------------------------------------------------------------------------------------------ the words on screen
# topic (research_free/learned.topic, topicmix) -> the Tamil word of the chip
TOPIC_LABELS = {"power_cut": "மின்தடை", "accident": "விபத்து", "crime": "குற்றச் செய்தி", "civic": "மக்கள் குறை", "weather": "வானிலை எச்சரிக்கை", "jobs": "வேலைவாய்ப்பு",
                "education": "கல்வி", "temple": "ஆன்மிகம்", "poultry_agri": "விவசாயச் செய்தி", "sports_culture": "விளையாட்டு",
                "other": "உள்ளூர் செய்தி", "politics": "உள்ளூர் செய்தி", "death": "இரங்கல்"}
LABEL_MAX = 14      # letters as read (Tamil clusters)
CONDOLENCE = re.compile(r"காலமான|காலமானார்|இரங்கல்|நினைவஞ்சலி|அஞ்சலி|இயற்கை எய்தி|மறைவுக்கு|மறைந்தார்")
# illness alone is not a death: a hospital admission never gets the condolence chip
SICK = re.compile(r"உடல்\s*நலக்\s*குறைவால்")
DIED = re.compile(r"உயிரிழ|உயிர்\s*இழ|மரண|இறந்த|மறைவு")
VIOLENT = re.compile(r"விபத்து|விபத்தில்|கொலை|மோதி|தாக்கி|தற்கொலை|வெட்டி|குத்தி|மூழ்கி|சடலம")


def plain(t):
    return re.sub(r"<[^>]+>", "", str(t or "")).strip()


def clusters(t):
    """letters as read: a Tamil vowel sign or dot belongs to its letter"""
    return len(re.sub(r"[\u0B82\u0BBE-\u0BCD\u0BD7\u200C\u200D]", "", str(t)))


def _story_text(spec):
    return " ".join([plain(spec.get("cat")), plain(spec.get("mini"))] + [plain(x) for x in (spec.get("hook") or [])])


def is_calm(spec):
    """a condolence / natural-death story: told quietly (an accident or a murder is not this)"""
    t = _story_text(spec or {})
    return bool(CONDOLENCE.search(t) or (SICK.search(t) and DIED.search(t))) and not VIOLENT.search(t)


WATER = re.compile(r"குடிநீர்")
TROUBLE = re.compile(r"இல்லை|தட்டுப்பாடு|புகார்|அவதி|உடைப்பு|வீணா|பாதிப்பு|போராட்ட|மறியல்")


def cut_line(s):
    """the second headline bar of a power cut: the time range never breaks, the area count goes on its own line"""
    parts = s.split(" • ")
    if "–" in parts[0]:
        a, b = (x.strip().replace(" ", "\u00a0") for x in parts[0].split("–", 1))
        parts[0] = a + ("\u00a0–\u00a0" if len(parts[0]) <= 18 else "\u00a0–\n") + b      # a long range breaks at the dash only
    return "\n".join(parts)


def chip_label(spec):
    """the word of the chip (at most 3 words): condolence, a water complaint, the story's own Tamil category when it is short enough,
    else the topic's label"""
    spec = spec or {}
    if is_calm(spec):
        return TOPIC_LABELS["death"]
    text = _story_text(spec)
    if WATER.search(text) and TROUBLE.search(text):
        return "குடிநீர் பிரச்சனை"
    cat = plain(spec.get("cat"))
    if cat and re.search(r"[\u0B80-\u0BFF]", cat) and len(cat.split()) <= 3 and clusters(cat) <= LABEL_MAX and "அரசியல்" not in cat:
        return cat
    try:
        rf = str(HERE.parent / "research_free")
        if rf not in sys.path:
            sys.path.append(rf)
        import learned
        topic = learned.topic(_story_text(spec))
    except Exception:
        topic = "other"
    return TOPIC_LABELS.get(topic, TOPIC_LABELS["other"])


PLACE_END = re.compile(r"(?:அருகே|அருகில்|பகுதியில்|பகுதிகளில்|ில்)\s*[,:!]?$")
EVENT = re.compile(r"விபத்து|உயிரிழ|பலி|சாவு|மரண|கொலை|கைது|திருட|கொள்ளை|மோசடி|தீ\s|தீப்|மோதி|கவிழ்|இல்லை|போராட்ட|மறியல்|முற்றுகை|முகாம்|விழா|மழை|வெள்ள|"
                   r"மின்\s*தடை|பறிமுதல்|தாக்கி|தாக்குதல்|தற்கொலை|காயம்|சடல|மாயம்|வீணா|உடைப்பு|பள்ளம்|புகார்|அவதி|சேதம்|சிக்கி|சிக்கின|தொடக்க|தொடங்|"
                   r"திறப்பு|உயர்வு|சரிவு|தட்டுப்பாடு|பாதிப்பு|அறிவிப்பு|ஏலம்|கோரிக்கை")


def lead_with_event(hook):
    """line 1 only says where ('... அருகே', '...யில்') and line 2 says what happened: the event becomes the big red line.
    Not used on a power cut (its headline is town first)."""
    hook = list(hook or [])
    if len(hook) < 2:
        return hook
    a, b = plain(hook[0]), plain(hook[1])
    if a and b and len(a.split()) <= 5 and PLACE_END.search(a) and not EVENT.search(a) and EVENT.search(b):
        hook[0], hook[1] = hook[1], hook[0]
    return hook


def glue(t):
    """keeps a number with its word ('9 மணி', '49 பகுதிகள்') so a wrapped line never leaves one of them alone"""
    return re.sub(r"(\d) (?=(?:மணி|பேர்|பகுதி|ஆம்|நாட்|ஏக்கர்|கோடி|லட்சம்|ரூபாய்|வார்டு))", "\\1\u00a0", str(t)).replace("Send பண்ணுங்க", "Send\u00a0பண்ணுங்க")


CHUNK_MIN_WORDS, CHUNK_MIN_CLUSTERS, CHUNK_MAX_CLUSTERS = 3, 12, 34


def _size(g):
    return clusters(" ".join(str(w[0]) for w in g))


# owner 23 Dec: a number stays with the word it counts - a subtitle never starts with a dangling 'மணிக்கு'
_UNIT = re.compile(r"^(?:மணி|வயது|வயதான|வயதுடைய|பேர்|ரூபாய்|கி\.?மீ|கிலோ|கிராம்|சவரன்|பவுன்|லட்ச|கோடி|ஆயிரம்|ஆண்டு|நாள்|நாட்|மாத|தேதி|ஏக்கர்|வார்டு|பகுதி|"
                   r"அடி|மீட்டர்|லிட்டர்|டன்|சதவீத|%)")
_SCALE = re.compile(r"^(?:லட்சம்|கோடி|ஆயிரம்)$")


def bound(a, b):
    """True when words a and b are read as one: '9 மணிக்கு', 'ரூ. 500', '2 லட்சம் ரூபாய்'"""
    a, b = str(a), str(b)
    if a in ("ரூ.", "ரூ", "₹"):
        return b[:1].isdigit()
    if a[-1:] in ",.!?:।":
        return False
    return bool((any(c.isdigit() for c in a) and _UNIT.match(b)) or (_SCALE.match(a) and b.startswith("ரூபாய்")))


def merge_short(chunks):
    """no subtitle of one or two short words on its own: it joins its neighbour; when both together would be more than two lines,
    the two are cut again near the middle; a cut-off word ('..., வி.') at the end of a list is not shown"""
    out = [list(g) for g in chunks]
    if out and len(out[-1]) > 1:
        prev, last = str(out[-1][-2][0]), str(out[-1][-1][0])
        if prev.endswith(",") and clusters(last.strip(".,")) <= 1 and not any(c.isdigit() for c in last):
            out[-1] = out[-1][:-2] + [[prev[:-1] + ".", out[-1][-2][1], out[-1][-1][2]]]
    i = 0
    while len(out) > 1 and i < len(out):
        g = out[i]
        if len(g) >= CHUNK_MIN_WORDS and _size(g) >= CHUNK_MIN_CLUSTERS:
            i += 1
            continue
        j = i - 1 if i else 0
        both = out[j] + out[j + 1]
        if _size(both) <= CHUNK_MAX_CLUSTERS:
            out[j:j + 2] = [both]
            i = j
            continue
        cuts = range(min(CHUNK_MIN_WORDS, len(both) // 2), len(both) - min(CHUNK_MIN_WORDS, len(both) // 2) + 1)
        cuts = [c for c in cuts if not bound(both[c - 1][0], both[c][0])] or [len(both)]
        k = min(cuts, key=lambda c: max(_size(both[:c]), _size(both[c:])))
        out[j:j + 2] = [x for x in (both[:k], both[k:]) if x]
        i += 1
    return out


# ------------------------------------------------------------------------------------------------ the video file
# the frames are full-range BT.601 JPEG: converted to BT.709 and tagged so a phone shows the true red and yellow
ENCODE_VF = "scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int:in_range=pc:in_color_matrix=bt601:out_color_matrix=bt709:out_range=tv,format=yuv420p"
ENCODE_ARGS = ["-vf", ENCODE_VF, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "14M", "-bufsize", "28M",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
JPEG_QUALITY = 100
