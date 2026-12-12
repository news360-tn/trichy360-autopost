"""owner 12 Dec: premium TV-news look for news reels - red, yellow, black and white only; one news per reel (no ticker of other news).
A full page like design360 (not a layer): the voice, timing and length stay exactly as in reel4.py; only the screen changes.

1080x1920, every part inside y 285-1635 (free on Instagram, Facebook and YouTube Shorts, and inside the 4:5 feed):
  header y 250: red slanted page badge "திருச்சி 360" + yellow "செய்திகள்" + round logo (right); black date chip under it;
                a thin yellow line under the header grows with the reel (progress)
  photo:        full screen, slow push-in, a red/yellow TV stinger wipe when the picture changes
  y 1000:       tag row - red "முக்கிய செய்தி" (serious news only: death, murder, badly hurt) + yellow location tag
  y 1072:       lower-third headline - white box, black bold text, red bar on the left (2 lines; steps down only when it does not fit)
  y 1290:       red fact bar, white text - the key fact of the sentence being spoken (wipes in when it changes)
  y 1406:       subtitles - the spoken words, white, the word being spoken in yellow (2 lines at most, cut by measurement)
  y 1580:       "Source: paper"
  opening:      0-0.6 s a red + yellow wipe across the screen, the headline box slides in (the cover frame at 0.9 s is complete)
  end card:     from end_t - black with red / yellow stripes, the logo, page name, yellow FOLLOW button, the closing words
poster/config.json "reel_look": "tv" (or REEL_LOOK=tv) switches it on; any other value keeps the current look.
  page(spec, shots, sents, caps, end_t, total, page, outro, ai=False) -> html with window.renderAt(t), window.fitAll(), window.DUR"""
import html as _h
import json
import os
import re
import sys
from pathlib import Path

E = _h.escape
HERE = Path(__file__).resolve().parent
_TA = "஀-௿"
SERIOUS = re.compile(rf"உயிரிழ|உயிர்\s*இழ|பலியா|பலி(?![{_TA}])|இறந்த|இறப்பு|சடல|படுகாய|கொலை(?!\s*(?:மிரட்ட|முயற்சி|வெறி))")

CSS = """
:root{--r:#E10600;--rd:#A30400;--y:#FFD000;--k:#0A0A0A;--w:#FFFFFF}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:#000}
body{font-family:'NST',sans-serif;color:#fff;position:relative}
.pic{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;opacity:0;will-change:transform,opacity}
#tshade{position:absolute;left:0;top:0;width:1080px;height:560px;z-index:5;background:linear-gradient(180deg,rgba(0,0,0,.78) 0%,rgba(0,0,0,.45) 55%,rgba(0,0,0,0) 100%)}
#bshade{position:absolute;left:0;top:940px;width:1080px;height:980px;z-index:5;background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,.55) 24%,rgba(0,0,0,.86) 52%,#000 74%)}
#hdr{position:absolute;left:56px;top:250px;height:84px;display:flex;align-items:stretch;z-index:20}
#brand{background:var(--r);transform:skewX(-14deg);padding:0 34px;display:flex;align-items:center;box-shadow:0 6px 22px rgba(0,0,0,.5)}
#brand span{transform:skewX(14deg);font:800 44px/1 'NST';color:var(--w);white-space:nowrap;letter-spacing:.5px}
#brand2{background:var(--y);transform:skewX(-14deg);padding:0 26px;margin-left:-2px;display:flex;align-items:center}
#brand2 span{transform:skewX(14deg);font:800 30px/1 'NST';color:var(--k);white-space:nowrap}
#plogo{position:absolute;left:916px;top:244px;width:104px;height:104px;border-radius:50%;background:#000;border:5px solid var(--w);
 box-shadow:0 0 0 5px var(--r),0 6px 22px rgba(0,0,0,.6);overflow:hidden;z-index:20}
#plogo img{width:100%;height:100%;object-fit:cover;display:block}
#chip{position:absolute;left:56px;top:352px;height:50px;padding:0 20px 0 16px;background:rgba(0,0,0,.82);border-left:6px solid var(--y);
 display:flex;align-items:center;gap:14px;font:700 26px/1 'NST';color:var(--w);white-space:nowrap;z-index:20}
#chip i{width:14px;height:14px;border-radius:50%;background:var(--r);display:block;box-shadow:0 0 10px var(--r)}
#aitag{position:absolute;right:56px;top:372px;padding:6px 12px;background:rgba(0,0,0,.7);border:1px solid rgba(255,255,255,.5);
 font:600 18px/1 'NST';color:#fff;z-index:20}
#intro{position:absolute;left:0;top:985px;width:1080px;height:700px;z-index:24;display:none;flex-direction:column;justify-content:center;
 padding:0 60px;background:linear-gradient(180deg,#0B0B0B 0%,#050505 100%)}
#ihl{font:800 104px/1.16 'NST';color:var(--w);text-shadow:0 4px 18px rgba(0,0,0,.6)}
#ihl2{margin-top:30px;align-self:flex-start;background:var(--y);color:var(--k);font:800 56px/1.2 'NST';padding:10px 26px}
#prog{position:absolute;left:0;top:230px;height:6px;width:0;background:var(--y);z-index:21;box-shadow:0 0 10px rgba(255,208,0,.8)}
#tags{position:absolute;left:56px;top:1000px;height:60px;display:flex;gap:0;z-index:20}
#brk{background:var(--r);color:var(--w);font:800 30px/60px 'NST';padding:0 22px;white-space:nowrap;display:flex;align-items:center;gap:12px}
#brk i{width:14px;height:14px;background:var(--w);border-radius:50%;display:block}
#loc{background:var(--y);color:var(--k);font:800 30px/60px 'NST';padding:0 22px;white-space:nowrap;display:flex;align-items:center;gap:10px}
#loc svg{width:24px;height:24px;fill:var(--k)}
#hlbox{position:absolute;left:56px;top:1072px;width:968px;background:var(--w);z-index:20;padding:20px 28px 22px 44px;box-shadow:0 10px 30px rgba(0,0,0,.55)}
#hlbox:before{content:'';position:absolute;left:0;top:0;bottom:0;width:18px;background:var(--r)}
#hlbox:after{content:'';position:absolute;left:18px;right:0;bottom:0;height:6px;background:var(--y);transform-origin:0 50%;transform:scaleX(var(--u,0))}
#hl{font-weight:800;font-size:62px;line-height:1.22;color:var(--k)}
#fact{position:absolute;left:56px;top:1290px;width:968px;min-height:88px;background:var(--r);z-index:20;display:flex;align-items:center;
 padding:12px 26px 12px 88px;box-shadow:0 8px 24px rgba(0,0,0,.5)}
#fact b{position:absolute;left:0;top:0;bottom:0;width:66px;background:var(--y);display:flex;align-items:center;justify-content:center}
#fact b:after{content:'';border-left:22px solid var(--k);border-top:15px solid transparent;border-bottom:15px solid transparent;margin-left:6px}
#ft{display:block;width:854px;font-weight:800;font-size:36px;line-height:1.22;color:var(--w)}
#sub{position:absolute;left:56px;top:1406px;width:968px;font:700 40px/56px 'NST';color:var(--w);z-index:20;text-shadow:0 2px 8px #000,0 0 2px #000}
#sub .on{color:var(--y)}
#sub span,.nb{white-space:nowrap}      /* '59-ஆக' never breaks at its hyphen */
#foot{position:absolute;left:56px;top:1580px;width:968px;font:600 24px/30px 'NST';color:rgba(255,255,255,.82);white-space:nowrap;z-index:20;
 display:flex;align-items:center;gap:12px}
#foot i{width:10px;height:30px;background:var(--y);display:block}
#meas{position:absolute;left:-5000px;top:0;width:968px;font:700 40px/56px 'NST';visibility:hidden}
#wipe{position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:60;pointer-events:none;overflow:hidden}
#wipe div{position:absolute;top:-200px;height:2400px;transform:skewX(-18deg)}
#w1{width:900px;background:var(--r)} #w2{width:120px;background:var(--y)} #w3{width:60px;background:var(--w)}
#flash{position:absolute;inset:0;background:#fff;opacity:0;z-index:40;pointer-events:none}
#end{position:absolute;inset:0;z-index:50;background:#000;opacity:0;overflow:hidden}
#end .st{position:absolute;top:-300px;height:2600px;transform:skewX(-18deg)}
#e1{left:-260px;width:340px;background:var(--r)} #e2{left:110px;width:60px;background:var(--y)}
#e3{left:930px;width:60px;background:var(--y)} #e4{left:1020px;width:340px;background:var(--r)}
#epanel{position:absolute;left:0;top:960px;width:1080px;height:560px;background:#000;border-top:8px solid var(--r);border-bottom:8px solid var(--y);z-index:1}
#ename,#etag,#esay{z-index:2}
#elogo{z-index:2;position:absolute;left:340px;top:500px;width:400px;height:400px;border-radius:50%;overflow:hidden;border:10px solid var(--w);
 box-shadow:0 0 0 12px var(--r),0 0 60px rgba(225,6,0,.6)}
#elogo img{width:100%;height:100%;object-fit:cover;display:block}
#ename{position:absolute;left:0;top:1000px;width:1080px;text-align:center;font:800 76px/1.1 'NST';color:var(--w)}
#etag{position:absolute;left:0;top:1100px;width:1080px;text-align:center;font:600 34px/1.2 'NST';color:var(--y)}
#efol{position:absolute;left:200px;top:1200px;width:680px;height:100px;background:var(--y);color:var(--k);font:800 42px/100px 'NST';text-align:center;white-space:nowrap;z-index:2;
 transform:skewX(-12deg)}
#efol span{display:block;transform:skewX(12deg)}
#esay{position:absolute;left:90px;top:1340px;z-index:2;width:900px;text-align:center;font:700 38px/54px 'NST';color:var(--w)}
"""

# owner 12 Dec: templates the owner designs (reel/assets/tv/<name>.png, 1080x1920, the picture window cut to transparent). The news picture sits
# BELOW the template and shows through the window; text sits above both. All four templates share one layout (window x 29-1050 y 255-920,
# white headline shape y 959-1194, body y 1215-1560, handle bar y 1780+). A new template with another layout = its own CSS string here.
def layout_css(wt, wb, st, sb, open_bottom=False, full_top=False):
    """the CSS of a template from its own measurements: picture window top / bottom (wt, wb) and white headline shape top / bottom
    (st, sb), in px of the 1080x1920 canvas. The window is x 29-1050 and the body (fact bar, subtitles, source) runs below the shape."""
    return f"""
#tshade,#bshade{{display:none}}
#win{{position:absolute;left:22px;top:{wt - 7}px;width:1036px;height:{wb - wt + 15}px;overflow:hidden;z-index:1;background:#000}}
#win .pic{{width:100%;height:100%;object-position:50% 36%}}      /* faces and tower tops sit in the upper middle of AI pictures */
#tpl{{position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:2}}
#hdr{{left:44px;top:{wt - 129}px;height:76px}}
#brand span{{font-size:46px}} #brand2 span{{font-size:31px}}
#plogo{{left:924px;top:{wt - 155}px;width:120px;height:120px}}
#chip{{left:60px;top:{wt + 21}px;height:54px;font-size:30px;z-index:21}}
#aitag{{right:60px;top:{wt + 25}px;font-size:23px;padding:7px 14px;z-index:21}}
#tags{{left:58px;top:{wb - 76}px;height:66px;z-index:21}}
#brk,#loc{{line-height:66px;font-size:36px}}
#loc svg{{width:29px;height:29px}}
#hlbox{{left:166px;top:{st + 7}px;width:790px;height:{sb - st - 15}px;background:transparent;box-shadow:none;padding:0;display:flex;align-items:center;z-index:20}}
#hlbox:before,#hlbox:after{{display:none}}
#hl{{font-size:72px;line-height:1.14;color:#0A0A0A;width:100%}}
#prog{{top:{sb + 8}px;height:6px;z-index:21}}
#prog{{display:none}}      /* owner 12 Dec: no moving time line */
#fact{{top:{sb + 32}px;min-height:104px;background:var(--y);box-shadow:0 6px 20px rgba(0,0,0,.45)}}
#fact b{{width:72px;background:var(--k)}} #fact b:after{{border-left-color:var(--y)}}
#ft{{color:var(--k);font-size:45px;width:850px}}
#sub{{top:{sb + 172}px;font-size:58px;line-height:78px;text-shadow:0 3px 10px rgba(0,0,0,.7),0 0 3px #000}}
#foot{{top:{sb + 340}px;font-size:28px}}
#end .st,#epanel{{display:none}}
#eimg{{position:absolute;left:0;top:0;width:1080px;height:1920px}}
#elogo{{left:350px;top:420px;width:380px;height:380px;z-index:2}}
#ename{{top:830px;font-size:66px}} #etag{{top:918px;font-size:32px}}
#efol{{left:220px;top:1086px;width:640px;height:92px;font-size:40px;line-height:92px}}
#esay{{left:90px;top:1214px;font-size:40px;line-height:56px}}
""" + (f"""
#fact{{top:{sb + 38}px;min-height:124px;padding:14px 26px 14px 96px}}
#fact b{{width:78px}} #fact b:after{{border-left-width:26px;border-top-width:18px;border-bottom-width:18px}}
#ft{{font-size:58px;line-height:1.2;width:870px}}
#sub{{top:{sb + 252}px;font-size:84px;line-height:110px}}
#foot{{top:{sb + 490}px;font-size:32px}}
""" if open_bottom else "") + (f"""
#win{{left:0;top:0;width:1080px;height:{st - 2}px}}
#win:after{{content:'';position:absolute;left:0;right:0;bottom:0;height:170px;z-index:5;background:linear-gradient(180deg,rgba(0,0,0,0),#0A0A0A)}}
#win .pic{{object-position:50% 40%}}
#tpl{{clip-path:inset({st - 12}px 0 0 0)}}
#tshade{{display:block;height:420px;z-index:5}}
#hdr{{top:150px}} #plogo{{top:124px}}
#chip{{top:262px}} #aitag{{top:268px}}
#tags{{top:{st - 98}px}}
#intro{{display:flex;top:{st - 10}px;height:{1930 - st}px;padding-bottom:{1930 - 1690}px}}
""" if full_top else "")


# owner 12 Dec: "template_news" (black, little red) is the template of ordinary news; "template_red" is kept as a spare
# owner 12 Dec evening: the fort and the social bar are cut out of template_news - the body text uses that space (open_bottom)
TEMPLATES = {"template_news": layout_css(297, 952, 990, 1202, open_bottom=True, full_top=True), "template_red": layout_css(255, 920, 959, 1194),
             "template_breaking": layout_css(255, 920, 959, 1194), "template_power": layout_css(255, 920, 959, 1194)}
END_TEMPLATE = "template_end"



def template_for(topic):
    """the template for a kind of news (research_free/learned.py topics): crime / accident -> breaking, power cut -> power, the rest news"""
    return {"crime": "template_breaking", "accident": "template_breaking", "power_cut": "template_power"}.get(str(topic or ""), "template_news")



# owner 12 Dec night: "do not use the template - text length / size does not fit". The "pro" look draws everything in code and sizes it
# from the measured text of each news: the picture fills the top (its height = what the text block leaves), then the headline box,
# the yellow key point bar and the subtitles are stacked under it with even gaps. Text stays in x 56-940 (Instagram's like / comment /
# share buttons sit on the right from y 1150) and above y 1650 (the caption). Red only in the page badge, the headline box's left bar
# and the serious-news tag.
PRO_CSS = """
#base{position:absolute;inset:0;z-index:0;background:linear-gradient(180deg,#0A0A0A 0%,#0A0A0A 55%,#121212 80%,#070707 100%)}
#tshade{display:block;height:430px;z-index:5} #bshade{display:none} #prog,#foot{display:none}
#win{position:absolute;left:0;top:0;width:1080px;height:1000px;overflow:hidden;z-index:1}
#win:after{content:'';position:absolute;left:0;right:0;bottom:0;height:230px;z-index:5;background:linear-gradient(180deg,rgba(10,10,10,0),rgba(10,10,10,.75) 60%,#0A0A0A)}
#win .pic{width:100%;height:100%;object-position:50% 38%}
#hdr{left:44px;top:150px;height:76px} #brand span{font-size:46px} #brand2 span{font-size:31px}
#plogo{left:924px;top:126px;width:116px;height:116px}
#chip{left:56px;top:254px;height:52px;font-size:30px}
#aitag{right:44px;top:262px;font-size:22px;padding:7px 14px}
#tags{left:56px;height:64px}
#brk,#loc,#pwr{line-height:64px;font-size:36px}
#pwr{background:var(--k);color:var(--y);font:800 36px/64px 'NST';padding:0 22px;white-space:nowrap;display:flex;align-items:center;gap:10px;border:3px solid var(--y)}
#pwr svg{width:28px;height:28px;fill:var(--y)}
#loc svg{width:29px;height:29px}
#hlbox{left:56px;width:884px;padding:18px 20px 22px 36px;box-shadow:0 12px 30px rgba(0,0,0,.6)}
#hl{font-size:76px;line-height:1.16;text-wrap:balance;font-weight:900}
#fact{left:56px;width:884px;min-height:0;background:var(--y);padding:14px 24px 14px 92px;box-shadow:0 8px 22px rgba(0,0,0,.5)}
#fact b{width:72px;background:var(--k)} #fact b:after{border-left-color:var(--y);border-left-width:26px;border-top-width:18px;border-bottom-width:18px}
#ft{color:var(--k);font-size:54px;line-height:1.2;width:768px;font-weight:900}
#sub{left:56px;width:884px;font-size:84px;line-height:108px;font-weight:900;text-shadow:0 4px 12px rgba(0,0,0,.85)}
#sub span{display:inline-block;transform-origin:50% 85%}
#meas{font-weight:900}
#meas{width:884px}
#intro{display:flex;left:0;width:1080px;padding:0 56px;background:transparent}
#ihl{font-size:112px;width:884px;text-wrap:balance;font-weight:900}
#ihl .w{display:inline-block}
#ihl2{font-weight:900;max-width:960px}
#brk,#loc,#pwr,#chip{font-weight:900}
#w1{background:var(--k)} #w2{background:var(--y)} #w3{background:var(--w)}
#e1,#e4{background:#1B1B1B} #e2,#e3{background:var(--y)}
#epanel{border-top-color:var(--y);border-bottom-color:var(--y);background:#0A0A0A}
#elogo{box-shadow:0 0 0 12px var(--y),0 0 70px rgba(255,208,0,.45)}
"""

PRO_JS = """
window.proLayout=function(){
 const px=(e,k)=>parseFloat(getComputedStyle(e)[k]), hb=$('hlbox'), fa=$('fact'), ft=$('ft'), G=26, BOT=1650;
 const H1=hb.offsetHeight;
 let FH=0; D.fact.forEach((b,i)=>{const f=D.factFs[i]; ft.textContent=b; ft.style.fontSize=f[0]+'px'; ft.style.whiteSpace=f[1]?'normal':'nowrap'; FH=Math.max(FH,fa.offsetHeight);});
 ft.textContent=''; ft.dataset.i='';
 const SH=px($('sub'),'lineHeight')*2, need=H1+G+FH+G+8+SH;
 const PH=Math.round(Math.max(860,Math.min(1060,BOT-need-30)));
 $('win').style.height=PH+'px';
 const t0=PH+30; hb.style.top=t0+'px'; fa.style.top=(t0+H1+G)+'px'; $('sub').style.top=(t0+H1+G+FH+G+8)+'px';
 $('tags').style.top=(PH-100)+'px';
 const ib=$('intro'); if(ib){ib.style.top=(PH-20)+'px'; const IH=BOT-PH+20; ib.style.height=IH+'px';
  const ih=$('ihl'), i2=$('ihl2'), l=px(ih,'lineHeight')/px(ih,'fontSize');
  if(i2){i2.style.whiteSpace='nowrap'; if(i2.scrollWidth>960){i2.style.whiteSpace='normal'; i2.style.fontSize='44px';}}
  const room=()=>ih.offsetHeight+(i2?i2.offsetHeight+30:0)<=IH-60;
  let ok=0; for(let fs=112; fs>=72; fs-=4){ih.style.fontSize=fs+'px'; if(ih.offsetHeight<=fs*l*3+2 && room()){ok=1; break;}}
  if(!ok) for(let fs=72; fs>=52; fs-=4){ih.style.fontSize=fs+'px'; if(room()) break;}}
};
"""
BOLT = '<svg viewBox="0 0 448 512"><path d="M349 0L80 288h136l-56 224 269-288H293L349 0z"/></svg>'
POWER = re.compile(r"மின்\s*(?:தடை|வெட்டு|நிறுத்த)")


# owner 12 Dec night: "the live design's text and headline are good but it does not look like TV news". The "tvnews" look: the picture
# fills the whole screen (like the live reels), the text is drawn the live way (weight 900, white with a thick black outline), and a TV
# graphics package sits at the bottom: a red label tab, a full-width white headline strap with a light sweep, a yellow key-point strap and
# a black info bar (logo + page + date + place). Scene 1 shows only the big outlined headline over the picture; the straps fly in after it.
TVN_CSS = """
#win{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;z-index:1}
#win .pic{width:100%;height:100%;object-position:50% 40%}
#tshade{display:block;height:400px;z-index:5;background:linear-gradient(180deg,rgba(0,0,0,.55),rgba(0,0,0,0))}
#bshade{display:block;top:820px;height:1100px;z-index:5;background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,.45) 30%,rgba(0,0,0,.82) 62%,rgba(0,0,0,.92) 100%)}
#hdr,#chip,#prog,#foot{display:none}
#plogo{left:auto;right:36px;top:146px;width:128px;height:128px;border-width:5px;box-shadow:0 0 0 5px var(--y),0 8px 24px rgba(0,0,0,.6)}
#aitag{right:36px;top:292px;font-size:22px;padding:7px 14px}
#tags{left:0;height:62px;z-index:22}
#ntab,#brk,#pwr{font:900 34px/62px 'NST';padding:0 26px 0 56px;white-space:nowrap;display:flex;align-items:center;gap:12px;clip-path:polygon(0 0,100% 0,calc(100% - 22px) 100%,0 100%);padding-right:44px}
#ntab{background:var(--r);color:var(--w)}
#pwr{background:var(--k);color:var(--y);border:0}
#pwr svg{width:28px;height:28px;fill:var(--y)}
#hlbox{left:0;width:1080px;padding:20px 130px 22px 56px;background:linear-gradient(180deg,#FFFFFF 0%,#ECECEC 100%);box-shadow:0 -6px 24px rgba(0,0,0,.35);overflow:hidden;z-index:21}
#hlbox:before{width:22px;background:var(--r)}
#hlbox:after{left:0;height:6px;background:var(--y)}
#hl{font:900 74px/1.16 'NST';color:#0A0A0A;text-wrap:balance}
#shine{position:absolute;top:0;bottom:0;left:-400px;width:220px;transform:skewX(-20deg);background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.85),rgba(255,255,255,0));z-index:2}
#fact{left:0;width:1080px;min-height:0;background:var(--y);padding:14px 130px 14px 104px;box-shadow:none;z-index:21}
#fact b{width:80px;background:var(--k)} #fact b:after{border-left-color:var(--y);border-left-width:26px;border-top-width:18px;border-bottom-width:18px}
#ft{color:var(--k);font:900 50px/1.2 'NST';width:846px}
#ibar{position:absolute;left:0;top:1572px;width:1080px;height:70px;background:#0A0A0A;border-top:4px solid var(--y);z-index:21;display:flex;align-items:center;gap:16px;padding:0 140px 0 30px;
 font:900 30px/1 'NST';color:var(--w);white-space:nowrap;overflow:hidden}
#ibar img{width:50px;height:50px;border-radius:50%;object-fit:cover;border:2px solid var(--y)}
#ibar i{width:5px;height:34px;background:var(--y);display:block;transform:skewX(-14deg)}
#ibar .pl{color:var(--y);display:flex;align-items:center;gap:8px} #ibar .pl svg{width:26px;height:26px;fill:var(--y)}
#sub{left:56px;width:884px;font:900 78px/100px 'NST';color:#fff;-webkit-text-stroke:13px #000;paint-order:stroke fill;text-shadow:0 6px 18px rgba(0,0,0,.6);z-index:20}
#sub span{display:inline-block;transform-origin:50% 85%}
#meas{width:884px;font-weight:900}
#intro{display:flex;left:0;top:820px;width:1080px;height:740px;padding:0 56px 40px;flex-direction:column;justify-content:flex-end;background:transparent;z-index:23}
#ihl{font:900 112px/1.14 'NST';width:900px;color:#fff;-webkit-text-stroke:15px #000;paint-order:stroke fill;text-shadow:0 10px 30px rgba(0,0,0,.55);text-wrap:balance}
#ihl .w{display:inline-block}
#ihl2{margin-top:26px;align-self:flex-start;background:var(--y);color:var(--k);font:900 56px/1.2 'NST';padding:10px 26px;max-width:940px;box-shadow:0 10px 30px rgba(0,0,0,.5)}
#w1{background:var(--k)} #w2{background:var(--y)} #w3{background:var(--w)}
#e1,#e4{background:#1B1B1B} #e2,#e3{background:var(--y)}
#epanel{border-top-color:var(--y);border-bottom-color:var(--y);background:#0A0A0A}
#elogo{box-shadow:0 0 0 12px var(--y),0 0 70px rgba(255,208,0,.45)}
#src{position:absolute;left:36px;top:160px;z-index:21;background:rgba(0,0,0,.72);border-left:6px solid var(--y);padding:10px 18px;font:800 26px/1 'NST';color:#fff;white-space:nowrap}
#src b{color:var(--y);font-weight:900}
#tmap{position:absolute;right:36px;top:340px;width:270px;z-index:21;background:rgba(10,10,10,.82);border:3px solid var(--y);padding:10px 10px 0;opacity:0}
#tmap svg{width:246px;height:246px;display:block;overflow:visible}
#tmd{fill:rgba(255,208,0,0);stroke:var(--y);stroke-width:3;stroke-linejoin:round}
#tmdot{fill:var(--r);stroke:#fff;stroke-width:3} .tmr{fill:none;stroke:var(--r);stroke-width:4}
#tmap .lb{margin:6px -10px 0;background:var(--y);color:var(--k);font:900 23px/1.2 'NST';text-align:center;padding:8px 6px}
#tmap .osm{position:absolute;right:6px;bottom:-22px;font:500 13px 'NST';color:rgba(255,255,255,.6)}
"""

TVN_JS = """
window.tvLayout=function(){
 const px=(e,k)=>parseFloat(getComputedStyle(e)[k]), hb=$('hlbox'), fa=$('fact'), ft=$('ft');
 const H1=hb.offsetHeight; let FH=0;
 D.fact.forEach((b,i)=>{const f=D.factFs[i]; ft.textContent=b; ft.style.fontSize=f[0]+'px'; ft.style.whiteSpace=f[1]?'normal':'nowrap'; FH=Math.max(FH,fa.offsetHeight);});
 ft.textContent=''; ft.dataset.i='';
 const IB=1572, fT=IB-FH, hT=fT-H1, tT=hT-62, SH=px($('sub'),'lineHeight')*2;
 fa.style.top=fT+'px'; hb.style.top=hT+'px'; $('tags').style.top=tT+'px'; $('sub').style.top=(tT-28-SH)+'px';
 D.ftop=fT;
 const ib=$('ibar'); for(const fs of [30,28,26,24]){ib.style.fontSize=fs+'px'; if(ib.scrollWidth<=ib.clientWidth) break;}
 const ih=$('ihl'), i2=$('ihl2'), IH=740-40, l=px(ih,'lineHeight')/px(ih,'fontSize');
 if(i2){i2.style.whiteSpace='nowrap'; if(i2.scrollWidth>940){i2.style.whiteSpace='normal'; i2.style.fontSize='46px';}}
 const room=()=>ih.offsetHeight+(i2?i2.offsetHeight+26:0)<=IH;
 let ok=0; for(let fs=112; fs>=72; fs-=4){ih.style.fontSize=fs+'px'; if(ih.offsetHeight<=fs*l*3+2&&room()){ok=1;break;}}
 if(!ok) for(let fs=72; fs>=52; fs-=4){ih.style.fontSize=fs+'px'; if(room()) break;}
};
window.tvAnim=function(t){
 const I=D.iend||0, k=t-I;
 // straps fly in after the intro: tab from the left, headline strap wipes, key point strap wipes, a light sweeps the headline every 4 s
 const a1=ease(cl((k-0.05)/0.3)), a2=ease(cl((k-0.15)/0.4));
 $('tags').style.transform='translateX('+(-700*(1-a1))+'px)';
 $('hlbox').style.transform='none'; $('hlbox').style.clipPath='inset(0 '+(100*(1-a2))+'% 0 0)';
 $('hlbox').style.setProperty('--u',ease(cl((k-0.4)/0.5)));
 const sc=((k-0.8)%4+4)%4, sh=$('shine'); sh.style.left=(k>0.8&&sc<0.9?-400+sc/0.9*1700:-400)+'px';
 const ib=$('intro'), io=ease(cl((t-I+0.3)/0.3)); ib.style.transform='translateX('+(-1100*io)+'px)'; ib.style.opacity=1;
 const ibr=ease(cl((t-0.1)/0.4)); $('ibar').style.transform='translateY('+(80*(1-ibr))+'px)';
 // the district map (first scene, as in the live reels): the outline draws, the pin drops and pulses
 const m=$('tmap'); if(m){const end=Math.max(2.5,I); m.style.opacity=ease(cl((t-0.2)/0.3))*(1-cl((t-end+0.3)/0.3));
  const pa=$('tmd'), L=pa.getTotalLength(); pa.style.strokeDasharray=L; pa.style.strokeDashoffset=L*(1-ease(cl((t-0.2)/0.8))); pa.style.fill='rgba(255,208,0,'+(0.18*cl((t-0.8)/0.4))+')';
  const d=$('tmdot'); if(d){const dp=cl((t-0.9)/0.35), bk=dp<1?1-Math.pow(1-dp,3)*(1+1.7*0):1; d.setAttribute('opacity',dp>0?1:0); d.setAttribute('transform','translate(0,'+(-50*(1-ease(dp)))+')');
   for(let i=0;i<2;i++){const ph=((t-1.3-i*0.6)%1.2+1.2)%1.2/1.2, r=$('tmr'+i); r.setAttribute('r',8+36*ph); r.setAttribute('opacity',t>1.3+i*0.6?0.9*(1-ph):0);}}}
 $('plogo').style.transform='scale('+(0.4+0.6*ease(cl((t-0.15)/0.35)))+')';
};
"""

PIN = '<svg viewBox="0 0 384 512"><path d="M172 501C27 291 0 269 0 192 0 86 86 0 192 0s192 86 192 192c0 77-27 99-172 309a24 24 0 0 1-40 0zM192 272a80 80 0 1 0 0-160 80 80 0 1 0 0 160z"/></svg>'

JS = """
const cl=x=>Math.max(0,Math.min(1,x)), ease=x=>1-Math.pow(1-x,3), eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
function at(list,t){let k=-1;list.forEach((x,i)=>{if(t>=x.a)k=i});return k}
D.sub=[]; D.factFs=[];
const $=id=>document.getElementById(id);
window.fitAll=function(){
 try{
  const px=(e,k)=>parseFloat(getComputedStyle(e)[k]);
  const hl=$('hl'), hb=px(hl,'fontSize'), hr=px(hl,'lineHeight')/hb;
  let hfit=0; for(let fs=hb; fs>=(document.body.classList.contains('pro')?56:48); fs-=4){hl.style.fontSize=fs+'px'; if(hl.offsetHeight<=fs*hr*2+2){hfit=1; break;}}
  if(!hfit) for(let fs=hb; fs>=40; fs-=4){hl.style.fontSize=fs+'px'; if(hl.offsetHeight<=fs*hr*3+2) break;}      // 2 lines down to 48px, a very long headline 3 lines
  const tg=$('tags'), tb=px(tg.querySelector('div')||tg,'fontSize');
  for(let fs=tb; fs>=22; fs-=3){tg.querySelectorAll('div').forEach(d=>d.style.fontSize=fs+'px'); if(tg.scrollWidth<=968) break;}
  const ft=$('ft'), fb=px(ft,'fontSize'); ft.style.whiteSpace='nowrap';
  D.factFs=D.fact.map(b=>{ft.textContent=b; for(let fs=fb; fs>=fb-8; fs-=3){ft.style.fontSize=fs+'px'; if(ft.scrollWidth<=px(ft,'width')) return [fs,0];}
    ft.style.whiteSpace='normal';      // a long fact: 2 lines, smaller until it fits in 2 (never 3 - the subtitles sit right below)
    let fs=fb-8; for(; fs>=30; fs-=2){ft.style.fontSize=fs+'px'; if(ft.offsetHeight<=fs*px(ft,'lineHeight')/fs*2+2) break;}
    ft.style.whiteSpace='nowrap'; return [fs,1];});
  ft.textContent=''; ft.dataset.i='';
  const fo=$('foot'), fob=px(fo,'fontSize'); for(const fs of [fob,fob-2,fob-4]){fo.style.fontSize=fs+'px'; if(fo.scrollWidth<=968) break;}
  const sb=$('sub'), m=$('meas'), sf=px(sb,'fontSize'), sl=px(sb,'lineHeight'), lim=sl*2+2;
  m.style.fontSize=sf+'px'; m.style.lineHeight=sl+'px';
  D.words.forEach(ws=>{let cur=[];
    ws.forEach(w=>{const nx=cur.concat([w]); m.textContent=nx.map(x=>x[0]).join(' ');
      if(cur.length&&m.offsetHeight>lim){D.sub.push({a:cur[0][1],w:cur}); cur=[w];} else cur=nx;});
    if(cur.length) D.sub.push({a:cur[0][1],w:cur});});
  if(!D.sub.length) D.sub.push({a:0,w:[]});
  const ib=$('intro'); D.iend=0;
  if(ib&&getComputedStyle(ib).display!=='none'){
    D.iend=D.sents.length?Math.min(6.5,Math.max(3,D.sents[0].b)):3;      // the intro: the first sentence, 3-6.5 s
    const ih=$('ihl'), ibs=px(ih,'fontSize'), ilh=px(ih,'lineHeight')/ibs;
    for(let fs=ibs; fs>=60; fs-=4){ih.style.fontSize=fs+'px'; if(ih.offsetHeight<=fs*ilh*3+2) break;}
    const i2=$('ihl2'); if(i2){i2.style.whiteSpace='nowrap'; for(let fs=px(i2,'fontSize'); fs>=36; fs-=3){i2.style.fontSize=fs+'px'; if(i2.scrollWidth<=960) break;}}}
  if(window.proLayout) proLayout();
  if(window.tvLayout) tvLayout();
 }catch(e){}
};
window.renderAt=function(t){
 try{
  if(!D.sub.length) fitAll();
  // the picture: full screen, slow push-in (direction alternates per shot)
  let ai=D.shots.length-1; D.shots.forEach((s,i)=>{if(t>=s.a&&t<s.b)ai=i});
  for(let i=0;i<D.n;i++){const e=$('p'+i);if(e){e.style.opacity=0;e.style.zIndex=0}}
  const a=D.shots[ai], pv=ai>0?D.shots[ai-1]:null, k=t-a.a, chg=pv&&pv.img!==a.img;
  const el=$('p'+a.img), pr=cl((t-a.a)/Math.max(1,(a.b-a.a)));
  if(el){el.style.opacity=1; el.style.zIndex=2;
    const s=ai%2?1.16-0.11*pr:1.04+0.11*pr, x=(ai%2?1:-1)*28*(pr-0.5); el.style.transform='translateX('+x+'px) scale('+s+')';}
  // TV stinger on a picture change: a red + yellow slab crosses the screen in 0.45 s, a short white flash under it
  const w=$('wipe'); let wp=-1;
  if(t<0.6) wp=t/0.6; else if(chg&&k<0.45) wp=k/0.45;
  if(wp>=0){w.style.display='block'; const x=-1300+eio(wp)*2700;
    $('w1').style.left=x+'px'; $('w2').style.left=(x+930)+'px'; $('w3').style.left=(x+1080)+'px';}
  else w.style.display='none';
  $('flash').style.opacity=(chg&&k<0.3)?0.35*(1-k/0.3):0;
  // opening: header drops in, the tag row and the headline box slide in from the left, the yellow underline runs across
  const I=D.iend||0, o1=ease(cl((t-0.15)/0.35)), o2=ease(cl((t-0.25)/0.4)), o3=ease(cl((t-0.35-I)/0.4));
  // intro (owner 12 Dec): only the big headline under the picture, then it slides away and the headline box, fact and subtitles come in
  const ib=$('intro'); if(I){const ip=ease(cl((t-0.2)/0.45)), iq=ease(cl((t-I+0.35)/0.35));
    ib.style.opacity=iq<1?1:0; ib.style.transform='translateY('+(760*iq)+'px)';
    $('ihl').querySelectorAll('.w').forEach((w,j)=>{const q=cl((t-0.3-j*0.14)/0.32), e=ease(q), b=q<1?1+0.12*Math.sin(q*Math.PI):1;
      w.style.opacity=e; w.style.transform='translateY('+(70*(1-e))+'px) scale('+(b*(0.85+0.15*e))+')';});
    const i2=$('ihl2'); if(i2){const i2p=ease(cl((t-0.55)/0.35)); i2.style.clipPath='inset(0 '+(100*(1-i2p))+'% 0 0)';}}
  $('hdr').style.transform='translateY('+(-120*(1-o1))+'px)'; $('hdr').style.opacity=o1;
  $('plogo').style.transform='scale('+(0.4+0.6*o1)+')'; $('plogo').style.opacity=o1;
  $('chip').style.opacity=o2;
  $('tags').style.transform='translateX('+(-1100*(1-o2))+'px)';
  $('hlbox').style.transform='translateX('+(-1100*(1-o3))+'px)';
  $('hlbox').style.setProperty('--u',ease(cl((t-0.6)/0.5)));
  const bk=$('brk'); if(bk) bk.querySelector('i').style.opacity=(Math.floor(t*2)%2)?0.25:1;
  $('chip').querySelector('i').style.opacity=(Math.floor(t*1.6)%2)?0.3:1;
  $('prog').style.width=(1080*cl(t/D.end_t))+'px';
  // the red fact bar: the key fact of the sentence being spoken, wiped in from the left when it changes
  const si=Math.max(0,at(D.sents,t)), bi=Math.min(si,D.fact.length-1), ft=$('ft'), fb=$('fact');
  if(bi>=0&&ft.dataset.i!==String(bi)){const f=D.factFs[bi]||[parseFloat(getComputedStyle(ft).fontSize),0]; ft.textContent=D.fact[bi]; ft.style.fontSize=f[0]+'px';
    ft.style.whiteSpace=f[1]?'normal':'nowrap'; ft.dataset.i=bi;}
  const fst=(bi>0&&D.fact[bi]!==D.fact[bi-1]&&D.sents[bi].a>I)?D.sents[bi].a:0.55+I, fp=ease(cl((t-fst)/0.3));
  fb.style.clipPath='inset(0 '+(100*(1-fp))+'% 0 0)';
  // subtitles: the words being spoken, the current word in yellow
  const ci=Math.max(0,at(D.sub,t)), sp=$('sub'), g=D.sub[ci];
  if(sp.dataset.i!==String(ci)){sp.innerHTML=g.w.map((x,j)=>'<span data-j="'+j+'">'+x[0].replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</span>').join(' '); sp.dataset.i=ci;}
  let cw=-1; g.w.forEach((x,j)=>{if(t>=x[1])cw=j});
  sp.querySelectorAll('span').forEach((s,j)=>{s.className=j===cw?'on':'';
    const q=j===cw?cl((t-g.w[j][1])/0.28):1; s.style.transform='scale('+(1+0.14*Math.sin(Math.PI*q)*(j===cw?1:0))+')';});
  const gq=g.w.length?ease(cl((t-g.w[0][1]+0.05)/0.22)):1; sp.style.transform='translateY('+(36*(1-gq))+'px)';
  sp.style.opacity=t<0.7+I?0:1;
  if(window.tvAnim) tvAnim(t);
  // end card
  const ep=ease(cl((t-D.end_t)/0.4)), en=$('end');
  en.style.opacity=ep; en.style.display=ep>0?'block':'none';
  if(ep>0){$('elogo').style.transform='scale('+(0.6+0.4*ep)+') rotate('+(-20*(1-ep))+'deg)';
    $('efol').style.transform='skewX(-12deg) scale('+(1+0.04*Math.sin((t-D.end_t)*6))+')';
    ['e1','e2'].forEach(id=>$(id).style.marginLeft=(-300*(1-ep))+'px'); ['e3','e4'].forEach(id=>$(id).style.marginLeft=(300*(1-ep))+'px');
    if(D.outro){let cw2=-1; D.outro.forEach((x,j)=>{if(t>=x[1])cw2=j});
      $('esay').innerHTML=D.outro.map((x,j)=>'<span style="color:'+(j===cw2?'#FFD000':'#fff')+'">'+x[0].replace(/</g,'&lt;')+'</span>').join(' ');}}
 }catch(e){}
};
window.DUR=D.total;
"""


def nb(t):
    """escaped text whose hyphenated words ('59-ஆக') stay on one line"""
    return " ".join(f'<span class="nb">{E(w)}</span>' if "-" in w else E(w) for w in str(t).split(" "))


def on():
    """the TV look is on only when REEL_LOOK / poster/config.json "reel_look" says "tv" (never the "reel_design" key - it stays "v4")"""
    v = os.environ.get("REEL_LOOK", "")
    if not v:
        try:
            v = json.loads((HERE.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("reel_look", "")
        except Exception:
            v = ""
    return str(v or "").lower() == "tv"


def screen(t):
    """the spoken form of the page name back to the screen form"""
    return str(t or "").replace("த்ரீ சிக்ஸ்டி", "360").replace("திரீ சிக்ஸ்டி", "360")


def serious(spec):
    """the red 'முக்கிய செய்தி' tag: only on serious news (a death, a murder, people badly hurt)"""
    if spec.get("breaking") is not None:
        return bool(spec.get("breaking"))
    text = " ".join([str(x) for x in (spec.get("hook") or [])] + [str(spec.get("mini") or ""), str(spec.get("cb_head") or "")])
    return bool(SERIOUS.search(text))


def facts(spec, sents):
    """the red bar for each sentence: its key fact; a sentence without one keeps the last fact (the first: the hook's 2nd line)"""
    hook = spec.get("hook") or []
    last = str(hook[1]).strip() if len(hook) > 1 else ""
    out = []
    for s in sents:
        f = s.get("band") or s.get("fact") or ""
        f = f.strip() if isinstance(f, str) else (str(f.get("text") or "").strip() if isinstance(f, dict) else "")
        last = f or last
        out.append(last)
    if not any(out):
        out = [str(hook[0] if hook else spec.get("mini") or "")] * len(sents)
    first = next((x for x in out if x), "")
    return [x or first for x in out]


def merge360(ws):
    """the spoken page name 'த்ரீ சிக்ஸ்டி' (two words in the captions) is one word '360' on screen"""
    out = []
    for w in ws:
        if out and w[0].startswith("சிக்ஸ்டி") and out[-1][0] in ("த்ரீ", "திரீ"):
            out[-1] = ("360" + w[0][len("சிக்ஸ்டி"):], out[-1][1])
        else:
            out.append(w)
    return out


def merge_parties(ws):
    """the voice spells party short names letter by letter ('தி மு க'); the screen shows the paper's spelling (திமுக),
    with an ending the voice split off joined back ('தி மு க வினர்' -> திமுகவினர்)"""
    try:
        sys.path.insert(0, str(HERE.parent / "research_free"))
        from names import PARTIES
    except Exception:
        return ws
    out, i = [], 0
    while i < len(ws):
        for short, letters in PARTIES:
            n = len(letters.split())
            seg = [w[0] for w in ws[i:i + n]]
            if len(seg) == n and " ".join(seg[:-1]) == " ".join(letters.split()[:-1]) and seg[-1].rstrip(",.!?:;") == letters.split()[-1]:
                word = short + seg[-1][len(letters.split()[-1]):]
                nxt = ws[i + n][0] if i + n < len(ws) else ""
                if word == short and re.match(r"^(வினர்|வின்|வுக்கு|வை|வும்|விடம்|வில்|வா|வோ)", nxt):
                    word, n = short + nxt, n + 1
                out.append((word, ws[i][1]))
                i += n
                break
        else:
            out.append(ws[i])
            i += 1
    return out


def words(caps, sents):
    """the spoken words (screen form) of each news sentence with their start times"""
    ws = merge_parties([(screen(w[0]), float(w[1])) for g in caps for w in g["words"]])
    return [merge360([w for w in ws if s["a"] - 0.05 <= w[1] < s["b"] + 0.05]) for s in sents]


def outro_words(caps, outro):
    """the closing line's words for the end card (spoken words when the captions have them, else the text at once)"""
    if not outro or not outro.get("text"):
        return []
    ws = [(screen(w[0]), float(w[1])) for g in caps for w in g["words"] if float(w[1]) >= float(outro["a"]) - 0.05]
    return merge360(ws) or [(screen(outro["text"]), float(outro["a"]))]


def page(spec, shots, sents, caps, end_t, total, pg, outro=None, ai=False, template=None):
    import reel as R
    fonts = R.ff("NST", "noto-sans-tamil", [600, 700, 800, 900])
    logo = (R.KIT / pg["logo"]).as_posix()
    imgs = spec["images"]
    layers = "".join(f'<img class="pic" id="p{i}" src="file://{Path(p).resolve().as_posix()}">' for i, p in enumerate(imgs))
    assets = HERE / "assets" / "tv"
    tpl = TEMPLATES.get(template or "")
    if tpl and not (assets / f"{template}.png").exists():
        tpl = None      # a template without its picture: the plain TV look
    extra_css = tpl or ""
    tvn = template == "tvnews"
    if tvn:
        extra_css = TVN_CSS
        layers = f'<div id="win">{layers}</div>'
    pro = template == "pro"
    if pro:
        extra_css = PRO_CSS
        layers = f'<div id="base"></div><div id="win">{layers}</div>'
    end_img = ""
    if tpl:
        layers = f'<div id="win">{layers}</div><img id="tpl" src="file://{(assets / (template + ".png")).as_posix()}">'
        if (assets / f"{END_TEMPLATE}.png").exists():
            end_img = f'<img id="eimg" src="file://{(assets / (END_TEMPLATE + ".png")).as_posix()}">'
    hook = spec.get("hook") or []
    head = str(spec.get("cb_head") or (hook[0] if hook else "") or spec.get("mini") or "")
    news = [s for s in sents if not outro or float(s["a"]) < float(outro["a"]) - 0.01]
    sl = [{"a": float(s["a"]), "b": float(s["b"])} for s in news]
    data = {"total": float(total), "end_t": float(end_t), "n": len(imgs), "shots": shots, "sents": sl,
            "fact": facts(spec, news), "words": words(caps, news), "outro": outro_words(caps, outro)}
    name = str(pg.get("name", ""))
    loc = str(spec.get("location") or "").strip()
    power = (pro or tvn) and not serious(spec) and POWER.search(" ".join(str(x) for x in hook) + " " + str(spec.get("mini") or ""))
    tags = (f'<div id="brk"><i></i>முக்கிய செய்தி</div>' if serious(spec) else "") + (f'<div id="pwr">{BOLT}மின்தடை</div>' if power else "") + (f'<div id="loc">{PIN}{E(loc)}</div>' if loc else "")
    foot = f'<i></i>Source: {E(str(spec["source"]))}' if spec.get("source") else ""
    tvn_extra = ""
    if tvn:
        tags = (f'<div id="brk"><i></i>முக்கிய செய்தி</div>' if serious(spec) else f'<div id="pwr">{BOLT}மின்தடை</div>' if power
                else f'<div id="ntab">{E(name)} செய்திகள்</div>')
        tvn_extra = (f'<div id="ibar"><img src="file://{logo}"><span>{E(name)}</span><i></i><span>{E(str(spec.get("date") or ""))}</span>'
                     + (f'<i></i><span class="pl">{PIN}{E(loc)}</span>' if loc else "") + '</div>'
                     + (f'<div id="src">Source: <b>{E(str(spec["source"]))}</b></div>' if spec.get("source") else ""))
        try:
            from reel4 import district_map
            dm = district_map(loc)
        except Exception:
            dm = None
        if dm:
            path, tx, ty, label, credit = dm
            pin = "" if tx is None else ("".join(f'<circle class="tmr" id="tmr{i}" cx="{tx}" cy="{ty}" r="8" opacity="0"/>' for i in range(2))
                                         + f'<circle id="tmdot" cx="{tx}" cy="{ty}" r="13" opacity="0"/>')
            tvn_extra += f'<div id="tmap"><svg viewBox="0 0 260 260"><path id="tmd" d="{path}"/>{pin}</svg><div class="lb">{label}</div><div class="osm">{E(credit)}</div></div>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{fonts}{CSS}{extra_css}</style></head><body class="{'pro' if pro or tvn else ''}">
{layers}<div id="flash"></div><div id="tshade"></div><div id="bshade"></div>
<div id="prog"></div>
<div id="hdr"><div id="brand"><span>{E(name)}</span></div><div id="brand2"><span>செய்திகள்</span></div></div>
<div id="plogo"><img src="file://{logo}"></div>
<div id="chip"><i></i>{E(str(spec.get("date") or ""))}</div>
{'<div id="aitag">AI Illustration</div>' if ai else ''}
<div id="tags">{tags}</div>{tvn_extra}
<div id="hlbox">{'<div id="shine"></div>' if tvn else ''}<div id="hl">{nb(head)}</div></div>
<div id="intro"><div id="ihl">{" ".join(f'<span class="w">{E(w)}</span>' for w in head.split())}</div>{f'<div id="ihl2">{E(str(hook[1]))}</div>' if len(hook) > 1 and str(hook[1]).strip() else ''}</div>
<div id="fact"><b></b><span id="ft"></span></div>
<div id="sub"></div><div id="meas"></div>
<div id="foot">{foot}</div>
<div id="end">{end_img}<div class="st" id="e1"></div><div class="st" id="e2"></div><div class="st" id="e3"></div><div class="st" id="e4"></div>
<div id="epanel"></div><div id="elogo"><img src="file://{logo}"></div><div id="ename">{E(name)}</div><div id="etag">{E(str(pg.get("tagline", "")))}</div>
<div id="efol"><span>FOLLOW செய்யுங்கள்</span></div><div id="esay"></div></div>
<div id="wipe"><div id="w1"></div><div id="w2"></div><div id="w3"></div></div>
<script>
const D={json.dumps(data, ensure_ascii=False)};
{JS}{PRO_JS if pro else ""}{TVN_JS if tvn else ""}
</script></body></html>"""
