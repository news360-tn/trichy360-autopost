"""owner 11 Dec: the page's own "advertise with us" banner on POWER-CUT reels (Coimbatore first; config.json powercut_ad.pages).
The owner's banner is built again in HTML so every word appears one by one (the pictures - film strip, phone, icons - come
from the owner's image, reel/assets/adbanner). Same place and time as a sponsor ad (reel/promo360.py): the free space at the
bottom of the reel, from the 5th second to the end of the news; the footer strip is hidden while it shows; never on the
FOLLOW end card; the reel is not longer. A reel that carries an approved sponsor ad never gets this banner.
add(page_html) -> page_html. Nothing changes if the page is not the expected one."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ART = HERE / "assets" / "adbanner"
W0, H0 = 2172, 724          # the owner's banner (design size)
BW = 1020                   # on the reel: 1020 x 340 at left 30, top 1540 (the sponsor ad's place)
SC = BW / W0
LEFT, TOP, START = 30, 1540, 5.0

FONT_FILES = (("HBT", "rasipalan/fonts/baloo-thambi-2-tamil-800-normal.woff2"),
              ("HBTL", "rasipalan/fonts/baloo-thambi-2-latin-800-normal.woff2"),
              ("HNS", "goldrate/fonts/noto-sans-tamil-tamil-800-normal.woff2"),
              ("HNSL", "goldrate/fonts/noto-sans-tamil-latin-800-normal.woff2"))


def _fonts():
    return "".join(f"@font-face{{font-family:'{f}';font-weight:800;src:url('{(ROOT / p).as_uri()}') format('woff2')}}"
                   for f, p in FONT_FILES if (ROOT / p).exists())


def _img(name):
    return (ART / f"{name}.png").as_uri()


def _words(text, cls=""):
    """each word its own span (the one-by-one reveal); '|' starts a new line"""
    return "".join("<span class='hb-ln'>" + " ".join(f"<span class='hb-w {cls}'>{x}</span>" for x in line.split()) + "</span>"
                   for line in text.split("|"))


CSS = """
#hb{position:absolute;left:%(L)dpx;top:%(T)dpx;width:%(BW)dpx;height:%(BH)dpx;z-index:46;visibility:hidden;pointer-events:none}      /* laid out from the start, so its fonts load with the page */
#hb *{box-sizing:border-box;margin:0;padding:0}
#hb-st{position:absolute;left:0;top:0;width:%(W0)dpx;height:%(H0)dpx;transform-origin:0 0;transform:scale(%(SC).6f)}
#hb-bg{position:absolute;inset:0;border-radius:46px;overflow:hidden;
 background:radial-gradient(120%% 90%% at 50%% 45%%,#8d0b10 0%%,#5c0408 45%%,#2b0103 100%%);box-shadow:0 0 0 5px #f1b73a,0 18px 40px rgba(0,0,0,.55)}
#hb-bg svg{position:absolute;inset:0}
#hb .hb-pc{position:absolute}
#hb .hb-pc img{width:100%%;height:100%%;display:block}
#hb .hb-pill{position:absolute;display:flex;flex-direction:column;align-items:center;justify-content:center;overflow:hidden}
#hb .hb-gold{background:linear-gradient(180deg,#fff9e6 0%%,#ffeab0 40%%,#f9cf63 100%%);border:7px solid #e9a91c;box-shadow:0 0 22px rgba(255,190,40,.75),inset 0 3px 0 #fff}
#hb .hb-red{background:linear-gradient(180deg,#c40d12 0%%,#8a0207 100%%);border:5px solid #f2b632;box-shadow:0 6px 14px rgba(0,0,0,.35)}
#hb .hb-dark{background:linear-gradient(180deg,rgba(120,6,10,.96),rgba(60,0,4,.96));border:5px solid #f0b43a;box-shadow:0 0 18px rgba(255,170,30,.45)}
#hb .hb-ln{display:block;width:max-content;margin:0 auto;white-space:nowrap;text-align:center}
#hb .hb-w{display:inline-block}
#hb .hb-t1{font:800 78px/1.05 'HBTL','HBT';color:#3b0607}
#hb .hb-t2{font:800 96px/1.05 'HBTL','HBT';color:#ffd21a}
#hb .hb-t2 .hb-w{background:linear-gradient(180deg,#fff27a 0%%,#ffd21a 55%%,#ffad00 100%%);-webkit-background-clip:text;background-clip:text;
 -webkit-text-fill-color:transparent;padding:0 4px}
#hb .hb-t3{font:800 76px/1.05 'HBTL','HBT';color:#3b0607}
#hb .hb-m{font:800 47px/1.32 'HNSL','HNS';color:#fff}
#hb .hb-y{color:#ffd21a}
#hb .hb-f{font:800 50px/1.12 'HBTL','HBT';color:#3b0607;white-space:nowrap}
#hb .hb-f .hb-ln{margin:0}
#hb .hb-fr{color:#d40b12}
#hb .hb-b{font:800 76px/1 'HBTL','HBT';color:#fff;white-space:nowrap}
#hb .hb-dm{font:800 86px/1 'HBTL','HBT';color:#c8070d}
#hb .hb-cell{position:absolute;top:0;height:100%%;display:flex;align-items:center;gap:22px;padding-left:34px}
#hb .hb-ic{width:104px;height:96px;flex:none}
#hb .hb-ic img{width:100%%;height:100%%}
#hb .hb-div{position:absolute;top:22%%;height:56%%;width:4px;background:#b58a3a;opacity:.6}
#hb .hb-sh{position:absolute;top:-20%%;height:140%%;width:140px;transform:skewX(-20deg);
 background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.55),rgba(255,255,255,0))}
""" % {"L": LEFT, "T": TOP, "BW": BW, "BH": round(H0 * SC), "W0": W0, "H0": H0, "SC": SC}


def _feature_row():
    items = [("i1", "உள்ளூர்|செய்திகள்", ""), ("i2", "மாவட்ட|அப்டேட்கள்", ""), ("i3", "சிறப்பு|தொகுப்புகள்", ""),
             ("i4", "உங்கள் பிராண்ட்|விளம்பரம்", " hb-fr")]
    cells = [(0, 380), (380, 400), (780, 420), (1200, 512)]
    out = []
    for k, ((ic, txt, cls), (left, w)) in enumerate(zip(items, cells)):
        if k:
            out.append(f'<div class="hb-div" style="left:{left}px"></div>')
        out.append(f'<div class="hb-cell" style="left:{left}px;width:{w}px" data-w="{w}"><div class="hb-ic hb-w"><img src="{_img(ic)}"></div>'
                   f'<div class="hb-f{cls}">{_words(txt)}</div></div>')
    return "".join(out)


def _mid():
    l1 = " ".join(f"<span class='hb-w'>{x}</span>" for x in "எங்கள் தினசரி செய்திகள், மாவட்ட அப்டேட்கள், சிறப்பு தொகுப்புகளுடன்".split())
    l2 = [("உங்கள்", 1), ("கடை", 1), ("/", 1), ("பிராண்ட்", 1), ("/", 1), ("சேவையின்", 0), ("விளம்பரமும்", 1), ("சேர்ந்து", 0),
          ("ஒளிபரப்பப்படும்!", 0)]
    l2 = " ".join(f"<span class='hb-w{' hb-y' if y else ''}'>{x}</span>" for x, y in l2)
    return f"<div class='hb-m'><span class='hb-ln'>{l1}</span><span class='hb-ln'>{l2}</span></div>"


def body():
    return f"""<div id="hb"><div id="hb-st">
 <div id="hb-bg"><svg viewBox="0 0 {W0} {H0}" preserveAspectRatio="none"><defs><filter id="hb-gl"><feGaussianBlur stdDeviation="6"/></filter></defs>
  <path id="hb-s1" d="M-40 470 C 400 330, 900 640, 1400 470 S 2100 380, 2240 520" stroke="#ff9d2a" stroke-width="5" fill="none" opacity=".55" filter="url(#hb-gl)" stroke-dasharray="260 140"/>
  <path d="M-40 130 C 500 40, 1000 260, 1500 120 S 2050 40, 2240 150" stroke="#ffcf4d" stroke-width="3" fill="none" opacity=".35" filter="url(#hb-gl)"/></svg></div>
 <div class="hb-pc" id="hb-film" style="left:0;top:0;width:590px;height:450px"><img src="{_img('film')}"></div>
 <div class="hb-pc" id="hb-phone" style="left:1848px;top:0;width:324px;height:572px"><img src="{_img('phone')}"></div>
 <div class="hb-pc hb-sp" style="left:500px;top:24px;width:98px;height:112px"><img src="{_img('spark1')}"></div>
 <div class="hb-pc hb-sp" style="left:1800px;top:200px;width:76px;height:94px"><img src="{_img('spark2')}"></div>
 <div class="hb-pill hb-gold" id="hb-pTop" style="left:604px;top:8px;width:1228px;height:276px;border-radius:84px">
  <div class="hb-t1" style="position:absolute;top:6px;width:100%">{_words("எங்கள் News Reels-களுடன்")}</div>
  <div class="hb-pill hb-red" id="hb-pRed" style="left:16px;top:84px;width:1182px;height:112px;border-radius:42px"><div class="hb-t2">{_words("உங்கள் பிராண்ட் விளம்பரமும்")}</div></div>
  <div class="hb-t3" style="position:absolute;top:182px;width:100%">{_words("இடம் பெற வேண்டுமா?")}</div>
  <div class="hb-sh"></div></div>
 <div class="hb-pill hb-dark" id="hb-pMid" style="left:470px;top:296px;width:1362px;height:136px;border-radius:68px">{_mid()}</div>
 <div class="hb-pill hb-gold" id="hb-pFeat" style="left:102px;top:446px;width:1712px;height:132px;border-radius:62px;border-width:6px">{_feature_row()}<div class="hb-sh"></div></div>
 <div class="hb-pill hb-dark" id="hb-pBot" style="left:102px;top:592px;width:1976px;height:118px;border-radius:60px">
  <div id="hb-row" style="position:absolute;left:0;top:0;width:100%;height:100%;display:flex;align-items:center;justify-content:center;gap:34px">
   <div class="hb-w" style="width:130px;height:100px;flex:none"><img src="{_img('plane')}" style="width:100%;height:100%"></div>
   <div style="width:5px;height:70px;background:#f0b43a;flex:none"></div>
   <div class="hb-b"><span class="hb-w">விளம்பர</span> <span class="hb-w">விவரங்களுக்கு</span></div>
   <div class="hb-w" style="flex:none"><div id="hb-dm" style="width:280px;height:92px;border-radius:26px;background:linear-gradient(180deg,#fff3a6,#ffc928 55%,#f0a400);
     border:4px solid #fff0b0;display:flex;align-items:center;justify-content:center;box-shadow:0 0 24px rgba(255,200,40,.8)"><span class="hb-dm">DM</span></div></div>
   <div class="hb-b"><span class="hb-w">செய்யுங்கள்</span></div></div>
  <div class="hb-pc hb-sp" style="left:1880px;top:8px;width:74px;height:100px"><img src="{_img('spark3')}"></div>
  <div class="hb-sh"></div></div>
</div></div>"""


JS = """<script>
(function(){
const old=window.renderAt, C=20, S=%(START).2f, SC=%(SC).6f;
const cl=x=>Math.max(0,Math.min(1,x)), ease=p=>1-Math.pow(1-p,3), back=p=>{const c=1.7;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)};
const $=id=>document.getElementById(id), hb=$('hb'), W=[...hb.querySelectorAll('.hb-w')];
let t0=0.55; const st=W.map(w=>{const s=t0; t0+=w.closest('#hb-pFeat')?0.22:0.15; return s;});
const first=sel=>st[W.findIndex(w=>w.closest(sel))]-0.25;
const pills={'hb-pTop':0.15,'hb-pRed':0.5,'hb-pMid':first('#hb-pMid'),'hb-pFeat':first('#hb-pFeat'),'hb-pBot':first('#hb-pBot')};
let fitted=false;
function fitText(el,maxW,min){let f=parseFloat(getComputedStyle(el).fontSize);while(el.scrollWidth>maxW&&f>min){f-=1;el.style.fontSize=f+'px'}}
function fit(){
  hb.querySelectorAll('#hb-pTop .hb-ln').forEach(l=>fitText(l,1120,40));
  const ml=[...hb.querySelectorAll('#hb-pMid .hb-ln')]; ml.forEach(l=>fitText(l,1270,26));
  const mf=Math.min(...ml.map(l=>parseFloat(getComputedStyle(l).fontSize))); ml.forEach(l=>l.style.fontSize=mf+'px');
  hb.querySelectorAll('#hb-pFeat .hb-cell').forEach(c=>fitText(c.querySelector('.hb-f'),+c.dataset.w-174,30));
  const r=$('hb-row'); r.style.transform='scale('+Math.min(1,1780/r.scrollWidth).toFixed(3)+')';
  fitted=true;
}
window.renderAt=function(t){old(t);
  const e=D.end_t, ft=$('foot'), on=t>=S&&t<e;
  if(!on){hb.style.visibility='hidden'; if(ft) ft.style.visibility='visible'; return;}
  if(!fitted) fit();
  hb.style.visibility='visible'; if(ft) ft.style.visibility='hidden';      /* the footer strip is hidden while the banner shows */
  const u=t-S, total=e-S, tau=u%%C, cyc=Math.floor(u/C), out=cl((e-t)/0.3), e0=ease(cl(u/0.45));
  $('hb-st').style.opacity=(cl(u/0.3)*out).toFixed(3);
  $('hb-st').style.transform='translateY('+((1-e0)*60).toFixed(1)+'px) scale('+(SC*(0.92+0.08*e0)).toFixed(5)+')';
  for(const id in pills){const p=ease(cl((u-pills[id])/0.35)), el=$(id); el.style.opacity=p.toFixed(3); el.style.transform='scaleX('+(0.55+0.45*p).toFixed(3)+')';}
  const fade=(cyc<Math.floor((total-0.01)/C)&&tau>C-0.45)?cl((C-tau)/0.45):1;      /* the words leave before the next round */
  W.forEach((w,i)=>{const p=cl((tau-st[i])/0.32), b=back(p), bl='blur('+((1-p)*5).toFixed(2)+'px)';
    w.style.opacity=(cl(p*1.6)*fade).toFixed(3);
    w.style.transform='translateY('+((1-b)*34).toFixed(1)+'px) scale('+(1+(1-b)*0.45).toFixed(3)+')';
    w.style.filter=w.closest('.hb-t2')?'drop-shadow(0 5px 0 #4a0003) '+bl:bl;});
  const fe=ease(cl((u-0.2)/0.6)), pe=ease(cl((u-0.3)/0.6));
  $('hb-film').style.transform='translateX('+(-(1-fe)*620).toFixed(1)+'px) rotate('+(Math.sin(u*1.3)*0.6).toFixed(2)+'deg)';
  $('hb-film').style.opacity=fe.toFixed(3);
  $('hb-phone').style.transform='translateX('+((1-pe)*380).toFixed(1)+'px) translateY('+(Math.sin(u*2.1)*7).toFixed(1)+'px)';
  $('hb-phone').style.opacity=pe.toFixed(3);
  hb.querySelectorAll('.hb-sp').forEach((s,k)=>{const v=0.5+0.5*Math.sin(u*5+k*2); s.style.transform='scale('+(0.85+0.3*v).toFixed(3)+')'; s.style.opacity=(0.55+0.45*v).toFixed(3);});
  hb.querySelectorAll('.hb-sh').forEach((s,k)=>{s.style.left=((((u*0.45+k*0.33)%%1.5)-0.25)*100).toFixed(1)+'%%';});
  $('hb-dm').style.transform='scale('+(1+0.07*Math.max(0,Math.sin(u*5.5))).toFixed(3)+')';
  $('hb-s1').setAttribute('stroke-dashoffset',(u*120).toFixed(0));
};})();
</script>""" % {"START": START, "SC": SC}


def wanted(cfg, page, spec):
    """a power-cut reel of a page in config.json powercut_ad.pages (and the banner pictures are in the repository)"""
    c = (cfg or {}).get("powercut_ad") or {}
    if not c.get("on") or page not in (c.get("pages") or []) or not (ART / "film.png").exists():
        return False
    import sys
    for d in ("poster", "research_free"):
        if str(ROOT / d) not in sys.path:
            sys.path.append(str(ROOT / d))
    import freshness
    test = getattr(freshness, "is_power_cut", None)
    if test is None:      # Namakkal: the power-cut test of its power-cut lane (research_free/powercut_compat.py), as reel4 uses
        import powercut_compat
        test = powercut_compat.is_power_cut
    return bool(test((spec or {}).get("cat"), (spec or {}).get("mini"), *((spec or {}).get("hook") or [])))


def add(page_html):
    try:
        if not page_html or 'id="hb"' in page_html or 'id="adbox"' in page_html or "window.renderAt" not in page_html:
            return page_html
        if page_html.count("</style>") < 1 or page_html.count("</body>") != 1:
            return page_html
        return page_html.replace("</style>", _fonts() + CSS + "</style>", 1).replace("</body>", body() + JS + "</body>", 1)
    except Exception:
        return page_html
