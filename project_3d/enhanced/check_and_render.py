import bpy,json,os,math
from pathlib import Path
from mathutils import Vector
r=Path(bpy.data.filepath).parent;s=bpy.context.scene
report=json.loads((r/'enhancement_report.json').read_text())
m=json.loads((r.parent/'full_song/shot_manifest.json').read_text())
shots={i['id']:i for i in m['shots']}
out=[];dir=r/'checks';dir.mkdir(exist_ok=True)
# Render checks for real model, water movement, full cast, and shot selection.
for id in ([] if os.environ.get('CONTACT_ONLY')=='1' else [1,2,5,8]):
 cue=next(c for c in report['full_song_cues'] if c['action']==id)
 frames=[cue['first']+round((cue['last']-cue['first'])*.35)]
 if id==5:frames.append(frames[0]+24)
 for f in frames:
  s.frame_set(f);deps=bpy.context.evaluated_depsgraph_get()
  print('FRAME',f,'camera',s.camera.name,'instances',sum(1 for _ in deps.object_instances),flush=True)
  s.cycles.samples=7;s.cycles.use_adaptive_sampling=False;s.cycles.max_bounces=3
  s.render.resolution_x=768;s.render.resolution_y=340;s.render.resolution_percentage=100;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
  s.render.filepath=str(dir/f'check_{id:02d}_{f:04d}.jpg');bpy.ops.render.render(write_still=True)
  print('CHECK_STILL',f,flush=True)
# The originating IK targets hold stance in world coordinates. Validate actual model vertices.
for i,cue in enumerate(report['full_song_cues']):
 base=.31 if cue['action'] in [5,9] else 0
 for n in shots[cue['action']]['cast']:
  if n in ('Pip','Luma'):continue
  arm=bpy.data.objects[n+' • RIG'];S=arm.scale.x
  foot={side:[o for o in bpy.data.collections[n+' • VOLUMETRIC 3D'].objects if o.type=='MESH' and o.parent_bone=='foot.'+side] for side in ['L','R']}
  worst=0;res=0;count=0;drift=0;last={}
  for f in range(cue['first'],cue['last']+1,12):
   s.frame_set(f)
   for side in ('L','R'):
    target=bpy.data.objects[n+' • '+side+' sole IK goal'];ankle=arm.matrix_world@arm.pose.bones['shin.'+side].tail
    res=max(res,(target.location-ankle).length)
    if abs(target.location.z-(base+.19*S))<.00008:
     minz=min((o.matrix_world@v.co).z for o in foot[side] for v in o.data.vertices)
     worst=max(worst,abs(minz-base));count+=1
     if side in last and f-last[side][0]==12 and (target.location-last[side][1]).length<.10:drift=max(drift,(target.location-last[side][1]).length)
     last[side]=(f,target.location.copy())
  out.append(dict(cue=i+1,character=n,stance_samples=count,maximum_ankle_target_error=res,maximum_sole_height_error=worst,max_adjacent_stance_drift=drift))
stats=dict(cues=len(report['full_song_cues']),tested_character_cues=len(out),stance_samples=sum(x['stance_samples'] for x in out),maximum_ankle_target_error=max(x['maximum_ankle_target_error'] for x in out),maximum_sole_height_error=max(x['maximum_sole_height_error'] for x in out),results=out)
(r/'contact_verification.json').write_text(json.dumps(stats,indent=2));print('GROUND_CHECK', {k:v for k,v in stats.items() if k!='results'},flush=True)
