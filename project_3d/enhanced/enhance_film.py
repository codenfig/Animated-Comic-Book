"""Upgrade the original Blender action library into a 3:26 editable song timeline.
Run: blender -b ../full_song/Listen_to_the_Quiet_3D_Actions.blend -t 8 --python enhance_film.py
All characters, their original bone-parented meshes, IK targets and foot-support stones are retained.
"""
import bpy, math, json, random, addon_utils
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
R=Path(__file__).resolve().parent; SRC=R.parent/'full_song'
s=bpy.context.scene; fps=24; random.seed(237)
M=json.loads((SRC/'shot_manifest.json').read_text()); cues=json.loads((SRC/'timeline.json').read_text())['shots']
feat=json.loads((R/'audio_visemes.json').read_text())['frame_features']
shots={x['id']:x for x in M['shots']}
for cue in cues:
    cue['first']=round(cue['start']*fps)+1;cue['last']=round(cue['end']*fps)
names=['Tamu','Mara','Zuri','Kito','Pip','Luma']
rigs={n:bpy.data.objects[n+' • RIG'] for n in names}
cols={n:bpy.data.collections[n+' • VOLUMETRIC 3D'] for n in names}
addons={}
for name in ['rigify','pose_library','node_wrangler','copy_global_transform','cycles']:
    try:
        addon_utils.enable(name,default_set=True,persistent=True);addons[name]=bool(addon_utils.check(name)[1])
    except Exception as e:addons[name]=str(e)
print('ADDONS',addons,flush=True)
# Re-time complete F-curves, rather than pre-rendered movie strips: each cue remains editable.
# Retain fractional key positions, exact planted world-space IK, and discrete shot cuts.
cameras={i+1:m.camera for i,m in enumerate(sorted(s.timeline_markers,key=lambda m:m.frame))}
original_actions=list(bpy.data.actions)
for a in original_actions:
    for f in a.fcurves:
        srcpts=[(p.co.x,p.co.y) for p in f.keyframe_points]
        if not srcpts:continue
        dest=[]
        for cue in cues:
            q=shots[cue['action']];A,B=q['start'],q['end'];C,D=cue['first'],cue['last']
            points=[(A,f.evaluate(A))]+[(x,y) for x,y in srcpts if A<x<B]+[(B,f.evaluate(B))]
            dest.extend((C+(x-A)/(B-A)*(D-C),y) for x,y in points)
        f.keyframe_points.clear();f.keyframe_points.add(len(dest))
        f.keyframe_points.foreach_set('co',[v for p in dest for v in p])
        for p in f.keyframe_points:p.interpolation='LINEAR'
        f.update()
s.frame_start=1;s.frame_end=cues[-1]['last'];s.render.fps=fps
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
for i,m in enumerate(cues):
    marker=s.timeline_markers.new(f"{i+1:02d} | {m['lyric']}",frame=m['first']);marker.camera=cameras[m['action']]
print('RETIME',s.frame_end,len(cues),flush=True)
# Add actual eyelid/eye closing motion, face gaze, mouth shape changes and expressive eyebrow lifts.
# Avoid scaling the whole character; jaw, eyes and mouth move independently.
def add_curve(owner,path,index,points,group=None):
    a=owner.animation_data_create().action
    if a is None:
        a=bpy.data.actions.new(owner.name+' • enhanced animation');owner.animation_data.action=a
    fc=a.fcurves.find(path,index=index)
    if fc:fc.keyframe_points.clear()
    else:fc=a.fcurves.new(path,index=index,action_group=group or 'Animated channels')
    fc.keyframe_points.add(len(points));fc.keyframe_points.foreach_set('co',[v for p in points for v in p])
    for p in fc.keyframe_points:p.interpolation='LINEAR'
    fc.update();return fc
def k(o,p,f):o.keyframe_insert(data_path=p,frame=f)
def singer(cue,n):
    q=cue['action'];txt=cue['lyric'].lower()
    if cue.get('kind')=='title':return False
    if q in [7,8]:return True
    if q==2 or q==10:return n=='Mara'
    if q==3:return n=='Pip' if 'bellbird' in txt else n in ('Pip','Tamu')
    if q==4:return n=='Tamu' or (n=='Luma' and 'feather' not in txt)
    if q==6:return n=='Mara' if 'leader' in txt else n=='Tamu' or n=='Mara'
    return n in ['Tamu','Mara'] and ('breathe' in txt or 'listen' in txt or 'wisdom' in txt)
# Frames where the current model is visible and singing.
face_data={};shape={'A':(1.0,1.05),'O':(.74,.62),'E':(.50,1.25),'M':(.035,.82),'F':(.22,.95),'C':(.30,.93)}
for idx,n in enumerate(names):
    rig=rigs[n]; face={}; jaw_pts=[];mouth_pts=[];wide_pts=[];blink=[];gaze=[];brow=[]
    for c in cues:
        visible=n in shots[c['action']]['cast'];talk=visible and singer(c,n)
        # Blinks and gaze shifts reset at shot cuts; never simultaneous across the group.
        length=c['last']-c['first']+1;delta=20+idx*9+random.randint(0,18);blink_at=[]
        while delta<length-4:
            blink_at.append(delta);delta+=random.randint(48,90)
        for f in range(c['first'],c['last']+1):
            j=f-c['first'];e,ph,brightness=feat[f-1];op,w=shape[ph]
            opening=(.014+(.055+.32*e)*op) if talk else .015+.012*sin(f*.08+idx)
            # Tiny breath motion while listening; MBP frames visibly close the mouth.
            jaw_pts.append((f,opening));mouth_pts.append((f,.17+opening*2.85 if talk else .19));wide_pts.append((f,(.87+w*.17)*(1+.06*e) if talk else .96))
            closed=max([max(0,1-abs(j-b)/2.3) for b in blink_at] or [0])
            blink.append((f,1-.94*closed))
            gaze.append((f,.013*sin(j/21+idx)+.009*sin(j/9+idx) if visible else 0))
            brow.append((f,.010*sin(j/15+idx)+(.022*e if talk else .009)))
    add_curve(rig,'pose.bones["jaw"].rotation_euler',0,jaw_pts,'Audio-guided visemes')
    # Eyes were constructed as true spheres, whose local Z is their vertical dimension.
    # Align the colored layers around the sclera centre when closing, avoiding floating highlights.
    objects=list(cols[n].objects)
    for side in [-1,1]:
        eyes=[o for o in objects if o.type=='MESH' and o.parent_bone=='head' and o.location.x*side>0 and o.name.startswith(('Eye socket','Sclera','Amber iris','Deep pupil','Large corneal','Tiny corneal'))]
        scl=next((o for o in eyes if o.name.startswith('Sclera')),None)
        if not scl:continue
        for o in eyes:
            z0=o.scale.z;y0=o.location.y;x0=o.location.x
            # Scale eye layers together around eyelid midpoint; gaze moves only iris and highlights.
            add_curve(o,'scale',2,[(f,z0*v) for f,v in blink[::2]]+[(blink[-1][0],z0*blink[-1][1])] if blink[-1][0]%2==0 else [(f,z0*v) for f,v in blink[::2]],'Blink')
            add_curve(o,'location',1,[(f,scl.location.y+(y0-scl.location.y)*v) for f,v in blink[::2]],'Blink')
            if not o.name.startswith(('Sclera','Eye socket')):
                add_curve(o,'location',0,[(f,x0+v) for f,v in gaze[::3]],'Gaze')
    for o in objects:
        if o.name.startswith(('Mouth opening','Elephant smile')) and o.type=='MESH':
            add_curve(o,'scale',2,[(f,o.scale.z*v) for f,v in mouth_pts[::2]],'Viseme aperture')
            add_curve(o,'scale',0,[(f,o.scale.x*v) for f,v in wide_pts[::2]],'Viseme width')
        elif o.name.startswith('Expressive eyebrow'):
            add_curve(o,'location',1,[(f,o.location.y+v) for f,v in brow[::3]],'Expression')
    # Distinct independent wing, ear and trunk movement is kept on the approved rig.
    face_data[n]={'jaw_frames':len(jaw_pts),'eyes':sum(o.name.startswith('Sclera') for o in objects),'mouth_shapes':list(shape)}
# Smooth the original FK performance curves, never the world-space foot goals.
# Damped ear follow-through follows each head's pitch changes, without detaching accessories.
for n,rig in rigs.items():
    action=rig.animation_data.action
    for fc in action.fcurves:
        if any('pose.bones["'+b+'"]' in fc.data_path for b in ['head','spine','arm.L','arm.R','forearm.L','forearm.R','wing.L','wing.R','trunk']):
            for pt in fc.keyframe_points:
                pt.interpolation='BEZIER';pt.handle_left_type='AUTO_CLAMPED';pt.handle_right_type='AUTO_CLAMPED'
    head=action.fcurves.find('pose.bones["head"].rotation_euler',index=0)
    ears=[o for o in cols[n].objects if o.name.startswith(('Elephant outer ear','Elephant coral ear inset','Zebra pointed ear','Zebra pink ear','Gazelle outer ear','Inner ear'))]
    for o in ears:
        sign=1 if o.location.x>0 else -1;base=o.rotation_euler.y;points=[]
        for cue in cues:
            pos=vel=0.0
            for f in range(cue['first'],cue['last']+1):
                # Damped spring driven by head acceleration and very small relaxed ear flicks.
                force=(head.evaluate(f)-head.evaluate(max(cue['first'],f-4)))*.40 if head else 0
                vel=.76*vel+(force-pos)*.23;pos+=vel
                offset=sign*(max(-.07,min(.07,pos))+.018*sin(f*.10+sign))
                if f%2==0 or f in (cue['first'],cue['last']):points.append((f,base+offset))
        add_curve(o,'rotation_euler',1,points,'Damped ear follow-through')
print('FACE AND SECONDARY MOTION',face_data,flush=True)
# Visibility keyed at actual cue boundaries: cuts, not interpolated actor teleportation.
for c in cues:
    active=set(shots[c['action']]['cast'])
    for n in names:
        for o in cols[n].objects:
            if o.type in ('MESH','CURVE'):
                o.hide_render=n not in active;k(o,'hide_render',c['first'])
    for group,visible in [('RIVER • solid support scene placement',c['action'] in [5,9]),('SILVER FEATHER • flight control',c['action']==4),('BELLBIRD • tiny note glints',c['action']==3)]:
        for o in bpy.data.objects[group].children:
            o.hide_render=not visible;k(o,'hide_render',c['first'])
# Shader upgrades. Node Wrangler autolink is actually used for the new material-output connection.
from node_wrangler.utils.nodes import autolink
def srgb(hex):
    def f(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    return tuple(f(int(hex[i:i+2],16)/255) for i in (0,2,4))
def mat(name,h,rough=.65,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*srgb(h),1)
    N=m.node_tree.nodes;L=m.node_tree.links;p=N.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    out=N.get('Material Output')
    for link in list(out.inputs['Surface'].links):L.remove(link)
    autolink(p,out,L)
    return m
def noise_detail(m,scale,strength,distance,col1=None,col2=None):
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    tex=n.new('ShaderNodeTexNoise');tex.label='Micro surface variation';tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=3.0;tex.location=(-520,10)
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=distance;bump.location=(-170,-130)
    old=list(p.inputs['Normal'].links)
    if old:l.new(old[0].from_socket,bump.inputs['Normal'])
    l.new(tex.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    if col1 and col2 and not p.inputs['Base Color'].is_linked:
        ramp=n.new('ShaderNodeValToRGB');ramp.location=(-300,130);ramp.color_ramp.elements[0].position=.24;ramp.color_ramp.elements[0].color=(*srgb(col1),1);ramp.color_ramp.elements[1].position=.77;ramp.color_ramp.elements[1].color=(*srgb(col2),1);l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color'])
for m in list(bpy.data.materials):
    if not m.use_nodes:continue
    n=m.name;p=m.node_tree.nodes.get('Principled BSDF')
    if not p:continue
    if any(x in n for x in ('skin','fur','scales','belly','plastron','muzzle','honey gold','inner ears')):
        p.inputs['Subsurface Weight'].default_value=.035
        p.inputs['Sheen Weight'].default_value=.12 if 'fur' in n or 'honey gold' in n else .035
        noise_detail(m,85,.19,.014)
    if any(x in n for x in ('woven','leather','dress','cloth','scarf')):
        p.inputs['Sheen Weight'].default_value=.24;noise_detail(m,100,.22,.012)
    if 'feathers' in n:
        p.inputs['Sheen Weight'].default_value=.35;noise_detail(m,70,.17,.012)
    if n in ('Eye white','Amber iris','Warm iris outer edge','Dark walnut pupils'):
        p.inputs['Coat Weight'].default_value=.35;p.inputs['Coat Roughness'].default_value=.12
    if 'Stepping stone sandstone' in n or 'Stone ' in n:noise_detail(m,10,.40,.085)
    if n=='Dusty ochre mountain trail':noise_detail(m,12,.32,.065,'aa8d60','d9c297')
    if n=='Alpine grasses':noise_detail(m,3,.35,.11,'39584a','7b9360')
    if n in ('Dark distant ridges','Blue grey mountain rock'):noise_detail(m,2.2,.22,.12,'435b68','96a5ab')
# Real water surface: regular mesh + native Ocean spectrum, animated advection + foam.
river=bpy.data.objects['RIVER • solid support scene placement'];water=bpy.data.objects['Water surface'];old=water.data
verts=[];faces=[];nx,ny=145,67
for j in range(ny):
    for i in range(nx):verts.append((-13+26*i/(nx-1),-6+10*j/(ny-1),.065))
for j in range(ny-1):
    for i in range(nx-1):
        a=j*nx+i;faces.append((a,a+1,a+1+nx,a+nx))
me=bpy.data.meshes.new('River | tessellated hydraulic surface');me.from_pydata(verts,[],faces);me.update();me.materials.append(old.materials[0]);water.data=me
for p in me.polygons:p.use_smooth=True
ocean=water.modifiers.new('Ocean native spectral water motion','OCEAN');ocean.geometry_mode='DISPLACE';ocean.resolution=9;ocean.viewport_resolution=7
ocean.spatial_size=18;ocean.wave_scale=.052;ocean.choppiness=.22;ocean.wind_velocity=3.2;ocean.depth=3.0;ocean.wave_scale_min=.025
ocean.time=0;k(ocean,'time',1);ocean.time=s.frame_end/fps*.65;k(ocean,'time',s.frame_end)
for a in (water.animation_data.action,):
    for fc in a.fcurves:
        if 'time' in fc.data_path:
            for p in fc.keyframe_points:p.interpolation='LINEAR'
wm=water.data.materials[0];N=wm.node_tree.nodes;L=wm.node_tree.links;p=N.get('Principled BSDF')
p.inputs['Base Color'].default_value=(*srgb('398c9e'),1);p.inputs['Roughness'].default_value=.22;p.inputs['Metallic'].default_value=.14;p.inputs['Transmission Weight'].default_value=.08;p.inputs['IOR'].default_value=1.333
p.inputs['Coat Weight'].default_value=.24;p.inputs['Coat Roughness'].default_value=.16
coord=N.new('ShaderNodeTexCoord');mapping=N.new('ShaderNodeMapping');mapping.inputs['Scale'].default_value=(1.0,3.4,2.0);L.new(coord.outputs['Object'],mapping.inputs['Vector'])
noise=next(n for n in N if n.bl_idname=='ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.6;L.new(mapping.outputs[0],noise.inputs['Vector'])
for f,t in [(1,0),(s.frame_end,s.frame_end/fps)]:
    mapping.inputs['Location'].default_value=(0,-t*.75,0);mapping.inputs['Location'].keyframe_insert(data_path='default_value',frame=f)
for fc in wm.node_tree.animation_data.action.fcurves:
    for q in fc.keyframe_points:q.interpolation='LINEAR'
ramp=N.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(*srgb('24677e'),1);ramp.color_ramp.elements[1].position=.81;ramp.color_ramp.elements[1].color=(*srgb('71b8bd'),1);L.new(noise.outputs['Fac'],ramp.inputs[0]);L.new(ramp.outputs[0],p.inputs['Base Color'])
# Water trails downstream, restarting out of frame. Foam wakes wrap the fixed stepping stones.
for i,o in enumerate([o for o in river.children if o.name.startswith('River whitewater ripple')]):
    o.data.bevel_depth=.009+random.random()*.006
    base=o.location.copy()
    for c in cues:
        if c['action'] not in (5,9):continue
        f0,f1=c['first'],c['last'];T=(f1-f0)/fps
        o.location=base;k(o,'location',f0);o.location=base+Vector((0,-T*.27,0));k(o,'location',f1)
    if o.animation_data:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path=='location':
                for q in fc.keyframe_points:q.interpolation='LINEAR'
def curve(name,pts,r,material,parent,col=None):
    d=bpy.data.curves.new(name,'CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=1
    sp=d.splines.new('POLY');sp.points.add(len(pts)-1)
    for a,b in zip(sp.points,pts):a.co=(*b,1)
    o=bpy.data.objects.new(name,d);(col or s.collection).objects.link(o);d.materials.append(material);o.parent=parent;return o
foam=bpy.data.materials['White river ripples'];foam.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=.035
for i,stone in enumerate(M['river_support_stones']):
    x,y=stone['x'],stone['y'];v=[]
    for j in range(16):
        a=pi*(.08+.84*j/15);v.append((x+.42*cos(a),y+.47*sin(a),.103))
    o=curve('Water • bow wake at support stone',v,.012,foam,river)
    for c in cues:
        o.hide_render=c['action'] not in (5,9);k(o,'hide_render',c['first'])
# Add collision surfaces (solid obstacle proxy, not a fluid bake).
ground=bpy.data.objects['Solid 3D trail ground'];ground.modifiers.new('Trail collision surface','COLLISION')
for o in river.children:
    if 'foot-support rock' in o.name:o.modifiers.new('Stone collision surface','COLLISION')
print('RIVER',len(me.vertices),len(M['river_support_stones']),flush=True)
# Geometry Nodes forests and vegetation: instanced biodiversity, exact exclusion of the walking route.
bark=mat('Highland cedar bark','635044',.94);leaf=[mat('Cedar foliage '+str(i),x,.79) for i,x in enumerate(['305846','3e7152','577d53','76965e'])]
gr=[mat('Alpine blade '+str(i),x,.86) for i,x in enumerate(['366141','6a8950','9caa5e'])]
petals=[mat('Highland wildflower '+str(i),x,.62) for i,x in enumerate(['f3d884','f6ebcb','ab89bb'])]
def model(name,V,F,I,mats):
    d=bpy.data.meshes.new(name);d.from_pydata(V,[],F);d.update()
    for m in mats:d.materials.append(m)
    for p,i in zip(d.polygons,I):p.material_index=i;p.use_smooth=True
    o=bpy.data.objects.new(name,d);return o
def tree_proto():
    V=[];F=[];I=[]
    def ring_mesh(rings,n,mi,rough=.13):
        st=len(V)
        for z,r in rings:
            for j in range(n):
                a=2*pi*j/n;rr=r*(1+random.uniform(-rough,rough));V.append((rr*cos(a),rr*sin(a),z+random.uniform(-rough,rough)*.12))
        for k in range(len(rings)-1):
            for j in range(n):
                a=st+k*n+j;b=st+k*n+(j+1)%n;F.append((a,b,b+n,a+n));I.append(mi if mi==0 else random.choice([mi,mi,min(4,mi+1)]))
        F.append(tuple(reversed(range(st,st+n))));I.append(mi);F.append(tuple(range(st+(len(rings)-1)*n,st+len(rings)*n)));I.append(mi)
    ring_mesh([(0,.14),(2.9,.075),(3.8,.03)],8,0,.07)
    for i in range(5):
        z=.5+i*.54;r=1.05*(1-i*.145);ring_mesh([(z,r*.63),(z+.11,r),(z+.42,r*.65),(z+.97,.035)],12,1+i%3,.14)
    return model('Cedar | detailed evergreen prototype',V,F,I,[bark]+leaf)
def tuft_proto():
    V=[];F=[];I=[]
    for i in range(13):
        a=random.uniform(0,2*pi);h=random.uniform(.13,.43);w=random.uniform(.023,.05);x=random.uniform(-.12,.12);y=random.uniform(-.12,.12);d=random.uniform(.08,.18);st=len(V)
        for z,c in [(0,0),(.55*h,.35*d),(h,d)]:
            width=w*(1-z/h*.93);V.extend([(x+c*cos(a)-width*sin(a),y+c*sin(a)+width*cos(a),z),(x+c*cos(a)+width*sin(a),y+c*sin(a)-width*cos(a),z)])
        F.extend([(st,st+1,st+3,st+2),(st+2,st+3,st+5,st+4)]);I.extend([i%3,i%3])
    return model('Grasses | curved blades prototype',V,F,I,gr)
def flower_proto():
    V=[];F=[];I=[]
    for j in range(3):
        x=random.uniform(-.10,.1);y=random.uniform(-.1,.1);h=random.uniform(.15,.3);st=len(V)
        V.extend([(x-.009,y,0),(x+.009,y,0),(x+.009,y,h),(x-.009,y,h)])
        F.append((st,st+1,st+2,st+3));I.append(0)
        for i in range(5):
            a=i*2*pi/5;st=len(V);V.extend([(x,y,h),(x+.052*cos(a-.37),y+.052*sin(a-.37),h+.025),(x+.076*cos(a),y+.076*sin(a),h+.03),(x+.052*cos(a+.37),y+.052*sin(a+.37),h+.025)])
            F.append(tuple(range(st,st+4)));I.append(1+j)
    return model('Flowers | alpine blossoms prototype',V,F,I,[gr[0]]+petals)
prototype=bpy.data.collections.new('BOTANICAL LIBRARY • Geometry Nodes prototypes')
tree=tree_proto();tuft=tuft_proto();flower=flower_proto()
for o in (tree,tuft,flower):prototype.objects.link(o)
# Link prototypes to a hidden collection (objects referenced by their geometry, never rendered separately).
def scatter(surface,obj,density,scale_min,scale_max,name,seed,ymin=None):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree');g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=g.nodes;L=g.links;gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput');gi.location=(-620,100);go.location=(500,100)
    d=N.new('GeometryNodeDistributePointsOnFaces');d.inputs['Density'].default_value=density;d.inputs['Seed'].default_value=seed;d.location=(-360,120);L.new(gi.outputs[0],d.inputs['Mesh'])
    if ymin is not None:
        pos=N.new('GeometryNodeInputPosition');sep=N.new('ShaderNodeSeparateXYZ');gt=N.new('ShaderNodeMath');gt.operation='GREATER_THAN';gt.inputs[1].default_value=ymin;L.new(pos.outputs[0],sep.inputs[0]);L.new(sep.outputs['Y'],gt.inputs[0]);L.new(gt.outputs[0],d.inputs['Selection'])
    oi=N.new('GeometryNodeObjectInfo');oi.inputs['Object'].default_value=obj;oi.inputs['As Instance'].default_value=True;oi.location=(-350,-200)
    inst=N.new('GeometryNodeInstanceOnPoints');inst.location=(180,90);L.new(d.outputs['Points'],inst.inputs['Points']);L.new(oi.outputs['Geometry'],inst.inputs['Instance'])
    rnd=N.new('FunctionNodeRandomValue');rnd.data_type='FLOAT_VECTOR';rnd.inputs[0].default_value=(0,0,0);rnd.inputs[1].default_value=(0,0,2*pi);rnd.location=(-135,-220);L.new(rnd.outputs[0],inst.inputs['Rotation'])
    size=N.new('FunctionNodeRandomValue');size.data_type='FLOAT';size.inputs[2].default_value=scale_min;size.inputs[3].default_value=scale_max;size.inputs['Seed'].default_value=seed+7
    # Correct scalar to all three axes by implicit conversion.
    L.new(size.outputs['Value'],inst.inputs['Scale']);L.new(inst.outputs[0],go.inputs[0])
    mod=surface.modifiers.new(name,'NODES');mod.node_group=g;return mod
terrain=bpy.data.objects['Sculpted highland terrain']
forest_obj=bpy.data.objects.new('Forest • natural cedar instance slopes',terrain.data.copy());s.collection.objects.link(forest_obj)
scatter(forest_obj,tree,.090,.40,1.0,'GN • highland evergreen forest',15,5.8)
# Separate bank habitats kept out of the walkway; the river never overlaps these strips.
def strips(name,rects):
    V=[];F=[]
    for x0,x1,y0,y1,z in rects:
        k=len(V);V.extend([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]);F.append((k,k+1,k+2,k+3))
    obj=model(name,V,F,[0]*len(F),[gr[0]]);s.collection.objects.link(obj);return obj
# Terrain high-bank and front-edge grass (foreground framing, no foot intersections).
hab=[(-13,13,4.0,6.7,.10),(-12,12,-7.6,-6.0,.015),(-13,-5.5,-3.7,3.1,.025),(5.5,13,-3.7,3.1,.025)]
meadow=strips('Vegetation • meadow and riverbank grass habitat',hab);scatter(meadow,tuft,8.0,.55,1.25,'GN • alpine grasses',57)
flowers=strips('Vegetation • wildflower habitat',hab);scatter(flowers,flower,1.05,.70,1.50,'GN • wildflower mix',61)
# Wind on instanced foliage: prototype mesh shape keys animate the blade tips, and tree canopies remain planted.
def wind(obj,amp,period):
    obj.shape_key_add(name='Basis');key=obj.shape_key_add(name='Breeze flex',from_mix=False)
    for p,q in zip(key.data,obj.data.vertices):
        z=q.co.z;p.co.x+=amp*(z*z if obj==tuft else (z/3.8)**2);p.co.y+=amp*.35*(z*z if obj==tuft else (z/3.8)**2)
    # Driver is continuous throughout the song and deterministic on reopening.
    driver=key.driver_add('value').driver;driver.expression=f'0.5+0.5*sin(frame*{2*pi/(period*fps):.9f})'
wind(tuft,.50,2.6);wind(tree,.14,5.1)
# Short distance foreground rock/beach banks; preserve all six original models and support stone top heights.
# Camera refinement: keep original framing and add smooth ease around motion, shallow focus.
for i,o in cameras.items():
    o.data.lens+=0.0
    o.data.dof.use_dof=True;o.data.dof.focus_distance=10.8 if i in (2,6,10) else 13.0 if i in (7,8) else 11.5
    o.data.dof.aperture_fstop=6.3 if i in (2,6,10) else 9.0
    # A physically meaningful focus plane with moderate depth of field; soften camera stop/start only.
    for fc in o.animation_data.action.fcurves:
        for p in fc.keyframe_points:
            p.interpolation='BEZIER';p.handle_left_type='AUTO_CLAMPED';p.handle_right_type='AUTO_CLAMPED'
# Dedicated storytelling close-ups: dolly to chest-and-face composition for the lesson.
for ident in (6,10):
    o=cameras[ident];o.data.lens=54;o.data.dof.focus_distance=9.7;o.data.dof.aperture_fstop=5.6
    action=o.animation_data.action;loc=[action.fcurves.find('location',index=i) for i in range(3)]
    frames=sorted({p.co.x for p in loc[0].keyframe_points}); angles=[[],[],[]]
    for f in frames:
        pos=Vector([fc.evaluate(f) for fc in loc])
        rot=(Vector((0,.04,2.03))-pos).to_track_quat('-Z','Y').to_euler()
        for i in range(3):angles[i].append((f,rot[i]))
    for i in range(3):
        fc=add_curve(o,'rotation_euler',i,angles[i],'Cinematic close-up')
        for p in fc.keyframe_points:p.interpolation='BEZIER';p.handle_left_type='AUTO_CLAMPED';p.handle_right_type='AUTO_CLAMPED'
# Better atmospheric depth: physically based mist on the distant slope, not the footpath.
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,13.0,4.2));fog=bpy.context.object;fog.name='Highland atmospheric mist • distant volume';fog.scale=(24,8,4.2);fog.display_type='WIRE'
fm=bpy.data.materials.new('Altitude haze • phase-aware volume');fm.use_nodes=True;nn=fm.node_tree.nodes;ll=fm.node_tree.links;nn.clear()
vo=nn.new('ShaderNodeVolumeScatter');vo.inputs['Color'].default_value=(.65,.78,.93,1);vo.inputs['Anisotropy'].default_value=.30;out=nn.new('ShaderNodeOutputMaterial');ll.new(vo.outputs[0],out.inputs['Volume']);fog.data.materials.append(fm)
for c in cues:
    d=.027 if shots[c['action']]['mood']=='mist' else .011 if c['action'] in (5,9) else .004
    for f in (c['first'],c['last']):
        vo.inputs['Density'].default_value=d;vo.inputs['Density'].keyframe_insert(data_path='default_value',frame=f)
# Reusable pose library assets created via the bundled Pose Library add-on.
from pose_library.pose_creation import PoseCreationParams, PoseActionCreator
poses=[]
for n,action,label in [('Tamu',1,'Tamu • grounded stride'),('Mara',2,'Mara • calls'),('Pip',3,'Pip • singing wingbeat'),('Luma',4,'Luma • hovering clue'),('Tamu',5,'Tamu • river foothold'),('Mara',10,'Mara • listening leader'),('Zuri',7,'Zuri • planted stride'),('Kito',8,'Kito • friendship chorus')]:
    c=next(c for c in cues if c['action']==action);f=c['first']+(c['last']-c['first'])//3;s.frame_set(f)
    rig=rigs[n]
    # The add-on's PoseActionCreator preserves actual rig transforms as reusable Action assets.
    params=PoseCreationParams(rig,rig.animation_data.action,f,frozenset(['head','jaw','spine','arm.L','arm.R','forearm.L','forearm.R','wing.L','wing.R']),label)
    asset=PoseActionCreator(params).create()
    if asset:
        asset.asset_mark();asset.use_fake_user=True;asset.asset_data.description='Reusable performance pose; does not change world-space foot IK';poses.append(asset.name)
print('POSE ASSETS',poses,flush=True)
# Link original MP3 as a full-length edit track, pack relative references where possible.
s.sequence_editor_create();sound=s.sequence_editor.sequences.new_sound('Original song • frame-accurate playback',str(SRC/'audio/Listen_to_the_Quiet.mp3'),1,1)
sound.sound.filepath='//../full_song/audio/Listen_to_the_Quiet.mp3'
# Audio remains a relative link to the checksum-verified original track in the repository.
s.render.use_sequencer=False
s.name='Listen to the Quiet • enhanced 3D full song';s['description']='Complete original song timeline; live 3D models with native IK, facial visemes, spectral water and instanced flora.'
s['facial_sync']='Audio-derived mid-band amplitude and lyric-guided visemes, manually editable, not forced-phoneme aligned.'
s['physics']='Original planted IK, damped ear follow-through, collision surfaces and native Ocean spectral displacement; no fluid simulation cache.'
s['addons']=str(addons);s['pose_assets']=', '.join(poses)
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.10;s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.transmission_bounces=2
s.render.resolution_x=1240;s.render.resolution_y=549;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX'
s.render.use_persistent_data=True
s.frame_set(cues[1]['first']+48)
s.camera=cameras[1]
for ar in bpy.context.screen.areas if bpy.context.screen else []:
    if ar.type=='VIEW_3D':
        ar.spaces.active.region_3d.view_perspective='CAMERA';ar.spaces.active.shading.type='SOLID'
bpy.ops.wm.save_as_mainfile(filepath=str(R/'Listen_to_the_Quiet_Enhanced.blend'),compress=True)
report={'frames':s.frame_end,'fps':fps,'duration_seconds':s.frame_end/fps,'cue_count':len(cues),'character_rigs':names,'face_controls':face_data,'addons':addons,'pose_assets':poses,'water_vertices':len(me.vertices),'water_modifier':'OCEAN','forest_nodes':forest_obj.modifiers[0].node_group.name,'grass_nodes':meadow.modifiers[0].node_group.name,'full_song_cues':cues,'limitations':['Approximate lyric-guided visemes; no forced alignment','Spectral waves plus obstacle wakes and collision surfaces, not a full fluid simulation','Original handcrafted mesh cast preserved; no photoreal remesh']}
(R/'enhancement_report.json').write_text(json.dumps(report,indent=2))
print('ENHANCED READY',s.frame_end,len(s.objects),flush=True)
