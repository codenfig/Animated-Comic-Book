"""Clean guided CPU render passes while the 3D renderer runs, then interpolate
8fps rendered poses to 24fps and cache six-second fully dimensional shots.
"""
from pathlib import Path
import os,json,time,subprocess
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from denoise_guided import denoise
ROOT=Path(__file__).parent
M=json.loads((ROOT/'shot_manifest.json').read_text())
def task(args):
    folder,f,i=args
    folder=Path(folder);out=folder/f'clean_{i:03}.jpg';tmp=folder/f'clean_{i:03}.tmp.jpg'
    if out.exists():return str(out)
    denoise(folder/f'beauty_{f:04}.jpg',folder/f'albedo_{f:04}.png',folder/f'normal_{f:04}.png',tmp)
    tmp.replace(out);return str(out)
def cache(shot):
    folder=ROOT/'frames'/f"shot_{shot['id']:02d}";out=ROOT/'timeline_clips'/f"action_{shot['id']:02d}.mp4"
    cmd=['ffmpeg','-v','error','-y','-framerate','8','-i',str(folder/'clean_%03d.jpg'),'-vf','hqdn3d=1.4:1.1:2.2:2.0,tpad=stop_mode=clone:stop_duration=0.40,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,trim=end_frame=144,setpts=PTS-STARTPTS','-frames:v','144','-an','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','19','-threads','2','-filter_threads','2','-movflags','+faststart',str(out)]
    subprocess.run(cmd,check=True);print('CACHE_READY',shot['id'],out.stat().st_size,flush=True)
if __name__=='__main__':
    jobs={}
    for shot in M['shots']:
        folder=ROOT/'frames'/f"shot_{shot['id']:02d}"
        for i,f in enumerate(range(shot['start'],shot['end']+1,3)):
            jobs[(shot['id'],i)]=(str(folder),f,i)
    done=set();pending={};cache_done=set()
    with ProcessPoolExecutor(max_workers=2) as pool:
        while len(done)<len(jobs):
            for key,args in jobs.items():
                if key in done or key in pending.values():continue
                folder,f,i=args;folder=Path(folder)
                if (folder/f'clean_{i:03}.jpg').exists():done.add(key);continue
                files=[folder/f'beauty_{f:04}.jpg',folder/f'albedo_{f:04}.png',folder/f'normal_{f:04}.png']
                if all(p.exists() and p.stat().st_size>900 and time.time()-p.stat().st_mtime>.15 for p in files):
                    pending[pool.submit(task,args)]=key
                    if len(pending)>=5:break
            if pending:
                res,_=wait(pending,timeout=.8,return_when=FIRST_COMPLETED)
                for future in res:
                    key=pending.pop(future)
                    try:future.result();done.add(key)
                    except Exception as e:print('RETRY',key,str(e),flush=True);time.sleep(.2)
                    if len(done)%24==0:print('CLEANED',len(done),'of',len(jobs),flush=True)
            else:time.sleep(.5)
        print('ALL CLEAN FRAMES READY',len(done),flush=True)
    # Independent clips can encode concurrently using lightweight interpolation.
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(cache,M['shots']))
