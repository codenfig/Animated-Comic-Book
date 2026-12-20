"""Assemble rendered per-cue Blender frames into the same 720p comic book treatment.
Use python assemble_enhanced.py [--full] after all triples have rendered.
A full render with STEP=1 has unique native Blender animation at every 24fps sample.
Review renders use per-cue optical-flow interpolation to avoid mixing across cuts.
"""
import argparse,json,subprocess,sys,math,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw,ImageFont
import numpy as np
R=Path(__file__).resolve().parent;SRC=R.parent/'full_song'
sys.path.insert(0,str(SRC))
from denoise_guided import guided,img
args=argparse.ArgumentParser();args.add_argument('--full',action='store_true');args.add_argument('--workers',type=int,default=3);args.add_argument('--only-panel',action='store_true');opts=args.parse_args()
folder=R/('full_frames' if opts.full else 'review_frames')
manifest=json.loads((folder/'segments.json').read_text());step=manifest['step'];segments=manifest['segments'];fps=24
def font(fname,size):
 for f in [SRC/'fonts'/fname,Path('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')]:
  if f.exists():return ImageFont.truetype(str(f),size)
 return ImageFont.load_default(size=size)
def panel(task):
 d,f,i,c=task;out=d/f'panel_{i:04d}.jpg'
 if out.exists() and out.stat().st_size>10000:return str(out)
 b=d/f'beauty_{f:04}.jpg';a=d/f'albedo_{f:04}.png';n=d/f'normal_{f:04}.png'
 im=Image.open(b).convert('RGB') if manifest.get('native_denoise') else Image.fromarray(guided(img(b),img(a),img(n),radius=5 if not opts.full else 7))
 page=Image.open(SRC/'art/comic_frame.png').convert('RGB')
 page.paste(im.resize((1240,549),Image.Resampling.LANCZOS),(20,44))
 draw=ImageDraw.Draw(page);ink=(22,43,45);muted=(86,77,57)
 draw.text((35,18),c['chapter'],font=font('Raleway_700Bold.ttf',20),fill=muted,anchor='lm')
 draw.text((640,18),'LISTEN TO THE QUIET',font=font('PlayfairDisplay_700Bold.ttf',22),fill=ink,anchor='mm')
 line=c['lyric'];fnt=font('Merriweather_700Bold.ttf',30)
 while draw.textlength(line,font=fnt)>1150:
  fnt=font('Merriweather_700Bold.ttf',max(20,fnt.size-1))
  if fnt.size==20:break
 draw.text((640,652),line,font=fnt,fill=ink,anchor='mm')
 page.save(out,quality=94,subsampling=0)
 return str(out)
def run(cmd):subprocess.run(cmd,check=True)
if __name__=='__main__':
 tasks=[]
 for j,c in enumerate(segments):
  d=folder/f'cue_{j:02d}'
  for i,f in enumerate(range(c['first'],c['last']+1,step)):tasks.append((d,f,i,c))
 if opts.only_panel:
  print(panel(tasks[0]));sys.exit(0)
 with ProcessPoolExecutor(max_workers=opts.workers) as ex:
  for i,p in enumerate(ex.map(panel,tasks)):
   if i%20==0:print('PANELS',i+1,len(tasks),flush=True)
 videos=[]; track=SRC/'audio/Listen_to_the_Quiet.mp3'
 for j,c in enumerate(segments):
  d=folder/f'cue_{j:02d}';duration=(c['last']-c['first']+1)/fps;t=(c['first']-1)/fps
  out=d/'finished_video.mp4';videos.append(out)
  if out.exists() and out.stat().st_size>10000:continue
  # Independent per-cue interpolation; append a cloned terminal frame so exact duration is preserved.
  vf=f'fps={fps}' if step==1 else f'tpad=stop_mode=clone:stop_duration=0.35,minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1'
  vf+=f',trim=duration={duration:.9f},setpts=PTS-STARTPTS'
  run(['ffmpeg','-hide_banner','-v','warning','-y','-framerate',str(fps/step),'-i',str(d/'panel_%04d.jpg'),'-vf',vf,'-t',f'{duration:.9f}','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-an',str(out)])
  print('CLIP',j,duration,flush=True)
 concat=folder/'concat.txt';concat.write_text(''.join("file '"+str(p.resolve())+"'\nduration "+f"{(c['last']-c['first']+1)/fps:.9f}"+"\n" for p,c in zip(videos,segments)))
 out=R/('Listen_to_the_Quiet_Enhanced_Full.mp4' if opts.full else 'Listen_to_the_Quiet_Enhanced_Review.mp4')
 silent=folder/'silent_picture.mp4'
 run(['ffmpeg','-hide_banner','-v','warning','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy',str(silent)])
 total=sum(c['last']-c['first']+1 for c in segments)/fps
 if opts.full:
  # The complete song is muxed ONCE from the source. This avoids AAC padding at cue cuts.
  run(['ffmpeg','-hide_banner','-v','warning','-y','-i',str(silent),'-i',str(track),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{total:.9f}','-movflags','+faststart',str(out)])
 else:
  # Review is an excerpt montage; exact original audio selections with tiny anti-click fades.
  labels=''.join(f'[a{j}]' for j in range(len(segments)));filters=[f'[1:a]asplit={len(segments)}'+labels]
  for j,c in enumerate(segments):
   t=(c['first']-1)/fps;duration=(c['last']-c['first']+1)/fps
   filters.append(f'[a{j}]atrim=start={t:.9f}:duration={duration:.9f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.06,afade=t=out:st={duration-.06:.9f}:d=0.06[b{j}]')
  filters.append(''.join(f'[b{j}]' for j in range(len(segments)))+f'concat=n={len(segments)}:v=0:a=1[audio]')
  run(['ffmpeg','-hide_banner','-v','warning','-y','-i',str(silent),'-i',str(track),'-filter_complex',';'.join(filters),'-map','0:v','-map','[audio]','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{total:.9f}','-movflags','+faststart',str(out)])
 print('VIDEO',out,flush=True)
