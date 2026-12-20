import bpy,json
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene;ROOT=Path(bpy.data.filepath).parent
(ROOT/'checks').mkdir(exist_ok=True)
manifest=json.loads((ROOT/'shot_manifest.json').read_text());out=[]
for shot in manifest['shots']:
 for n in shot['cast']:
  if n in ['Pip','Luma']:continue
  arm=bpy.data.objects[n+' • RIG'];S=arm.scale.x;col=bpy.data.collections[n+' • VOLUMETRIC 3D']
  max_res=0;max_s=0;drift=0;planted_count=0;last={}
  base=.31 if shot['id'] in [5,9] else 0
  for f in range(shot['start'],shot['end']+1,3):
   s.frame_set(f);bpy.context.view_layer.update()
   for side in ['L','R']:
    target=bpy.data.objects[n+' • '+side+' sole IK goal'];ankle=arm.matrix_world@arm.pose.bones['shin.'+side].tail
    max_res=max(max_res,(target.location-ankle).length)
    if abs(target.location.z-(base+.19*S))<.00008:
     foot=[o for o in col.objects if o.type=='MESH' and o.parent_bone=='foot.'+side]
     minz=min((o.matrix_world@v.co).z for o in foot for v in o.data.vertices)
     max_s=max(max_s,abs(minz-base));planted_count+=1
     if side in last and last[side][0]==f-3:
      # Ignore the first new plant sample after a swing; all adjacent stance samples should match.
      drift=max(drift,(target.location-last[side][1]).length)
     last[side]=(f,target.location.copy())
  out.append(dict(shot=shot['id'],character=n,planted_samples=planted_count,maximum_ankle_target_error=round(max_res,8),maximum_planted_sole_height_error=round(max_s,8),max_adjacent_plant_drift=round(drift,8)))
(ROOT/'ground_contact_check.json').write_text(json.dumps(out,indent=2))
print('CONTACT_REPORT',len(out),max(x['maximum_ankle_target_error'] for x in out),max(x['maximum_planted_sole_height_error'] for x in out),flush=True)
s.cycles.use_denoising=False;s.cycles.samples=4;s.cycles.use_adaptive_sampling=False;s.render.resolution_x=640;s.render.resolution_y=284;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=92
for shot in manifest['shots']:
 s.frame_set(shot['start']+36);s.render.filepath=str(ROOT/'checks'/f"shot_{shot['id']:02d}.jpg");bpy.ops.render.render(write_still=True);print('CHECK_RENDER',shot['id'],flush=True)
