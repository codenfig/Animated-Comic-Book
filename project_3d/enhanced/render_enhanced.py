"""Render live Blender geometry with albedo/normal guide passes for reconstruction.
FULL=1 STEP=1 SAMPLES=48 WIDTH=1240 blender -b Listen_to_the_Quiet_Enhanced.blend --python render_enhanced.py
Defaults: four representative 3.5s preview selections, sampled every three frames.
Requires original full_song folder beside enhanced.
"""
import bpy,json,os
from pathlib import Path
R=Path(bpy.data.filepath).parent;s=bpy.context.scene
cues=json.loads((R/'enhancement_report.json').read_text())['full_song_cues']
full=os.environ.get('FULL','0')=='1'; native=os.environ.get('NATIVE_DENOISE','0')=='1'; step=int(os.environ.get('STEP','3')); width=int(os.environ.get('WIDTH','768')); samples=int(os.environ.get('SAMPLES','7')); shard_count=int(os.environ.get('SHARD_COUNT','1')); shard_index=int(os.environ.get('SHARD_INDEX','0'))
segments=[]
for i,c in enumerate(cues):
 if full:segments.append(dict(cue=i,first=c['first'],last=c['last'],lyric=c['lyric'],chapter=c['chapter']))
 elif i in (1,15,23,24):
  start=c['first']+18
  segments.append(dict(cue=i,first=start,last=min(start+83,c['last']),lyric=c['lyric'],chapter=c['chapter']))
folder=R/('full_frames' if full else 'review_frames');folder.mkdir(exist_ok=True)
manifest={'step':step,'fps':24,'native_denoise':native,'width':width,'samples':samples,'segments':segments}
manifest_path=folder/'segments.json'
if manifest_path.exists():
    existing=json.loads(manifest_path.read_text())
    if full and any(existing.get(k)!=manifest.get(k) for k in ('step','fps','native_denoise','width','samples','segments')):
        raise RuntimeError('Existing full render manifest differs; use matching settings or a different render directory.')
else:
    temp=folder/f'segments_{shard_index}.tmp';temp.write_text(json.dumps(manifest,indent=2));temp.replace(manifest_path)
s.cycles.samples=samples;s.cycles.use_denoising=native;s.cycles.use_adaptive_sampling=False;s.cycles.max_bounces=3
if os.environ.get('GPU','0')=='1':
    # Explicitly opt into an available Cycles compute device on a local workstation.
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
        try:
            prefs.compute_device_type=kind;prefs.get_devices()
            devices=[d for d in prefs.devices if d.type!='CPU']
            if devices:
                for d in prefs.devices:d.use=d.type!='CPU'
                s.cycles.device='GPU';print('CYCLES GPU',kind,[d.name for d in devices],flush=True);break
        except Exception:continue
    else:print('No supported GPU available; using CPU.',flush=True)
s.render.resolution_x=width;s.render.resolution_y=round(width*549/1240/2)*2;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95;s.render.use_persistent_data=True
s.view_layers[0].cycles.denoising_store_passes=True;s.use_nodes=True;nodes=s.node_tree.nodes;nodes.clear()
rl=nodes.new('CompositorNodeRLayers');out=nodes.new('CompositorNodeComposite');s.node_tree.links.new(rl.outputs['Image'],out.inputs[0])
outputs=[]
for name,socket in [('albedo','Denoising Albedo'),('normal','Denoising Normal')]:
 obj=nodes.new('CompositorNodeOutputFile');obj.file_slots[0].path=name+'_';obj.format.file_format='PNG';obj.format.color_mode='RGB';obj.format.color_depth='8';obj.format.compression=10;s.node_tree.links.new(rl.outputs[socket],obj.inputs[0]);outputs.append(obj)
for j,c in enumerate(segments):
 if j%shard_count!=shard_index:continue
 d=folder/f'cue_{j:02d}';d.mkdir(exist_ok=True)
 for fo in outputs:fo.base_path=str(d)
 for f in range(c['first'],c['last']+1,step):
  target=d/f'beauty_{f:04}.jpg';albedo=d/f'albedo_{f:04}.png';normal=d/f'normal_{f:04}.png'
  if all(p.exists() and p.stat().st_size>1000 for p in (target,albedo,normal)):continue
  s.frame_set(f);s.render.filepath=str(target);bpy.ops.render.render(write_still=True)
  assert target.exists() and albedo.exists() and normal.exists()
  print('RENDERED',j,f,flush=True)
