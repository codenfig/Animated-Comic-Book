"""Inspect the saved .blend itself: audio, camera markers, mouth keys, instancing and water deformation."""
import bpy,json,math,statistics
from pathlib import Path
r=Path(bpy.data.filepath).parent;s=bpy.context.scene
report=json.loads((r/'enhancement_report.json').read_text())
river_cue=next(c for c in report['full_song_cues'] if c['action']==5)
water=bpy.data.objects['Water surface'];arrays=[];ninst=[];cam=[]
for f in (river_cue['first']+20,river_cue['first']+44):
 s.frame_set(f);d=bpy.context.evaluated_depsgraph_get();e=water.evaluated_get(d);mesh=e.to_mesh()
 arrays.append([float((e.matrix_world@v.co).z) for v in mesh.vertices]);ninst.append(sum(i.is_instance for i in d.object_instances));cam.append(s.camera.name);e.to_mesh_clear()
assert len(arrays[0])==len(arrays[1])>100
diff=[abs(a-b) for a,b in zip(*arrays)]
audio=s.sequence_editor.sequences_all[0];path=Path(bpy.path.abspath(audio.sound.filepath))
faces={}
for n in report['character_rigs']:
 rig=bpy.data.objects[n+' • RIG'];fc=rig.animation_data.action.fcurves.find('pose.bones["jaw"].rotation_euler',index=0)
 faces[n]={'keyframes':len(fc.keyframe_points),'min':min(p.co.y for p in fc.keyframe_points),'max':max(p.co.y for p in fc.keyframe_points)}
assert all(x['keyframes']==s.frame_end for x in faces.values())
info=dict(frame_end=s.frame_end,fps=s.render.fps,camera_markers=len(s.timeline_markers),audio_valid=path.exists(),audio_name=path.name,audio_strip_frames=audio.frame_final_duration,pose_assets=[a.name for a in bpy.data.actions if a.asset_data],water_vertex_count=len(diff),water_in_motion_vertices=sum(v>.0001 for v in diff),water_max_surface_delta=max(diff),water_max_height=max(max(a) for a in arrays),support_top=.31,geometry_instances=ninst,facial_channels=faces,cameras=cam)
assert info['audio_valid'] and info['camera_markers']==31 and info['water_in_motion_vertices']>0 
assert info['water_max_height']<.31
(r/'effects_verification.json').write_text(json.dumps(info,indent=2));print(info,flush=True)
