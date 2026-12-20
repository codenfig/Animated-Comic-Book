"""Retime the ten Cycles-rendered 3D action caches to exact lyric lengths.
The original song never changes speed. The edit clips are padded to the
same 1240×549 transparent comic window, so characters' feet are not cropped.
"""
import json,subprocess as sp
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/'timeline.json').read_text());(ROOT/'edit_clips').mkdir(exist_ok=True)
def make(row):
    frames=row['frames'];out=ROOT/row['clip'];speed=frames/144
    # Output at exact editorial duration (with 1-frame safety tail if necessary).
    filt=f"setpts={speed:.10f}*PTS,fps=24,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={frames},scale=1240:550:flags=lanczos,pad=1280:720:20:44:color=0xf2e2c1,setsar=1"
    sp.run(['ffmpeg','-v','error','-y','-i',str(ROOT/row['source_clip']),'-vf',filt,'-frames:v',str(frames),'-an','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','20','-threads','2','-filter_threads','1','-movflags','+faststart',str(out)],check=True)
    print('EDIT_CLIP',row['clip'],frames,out.stat().st_size,flush=True)
if __name__=='__main__':
    unique={row['clip']:row for row in DATA['shots']}
    with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(make,unique.values()))
