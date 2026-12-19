"""Inspect actual evaluated rig and lowest visible foot surface."""
import bpy, json
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
report={}
for name in ('Tamu','Mara','Zuri','Kito'):
    rig=bpy.data.objects[name+' • RIG'];col=bpy.data.collections[name+' • VOLUMETRIC 3D']
    results=[]
    for f in range(1,97,3):
        s.frame_set(f);bpy.context.view_layer.update()
        for side in ['L','R']:
            target=bpy.data.objects[name+' • '+side+' sole IK goal']
            ankle=rig.matrix_world @ rig.pose.bones['shin.'+side].tail
            foot=[o for o in col.objects if o.parent_bone=='foot.'+side and o.type=='MESH']
            min_z=min((o.matrix_world@v.co).z for o in foot for v in o.data.vertices)
            results.append({'frame':f,'side':side,'ankle_error':(ankle-target.location).length,'target_z':target.location.z,'min_sole_z':min_z})
    scale=rig.scale.x;stance=[p for p in results if abs(p['target_z']-.19*scale)<.0001]
    report[name]={'samples':len(results),'stance_samples':len(stance),'ankle_error_max':max(p['ankle_error'] for p in results),'stance_min_max':[min(p['min_sole_z'] for p in stance),max(p['min_sole_z'] for p in stance)]}
print(json.dumps(report,indent=2))
Path(bpy.data.filepath).with_name('rig_check.json').write_text(json.dumps(report,indent=2))
