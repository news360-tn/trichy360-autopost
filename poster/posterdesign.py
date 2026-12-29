"""The look of a news poster (owner 28 Dec): the news picture on top, a brush-stroke headline, every key point below - in the pages' own red, yellow and white.
The news decides the design, so two posters rarely look the same:
  layout_of()   the KIND of poster: number (a sum or a count is the news), event (date / time / place), notice (change, stop, warning), steps (jobs, schemes, how to
                apply), voice (a demand, a statement), list (many short facts), photo (all other news)
  LAYOUTS       what a kind looks like: picture frame, headline style, how the points stand
  SCHEMES       our own colours; SUBJECT: the colours of a subject (rain blue, farming green, temple saffron ...), light or deep
  designs()     owner 29 Dec ("not the same design for every news"): the designs for THIS news - by its kind, its subject and how much text it has - without the
                ones the page used last; newsposter.render takes the first that fits
  one_page()    owner 29 Dec: the one page of a simple news - picture strip, headline banner and the points in two columns
newsposter.py has the text rules and the switch; only page_html() and CSS here draw."""
import html
import itertools
import re

# page key -> (name on the poster, Instagram name)
PAGES = {
    "namakkal": ("நாமக்கல்", "namakkal360.official"), "rasipuram": ("ராசிபுரம்", "rasipuram360.official"), "coimbatore": ("கோவை", "coimbatore360.official"),
    "erode": ("ஈரோடு", "erode360.official"), "karur": ("கரூர்", "karur360.official"), "salem": ("சேலம்", "salem360.official"),
    "tirupur": ("திருப்பூர்", "tiruppur360.official"), "trichy": ("திருச்சி", "trichy360.official"), "madurai": ("மதுரை", "madurai360.official"),
    "ranipet": ("ராணிப்பேட்டை", "ranipet360.official"), "kallakurichi": ("கள்ளக்குறிச்சி", "kallakurichi360.official"),
    "news360tn": ("நியூஸ்", "news360.tn"),      # owner 29 Dec: the statewide page (poster/statewide.py in the Trichy repository)
}
FOLLOW = {"news360tn": "தமிழ்நாடு செய்திகளுக்கு"}      # what the page gives; every other page: உள்ளூர் செய்திகளுக்கு
R, RD, Y, YD, K, W_ = "#D7191F", "#8E0B12", "#FFD233", "#FFB700", "#17110A", "#FFFFFF"
# bg top, bg bottom, headline stroke, its letters, bright stroke, its letters, icon tile (2 colours), number / highlight in the text, second row colour, footer (2 colours), footer letters
SCHEMES = {
    "red": ("#FFF9EA", "#FFE7A8", R, W_, Y, K, R, RD, "#C4121A", "#FFF3C4", RD, R, W_),
    "yellow": ("#FFE05A", "#FFC21A", K, W_, R, W_, K, "#3A2A14", "#C4121A", "#FFF7DA", K, "#3A2A14", W_),
    "white": ("#FFFFFF", "#F6EFE0", Y, K, R, W_, "#FFD84D", YD, "#C4121A", "#FFF6D6", R, RD, W_),
    "dark": ("#5E070C", "#2A0305", Y, K, W_, "#B50F16", R, RD, "#C4121A", "#FFF3C4", Y, YD, K),
    "navy": ("#0B2A66", "#061B45", R, W_, Y, K, R, RD, "#B50F16", "#FFF3C4", R, RD, W_),      # the owner's own sample of 29 Dec, only on the one-page poster
}


def _shade(c, k):
    return "#" + "".join(f"{max(0, min(255, round(int(c[i:i + 2], 16) * k))):02x}" for i in (1, 3, 5))


def _light(c):
    """is this a light colour (dark letters stand on it)?"""
    return (.299 * int(c[1:3], 16) + .587 * int(c[3:5], 16) + .114 * int(c[5:7], 16)) > 150


# subject: (page top, page bottom, main colour, bright colour, second row)
SUBJECTS = {
    "sky": ("#EAF5FF", "#A8D5FA", "#0B4F9E", Y, "#E3F1FF"), "river": ("#E9FAFB", "#A5E0E3", "#04687A", Y, "#E0F6F7"), "leaf": ("#F6FBE8", "#CDE79B", "#1F6F2C", Y, "#EEF7DB"),
    "care": ("#EDFBF7", "#AEE5D8", "#00695C", "#FFAB5E", "#E0F6F0"), "royal": ("#F0F3FF", "#BFCCFB", "#26348F", "#FF9F1C", "#E8EDFF"), "clay": ("#FFF6EA", "#FFD49B", "#B23A0E", "#FFC928", "#FFF0DA"),
    "money": ("#F2FAEF", "#BCE0B4", "#0F5132", "#FFC61C", "#E6F5E0"), "saffron": ("#FFF4DE", "#FFC56B", "#8F1D14", "#FFB000", "#FFEFCF"), "steel": ("#F5F7FA", "#CBD5E1", "#22314A", "#FF5A36", "#EAEFF6"),
    "violet": ("#FAF1FF", "#DDBDF8", "#5B1E96", Y, "#F3E6FE"), "track": ("#EFFAFF", "#A9DDF0", "#0A5A7D", "#FF9F1C", "#E2F5FC"), "sport": ("#FFF3EA", "#FFBE92", "#C2410C", "#17110A", "#FFECDD"),
}
for _k, (_a, _b, _m, _y, _alt) in SUBJECTS.items():
    _yl = K if _light(_y) else W_
    SCHEMES[_k] = (_a, _b, _m, W_, _y, _yl, _shade(_m, 1.25), _shade(_m, .8), _m, _alt, _shade(_m, .62), _m, W_)
    _hot = _y if _light(_y) else Y      # the bright colour of the dark page
    SCHEMES[_k + "_deep"] = (_shade(_m, .85), _shade(_m, .36), _hot, K, W_, _m, _shade(_m, 1.25), _shade(_m, .8), _m, _alt, _hot, _shade(_hot, .88), K)
DEEP = {"dark"} | {k + "_deep" for k in SUBJECTS}      # white letters on the page itself
OWN = ("red", "yellow", "white", "dark")
SUBJECT = {"weather": "sky", "water": "river", "farm": "leaf", "hospital": "care", "jobs": "royal", "school": "clay", "money": "money", "temple": "saffron", "govt": "steel", "event": "violet",
           "train": "track", "bus": "track", "plane": "sky", "sports": "sport", "road": "steel", "bridge": "steel"}
ONE_PAGE = ("navy", "red", "dark", "yellow")      # our own colours of the one-page poster with two columns, in turn


def colours(kind, scene, n):
    """the colours that suit the news, the best first: its subject's (light and deep in turn), then our own"""
    own = [OWN[(n + i) % 4] for i in range(4)]
    if kind == "notice":      # a stop, a change, a warning: yellow and black, or the deep colour of the subject
        own = ["yellow", "dark"][:: 1 if n % 2 else -1] + own
    k = SUBJECT.get(scene)
    mine = [k, k + "_deep"][:: 1 if n // 2 % 2 else -1] if k else []
    out = (own[:1] + mine + own[1:]) if kind == "notice" else mine + own
    return list(dict.fromkeys(out))


# kind: designs = (picture frame, headline style, how the points stand); a page uses them in turn. "strip" = one_page(), only for a news that fits on one page
LAYOUTS = {
    "photo": ("full solid glass", "paint strokes card", "under plain rule", "slant block zig", "circle solid card", "paint tape line", "strip"),
    "number": ("split solid card", "full plain glass", "paint block fill", "under plain zig", "slant strokes card", "circle solid fill", "strip"),
    "event": ("arch strokes line", "full solid glass", "circle tape card", "under plain line", "paint block zig", "split solid fill", "strip"),
    "notice": ("slant tape card", "split solid fill", "full tape glass", "under solid card", "paint block rule", "circle tape zig", "strip"),
    "steps": ("frame block num", "split solid num", "under plain num", "circle tape num", "full solid glass", "slant tape num", "strip"),
    "voice": ("frame box card", "under plain rule", "full solid glass", "circle box zig", "paint box line", "split solid card", "strip"),
    "list": ("slant strokes grid", "under plain grid", "split solid grid", "paint block fill", "circle solid grid", "frame tape rule", "strip"),
}
# how much text (letters of all points, number of points): a short news shows a big picture, a long one gets the designs that hold much text in a calm way
SHORT, LONG = (260, 4), (760, 10)
BIG_PICTURE, MUCH_TEXT = ("full", "strip", "circle", "arch", "under", "frame"), ("under", "split", "slant", "paint")


def size_of(points):
    letters = sum(map(len, points))
    return "short" if letters <= SHORT[0] and len(points) <= SHORT[1] else "long" if letters > LONG[0] or len(points) > LONG[1] else "middle"


def designs(kind, scene, n, points, tall=False, simple=False, recent=(), photo=True):
    """[(frame, headline style, points style, colours)] for this news, the best first. tall: there is an upright photo (a full-page picture needs one);
    photo=False: only the drawn scene, which looks cut in a circle or a small frame; simple: it may stand on one page; recent: the designs of the page's last posters ("full solid glass sky"), the newest first"""
    size, ways = size_of(points), [d for d in LAYOUTS[kind] if (tall or not d.startswith("full")) and (simple or d != "strip") and (photo or not d.startswith(("circle", "frame", "full")))]
    ways = ways[n % len(ways):] + ways[:n % len(ways)]
    first = BIG_PICTURE if size == "short" else MUCH_TEXT if size == "long" else ()
    old = [str(r).rsplit(" ", 1) for r in recent if r]
    used, tints = [x[0] for x in old[:4]], [x[-1] for x in old[:2]]
    frames = [x.split()[0] for x in used[:2]]
    ways.sort(key=lambda d: (d in used, d.split()[0] in frames, bool(first) and d.split()[0] not in first))      # sort keeps the turn of the page inside a group
    out = []
    for i, d in enumerate(ways):
        cs = colours(kind, scene, n + i) if d != "strip" else list(dict.fromkeys(colours(kind, scene, n)[:1] + [ONE_PAGE[(n + j) % 4] for j in range(4)]))
        c = next((x for x in cs if x not in tints), cs[0])
        out.append((*(d.split() if d != "strip" else ("strip", "", "")), c))
    return out


HELPFUL = ("steps", "event", "notice")      # people send these to others: a share line on the last page
_NOTICE = re.compile(r"ரத்து|தடை|மாற்றம்|எச்சரிக்கை|நிறுத்த|பாதிப்பு|தட்டுப்பாடு|பற்றாக்குறை|மூடல்|மூடப்ப|அபாய|நெரிசல்|சேதம்|பீதி|உலா|ஆக்கிரமிப்பு|காய்ச்சல்|கருகி|சரிவு")
_STEPS = re.compile(r"விண்ணப்ப|வேலைவாய்ப்பு|வேலை வாய்ப்பு|பணியிட|ஆட்சேர்ப்பு|உதவித்தொகை|மானிய|பயிற்சி|முகாம்|தகுதி|பதிவு|சேர்க்கை|கடன்|காப்பீ")
_EVENT = re.compile(r"விழா|உற்சவ|தொடக்கம்|தொடங்கு|நிகழ்ச்சி|போட்டி|மாநாடு|கச்சேரி|கண்காட்சி|தேரோட்ட|கும்பாபிஷேக|பூஜை|தரிசன|சிறப்பு ரயில்|நேரம்|பந்தய|வழிபாடு|ஊர்வல|திறப்பு")
_VOICE = re.compile(r"கோரிக்கை|வலியுறுத்த|மனு(?![\u0b80-\u0bff])|புகார்|கண்டன|தீர்மான|போராட்ட|ஆர்ப்பாட்ட|உத்தரவு|அறிவுறுத்த|அறிவிப்பு|பேச்சு|எதிர்ப்பு")


def layout_of(head, points, scene="", badge="", facts=()):
    h = head or ""
    if _NOTICE.search(h) and scene not in ("temple",):
        return "notice"
    if _STEPS.search(h):
        return "steps"
    if _EVENT.search(h) or scene in ("temple", "sports", "event"):
        return "event"
    if _VOICE.search(h):
        return "voice"
    if badge:
        return "number"
    if len(points) >= 5 and max(map(len, points)) <= 74:
        return "list"
    return "photo"


def pick(options, n, salt=0):
    return options[(n + salt) % len(options)]


# ---------------------------------------------------------------- the paint
_ID = itertools.count(1)


def stroke(c1, c2, seed, w, h, cls="br"):
    """a dry-brush stroke with torn ends; the middle stays solid, so the letters on it are readable"""
    import random
    r, o, rows, i = random.Random(seed), "", max(6, int(h / 22)), next(_ID)
    for k in range(rows):
        y = h * (.04 + .92 * k / (rows - 1))
        o += f'<path d="M{r.uniform(2, 58):.0f} {y + 8:.0f} Q{w / 2} {y - 10:.0f} {w - r.uniform(2, 58):.0f} {y - 8:.0f}" stroke-width="{h / rows * 1.85:.0f}"/>'
    for _ in range(3):      # loose hairs of the brush
        y = r.choice((r.uniform(-.06, .05), r.uniform(.95, 1.06))) * h
        a = r.uniform(.05, .45) * w
        o += f'<path d="M{a:.0f} {y + 6:.0f} L{a + r.uniform(.3, .5) * w:.0f} {y - 6:.0f}" stroke-width="{r.uniform(4, 9):.0f}"/>'
    return (f'<svg class="{cls}" preserveAspectRatio="none" viewBox="0 0 {w} {h}"><defs><linearGradient id="g{i}" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset=".5" stop-color="{c2}"/><stop offset="1" stop-color="{c1}"/></linearGradient>'
            f'<filter id="f{i}" x="-10%" y="-30%" width="120%" height="160%"><feTurbulence type="fractalNoise" baseFrequency=".011 .16" numOctaves="3" seed="{seed % 97 + 1}"/><feDisplacementMap in="SourceGraphic" scale="46" xChannelSelector="R" yChannelSelector="G"/></filter></defs>'
            f'<g filter="url(#f{i})" stroke="url(#g{i})" fill="none">{o}</g></svg>')


def _paint(c, seed, w, h, cls="br"):
    return stroke({W_: "#F6F0E2", Y: "#FFC61C"}.get(c) or _shade(c, .82), c, seed, w, h, cls)


def burst(value, label, n, dark=False):
    """a sticker with THE number of the news"""
    import math
    pts = " ".join(f"{150 + math.cos(a * math.pi / 18) * (146 if a % 2 else 126):.1f},{150 + math.sin(a * math.pi / 18) * (146 if a % 2 else 126):.1f}" for a in range(36))
    m = re.match(r"^((?:ரூ\.?|₹)?\s?\d[\d,.\-–]*(?:%|(?:ஆம்|ம்|ஆவது|வது)(?=\s|$))?)\s*(.*)$", value)      # '40ம் ஆண்டு': the ending stays with its number
    num, unit = (m.group(1).strip(), m.group(2).strip()) if m else (value, "")
    c, t = (Y, K) if dark or n % 2 else (R, W_)
    return (f'<div class="burst" style="color:{t}"><svg viewBox="0 0 300 300"><polygon points="{pts}" fill="#fff"/><g transform="translate(150 150) scale(.93) translate(-150 -150)"><polygon points="{pts}" fill="{c}"/></g>'
            f'<circle cx="150" cy="150" r="108" fill="none" stroke="{t}" stroke-width="3" stroke-dasharray="7 8" opacity=".55"/></svg><div><b>{html.escape(num)}</b>' + (f"<i>{html.escape(unit)}</i>" if unit else "") + (f"<u>{html.escape(label)}</u>" if label else "") + "</div></div>")


CSS = """@font-face{font-family:Anek;src:url(%s);font-weight:100 800;font-stretch:75%% 125%%}
*{box-sizing:border-box;margin:0;padding:0}body{background:#222}
.p{width:1080px;height:1440px;position:relative;overflow:hidden;font-family:Anek;font-weight:700;font-stretch:80%%;color:#17110a;display:flex;flex-direction:column;background:linear-gradient(var(--b1),var(--b2))}
.p::before{content:"";position:absolute;inset:0;background:radial-gradient(circle,var(--dot) 3.4px,transparent 4.2px) 0 0/24px 24px;-webkit-mask-image:linear-gradient(200deg,transparent 58%%,#000);opacity:.5}
.br{position:absolute;inset:0;width:100%%;height:100%%;z-index:-1;overflow:visible;filter:drop-shadow(0 7px 8px #0006)}
/* picture */
.ph{position:absolute;left:0;top:0;width:1080px;overflow:hidden}.ph img.pic{width:100%%;height:100%%;object-fit:cover;object-position:50%% var(--oy,38%%);display:block;filter:saturate(1.08) contrast(1.04)}
.ph .scene{position:absolute;left:0;bottom:0}.ph::after{content:"";position:absolute;inset:0;background:linear-gradient(#0009,#0000 26%%,#0000 62%%,#0006)}
.edge{position:absolute;left:-60px;width:1200px;height:104px;z-index:1;transform:rotate(-1.6deg)}.edge .br{z-index:0;filter:none}
.slant{clip-path:polygon(0 0,100%% 0,100%% calc(100%% - 120px),0 100%%)}.bar{position:absolute;left:-20px;width:1120px;height:120px;z-index:1}
.bar i{position:absolute;inset:0;clip-path:polygon(0 calc(100%% - 16px),100%% 0,100%% 16px,0 100%%)}
.blur img.pic{filter:blur(16px) brightness(.62) saturate(1.2);transform:scale(1.12)}
.fr{position:absolute;z-index:1;left:50%%;background:#fff;padding:16px 16px 20px;box-shadow:0 14px 30px #0009;transform:translateX(-50%%) rotate(-2.6deg)}.fr .in{overflow:hidden;position:relative;width:100%%;height:100%%}
.fr .in img.pic{width:100%%;height:100%%;object-fit:cover;object-position:50%% var(--oy,38%%);display:block}.fr.r{transform:translateX(-50%%) rotate(2.4deg)}
.fr::before,.fr::after{content:"";position:absolute;top:-20px;width:150px;height:40px;background:#FFD233dd;box-shadow:0 2px 5px #0003}.fr::before{left:-46px;transform:rotate(-34deg)}.fr::after{right:-46px;transform:rotate(34deg)}
.ar{position:absolute;z-index:1;left:50%%;transform:translateX(-50%%);padding:13px 13px 0;background:linear-gradient(#FFE27A,#FFB700);border-radius:420px 420px 0 0;box-shadow:0 0 0 7px #fff,0 14px 30px #0008}
.ar .in{overflow:hidden;border-radius:408px 408px 0 0;width:100%%;height:100%%;position:relative}.ar .in img.pic{width:100%%;height:100%%;object-fit:cover;object-position:50%% var(--oy,38%%);display:block}
.in .scene{position:absolute;left:50%%;bottom:0;transform:translateX(-50%%)}
.rays{position:absolute;left:0;top:0;width:1080px;background:repeating-conic-gradient(from 0deg at 50%% 72%%,var(--ray) 0 6deg,#0000 6deg 12deg),linear-gradient(var(--h1),var(--h2))}
/* header */
.top{position:absolute;z-index:5;left:26px;right:26px;top:26px;display:flex;justify-content:space-between;align-items:flex-start}
.nm{display:inline-block;background:#D7191F;color:#fff;font-weight:800;font-size:48px;line-height:1.1;padding:12px 22px 4px;border-radius:12px;box-shadow:0 4px 12px #0006;white-space:nowrap}.nm b{color:#FFD233}
.meta{display:flex;gap:10px;margin-top:10px}.meta span{background:#fff;color:#17110a;font-size:31px;line-height:1.2;padding:8px 15px 1px;border-radius:10px;white-space:nowrap;box-shadow:0 3px 10px #0005}.meta .d{background:#FFD233}.meta .s{color:var(--h)}
.lg{text-align:right}.lg img{height:104px;width:104px;border-radius:50%%;box-shadow:0 0 0 5px #FFD233,0 5px 14px #0007;display:inline-block}
.ai{margin-top:14px;font:700 23px Anek;background:#fffd;color:#17110a;border-radius:8px;padding:6px 11px 0;box-shadow:0 2px 7px #0005;display:inline-block}
.pl{position:relative;z-index:4;align-self:center;display:flex;align-items:center;gap:8px;background:#fff;color:var(--h);font-size:35px;line-height:1.15;padding:9px 24px 2px 14px;border-radius:40px;box-shadow:0 4px 12px #0006;margin-bottom:-6px;white-space:nowrap}.pl img{height:40px;margin-top:-7px}
/* headline: every stroke lies behind every letter (.br z-index -1 in .hd, the lines have no layer of their own) */
.hd{position:relative;z-index:3;margin:0 20px;text-align:center;flex:none}
.hd .l{white-space:nowrap;display:block;width:max-content;margin:0 auto;font-weight:800;line-height:1.14;position:relative}
.hd.strokes{transform:rotate(-2deg)}.hd.strokes .l{padding:15px 48px 1px;margin-top:3px;color:var(--t1)}.hd.strokes .l>span{display:block;transform:skewX(-8deg)}.hd.strokes .l.y{color:var(--t2)}
.hd.block{transform:rotate(-1.6deg);padding:40px 44px 26px}.hd.block .l{color:var(--t1)}.hd.block .l>span{display:block;transform:skewX(-8deg)}
.hd.block .l.y{color:var(--t2);padding:12px 30px 0;margin-top:4px;margin-bottom:8px}
.hd.tape{transform:rotate(-1.4deg)}.hd.tape .l{color:var(--t1);background:var(--c1);padding:15px 34px 1px;margin-top:9px;transform:skewX(-9deg);box-shadow:0 7px 14px #0005;border-bottom:7px solid #0002}.hd.tape .l>span{display:block;transform:skewX(4deg)}
.hd.tape .l.y{color:var(--t2);background:var(--c2)}
.hd.box{margin:0 34px;background:#fff;border:7px solid var(--c1);border-radius:30px;padding:48px 24px 14px;box-shadow:0 0 0 6px #fff,0 14px 26px #0006}.hd.box .l{color:#17110a}.hd.box .l.y{color:var(--h)}
.q{position:absolute;left:50%%;top:-62px;transform:translateX(-50%%);height:104px;width:104px;border-radius:50%%;background:var(--c1);box-shadow:0 0 0 6px #fff,0 6px 14px #0005;display:flex;align-items:center;justify-content:center}.q img{height:70px}
.hz{position:relative;z-index:2;flex:none;height:24px;margin:16px 0 0;background:repeating-linear-gradient(-45deg,#17110a 0 28px,#FFD233 28px 56px);box-shadow:0 4px 9px #0004}
.burst{position:absolute;z-index:4;width:268px;height:268px;right:24px;top:228px;transform:rotate(9deg);text-align:center;filter:drop-shadow(0 9px 11px #0007)}.burst svg{position:absolute;inset:0;width:100%%;height:100%%}
.burst div{position:absolute;inset:40px 26px 34px;display:flex;flex-direction:column;align-items:center;justify-content:center;line-height:1.02;font-weight:800;padding-top:8px}.burst b{font-size:96px;white-space:nowrap}.burst i,.burst u{font-style:normal;text-decoration:none;white-space:nowrap}.burst i{font-size:54px}.burst u{font-size:28px;opacity:.95}
.sub{position:relative;z-index:3;align-self:center;margin-top:8px;padding:17px 56px 5px;font-size:42px;line-height:1.15;white-space:nowrap;transform:rotate(-1.2deg);color:#17110a}.sub .hot{color:var(--h)}
/* date, time, place */
.facts{position:relative;z-index:2;flex:none;display:flex;justify-content:center;gap:14px;margin:18px 28px 0}.fc{flex:0 1 auto;min-width:0;background:#fff;border-radius:20px;border-top:9px solid var(--h);box-shadow:0 5px 13px #0003;display:flex;gap:12px;align-items:center;padding:10px 16px 2px 12px}
.fc img{height:62px;margin-top:-8px}.fc div{min-width:0}.fc small{display:block;font-size:27px;line-height:1.1;color:#6b5a45}.fc b{display:block;font-size:37px;line-height:1.12;font-weight:800;color:var(--h)}
/* the points */
.rows{position:relative;z-index:2;flex:1;min-height:0;display:flex;flex-direction:column;justify-content:space-evenly;gap:12px;margin:18px 28px 14px}
.row{display:flex;align-items:stretch;background:#fff;border-radius:22px;box-shadow:0 5px 13px #0003;flex:0 0 auto;position:relative}.row.alt{background:var(--alt)}
.ic{width:118px;flex:none;background:linear-gradient(160deg,var(--i1),var(--i2));display:flex;align-items:center;justify-content:center;border-radius:22px 0 0 22px}.alt .ic{border-radius:22px 0 0 22px}.ic img{width:88px;height:88px;filter:drop-shadow(0 4px 5px #0007)}
.tx{flex:1;min-width:0;padding:15px 22px 5px;line-height:1.23;font-size:var(--fs,40px);display:flex;align-items:center}.hot{color:var(--h);font-weight:800;font-size:1.1em;white-space:nowrap}
.rows.num .row{margin-left:52px}.rows.num .tx{padding-left:74px;border-left:0}.no{position:absolute;left:-52px;top:50%%;width:104px;height:104px;margin-top:-52px;border-radius:50%%;background:var(--c1);box-shadow:0 0 0 6px #fff,0 6px 13px #0005;display:flex;align-items:center;justify-content:center;font-size:62px;font-weight:800;color:var(--nt);z-index:1;padding-top:12px}
.rows.line{margin-left:36px}.rows.line::before{content:"";position:absolute;left:55px;top:26px;bottom:26px;width:8px;border-radius:8px;background:repeating-linear-gradient(var(--ln) 0 18px,#0000 18px 30px)}
.rows.line .row{background:none;box-shadow:none;align-items:center;gap:20px}.rows.line .ic{width:118px;height:118px;border-radius:50%%;box-shadow:0 0 0 6px #fff,0 5px 12px #0005}.rows.line .ic img{width:76px;height:76px}
.rows.line .tx{background:#fff;border-radius:20px;box-shadow:0 5px 13px #0003;min-height:92px;border-left:9px solid var(--h)}.rows.line .alt .tx{background:var(--alt)}
.rows.grid{display:grid;grid-template-columns:1fr 1fr;align-content:space-evenly;gap:16px}.rows.grid .row{flex-direction:column;border-top:10px solid var(--h);padding:12px 6px 6px}.rows.grid .row.wide{grid-column:1/3;flex-direction:row;align-items:center}
.rows.grid .ic{background:none;width:auto;height:74px;border-radius:0}.rows.grid .ic img{width:76px;height:76px;filter:drop-shadow(0 3px 4px #0004)}.rows.grid .tx{padding:8px 14px 2px;text-align:center;justify-content:center}.rows.grid .wide .ic{width:104px}.rows.grid .wide .tx{text-align:left;justify-content:flex-start}
.more{position:relative;z-index:2;align-self:center;background:#fff;color:#17110a;border:4px solid var(--h);border-radius:40px;padding:10px 36px 2px;font-size:35px;line-height:1.2;margin-bottom:13px;box-shadow:0 5px 12px #0004;white-space:nowrap}.more em{font-style:normal;color:var(--h);font-weight:800}
.ft{position:relative;z-index:2;flex:none;height:82px;background:linear-gradient(90deg,var(--f1),var(--f2),var(--f1));color:var(--ft);display:flex;align-items:center;justify-content:center;gap:18px;font-size:34px;padding-top:7px;box-shadow:0 -4px 0 #FFD233}
.ft span{background:#FFD233;color:#17110a;border-radius:30px;padding:9px 24px 1px;font-size:34px;font-weight:800;margin-top:-7px}.inv .ft{box-shadow:0 -4px 0 #D7191F}.inv .ft span{background:#D7191F;color:#fff}
/* page 2, 3, 4 */
.h2{position:relative;z-index:3;margin:26px 26px 0;display:flex;align-items:center;gap:20px;flex:none}.h2 img.g{height:92px;width:92px;border-radius:50%%;box-shadow:0 0 0 5px #FFD233}.h2 .pg{margin-left:auto;background:#fff;border:4px solid var(--h);color:var(--h);border-radius:40px;font-size:35px;padding:9px 24px 0}
.band{position:relative;z-index:1;flex:none;height:330px;margin:22px 26px -52px;border-radius:26px;overflow:hidden;box-shadow:0 0 0 6px #fff,0 8px 18px #0005}.band img.pic{width:100%%;height:100%%;object-fit:cover;object-position:50%% var(--oy,38%%)}
/* one page: picture strip, banner, points in two columns */
.o .ph::after{background:linear-gradient(#0008,#0000 34%%,#0000 66%%,var(--b1))}
.o .bar1{position:absolute;z-index:5;left:20px;right:20px;top:18px;display:flex;align-items:center;gap:14px}.o .bar1 .g{height:84px;width:84px;border-radius:50%%;box-shadow:0 0 0 4px #FFD233,0 4px 12px #0007;flex:none}
.o .bar1 .pl{align-self:center;margin:0;background:#A80D15;color:#fff;border-radius:16px;font-size:37px;padding:12px 22px 4px 12px}.o .bar1 .d{margin-left:auto;background:#fff;color:#B50F16;font-size:33px;line-height:1.2;font-weight:800;border-radius:16px;padding:12px 18px 4px;white-space:nowrap;box-shadow:0 4px 12px #0005}
.o .tag{position:absolute;z-index:5;right:20px;top:112px;display:flex;gap:8px}.o .tag span{font-size:23px;line-height:1.2;background:#fffd;color:#17110a;border-radius:8px;padding:6px 11px 1px;white-space:nowrap;box-shadow:0 2px 7px #0005}
.o .hd{margin:0 10px;padding:20px 40px 8px}.o .hd .l{color:var(--t1);text-shadow:0 4px 8px #0006}.o .hd .l.y{color:var(--ty)}.o .hd .jag{position:absolute;inset:0;z-index:-1;background:linear-gradient(#0000 0 55%%,#0004),var(--c1);filter:drop-shadow(0 6px 8px #0006);clip-path:polygon(0 4%%,3%% 0,97%% 2%%,100%% 7%%,98%% 20%%,100%% 33%%,98.4%% 47%%,100%% 60%%,98%% 74%%,100%% 88%%,97%% 100%%,3%% 98%%,0 93%%,2%% 80%%,0 67%%,1.6%% 53%%,0 40%%,2%% 26%%)}
.o .strip{position:relative;z-index:2;flex:none;margin:12px 18px 0;background:linear-gradient(#FFE24D,#FFC91C);color:#17110a;border:5px solid #fff;border-radius:18px;display:flex;align-items:center;gap:14px;padding:5px 18px 0 12px;font-size:36px;line-height:1.2}.o .strip img{height:58px;flex:none}.o .strip .hot{color:#B50F16}.o .strip div{padding-top:6px}
.o .facts{margin:12px 18px 0;gap:10px}.o .fc{border-top-width:7px;padding:8px 12px 1px 10px;border-radius:16px}.o .fc img{height:50px}.o .fc small{font-size:24px}
.rows.duo{display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:max-content;align-content:space-evenly;gap:10px;margin:12px 18px 12px}.rows.duo .row{border-radius:16px}.rows.duo .row.wide{grid-column:1/3}
.rows.duo .ic{width:82px;border-radius:16px 0 0 16px}.rows.duo .ic img{width:58px;height:58px}.rows.duo .tx{padding:11px 12px 3px 13px;line-height:1.2}.rows.duo .hot{white-space:normal;font-size:1.04em}
.o .ft{height:74px}
.p.k .hd{margin-top:22px}.p.k .hd.block{padding:30px 30px 16px}.p.k .hd.box{padding:22px 20px 8px}
/* owner 29 Dec: more designs. full = the picture fills the page */
.ph.full::after{background:linear-gradient(#000a,#0000 17%%,#0000 32%%,#000a 52%%,#000d 74%%,#000e)}.p.fu::before{display:none}
.p.fu .hd.plain .l{color:#fff;text-shadow:0 4px 14px #000}.p.fu .hd.plain .l.y{color:#FFE100}
/* under = the headline first, the picture below it */
.h1{position:relative;z-index:3;margin:26px 26px 0;display:flex;align-items:flex-start;justify-content:space-between;flex:none}.h1 .lg img{height:96px;width:96px}
.shot{position:relative;z-index:2;flex:none;margin:20px 28px 0;border-radius:30px;overflow:hidden;box-shadow:0 0 0 7px #fff,0 10px 22px #0005}.shot img.pic{width:100%%;height:100%%;object-fit:cover;object-position:50%% var(--oy,38%%);display:block}
.shot .scene,.cut .scene{position:absolute;left:50%%!important;bottom:0;transform:translateX(-50%%)}.shot .scene{bottom:-90px}.band .scene{position:absolute;left:50%%;bottom:-100px;transform:translateX(-50%%)}.shot .ai,.sp .ai,.ci+.ai{position:absolute;z-index:3;left:18px;bottom:16px;margin:0}.shot .pl{position:absolute;right:16px;bottom:16px;margin:0}
/* split = picture on the left, the number or the sign of the news on the right */
.sp{position:absolute;left:0;top:0;width:1080px;background:radial-gradient(circle at 76%% 46%%,#ffffff40,#0000 40%%),linear-gradient(150deg,var(--c1),var(--c1d));overflow:hidden}
.sp .ph.cut{width:640px;height:100%%;clip-path:polygon(0 0,100%% 0,80%% 100%%,0 100%%)}.sp .ph.cut::after{background:linear-gradient(#0009,#0000 30%%,#0000)}.sp .ln{position:absolute;left:0;top:0;width:662px;height:100%%;background:var(--c2);clip-path:polygon(0 0,100%% 0,80%% 100%%,0 100%%)}
.pn{position:absolute;z-index:2;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:var(--t1);line-height:1.05;font-weight:800}
.pn b{font-size:150px;white-space:nowrap;color:var(--ty)}.pn i{font-style:normal;font-size:70px;white-space:nowrap;color:var(--ty)}.pn u{text-decoration:none;font-size:40px;white-space:nowrap}.pn img{filter:drop-shadow(0 10px 12px #0006)}
/* circle = a round picture on the right, the sign of the news beside it */
.ci{position:absolute;z-index:1;border-radius:50%%;padding:13px;background:linear-gradient(#FFE27A,#FFB700);box-shadow:0 0 0 8px #fff,0 14px 30px #0008}.ci .in{border-radius:50%%;overflow:hidden;width:100%%;height:100%%;position:relative}.ci .in img.pic{width:100%%;height:100%%;object-fit:cover;object-position:50%% var(--oy,38%%);display:block}
.rays.s{background:repeating-conic-gradient(from 0deg at 70%% 55%%,var(--ray) 0 6deg,#0000 6deg 12deg),linear-gradient(150deg,var(--c1),var(--c1d))}
/* headlines: solid = one band over the full width, plain = big letters like a magazine */
.hd.solid{margin:0;padding:24px 30px 8px;background:linear-gradient(100deg,var(--c1),var(--c1d));border-top:10px solid var(--c2);border-bottom:10px solid var(--c2);box-shadow:0 10px 20px #0005}.hd.solid .l{color:var(--t1)}.hd.solid .l.y{color:var(--ty)}
.hd.plain{margin:20px 34px 0;text-align:left;border-left:16px solid var(--c1);padding-left:26px}.hd.plain .l{margin:0;color:var(--pl);line-height:1.16}.hd.plain .l.y{color:var(--ph)}.p.k .hd.solid{padding:18px 30px 4px;border-width:8px}
.p.k .band+.hd.plain{margin-top:80px}.hd.block .l.y>.br{left:-26px;top:-5px;width:calc(100%% + 52px);height:calc(100%% + 10px)}
.sub.flat{transform:none;background:var(--c2);color:var(--t2);border-radius:14px;padding:13px 30px 3px;margin-top:16px;box-shadow:0 5px 12px #0004}.sub.flat .hot{color:inherit}.hd.plain+.sub.flat{align-self:flex-start;margin-left:34px}
/* points: rule = lines like a newspaper, zig = left and right in turn, fill = coloured, glass = on the picture */
.rows.rule{gap:0;margin:16px 38px 12px}.rows.rule .row,.rows.rule .row.alt{background:none;box-shadow:none;border-radius:0;border-bottom:3px solid var(--rl);align-items:center}.rows.rule .row:last-child{border-bottom:0}.rows.rule .ic{background:none;width:92px}.rows.rule .ic img{width:80px;height:80px}
.rows.rule .tx{padding:16px 6px 7px 16px}.inv .rows.rule .tx{color:#fff}.inv .rows.rule .hot{color:var(--c1)}
.rows.zig .row{margin-right:46px}.rows.zig .row.alt{flex-direction:row-reverse;margin-right:0;margin-left:46px}.rows.zig .alt .ic{border-radius:0 22px 22px 0}
.rows.fill .row,.rows.fill .row.alt{background:linear-gradient(95deg,var(--g1),var(--g2));align-items:center}.rows.fill .tx{color:#fff}.rows.fill .hot{color:#FFE100}.rows.fill .ic,.rows.fill .alt .ic{background:#fff;border-radius:50%%;width:96px;height:96px;margin:9px 0 9px 14px}.rows.fill .ic img{width:70px;height:70px;filter:none}.inv .rows.fill .row{box-shadow:0 0 0 3px #ffffff66,0 5px 13px #0005}
.rows.glass .row,.rows.glass .row.alt{background:#0009;border-left:10px solid var(--fy);border-radius:14px;box-shadow:none;align-items:center}.rows.glass .tx{color:#fff}.rows.glass .hot{color:#FFE100}.rows.glass .ic{background:none;width:100px}.rows.glass .ic img{width:74px;height:74px}
"""

# measures every page in the browser: letters get smaller until all fits; a page that would need too small letters is refused. The sticker never covers the headline
FIT = """()=>{const bad=[];for(const p of document.querySelectorAll('.p')){const first=p.dataset.k=='0';
for(const l of p.querySelectorAll('.hd .l')){const max=l.closest('.box')?900:l.closest('.block')?930:l.closest('.plain')?960:985;let f=parseFloat(getComputedStyle(l).fontSize);while(l.offsetWidth>max&&f>30){f-=1;l.style.fontSize=f+'px'}if(l.offsetWidth>1010)bad.push('headline too wide')}
for(const [q,max] of [['.sub span',860],['.pl b',760],['.meta .s',330],['.nm',560],['.pn.r b',380],['.pn.r i',370],['.pn.r u',360],['.pn.c b',400],['.pn.c i',380],['.pn.c u',370]])for(const s of p.querySelectorAll(q)){let f=parseFloat(getComputedStyle(s).fontSize);while(s.offsetWidth>max&&f>20){f-=1;s.style.fontSize=f+'px'}}
for(const b of p.querySelectorAll('.burst b,.burst i,.burst u')){let f=parseFloat(getComputedStyle(b).fontSize);while(b.offsetWidth>204&&f>18){f-=1;b.style.fontSize=f+'px'}}
/* every line of the sticker stays inside its round dashed line, the last one too; a label that would make the number small is left out */
for(const q of p.querySelectorAll('.burst>div')){const fs=e=>parseFloat(getComputedStyle(e).fontSize),top=q.children[0];for(let k=0;k<240;k++){let hit=0;for(const b of [...q.children]){const f=fs(b),a=q.offsetTop+b.offsetTop-134,e=a+b.offsetHeight,d=Math.max(Math.abs(a+f*.24),Math.abs(e-f*.24));if(b.offsetWidth<=2*Math.sqrt(Math.max(0,9216-d*d)))continue;
if(f>22){b.style.fontSize=(f-1)+'px';hit=1}else if(b!==top&&fs(top)>64){top.style.fontSize=(fs(top)-1)+'px';hit=1}else if(b.tagName=='U'){b.remove();for(const x of q.children)x.style.fontSize='';hit=1;break}}if(!hit)break}}
const bu=p.querySelector('.burst');if(bu){const box=e=>{const b=e.getBoundingClientRect(),o=p.getBoundingClientRect();return [b.left-o.left,b.top-o.top,b.right-o.left,b.bottom-o.top]};
const ls=[...p.querySelectorAll('.hd .l,.pl')].map(box);let ok=false;for(const w of [268,236,206,180]){bu.style.width=bu.style.height='268px';bu.style.transform=`rotate(9deg) scale(${w/268})`;bu.style.transformOrigin='100% 0';
for(let y=460;y>=206;y-=8){bu.style.top=y+'px';const b=box(bu);if(!ls.some(l=>b[0]<l[2]+4&&b[2]>l[0]-4&&b[1]<l[3]&&b[3]>l[1]+10)){ok=true;break}}if(ok)break}
if(!ok)bu.style.display='none'}
const fc=p.querySelector('.facts');if(fc){let k=37;while((fc.scrollWidth>fc.clientWidth+1||[...fc.querySelectorAll('b')].some(b=>b.offsetHeight>96))&&k>28){k-=1;fc.querySelectorAll('b').forEach(b=>b.style.fontSize=k+'px')}if(fc.scrollWidth>fc.clientWidth+1||[...fc.querySelectorAll('b')].some(b=>b.offsetHeight>110))bad.push('facts too long')}
const r=p.querySelector('.rows'),duo=r.classList.contains('duo'),grid=duo||r.classList.contains('grid'),gap=duo?10:16;
const used=()=>{if(grid){let h=0,c=[...r.children],i=0;while(i<c.length){if(c[i].classList.contains('wide')||i+1>=c.length||c[i+1].classList.contains('wide')){h+=c[i].offsetHeight;i++}else{h+=Math.max(c[i].offsetHeight,c[i+1].offsetHeight);i+=2}h+=gap}return h-gap}return [...r.children].reduce((a,c)=>a+c.offsetHeight,0)+12*(r.children.length-1)};
const over=()=>used()>r.clientHeight+1||[...r.querySelectorAll('.tx')].some(t=>t.scrollWidth>t.clientWidth+1);
/* two columns: at every letter size the boxes are measured half and full width, and the order-keeping mix that needs the least height is taken */
const mix=()=>{if(!duo)return;const c=[...r.children],hs=w=>{c.forEach(x=>x.classList.toggle('wide',w));return c.map(x=>x.querySelector('.tx').scrollWidth>x.querySelector('.tx').clientWidth+1?9999:x.offsetHeight)},F=hs(true),A=hs(false),B=[[0,[]]];
for(let i=1;i<=c.length;i++){let b=[B[i-1][0]+F[i-1]+gap,[...B[i-1][1],1]];if(i>1){const v=B[i-2][0]+Math.max(A[i-2],A[i-1])+gap;if(v<=b[0])b=[v,[...B[i-2][1],0,0]]}B.push(b)}
B[c.length][1].forEach((w,i)=>c[i].classList.toggle('wide',!!w))};
let f=duo?46:first?52:54;p.style.setProperty('--fs',f+'px');mix();while(over()&&f>24){f-=1;p.style.setProperty('--fs',f+'px');mix()}
if([...r.querySelectorAll('.row')].some(x=>{const a=x.getBoundingClientRect(),z=r.getBoundingClientRect(),t=(x.querySelector('.tx')||x).firstElementChild.getBoundingClientRect();return t.top<a.top-1||t.bottom>a.bottom+1||a.top<z.top-14||a.bottom>z.bottom+14}))bad.push('text cut off');
const need=+p.dataset.need;if(over()||f<need)bad.push('text too small: '+f);p.dataset.fs=f;p.dataset.free=r.clientHeight-used();
const hero=p.querySelector('.hero'),hd=p.querySelector('.hd');if(hero&&hd&&hd.offsetTop+hd.offsetHeight>1000)bad.push('headline too low')}
return bad}"""


def _duo(c, points, t):
    """the points in two columns, each with its picture; which ones take the full width is measured in the page (FIT)"""
    used, rows = set(c.setdefault("_used", [])), ""
    for i, p in enumerate(points):
        ic = t["icon_of"](p, used)
        used.add(ic)
        rows += f'<div class="row{" alt" if i % 2 else ""}"><div class="ic"><img src="{t["icon"](ic)}"></div><div class="tx"><div>{t["hot"](p)}</div></div></div>'
    c["_used"], c["_no"] = list(used), c.get("_no", 0) + len(points)
    return f'<div class="rows duo">{rows}</div>'


def _vars(sc):
    b1, b2, c1, t1, c2, t2, i1, i2, h, alt, f1, f2, ft = SCHEMES[sc]
    inv = sc in DEEP
    on = (h if h != c1 else K) if _light(c1) else (c2 if _light(c2) else "#FFE100")      # the bright line on the headline colour
    g1, g2 = (i1, i2) if not _light(i1) else (R, RD)      # a coloured row carries white letters
    own = sc in OWN or sc == "navy"
    return (f"--b1:{b1};--b2:{b2};--c1:{c1};--c1d:{_shade(c1, .84 if _light(c1) else .66)};--t1:{t1};--c2:{c2};--t2:{t2};--i1:{i1};--i2:{i2};--h:{h};--alt:{alt};--f1:{f1};--f2:{f2};--ft:{ft};--g1:{g1};--g2:{g2};"
            f"--dot:{'#FFFFFF14' if sc == 'navy' else '#FFD23355' if inv else '#D7191F33' if own else h + '33'};--ln:{'#FFD233' if inv else h if not own else R};--nt:{t1};"
            f"--h1:{(RD if sc != 'yellow' else K) if own else _shade(h, .6)};--h2:{(R if sc != 'yellow' else '#4A3414') if own else h};--ray:#ffffff14;--ty:{'#C4121A' if sc == 'dark' else on};"
            f"--pl:{'#FFFFFF' if inv or sc == 'navy' else K if _light(c1) or sc == 'red' else c1};--ph:{'#FFE100' if sc == 'navy' else c1 if inv else h if h != c1 else '#C4121A'};--rl:{'#ffffff55' if inv else '#00000026'};--fy:{c2 if _light(c2) and c2 != W_ else '#FFD233'}")


def one_page(c, points, hero, need, t):
    """a simple news on ONE page (owner 29 Dec, after his own sample): picture strip, headline banner, the second fact, date / time / phone, every point in two columns"""
    n, draft = c["n"], c.get("draft")
    sc = (c.get("design") or ("", "", "", pick(ONE_PAGE, n)))[3]
    label, handle = PAGES.get(c["page"], PAGES["trichy"])
    var = _vars(sc)
    lines = t["split_head"](c["head"], 27)
    has = [bool(re.search(r"\d", x)) for x in lines]
    hot = has.index(True) if any(has) and not all(has) else (1 if len(lines) > 1 else 0)
    size = round({1: 92, 2: 88, 3: 74, 4: 60}.get(len(lines), 56) * c.get("headsize", 1))
    hd = '<div class="hd"><div class="jag"></div>' + "".join(f'<div class="l{" y" if i == hot else ""}" style="font-size:{size + (6 if i == hot else 0)}px"><span>{html.escape(x)}</span></div>' for i, x in enumerate(lines)) + "</div>"
    pic = f'<img class="pic" src="{c["pic"]}">' if c.get("pic") and not draft else ("" if draft else t["scene"](c["scene"], n))
    top = (f'<div class="bar1"><img class="g" src="{t["logo"](c["page"])}"><div class="pl"><img src="{t["icon"]("pin")}"><b>{html.escape(c.get("place") or label)}</b></div>' + (f'<div class="d">{html.escape(c["date"])}</div>' if c.get("date") else "") + "</div>")
    tags = (f'<span>செய்தி: {html.escape(c["paper"])}</span>' if c.get("paper") else "") + ("<span>AI Illustration</span>" if c.get("ai") else "")
    sub = f'<div class="strip"><img src="{t["icon"]("mega")}"><div>{t["hot"](c["sub"])}</div></div>' if c.get("sub") else ""
    facts = _facts(c["facts"], t["icon"]) if c.get("facts") else ""
    return (f'<div class="p o{" inv" if sc in DEEP else ""}" data-k="0" data-need="{need}" style="{var}"><div class="hero"><div class="ph" style="height:{hero}px;--oy:{c.get("oy", 38)}%">{pic}</div></div>{top}'
            + (f'<div class="tag">{tags}</div>' if tags else "") + f'<div style="height:{hero - 34}px;flex:none"></div>{hd}{sub}{facts}{_duo(c, points, t)}'
            f'<div class="ft">{FOLLOW.get(c["page"], "உள்ளூர் செய்திகளுக்கு")} <span>@{handle}</span> Follow செய்யுங்கள்</div></div>')


def _facts(facts, icon):
    return '<div class="facts">' + "".join(f'<div class="fc"><img src="{icon(i)}"><div><small>{html.escape(a)}</small><b>{html.escape(v)}</b></div></div>' for i, a, v in facts) + "</div>"


def page_html(c, points, k, total, hero, need, t):
    """one page. c = newsposter.content(); hero = height of the picture on page 1; t = helpers of newsposter (icon, icon_of, hot, split_head, scene, logo)"""
    n, lay, draft = c["n"], c["layout"], c.get("draft")
    paint, line_, scene_ = (_paint, stroke, t["scene"]) if not draft else ((lambda *a: ""), (lambda *a: ""), (lambda *a: ""))      # draft: only measured
    fr, hs, st, sc = c.get("design") or designs(lay, c["scene"], n, c["points"])[0]
    if st == "grid" and (total == 1 or len(points) < 4 or max(map(len, points)) > 80):
        st = "card"
    if st == "glass" and k:      # the pages behind a full picture: the same dark rows on the colour of the news
        st = "fill"
    b1, c1, c2, inv = SCHEMES[sc][0], SCHEMES[sc][2], SCHEMES[sc][4], sc in DEEP
    label, handle = PAGES.get(c["page"], PAGES["trichy"])
    var = _vars(sc)
    lines = t["split_head"](c["head"], 25 if k == 0 else 42)
    has = [bool(re.search(r"\d", x)) for x in lines]
    hot = has.index(True) if any(has) and not all(has) else (1 if len(lines) > 1 else 0)
    if k:
        hs = "block" if hs in ("strokes", "block") else hs
        size = {2: 62, 3: 54, 4: 48}.get(len(lines), 62)
    else:
        size = round({2: 112, 3: 96, 4: 80}.get(len(lines), 104) * c.get("headsize", 1))
    out = ""
    for i, x in enumerate(lines):
        y = i == hot
        bg = ""
        if hs == "strokes":
            bg = paint(c2 if y else c1, n + i * 7 + 3, 940, 118)
        elif hs == "block" and y:
            bg = paint(c2, n + i * 7 + 5, 940, 112)
        out += f'<div class="l{" y" if y else ""}" style="font-size:{size + (6 if y and not k else 0)}px">{bg}<span>{html.escape(x)}</span></div>'
    quote = f'<div class="q"><img src="{t["icon"]("mega")}"></div>' if hs == "box" and k == 0 else ""
    hd = f'<div class="hd {hs}">{paint(c1, n + 2, 1040, 330) if hs == "block" else ""}{quote}{out}</div>'
    used, rows = set(c.setdefault("_used", [])), ""
    first_no = c.get("_no", 0)
    short = [i for i, p in enumerate(points)]
    for i, p in enumerate(points):
        ic = t["icon_of"](p, used)
        used.add(ic)
        wide = " wide" if st == "grid" and i == len(short) - 1 and len(points) % 2 else ""
        lead = f'<div class="no">{first_no + i + 1}</div>' if st == "num" else f'<div class="ic"><img src="{t["icon"](ic)}"></div>'
        rows += f'<div class="row{" alt" if i % 2 else ""}{wide}">{lead}<div class="tx"><div>{t["hot"](p)}</div></div></div>'
    c["_used"], c["_no"] = list(used), first_no + len(points)
    more = '<div class="more"><em>அடுத்த பக்கம்</em> – முழு விவரம் ➜</div>' if k + 1 < total else ('<div class="more"><em>Share</em> பண்ணுங்க – தேவைப்படுவோருக்கு உதவும்</div>' if lay in HELPFUL else "")
    foot = f'<div class="ft">{FOLLOW.get(c["page"], "உள்ளூர் செய்திகளுக்கு")} <span>@{handle}</span> Follow செய்யுங்கள்</div>'
    hz = '<div class="hz"></div>' if lay == "notice" else ""
    cls = f'p{" inv" if inv else ""}{" k" if k else ""}{" fu" if fr == "full" and not k else ""}'
    name = f'<div class="nm">{html.escape(label)} <b>360</b></div>'
    if k:
        top = f'<div class="h2"><img class="g" src="{t["logo"](c["page"])}">{name}<div class="pg">{k + 1} / {total}</div></div>'
        strip = f'<img class="pic" src="{c["pic"]}">' if c.get("pic") else scene_(c["scene"], n)
        band = f'<div class="band" style="--oy:{c.get("oy_band", c.get("oy", 38))}%">{strip}</div>' if k in c.get("band", ()) else ""
        return f'<div class="{cls}" data-k="{k}" data-need="{need}" style="{var}">{top}{band}{hd}{hz}<div class="rows {st}">{rows}</div>{more}{foot}</div>'
    oy = c.get("oy", 38)
    pic = f'<img class="pic" src="{c["pic"]}">' if c.get("pic") and not draft else scene_(c["scene"], n)
    ai = '<span class="ai">AI Illustration</span>' if c.get("ai") else ""
    own_ai = fr in ("under", "split")      # the mark stands on the picture itself
    meta = (f'<span class="d">{html.escape(c["date"])}</span>' if c.get("date") else "") + (f'<span class="s">செய்தி: {html.escape(c["paper"])}</span>' if c.get("paper") else "")
    place = f'<div class="pl"><img src="{t["icon"]("pin")}"><b>{html.escape(c["place"])}</b></div>' if c.get("place") else ""
    top = (f'<div class="{"h1" if fr == "under" else "top"}"><div>{name}<div class="meta">{meta}</div></div><div class="lg"><img src="{t["logo"](c["page"])}">' + (f"<br>{ai}" if ai and not own_ai else "") + "</div></div>")
    if hs in ("solid", "plain"):
        sub = f'<div class="sub flat"><span>{t["hot"](c["sub"])}</span></div>' if c.get("sub") else ""
    else:
        sub = f'<div class="sub">{paint(W_ if sc != "white" else Y, n + 9, 800, 84)}<span>{t["hot"](c["sub"])}</span></div>' if c.get("sub") else ""
    facts = _facts(c["facts"], t["icon"]) if c.get("facts") else ""
    tail = f'{hz}{sub}{facts}<div class="rows {st}">{rows}</div>{more}{foot}</div>'
    start = f'<div class="{cls}" data-k="0" data-need="{need}" style="{var}">'
    if fr == "under":      # headline, picture, points
        high = max(250, hero - (250 if c.get("sub") or c.get("facts") else 190))
        return f'{start}{top}{hd}<div class="shot" style="height:{high}px;--oy:{oy}%">{pic}{ai}{place}</div>{tail}'

    def sign(side, box):
        """the number of the news, else the picture sign of its subject"""
        if c.get("badge"):
            v, l = c["badge"]
            m = re.match(r"^((?:ரூ\.?|₹)?\s?\d[\d,.\-–]*(?:%|(?:ஆம்|ம்|ஆவது|வது)(?=\s|$))?)\s*(.*)$", v)
            a, u = (m.group(1).strip(), m.group(2).strip()) if m else (v, "")
            return f'<div class="pn {side}" style="{box}"><b>{html.escape(a)}</b>' + (f"<i>{html.escape(u)}</i>" if u else "") + (f"<u>{html.escape(l)}</u>" if l else "") + "</div>"
        return f'<div class="pn {side}" style="{box}"><img src="{t["icon"](t["sign_of"](c["scene"], c["head"]))}" style="height:{250 if hero > 560 else 200}px"></div>'
    badge = ""
    if fr == "full":
        art = f'<div class="ph full" style="height:1440px;--oy:{oy}%">{pic}</div>'
        badge = burst(c["badge"][0], c["badge"][1], n, True) if c.get("badge") else ""
    elif fr == "split":
        art = f'<div class="sp" style="height:{hero - 60}px;--oy:{oy}%"><div class="ln"></div><div class="ph cut">{pic}</div>{sign("r", f"left:646px;right:14px;top:140px;height:{hero - 290}px")}</div>'
        top += (f'<div style="position:absolute;z-index:4;left:26px;top:{hero - 190}px">{ai}</div>' if ai else "")
    elif fr == "circle":
        d = hero - 158
        art = f'<div class="rays s" style="height:{hero - 40}px"></div><div class="ci" style="top:128px;right:{150 if ai else 60}px;width:{d}px;height:{d}px;--oy:{oy}%"><div class="in">{pic}</div></div>{sign("c", f"left:16px;width:{1080 - d - (190 if ai else 100)}px;top:210px;height:{hero - 380}px")}'
    elif fr == "paint":
        art = f'<div class="ph" style="height:{hero}px;--oy:{oy}%">{pic}</div><div class="edge" style="top:{hero - 66}px">{line_(c2, c2, n + 21, 1200, 70)}</div><div class="edge" style="top:{hero - 30}px">{line_(b1, b1, n + 22, 1200, 104)}</div>'
    elif fr == "slant":
        art = f'<div class="ph slant" style="height:{hero}px;--oy:{oy}%">{pic}</div><div class="bar" style="top:{hero - 122}px"><i style="background:{c2}"></i></div><div class="bar" style="top:{hero - 104}px"><i style="background:{c1}"></i></div>'
    elif fr == "frame":
        art = f'<div class="ph blur" style="height:{hero}px;--oy:{oy}%">{pic}</div><div class="fr{" r" if n % 2 else ""}" style="top:176px;width:760px;height:{hero - 176}px;--oy:{oy}%"><div class="in">{pic}</div></div>'
    else:
        art = f'<div class="rays" style="height:{hero}px"></div><div class="ar" style="top:122px;width:660px;height:{hero - 122}px;--oy:{oy}%"><div class="in">{pic}</div></div>'
    if hs == "box":
        place = place.replace('class="pl"', 'class="pl" style="margin-bottom:62px"')
    elif hs == "solid":
        place = place.replace('class="pl"', 'class="pl" style="margin-bottom:12px"')
    if fr in ("paint", "slant") and c.get("badge"):
        badge = burst(c["badge"][0], c["badge"][1], n, inv)
    lift = {"paint": 150, "slant": 170, "frame": 96, "arch": 118, "full": 150, "split": 128, "circle": 96}[fr]
    return f'{start}<div class="hero">{art}</div>{top}{badge}<div style="height:{hero - lift}px;flex:none"></div>{place}{hd}{tail}'
