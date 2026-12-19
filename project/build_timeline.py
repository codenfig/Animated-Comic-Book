"""Assemble the full-song action comic in Blender's Video Sequencer."""
import bpy,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/'timeline.json').read_text())
s=bpy.context.scene;s.name='Listen to the Quiet • Animated Character Comic'
FPS=24
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.fps=FPS;s.render.fps_base=1
s.frame_start=1;s.frame_end=round(data['duration']*FPS);s.render.use_sequencer=True
s.render.image_settings.file_format='FFMPEG';s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.audio_codec='AAC';s.render.ffmpeg.audio_bitrate=192;s.render.ffmpeg.audio_mixrate=44100;s.render.filepath='//Listen_to_the_Quiet_Action_Render.mp4'
s.view_settings.view_transform='Standard';s.view_settings.look='None'
if s.sequence_editor:s.sequence_editor_clear()
ed=s.sequence_editor_create();seq=ed.sequences
for i,n in [(1,'Original song'),(2,'Animated character action caches'),(3,'Comic paper frame'),(4,'Lyric captions'),(5,'Chapter headings'),(6,'Book title'),(7,'Closing fade')]:ed.channels[i].name=n
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
F=lambda sec:round(sec*FPS)+1
file=lambda name:str(ROOT/name)
fonts={k:bpy.data.fonts.load(file(v)) for k,v in {'lyric':'fonts/Merriweather_700Bold.ttf','header':'fonts/Raleway_700Bold.ttf','title':'fonts/PlayfairDisplay_700Bold.ttf'}.items()}
def textstrip(name,txt,font,size,channel,a,b,loc,align='CENTER'):
 q=seq.new_effect(name,'TEXT',channel,a,frame_end=b);q.text=txt;q.font=fonts[font];q.font_size=size;q.color=(.067,.15,.17,1);q.location=loc;q.align_x=align;q.align_y='CENTER';q.wrap_width=.95;q.blend_type='ALPHA_OVER';return q
song=seq.new_sound('Original full song',file('audio/Listen_to_the_Quiet.mp3'),1,1);song.frame_final_duration=s.frame_end;song.volume=1
frame=seq.new_image('Comic book page frame',file('art/comic_frame.png'),3,1,fit_method='FIT');frame.frame_final_duration=s.frame_end;frame.blend_type='ALPHA_OVER'
textstrip('Story title','LISTEN TO THE QUIET','header',18,6,1,s.frame_end+1,(.029,.972),'LEFT')
for i,d in enumerate(data['shots']):
 a=F(d['start']);b=F(d['end']) if i<len(data['shots'])-1 else s.frame_end+1
 q=seq.new_movie(f'{i+1:02d} • animated action {d["action"]:02d}',file(d['clip']),2,a)
 q.frame_final_duration=b-a
 q.blend_type='ALPHA_OVER'
 textstrip(f'Lyric {i:02d}',d['lyric'],'title' if d.get('kind')=='title' else 'lyric',43 if d.get('kind')=='title' else 31,4,a,b,(.5,.093))
 textstrip('Chapter • '+d['chapter'],d['chapter'],'header',17,5,a,b,(.965,.972),'RIGHT')
 if i==0 or d['chapter']!=data['shots'][i-1]['chapter']:s.timeline_markers.new(d['chapter'],frame=a)
fade=seq.new_effect('Closing fade','COLOR',7,s.frame_end-35,frame_end=s.frame_end+1);fade.color=(0,0,0);fade.blend_type='ALPHA_OVER';fade.blend_alpha=0;fade.keyframe_insert('blend_alpha',frame=s.frame_end-35);fade.blend_alpha=1;fade.keyframe_insert('blend_alpha',frame=s.frame_end)
for q in ed.sequences_all:q.select=False
s.frame_set(F(10))
bpy.ops.wm.save_as_mainfile(filepath=file('Listen_to_the_Quiet_Action.blend'))
bpy.ops.file.make_paths_relative();bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=file('Listen_to_the_Quiet_Action.blend'))
print('TIMELINE_READY',s.frame_end,len(ed.sequences_all))
