"""Extract the exact keyframed Blender rig transforms for the fast 2D action-cache renderer."""
import bpy,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
# Retrieve all image references and solid material colors for the 2D compositor.
data=[]
for s in sorted(bpy.data.scenes,key=lambda s:s.name):
    if not s.name.startswith('ACTION'):continue
    bpy.context.window.scene=s
    objs=[]
    for o in s.objects:
        if o.type!='MESH':continue
        m=o.data.materials[0]; nodes=m.node_tree.nodes
        tex=next((n for n in nodes if n.type=='TEX_IMAGE'),None)
        poly=o.data.polygons[0]
        verts=[list(o.data.vertices[i].co) for i in poly.vertices]
        a=dict(name=o.name,verts=verts)
        if tex:
            a['texture']=str(Path(bpy.path.abspath(tex.image.filepath)).relative_to(ROOT))
            a['uv']=[list(o.data.uv_layers.active.data[i].uv) for i in poly.loop_indices]
        else:
            em=next(n for n in nodes if n.type=='EMISSION')
            mix=next((n for n in nodes if n.type=='MIX_SHADER'),None)
            a['color']=list(em.inputs[0].default_value)[:3]+[float(mix.inputs[0].default_value) if mix else 1.0]
        objs.append((o,a))
    frames=[]
    for f in range(1,s.frame_end+1):
        s.frame_set(f);bpy.context.view_layer.update()
        frames.append([[round(float(v),7) for row in o.matrix_world for v in row] for o,a in objs])
    data.append(dict(name=s.name,frames=frames,objects=[a for o,a in objs],fps=s.render.fps))
    print('EXPORT',s.name,len(frames),len(objs))
(ROOT/'action_poses.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')
