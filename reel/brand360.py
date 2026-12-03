"""owner 3 Dec 2026: design C of the 3-design rotation (the existing design + the new brand pieces).
Adds the new brand pieces to the EXISTING live reel page (reel4 classic), without changing its layout:
   1) red-gold corner ribbons from the new background, 2) gold-silver ring around the top-right logo,
   3) the thin animated footer (icons + handle) at the bottom edge, replacing the small bottom-left strip.
Usage: html = brand_overlay.add(html, handle="@trichy360.official")"""
import os
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "brand360")
U = lambda p: "file://" + os.path.join(A, p)

def add(html, handle="@trichy360.official"):
    css = f"""<style>
#bo_rib{{position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:29;pointer-events:none}}
#foot{{display:none!important}}
#plogo{{width:139px!important;height:139px!important;right:42px!important;top:135px!important;border:none!important;box-shadow:none!important}}
#bo_ring{{position:absolute;left:868px;top:104px;width:200px;height:200px;z-index:31;pointer-events:none;filter:drop-shadow(0 6px 14px rgba(0,0,0,.45))}}
#bo_foot{{position:absolute;left:0;bottom:0;width:1080px;height:92px;z-index:60;overflow:hidden}}
#bo_foot img.bar{{width:100%;height:92px;display:block}}
#bo_foot .bo_row{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:16px;padding-top:6px}}
#bo_foot .bo_ic{{height:38px!important;width:auto!important;display:block}}
#bo_foot .bo_sep{{width:3px;height:34px;background:#FFC928;border-radius:2px}}
#bo_foot .bo_h{{font:800 30px 'CT','NST',sans-serif;letter-spacing:.5px;text-shadow:0 2px 6px rgba(0,0,0,.5);
  background:linear-gradient(100deg,#fff 0%,#fff 40%,#FFE27A 50%,#fff 60%,#fff 100%);background-size:300% 100%;-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}}
#bo_foot .bo_run{{position:absolute;top:-6px;width:220px;height:16px;margin-left:-110px;border-radius:8px;mix-blend-mode:screen;
  background:radial-gradient(ellipse,rgba(255,255,230,1) 0%,rgba(255,215,90,.8) 30%,rgba(255,180,0,0) 70%)}}
</style>"""
    body = f"""<img id="bo_rib" src="{U('main_ribbons.png')}"><img id="bo_ring" src="{U('logo_frame.png')}">
<div id="bo_foot"><img class="bar" src="{U('footer_bar.png')}"><div class="bo_row"><img class="bo_ic" id="bo_ic" src="{U('social_icons.png')}">
<div class="bo_sep"></div><div class="bo_h" id="bo_h">{handle}</div></div><div class="bo_run" id="bo_run"></div></div>
<script>(function(){{const base=window.renderAt;window.renderAt=function(t){{base(t);
 const f=document.getElementById('bo_foot'),u=Math.min(1,Math.max(0,(t-0.3)/0.6)),e=1-Math.pow(1-u,3);f.style.transform='translateY('+(100*(1-e))+'px)';
 document.getElementById('bo_run').style.left=(((t*260)%1300)-110)+'px';
 document.getElementById('bo_h').style.backgroundPosition=(100-((t*40)%300))+'% 0';
 document.getElementById('bo_ic').style.transform='translateY('+(-6*Math.max(0,Math.sin(t*3)))+'px) scale('+(1+0.06*Math.max(0,Math.sin(t*3)))+')';
 const pl=document.getElementById('plogo'),r=document.getElementById('bo_ring'); if(pl&&r){{r.style.opacity=getComputedStyle(pl).opacity; r.style.transform=pl.style.transform||'none';}}
}};}})();</script>"""
    i = html.rfind("</body>")
    return html[:i] + css + body + html[i:] if i >= 0 else html + css + body
