"""Render 3D story scenes at 8 authored samples per second (with later 24fps interpolation).
The beauty, diffuse albedo and normal planes all come from evaluated Blender meshes.
Use SHOTS=1,2,3,... to render a subset; already rendered triples are skipped.
"""
import bpy, json, os
from pathlib import Path
s=bpy.context.scene;ROOT=Path(bpy.data.filepath).parent;M=json.loads((ROOT/'shot_manifest.json').read_text())
s.cycles.use_denoising=False;s.cycles.samples=int(os.environ.get('SAMPLES','4'));s.cycles.use_adaptive_sampling=False;s.cycles.max_bounces=3
s.render.use_persistent_data=True;s.render.resolution_x=768;s.render.resolution_y=340;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
s.view_layers[0].cycles.denoising_store_passes=True
s.use_nodes=True;nodes=s.node_tree.nodes;nodes.clear();r=nodes.new('CompositorNodeRLayers');out=nodes.new('CompositorNodeComposite');s.node_tree.links.new(r.outputs['Image'],out.inputs[0])
outputs=[]
for name,socket in [('albedo','Denoising Albedo'),('normal','Denoising Normal')]:
 fo=nodes.new('CompositorNodeOutputFile');fo.file_slots[0].path=name+'_';fo.format.file_format='PNG';fo.format.color_mode='RGB';fo.format.color_depth='8';fo.format.compression=15
 s.node_tree.links.new(r.outputs[socket],fo.inputs[0]);outputs.append(fo)
all_names=['Tamu','Mara','Zuri','Kito','Pip','Luma']
wanted=set(int(x) for x in os.environ.get('SHOTS',','.join(str(x) for x in range(1,11))).split(','))
for shot in M['shots']:
 if shot['id'] not in wanted:continue
 folder=ROOT/'frames'/f"shot_{shot['id']:02d}";folder.mkdir(parents=True,exist_ok=True)
 for fo in outputs:fo.base_path=str(folder)
 for n in all_names:
  for o in bpy.data.collections[n+' • VOLUMETRIC 3D'].objects:
   if o.type in ('MESH','CURVE'):o.hide_render=n not in shot['cast']
 for group,active in [('RIVER • solid support scene placement',shot['id'] in (5,9)),('SILVER FEATHER • flight control',shot['id']==4),('BELLBIRD • tiny note glints',shot['id']==3)]:
  for o in bpy.data.objects[group].children:o.hide_render=not active
 for i,f in enumerate(range(shot['start'],shot['end']+1,3)):
  target=folder/f'beauty_{f:04}.jpg'
  albedo=folder/f'albedo_{f:04}.png';normal=folder/f'normal_{f:04}.png'
  if target.is_file() and target.stat().st_size>1000 and albedo.is_file() and normal.is_file():continue
  s.frame_set(f);s.render.filepath=str(target);bpy.ops.render.render(write_still=True)
  assert albedo.exists() and normal.exists(),(albedo,normal)
  print('FRAME_READY',shot['id'],i+1,48,flush=True)
 print('SHOT_RENDERED',shot['id'],flush=True)
