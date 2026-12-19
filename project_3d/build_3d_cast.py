"""Listen to the Quiet — six original, rigged volumetric Blender character models.
Created from the supplied front reference designs; side/back details are interpretive.
No reference images are used as flat billboards or projected sprites.
Run: blender -b --factory-startup -t 6 --python build_3d_cast.py
"""
from pathlib import Path
import bpy, math, random, os
from mathutils import Vector, Quaternion, Matrix
from math import sin,cos,pi
ROOT=Path(__file__).resolve().parent
random.seed(17)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name=='Collection':bpy.data.collections.remove(c)
sc=bpy.context.scene;sc.name='03D • Mountain trail — rigged cast'
sc.render.engine='CYCLES';sc.cycles.samples=32;sc.cycles.use_denoising=False
sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2
sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.render.fps=24;sc.frame_start=1;sc.frame_end=168
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
def linear(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def hexcol(h):
    h=h.lstrip('#');return tuple(linear(int(h[i:i+2],16)/255) for i in (0,2,4))
M={}
def mat(n,h,rough=.48,metal=0,emit=0):
    m=bpy.data.materials.new(n);m.diffuse_color=(*hexcol(h),1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if emit:p.inputs['Emission Color'].default_value=m.diffuse_color;p.inputs['Emission Strength'].default_value=emit
    M[n]=m;return m
def subtle(n,h,scale=28,amount=.13):
    m=mat(n,h,.58);N=m.node_tree.nodes;L=m.node_tree.links;p=N.get('Principled BSDF')
    tex=N.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=2
    bump=N.new('ShaderNodeBump');bump.inputs['Strength'].default_value=amount;bump.inputs['Distance'].default_value=.025;L.new(tex.outputs['Fac'],bump.inputs['Height']);L.new(bump.outputs['Normal'],p.inputs['Normal'])
    return m
def stripe(n,h1,h2):
    m=mat(n,h1,.58);N=m.node_tree.nodes;L=m.node_tree.links;p=N.get('Principled BSDF')
    coord=N.new('ShaderNodeTexCoord');wave=N.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='Z';wave.inputs['Scale'].default_value=2.0;wave.inputs['Distortion'].default_value=1.45;wave.inputs['Detail Scale'].default_value=1.8
    ramp=N.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='EASE';a,b=ramp.color_ramp.elements;a.position=.39;a.color=(*hexcol(h1),1);b.position=.5;b.color=(*hexcol(h2),1)
    L.new(coord.outputs['Generated'],wave.inputs['Vector']);L.new(wave.outputs['Color'],ramp.inputs[0]);L.new(ramp.outputs[0],p.inputs['Base Color'])
    return m
skinT=subtle('Tamu · golden olive scales','b4a05b',45,.23);shell=mat('Tamu · indigo celestial shell','222e62',.32);rim=mat('Shell warm brass rim','be8950',.35);belly=mat('Honey plastron','e6b866',.64)
skinM=subtle('Mara · rose taupe skin','b89486',42,.1);earM=mat('Mara · coral inner ears','d68172');scarfM=mat('Mara · vermilion woven scarf','c93d2e',.8)
cream=mat('Ivory fur and feather','f9e8cf',.66);white=mat('Eye white','fffcf7',.24);black=mat('Dark walnut pupils','18131a',.18);iris=mat('Amber iris','8f4b16',.22);irisHi=mat('Warm iris outer edge','d89b3b',.28)
dark=mat('Hooves and mane','362b2c',.56);stripeZ=stripe('Zuri · zebra stripe coat','f4e1cb','3a3035');teal=mat('Zuri · turquoise woven cloth','187e85',.61)
tan=subtle('Kito · caramel gazelle fur','c98c48',43,.11);tan2=mat('Kito · cream muzzle','f3d7b0',.67);goldcloth=mat('Kito · saffron woven dress','e6a819',.66);gold=mat('Gold jewelry','d1a34d',.28,.55);leather=mat('Explorer leather','8a472b',.54);stitch=mat('Leather stitching','dfae74',.75)
navy=mat('Pip · midnight blue feathers','202b47',.58);blue=mat('Pip · ultramarine feathers','315493',.55);beakmat=mat('Pip · orange bill','ef8b20',.31);beaklower=mat('Pip · lower bill','c96322',.43)
fairy=mat('Luma · honey gold','e9a736',.5);fairycream=mat('Luma · soft yellow belly','ffe6a2',.65);lamp=mat('Luma · warm firefly light','ffd15d',.32,0,1.0);wingmat=mat('Luma · luminous champagne wing','ffe5a2',.3,.12,.13)
pink=mat('Soft cheek flush','e7a28e',.7);mouth=mat('Mouth interior','4e2927',.65);tongue=mat('Tongue','e9776b',.55);stoneMats=[mat('Stone '+str(i),v,.86) for i,v in enumerate(['777d74','8b8a76','b3a78f','596961'])]
# Primitives are actual closed volumes; each object follows the articulated bone.
current=None
def finish(o,n,m,b=None,smooth=True):
    o.name=n;o.data.materials.append(m) if o.type in ('MESH','CURVE') else None
    if o.type=='MESH' and smooth:
        for p in o.data.polygons:p.use_smooth=True
    if current is not None:
        for c in list(o.users_collection):c.objects.unlink(o)
        current['col'].objects.link(o)
        if b:
            mw=o.matrix_world.copy();o.parent=current['rig'];o.parent_type='BONE';o.parent_bone=b;o.matrix_world=mw
    return o
def ell(n,p,s,m,b=None,rot=None,seg=24,rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=rings,location=p)
    o=bpy.context.object;o.scale=s
    if rot:o.rotation_euler=rot
    bpy.context.view_layer.update()
    return finish(o,n,m,b)
def box(n,p,s,m,b=None,bevel=.035,rot=None):
    bpy.ops.mesh.primitive_cube_add(size=2,location=p)
    o=bpy.context.object;o.scale=s
    if rot:o.rotation_euler=rot
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('Soft tailored edges','BEVEL');mod.width=bevel;mod.segments=3
        o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    bpy.context.view_layer.update()
    return finish(o,n,m,b,False)
def tube(n,pts,radii,m,b=None,sides=12):
    pts=[Vector(p) for p in pts];verts=[];faces=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        up=Vector((0,1,0))
        if abs(t.dot(up))>.94:up=Vector((1,0,0))
        u=t.cross(up).normalized();v=t.cross(u).normalized();r=radii[i] if isinstance(radii,(list,tuple)) else radii
        if isinstance(r,(list,tuple)):r1,r2=r
        else:r1=r2=r
        for k in range(sides):
            a=2*pi*k/sides;verts.append(tuple(p+r1*cos(a)*u+r2*sin(a)*v))
    faces.append(tuple(reversed(range(sides))))
    for i in range(len(pts)-1):
        for k in range(sides):faces.append((i*sides+k,i*sides+(k+1)%sides,(i+1)*sides+(k+1)%sides,(i+1)*sides+k))
    faces.append(tuple(range((len(pts)-1)*sides,len(pts)*sides)))
    mesh=bpy.data.meshes.new(n);mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new(n,mesh);sc.collection.objects.link(o)
    return finish(o,n,m,b)
def capsule(n,a,b,r,m,bone,roundness=.8):
    a,b=Vector(a),Vector(b);v=b-a
    o=ell(n,(a+b)/2,(r,r,v.length/2+r*roundness),m,bone)
    # Ellipsoid follows the limb, rounded ends overlap its neighbours.
    mw=o.matrix_world.copy();mw=Matrix.Translation((a+b)/2) @ v.to_track_quat('Z','Y').to_matrix().to_4x4() @ Matrix.Diagonal((r,r,v.length/2+r*roundness,1))
    o.matrix_world=mw;return o
def curve(n,pts,r,m,b=None):
    d=bpy.data.curves.new(n,'CURVE');d.dimensions='3D';d.resolution_u=2;d.bevel_depth=r;d.bevel_resolution=2
    spl=d.splines.new('POLY');spl.points.add(len(pts)-1)
    for q,p in zip(spl.points,pts):q.co=(*p,1)
    o=bpy.data.objects.new(n,d);sc.collection.objects.link(o);return finish(o,n,m,b)
def hoop(n,p,rx,rz,r,m,b=None,plane='xz'):
    x,y,z=p;pts=[]
    for i in range(33):
        a=2*pi*i/32
        pts.append((x+rx*cos(a),y,z+rz*sin(a)) if plane=='xz' else (x+rx*cos(a),y+rz*sin(a),z))
    return curve(n,pts,r,m,b)
def feather(n,a,b,width,depth,m,bone):
    a,b=Vector(a),Vector(b);vec=b-a
    o=ell(n,(a+b)/2,(width,depth,vec.length/2),m,bone,seg=16,rings=10)
    z=vec.normalized(); y=Vector((0,1,0))
    if abs(z.dot(y))>.96:y=Vector((0,0,1))
    x=y.cross(z).normalized(); y=z.cross(x).normalized()
    orient=Matrix((x,y,z)).transposed().to_4x4()
    o.matrix_world=Matrix.Translation((a+b)/2) @ orient @ Matrix.Diagonal((width,depth,vec.length/2,1))
    return o
# Each rig uses the same semantic joint names, with separate per-species proportions.
SPECS={
'Tamu':dict(body=(.49,.34,.56),head=(.49,.42,.43),neck=1.95,hz=2.37,hip=.26,shoulder=.45,limb=.145,leg=.18,coat=skinT,face=skinT,foot=.235,eye=.155,scale=1.02),
'Mara':dict(body=(.56,.40,.65),head=(.57,.44,.49),neck=2.07,hz=2.47,hip=.29,shoulder=.52,limb=.165,leg=.205,coat=skinM,face=skinM,foot=.25,eye=.167,scale=1.07),
'Zuri':dict(body=(.36,.25,.60),head=(.42,.33,.47),neck=2.03,hz=2.43,hip=.205,shoulder=.38,limb=.105,leg=.12,coat=stripeZ,face=cream,foot=.16,eye=.153,scale=1.06),
'Kito':dict(body=(.35,.25,.59),head=(.43,.33,.42),neck=2.03,hz=2.42,hip=.21,shoulder=.39,limb=.10,leg=.116,coat=tan,face=tan,foot=.17,eye=.155,scale=1.03),
'Pip':dict(body=(.42,.31,.62),head=(.43,.39,.44),neck=2.02,hz=2.39,hip=.18,shoulder=.40,limb=.11,leg=.079,coat=navy,face=navy,foot=.165,eye=.162,scale=.68),
'Luma':dict(body=(.34,.28,.55),head=(.43,.35,.43),neck=1.99,hz=2.36,hip=.17,shoulder=.33,limb=.085,leg=.105,coat=fairy,face=fairy,foot=.13,eye=.153,scale=.59)}
def make_rig(name,d):
    col=bpy.data.collections.new(name+' • VOLUMETRIC 3D');sc.collection.children.link(col)
    data=bpy.data.armatures.new(name+' • skeleton');rig=bpy.data.objects.new(name+' • RIG',data);col.objects.link(rig)
    rig.show_in_front=True;rig.display_type='WIRE';data.display_type='OCTAHEDRAL'
    bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    bones={}
    def B(n,h,t,parent=None):
        b=data.edit_bones.new(n);b.head=h;b.tail=t
        if parent:b.parent=bones[parent]
        bones[n]=b;return b
    B('root',(0,0,0),(0,0,.37));B('pelvis',(0,0,1.09),(0,0,1.35),'root')
    B('spine',(0,0,1.35),(0,0,d['neck']),'pelvis')
    B('head',(0,0,d['neck']),(0,0,d['hz']+.31),'spine')
    B('jaw',(0,-.25,d['hz']-.19),(0,-.46,d['hz']-.29),'head')
    for side,sgn in [('L',1),('R',-1)]:
        x=sgn*d['hip'];sh=sgn*d['shoulder']
        B('thigh.'+side,(x,0,1.13),(x,-.055,.62),'pelvis')
        B('shin.'+side,(x,-.055,.62),(x,-.005,.19),'thigh.'+side)
        B('foot.'+side,(x,-.005,.19),(x,-.30,.14),'shin.'+side)
        B('arm.'+side,(sh,0,1.84),(sh+sgn*.23,-.02,1.45),'spine')
        B('forearm.'+side,(sh+sgn*.23,-.02,1.45),(sh+sgn*.30,-.025,1.10),'arm.'+side)
        B('wing.'+side,(sh*.8,.16,1.84),(sh*.8+sgn*.9,.21,1.97),'spine')
    B('trunk',(0,-.36,d['hz']-.12),(0,-.66,d['hz']-.55),'head')
    bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
    rig['source']='User supplied front T-pose; original volumetric interpretation'
    rig['controls']='Root/pelvis/spine/head and jaw; independent hips, knees, feet, arms and wing bones'
    return dict(name=name,d=d,rig=rig,col=col,scale=d['scale'],foot_targets={})
def eyes(d,name):
    hz=d['hz'];hx=d['head'][0];hy=d['head'][1];e=d['eye']
    for side in (-1,1):
        x=side*hx*.43;z=hz+.045
        # Layered globe, iris, pupil and two glossy highlights project into true 3D.
        ell('Eye socket', (x,-hy*.78,z),(e*1.21,e*.53,e*1.25),dark,'head')
        ell('Sclera',(x,-hy*.91,z),(e*1.08,e*.56,e*1.14),white,'head')
        ell('Amber iris ring',(x+side*.01,-hy*1.04-.035,z-.005),(e*.78,e*.52,e*.86),irisHi,'head')
        ell('Amber iris',(x+side*.01,-hy*1.06-.050,z-.004),(e*.68,e*.43,e*.75),iris,'head')
        ell('Deep pupil',(x+side*.01,-hy*1.15-.065,z),(e*.49,e*.31,e*.61),black,'head')
        ell('Large corneal highlight',(x-.035,-hy*1.15-.114,z+.051),(e*.19,.015,e*.21),white,'head',seg=12,rings=8)
        ell('Tiny corneal highlight',(x+.046,-hy*1.15-.116,z-.032),(e*.075,.014,e*.085),white,'head',seg=12,rings=8)
        curve('Expressive eyebrow',[(x-e*.85,-hy*.83,z+e*1.34),(x-e*.35,-hy*.94,z+e*1.61),(x+e*.38,-hy*.94,z+e*1.65),(x+e*.93,-hy*.81,z+e*1.28)],.027 if name!='Luma' else .019,dark,'head')
def muzzle(d,m,kind):
    hz=d['hz'];hy=d['head'][1]
    ell('Rounded muzzle',(0,-hy*.84,hz-.19),(.29,hy*.55,.19),m,'head')
    ell('Mouth opening',(0,-hy*1.28,hz-.245),(.135,.045,.049),mouth,'head')
    ell('Lower lip and jaw',(0,-hy*1.22,hz-.285),(.15,.064,.05),m,'jaw')
    curve('Smile',[(-.14,-hy*1.16,hz-.23),(-.08,-hy*1.28,hz-.265),(0,-hy*1.32,hz-.268),(.08,-hy*1.28,hz-.265),(.14,-hy*1.16,hz-.23)],.012,mouth,'head')
    if kind!='turtle':
        ell('Small nose',(0,-hy*1.36,hz-.125),(.087,.065,.050),dark,'head')
    else:
        for x in [-.08,.08]:ell('Nostril',(x,-hy*1.32,hz-.10),(.021,.018,.025),mouth,'head')
def belt(z,w,matl,bone='pelvis',y=-.04):
    hoop('Wrapped waist belt',(0,y,z),w,.29,.055,matl,bone,'xy')
    box('Buckle',(0,-.36,z),(.10,.035,.075),gold,bone,.015)
    box('Buckle centre',(0,-.397,z),(.058,.02,.039),leather,bone,.008)
def satchel(x,z,parent='spine',colour=leather):
    box('Explorer satchel',(x,-.28,z),(.17,.12,.16),colour,parent,.065)
    box('Satchel flap',(x,-.397,z+.06),(.17,.028,.085),colour,parent,.035)
    hoop('Satchel clasp',(x,-.431,z+.025),.044,.048,.011,gold,parent)
    for j in range(5):
        ell('Satchel stitching',(x-.124+j*.062,-.431,z-.10),(.013,.008,.009),stitch,parent,seg=8,rings=6)
def sash(mat1,z,x=.42,parent='spine'):
    curve('Shoulder strap',[(x,-.08,z+.37),(x*.61,-.30,z+.19),(.02,-.365,z),(-x*.48,-.35,z-.19),(-x,-.23,z-.37)],.055,mat1,parent)
    box('Strap brass fitting',(.12,-.39,z+.12),(.06,.022,.08),gold,parent,.009,rot=(0,.18,-.15))
def torso_limbs(name,d):
    coat=d['coat'];h=d['hip'];sz=d['shoulder'];r=d['limb'];leg=d['leg']
    ell('Pelvis',(0,.01,1.15),(d['body'][0]*.83,d['body'][1]*.88,.28),coat,'pelvis')
    ell('Torso', (0,0,1.52),d['body'],coat,'spine')
    ell('Neck',(0,0,d['neck']-.04),(.23,.21,.32),coat,'spine')
    ell('Head',(0,-.025,d['hz']),d['head'],d['face'],'head')
    for side,s in [('L',1),('R',-1)]:
        x=h*s;sh=sz*s
        hip=(x,0,1.13);knee=(x,-.055,.62);ankle=(x,-.005,.19)
        capsule('Upper leg '+side,hip,knee,leg,coat,'thigh.'+side)
        capsule('Lower leg '+side,knee,ankle,leg*.84,coat,'shin.'+side)
        ell('Knee cushion '+side,knee,(leg*.84,leg*.84,leg*.88),coat,'shin.'+side)
        footmat=dark if name in ('Zuri','Pip') else goldcloth if name=='Kito' else coat
        footw=d['foot']
        ell('Foot '+side,(x,-.12,.13),(footw,.275 if name!='Pip' else .205,.13),footmat,'foot.'+side)
        if name=='Kito':
            ell('White sneaker outsole',(x,-.12,.047),(footw*1.07,.275,.047),white,'foot.'+side)
            ell('Sneaker toe cap',(x,-.295,.106),(footw*.89,.115,.074),cream,'foot.'+side)
            for j in range(3):curve('White sneaker lace',[(x-.10,-.15-j*.045,.23),(x+.10,-.14-j*.045,.23)],.013,white,'foot.'+side)
        elif name=='Zuri':
            curve('Hoof cleft',[(x,-.385,.13),(x,-.32,.075),(x,-.30,.037)],.014,mouth,'foot.'+side)
        else:
            for j in [-1,0,1]:
                ell('Rounded toe nail',(x+j*footw*.56,-.31 if name!='Pip' else -.27,.075),(footw*.27,.07,.063),cream if name!='Pip' else dark,'foot.'+side,seg=12,rings=8)
        if name!='Pip':
            shpt=(sh,0,1.84);el=(sh+s*.23,-.02,1.45);w=(sh+s*.30,-.025,1.10)
            capsule('Upper arm '+side,shpt,el,r,coat,'arm.'+side)
            capsule('Forearm '+side,el,w,r*.85,coat,'forearm.'+side)
            ell('Elbow cushion '+side,el,(r*.85,r*.85,r*.85),coat,'forearm.'+side)
            ell('Hand '+side,(w[0],w[1]-.01,w[2]-.09),(r*.84,r*.79,r*1.18),dark if name in ('Zuri','Kito') else coat,'forearm.'+side)
            if name in ('Zuri','Kito'):
                for q in range(3):
                    hoop('Gold and turquoise wrist bracelet',(w[0],w[1],w[2]+q*.034),r*.92,r*.75,.015, gold if q%2==0 else teal,'forearm.'+side,'xy')
def turtle(d):
    hz=d['hz']
    # A thick shell with concentric scute detail on its genuine curved reverse.
    ell('Back shell volume',(0,.32,1.52),(.65,.41,.79),shell,'spine',seg=40,rings=24)
    hoop('Brass shell border',(0,.43,1.52),.60,.73,.041,rim,'spine')
    for j in range(6):
        a=2*pi*j/6;pts=[]
        for k in range(36):
            t= k/35*pi*.93;pts.append((.61*sin(t)*cos(a),.33+.405*cos(t),1.52+.76*sin(t)*sin(a)))
        curve('Shell scute seam',pts,.012,gold,'spine')
    for level in [.34,.62,.9]:
        pts=[(.61*sin(level)*cos(a*2*pi/48),.33+.405*cos(level),1.52+.76*sin(level)*sin(a*2*pi/48)) for a in range(49)]
        curve('Shell constellation ring',pts,.009,rim,'spine')
    ell('Golden plastron',(0,-.28,1.50),(.40,.145,.55),belly,'spine')
    for z in [1.10,1.29,1.50,1.71,1.91]:
        curve('Plastron seams',[(-.32,-.34,z),(0,-.425,z-.018),(.32,-.34,z)],.012,rim,'spine')
    curve('Plastron centre seam',[(0,-.40,1.02),(0,-.43,1.80),(0,-.39,2.0)],.011,rim,'spine')
    for s in [-1,1]:
        curve('Explorer harness',[(s*.31,.08,1.98),(s*.28,-.26,1.92),(s*.25,-.41,1.55),(s*.28,-.27,1.14)],.064,leather,'spine')
        box('Harness buckle',(s*.255,-.435,1.64),(.066,.021,.083),gold,'spine',.01)
    belt(1.14,.43,shell);satchel(-.46,1.05,'pelvis')
    tube('Rolled explorer map',[(-.61,-.32,1.18),(-.42,-.35,1.33),(-.26,-.35,1.39)],[.095,.10,.095],cream,'pelvis',16)
    muzzle(d,belly,'turtle')
def elephant(d):
    hz=d['hz']
    for s in [-1,1]:
        ell('Elephant outer ear',(s*.65,.02,hz+.015),(.39,.115,.43),skinM,'head',rot=(0,s*.20,s*.10),seg=32,rings=20)
        ell('Elephant coral ear inset',(s*.68,-.087,hz+.01),(.30,.050,.34),earM,'head',rot=(0,s*.20,s*.10))
    ell('Elephant cheek left',(-.24,-.30,hz-.15),(.24,.21,.205),skinM,'head')
    ell('Elephant cheek right',(.24,-.30,hz-.15),(.24,.21,.205),skinM,'head')
    ell('Elephant smile',(0,-.443,hz-.245),(.17,.045,.055),mouth,'head')
    ell('Mara expressive lower chin',(0,-.44,hz-.29),(.18,.08,.07),skinM,'jaw')
    tube('Tapered curved trunk',[(0,-.33,hz-.04),(0,-.48,hz-.17),(0,-.58,hz-.36),(.018,-.64,hz-.56),(.035,-.69,hz-.70),(.045,-.73,hz-.72)], [.16,.143,.113,.089,.068,.075],skinM,'trunk',24)
    ell('Trunk tip',(.045,-.74,hz-.72),(.089,.075,.071),earM,'trunk')
    for x in [.018,.071]:ell('Trunk nostril',(x,-.802,hz-.72),(.023,.016,.027),mouth,'trunk')
    for j in range(5):
        curve('Trunk fold',[(-.073,-.56-j*.026,hz-.30-j*.075),(0,-.61-j*.026,hz-.31-j*.075),(.073,-.56-j*.026,hz-.30-j*.075)],.007,skinM,'trunk')
    # Scarf folds wrap around the entire neck; both patterned hanging ends.
    for z in [1.96,2.025,2.078]:hoop('Red scarf wrap',(0,-.015,z),.36,.285,.095,scarfM,'spine','xy')
    for s in [-1,1]:
        box('Scarf hanging panel',(s*.155,-.345,1.61),(.134,.05,.36),scarfM,'spine',.04,rot=(0,s*.035,s*.04))
        for z in [1.35,1.43]:
            curve('Scarf gold border',[(s*.155-.115,-.402,z),(s*.155+.115,-.402,z)],.012,stitch,'spine')
        for j in range(6):
            x=s*.155-.104+j*.042
            curve('Scarf fringe',[(x,-.34,1.26),(x-.006,-.35,1.18)],.012,scarfM,'spine')
        pts=[(s*.155-.11+j*.037,-.406,1.48+(j%2)*.06) for j in range(7)]
        curve('Scarf embroidered diamonds',pts,.011,stitch,'spine')
    for j in range(5):
        feather('Tuft of auburn fur',(0,.01,hz+.40),(.10+j*.036,.03,hz+.58-j*.018),.043,.035,leather,'head')
def zebra(d):
    hz=d['hz']
    for s in [-1,1]:
        o=ell('Zebra pointed ear',(s*.33,.01,hz+.35),(.125,.09,.245),dark,'head',rot=(0,s*.32,0))
        ell('Zebra pink ear',(s*.337,-.07,hz+.36),(.087,.04,.17),pink,'head',rot=(0,s*.32,0))
        for j in range(3):
            z=hz-.02-j*.09
            curve('Face cheek stripe',[(s*.36,-.16,z+.075),(s*.30,-.265,z+.04),(s*.235,-.34,z+.008)],.025,dark,'head')
        curve('Temple zebra stripes',[(s*.06,-.275,hz+.40),(s*.18,-.31,hz+.325),(s*.29,-.267,hz+.20)],.025,dark,'head')
    for j in range(9):
        z=hz+.35-j*.085
        feather('Dark zebra mane',(0,.20,z),(.01,.37,z+.15),.15,.09,dark,'head')
    feather('Zebra top mane',(0,.10,hz+.28),(0,.05,hz+.65),.14,.10,dark,'head')
    ell('Zebra charcoal muzzle',(0,-.32,hz-.204),(.26,.235,.18),dark,'head')
    ell('Muzzle lower lip',(0,-.51,hz-.30),(.16,.047,.052),dark,'jaw')
    for s in [-1,1]:ell('Nostril',(s*.085,-.531,hz-.16),(.034,.014,.028),black,'head')
    curve('Subtle smile',[(-.13,-.51,hz-.26),(0,-.55,hz-.29),(.13,-.51,hz-.26)],.012,black,'head')
    for z in [1.98,2.05]:hoop('Turquoise neck scarf',(0,0,z),.28,.22,.073,teal,'spine','xy')
    for j in range(13):
        a=pi+j*pi/12
        ell('Turquoise and gold necklace bead',(.35*cos(a),-.03+.26*sin(a),1.91-.15*sin((j/12)*pi)),(.042,.042,.042), gold if j%3 else teal,'spine',seg=12,rings=8)
    ell('Explorer medallion',(0,-.39,1.72),(.096,.031,.105),gold,'spine')
    hoop('Medallion rim',(0,-.427,1.72),.07,.07,.010,leather,'spine')
    for s in [-1,1]:curve('Zebra harness',[(s*.27,.08,1.91),(s*.27,-.24,1.66),(s*.28,-.23,1.19)],.044,leather,'spine')
    for z in [1.15,1.21,1.27]:hoop('Turquoise waist wrap',(0,0,z),.375,.272,.066,teal,'pelvis','xy')
    belt(1.15,.37,leather)
    box('Hanging turquoise sash',(-.30,-.28,.94),(.16,.085,.33),teal,'pelvis',.045,rot=(0,-.19,-.12))
    for j in range(6):curve('Teal tassels',[(-.43+j*.045,-.28,.63),(-.43+j*.045,-.28,.54)],.013,teal,'pelvis')
    tube('Zebra tail',[(0,.26,1.14),(0,.48,.87),(.12,.52,.56),(.16,.52,.39)],[.052,.043,.032,.025],dark,'pelvis')
    ell('Tail tuft',(.16,.52,.39),(.075,.07,.13),dark,'pelvis')
def gazelle(d):
    hz=d['hz']
    for s in [-1,1]:
        ell('Gazelle outer ear',(s*.40,.01,hz+.16),(.125,.09,.255),tan,'head',rot=(0,s*.70,0))
        ell('Inner ear',(s*.43,-.067,hz+.17),(.075,.04,.188),pink,'head',rot=(0,s*.70,0))
        hornpts=[];rad=[]
        for j in range(19):
            t=j/18;x=s*(.18+.16*sin(pi*t*.86)+.08*t);z=hz+.30+t*.77
            hornpts.append((x,.025+.045*sin(pi*t),z));rad.append(.095*(1-t)**.72+.006)
        tube('Curved spiral horn',hornpts,rad,dark,'head',18)
        for j in range(1,15):
            p=hornpts[j];r=rad[j]
            hoop('Horn ridge',p,r*1.02,r*1.02,.012 if j<12 else .007,leather,'head','xy')
    muzzle(d,tan2,'gazelle')
    ell('Cream chest',(0,-.18,1.71),(.24,.14,.42),cream,'spine')
    # Tailored yellow bodice and wrap skirt, not a pasted image.
    ell('Saffron dress bodice',(0,-.02,1.51),(.36,.276,.48),goldcloth,'spine')
    for s in [-1,1]:
        curve('Gold wrap bodice trim',[(s*.32,-.12,1.90),(s*.17,-.27,1.68),(-s*.27,-.27,1.42)],.024,leather,'spine')
    # Full 3D flared truncated cloth shell around hips.
    pts=[];faces=[];n=48
    for i in range(3):
        for j in range(n):
            a=2*pi*j/n;rad=(.31,.42,.49)[i];rz=(1.22,1.0,.79)[i]-.07*sin(a+.6)*i/2
            pts.append((rad*cos(a),.80*rad*sin(a),rz))
    for i in range(2):
        for j in range(n):faces.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    me=bpy.data.meshes.new('Dress skirt mesh');me.from_pydata(pts,[],faces);me.update();ob=bpy.data.objects.new('Full saffron wrap skirt',me);sc.collection.objects.link(ob);finish(ob,'Full saffron wrap skirt',goldcloth,'pelvis')
    ob.modifiers.new('Cloth thickness','SOLIDIFY').thickness=.025
    curve('Gold skirt hem',[pts[2*n+j%n] for j in range(n+1)],.024,leather,'pelvis')
    curve('Wrap dress diagonal embroidery',[(-.40,-.20,.83),(-.25,-.34,.89),(.02,-.40,1.01),(.27,-.31,1.15)],.033,gold,'pelvis')
    belt(1.23,.34,leather)
def bird(d):
    hz=d['hz'];ell('Cream breast',(0,-.22,1.56),(.32,.18,.52),cream,'spine')
    for s in [-1,1]:
        ell('White eye plumage',(s*.245,-.22,hz-.095),(.23,.15,.23),cream,'head')
        for j in range(7):
            a=(s*(.34+j*.075),.16,1.85-j*.023)
            b=(s*(.94+j*.065),.17,1.51-j*.045)
            feather('Navy flight feather',a,b,.096,.046,navy,'wing.'+('L' if s==1 else 'R'))
            feather('Blue coverts',(s*(.38+j*.075),.125,1.89-j*.025),(s*(.78+j*.069),.13,1.66-j*.035),.087,.04,blue,'wing.'+('L' if s==1 else 'R'))
            feather('Cream wing coverts',(s*(.33+j*.061),.08,1.9-j*.018),(s*(.65+j*.055),.09,1.76-j*.022),.066,.038,cream,'wing.'+('L' if s==1 else 'R'))
    for j in range(5):
        feather('Pointed blue crest',(-.12+j*.055,.02,hz+.30),(-.28+j*.145,.15,hz+.72-abs(j-2)*.07),.088,.053,navy,'head')
    tube('Upper orange beak',[(0,-.35,hz-.07),(0,-.50,hz-.13),(0,-.72,hz-.22)],[ (.15,.16),(.14,.13),(.012,.012)],beakmat,'head',20)
    tube('Lower orange beak',[(0,-.35,hz-.22),(0,-.50,hz-.27),(0,-.72,hz-.23)],[ (.13,.07),(.115,.07),(.012,.012)],beaklower,'jaw',20)
    for s in [-1,1]:ell('Beak nostril',(s*.083,-.49,hz-.135),(.027,.024,.014),mouth,'head')
    for j in range(5):feather('Tail feather',(-.14+j*.07,.26,1.13),(-.26+j*.13,.55,.70),.088,.046,navy if j%2 else cream,'pelvis')
    sash(leather,1.54);satchel(-.34,1.21)
def fairy_model(d):
    hz=d['hz'];ell('Luminous abdomen',(0,.22,1.22),(.39,.32,.48),lamp,'pelvis')
    for z in [1.00,1.20,1.40]:hoop('Glowing abdomen band',(0,.22,z),.34,.28,.031,fairy,'pelvis','xy')
    ell('Fairy cream bib',(0,-.23,1.60),(.25,.12,.43),fairycream,'spine')
    muzzle(d,fairycream,'fairy')
    for s in [-1,1]:
        bone='wing.'+('L' if s==1 else 'R')
        feather('Upper luminous wing',(s*.30,.24,1.86),(s*1.30,.23,2.52),.305,.043,wingmat,bone)
        feather('Lower luminous wing',(s*.30,.24,1.70),(s*1.13,.23,1.20),.235,.039,wingmat,bone)
        for k in range(3):
            curve('Upper wing branching vein',[(s*.34,.185,1.90),(s*(.70+k*.07),.18,2.04+k*.10),(s*(1.09+k*.055),.18,2.26+k*.08)],.009,cream,bone)
            curve('Lower wing branching vein',[(s*.33,.19,1.72),(s*(.67+k*.045),.185,1.51-k*.06),(s*(.94+k*.045),.185,1.31-k*.04)],.009,cream,bone)
        pts=[(s*.13,0,hz+.36),(s*.18,.015,hz+.61),(s*.28,.015,hz+.83),(s*.43,.015,hz+.91),(s*.50,.015,hz+.83),(s*.45,.015,hz+.77)]
        tube('Curled luminous antenna',pts,[.030,.027,.025,.023,.021,.016],fairy,'head',12)
        ell('Antenna glowing tip',pts[-1],(.037,.037,.037),lamp,'head')
    for j in range(6):
        a=j*pi/3
        feather('Golden crown flower petal',(0,-.34,hz+.39),(.14*cos(a),-.38,hz+.39+.18*sin(a)),.061,.037,fairycream,'head')
    ell('Flower centre',(0,-.39,hz+.39),(.066,.042,.066),lamp,'head')
rigs=[]
fns={'Tamu':turtle,'Mara':elephant,'Zuri':zebra,'Kito':gazelle,'Pip':bird,'Luma':fairy_model}
for n,d in SPECS.items():
    current=make_rig(n,d);torso_limbs(n,d);fns[n](d);eyes(d,n);rigs.append(current);print('MODEL BUILT',n,len(current['col'].objects),flush=True)
current=None
# An actual walkable horizontal 3D trail, with physically rendered cast shadows.
groundmat=mat('Dusty ochre mountain trail','c6ac7a',.96);grass=mat('Alpine grasses','59765a',.9);distant=mat('Blue grey mountain rock','63788a',.95)
forest=mat('Dark distant ridges','526a64',.95);moss=mat('Moss and yellow grass','9b9760',.94);water=mat('Glacial water','2f7991',.26,.15)
# Gentle curved path is flat where the actors step; uneven landscape is to each side.
box('Solid 3D trail ground',(0,4,-.12),(50,38,.12),groundmat,None,.04)
def terrain_mesh():
    vertices=[];faces=[];nx=65;ny=34
    for j in range(ny):
        y=2.8+j*.70
        for i in range(nx):
            x=-24+i*.75
            base=max(0,y-2.8)
            ramp=min(1,base/5)
            elev=ramp*(.10+base*.10+(sin(x*.32+y*.55)+sin(x*.55-y*.24))*.28)
            if y>8:
                elev+=min(1,(y-8)/4)*1.4*(.5+.5*sin(x*.24+1.4))*(1+sin(y*.28)*.25)
            if y>14:elev+=min(1,(y-14)/4)*2.0*(.5+.5*sin(x*.43+.8))
            vertices.append((x,y,max(.0,elev)))
    for j in range(ny-1):
        for i in range(nx-1):
            k=j*nx+i;faces.extend([(k,k+1,k+nx),(k+1,k+nx+1,k+nx)])
    me=bpy.data.meshes.new('Mountain terrain');me.from_pydata(vertices,[],faces);me.update();o=bpy.data.objects.new('Sculpted highland terrain',me);sc.collection.objects.link(o)
    for m in [grass,forest,distant,moss]:me.materials.append(m)
    for f in me.polygons:
        y=f.center.y;z=f.center.z;f.material_index=2 if y>14 else 1 if y>8 else 0
terrain_mesh()
# Silhouette of separate angular mountain peaks provides depth and parallax.
for i,(x,y,h,w) in enumerate([(-13,16,8,7),(-6,20,11,8),(1,23,12,9),(9,19,10,8),(17,15,8,7)]):
    vs=[(x+w*cos(2*pi*j/9),y+w*.55*sin(2*pi*j/9),.15+random.random()*.4) for j in range(9)]
    vs += [(x+random.uniform(-.6,.6),y+random.uniform(-.4,.4),h)]
    faces=[(j,(j+1)%9,9) for j in range(9)]
    me=bpy.data.meshes.new('Peak');me.from_pydata(vs,[],faces);o=bpy.data.objects.new('Distant mountain peak '+str(i),me);sc.collection.objects.link(o);me.materials.append(distant);me.materials.append(forest)
    for p in me.polygons:p.material_index=p.index%2
for j in range(73):
    x=random.uniform(-19,19);y=random.choice([-1,1])*random.uniform(2.0,4.8);r=random.uniform(.08,.36)
    ell('Trail side rock',(x,y,r*.20),(r,r*.71,r*.46),random.choice(stoneMats),None,seg=10,rings=6)
# Clusters of grass, kept off the support plane so the walking scene stays readable.
for j in range(50):
    x=random.uniform(-15,15);y=random.choice([-1,1])*random.uniform(2.0,3.9)
    for k in range(4):
        r=random.uniform(.12,.34);curve('Alpine tuft',[(x,y,.01),(x+random.uniform(-.08,.08),y+.02,r*.60),(x+random.uniform(-.15,.15),y+.04,r)],.013,random.choice([grass,moss]))
# Warm key; cool fill; sun makes geometry, soles and real 3D shadows clear.
world=bpy.data.worlds.new('Highland sky');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.35,.55,.76,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.42;sc.world=world
def light(n,typ,loc,power,color,size=8,target=(0,0,1)):
    d=bpy.data.lights.new(n,typ);d.energy=power;d.color=color
    if typ=='AREA':d.shape='DISK';d.size=size
    o=bpy.data.objects.new(n,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
light('Warm mountain key','AREA',(-5,-6,9),1150,(1,.79,.59),8)
light('Cool sky fill','AREA',(5,-2,7),850,(.64,.82,1),7)
light('Golden rim','AREA',(0,5,7),1100,(1,.80,.53),6)
sun=light('Afternoon directional sunlight','SUN',(-6,-6,10),1.6,(1,.86,.68));sun.data.angle=.13
# Walk cycles on a true support plane. IK targets are ordinary Blender empties,
# fixed through stance and lifted through swing. Each foot has independent control.
FPS=24
def empty(n,loc):
    ob=bpy.data.objects.new(n,None);sc.collection.objects.link(ob);ob.empty_display_type='CIRCLE';ob.empty_display_size=.12;ob.location=loc;ob.hide_render=True;return ob
def key(obj,prop,frame):obj.keyframe_insert(data_path=prop,frame=frame)
def bone_pose(pb,euler,f):
    pb.rotation_mode='XYZ';pb.rotation_euler=euler;key(pb,'rotation_euler',f)
# Group spacing keeps all six visible in a 16:9 camera. Three-dimensional orientation
# looks slightly toward the viewer while moving diagonally along the path.
positions={'Zuri':(-4.7,.55),'Tamu':(-2.55,-.15),'Mara':(-.17,-.35),'Kito':(2.05,.25),'Pip':(4.08,.65),'Luma':(4.9,-.25)}
for i,r in enumerate(rigs):
    n=r['name'];d=r['d'];arm=r['rig'];S=r['scale'];fly=n in ('Pip','Luma')
    arm.scale=(S,S,S)
    heading=.40 if not fly else .12
    arm.rotation_euler.z=heading
    # Feet aim along local negative Y; motion moves along this same direction.
    forward=Vector((sin(heading),-cos(heading),0));side=Vector((cos(heading),sin(heading),0))
    start=Vector((*positions[n],0))
    # 1–96 frames walk, 97–168 exchange expressions and gestures.
    speed=.38 if not fly else .23;walk_end=(96-1)/FPS
    period=1.30;stance=.62
    for side_name,sign in [('L',1),('R',-1)]:
        if fly:continue
        tar=empty(n+' • '+side_name+' sole IK goal',start);pole=empty(n+' • '+side_name+' knee direction',start)
        shin=arm.pose.bones['shin.'+side_name];con=shin.constraints.new('IK');con.name='Two-link planted-foot IK';con.target=tar;con.pole_target=pole;con.chain_count=2;con.use_stretch=False;con.pole_angle=-pi/2
        # Keep sole parallel to ground even while knee and ankle bend.
        foot=arm.pose.bones['foot.'+side_name];copy=foot.constraints.new('COPY_ROTATION');copy.name='Level foot world orientation';copy.target=tar;copy.owner_space='WORLD';copy.target_space='WORLD'
        r['foot_targets'][side_name]=(tar,pole)
    # Save standing rest orientation of foot bones; target empty copies rotation.
    bpy.context.view_layer.update()
    for side_name,(tar,pole) in r['foot_targets'].items():
        # Bone rest orientation, including heading. This prevents feet turning sideways.
        q=(arm.matrix_world.to_quaternion() @ arm.data.bones['foot.'+side_name].matrix_local.to_quaternion())
        tar.rotation_mode='QUATERNION';tar.rotation_quaternion=q
    # All keys sampled at 24 frames/sec, so planted target remains fixed.
    for f in range(1,169):
        t=(f-1)/FPS;tw=min(t,walk_end);moving=f<97;phase=i*.92
        loc=start+forward*(speed*tw)
        if fly:loc.z=(1.12 if n=='Pip' else 1.69)+.12*sin(t*4+phase)
        arm.location=loc;key(arm,'location',f)
        pb=arm.pose.bones
        p=2*pi*tw/period+phase
        # Pelvis lowers the body enough to reach each foot target.
        pb['pelvis'].location=(0,-.045-.018*(1-cos(2*p)) if moving and not fly else -.045,0)
        key(pb['pelvis'],'location',f)
        bone_pose(pb['spine'],(.018*sin(t*3),.0,.035*sin(p) if moving else .022*sin(t*2)),f)
        bone_pose(pb['head'],(.05*sin(t*2.5),.05*sin(t*2+phase),.10*sin(p*.5) if moving else .13*sin(t*3+phase)),f)
        talking=(f>=97 and (n=='Tamu' and f<131 or n=='Mara' and f>=131)) or fly
        bone_pose(pb['jaw'],(.20*(.5+.5*sin(t*2*pi*3.7)) if talking else 0,0,0),f)
        if n=='Mara':bone_pose(pb['trunk'],(.12*sin(t*3),.09*sin(t*2.8),.06*sin(t*4.0)),f)
        for j,(side_name,sgn) in enumerate([('L',1),('R',-1)]):
            q=p+j*pi
            bone_pose(pb['arm.'+side_name],(.34*sin(q) if moving else .10*sin(t*2+phase),0,sgn*.08),f)
            bone_pose(pb['forearm.'+side_name],(.18+.12*sin(q) if moving else .5+.25*sin(t*3+phase) if talking else .10,0,0),f)
            if fly:
                bone_pose(pb['wing.'+side_name],(.16*sin(t*2*pi*3+phase),sgn*(.65*sin(t*2*pi*3.4+phase)),sgn*.14*sin(t*2*pi*3.4)),f)
                bone_pose(pb['thigh.'+side_name],(.18*sin(q),0,0),f);bone_pose(pb['shin.'+side_name],(.18,0,0),f)
            else:
                tar,pole=r['foot_targets'][side_name]
                c=tw/period+phase/(2*pi)+j*.5;frac=c-math.floor(c)
                if moving:
                    plant=loc+side*(sgn*d['hip']*S)+forward*(speed*period*(stance*.5-frac)+.005*S)
                    if frac>=stance:
                        v=(frac-stance)/(1-stance);plant+=forward*(speed*period*(v*v*(3-2*v)));lift=.145*S*sin(pi*v)
                    else:lift=0
                else:
                    end=start+forward*(speed*walk_end)
                    # settle gently onto both soles at the end of the walking shot
                    plant=end+side*(sgn*d['hip']*S)+forward*.005*S;lift=0
                plant.z=.19*S+lift;tar.location=plant;key(tar,'location',f)
                pole.location=loc+side*(sgn*d['hip']*S)+forward*.9*S+Vector((0,0,.65*S));key(pole,'location',f)
                key(tar,'rotation_quaternion',f)
    # Explicit annotation for users editing the project.
    arm['feet']='World-space ankle IK goals; horizontal stance, independent lift; foot meshes touch Z=0'
# Main camera changes from wider 3D cast view to Tamu/Mara conversation.
def cam(n,loc,target,lens=42):
    d=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;return o
wide=cam('CAM • group walk',(2.0,-14.8,3.65),(.12,-.52,1.62),39)
close=cam('CAM • Tamu and Mara talking',(.2,-9.6,3.6),(-.80,-1.3,1.80),47)
sc.camera=wide
mk=sc.timeline_markers.new('GROUP WALK — 3D planted feet',frame=1);mk.camera=wide
mk=sc.timeline_markers.new('TAMU AND MARA — dialogue gesture',frame=97);mk.camera=close
# Set the initial camera angle and display, not selectable scene lighting.
sc.frame_set(28)
for a in bpy.context.screen.areas if bpy.context.screen else []:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.shading.type='MATERIAL'
# Mark all textures procedural, no external dependencies.
sc['project']='Listen to the Quiet — 3D cast proof of concept'
sc['note']='Six original interpretive 3D animal designs from the provided front reference images. Actual volumetric polygons and an armature; stylized costume and material details. Not a complete full-song rerender.'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Listen_to_the_Quiet_3D_Cast.blend'),compress=True)
print('3D_CAST_READY',len(rigs),len(bpy.data.objects),flush=True)
