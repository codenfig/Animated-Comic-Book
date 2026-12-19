"""Fast final render from the same animated cache clips and editorial timeline as the Blender VSE."""
import json,subprocess as sp, tempfile, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT.parent/'Listen_to_the_Quiet_Grounded.mp4'
DATA=json.loads((ROOT/'timeline.json').read_text())
FPS=24
WORK=ROOT.parent/'grounded_final_segments'
WORK.mkdir(exist_ok=True)
def F(t):return round(t*FPS)
shots=DATA['shots']
def render(item):
 i,row=item
 start,end=F(row['start']),F(row['end'])
 frames=end-start
 lyric=WORK/f'lyric_{i:02}.txt';lyric.write_text(row['lyric'],encoding='utf-8')
 chapter=WORK/f'chapter_{i:02}.txt';chapter.write_text(row['chapter'],encoding='utf-8')
 font=ROOT/'fonts/Merriweather_700Bold.ttf'
 headfont=ROOT/'fonts/Raleway_700Bold.ttf'
 titlefont=ROOT/'fonts/PlayfairDisplay_700Bold.ttf'
 kind=row.get('kind')
 if kind=='title':font=titlefont
 size=43 if kind=='title' else 31
 common="fontcolor=0x172c30"
 filt=f"[0:v][1:v]overlay=0:0:format=auto:shortest=1,drawtext=fontfile={headfont}:text='LISTEN TO THE QUIET':fontsize=18:{common}:x=37:y=12,drawtext=fontfile={headfont}:textfile={chapter}:fontsize=17:{common}:x=w-tw-44:y=13,drawtext=fontfile={font}:textfile={lyric}:fontsize={size}:{common}:x=(w-tw)/2:y=654-th/2"
 if i==len(shots)-1:filt+=f",fade=t=out:st={frames/FPS-1.45}:d=1.45"
 filt+="[v]"
 out=WORK/f"seg_{i:02}.mp4"
 cmd=['ffmpeg','-v','error','-y','-stream_loop','-1','-i',str(ROOT/row['clip']),'-loop','1','-framerate','24','-i',str(ROOT/'art/comic_frame.png'),'-filter_complex_threads','1','-filter_complex',filt,'-map','[v]','-frames:v',str(frames),'-an','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-threads','2',str(out)]
 sp.run(cmd,check=True)
 print('FILM SEGMENT',i+1,frames,flush=True)
 return out
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=4) as pool:files=list(pool.map(render,enumerate(shots)))
 listing=WORK/'concat.txt';listing.write_text(''.join(f"file '{x}'\n" for x in files))
 sp.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(listing),'-i',str(ROOT/'audio/Listen_to_the_Quiet.mp3'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',str(DATA['duration']),str(OUTPUT)],check=True)
 print('FILM_READY',OUTPUT,OUTPUT.stat().st_size,flush=True)
