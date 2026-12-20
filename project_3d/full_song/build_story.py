"""Build a complete collection of 3D action shots using the approved rigged cast.
Run with the prototype .blend open:
  blender -b ../project_3d/Listen_to_the_Quiet_3D_Cast.blend --python build_story.py
Actual 3D geometry, armatures and planted world-space foot goals, not moving sprites.
"""
import bpy, math, json, random
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
from math import sin,cos,pi
ROOT=Path(__file__).resolve().parent
s=bpy.context.scene;s.name='Listen to the Quiet • 3D story action shots'
FPS=24;DURATION=6;N=FPS*DURATION
s.render.fps=FPS;s.frame_start=1;s.frame_end=10*N
s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=False;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
s.render.resolution_x=1240;s.render.resolution_y=549;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
for m in list(s.timeline_markers):s.timeline_markers.remove(m)
names=['Tamu','Mara','Zuri','Kito','Pip','Luma']
rigs={n:bpy.data.objects[n+' • RIG'] for n in names}
hip={'Tamu':.26,'Mara':.29,'Zuri':.205,'Kito':.21,'Pip':.18,'Luma':.17}
for n,rig in rigs.items():
    rig.animation_data_clear()
    rig.rotation_mode='XYZ'
    for b in rig.pose.bones:
        b.rotation_mode='XYZ';b.rotation_euler=(0,0,0);b.location=(0,0,0)
    for side in ['L','R']:
        for suffix in ['sole IK goal','knee direction']:
            o=bpy.data.objects.get(n+' • '+side+' '+suffix)
            if o:o.animation_data_clear()
# Clear original prototype cameras; source geometry and shaders remain unmodified.
for o in list(s.objects):
    if o.type=='CAMERA':bpy.data.objects.remove(o,do_unlink=True)
random.seed(414)
def mat(n,h,rough=.5,metal=0,emit=0):
    def lin(a):return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
    c=tuple(lin(int(h[i:i+2],16)/255) for i in (0,2,4));m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if emit:p.inputs['Emission Color'].default_value=m.diffuse_color;p.inputs['Emission Strength'].default_value=emit
    return m
stone=[mat('Stepping stone sandstone '+str(i),h,.87) for i,h in enumerate(['998e76','bca58a','7f8f84','ae9778','899b98'])]
water=mat('Clear blue mountain stream','347f9c',.31,.1)
p=water.node_tree.nodes.get('Principled BSDF');NODES=water.node_tree.nodes;L=water.node_tree.links
noise=NODES.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.1;noise.inputs['Detail'].default_value=2.5
bump=NODES.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.085;L.new(noise.outputs['Fac'],bump.inputs['Height']);L.new(bump.outputs[0],p.inputs['Normal'])
foam=mat('White river ripples','d0edf0',.36,0,.08)
silver=mat('Silver clue feather','d1e4f0',.24,.55,.13);shaftmat=mat('Feather shaft silver','8fa5b5',.38,.38)
gold=mat('Bellbird sound glint','ffe19a',.25,.38,.6)
def empty(n,loc=(0,0,0)):
    o=bpy.data.objects.new(n,None);s.collection.objects.link(o);o.location=loc;o.empty_display_type='PLAIN_AXES';o.empty_display_size=.16;o.hide_render=True;return o
river=empty('RIVER • solid support scene placement')
feather=empty('SILVER FEATHER • flight control')
notes=empty('BELLBIRD • tiny note glints')
def mesh(n,vs,faces,material,parent=None,smooth=False):
    d=bpy.data.meshes.new(n);d.from_pydata(vs,[],faces);d.update();o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.data.materials.append(material);o.parent=parent
    if smooth:
        for p in d.polygons:p.use_smooth=True
    return o
def ell(n,loc,size,m,parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=loc);o=bpy.context.object;o.name=n;o.scale=size;o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    o.parent=parent;return o
def curve(n,pts,r,m,parent=None):
    d=bpy.data.curves.new(n,'CURVE');d.dimensions='3D';d.resolution_u=2;d.bevel_depth=r;d.bevel_resolution=1;sp=d.splines.new('POLY');sp.points.add(len(pts)-1)
    for a,b in zip(sp.points,pts):a.co=(*b,1)
    o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.data.materials.append(m);o.parent=parent;return o
# Actual river plane lies above the trail in the river shot. Walkers' feet
# land exactly on solid flat stone tops (z=.31), never on the water.
mesh('Water surface',[(-13,-6,.045),(13,-6,.045),(13,4,.045),(-13,4,.045)],[(0,1,2,3)],water,river)
ROCK_Z=.31
def stone_mesh(name,cx,cy,rx,ry,top=ROCK_Z):
    n=11;verts=[];angles=[2*pi*i/n for i in range(n)]
    factors=[random.uniform(.93,1.07) for i in range(n)]
    for z,scl in [(.022,1.05),(.13,1.12),(top,1)]:
        for k,a in enumerate(angles):
            verts.append((cx+rx*scl*factors[k]*cos(a),cy+ry*scl*factors[k]*sin(a),z))
    faces=[tuple(reversed(range(n)))]
    for row in range(2):
        for j in range(n):faces.append((row*n+j,row*n+(j+1)%n,(row+1)*n+(j+1)%n,(row+1)*n+j))
    faces.append(tuple(range(2*n,3*n)))
    o=mesh(name,verts,faces,random.choice(stone),river)
    return o
# River water ripples are modeled as short 3D curves, not images.
for j in range(46):
    x=random.uniform(-6.2,6.2);y=random.uniform(-4.2,3.7);w=random.uniform(.09,.36)
    curve('River whitewater ripple',[(x-w,y,.058),(x,y+.055,.061),(x+w,y,.058)],.011,foam,river)
for j in range(13):
    x=random.choice([-1,1])*random.uniform(3.4,6.4);y=random.uniform(-3,3.6)
    stone_mesh('Scattered river boulder',x,y,random.uniform(.28,.62),random.uniform(.24,.48),random.uniform(.13,.27))
# Stance target generation shared by geometry and animation below.
# Plant targets are fixed world XY for the whole stance; swing lifts on a smooth arc.
def walker_foot(start,heading,speed,period,phase,offset,side_idx,t,scale,basez,lift=.15):
    forward=Vector((sin(heading),-cos(heading),0));side=Vector((cos(heading),sin(heading),0))
    # sgn=1 is anatomical left (local +X).
    sign=1 if side_idx==0 else -1;stance=.64
    q=t/period+phase/(2*pi)+side_idx*.5;cy=math.floor(q);u=q-cy
    x=start+forward*(speed*t)+side*(sign*offset*scale)+forward*(speed*period*(stance*.5-u)+.005*scale)
    if u>=stance:
        v=(u-stance)/(1-stance);x+=forward*(speed*period*(v*v*(3-2*v)));lz=lift*scale*sin(pi*v)**1.20;plant=False
    else:lz=0;plant=True
    x.z=basez+.19*scale+lz
    return x,plant,cy
river_specs={
 'Tamu':dict(pos=(-1.13,1.55),head=.02,speed=.48,period=1.66,phase=.08),
 'Mara':dict(pos=(1.13,1.72),head=.02,speed=.48,period=1.66,phase=2.98)}
SUPPORT_STONES=[]
for n,d in river_specs.items():
    sca=rigs[n].scale.x
    start=Vector((*d['pos'],ROCK_Z));forward=Vector((sin(d['head']),-cos(d['head']),0))
    seen=set()
    for f in range(-30,N+31):
        t=f/FPS
        for j in [0,1]:
            x,pl,cy=walker_foot(start,d['head'],d['speed'],d['period'],d['phase'],hip[n],j,t,sca,ROCK_Z)
            if pl and (j,cy) not in seen:
                seen.add((j,cy));c=x+forward*.10*sca
                stone_mesh(n+' • foot-support rock '+str(j)+' '+str(cy),c.x,c.y,.335*sca,.385*sca)
                SUPPORT_STONES.append(dict(character=n,side=j,cycle=cy,x=round(c.x,6),y=round(c.y,6),top=ROCK_Z))
# Feather: sculpted lens-like plume and independent barbs in three dimensions.
pts=[(0,0,-.32),(-.11,0,-.20),(-.16,0,-.02),(-.145,0,.14),(-.075,0,.29),(.035,0,.41),(.115,0,.24),(.16,0,.08),(.10,0,-.10),(.02,0,-.26)]
vs=[]
for y in [-.017,.017]:
    vs.extend((x,y,z) for x,_,z in pts)
k=len(pts);faces=[tuple(range(k-1,-1,-1)),tuple(range(k,2*k))]
faces.extend((i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k))
mesh('Sculpted silver feather plume',vs,faces,silver,feather)
curve('Silver central feather rachis',[(0,-.025,-.39),(.005,-.025,0),(.035,-.025,.38)],.014,shaftmat,feather)
for j in range(7):
    z=-.18+j*.075
    for side in [-1,1]:
        curve('Fine feather barb',[(.01,-.03,z),(side*(.12*(1-abs(z-.05)) ),-.029,z+.12)],.006,shaftmat,feather)
# Small note-shaped 3D glints near the bird's moving beak.
for i,(x,y,z) in enumerate([(0,0,0),(.23,-.03,.23),(.46,.01,.40)]):
    ell('Bellbird musical note head',(x,y,z),(.062,.035,.043),gold,notes)
    curve('Bellbird musical note stem',[(x+.05,y,z),(x+.05,y,z+.16),(x+.11,y,z+.13)],.012,gold,notes)
# A warmer sunrise light for the final friendship shots.
keylight=bpy.data.objects['Warm mountain key'];fill=bpy.data.objects['Cool sky fill'];rim=bpy.data.objects['Golden rim'];sun=bpy.data.objects['Afternoon directional sunlight']
def k(obj,prop,f):obj.keyframe_insert(data_path=prop,frame=f)
def pose(b,e,f):
    b.rotation_mode='XYZ';b.rotation_euler=e;k(b,'rotation_euler',f)
def aim(b,d,f):
    rot=b.bone.matrix_local.to_quaternion()
    local=rot.inverted()@Vector(d).normalized()
    q=Vector((0,1,0)).rotation_difference(local)
    b.rotation_mode='XYZ';b.rotation_euler=q.to_euler();k(b,'rotation_euler',f)
def cam(name,loc,target,lens):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;return o
# Each shot is six seconds of freshly animated 3D action. The edit uses these
# as separate sequences and retimes chorus/verse lines to the song's duration.
def C(n,x,y,mode,head=.18,speed=0,phase=0,period=1.38,z=0):
    return dict(n=n,pos=(x,y),mode=mode,head=head,speed=speed,phase=phase,period=period,z=z)
# camera locations/targets designed for the 1240x549 comic artwork region.
group=[C('Zuri',-4.55,.52,'walk',.29,.36,.8),C('Tamu',-2.53,.0,'walk',.29,.36,1.8),C('Mara',-.24,-.20,'walk',.29,.36,.0),C('Kito',2.02,.22,'walk',.29,.36,2.9),C('Pip',4.0,.64,'fly',.14,.21,1.9,z=1.18),C('Luma',4.84,-.04,'fly',.16,.19,3.1,z=1.70)]
celebrate=[C('Zuri',-4.53,.65,'sing',.20,0,.9),C('Tamu',-2.55,.0,'sing',.20,0,1.9),C('Mara',-.26,-.22,'sing',.15,0,.5),C('Kito',2.0,.3,'sing',.12,0,2.7),C('Pip',4.0,.55,'flysing',.14,0,1.4,z=1.18),C('Luma',4.85,-.10,'flysing',.18,0,2.6,z=1.60)]
river_cast=[C(n,d['pos'][0],d['pos'][1],'step',d['head'],d['speed'],d['phase'],d['period'],ROCK_Z) for n,d in river_specs.items()]
shots=[
 dict(name='01 Mist • walking into the mountain',cast=[C('Tamu',-1.27,.0,'walk',.35,.40,.5),C('Mara',1.23,.22,'walk',.35,.40,2.6)],cam=((3.2,-12.0,4.1),(0,-.72,1.65),44),endcam=((3.5,-11.6,4.0),(.18,-1.1,1.68)),mood='mist'),
 dict(name='02 Mara calls into the echoes',cast=[C('Tamu',-1.18,.05,'listen',-.08,0,.8),C('Mara',1.20,.15,'call',.12,0,0)],cam=((.5,-9.2,3.0),(0,0,1.68),40),endcam=((1.1,-9.0,3.0),(0,0,1.68)),mood='mist'),
 dict(name='03 Bellbird • listening quietly',cast=[C('Tamu',-1.40,.0,'listen',-.16,0,.6),C('Mara',.81,.13,'listen',.10,0,2.1),C('Pip',2.8,.35,'flysing',-.16,0,1.5,z=1.35)],cam=((.6,-11.3,3.5),(.49,0,1.8),43),endcam=((-.2,-10.9,3.4),(.50,0,1.8)),mood='clear',notes=True),
 dict(name='04 Silver feather • a quiet clue',cast=[C('Tamu',-1.30,-.06,'reach',.07,0,.5),C('Mara',1.13,.12,'listen',-.08,0,2.3),C('Luma',2.85,.25,'fly',.14,0,1.1,z=1.60)],cam=((-1.0,-11.2,3.45),(.45,-.1,1.75),43),endcam=((-.25,-10.8,3.4),(.45,-.15,1.74)),mood='clear',feather=True),
 dict(name='05 Crossing the stepping stones • wide',cast=river_cast,cam=((4.15,-10.9,5.2),(0,-.10,1.7),40),endcam=((4.35,-10.6,5.1),(0,-.75,1.7)),mood='river',river=True),
 dict(name='06 Mara and Tamu share the lesson',cast=[C('Tamu',-1.23,.12,'talk',-.22,0,.6),C('Mara',1.16,.12,'respond',.25,0,1.4)],cam=((1.3,-9.6,3.4),(0,.03,1.68),43),endcam=((.4,-9.1,3.3),(0,.03,1.70)),mood='warm'),
 dict(name='07 Friends walk to the summit',cast=group,cam=((2.0,-15.0,4.7),(.1,-.72,1.70),37),endcam=((2.6,-14.8,4.6),(.32,-1.10,1.68)),mood='warm'),
 dict(name='08 Friendship chorus and final celebration',cast=celebrate,cam=((1.0,-15.1,4.75),(.12,-.10,1.74),37),endcam=((-.7,-15.8,4.9),(.1,.0,1.75)),mood='gold'),
 dict(name='09 Stone tones • closer crossing',cast=river_cast,cam=((-3.8,-9.5,4.7),(0,.05,1.65),39),endcam=((-3.1,-9.6,4.5),(0,-.72,1.65)),mood='river',river=True),
 dict(name='10 Mara smiles • a leader listens',cast=[C('Tamu',-1.24,.11,'listen',-.17,0,.2),C('Mara',1.17,.12,'leader',.20,0,1.0)],cam=((-1.15,-9.25,3.6),(0,.07,1.68),42),endcam=((-1.45,-9.0,3.48),(0,.06,1.70)),mood='gold')
]
# Keep foot targets as independent world-space empties; a stationary target
# and a level foot COPY_ROTATION constraint hold both heel and sole to a surface.
def animate_actor(d,st):
    n=d['n'];arm=rigs[n];S=arm.scale.x;pb=arm.pose.bones;fly=n in ('Pip','Luma')
    heading=d['head'];speed=d['speed'];period=d['period'];phase=d['phase'];mode=d['mode'];base=d['z']
    start=Vector((*d['pos'],base));forward=Vector((sin(heading),-cos(heading),0));sidev=Vector((cos(heading),sin(heading),0))
    walk=mode in ('walk','step')
    footrot={side:(Quaternion((0,0,1),heading) @ arm.data.bones['foot.'+side].matrix_local.to_quaternion()) for side in ['L','R']}
    for i in list(range(0,N,3))+[N-1]:
        f=st+i;t=i/FPS;p=2*pi*t/period+phase
        arm.rotation_euler=(0,0,heading);k(arm,'rotation_euler',f)
        loc=start+forward*(speed*t)
        if fly:loc.z=base+.105*sin(t*3.8+phase)
        arm.location=loc;k(arm,'location',f)
        pb['pelvis'].location=(0,-.054-.017*(1-cos(2*p)) if walk else -.043-.008*sin(t*2.1+phase),0);k(pb['pelvis'],'location',f)
        pose(pb['spine'],(.025*sin(t*3),0,.035*sin(p) if walk else .025*sin(t*2+phase)),f)
        # More specific gestures per lyric/story beat.
        speaking=mode in ('call','sing','flysing','leader') or mode=='talk' and t<3.2 or mode=='respond' and t>=2.8
        if mode=='listen':headpose=(.060*sin(t*2.6)+.05,.08*sin(t*1.9+phase),.13*sin(t*2.1+phase))
        elif mode=='leader':headpose=(.12*sin(t*2.4),.06*sin(t*2),.12*sin(t*2+.5))
        elif mode=='reach':headpose=(-.07-.035*sin(t*2.0),.06*sin(t*1.7),.13*sin(t*1.8))
        else:headpose=(.06*sin(t*2.5),.06*sin(t*2+phase),.1*sin(p*.55))
        pose(pb['head'],headpose,f)
        pose(pb['jaw'],(.32*(.32+.68*abs(sin(t*2*pi*3.25+phase))) if speaking else .025+.025*sin(t*2+phase),0,0),f)
        if n=='Mara':pose(pb['trunk'],(.12*sin(t*3)+(.16 if mode=='call' else 0),.09*sin(t*2.8),.07*sin(t*4)),f)
        for j,(side,sgn) in enumerate([('L',1),('R',-1)]):
            q=p+j*pi
            if walk:
                pose(pb['arm.'+side],(.38*sin(q),0,sgn*.055),f);pose(pb['forearm.'+side],(.18+.13*sin(q),0,0),f)
            elif mode=='call':
                aim(pb['arm.'+side],(sgn*(.75+.18*sin(t*3)), -.27, .42+.28*sin(t*2.1)),f);pose(pb['forearm.'+side],(.58+.20*sin(t*4),0,sgn*.12),f)
            elif mode=='reach' and j==0:
                aim(pb['arm.'+side],(.58,-.62,.22+.12*sin(t*2)),f);pose(pb['forearm.'+side],(.37+.15*sin(t*2),0,0),f)
            elif mode=='listen' and j==1:
                aim(pb['arm.'+side],(-.32,-.27,.24+.1*sin(t*2.4)),f);pose(pb['forearm.'+side],(.82+.1*sin(t*2),0,-.10),f)
            elif speaking and (j==int(t/2)%2 or mode=='sing'):
                aim(pb['arm.'+side],(sgn*(.60+.13*sin(t*2+phase)),-.34,.07+.18*sin(t*3+phase)),f);pose(pb['forearm.'+side],(.40+.22*sin(t*3+phase),0,sgn*.08),f)
            else:
                pose(pb['arm.'+side],(.10*sin(t*2+phase),0,sgn*.065),f);pose(pb['forearm.'+side],(.14+.09*sin(t*2),0,0),f)
            if fly:
                pose(pb['wing.'+side],(.18*sin(t*2*pi*2.3+phase),sgn*.70*sin(t*2*pi*2.45+phase),sgn*.13*sin(t*2*pi*2.45)),f)
                pose(pb['thigh.'+side],(.17*sin(q),0,0),f);pose(pb['shin.'+side],(.17,0,0),f)
            else:
                tar=bpy.data.objects[n+' • '+side+' sole IK goal'];pole=bpy.data.objects[n+' • '+side+' knee direction']
                if walk:plant,pl,cy=walker_foot(start,heading,speed,period,phase,hip[n],j,t,S,base,.15 if mode=='step' else .145)
                else:
                    plant=start+sidev*(sgn*hip[n]*S)+forward*.005*S;plant.z=base+.19*S
                tar.location=plant;tar.rotation_mode='QUATERNION';tar.rotation_quaternion=footrot[side];k(tar,'location',f);k(tar,'rotation_quaternion',f)
                pole.location=loc+sidev*(sgn*hip[n]*S)+forward*.90*S+Vector((0,0,.64*S));k(pole,'location',f)
def hidden_actor(n,st):
    a=rigs[n];a.location=(85+names.index(n)*4,85,-38);k(a,'location',st);k(a,'location',st+N-1)
    for side in ['L','R']:
        tar=bpy.data.objects.get(n+' • '+side+' sole IK goal');pole=bpy.data.objects.get(n+' • '+side+' knee direction')
        if tar:tar.location=a.location+Vector((0,0,.19*a.scale.x));k(tar,'location',st);k(tar,'location',st+N-1)
        if pole:pole.location=a.location+Vector((0,-1,.65));k(pole,'location',st);k(pole,'location',st+N-1)
def atmosphere(mood,st):
    colors={
    'mist':((.68,.81,1),.90,(.91,.94,1),.85,(.80,.88,1),.88,1.0),
    'clear':((1,.88,.72),1,(.70,.84,1),1,(1,.82,.57),1,1.55),
    'river':((1,.92,.79),1,(.69,.88,1),1.12,(.93,.85,.67),1,1.40),
    'warm':((1,.73,.47),1.18,(.78,.88,1),.87,(1,.68,.37),1.3,1.65),
    'gold':((1,.69,.39),1.22,(.75,.87,1),.84,(1,.57,.27),1.44,1.80)}
    a,b,c,d,e,f,g=colors[mood]
    for obj,col,power in [(keylight,a,1150*b),(fill,c,850*d),(rim,e,1100*f),(sun,e,g)]:
        obj.data.color=col;obj.data.energy=power
        for frame in [st,st+N-1]:k(obj.data,'color',frame);k(obj.data,'energy',frame)
def show_prop(root,active,st,position=(0,0,0)):
    root.location=position if active else (0,0,-50);k(root,'location',st);k(root,'location',st+N-1)
for idx,shot in enumerate(shots):
    st=idx*N+1;end=st+N-1
    cast={x['n']:x for x in shot['cast']}
    for n in names:
        if n in cast:animate_actor(cast[n],st)
        else:hidden_actor(n,st)
    atmosphere(shot['mood'],st)
    show_prop(river,shot.get('river',False),st)
    show_prop(feather,False,st);show_prop(notes,False,st)
    if shot.get('feather'):
        for i in list(range(0,N,3))+[N-1]:
            t=i/FPS;f=st+i
            feather.location=(.35-.57*(t/6)+.13*sin(t*2.1),-.44-.08*sin(t*1.5),2.72-.125*t+.12*sin(t*2));feather.rotation_euler=(.21*sin(t*2.1),.35*sin(t*2.5),.30*sin(t*3));k(feather,'location',f);k(feather,'rotation_euler',f)
    if shot.get('notes'):
        for i in list(range(0,N,3))+[N-1]:
            t=i/FPS;f=st+i;notes.location=(2.92+.08*sin(t*2),-.19,3.15+.1*sin(t*3.8+1.5));notes.scale=(.9+.12*sin(t*3),)*3;k(notes,'location',f);k(notes,'scale',f)
    loc,target,lens=shot['cam'];o=cam('CAM '+shot['name'],loc,target,lens)
    k(o,'location',st);k(o,'rotation_euler',st)
    loc2,target2=shot['endcam'];o.location=loc2;o.rotation_euler=(Vector(target2)-o.location).to_track_quat('-Z','Y').to_euler();k(o,'location',end);k(o,'rotation_euler',end)
    marker=s.timeline_markers.new(shot['name'],frame=st);marker.camera=o
    print('SHOT READY',idx+1,shot['name'],flush=True)
# Linear per-sample keyframes eliminate Bezier overshoot between feet targets.
# Constant on the cut boundary is equivalent because adjacent keyframes differ by one frame.
for action in bpy.data.actions:
    try:
        for fc in action.fcurves:
            for p in fc.keyframe_points:p.interpolation='LINEAR'
    except Exception:pass
s.camera=bpy.data.objects['CAM '+shots[0]['name']]
s.frame_set(25)
s['story']='Full-song 3D action library: 10 six-second motion shots, retimed to the original song in the editorial timeline.'
s['grounding']='All walkers have real world-space foot IK goals. River stones have flat modeled Z=.31 tops at planned stance coordinates.'
# Set the file viewport to render camera and material/solid mode.
for ar in bpy.context.screen.areas if bpy.context.screen else []:
    if ar.type=='VIEW_3D':
        ar.spaces.active.region_3d.view_perspective='CAMERA';ar.spaces.active.shading.type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Listen_to_the_Quiet_3D_Actions.blend'),compress=True)
(ROOT/'shot_manifest.json').write_text(json.dumps({'fps':FPS,'duration_per_shot':DURATION,'shots':[{'id':i+1,'name':q['name'],'start':i*N+1,'end':(i+1)*N,'mood':q['mood'],'cast':[a['n'] for a in q['cast']]} for i,q in enumerate(shots)],'river_support_stones':SUPPORT_STONES},indent=2))
print('3D STORY READY',len(shots),len(s.objects),flush=True)
