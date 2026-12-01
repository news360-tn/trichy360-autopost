#!/usr/bin/env python3
"""Trichy 360 premium Tamil news-poster Reel renderer; preview only."""
import json, os, shutil, subprocess, sys, tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]; IN=ROOT/'experimental_i2v/input'; OUT=ROOT/'experimental_i2v/output'
STORY=IN/'story.json'; LOGO=ROOT/'kit/logo_trichy.png'; W,H,FPS=1080,1920,30
DISC='AI மூலம் உருவாக்கப்பட்ட பிரதிநிதித்துவக் காட்சிகள்'; HANDLE='@trichy360.official'
def run(c): subprocess.run(c,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
def fontpath():
 for p in [os.getenv('TRICHY_TAMIL_FONT',''),'/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf','/usr/share/fonts/truetype/noto/NotoSansTamilUI-Regular.ttf']:
  if p and Path(p).is_file(): return p
 raise ValueError('Tamil Noto font missing')
def ft(p,n): return ImageFont.truetype(p,n,layout_engine=ImageFont.Layout.RAQM)
def wrap(d,s,f,m):
 out=[]; line=''
 for word in str(s).split():
  t=(line+' '+word).strip()
  if line and d.textbbox((0,0),t,font=f)[2]>m: out.append(line); line=word
  else: line=t
 if line: out.append(line)
 return out
def centered(d,s,f,y,m,fill,stroke=0):
 for line in wrap(d,s,f,m):
  b=d.textbbox((0,0),line,font=f,stroke_width=stroke); d.text(((W-(b[2]-b[0]))//2,y),line,font=f,fill=fill,stroke_width=stroke,stroke_fill=(0,0,0)); y+=max(55,b[3]-b[1]+15)
 return y
def grad(d,box,a,b):
 x1,y1,x2,y2=box
 for y in range(y1,y2):
  t=(y-y1)/max(1,y2-y1-1); d.line((x1,y,x2,y),fill=tuple(int(a[i]*(1-t)+b[i]*t) for i in range(3)))
def cover(im,size):
 w,h=size; s=max(w/im.width,h/im.height); im=im.resize((int(im.width*s),int(im.height*s)),Image.Resampling.LANCZOS); x=(im.width-w)//2; y=(im.height-h)//2; return im.crop((x,y,x+w,y+h))
def poster(story,scene,imgpath,fp,out,i,total):
 im=Image.new('RGB',(W,H),'white'); photo=cover(Image.open(imgpath).convert('RGB'),(W,1120)); im.paste(photo,(0,230)); d=ImageDraw.Draw(im)
 grad(d,(0,0,W,230),(125,0,0),(220,12,0)); d.rectangle((0,0,W,14),fill=(255,220,0)); d.rectangle((0,214,W,230),fill=(255,220,0))
 d.rounded_rectangle((25,38,810,178),radius=34,fill=(125,0,0),outline=(255,220,0),width=6)
 for j,line in enumerate(wrap(d,'இடம்: '+story['location'],ft(fp,47),720)[:2]): d.text((55,55+j*58),line,font=ft(fp,47),fill='white',stroke_width=1,stroke_fill='black')
 logo=Image.open(LOGO).convert('RGBA'); logo.thumbnail((205,205),Image.Resampling.LANCZOS); im.paste(logo,(W-logo.width-20,8),logo); d=ImageDraw.Draw(im)
 d.rounded_rectangle((28,250,365,315),radius=24,fill=(0,0,0),outline='white',width=2); d.text((48,265),'கோப்புப் படம் | பிரதிநிதித்துவக் காட்சி',font=ft(fp,26),fill='white')
 d.rounded_rectangle((45,1110,1035,1228),radius=55,fill=(255,218,0),outline='white',width=7); centered(d,scene.get('strap',story.get('category','முக்கியச் செய்தி')),ft(fp,48),1135,900,(15,10,0))
 grad(d,(0,1240,W,1765),(190,0,0),(95,0,0)); centered(d,scene.get('headline',story['headline']),ft(fp,58),1260,930,'white',2)
 bullets=scene.get('bullets',[])
 if bullets:
  d.rounded_rectangle((32,1435,1048,1710),radius=40,fill='white',outline=(255,210,0),width=7); y=1460
  for b in bullets[:3]:
   for line in wrap(d,'➤ '+b,ft(fp,34),900)[:2]: d.text((72,y),line,font=ft(fp,34),fill=(20,10,10)); y+=48
   y+=7
 grad(d,(0,1770,W,H),(125,0,0),(55,0,0)); d.rectangle((0,1770,W,1782),fill=(255,220,0))
 d.text((35,1800),'INSTAGRAM  |  FACEBOOK  |  YOUTUBE',font=ft(fp,36),fill='white'); d.text((215,1808),HANDLE,font=ft(fp,32),fill='white')
 d.rounded_rectangle((900,1795,1045,1865),radius=32,outline=(255,220,0),width=4); d.text((925,1808),f'{i}/{total}',font=ft(fp,32),fill='white')
 d.text((38,1880),DISC,font=ft(fp,24),fill=(255,225,150)); d.text((38,1910),'ஆதாரம்: '+story['source_name'][:48],font=ft(fp,22),fill='white')
 im.save(out,quality=95)
def probe(p): return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)],text=True))
def validate_story(s,today=None):
 for k in ['headline','location','event_date','source_name','source_url']:
  if not isinstance(s.get(k),str) or not s[k].strip(): raise ValueError(k+' must be a non-empty string')
 try: dt=date.fromisoformat(s['event_date'])
 except ValueError: raise ValueError('event_date must use YYYY-MM-DD')
 if dt>(today or date.today()): raise ValueError('event_date cannot be in future')
 u=urlparse(s['source_url'])
 if u.scheme!='https' or not u.netloc: raise ValueError('source_url must be HTTPS')
 if s.get('tamil_proofread') is not True: raise ValueError('Human Tamil proofreading is required')
 if s.get('scenes') is not None and (not isinstance(s['scenes'],list) or not 3<=len(s['scenes'])<=5): raise ValueError('scenes must contain 3–5 scene objects')
def build():
 for b in ['ffmpeg','ffprobe']:
  if not shutil.which(b): raise ValueError(b+' required')
 if not STORY.is_file() or not LOGO.is_file(): raise ValueError('story.json or official kit/logo_trichy.png missing')
 s=json.loads(STORY.read_text(encoding='utf-8'))
 validate_story(s)
 imgs=sorted(p for p in IN.glob('scene_*') if p.suffix.lower() in ['.jpg','.jpeg','.png','.webp'])
 if not 3<=len(imgs)<=5: raise ValueError('Provide 3–5 scene_01.jpg etc.')
 scenes=s.get('scenes') or [{} for _ in imgs]
 if len(scenes)!=len(imgs): raise ValueError('scenes array must match image count')
 voice=next((p for p in [IN/'voice.wav',IN/'voice.mp3',IN/'voice.m4a'] if p.is_file()),None)
 if not voice:
  text=s.get('narration_text')
  if not isinstance(text,str) or not text.strip(): raise ValueError('Add reviewed narration_text or voice audio')
  voice=IN/'generated_voice.mp3'; run([sys.executable,'-m','edge_tts','--voice','ta-IN-ValluvarNeural','--rate','+12%','--pitch','+4Hz','--text',text,'--write-media',str(voice)])
 fp=fontpath(); OUT.mkdir(parents=True,exist_ok=True); final=OUT/'trichy360_preview.mp4'
 with tempfile.TemporaryDirectory() as td:
  td=Path(td); ai=[x for x in probe(voice)['streams'] if x.get('codec_type')=='audio']
  dur=float(probe(voice)['format'].get('duration',0))
  if not ai or dur<=0: raise ValueError('Narration audio invalid')
  clips=[]
  for i,(img,scene) in enumerate(zip(imgs,scenes),1):
   pp=td/f'p{i}.jpg'; poster(s,scene,img,fp,pp,i,len(imgs)); clip=td/f'c{i}.mp4'; frames=max(1,round(dur/len(imgs)*FPS))
   vf=f"scale=1200:2134:force_original_aspect_ratio=increase,crop=1200:2134,zoompan=z='min(zoom+0.0005,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},format=yuv420p"
   run(['ffmpeg','-y','-loop','1','-i',str(pp),'-vf',vf,'-frames:v',str(frames),'-an','-c:v','libx264','-preset','veryfast','-crf','19',str(clip)]); clips.append(clip)
  lst=td/'list.txt'; lst.write_text(''.join("file '"+str(p)+"'\n" for p in clips)); joined=td/'joined.mp4'
  run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(lst),'-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',str(joined)])
  run(['ffmpeg','-y','-i',str(joined),'-i',str(voice),'-map','0:v:0','-map','1:a:0','-t',str(dur),'-r',str(FPS),'-c:v','libx264','-preset','veryfast','-crf','19','-c:a','aac','-b:a','160k','-pix_fmt','yuv420p','-movflags','+faststart',str(final)])
 info=probe(final); v=[x for x in info['streams'] if x.get('codec_type')=='video']; a=[x for x in info['streams'] if x.get('codec_type')=='audio']
 if not v or not a or (v[0].get('width'),v[0].get('height'))!=(W,H) or v[0].get('r_frame_rate')!='30/1': raise ValueError('MP4 validation failed')
 meta={'page':'Trichy 360','headline':s['headline'],'location':s['location'],'event_date':s['event_date'],'source_name':s['source_name'],'source_url':s['source_url'],'first_comment_source_line':f"ஆதாரம்: {s['source_name']} — {s['source_url']}",'ai_visual_disclosure':DISC,'publish_enabled':False,'human_tamil_proofread':True,'visual_template':'red-yellow photo-led Tamil premium news poster'}
 (OUT/'caption_metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
 return final
if __name__=='__main__':
 try: print('Preview rendered:',build())
 except Exception as e: print('ERROR:',e,file=sys.stderr); raise SystemExit(1)
