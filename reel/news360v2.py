"""owner 3 Dec 2026: design B of the 3-design rotation - the new red/gold/white news template.
Intro: picture in the top 60 %, one big red hook box across the picture edge (white line + gold punch line, zoom in/out,
the spoken word lights up). Then one scene per news line: picture on top, red box = the fact of that line (heading),
white box = the spoken line, each word highlighted in step with the Valluvar voice (word times from the voice's own clock).
End card: logo, follow line, social icons, Like / Comment / Share / Follow. Thin animated footer (icons + handle) on every scene.
Top-left (owner 3 Dec): the earlier design's pattern - page name, category + date, Source, place pill; under Instagram's top overlay.
Red box: the hook in the intro, then ONE steady headline box from the 2nd scene until the end card.
Uses the same voice, music, captions and timings reel4.py already made - only the page is different.
page(...) returns the HTML (window.renderAt(t) + fitAll()), or raises; reel4.py then falls back to the earlier design."""
import html as _h
import json
from pathlib import Path

import reel as R

A = Path(__file__).resolve().parent / "assets" / "brand360"
E = lambda s: _h.escape(str(s or ""))
U = lambda p: Path(p).resolve().as_uri()
TRANS = 0.4

SVG_CAL = ("<svg class='ic' viewBox='0 0 24 24'><path fill='#FFC928' d='M7 2h2v2h6V2h2v2h3a1 1 0 0 1 1 1v15a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a1 1 0 0 1 "
           "1-1h4V2zm-3 8v10h16V10H4zm2 2h3v3H6v-3zm5 0h3v3h-3v-3z'/></svg>")
SVG_TAG = ("<svg class='ic' viewBox='0 0 24 24'><path fill='#FFC928' d='M2 4a2 2 0 0 1 2-2h7.2a2 2 0 0 1 1.4.6l8.8 8.8a2 2 0 0 1 0 2.8l-7.2 7.2a2 2 0 0 1-2.8 "
           "0L2.6 12.6A2 2 0 0 1 2 11.2V4zm5.5 1.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4z'/></svg>")
SVG_PIN = ("<svg class='ic pin' viewBox='0 0 24 24'><path fill='#E3151B' stroke='#fff' stroke-width='1.6' d='M12 1.8a7.4 7.4 0 0 0-7.4 7.4c0 5.4 7.4 13 7.4 13s7.4-7.6 "
           "7.4-13A7.4 7.4 0 0 0 12 1.8z'/><circle cx='12' cy='9.2' r='2.8' fill='#fff'/></svg>")
SVG_SRC = ("<svg class='ic' viewBox='0 0 24 24'><path fill='#FFC928' d='M4 3h13a1 1 0 0 1 1 1v3h2a1 1 0 0 1 1 1v10a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3V4a1 1 0 0 1 "
           "1-1zm14 6v10a1 1 0 0 0 2 0V9h-2zM6 6v4h5V6H6zm7 0v1.5h3V6h-3zm0 3v1h3V9h-3zm-7 3v1.5h10V12H6zm0 3v1.5h10V15H6z'/></svg>")
ACT = {"Like": "M2 21h4V9H2v12zm20-11a2 2 0 0 0-2-2h-6.3l1-4.6v-.3c0-.4-.2-.8-.4-1.1L13.2 1 6.6 7.6C6.2 8 6 8.5 6 9v10a2 2 0 0 0 2 2h9c.8 0 1.5-.5 1.8-1.2l3-7.1c.1-.2.2-.5.2-.7v-2z",
       "Comment": "M21 4a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12l4 4V4z",
       "Share": "M2 21l21-9L2 3v7l15 2-15 2z",
       "Follow": "M12 22a2.5 2.5 0 0 0 2.5-2.5h-5A2.5 2.5 0 0 0 12 22zm7-6V11a7 7 0 0 0-5.5-6.8V3.5a1.5 1.5 0 0 0-3 0v.7A7 7 0 0 0 5 11v5l-2 2v1h18v-1l-2-2z"}


def _end_bg(page):
    key = str(page.get("logo", "")).replace("logo_", "").replace(".png", "")
    p = A / f"end_bg_{key}.jpg"
    return p if p.exists() else A / "red_gold_bg.jpg"


def scenes_for(sents, caps, hook_end, end_t):
    """story scenes: one per news line after the intro; a line still being spoken when the intro ends gets its own scene"""
    out = []
    for i, s in enumerate(sents):
        if i == 0 and float(s["b"]) <= hook_end + 0.4:
            continue
        a = hook_end if not out else max(out[-1]["a"] + 0.8, float(s["a"]) - 0.2)
        if out:
            out[-1]["b"] = a
        ws = [w for c in caps if float(c["a"]) >= float(s["a"]) - 0.05 and float(c["b"]) <= float(s["b"]) + 0.6 for w in c["words"]]
        out.append({"i": i, "a": a, "b": end_t, "words": ws})
    return [x for x in out if x["b"] - x["a"] > 0.6]


def page(spec, shots, sents, caps, hook_end, end_t, total, pg, card_for=None):
    imgs = [p for p in (spec.get("images") or []) if Path(p).exists()]
    if not imgs:
        raise ValueError("no picture")
    hook = list(spec.get("hook") or [])
    h1, h2 = (hook + ["", ""])[:2]
    if not h1:
        h1 = str(spec.get("mini") or "")
    sc = scenes_for(sents, caps, hook_end, end_t)
    handle = "@" + str(pg.get("handle", "")).lstrip("@")
    logo = U(R.KIT / pg["logo"])

    def heading(s):
        c = card_for(s.get("card") or s.get("fact")) if card_for else None
        t = (c or {}).get("text") or s.get("fact") or ""
        return str(t or spec.get("cat") or "")

    words = lambda ws, base=0: " ".join(f'<span class="w" data-k="{base + j}">{E(w)}</span>' for j, w in enumerate(ws))
    src = str(spec.get("source") or "")
    hdr = (f'<div class="hdr2"><div class="glow"></div>'
           f'<div class="nm">{E(pg.get("name"))}</div>'
           f'<div class="sub"><span class="tag" data-fit="27,18">{E(spec.get("cat"))}</span><span class="dt">{SVG_CAL}{E(spec.get("date"))}</span></div>'
           + (f'<div class="src">{SVG_SRC}<span data-fit="25,16">Source: {E(src)}</span></div>' if src else '')
           + f'<div class="loc">{SVG_PIN}<span data-fit="34,20">{E(spec.get("location"))}</span></div></div>')
    mini = str(spec.get("mini") or " ".join(x for x in hook if x) or spec.get("headline") or "")
    logo_ring = f'<div class="logo"><div class="in"><img src="{logo}"></div><img class="fr" src="{U(A / "logo_frame.png")}"></div>'
    spark = '<div class="spark"></div><div class="spark s2"></div>'

    def photo(k, img, tall=False):
        return (f'<div class="photo{" tall" if tall else ""}"><img class="blur" src="{U(img)}"><img class="main" id="p{k}" src="{U(img)}"></div>'
                f'<img class="ribbons" src="{U(A / "main_ribbons.png")}">')

    html = [f'<div class="scene" id="s0"><img class="bg" src="{U(A / "main_bg.jpg")}">{photo(0, imgs[0], True)}{hdr}{logo_ring}'
            f'<div class="red" id="s0r" style="top:905px;left:0;width:1080px;height:640px"><img style="width:1080px;height:640px" src="{U(A / "red_hook.png")}">{spark}'
            f'<div class="txt hook" data-fit="112,60" style="left:140px;right:130px;top:70px;bottom:70px">'
            f'<div class="h1">{words(h1.split())}</div><div class="h2">{words(h2.split(), 100)}</div></div></div></div>']
    for k, s in enumerate(sc, 1):
        line = sents[s["i"]]
        ws = [w[0] for w in s["words"]] or str(line.get("caption") or line.get("say") or "").split()
        html.append(f'<div class="scene" id="s{k}"><img class="bg" src="{U(A / "main_bg.jpg")}">{photo(k, imgs[k % len(imgs)])}{hdr}{logo_ring}'
                    f'<div class="wht" id="s{k}w" data-sl="0" style="top:1366px;left:50px;width:980px;height:420px"><img style="width:980px;height:420px" src="{U(A / "white_panel.png")}">{spark}'
                    f'<div class="txt ds" data-fit="44,28" style="left:62px;right:62px;top:46px;bottom:54px"><div>{words(ws)}</div></div></div></div>')
    n = len(sc) + 1
    acts = "".join(f"<div class='a'><div class='c'><svg viewBox='0 0 24 24'><path d='{d}'/></svg></div>{k}</div>" for k, d in ACT.items())
    dark = " dark" if _end_bg(pg).name == "red_gold_bg.jpg" else ""      # labels in white on the plain red end background
    html.append(f'<div class="scene{dark}" id="s{n}"><img class="bg" src="{U(_end_bg(pg))}">'
                f'<div class="abs" id="elogo" style="left:375px;top:207px;width:310px;height:310px;border-radius:50%;overflow:hidden;box-shadow:0 0 0 8px #FFC928,0 10px 30px rgba(0,0,0,.4)">'
                f'<img class="fill" style="object-fit:cover" src="{logo}"></div>'
                f'<div class="red" id="er" style="top:720px;left:60px;width:960px"><img src="{U(A / "red_panel.png")}">'
                f'<div class="txt hl" data-fit="56,40" style="left:120px;right:104px;top:60px;bottom:60px"><div>மேலும் செய்திகளுக்கு தொடர்ந்து இணைந்திருங்கள்</div></div></div>'
                f'<div class="abs" id="eic" style="left:310px;top:1095px;width:460px"><img class="fill" src="{U(A / "social_icons.png")}"></div>'
                f'<div class="act" id="eact" style="top:1330px;left:130px;width:820px">{acts}</div></div>')
    if sc:      # owner 3 Dec: the headline only, steady from the 2nd scene until the end card (as the earlier design's headline)
        html.append(f'<div class="red" id="hred" style="top:1040px;z-index:40;opacity:0"><img src="{U(A / "red_panel.png")}">{spark}'
                    f'<div class="txt hl" data-fit="58,34" style="left:130px;right:110px;top:62px;bottom:62px"><div>{E(mini)}</div></div></div>')
    html.append(f'<img class="wipe" id="wipe" src="{U(A / "red_gold_bg.jpg")}">')
    html.append(f'<div class="gfoot" id="gfoot"><img class="bar" src="{U(A / "footer_bar.png")}"><div class="frow"><img class="fic" id="gic" src="{U(A / "social_icons.png")}">'
                f'<div class="fsep"></div><div class="fh">{E(handle)}</div></div><div class="shine" id="gsh"></div><div class="run" id="grun"></div></div>')

    # word times: intro = the hook words spread over the spoken first line (the hook is not read word for word),
    # story scenes = the voice's own word clock
    nh = len(h1.split()) + len(h2.split())
    t0, t1 = float(sents[0]["a"]), min(hook_end - 0.2, float(sents[0]["b"]))
    hook_t = {}
    for j, _ in enumerate(h1.split() + h2.split()):
        a = t0 + (t1 - t0) * j / max(1, nh)
        hook_t[j if j < len(h1.split()) else 100 + j - len(h1.split())] = [round(a, 3), round(a + (t1 - t0) / max(1, nh), 3)]
    data = {"scenes": [{"kind": "intro", "start": 0.0, "dur": hook_end, "w": hook_t}]
            + [{"kind": "story", "start": s["a"], "dur": s["b"] - s["a"], "w": {j: [w[1], w[2]] for j, w in enumerate(s["words"])}} for s in sc]
            + [{"kind": "end", "start": end_t, "dur": max(1.0, total - end_t), "w": {}}], "trans": TRANS, "total": total}
    css = (R.ff("NST", "noto-sans-tamil", [600, 700, 800, 900]) + R.ff("CT", "catamaran", [700, 800, 900]) + CSS)
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{''.join(html)}"
            f"<script>{JS.replace('__DATA__', json.dumps(data))}</script></body></html>")


CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:#000;font-family:'NST','CT',sans-serif}
.scene{position:absolute;inset:0;overflow:hidden;opacity:0}
.abs{position:absolute}.fill{width:100%;height:100%;display:block}
.bg{position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover}
.txt{position:absolute;display:flex;align-items:center;justify-content:center;text-align:center;overflow:hidden}
.photo{position:absolute;left:0;top:0;width:1080px;height:1110px;overflow:hidden;background:#1a1a22}
.photo.tall{height:1250px}
.photo .blur{position:absolute;inset:-60px;width:1200px;height:1230px;object-fit:cover;filter:blur(38px) brightness(.75)}
.photo .main{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 40%;transform-origin:50% 60%}
.photo:after{content:'';position:absolute;left:0;right:0;bottom:0;height:160px;background:linear-gradient(transparent,rgba(238,240,246,1))}
.ribbons{position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none}
.hdr2{position:absolute;left:36px;top:225px;width:880px;display:flex;flex-direction:column;align-items:flex-start}
.hdr2 .glow{position:absolute;left:-70px;top:-60px;width:760px;height:380px;background:radial-gradient(ellipse at 25% 40%,rgba(0,0,0,.45),rgba(0,0,0,0) 68%)}
.hdr2>*:not(.glow){position:relative}
.hdr2 .ic{width:1em;height:1em;flex:none;display:block;filter:drop-shadow(0 2px 3px rgba(0,0,0,.6))}
.hdr2 .nm{font:900 48px/1.1 'CT','NST';color:#fff;paint-order:stroke fill;-webkit-text-stroke:5px rgba(20,6,6,.5);text-shadow:0 3px 10px rgba(0,0,0,.6)}
.hdr2 .sub{display:flex;align-items:center;gap:14px;margin-top:8px}
.hdr2 .tag{display:block;max-width:520px;white-space:nowrap;overflow:hidden;background:linear-gradient(180deg,#E3151B,#8E0009);color:#fff;border:2px solid #FFC928;
  border-radius:9px;padding:4px 16px 1px;font:800 27px 'NST','CT';box-shadow:0 4px 12px rgba(0,0,0,.4)}
.hdr2 .dt{display:inline-flex;align-items:center;gap:8px;font:800 27px 'NST','CT';color:#fff;white-space:nowrap;text-shadow:0 2px 8px rgba(0,0,0,.85)}
.hdr2 .src{display:inline-flex;align-items:center;gap:8px;margin-top:8px;background:rgba(10,10,20,.55);border-radius:9px;padding:4px 14px 1px 10px;
  color:#fff;font:800 25px 'NST','CT'}
.hdr2 .src span{display:block;max-width:760px;white-space:nowrap;overflow:hidden}
.hdr2 .loc{display:inline-flex;align-items:center;gap:10px;margin-top:10px;background:rgba(255,255,255,.96);border-radius:999px;padding:8px 26px 4px 14px;
  color:#17243B;font:900 34px/1.2 'NST','CT';box-shadow:0 8px 22px rgba(0,0,0,.45)}
.hdr2 .loc .ic{width:40px;height:40px;margin-top:-4px}
.hdr2 .loc span{display:block;max-width:780px;white-space:nowrap;overflow:hidden}
.logo{position:absolute;left:894px;top:215px;width:168px;height:168px}
.logo .in{position:absolute;border-radius:50%;overflow:hidden;background:#0B1B33;left:25.7px;top:25.7px;width:116.6px;height:116.6px}
.logo .in img{width:100%;height:100%;object-fit:cover}
.logo .fr{position:absolute;inset:0;width:100%;height:100%}
.red{position:absolute;left:30px;width:1020px}.wht{position:absolute;left:44px;width:992px}
.red>img,.wht>img{width:100%;display:block}
.hl{color:#fff;font-weight:900;line-height:1.24;text-shadow:0 3px 8px rgba(0,0,0,.35);flex-direction:column}
.ds{color:#17243B;font-weight:800;line-height:1.4}
.hook{flex-direction:column;line-height:1.16;gap:6px}
.hook .h1{color:#fff;font-weight:900;font-size:.68em;text-shadow:0 4px 10px rgba(0,0,0,.45)}
.hook .h2{font-weight:900;font-size:1.3em;letter-spacing:.5px;filter:drop-shadow(0 4px 6px rgba(0,0,0,.5))}
.hook .h2 .w{color:#FFD54A;background:linear-gradient(180deg,#FFF6C4 0%,#FFD54A 45%,#F2A800 100%);-webkit-background-clip:text;background-clip:text;
  -webkit-text-fill-color:transparent;-webkit-text-stroke:2px #5A0006;padding:0 6px}
.w{display:inline-block;border-radius:10px;padding:0 5px;margin:0 2px}
.hook .w{margin:0 7px}
.ds .w{color:#8A93A6}
.spark{position:absolute;width:130px;height:130px;margin:-65px 0 0 -65px;border-radius:50%;pointer-events:none;mix-blend-mode:screen;
  background:radial-gradient(circle,rgba(255,255,235,1) 0%,rgba(255,226,120,.85) 18%,rgba(255,190,40,.35) 42%,rgba(255,170,0,0) 70%)}
.wht .spark{width:90px;height:90px;margin:-45px 0 0 -45px;mix-blend-mode:normal;background:radial-gradient(circle,rgba(255,250,220,1) 0%,rgba(255,213,74,.7) 25%,rgba(255,190,40,0) 70%)}
.act{position:absolute;display:flex;justify-content:space-between}
.act .a{width:160px;display:flex;flex-direction:column;align-items:center;gap:10px;color:#17243B;font:800 26px 'CT','NST'}
.act .c{width:104px;height:104px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ff3a3a,#b0000c 60%,#6d0006);border:4px solid #FFC928;
  display:flex;align-items:center;justify-content:center;box-shadow:0 6px 16px rgba(0,0,0,.35)}
.act svg{width:52px;height:52px;fill:#FFD54A}
.dark .act .a{color:#fff;text-shadow:0 2px 6px rgba(0,0,0,.5)}
.wipe{position:absolute;inset:0;width:1080px;height:1920px;z-index:50;opacity:0}
.gfoot{position:absolute;left:0;bottom:0;width:1080px;height:92px;z-index:60;overflow:hidden}
.gfoot .bar{width:100%;height:92px;display:block}
.gfoot .frow{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:16px;padding-top:6px}
.gfoot .fic{height:38px}.gfoot .fsep{width:3px;height:34px;background:#FFC928;border-radius:2px}
.gfoot .fh{font:800 30px 'CT','NST';letter-spacing:.5px;background:linear-gradient(100deg,#fff 0%,#fff 40%,#FFE27A 50%,#fff 60%,#fff 100%);
  background-size:300% 100%;-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;filter:drop-shadow(0 2px 4px rgba(0,0,0,.5))}
.gfoot .shine{position:absolute;top:0;bottom:0;width:160px;background:linear-gradient(100deg,transparent,rgba(255,236,170,.55),transparent);mix-blend-mode:screen}
.gfoot .run{position:absolute;top:-6px;width:220px;height:16px;margin-left:-110px;border-radius:8px;mix-blend-mode:screen;
  background:radial-gradient(ellipse,rgba(255,255,230,1) 0%,rgba(255,215,90,.8) 30%,rgba(255,180,0,0) 70%)}
"""

JS = r"""
const D=__DATA__, cl=v=>Math.max(0,Math.min(1,v)), ez=v=>{v=cl(v);return 1-Math.pow(1-v,3)}, $=i=>document.getElementById(i);
function fitAll(){document.querySelectorAll('[data-fit]').forEach(e=>{const [mx,mn]=e.dataset.fit.split(',').map(Number);
  let f=mx; e.style.fontSize=f+'px'; while((e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1)&&f>mn){f-=1;e.style.fontSize=f+'px'}
  if((e.scrollWidth>e.clientWidth+1)&&e.dataset.wrap){e.style.whiteSpace='normal';e.style.lineHeight='1.08';if(e.closest('.hdr2'))e.style.height='auto';
    f=+e.dataset.wrap;e.style.fontSize=f+'px';while((e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1)&&f>11){f-=1;e.style.fontSize=f+'px'}}});}
function perim(el,p){const W=el.offsetWidth,H=el.offsetHeight,sl=parseFloat(el.dataset.sl??'0.075')*W,ix=0.035*W,iy=0.06*H;
  const P=[[ix+sl,iy],[W-ix,iy],[W-ix-sl,H-iy],[ix,H-iy]],L=[];let tot=0;
  for(let k=0;k<4;k++){const a=P[k],b=P[(k+1)%4],d=Math.hypot(b[0]-a[0],b[1]-a[1]);L.push(d);tot+=d}
  let r=((p%1)+1)%1*tot;for(let k=0;k<4;k++){if(r<=L[k]){const a=P[k],b=P[(k+1)%4],f=r/L[k];return[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f]}r-=L[k]}return P[0];}
function sparks(box,lt,op){box.querySelectorAll('.spark').forEach((sp,k)=>{const q=perim(box,lt/3.2+k*0.5);sp.style.left=q[0]+'px';sp.style.top=q[1]+'px';sp.style.opacity=op*(0.75+0.25*Math.sin(lt*6+k));});}
function wordsAt(el,s,t,mode){el.querySelectorAll('.w').forEach(w=>{const tt=s.w[w.dataset.k];if(!tt)return;const on=t>=tt[0]&&t<tt[1]+0.08,done=t>=tt[1]+0.08;
  if(mode==='desc'){w.style.color=on?'#8E0009':(done?'#17243B':'#8A93A6');w.style.background=on?'linear-gradient(180deg,#FFE27A,#FFC928)':'transparent';
    w.style.transform=on?'scale(1.06)':'none';w.style.boxShadow=on?'0 3px 10px rgba(255,180,0,.45)':'none';}
  else{if(w.closest('.h1')){w.style.color=on?'#FFD54A':'#fff';w.style.filter=on?'drop-shadow(0 0 12px rgba(255,230,120,.9))':'none';}w.style.transform=on?'scale(1.12)':'none';}});}
window.renderAt=function(t){
  const N=D.scenes.length,T=D.trans;
  D.scenes.forEach((s,i)=>{const el=$('s'+i),lt=t-s.start,end=s.start+s.dur;let op=0;
    if(t>=s.start-(i?T:0)&&(i===N-1||t<end))op=i?ez((t-s.start+T)/T):1;
    el.style.opacity=op;el.style.zIndex=10+i;if(op<=0)return;
    const hd=el.querySelector('.hdr2'),lg=el.querySelector('.logo');
    if(hd){const u=i?1:ez(lt/0.5);hd.style.transform='translateX('+(-60*(1-u))+'px)';hd.style.opacity=u;}
    if(lg){const u=i?1:ez((lt-0.1)/0.5);lg.style.transform='scale('+(0.8+0.2*u)+')';lg.style.opacity=u;}
    if(s.kind!=='end'){
      const r=$('s'+i+'r')||$('hred'),w=$('s'+i+'w')||{style:{}},out=i===N-2?0:ez((t-(end-0.3))/0.25);
      const ri=ez((lt+(i?0.25:-0.05))/0.35),wi=ez((lt+(i?0.1:-0.25))/0.35);
      if(i===0){r.style.transform='translateY('+(60*(1-ri)+40*out)+'px)';r.style.opacity=ri*(1-out);}
      const g=0.5+0.5*Math.sin(Math.max(0,lt-0.6)*2.2);r.style.filter='drop-shadow(0 0 '+(6+10*g*cl((lt-0.6)/0.5))+'px rgba(255,201,40,.55))';
      w.style.transform='translateY('+(40*(1-wi)+40*out)+'px)';w.style.opacity=wi*(1-out);
      if(i===0)sparks(r,lt,ri);if(w.querySelector)sparks(w,lt+1.6,wi);
      wordsAt(el,s,t,i===0?'hook':'desc');
      if(i===0){const hb=el.querySelector('.hook'),z=ez((lt-0.1)/0.6);hb.style.transform='scale('+((0.82+0.18*z)*(1+0.03*Math.sin(Math.max(0,lt-0.7)*2.6)))+')';}
      const p=$('p'+i);if(p){const u=cl((lt+0.4)/(s.dur+0.4)),m=i%6;      // a different camera move per scene (as the earlier design)
        const M=[[1+0.08*u,0,'50% 55%'],[1.09-0.08*u,0,'50% 50%'],[1.1,-40+80*u,'50% 50%'],[1.1,40-80*u,'50% 50%'],[1+0.1*u,0,'30% 40%'],[1+0.1*u,0,'70% 40%']][m];
        p.style.transformOrigin=M[2];p.style.transform='translateX('+M[1]+'px) scale('+M[0]+')';}
    }else{
      $('elogo').style.transform='scale('+(0.85+0.15*ez(lt/0.6))+')';$('elogo').style.opacity=ez(lt/0.5);
      $('er').style.transform='translateY('+(60*(1-ez((lt-0.3)/0.5)))+'px)';$('er').style.opacity=ez((lt-0.3)/0.4);
      $('eic').style.opacity=ez((lt-0.7)/0.4);$('eic').style.transform='scale('+(0.9+0.1*ez((lt-0.7)/0.4))+')';
      document.querySelectorAll('#eact .a').forEach((a,k)=>{const u=ez((lt-1.1-k*0.15)/0.35);a.style.opacity=u;a.style.transform='translateY('+(30*(1-u))+'px)'});
    }});
  const hr=$('hred');if(hr&&N>2){const a=D.scenes[1].start,e2=D.scenes[N-1].start,lt=t-a,ri=ez((lt+0.25)/0.35),on=t>=a-0.25&&t<e2;
    hr.style.opacity=on?ri:0;hr.style.transform='translateY('+(60*(1-ri))+'px)';
    hr.style.filter='drop-shadow(0 0 '+(6+10*(0.5+0.5*Math.sin(Math.max(0,lt-0.6)*2.2))*cl((lt-0.6)/0.5))+'px rgba(255,201,40,.55))';if(on)sparks(hr,lt,ri);}
  const gf=$('gfoot'),up=ez((t-0.3)/0.6);gf.style.transform='translateY('+(100*(1-up))+'px)';
  const ph=((t-1.0)%3.0+3.0)%3.0;$('gsh').style.left=(t<1?-200:(-200+ph/1.1*1400))+'px';$('grun').style.left=(((t*260)%1300)-110)+'px';
  $('gic').style.transform='translateY('+(-6*Math.max(0,Math.sin(t*3.0)))+'px) scale('+(1+0.06*Math.max(0,Math.sin(t*3.0)))+')';
  gf.querySelector('.fh').style.backgroundPosition=(100-((t*40)%300))+'% 0';
  const e=D.scenes[N-1].start,w=$('wipe'),u=(t-(e-0.4))/0.8;
  if(u>0&&u<1){w.style.opacity=1;const f=u<0.5?ez(u/0.5)*130:130,b=u<0.5?-30:-30+ez((u-0.5)/0.5)*160;
    w.style.clipPath='polygon('+(b+30)+'% 0,'+(f+30)+'% 0,'+f+'% 100%,'+b+'% 100%)';}else w.style.opacity=0;
};
"""
