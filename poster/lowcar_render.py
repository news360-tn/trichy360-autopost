"""owner 10 Dec: the news carousel slides (poster/lowcar.py) on the owner's own templates (poster/carousel_tpl, 1080x1350):
  cover_1.jpg      ONE news (no numbers): picture, headline band, key points in the white box, date + kind of news in the bottom bar
  cover_2..7.jpg   2-7 news: the pictures, "இன்றைய N செய்திகள்" in the band, one numbered row per news, Swipe in the bar
  news.jpg         one slide per news (2-7 news): N/total badge, kind-of-news tab, picture, yellow headline band, white body
No emoji anywhere (the runner has no colour emoji font): the icons are inline SVG. The body text grows to fill the white panel
(owner: "no empty space") and shrinks when it would not fit.
  render(items, out_dir, page) -> [jpg paths]      items: see lowcar.item()"""
from html import escape as E
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "poster" / "carousel_tpl"

# the measured layout of each cover (1080x1350): image box (x, y, w, h), headline band (y0, y1), the rows (y0, y1), bottom bar (y0, y1)
COVERS = {
    1: {"img": (56, 114, 965, 428), "band": (574, 732), "box": (743, 1220), "bar": (1254, 1320)},
    2: {"img": (56, 121, 966, 423), "band": (577, 733), "rows": [(745, 946), (952, 1198)], "bar": (1241, 1313)},
    3: {"img": (56, 116, 967, 427), "band": (575, 734), "rows": [(745, 882), (888, 1022), (1028, 1194)], "bar": (1239, 1312)},
    4: {"img": (56, 116, 966, 426), "band": (577, 728), "rows": [(745, 853), (859, 957), (962, 1060), (1066, 1197)], "bar": (1241, 1314)},
    5: {"img": (58, 163, 963, 381), "band": (578, 712), "rows": [(740, 833), (837, 919), (923, 1004), (1008, 1090), (1094, 1193)],
        "bar": (1244, 1318)},
    6: {"img": (56, 112, 967, 407), "band": (551, 659), "rows": [(692, 774), (780, 852), (858, 931), (937, 1009), (1015, 1091), (1097, 1194)],
        "bar": (1241, 1312)},
    7: {"img": (56, 114, 966, 402), "band": (549, 656),
        "rows": [(690, 760), (766, 829), (834, 897), (903, 966), (972, 1036), (1042, 1106), (1112, 1194)], "bar": (1241, 1312)},
}

_P = 'fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
ICONS = {      # 24x24 line icons for the kind-of-news tab
    "trophy": f'<path {_P} d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4M12 13v4M8 20h8M10 17h4"/>',
    "megaphone": f'<path {_P} d="M3 10v4h4l7 4V6L7 10zM17 9a4 4 0 0 1 0 6M7 14l1.5 5"/>',
    "gift": f'<path {_P} d="M4 10h16v10H4zM3 7h18v3H3zM12 7v13M12 7c-2-4-6-3-5 0M12 7c2-4 6-3 5 0"/>',
    "mic": f'<path {_P} d="M9 4a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0zM6 11a6 6 0 0 0 12 0M12 17v4M9 21h6"/>',
    "star": f'<path {_P} d="M12 3l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 16.8 6.6 19.7l1.1-6.1L3.2 9.4l6.1-.8z"/>',
    "chat": f'<path {_P} d="M4 5h16v11H9l-5 4z"/>',
    "ribbon": f'<path {_P} d="M3 8h18M12 8l-4 12M12 8l4 12M9 4l3 4 3-4"/>',
    "cart": f'<path {_P} d="M3 4h2l2.5 11h10L20 7H6.2M9 20a1 1 0 1 0 0-.1M17 20a1 1 0 1 0 0-.1"/>',
    "tent": f'<path {_P} d="M12 4L3 20h18zM12 4v16M9 20l3-6 3 6"/>',
    "temple": f'<path {_P} d="M12 3v2M8 9h8l-1-4H9zM6 13h12l-1-4H7zM4 20h16l-1-7H5zM10 20v-4h4v4"/>',
    "school": f'<path {_P} d="M2 9l10-5 10 5-10 5zM6 11v5c3 2 9 2 12 0v-5M21 9v6"/>',
    "building": f'<path {_P} d="M3 21h18M5 21V10M19 21V10M9 21v-7M15 21v-7M3 10l9-6 9 6z"/>',
    "search": f'<path {_P} d="M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5L21 21"/>',
    "flag": f'<path {_P} d="M5 21V4M5 4h12l-2 4 2 4H5"/>',
    "doc": f'<path {_P} d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6"/>',
    "people": f'<path {_P} d="M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14a6 6 0 0 1 4 6"/>',
    "news": f'<path {_P} d="M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 13h7M7 16h4"/>',
}
CAL = ('<svg width="{s}" height="{s}" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2" fill="none" stroke="{c}" stroke-width="2.4"/>'
       '<path d="M3 10h18M8 3v4M16 3v4" stroke="{c}" stroke-width="2.4" stroke-linecap="round"/></svg>')
PIN = ('<svg width="{s}" height="{s}" viewBox="0 0 24 24"><path d="M12 22s7-7.2 7-12.5A7 7 0 0 0 5 9.5C5 14.8 12 22 12 22z" fill="{c}"/>'
       '<circle cx="12" cy="9.5" r="2.6" fill="#fff"/></svg>')


def _font_css():
    out = []
    for fam, d, pkg, ws in (("BT", "rasipalan", "baloo-thambi-2", (800,)), ("CT", "goldrate", "catamaran", (700, 800, 900)),
                            ("NST", "goldrate", "noto-sans-tamil", (600, 700, 800, 900))):
        for w in ws:
            for sub, rng in (("tamil", ""), ("latin", "unicode-range:U+0000-00FF,U+20B9,U+2013,U+2014,U+2022;")):
                f = ROOT / d / "fonts" / f"{pkg}-{sub}-{w}-normal.woff2"
                if f.exists():
                    out.append(f"@font-face{{font-family:'{fam}';font-weight:{w};src:url('{f.as_uri()}') format('woff2');{rng}}}")
    return "\n".join(out)


CSS = """
:root{--red:#E3151B;--navy:#0A1C46;--yellow:#FFCC1F}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{font-family:'NST','CT',sans-serif;color:#fff;position:relative;background:#0A1C46 center/1080px 1350px no-repeat}
.pic{position:absolute;background-size:cover;background-position:center;overflow:hidden}
/* news slide */
.img{position:absolute;left:16px;top:36px;width:1050px;height:326px;border-radius:30px;background-size:cover;background-position:center;overflow:hidden}
.img:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.22) 0,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 72%,rgba(0,0,0,.4) 100%)}
.num{position:absolute;left:11px;top:10px;width:102px;height:72px;border-radius:14px;background:var(--yellow);color:var(--navy);font-family:'CT';font-weight:900;font-size:40px;display:flex;align-items:center;justify-content:center;z-index:6;box-shadow:0 4px 10px rgba(0,0,0,.35)}
.num.w{font-family:'NST';font-size:26px;font-weight:800}
.cat{position:absolute;left:104px;top:15px;height:54px;min-width:225px;background:linear-gradient(180deg,#ff1c22,#d0080e);color:#fff;font-weight:800;font-size:28px;padding:0 34px 0 22px;display:flex;align-items:center;gap:10px;clip-path:polygon(0 0,100% 0,94% 100%,0 100%);z-index:5;white-space:nowrap}
.logo{position:absolute;right:30px;top:52px;width:112px;height:112px;border-radius:50%;background:#fff center/86% no-repeat;border:4px solid #fff;box-shadow:0 6px 18px rgba(0,0,0,.45);z-index:5}
.loc{position:absolute;left:34px;top:304px;z-index:5;background:rgba(10,28,70,.88);color:#fff;font-size:26px;font-weight:800;padding:3px 16px 3px 10px;border-radius:10px;display:flex;align-items:center;gap:6px}
.band{position:absolute;left:26px;width:930px;top:377px;height:109px;display:flex;align-items:center;z-index:3}
.band .y{color:var(--navy);font-family:'BT','NST';font-weight:800;font-size:46px;line-height:1.13}
.panel{position:absolute;left:0;right:0;top:488px;height:753px;background:#fff;z-index:1;box-shadow:inset 0 6px 10px -6px rgba(0,0,0,.25)}
.body{position:absolute;left:34px;right:34px;top:500px;bottom:118px;overflow:hidden;z-index:2;display:flex;flex-direction:column;justify-content:space-between}
.sec{margin-top:10px}.sec:first-child{margin-top:4px}
.st{display:inline-block;font-size:24px;font-weight:800;color:#fff;background:var(--red);padding:1px 14px;border-radius:6px;margin-bottom:5px}
ul{list-style:none}
li{position:relative;padding-left:1.3em;font-size:31px;font-weight:600;line-height:1.33;color:#0A1C46;margin-bottom:5px}
li:before{content:"";position:absolute;left:4px;top:.42em;width:.64em;height:.64em;background:var(--red);border-radius:3px}
li b{color:#D0101A;font-weight:800}
.foot{position:absolute;left:124px;right:130px;top:1250px;height:94px;display:flex;align-items:center;gap:22px;z-index:2;white-space:nowrap}
.dt{color:#fff;font-size:28px;font-weight:700}
.src{background:var(--red);color:#fff;font-weight:800;font-size:26px;padding:5px 26px 5px 18px;clip-path:polygon(0 0,100% 0,94% 100%,0 100%)}
.src span{color:var(--yellow)}
/* covers */
.pill{position:absolute;left:40px;top:24px;height:58px;background:var(--yellow);color:var(--navy);font-weight:800;font-size:30px;padding:0 34px 0 18px;display:flex;align-items:center;gap:10px;clip-path:polygon(0 0,100% 0,94% 100%,0 100%);box-shadow:0 4px 12px rgba(0,0,0,.35);z-index:4}
.clogo{position:absolute;right:44px;top:6px;width:92px;height:92px;border-radius:50%;background:#fff center/86% no-repeat;border:3px solid #fff;box-shadow:0 6px 18px rgba(0,0,0,.45);z-index:4}
.ctl{position:absolute;left:78px;width:930px;display:flex;flex-direction:column;justify-content:center;z-index:3}
.ctl .k{font-size:28px;font-weight:800;color:var(--yellow);line-height:1.15;white-space:nowrap}
.ctl .a{font-family:'BT','NST';font-weight:800;font-size:64px;line-height:1.08;color:#fff;white-space:nowrap}
.ctl .a b{color:var(--yellow);font-family:'CT';font-weight:900;font-size:76px}
.ctl .h{font-family:'BT','NST';font-weight:800;font-size:50px;line-height:1.12;color:#fff}
.row{position:absolute;left:150px;right:46px;display:flex;align-items:center;color:var(--navy);font-weight:700;overflow:hidden}
.row .t{line-height:1.22}
.sw{position:absolute;left:40px;width:680px;display:flex;align-items:center;font-size:29px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden}
.sw2{position:absolute;left:742px;width:210px;display:flex;align-items:center;justify-content:center;font-family:'CT','NST';font-size:36px;font-weight:900;color:var(--navy);white-space:nowrap}
.box{position:absolute;left:58px;right:58px;overflow:hidden;display:flex;flex-direction:column;justify-content:space-evenly}
"""

FIT = """()=>{
 const shrink=(el,max,min,ok)=>{let s=max;el.style.fontSize=s+'px';while(!ok(el)&&s>min){s-=1;el.style.fontSize=s+'px'}return s};
 document.querySelectorAll('.ctl .a, .ctl .k, .sw, .sw2').forEach(e=>{const m=parseFloat(getComputedStyle(e).fontSize);shrink(e,m,16,x=>x.scrollWidth<=x.clientWidth+1)});
 document.querySelectorAll('.ctl .h').forEach(e=>{const box=e.parentElement;shrink(e,56,30,()=>box.scrollHeight<=box.clientHeight+1)});
 document.querySelectorAll('.row').forEach(r=>{const t=r.querySelector('.t');const lines=+r.dataset.lines;
   shrink(t,+r.dataset.max,22,()=>t.scrollHeight<=r.clientHeight+1&&t.getBoundingClientRect().height<=parseFloat(t.style.fontSize)*1.22*lines+2)});
 const band=document.querySelector('.band');
 if(band){const y=band.querySelector('.y');shrink(y,46,30,()=>y.getBoundingClientRect().height<=104)}
 document.querySelectorAll('.dt, .src').forEach(e=>{const m=parseFloat(getComputedStyle(e).fontSize);const f=e.parentElement;shrink(e,m,16,()=>f.scrollWidth<=f.clientWidth+1)});
 const bd=document.querySelector('.body, .box');if(!bd)return 'ok';
 let ls=31,ts=24;const setf=()=>{bd.querySelectorAll('li').forEach(l=>l.style.fontSize=ls+'px');bd.querySelectorAll('.st').forEach(s=>s.style.fontSize=ts+'px')};
 const used=()=>[...bd.children].reduce((a,c)=>a+c.getBoundingClientRect().height+10,0);
 setf();while(bd.scrollHeight>bd.clientHeight&&ls>22){ls-=0.5;ts-=0.3;setf()}
 while(used()<bd.clientHeight-24&&ls<52){ls+=0.5;ts=Math.min(34,ts+0.25);setf()}      // owner 22 Dec phase 2: a short news fills the white panel (was at most 40 px, half the panel empty)
 while((used()>bd.clientHeight||bd.scrollHeight>bd.clientHeight)&&ls>22){ls-=0.5;ts-=0.25;setf()}
 return [ls,Math.round(bd.clientHeight-used())]}"""


def _icon(name, size=30):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24">{ICONS.get(name) or ICONS["news"]}</svg>'


def _bold(text):
    """a key-point line: only <b>..</b> of the writer is kept"""
    return E(str(text or "")).replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")


def _secs(item, max_secs=3, max_lines=7):
    out, n = [], 0
    for s in (item.get("secs") or [])[:max_secs]:
        lines = [x for x in (s.get("lines") or []) if str(x).strip()][:max(0, max_lines - n)]
        if not lines:
            continue
        n += len(lines)
        t = f"<div class='st'>{E(s['title'])}</div>" if s.get("title") else ""
        out.append(f"<div class='sec'>{t}<ul>" + "".join(f"<li>{_bold(x)}</li>" for x in lines) + "</ul></div>")
    return "".join(out)


def _page(body, bg):
    return (f"<html><head><meta charset='utf-8'><style>{_font_css()}{CSS}</style></head>"
            f"<body style=\"background-image:url('{bg.as_uri()}')\">{body}</body></html>")


def _top(page, date):
    return (f"<div class='pill'>{CAL.format(s=30, c='#0A1C46')}{E(date)}</div>"
            f"<div class='clogo' style=\"background-image:url('{Path(page['logo']).as_uri()}')\"></div>")


AI_LBL = ("<div class='ailbl' style=\"position:absolute;right:22px;top:20px;z-index:5;display:flex;align-items:center;gap:7px;"
          "padding:7px 15px 5px 11px;border-radius:999px;background:rgba(7,20,51,.58);border:1.5px solid rgba(255,255,255,.5);color:#fff;"
          "font:700 21px/1 'CT','NST',sans-serif;letter-spacing:.4px;white-space:nowrap;box-shadow:0 4px 14px rgba(0,0,0,.35)\">"
          "<span style='color:#FFD233'>&#10022;</span>AI Illustration</div>")      # owner 13 Dec: the reel's label, on AI pictures


def _ai(on, low=False):
    """low: at the picture's bottom-right - on a news slide the page logo sits at the top-right corner (owner 22 Dec phase 2: it covered the label)"""
    return (AI_LBL.replace("top:20px", "bottom:16px") if low else AI_LBL) if on else ""


def _collage(items, x, y, w, h):
    """the cover picture: 1 news = its picture; 2 = two halves; 3+ = a big one on the left and two on the right"""
    u = [Path(i["img"]).as_uri() for i in items if i.get("img")][:3]
    box = f"left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:28px"
    if len(u) <= 1:
        return f"<div class='pic' style=\"{box};background-image:url('{u[0] if u else ''}')\">{_ai(any(i.get('ai') for i in items))}</div>"
    cell = lambda k, extra="": f"<div style=\"{extra}background:url('{u[k]}') center/cover\"></div>"
    if len(u) == 2:
        grid, cells = "grid-template-columns:1fr 1fr;grid-template-rows:1fr", cell(0) + cell(1)
    else:
        grid, cells = "grid-template-columns:1.35fr 1fr;grid-template-rows:1fr 1fr", cell(0, "grid-row:span 2;") + cell(1) + cell(2)
    return f"<div class='pic' style=\"{box};display:grid;{grid};gap:5px;background:#fff\">{cells}{_ai(any(i.get('ai') for i in items[:3]))}</div>"


def cover_multi(items, page, date):
    n = len(items)
    L = COVERS[n]
    x, y, w, h = L["img"]
    b0, b1 = L["band"]
    rows = []
    for i, (it, (r0, r1)) in enumerate(zip(items, L["rows"])):
        hgt = r1 - r0
        lines = 1 if hgt < 90 else 2 if hgt < 150 else 3
        mx = 34 if n >= 6 else 36 if n == 5 else 40 if n == 4 else 44 if n == 3 else 48      # fewer news: bigger rows (no empty space)
        rows.append(f"<div class='row' data-lines='{lines}' data-max='{mx}' style='top:{r0 + 4}px;height:{hgt - 8}px'>"
                    f"<div class='t' style='font-size:{mx}px'>{E(it['short'] if n >= 5 else it['hl'])}</div></div>")
    k0, k1 = L["bar"]
    body = (_top(page, date) + _collage(items, x, y, w, h)
            + f"<div class='ctl' style='top:{b0}px;height:{b1 - b0}px'><div class='k'>{PIN.format(s=24, c='#FFCC1F')} {E(page['town'])} "
              f"&bull; ஒரே பார்வையில்</div><div class='a'>இன்றைய <b>{n}</b> செய்திகள்</div></div>"
            + "".join(rows)
            + f"<div class='sw' style='top:{k0}px;height:{k1 - k0}px'>அனைத்து செய்திகளையும் பாருங்கள்</div>"
              f"<div class='sw2' style='top:{k0}px;height:{k1 - k0}px'>Swipe</div>")
    return _page(body, TPL / f"cover_{n}.jpg")


def cover_single(it, page, date):
    L = COVERS[1]
    x, y, w, h = L["img"]
    b0, b1 = L["band"]
    o0, o1 = L["box"]
    k0, k1 = L["bar"]
    bar = E(it.get("sdate") or date) + (f"&nbsp;&nbsp;|&nbsp;&nbsp;<span style='color:#FFCC1F'>{E(it['cat'])}</span>" if it.get("cat") else "")
    body = (_top(page, date) + _collage([it], x, y, w, h)
            + f"<div class='ctl' style='top:{b0 + 6}px;height:{b1 - b0 - 12}px'><div class='h'>{E(it['hl'])}</div></div>"
            + f"<div class='box' style='top:{o0 + 22}px;height:{o1 - o0 - 50}px'>{_secs(it, 3, 8)}</div>"
            + f"<div class='sw' style='left:132px;width:590px;top:{k0}px;height:{k1 - k0}px'>{bar}</div>"
              f"<div class='sw2' style='top:{k0}px;height:{k1 - k0}px;font-size:30px'>{E(page['brand'])}</div>")
    return _page(body, TPL / "cover_1.jpg")


def news_slide(it, i, n, page):
    loc = f"<div class='loc'>{PIN.format(s=24, c='#FFCC1F')}{E(it['loc'])}</div>" if it.get("loc") else ""
    tag = f"<div class='src'>{E(page['brand'])}</div>"      # the paper's name is never on a slide (post.OUTLETS): it is in the first comment
    body = (f"<div class='img' style=\"background-image:url('{Path(it['img']).as_uri() if it.get('img') else ''}')\">{_ai(it.get('ai'), low=True)}</div>"
            f"<div class='num'>{i}/{n}</div><div class='cat'>{_icon(it.get('icon'))}{E(it.get('cat') or 'செய்தி')}</div>"
            f"<div class='logo' style=\"background-image:url('{Path(page['logo']).as_uri()}')\"></div>{loc}"
            f"<div class='band'><div class='y'>{E(it['hl'])}</div></div>"
            f"<div class='panel'></div><div class='body'>{_secs(it, 4, 10)}</div>"
            f"<div class='foot'><div class='dt'>{E(it.get('sdate') or '')}</div>{tag}</div>")
    return _page(body, TPL / "news.jpg")


def pages(items, page, date):
    """the HTML of every slide: ONE news = the single cover only (a photo post); 2-7 = the numbered cover + one slide per news"""
    if len(items) == 1:
        return [cover_single(items[0], page, date)]
    return [cover_multi(items, page, date)] + [news_slide(it, i, len(items), page) for i, it in enumerate(items, 1)]


def render(items, out_dir, page, date, log=print):
    from playwright.sync_api import sync_playwright
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    with sync_playwright() as p:
        import os
        exe = "/opt/pw-browsers/chromium"
        b = (p.chromium.launch(executable_path=exe, args=["--headless", "--no-sandbox"]) if os.path.exists(exe) and not os.environ.get("CI")
             else p.chromium.launch())
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for k, h in enumerate(pages(items, page, date), 1):
            f = out_dir / f"_slide{k}.html"
            f.write_text(h, encoding="utf-8")
            pg.goto(f.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(300)
            fit = pg.evaluate(FIT)
            jpg = out_dir / f"slide_{k:02d}.jpg"
            pg.screenshot(path=str(jpg), type="jpeg", quality=92)
            f.unlink()
            log(f"slide {k}: {fit}")
            files.append(jpg)
        b.close()
    return files
