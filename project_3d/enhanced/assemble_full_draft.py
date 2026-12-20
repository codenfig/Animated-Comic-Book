"""Full-song motion draft using rendered enhanced 3D clips and exact cue durations.
An optional fast alternative to rendering every unique 3D sample. This does not
claim phoneme-accurate lip sync for re-used clips. Source animation is unchanged.
"""
import argparse, json, subprocess, sys, time, shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parent; SRC=R.parent/'full_song'; W=R/'draft_frames'; W.mkdir(exist_ok=True)
cues=json.loads((R/'enhancement_report.json').read_text())['full_song_cues']; FPS=24
def ffprobe(p):
    try:
        x=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,width,height,r_frame_rate,duration','-of','json',str(p)]))['streams'][0]
        if (x['width'],x['height'],x['r_frame_rate'])!=(1280,720,'24/1'):return None
        return int(x['nb_frames'])
    except Exception:return None
def font(name,size):
    for p in (SRC/'fonts'/name,Path('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')):
        if p.exists():return ImageFont.truetype(str(p),size)
    return ImageFont.load_default(size=size)
def caption(i):
    c=cues[i];out=W/f'caption_{i:02d}.png';im=Image.open(SRC/'art/comic_frame.png').convert('RGB')
    d=ImageDraw.Draw(im);ink=(22,43,45);muted=(86,77,57)
    d.text((35,18),c['chapter'],font=font('Raleway_700Bold.ttf',20),fill=muted,anchor='lm')
    d.text((640,18),'LISTEN TO THE QUIET',font=font('PlayfairDisplay_700Bold.ttf',22),fill=ink,anchor='mm')
    sz=30;ft=font('Merriweather_700Bold.ttf',sz)
    while d.textlength(c['lyric'],font=ft)>1150 and sz>20:
        sz-=1;ft=font('Merriweather_700Bold.ttf',sz)
    d.text((640,652),c['lyric'],font=ft,fill=ink,anchor='mm');im.save(out);return out
def get_sources():
    sources=[]
    for i,c in enumerate(cues):
        p=R/'full_frames'/f'cue_{i:02d}'/'cpu_clip.mp4'
        n=ffprobe(p) if p.exists() else None
        if n==c['last']-c['first']+1:
            sources.append({'cue':i,'action':c['action'],'frames':n,'path':str(p.relative_to(R)),'source':'full-render'})
    rev=json.loads((R/'review_frames'/'segments.json').read_text())['segments']
    for j,s in enumerate(rev):
        i=s['cue'];p=R/'review_frames'/f'cue_{j:02d}'/'finished_video.mp4';n=ffprobe(p)
        if n:
            sources.append({'cue':i,'action':cues[i]['action'],'frames':n,'path':str(p.relative_to(R)),'source':'review-render'})
    return sources
def choose_sources():
    s=get_sources();out=[]
    for i,c in enumerate(cues):
        n=c['last']-c['first']+1
        exact=next((v for v in s if v['source']=='full-render' and v['cue']==i),None)
        if exact:
            v=exact;kind='unique-completed-cue'
        else:
            same=[v for v in s if v['action']==c['action']]
            if not same and c['action']==9:same=[v for v in s if v['action']==5];kind='reframed-river-action'
            elif not same and c['action']==6:same=[v for v in s if v['action']==10];kind='reused-lesson-action'
            else:kind='retimed-enhanced-action'
            if not same:raise RuntimeError(f'No source for cue {i}, action {c["action"]}')
            v=min(same,key=lambda v:abs(v['frames']-n)+ (0 if v['source']=='full-render' else 1))
        out.append({'cue':i,'chapter':c['chapter'],'lyric':c['lyric'],'first':c['first'],'last':c['last'],'target_frames':n,'target_action':c['action'],'kind':kind,**{('source_cue' if k=='cue' else 'source_action' if k=='action' else 'source_frames' if k=='frames' else k):val for k,val in v.items()}})
    return out
def encode(item):
    i=item['cue'];target=item['target_frames'];source=R/item['path']
    if item['kind']=='unique-completed-cue':return i,source
    # The exact same lyric/length/action can be packet-reused instead of re-encoding.
    src_cue=cues[item['source_cue']]
    if item['source']=='full-render' and item['source_frames']==target and src_cue['lyric']==item['lyric'] and src_cue['chapter']==item['chapter']:
        return i,source
    for k in range(i):
        prev=cues[k]
        if prev['action']==item['target_action'] and prev['lyric']==item['lyric'] and prev['chapter']==item['chapter'] and prev['last']-prev['first']+1==target:
            cached=W/f'draft_cue_{k:02d}.mp4'
            if cached.exists() and ffprobe(cached)==target:return i,cached
    out=W/f'draft_cue_{i:02d}.mp4'
    if out.exists() and ffprobe(out)==target:return i,out
    tmp=out.with_suffix('.tmp.mp4');base=caption(i);ratio=target/item['source_frames']
    # Crop only the artwork (remove earlier lyric); exact cue captions are recomposited.
    crop='crop=1240:548:20:44'
    if item['kind']=='reframed-river-action':crop+=',crop=1096:484:72:32,scale=1240:548:flags=lanczos'
    filtergraph=f'[0:v]{crop},setpts={ratio:.12f}*PTS,tpad=stop_mode=clone:stop_duration=0.25,fps=24,trim=end_frame={target},setpts=N/(24*TB),scale=1240:548:flags=lanczos[art];[1:v][art]overlay=20:44:shortest=1,format=yuv420p[v]'
    cmd=['ffmpeg','-v','error','-y','-threads','1','-filter_complex_threads','1','-i',str(source),'-loop','1','-framerate','24','-i',str(base),'-filter_complex',filtergraph,'-map','[v]','-an','-frames:v',str(target),'-c:v','libx264','-threads','2','-preset','superfast','-crf','20','-pix_fmt','yuv420p',str(tmp)]
    subprocess.run(cmd,check=True)
    assert ffprobe(tmp)==target,(i,ffprobe(tmp),target)
    tmp.replace(out);return i,out
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=3);opt=ap.parse_args()
    mapping=choose_sources()
    (R/'draft_source_map.json').write_text(json.dumps({'method':'Full-song draft; exact completed cues and reused/retimed enhanced 3D clip motions; lyric captions aligned; not phoneme-aligned on reused cues.','total_frames':sum(x['target_frames'] for x in mapping),'fps':FPS,'cues':mapping},indent=2))
    results={}
    with ThreadPoolExecutor(max_workers=opt.workers) as ex:
        for f in as_completed([ex.submit(encode,m) for m in mapping]):
            i,p=f.result();results[i]=p;print('DRAFT_CUE',i+1,len(mapping[i]['lyric']),mapping[i]['kind'],len(results),len(mapping),flush=True)
    l=W/'concat.txt';l.write_text(''.join("file '"+str(results[i].resolve())+"'\nduration "+f"{m['target_frames']/FPS:.9f}"+"\n" for i,m in enumerate(mapping)))
    silent=W/'draft_silent.mp4';subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(l),'-c','copy',str(silent)],check=True)
    frames=sum(m['target_frames'] for m in mapping);assert ffprobe(silent)==frames,(ffprobe(silent),frames)
    out=R/'Listen_to_the_Quiet_Enhanced_Draft_720p.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(silent),'-i',str(SRC/'audio'/'Listen_to_the_Quiet.mp3'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{frames/FPS:.9f}','-movflags','+faststart',str(out)],check=True)
    assert ffprobe(out)==frames;print('DRAFT_COMPLETE',out,flush=True)
if __name__=='__main__':main()
