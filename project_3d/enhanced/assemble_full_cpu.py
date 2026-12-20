"""Create the full enhanced film from the CPU render, including per-cue optical-flow.
Run after or while render_enhanced.py is rendering FULL=1.
Processes denoised art at native resolution; adds the crisp comic panel after interpolation.
Every cue keeps its unique 3D render and exact frame count. The source song is muxed once.
"""
import argparse, concurrent.futures as cf, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=Path(__file__).resolve().parent; SRC=R.parent/'full_song'; F=R/'full_frames'
sys.path.insert(0,str(SRC))
from denoise_guided import guided,img
MAN=json.loads((F/'segments.json').read_text())
SEG=MAN['segments'];STEP=MAN['step'];FPS=MAN['fps']
def get_font(name,size):
    for f in [SRC/'fonts'/name,Path('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')]:
        if f.is_file():return ImageFont.truetype(str(f),size)
    return ImageFont.load_default(size=size)
def caption(j):
    c=SEG[j];d=F/f'cue_{j:02d}';d.mkdir(exist_ok=True)
    out=d/'caption.png'
    if out.exists():return out
    page=Image.open(SRC/'art/comic_frame.png').convert('RGB')
    draw=ImageDraw.Draw(page);ink=(22,43,45);muted=(86,77,57)
    draw.text((35,18),c['chapter'],font=get_font('Raleway_700Bold.ttf',20),fill=muted,anchor='lm')
    draw.text((640,18),'LISTEN TO THE QUIET',font=get_font('PlayfairDisplay_700Bold.ttf',22),fill=ink,anchor='mm')
    line=c['lyric'];size=30; font=get_font('Merriweather_700Bold.ttf',size)
    while draw.textlength(line,font=font)>1150 and size>20:
        size-=1;font=get_font('Merriweather_700Bold.ttf',size)
    draw.text((640,652),line,font=font,fill=ink,anchor='mm')
    page.save(out);return out
def denoise_task(task):
    j,i,f=task;d=F/f'cue_{j:02d}'
    b,a,n=(d/f'{t}_{f:04}.{ext}' for t,ext in [('beauty','jpg'),('albedo','png'),('normal','png')])
    out=d/f'art_{i:04}.jpg'
    if out.exists() and out.stat().st_size>10000:return task
    if MAN.get('native_denoise'):im=Image.open(b).convert('RGB')
    else:
        albedo,normal=img(a),img(n)
        im=Image.fromarray(guided(img(b),albedo,normal,radius=5))
        # Remove isolated residual sampling speckles only within low-guide-gradient areas.
        src=np.asarray(im).astype(np.int16); med=np.asarray(im.filter(ImageFilter.MedianFilter(3))).astype(np.int16)
        g=np.concatenate([albedo,normal],axis=-1);edge=np.zeros(g.shape[:2],np.float32)
        edge[:,1:]=np.max(np.abs(g[:,1:]-g[:,:-1]),axis=-1)
        edge[1:,:]=np.maximum(edge[1:,:],np.max(np.abs(g[1:]-g[:-1]),axis=-1))
        noise=(np.max(np.abs(src-med),axis=-1)>30)&(edge<.13)
        src[noise]=med[noise];im=Image.fromarray(np.uint8(src))
    temp=d/f'art_{i:04}.tmp.jpg';im.save(temp,quality=95,subsampling=0);temp.replace(out)
    return task
def check_video(path,n):
    try:
        v=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,width,height,r_frame_rate,duration','-of','json',str(path)]))['streams'][0]
        return int(v['nb_frames'])==n and v['width']==1280 and v['height']==720 and v['r_frame_rate']=='24/1'
    except Exception:return False
def encode_cue(j):
    c=SEG[j];d=F/f'cue_{j:02d}';out=d/'cpu_clip.mp4'
    n=c['last']-c['first']+1
    if out.exists() and check_video(out,n):return j
    title=caption(j);tmp=d/'cpu_clip.tmp.mp4'
    # Run motion compensation on 640x284 art, not on static captions or panel borders.
    if STEP==1:motion=f'fps={FPS}'
    else:motion=f'tpad=stop_mode=clone:stop_duration=0.5,minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1'
    vf=f'[0:v]{motion},trim=end_frame={n},setpts=N/({FPS}*TB),scale=1240:549:flags=lanczos[art];[1:v][art]overlay=20:44:shortest=1,format=yuv420p[v]'
    cmd=['ffmpeg','-v','error','-y','-threads','1','-filter_complex_threads','1','-framerate',str(FPS/STEP),'-i',str(d/'art_%04d.jpg'),'-loop','1','-framerate',str(FPS),'-i',str(title),'-filter_complex',vf,'-map','[v]','-frames:v',str(n),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-an',str(tmp)]
    subprocess.run(cmd,check=True)
    if not check_video(tmp,n):raise RuntimeError(f'Cue {j} expected {n} video frames')
    tmp.replace(out);return j
def is_ready(task):
    j,i,f=task;d=F/f'cue_{j:02d}'
    p=[d/f'{t}_{f:04}.{ext}' for t,ext in [('beauty','jpg'),('albedo','png'),('normal','png')]]
    return all(a.exists() and a.stat().st_size>1000 and time.time()-a.stat().st_mtime>1.5 for a in p)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=2);ap.add_argument('--encode-workers',type=int,default=1);ap.add_argument('--live',action='store_true');opt=ap.parse_args()
    tasks=[(j,i,f) for j,c in enumerate(SEG) for i,f in enumerate(range(c['first'],c['last']+1,STEP))]
    sizes={j:len(range(c['first'],c['last']+1,STEP)) for j,c in enumerate(SEG)}
    done=set();encoded=set();pending=set(tasks);den_pending={};enc_pending={}
    for t in list(pending):
        j,i,f=t;p=F/f'cue_{j:02d}'/f'art_{i:04}.jpg'
        if p.exists() and p.stat().st_size>10000:pending.remove(t);done.add(t)
    for j,c in enumerate(SEG):
        z=F/f'cue_{j:02d}'/'cpu_clip.mp4'
        if z.exists() and check_video(z,c['last']-c['first']+1):encoded.add(j)
    with cf.ProcessPoolExecutor(max_workers=opt.workers) as de,cf.ThreadPoolExecutor(max_workers=opt.encode_workers) as en:
        lastprint=0
        while pending or den_pending or len(encoded)<len(SEG):
            for fut in list(den_pending):
                if fut.done():
                    t=den_pending.pop(fut);fut.result();done.add(t)
            for fut in list(enc_pending):
                if fut.done():
                    j=enc_pending.pop(fut);fut.result();encoded.add(j);print('CUE_ENCODED',j+1,len(SEG),flush=True)
            capacity=opt.workers*2-len(den_pending)
            if capacity>0:
                for t in sorted(pending):
                    if capacity<=0:break
                    if is_ready(t):
                        pending.remove(t);den_pending[de.submit(denoise_task,t)]=t;capacity-=1
            bycue={j:0 for j in sizes}
            for j,i,f in done:bycue[j]+=1
            cap=opt.encode_workers-len(enc_pending)
            for j in range(len(SEG)):
                if cap<=0:break
                if j not in encoded and j not in enc_pending.values() and bycue[j]==sizes[j]:
                    enc_pending[en.submit(encode_cue,j)]=j;cap-=1
            if len(done)-lastprint>=20 or (len(done)==len(tasks) and lastprint!=len(done)):
                print('DENOISED',len(done),len(tasks),'CUES',len(encoded),flush=True);lastprint=len(done)
            if not opt.live and pending and not den_pending:
                missing=next(iter(pending));raise RuntimeError(f'Missing rendering for {missing}; run the Blender render first or pass --live')
            time.sleep(.4)
    # All scenes have the same frame rate and dimensions. Explicit durations prevent any cut timestamp drift.
    concat=F/'cpu_concat.txt';concat.write_text(''.join("file '"+str((F/f'cue_{j:02d}'/'cpu_clip.mp4').resolve())+"'\nduration "+f"{(c['last']-c['first']+1)/FPS:.9f}"+"\n" for j,c in enumerate(SEG)))
    silent=F/'cpu_silent.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy',str(silent)],check=True)
    duration=sum(c['last']-c['first']+1 for c in SEG)/FPS
    out=R/'Listen_to_the_Quiet_Enhanced_Full.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(silent),'-i',str(SRC/'audio/Listen_to_the_Quiet.mp3'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{duration:.9f}','-movflags','+faststart',str(out)],check=True)
    print('FULL_VIDEO',out,flush=True)
if __name__=='__main__':main()
